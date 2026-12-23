"""Create or audit a mesh-free native jetway rig. No simulator or SDK calls."""
import argparse
import configparser
import json
import math
from pathlib import Path
import re
import struct
import uuid
import xml.etree.ElementTree as ET

from audit_uv import Unmeasured, entry
from jetway_mesh import load_model, vertices

from _inputs import read_json, require


def rotation(degrees, axis=1):
    angle = math.radians(degrees) / 2
    q = [0, 0, 0, math.cos(angle)]
    q[axis] = math.sin(angle)
    return q


def numbers(values, count, label):
    require(len(values) == count and all(type(v) in (float, int) and math.isfinite(v)
                                        for v in values), f"Invalid {label}")
    return values


def validate(rig):
    title = rig["title"]
    require(re.fullmatch(r"[A-Za-z0-9_-]+", title) and
            not re.fullmatch(r"CON|PRN|AUX|NUL|COM\d|LPT\d", title, re.I), "Unsafe title")
    axis, outer, inner, contact, setback, radius = (
        rig[k + "_m"] for k in ("axis", "outer", "inner", "contact", "setback", "radius"))
    width, height, depth = numbers(rig["hood_m"], 3, "hood_m")
    lane, inset = numbers(rig["lane_m"], 2, "lane_m")
    rates = numbers(rig["rates"], 4, "rates")
    dimensions = [axis, outer, inner, contact, setback, radius, rig.get("lod_min_size", 15)]
    require(min(*numbers(dimensions, 7, "dimensions"), width, height, depth, lane, inset, *rates) > 0
            and lane < width and max(depth, inset) < contact, "Check dimensions, lane offsets and rates")
    yaw, length, turn = numbers(rig["stow"], 3, "stow")
    for key, rest in dict(heading=yaw, bank=0, sleeve=length, swivel=turn, pitch=0, lift=-axis).items():
        lo, hi = numbers(rig["limits"][key], 2, key)
        require(lo < hi and lo <= rest <= hi, f"Invalid {key} range or rest pose")
    short, long = rig["limits"]["sleeve"]
    pocket, gap, overlap = numbers([rig["pocket_m"], rig["head_gap_m"], rig["min_overlap_m"]],
                                   3, "sleeve clearances")
    require(setback < short and rig["limits"]["lift"][1] < 0, "Check wheel setback and negative lift")
    require(pocket >= 0 and gap >= 0 and short >= max(inner-pocket, outer+gap),
            "Sleeve compression exceeds rotunda pocket or cabin clearance")
    require(0 < overlap <= outer-max(0, long-inner), "Insufficient overlap at full extension")


def blueprint(rig):
    """Return named mounts and curves independently of mesh or binary layout."""
    validate(rig)
    nodes, index, curves, controls = [], {}, {}, {}

    def mount(name, parent=None, xyz=None, yaw=None, scale=None):
        node = dict(name=name)
        index[name] = len(nodes)
        if parent:
            nodes[index[parent]].setdefault("children", []).append(index[name])
        if xyz is not None:
            node["translation"] = xyz
        if yaw is not None:
            node["rotation"] = rotation(yaw)
        if scale is not None:
            node["scale"] = [1, 1, scale]
        nodes.append(node)

    axis, contact = rig["axis_m"], rig["contact_m"]
    yaw, length, turn = rig["stow"]
    mount("Pedestal")
    mount("BaseAxis", "Pedestal", [0, axis, 0], yaw)
    mount("Sleeve", "BaseAxis", [length, 0, 0])
    mount("Head", "Sleeve")
    mount("CounterRoll", "Head")
    mount("Swivel", "CounterRoll", yaw=turn)
    mount("Contact", "Swivel", [contact, 0, 0])
    # Rigid art in +Z forward coordinates. Keep the wheels off the cab yaw branch.
    for child, parent in (("Slew", "BaseAxis"), ("Tunnel", "BaseAxis"), ("Extend", "Sleeve"),
                          ("Level", "CounterRoll"), ("Cabin", "Swivel")):
        mount(child, parent, yaw=90)
    mount("Sill", "Cabin")
    mount("Carriage", "Level", [0, 0, -rig["setback_m"]])
    mount("Hydraulics", "Carriage", [0, -axis, 0])
    mount("Floor", "Hydraulics")
    mount("Steer", "Hydraulics", [0, rig["radius_m"], 0])
    mount("Rolling", "Steer")

    lane, inset = rig["lane_m"]
    mid = min(rig["outer_m"], rig["limits"]["sleeve"][0]) * .6
    route = [("Swivel", contact - inset), ("Head", -min(mid, rig["inner_m"]) * .05),
             ("BaseAxis", mid), ("BaseAxis", mid * .01)]
    for i, z in enumerate((-lane, lane)):
        for j, (parent, x) in enumerate(route):
            mount(f"Lane{i * 4 + j}", parent, [x, .02, z])

    hood = rig.get("hood", {})
    require(not set(hood) - {"bend", "deploy", "trim", "rates"}, "Unknown hood setting")
    bend = hood.get("bend", [[0, .34], [.25, .55], [.5, .8], [.7, .992],
                             [.75, .997], [.8, 1], [.85, 1.002], [1, 1.014]])
    deploy = hood.get("deploy", [[0, 0], [3, .12], [16, .48], [30, .89], [45, 1.3]])
    for keys in (bend, deploy):
        for pair in keys:
            numbers(pair, 2, "hood key")
        require(len(keys) >= 2 and keys[0][0] == 0 and all(a < x and b <= y
                for (a, b), (x, y) in zip(keys, keys[1:])), "Expected increasing hood keys")
    require(0 < bend[0][1] < bend[-1][1] and bend[-1][0] == 1 and deploy[0][1] == 0
            and 0 < deploy[-1][1] < 90, "Invalid hood range")
    dx, dy = numbers(hood.get("trim", [.07, .075]), 2, "hood trim")
    bps, dps, tps = numbers(hood.get("rates", [50, 20, 50]), 3, "hood rates")
    require(0 <= dx < 1 and dy >= 0 and min(bps, dps, tps) > 0, "Check trim and speed")
    width, height, depth = rig["hood_m"]
    frame = contact - depth
    mount("Top_Horizontal", "Cabin", [0, height, frame])
    crown = "Top_Horizontal"
    for side, sign in (("Left", -1), ("Right", 1)):
        rib, pad, follower = side + "_Bend", side + "_Deployment", "CrownFollower" + side[0]
        mount(rib, "Cabin", [sign * width, 0, frame], scale=bend[0][1])
        mount(pad, rib)
        # The serial followers multiply to the geometric mean of both strokes.
        mount(follower, crown, scale=math.sqrt(bend[0][1]))
        crown = follower
        curves[rib] = [(rib, "scale", [(x, [1, 1, y]) for x, y in bend]),
                       (follower, "scale", [(x, [1, 1, math.sqrt(y)]) for x, y in bend])]
        limit = deploy[-1][0]
        curves[pad] = [(pad, "rotation", [(x / limit, rotation(y, 0)) for x, y in deploy])]
        controls[rib] = ("Hood_" + rib, dict(PERCENT_PER_SECOND=bps))
        controls[pad] = ("Hood_" + pad, dict(MIN_ANGLE=0, MAX_ANGLE=limit, DEGREE_PER_SECOND=dps))
    mount("Top_Vertical", crown)
    for name, path, delta, neutral in (("Top_Horizontal", "scale", [0, 0, dx], 1),
                                       ("Top_Vertical", "translation", [0, dy, 0], 0)):
        curves[name] = [(name, path, [(t, [neutral + (2*t - 1)*d for d in delta]) for t in (0, .5, 1)])]
        controls[name] = ("Hood_" + name, dict(PERCENT_PER_SECOND=tps))
    curves["Roll"] = [("Rolling", "rotation", [(i / 8, rotation(45 * i, 0)) for i in range(9)])]
    curves["SteerAnim"] = [("Steer", "rotation", [(t, rotation(180*t - 90)) for t in (0, .5, 1)])]
    controls["Roll"] = ("Wheel_Roll", dict(WHEEL_RADIUS=rig["radius_m"]))
    controls["SteerAnim"] = ("Wheel_Orientation", dict(MIN_ANGLE=-90, MAX_ANGLE=90, MIN_TO_MAX=1,
                                                     SPEED=35, SMOOTH_TIME_FACTOR=.4))
    return nodes, curves, controls


def model_xml(rig, controls):
    title = rig["title"]

    def guid(label):
        return str(uuid.uuid5(uuid.NAMESPACE_URL, "msfs:jetway:" + title.lower() + "/" + label))

    add = ET.SubElement
    root = ET.Element("ModelInfo", version="1.1", guid="{" + guid("model") + "}")
    lods = add(root, "LODS")
    for i, size in enumerate((rig.get("lod_min_size", 15), 0)):
        add(lods, "LOD", minSize=str(size), ModelFile=f"{title}_LOD0{i}.gltf")
    for name in controls:
        add(root, "Animation", name=name, type="Standard", guid=guid(name))
    yaw, slide, turn, lift = rig["rates"]
    for name, start, end, speed, degrees in (
        ("MainHandle", "BaseAxis", "Head", slide, yaw),
        ("SecondaryHandle", "CounterRoll", "Contact", .4, turn),
        ("WheelsGroundLock", "Hydraulics", "Floor", lift, 90)
    ):
        chain = add(root, "IKChain", Name="IK_" + name)
        for key, value in dict(Start=start, End=end, TranslationSpeed=speed, RotationSpeed=degrees).items():
            add(chain, key).text = str(value)
    lim = rig["limits"]
    for node, axes in (
        ("BaseAxis", dict(Bank=lim["bank"], Heading=lim["heading"])),
        ("Sleeve", dict(X=lim["sleeve"])),
        ("CounterRoll", dict(Bank=[-v for v in reversed(lim["bank"])])),
        ("Swivel", dict(Heading=lim["swivel"], Pitch=lim["pitch"])),
        ("Hydraulics", dict(Y=lim["lift"]))
    ):
        joint = add(root, "IKConstraint")
        add(joint, "Node").text = node
        for axis, (lo, hi) in axes.items():
            add(joint, axis, min=str(lo), max=str(hi))
    behaviors = add(root, "Behaviors")
    add(behaviors, "Include", Path=r"Asobo\Misc\SimObjects.xml")
    for name, (kind, params) in controls.items():
        component = add(behaviors, "Component", ID="PBB_" + name)
        template = add(component, "UseTemplate", Name="ASOBO_Jetway_" + kind)
        add(template, "ANIM_NAME").text = name
        for key, value in params.items():
            add(template, key).text = str(value)
    ET.indent(root)
    return ET.tostring(root, encoding="unicode") + "\n"


def configs(title):
    graph = []
    for i in range(8):
        graph.extend([f"[Node.{i}]", f"modelNode=Lane{i}"])
        if i % 4 == 0:
            graph.extend(["tag=JETWAY_ENTRANCE, JETWAY_SPOT",
                          r"interactionFile.0=FilePath: InteractionsPreset\Asobo\Jetway\interaction_attach_to_jetway",
                          r"interactionFile.1=FilePath: InteractionsPreset\Asobo\Jetway\interaction_detach_from_jetway",
                          "isExit=true"])
        if i % 4 == 3:
            graph.append("tag=JETWAY_EXIT")
    graph.extend(["[MainGraph]", "nodes=0,1,2,3,4,5,6,7", "edges=0,1,2,3,4,5"])
    for edge, start in enumerate((0, 1, 2, 4, 5, 6)):
        graph.extend([f"[Edge.{edge}]", f"nodeStart={start}", f"nodeEnd={start+1}"])
    return {
        "model/model.cfg": f"[models]\nnormal={title}.xml\n",
        "navigation_graph/navigation_graph.cfg": "\n".join(graph) + "\n",
        "sim.cfg": f"""[VERSION]
major=1
minor=0
[fltsim.0]
title={title}
model=
texture=
[General]
category=StaticObject
DistanceToNotAnimate=2000
[Surface]
IgnoreObjectsCollision=1
[InteractionMgr.0]
graph=navigation_graph.cfg
"""
    }


def gltf(nodes, curves, stem):
    binary = bytearray()
    views, accessors, animations = [], [], []
    index = {node["name"]: i for i, node in enumerate(nodes)}

    def store(rows):
        width = len(rows[0])
        raw = b"".join(struct.pack("<" + "f"*width, *row) for row in rows)
        views.append(dict(buffer=0, byteOffset=len(binary), byteLength=len(raw)))
        binary.extend(raw)
        accessor = dict(bufferView=len(views)-1, componentType=5126, count=len(rows),
                        type="SCALAR" if width == 1 else f"VEC{width}")
        if width == 1:
            accessor.update(min=rows[0], max=rows[-1])
        accessors.append(accessor)
        return len(accessors)-1

    for name, channels in curves.items():
        samplers, targets = [], []
        for target, path, keys in channels:
            targets.append(dict(sampler=len(samplers), target=dict(node=index[target], path=path)))
            samplers.append(dict(input=store([[t] for t, _ in keys]), output=store([v for _, v in keys]),
                                 interpolation="LINEAR"))
        animations.append(dict(name=name, samplers=samplers, channels=targets))
    source = dict(asset=dict(version="2.0"), scene=0, scenes=[dict(nodes=[0])], nodes=nodes,
                  buffers=[dict(uri=stem + ".bin", byteLength=len(binary))], bufferViews=views,
                  accessors=accessors, animations=animations)
    return json.dumps(source, indent=2, allow_nan=False) + "\n", binary


def generate(rig, directory):
    nodes, curves, controls = blueprint(rig)
    root = Path(directory).resolve()
    require(Path(__file__).resolve().parents[1] not in root.parents, "Generate outside the skill")
    root.mkdir(parents=True, exist_ok=False)
    (root / "model").mkdir()
    (root / "navigation_graph").mkdir()
    title = rig["title"]
    for name, content in configs(title).items():
        (root / name).write_text(content, encoding="utf-8")
    (root / "model" / (title + ".xml")).write_text(model_xml(rig, controls), encoding="utf-8")
    for lod in ("00", "01"):
        stem = title + "_LOD" + lod
        source, binary = gltf(nodes, curves, stem)
        (root / "model" / (stem + ".gltf")).write_text(source, encoding="utf-8")
        (root / "model" / (stem + ".bin")).write_bytes(binary)
    return check(rig, root)


def compare(actual, expected, label):
    numbers(actual, len(expected), label)
    require(max(abs(x-y) for x, y in zip(actual, expected)) <= 1e-6, f"Changed {label}")


def samples(doc, buffers, idx, size, count):
    a = entry(doc["accessors"], idx)
    view = entry(doc["bufferViews"], a["bufferView"])
    require(a["componentType"] == 5126 and a["type"] == ("SCALAR" if size == 1 else f"VEC{size}")
            and a["count"] == count and not a.get("normalized") and "sparse" not in a
            and "EXT_meshopt_compression" not in view.get("extensions", {}), "Expected dense float keys")
    raw = entry(buffers, view["buffer"])
    start, offset = view.get("byteOffset", 0), a.get("byteOffset", 0)
    length, stride = view["byteLength"], view.get("byteStride", size * 4)
    require(all(type(n) is int and n >= 0 and not n % 4 for n in (start, offset, stride))
            and stride >= size*4 and offset + (count-1)*stride + size*4 <= length
            and start + length <= len(raw), "Invalid animation bounds")
    return [struct.unpack_from("<" + "f"*size, raw, start + offset + i*stride) for i in range(count)]


def check_lod(source, nodes, curves):
    doc, buffers, parent, named = source
    expected = {i: node["name"] for node in nodes for i in node.get("children", [])}
    for i, spec in enumerate(nodes):
        name = spec["name"]
        idx = named[name]
        node = doc["nodes"][idx]
        require(parent[idx] == named.get(expected.get(i)) and "matrix" not in node and "skin" not in node,
                f"Changed parent or TRS representation of {name}")
        for k, default in (("translation", [0]*3), ("rotation", [0, 0, 0, 1]), ("scale", [1]*3)):
            compare(node.get(k, default), spec.get(k, default), name + "." + k)

    expected = {(name, target, prop): keys for name, channels in curves.items()
                for target, prop, keys in channels}
    animations = doc["animations"]
    require(len(animations) == len(curves) and {a["name"] for a in animations} == set(curves),
            "Changed animation names")
    for anim in animations:
        for channel in anim["channels"]:
            target = channel["target"]
            key = (anim["name"], entry(doc["nodes"], target["node"])["name"], target["path"])
            require(key in expected, f"Unexpected or duplicate target {key}")
            keys = expected.pop(key)
            sampler = entry(anim["samplers"], channel["sampler"])
            require(sampler.get("interpolation", "LINEAR") == "LINEAR", "Changed interpolation")
            times = samples(doc, buffers, sampler["input"], 1, len(keys))
            values = samples(doc, buffers, sampler["output"], len(keys[0][1]), len(keys))
            require(all(a < b for a, b in zip(times, times[1:])), "Unordered input keys")
            for (t, v), time, value in zip(keys, times, values):
                compare(time, [t], f"{key} time")
                compare(value, v, f"{key} at {t}")
    require(not expected, f"Missing channels {list(expected)}")


def pad_replay(source, height, curves, controls, fleet):
    """Use after exact channel checks. Sample the three pad meshes in Cabin Y/Z."""
    doc, buffers, _, named = source
    pads = []
    for name in ("Left_Deployment", "Right_Deployment", "Top_Vertical"):
        node = doc["nodes"][named[name]]
        require("mesh" in node, f"Mount SealFoam directly on {name}")
        parts = entry(doc["meshes"], node["mesh"])["primitives"]
        yz = {(y, z) for p in parts if "material" in p and
              entry(doc["materials"], p["material"]).get("name") == "SealFoam"
              for x, y, z in vertices(doc, buffers, p)}
        require(yz, f"Missing SealFoam on {name}")
        pads.append(yz)
    crown_low = min(y for y, z in pads[2])
    crown_front = max(z for y, z in pads[2])
    limit = controls["Left_Deployment"][1]["MAX_ANGLE"]
    bend = controls["Left_Bend"][1]["PERCENT_PER_SECOND"]
    deploy = controls["Left_Deployment"][1]["DEGREE_PER_SECOND"]
    top = 2 * controls["Top_Horizontal"][1]["PERCENT_PER_SECOND"]
    rates = (bend, deploy, bend, deploy, top, top)

    def key(name, t, channel=0):
        # Same-axis quaternion slerp is linear in crank angle.
        _, prop, points = curves[name][channel]
        def scalar(v):
            if prop == "rotation":
                return 2*math.atan2(v[0], v[3])
            return v[1 if prop == "translation" else 2]
        for (x, a), (y, b) in zip(points, points[1:]):
            if t <= y:
                return scalar(a)+(scalar(b)-scalar(a))*(t-x)/(y-x)
        return scalar(points[-1][1])

    def pose(values):
        roof = key("Top_Horizontal", .5+values[4]/200)
        bottom = height + crown_low + key("Top_Vertical", .5+values[5]/200)
        fronts, overlaps = [], []
        for i, side in enumerate(("Left", "Right")):
            t = values[2*i]/100
            angle = key(side+"_Deployment", values[2*i+1]/limit)
            c, s = math.cos(angle), math.sin(angle)
            scale = key(side+"_Bend", t)
            roof *= key(side+"_Bend", t, 1)
            fronts.append(scale*max(s*y+c*z for y, z in pads[i]))
            overlaps.append(max(c*y-s*z for y, z in pads[i])-bottom)
        return fronts+[roof*crown_front], min(overlaps)

    rest, start_overlap = pose([0]*6)
    cache, rows = {}, []
    for a in fleet["aircraft"]:
        goal = a.get("hood_inputs")
        row = dict(id=a["id"], source=a["source"])
        if goal is None:
            rows.append(dict(row, status="unknown"))
            continue
        values = tuple(numbers(goal, 6, "hood_inputs"))
        if not all(lo <= x <= hi for x, lo, hi in zip(values, (0,0,0,0,-100,-100),
                                                       (100,limit,100,limit,100,100))):
            rows.append(dict(row, status="clipped"))
            continue
        if values not in cache:
            frames = math.ceil(30*max(abs(v)/rate for v, rate in zip(values, rates)))
            state, overlap = [0]*6, start_overlap
            for target in (values, (0,)*6):
                for _ in range(frames+1):
                    state = [p+max(-r/30, min(r/30, q-p)) for p, q, r in zip(state, target, rates)]
                    tips, gap = pose(state)
                    overlap = min(overlap, gap)
                compare(state, target, "hood command")
                if target is values:
                    travel = [round(x-y, 6) for x, y in zip(tips, rest)]
            compare(tips, rest, "hood reset")
            status = "sampled" if overlap > 0 and min(travel) > 0 else "review"
            cache[values] = dict(status=status, travel_m=travel, vertical_overlap_m=round(overlap, 6))
        rows.append(dict(row, **cache[values]))
    return rows


def check(rig, directory, fleet=None):
    """Strict controls, named TRS and key data only. Added rigid art is independent."""
    nodes, curves, controls = blueprint(rig)
    root = Path(directory)

    def parse(data):
        cfg = configparser.ConfigParser(interpolation=None)
        cfg.read_string(data)
        return cfg

    for name, content in configs(rig["title"]).items():
        actual = parse((root / name).read_text(encoding="utf-8-sig"))
        require(actual == parse(content), f"Changed bindings in {name}")
    model = root / "model"
    xml = model / (rig["title"] + ".xml")
    require(ET.canonicalize(from_file=xml, strip_text=True) ==
            ET.canonicalize(model_xml(rig, controls), strip_text=True), f"Changed controls in {xml.name}")
    replay = {}
    for lod in ("00", "01"):
        path = model / (rig["title"] + "_LOD" + lod + ".gltf")
        try:
            source = load_model(path)
            check_lod(source, nodes, curves)
            if fleet is not None:
                replay[lod] = pad_replay(source, rig["hood_m"][1], curves, controls, fleet)
            del source
        except (KeyError, ValueError, Unmeasured) as exc:
            raise ValueError(f"{path.name}: {exc}") from exc
    result = dict(scope="Offline controls. Actual fuselage contact, passage and service behavior unchecked.",
                  title=rig["title"], lods=2, mounts=len(nodes), animations=len(curves), lanes=2)
    if replay:
        result.update(pads=replay, unresolved=len(fleet.get("unresolved", [])),
                      review=not replay["00"] or any(r["status"] != "sampled"
                                                    for rows in replay.values() for r in rows))
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("design", type=Path)
    output = parser.add_mutually_exclusive_group(required=True)
    output.add_argument("--out", type=Path, help="New directory outside the skill")
    output.add_argument("--check", type=Path, help="Existing source directory with template controls")
    parser.add_argument("--hood-fleet", type=Path, help="Replay SealFoam travel with --check")
    args = parser.parse_args()
    if args.hood_fleet and not args.check:
        parser.error("--hood-fleet requires --check")
    try:
        rig = read_json(args.design)["rig"]
        fleet = read_json(args.hood_fleet) if args.hood_fleet else None
        report = generate(rig, args.out) if args.out else check(rig, args.check, fleet)
        print(json.dumps(report))
        if report.get("review") or report.get("unresolved"):
            raise SystemExit(1)
    except (OSError, KeyError, AttributeError, TypeError, ValueError, OverflowError, struct.error,
            configparser.Error, ET.ParseError, Unmeasured) as exc:
        parser.error(str(exc))
