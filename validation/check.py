"""Check repository integrity and, optionally, a selftest result. Standard library only."""
import argparse
import ast
import csv
import json
from pathlib import Path
import re
import subprocess
import sys
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parents[1]
NAME = "msfs-airport-scenery-development"


def require(ok, message):
    if not ok:
        raise ValueError(message)


def anchors(body):
    labels = re.findall(r"^#{1,6}\s+(.+)$", body, flags=re.M)
    return {re.sub(r"[^\w -]", "", label.lower()).replace(" ", "-") for label in labels}


def check(skill, result=None):
    skill = skill.resolve(strict=True)
    entry = skill / "SKILL.md"
    body = entry.read_text(encoding="utf8")
    require(skill.name == NAME, "Wrong skill folder")
    require(len(body.splitlines()) < 500, "Move detail out of SKILL.md")
    require(re.search(r"^name: " + re.escape(NAME) + r"$", body, re.M), "Unexpected name")
    ui = (skill / "agents/openai.yaml").read_text(encoding="utf8")
    require("$" + NAME in ui, "Default prompt must name this skill")
    files = [p for p in skill.rglob("*") if p.is_file()]
    docs = {}
    for p in files + [ROOT / "README.md", ROOT / "validation/README.md"]:
        data = p.read_text(encoding="utf8")
        require(not re.search(r"[\u3400-\u9fff\uf900-\ufaff]", str(p.name) + data),
                f"Review English-only content in {p}")
        if p.suffix == ".md":
            docs[p] = data
        elif p.suffix == ".py":
            ast.parse(data, filename=str(p), feature_version=(3, 9))
        elif p.suffix == ".json":
            json.loads(data)
        elif p.suffix == ".csv":
            rows = list(csv.reader(data.splitlines()))
            require(rows and rows[0] and all(len(row) == len(rows[0]) for row in rows), f"Ragged CSV {p}")
            if p.name == "gates.csv":
                require([r[0] for r in rows[1:]] == [f"{i:02}" for i in range(1, 13)], "Stage coverage")
        else:
            require(p == skill / "agents/openai.yaml", f"Unexpected file in distribution: {p}")
    linked = set()
    count = 0
    for doc, text in docs.items():
        base = skill if skill in doc.parents else ROOT
        for href in re.findall(r"\]\(([^)]+)\)", text):
            url = urlsplit(href)
            if url.scheme in ("https", "http"):
                continue
            target = (doc.parent / unquote(url.path)).resolve() if url.path else doc
            require(target.exists() and base in target.parents, f"{doc.name}: broken or external link {href}")
            # The package must also resolve links on a case-sensitive filesystem.
            for part in target.relative_to(base).parts:
                require(part in {p.name for p in base.iterdir()}, f"Case mismatch: {href}")
                base = base / part
            base = skill if skill in doc.parents else ROOT
            if url.fragment:
                require(unquote(url.fragment) in anchors(target.read_text(encoding="utf8")),
                        f"{doc.name}: invalid fragment {href}")
            if doc == entry:
                linked.add(target)
            count += 1
    missing = set((skill / "references").glob("*.md")) - linked
    require(not missing, f"Unreachable from SKILL.md: {missing}")
    examples = re.findall(r"^python\b.*?scripts/([\w-]+\.py)\b", docs[skill / "references/tools.md"], re.M)
    commands = {s.name for s in (skill / "scripts").glob("*.py") if not s.name.startswith("test_")}
    require(commands == set(examples), "Document each tool and remove stale commands")
    for script in sorted(commands):
        subprocess.run([sys.executable, "-B", "-S", str(skill / "scripts" / script), "--help"],
                       cwd=ROOT, check=True, stdout=subprocess.DEVNULL)
    print(f"{len(files)} packaged files, {len(linked)} direct references, {count} local links, "
          f"{len(commands)} working CLI entry points, {len(examples)} documented calls")
    if result:
        baseline = json.loads((ROOT / "validation/results.json").read_text(encoding="utf8"))
        observed = json.loads(result.read_text(encoding="utf8"))
        require(observed["passed"] == len(observed["cases"]) == baseline["passed"]
                and sorted(observed["cases"]) == sorted(baseline["cases"]), "Regression case set changed")
        print(f"Matched {observed['passed']} regression cases")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--skill", type=Path, default=ROOT / "skills" / NAME)
    cli.add_argument("--result", type=Path)
    args = cli.parse_args()
    check(args.skill, args.result)
