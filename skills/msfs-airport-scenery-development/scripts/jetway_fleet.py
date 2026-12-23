"""Index readable flight_model.cfg files as local, level-pose jetway candidates."""
import argparse
import configparser
import hashlib
import json
import math
import os
from pathlib import Path
import re

from audit_uv import reject_link

from _inputs import read_json

SCHEMA = "jetway-fleet-1"
FT = 0.3048


def numbers(tokens, key):
    try:
        values = [float(token) for token in tokens]
    except ValueError:
        raise ValueError(f"Invalid number in {key}") from None
    if not all(map(math.isfinite, values)):
        raise ValueError(f"Non-finite {key}")
    return values


def native(raw):
    fields = {}
    for line in raw.decode("utf-8-sig", errors="replace").splitlines():
        key, _, value = line.partition(";")[0].partition("//")[0].partition("=")
        key = key.strip().lower()
        if key in {"reference_datum_position", "wing_span", "fuselage_length", "static_cg_height", "static_pitch"} or \
                re.fullmatch(r"(interactive_)?point\.\d+", key):
            if key in fields:
                raise ValueError(f"Duplicate {key}")
            fields[key] = re.split("#properties:", value, flags=re.I)[-1].strip().rstrip(",").split(",")

    def get(key, count):
        if len(fields.get(key, [])) < count:
            raise ValueError(f"Missing or incomplete {key}")
        return numbers(fields[key][:count], key)

    f, r, u = get("reference_datum_position", 3)
    wheel, front, side = get("point.0", 3)
    door = get("interactive_point.0", 8)
    right, forward, up = [(r + door[2]) * FT, (f + door[1]) * FT, (u + door[3]) * FT]
    yaw = (door[7] + 180) % 360 - 180
    # Require a credible index-zero pair. Ordering alone is insufficient.
    if wheel != 1 or f + front <= 0:
        raise ValueError("Check point.0 nose wheel")
    if door[4] != 0 or right >= 0 or forward <= 0 or not -125 <= yaw <= -55:
        raise ValueError("Check interactive_point.0 forward port passenger exit")
    for key in fields:
        if key.startswith("point.") and key != "point.0":
            kind, pos = get(key, 2)
            if kind == 1 and pos > front:
                raise ValueError(f"Wheel further forward at {key}")
        elif key.startswith("interactive_point.") and key != "interactive_point.0":
            _, pos, lateral, _, kind = get(key, 5)
            if kind == 0 and lateral + r < 0 and pos >= door[1]:
                raise ValueError(f"Ambiguous passenger exit at {key}")
    sill = up + get("static_cg_height", 1)[0] * FT
    span = get("wing_span", 1)[0] * FT
    if span <= 0 or sill <= 0:
        raise ValueError("Non-positive wingspan or level sill height")
    return dict(span_m=span, door_rfu_m=[right, forward, up],
                fuselage_m=get("fuselage_length", 1)[0]*FT if "fuselage_length" in fields else None,
                nose_forward_m=(f + front) * FT, nose_right_m=(r + side) * FT,
                sill_m=sill, exit_yaw_deg=yaw,
                static_pitch_deg=get("static_pitch", 1)[0] if "static_pitch" in fields else None,
                hood_inputs=get("interactive_point.0", 14)[8:] if len(fields["interactive_point.0"]) >= 14 else None)


def gsx_delta(raw, plane):
    cfg = configparser.ConfigParser(interpolation=None, inline_comment_prefixes=(";",))
    cfg.read_string(raw.decode("utf-8-sig", errors="replace"))
    pos = numbers(cfg["exit1"]["pos"].split()[:3], "exit1.pos")
    if len(pos) != 3:
        raise ValueError("Incomplete exit1.pos")
    delta = dict(door_rfu_m=[a - b for a, b in zip(pos, plane["door_rfu_m"])])
    if cfg.has_option("aircraft", "nosegear"):
        delta["nose_forward_m"] = numbers([cfg["aircraft"]["nosegear"]], "nosegear")[0] - plane["nose_forward_m"]
    return delta


def stamp(path):
    s = path.stat()
    return [s.st_dev, s.st_ino, s.st_size, s.st_mtime_ns]


def local_path(path):
    if str(path).startswith(("\\\\", "//")):
        raise ValueError("Select a local path")
    base = path.absolute()
    for parent in reversed([base, *base.parents]):
        reject_link(parent)
    return base


def physical_configs(root, gsx):
    """Stay in the selected physical tree, without following linked package folders."""
    pending, found = [root], []
    while pending:
        with os.scandir(pending.pop()) as entries:
            for item in entries:
                directory = item.is_dir(follow_symlinks=False)
                name = item.name.casefold()
                if not directory and name != "flight_model.cfg" and not (gsx and name == "gsx.cfg"):
                    continue
                path = Path(item.path)
                reject_link(path)
                if directory:
                    pending.append(path)
                elif not item.is_file(follow_symlinks=False):
                    raise ValueError(f"Expected a regular {name}")
                elif name == "flight_model.cfg":
                    found.append(path)
    return sorted(found)


def scan(roots, gsx=False, reuse=None):
    cache = {}
    if reuse is not None:
        if reuse.get("schema") != SCHEMA:
            raise ValueError("Regenerate the fleet index without --reuse")
        cache = {a["id"]: a for a in reuse["aircraft"] if "gsx_issue" not in a}
    fleet, unresolved, files, names = [], [], set(), set()
    for source, root in roots:
        root = local_path(root)
        prefix = f"{source}/{root.name}"
        if prefix in names:
            raise ValueError(f"Use distinct directory names per source: {root}")
        names.add(prefix)
        paths = physical_configs(root, gsx)
        if not paths:
            unresolved.append(dict(id=prefix, source=source, reason="No readable flight_model.cfg found"))
        for path in paths:
            absolute = path.resolve()
            if absolute in files:
                raise ValueError(f"Overlapping aircraft roots at {path}")
            files.add(absolute)
            key = f"{prefix}/{path.parent.relative_to(root).as_posix()}"
            row = dict(id=key, source=source)
            sidecar = path.with_name("gsx.cfg")
            try:
                row["stamp"] = [stamp(path), stamp(sidecar) if gsx and sidecar.is_file() else None]
                if key in cache and cache[key]["stamp"] == row["stamp"]:
                    fleet.append(cache[key])
                    continue
                raw = path.read_bytes()
                row["sha256"] = hashlib.sha256(raw).hexdigest()
                row.update(native(raw))
            except OSError:
                unresolved.append(dict(row, reason="Cannot read aircraft configuration"))
                continue
            except ValueError as exc:
                unresolved.append(dict(row, reason=str(exc)))
                continue
            if row["stamp"][1]:
                try:
                    raw = sidecar.read_bytes()
                    row["gsx_sha256"] = hashlib.sha256(raw).hexdigest()
                    row["gsx_minus_native"] = gsx_delta(raw, row)
                except (OSError, KeyError, configparser.Error):
                    row["gsx_issue"] = "Check gsx.cfg syntax and exit1.pos"
                except ValueError as exc:
                    row["gsx_issue"] = str(exc)
            fleet.append(row)
    return dict(schema=SCHEMA, aircraft=fleet, unresolved=unresolved)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    sources = ("addon", "default", "ai")
    for kind in sources:
        cli.add_argument("--" + kind, action="append", type=Path, default=[], metavar="DIR",
                         help=f"Physical {kind} aircraft tree, repeatable")
    cli.add_argument("--gsx", action="store_true", help="Compare adjacent gsx.cfg files")
    cli.add_argument("--reuse", type=Path, help="Trusted previous JSON, reuse unchanged file metadata")
    args = cli.parse_args()
    inputs = [(kind, root) for kind in sources for root in getattr(args, kind)]
    if not inputs:
        cli.error("Supply at least one aircraft directory")
    try:
        result = scan(inputs, args.gsx, read_json(local_path(args.reuse)) if args.reuse else None)
        print(json.dumps(result, indent=2, allow_nan=False))
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as error:
        cli.error(str(error))
    raise SystemExit(0 if result["aircraft"] else 1)
