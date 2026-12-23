"""Suggest scoped regression work from explicit local inputs. Never mark a check passed."""
import argparse
import csv
import hashlib
import json
from pathlib import Path
from graphlib import TopologicalSorter
from verify_package import digest

from _inputs import read_json, require


def select(root, full=False, keys=False, only=()):
    """Include selected changes, all consumers and the prerequisites of that set."""
    root = Path(root).resolve(strict=True)
    checks = read_json(root / 'project.json').get('checks')
    require(isinstance(checks, dict) and checks, 'Define scoped checks in project.json')
    require(not (full and only) and all(name in checks for name in only), 'Invalid scoped selection')
    with (root / 'tests/test-runs.csv').open(encoding='utf-8-sig', newline='') as stream:
        reader = csv.DictReader(stream, strict=True)
        fields = reader.fieldnames or []
        require(len(set(fields)) == len(fields) and
                {'case_id','status','input_sha256','evidence_path','evidence_sha256'} <= set(fields),
                'Invalid test-runs.csv header')
        last = {}
        for row in reader:
            require(None not in row and None not in row.values() and row['case_id'].strip(),
                    f'Invalid test-runs.csv row ending on line {reader.line_num}')
            last[row['case_id']] = row
    graph = {}
    for name, rule in checks.items():
        require(name.strip() and isinstance(rule, dict) and rule.keys() <= {'kind','inputs','context','after'},
                f'Invalid check: {name}')
        deps = rule.get('after', [])
        files = rule.get('inputs')
        require(isinstance(deps, list) and all(k in checks for k in deps), f'Unknown dependency: {name}')
        require(isinstance(files, list) and files and all(isinstance(p, str) and p.strip() for p in files),
                f'List exact input files: {name}')
        require(rule.get('kind') in ('static','proxy','view','sim') and isinstance(rule.get('context'), str)
                and rule['context'].strip(), f'Supply kind and test context: {name}')
        graph[name] = deps

    order = list(TopologicalSorter(graph).static_order())
    selected = set(only or graph)
    if only:
        for name in order:
            if selected.intersection(graph[name]):
                selected.add(name)
        for name in reversed(order):
            if name in selected:
                selected.update(graph[name])

    cache = {}
    def local_hash(path):
        require(not Path(path).anchor and '..' not in Path(path).parts,
                f'Use a project-relative file: {path}')
        p = (root / path).resolve()
        require(root in p.parents, f'Use a project-relative file: {path}')
        if p not in cache:
            if not p.is_file():
                return None
            with p.open('rb') as stream:
                cache[p] = digest(stream)
        return cache[p]

    run = {'static': [], 'view': [], 'sim': []}
    reusable, fingerprints = set(), {}
    for name in order:
        if name not in selected:
            continue
        rule, row = checks[name], last.get(name, {})
        hashes = [local_hash(p) for p in rule['inputs']]
        deps = [fingerprints[d] for d in graph[name]]
        if None in hashes or None in deps:
            key = None
        else:
            payload = json.dumps([name, rule, hashes, deps], sort_keys=True).encode()
            key = hashlib.sha256(payload).hexdigest()
        fingerprints[name] = key
        proof = row.get('evidence_path')
        if (not full and key and row.get('status') == 'pass' and row.get('input_sha256') == key
                and all(d in reusable for d in graph[name]) and proof and row.get('evidence_sha256')
                and local_hash(proof) == row['evidence_sha256']):
            reusable.add(name)
        else:
            run.setdefault(rule['kind'], []).append(name)
    result = dict(run=run, reuse_candidates=sorted(reusable),
                  missing_inputs=[n for n, k in fingerprints.items() if not k])
    if keys:
        result['input_sha256'] = fingerprints
    return result


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('project', type=Path)
    scope = cli.add_mutually_exclusive_group()
    scope.add_argument('--full', action='store_true', help='Schedule every declared check')
    scope.add_argument('--only', action='append', default=[], metavar='CASE',
                       help='Plan a case, affected consumers and prerequisites. Repeat for other changes.')
    cli.add_argument('--keys', action='store_true', help='Include fingerprints for recording results')
    args = cli.parse_args()
    try:
        print(json.dumps(select(args.project, args.full, args.keys, args.only)))
    except (AttributeError, ValueError, TypeError, KeyError, OSError, RuntimeError, csv.Error) as error:
        cli.error(str(error))
