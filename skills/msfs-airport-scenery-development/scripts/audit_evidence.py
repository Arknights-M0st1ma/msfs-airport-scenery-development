"""Audit or search a local evidence ledger. Verify suitability and permission separately."""
import argparse
import csv
import hashlib
import json
import re
import stat
from datetime import date
from pathlib import Path


USES = ('author', 'modify', 'runtime', 'source', 'publicity')
KINDS = ('current', 'reference', 'material')
OFFICIAL = ('chart', 'navigation', 'operations')
EVIDENCE = ('id object source_uri author claim confidence use_scope terms_uri permission_record '
            'attribution capture_date effective_from local_file sha256').split()
SEARCH_FIELDS = 'id category object claim view_or_page author source_uri local_file sha256'.split()
DISPLAY_FIELDS = ('id category object view_or_page capture_date published_date effective_from effective_to verified_through period '
                  'accessed_date confidence use_scope local_file').split()


def checksum(file, hashes):
    """Read each image once per invocation even if several claims cite it."""
    if file not in hashes:
        h = hashlib.sha256()
        with file.open('rb') as stream:
            for block in iter(lambda: stream.read(1048576), b''):
                h.update(block)
        hashes[file] = h.hexdigest()
    return hashes[file]


def lookup_file(root, row, hashes):
    """Inspect only local cache entries after checking scope."""
    name = row['local_file'].strip()
    expected = row['sha256'].strip().lower()
    if not name:
        return 'missing' if expected else 'metadata_only'
    file = root / name
    if Path(name).anchor or '..' in file.parts or not file.is_relative_to(root):
        return 'unsafe'
    try:
        # Refuse links and junctions before following any component out of the cache.
        current = root
        for part in file.relative_to(root).parts:
            if ':' in part:
                return 'unsafe'
            current /= part
            info = current.lstat()
            if (stat.S_ISLNK(info.st_mode) or
                    getattr(info, 'st_file_attributes', 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT):
                return 'unsafe'
        if not file.is_file():
            return 'missing'
        if not expected:
            return 'unhashed'
        return 'verified' if checksum(file, hashes) == expected else 'changed'
    except (FileNotFoundError, NotADirectoryError):
        return 'missing'
    except OSError:
        return 'unreadable'


def split_ids(field):
    return [v.strip() for v in re.split(r'[;,|]', field)] if field.strip() else []


def read_links(path, links, materials, blocked, strict):
    """Collect actual inputs separately from supporting observations."""
    count = 0
    with path.open(encoding='utf-8-sig', newline='') as f:
        rows = csv.reader(f, strict=True)
        names = next(rows, [])
        if len(set(names)) != len(names):
            raise ValueError(f'{path} duplicate CSV header')
        keys = ['asset_id'] if strict else [k for k in ('asset_id', 'facility_id', 'id') if k in names]
        refs = [k for k in ('evidence_id', 'evidence_ids') if k in names]
        if strict and not {'asset_id', 'material_ids'}.issubset(names):
            raise ValueError(f'{path} requires asset_id and material_ids')
        if not strict and (not keys or not refs):
            raise ValueError(f'{path} requires id, asset_id or facility_id and evidence_id or evidence_ids')
        last = rows.line_num
        for values in rows:
            n, last = last + 1, rows.line_num
            if not values:
                continue
            row = dict(zip(names, values))
            key = next((row[k].strip() for k in keys if row.get(k, '').strip()), '')
            where = f'{path}:{n} [{key or "missing ID"}]'
            if len(values) != len(names):
                raise ValueError(f'{where} wrong number of CSV fields')
            count += 1
            if not key:
                blocked.append(f'{where} missing object ID')
            inputs = split_ids(row.get('material_ids', ''))
            if strict:
                materials.update(i.casefold() for i in inputs if i)
            sources = inputs + [part for k in refs for part in split_ids(row[k])]
            if strict and (not inputs or not all(inputs)):
                blocked.append(f'{where} missing material ID')
            elif not sources or not all(sources):
                blocked.append(f'{where} missing evidence ID')
            for source in sources:
                if source:
                    links.append((source, where))
    if not count:
        raise ValueError(f'{path} empty related table')
    return count


def iso_date(value):
    if not re.fullmatch(r'[0-9]{4}-[0-9]{2}-[0-9]{2}', value):
        raise ValueError(f'Expected YYYY-MM-DD, got {value!r}')
    return date.fromisoformat(value)


def records(path, required):
    ids = set()
    with path.open(encoding='utf-8-sig', newline='') as f:
        reader = csv.DictReader(f, strict=True)
        if not set(required).issubset(reader.fieldnames or []):
            raise ValueError(f'{path.name} missing required fields')
        if len(set(reader.fieldnames)) != len(reader.fieldnames):
            raise ValueError(f'{path} duplicate CSV header')
        for n, r in enumerate(reader, 2):
            if None in r or None in r.values():
                raise ValueError(f'CSV row {n} has the wrong number of fields')
            k = r['id'].strip()
            if not k or k.casefold() in ids:
                raise ValueError(f'Missing or duplicate ID on row {n}')
            ids.add(k.casefold())
            yield k, r


def check_permissions(r, review, blocked, use):
    scope = r['use_scope'].strip()
    if scope not in ('reference', 'own', 'dependency', 'licensed', 'unknown'):
        raise ValueError(f"{r['id']} unknown use_scope enum")
    if scope == 'unknown':
        blocked.append('unknown rights, keep outside deliverables')
    if scope in ('licensed', 'dependency'):
        for field in ('terms_uri', 'permission_record', 'attribution'):
            if not r[field].strip():
                blocked.append(f'missing {field}')
    if scope in ('reference', 'dependency'):
        review.append('do not embed or redistribute')
        if scope == 'reference' and r['local_file'].strip() and not r['permission_record'].strip():
            blocked.append('document permission to cache before reading')
    if use:
        uses = split_ids(r.get('permitted_uses', ''))
        if scope not in ('own', 'licensed'):
            blocked.append(f'{scope} cannot supply material for {use}')
        elif use not in uses or not set(uses).issubset(USES):
            blocked.append(f'check permitted_uses for {use}')
        if scope == 'own' and not r['permission_record'].strip():
            blocked.append('missing permission_record')


def check_handoff(path, plan, day, only=None):
    """Join the needs register to selected claims without touching unready files."""
    fields = 'id module object decision priority kind status evidence_ids summary next_action'.split()
    template = Path(__file__).resolve().parents[1]/'assets/needs.csv'
    seeds = {(r['module'], r['kind']): r['summary'] for _, r in records(template, fields)}
    required = set(seeds)
    needs = list(records(plan, fields))
    if only is not None:
        needs = [(k, r) for k, r in needs if r['module'].strip() == only]
        if not needs:
            raise ValueError(f'No needs for module {only!r}')
        required = {pair for pair in required if pair[0] == only}
    decisions, sources = {}, {}
    selected = {i.casefold() for _, row in needs for i in split_ids(row['evidence_ids'])}
    claims = {k.casefold(): r for k, r in records(path, EVIDENCE + ['category', 'accessed_date'])
              if k.casefold() in selected}
    root = path.parent.resolve()
    modules, hashes, blocked = {}, {}, []
    for key, row in needs:
        module, kind, status = (row[x].strip() for x in ('module', 'kind', 'status'))
        if not module or status not in ('ready', 'gap', 'conflict', 'na') or kind not in KINDS:
            raise ValueError(f'{key} check module, status and kind')
        required.discard((module, kind))
        group = modules.setdefault(module, dict(ready=[], gaps=[], na=[]))
        issues = []
        if row['priority'].strip() not in ('high', 'normal', 'low'):
            issues.append('check priority')
        for field in ('object', 'decision', 'summary'):
            if not row[field].strip():
                issues.append(f'missing {field}')
        if status != 'gap' and row['summary'].strip() == seeds.get((module, kind)):
            issues.append('replace template summary with a finding or reason')
        ids = split_ids(row['evidence_ids'])
        if status in ('gap', 'conflict'):
            issues.append(status)
            if not row['next_action'].strip():
                issues.append('missing next_action')
        if status == 'conflict' and len({i.casefold() for i in ids if i}) < 2:
            issues.append('cite both conflicting claims')
        if status == 'ready' and not ids:
            issues.append('missing evidence')
        for i in ids:
            r = claims.get(i.casefold())
            if not r:
                issues.append(f'unresolved evidence ID {i}')
            elif status == 'ready':
                issues.extend(f'{i} {msg}' for msg in handoff_issues(root, r, kind, day, hashes))
        group['gaps' if issues else status].append(key)
        if issues:
            blocked.append(f'{module}/{key}: ' + ', '.join(issues))
        elif only and status == 'ready':
            decisions[key] = {k: row[k].strip() for k in ('kind', 'object', 'decision', 'summary')}
            decisions[key]['sources'] = [claims[i.casefold()]['id'].strip() for i in ids]
            for i in ids:
                source = claims[i.casefold()]
                keys = DISPLAY_FIELDS + ['source_uri', 'claim', 'permitted_uses']
                sources[source['id'].strip()] = {k: source[k].strip() for k in keys if source.get(k, '').strip()}
    for module, kind in sorted(required):
        blocked.append(f'{module} missing {kind} need')
    if only is None and not any(g['ready'] for g in modules.values()):
        blocked.append('No ready needs')
    report = dict(as_of=day.isoformat(), modules=modules, blocked=blocked,
                  scope='Declared needs only. Verify authority, sufficiency and rights for each use.')
    if only:
        report.update(decisions=decisions, sources=sources, scope='Selected module only. Check each material use.')
    return report


def handoff_issues(root, r, kind, day, hashes):
    """Check one claim for one purpose. The same reference can fail as a material."""
    issues = []
    for field in ('object', 'category', 'source_uri', 'author', 'claim', 'confidence'):
        if not r[field].strip():
            issues.append(f'missing {field}')
    if r['confidence'].strip().casefold() in ('unknown', 'uncertain', 'unverified', 'conflict'):
        issues.append('unconfirmed evidence')
    category = r['category'].strip().lower()
    current = category in OFFICIAL
    if kind == 'current' and not current:
        issues.append('expected chart, navigation or operations')
    if category == 'video' and not re.search(r'\b\d+:[0-5]\d\b', r.get('view_or_page', '')):
        issues.append('missing video timestamp')
    issues.extend(date_issues(r, day, current))
    try:
        check_permissions(r, [], issues, 'author' if kind == 'material' else None)
    except ValueError:
        issues.append('invalid use_scope')
    if not issues:
        state = lookup_file(root, r, hashes)
        if state != 'verified' and (state != 'metadata_only' or kind == 'material'):
            issues.append(f'local file {state}')
    return issues


def date_issues(r, day, current):
    """Use the same verified interval for official records in lookup and handoff."""
    issues = []
    try:
        accessed = iso_date(r.get('accessed_date', '').strip())
        if accessed > date.today():
            issues.append('future access date')
        if current:
            if not r.get('method', '').strip():
                issues.append('missing currency review method')
            published = iso_date(r.get('published_date', '').strip())
            if published > min(day, accessed):
                issues.append('publication after target or access')
        start, end = r['effective_from'].strip(), r.get('effective_to', '').strip()
        if current and not end:
            end = r.get('verified_through', '').strip()
            if iso_date(end) > accessed:
                issues.append('verification after access')
        if (current or start or end) and not (iso_date(start) <= day <= iso_date(end)):
            issues.append('outside validity window')
    except ValueError:
        issues.append('missing or invalid access, publication or validity dates')
    return issues


def audit(path, related=(), *, find=None, assets=(), use=None, as_of=None, handoff=None, module=None):
    if module is not None and handoff is None:
        raise ValueError('Use --module with --handoff')
    if handoff is not None:
        if find is not None or related or assets or use is not None or not as_of:
            raise ValueError('Use --handoff alone with --as-of')
        return check_handoff(path, Path(handoff), iso_date(as_of), module)
    if find is not None:
        find = find.strip().casefold()
        if not find or related or assets:
            raise ValueError('Use --find with nonempty text and without linked tables')
    if (assets and (related or use not in USES)) or (not assets and use is not None):
        raise ValueError('Use --assets together with --use and without --related')
    day = iso_date(as_of) if as_of is not None else None
    windows = 0
    ids, review, blocked = set(), [], []
    links, materials = [], set()
    count = sum(read_links(Path(p), links, materials, blocked, bool(assets)) for p in (assets or related))
    selected = {key.casefold() for key, _ in links}
    root, hashes, matches = path.parent.resolve(), {}, []
    for k, r in records(path, EVIDENCE):
        ids.add(k.casefold())
        if assets and k.casefold() not in selected:
            continue
        if find and not any(find in r.get(field, '').casefold() for field in SEARCH_FIELDS):
            continue
        material = bool(assets) and k.casefold() in materials
        before = len(blocked)
        for field in ('object', 'source_uri', 'author', 'claim', 'confidence'):
            if not r[field].strip():
                issues = blocked if material and field in ('author', 'source_uri') else review
                issues.append(f'{k} missing {field}')
        start, end = r['effective_from'].strip(), r.get('effective_to', '').strip()
        if not (r['capture_date'].strip() or start):
            review.append(f'{k} period not evidenced')
        if day and r.get('category', '').strip().lower() in OFFICIAL:
            errors = date_issues(r, day, True)
            blocked.extend(f'{k} {issue}' for issue in errors)
            windows += int(bool(start and (end or r.get('verified_through', '').strip())))
        elif day and not (start or end):
            review.append(f'{k} no effective window, currency unconfirmed on {day}')
        elif day:
            windows += 1
            if not start or not end:
                blocked.append(f'{k} incomplete validity window')
            elif not iso_date(start) <= day <= iso_date(end):
                blocked.append(f'{k} outside validity window on {day}')
        notes, denied = [], []
        check_permissions(r, notes, denied, use if material else None)
        review.extend(f'{k} {issue}' for issue in notes)
        blocked.extend(f'{k} {issue}' for issue in denied)
        state = 'quarantined' if len(blocked) > before else lookup_file(root, r, hashes)
        if state not in ('verified', 'metadata_only', 'unhashed', 'quarantined'):
            if not find and not assets and r['sha256'].strip():
                issue = 'source checksum changed' if state == 'changed' else 'local file not found within ledger folder'
                raise ValueError(f'{k} {issue}')
            blocked.append(f'{k} local file {state}')
        if find:
            match = {field: r[field].strip() for field in DISPLAY_FIELDS if r.get(field, '').strip()}
            claim = ' '.join(r['claim'].split())
            match.update(claim=claim[:160] + ('...' if len(claim) > 160 else ''), file_state=state)
            matches.append(match)
    if not ids and not find:
        raise ValueError('Empty evidence ledger')
    for key, where in links:
        if key.casefold() not in ids:
            blocked.append(f'{where} unresolved evidence ID {key}')
    result = dict(records=len(ids), review=review, blocked=blocked,
                  scope='Record completeness only. Verify terms and final asset inventory manually.')
    if find:
        result.update(matches=matches, scope='Matches only. Verify dates, provenance, accuracy and rights for this use.')
    if related or assets:
        result['related_rows'] = count
    if assets:
        result.update(use=use, materials=len(materials), scope='Declared inputs only. Confirm grants and inventory independently.')
    if day:
        result.update(as_of=as_of, windows_checked=windows)
    return result


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('csv', type=Path)
    mode = p.add_mutually_exclusive_group()
    mode.add_argument('--related', type=Path, action='append', default=[], metavar='TABLE.csv',
                      help='Audit the whole ledger and resolve linked IDs. Repeat for more tables.')
    mode.add_argument('--find', metavar='TEXT', help='Find a case-insensitive substring locally. '
                      'Check files and rights fields for matches only.')
    mode.add_argument('--assets', action='append', default=[], type=Path, metavar='TABLE.csv',
                      help='Check material_ids and supporting evidence for selected assets. Repeatable.')
    mode.add_argument('--handoff', type=Path, metavar='NEEDS.csv',
                      help='Check planned coverage and linked evidence for --as-of')
    p.add_argument('--module', help='Limit --handoff to one module and return its ready decisions and sources')
    p.add_argument('--use', choices=USES, help='Required intended use for --assets')
    p.add_argument('--as-of', metavar='YYYY-MM-DD', help='Check declared effective windows inclusively')
    a = p.parse_args()
    try:
        result = audit(a.csv, a.related, find=a.find, assets=a.assets, use=a.use, as_of=a.as_of,
                       handoff=a.handoff, module=a.module)
    except (ValueError, OSError, csv.Error) as exc:
        p.error(str(exc))
    print(json.dumps(result, ensure_ascii=False, indent=2))
    if result['blocked']:
        raise SystemExit(1)
