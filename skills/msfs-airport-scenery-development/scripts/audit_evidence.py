"""Audit or search a local evidence ledger. Verify suitability and permission separately."""
import argparse
import csv
import hashlib
import json
import re
import stat
from pathlib import Path


SEARCH_FIELDS = 'id object claim view_or_page author source_uri local_file sha256'.split()
DISPLAY_FIELDS = ('id object view_or_page capture_date published_date effective_from effective_to period '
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
    """Inspect only local cache entries during a search."""
    name = row['local_file'].strip()
    expected = row['sha256'].strip().lower()
    if not name:
        return 'missing' if expected else 'metadata_only'
    file = root / name
    if not file.is_relative_to(root) or '..' in file.parts or name.startswith(('\\\\', '//')):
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


def check_references(path, ids, blocked):
    """Resolve source IDs only. Permission for the intended use needs separate review."""
    count = 0
    with path.open(encoding='utf-8-sig', newline='') as f:
        rows = csv.reader(f, strict=True)
        names = next(rows, [])
        if len(set(names)) != len(names):
            raise ValueError(f'{path} duplicate CSV header')
        keys = [k for k in ('asset_id', 'facility_id', 'id') if k in names]
        refs = [k for k in ('evidence_id', 'evidence_ids') if k in names]
        if not keys or not refs:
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
            sources = [part.strip() for k in refs if row[k].strip()
                       for part in re.split(r'[;,|]', row[k])]
            if not sources or not all(sources):
                blocked.append(f'{where} missing evidence ID')
            for source in sources:
                if source and source.casefold() not in ids:
                    blocked.append(f'{where} unresolved evidence ID {source}')
    if not count:
        raise ValueError(f'{path} empty related table')
    return count


def audit(path, related=(), *, find=None):
    if find is not None:
        find = find.strip().casefold()
        if not find or related:
            raise ValueError('Use --find with nonempty text and without --related')
    ids, review, blocked = set(), [], []
    root, hashes, matches = path.parent.resolve(), {}, []
    with path.open(encoding='utf-8-sig', newline='') as f:
        reader = csv.DictReader(f)
        required = ('id object source_uri author claim confidence use_scope terms_uri permission_record '
                    'attribution capture_date effective_from local_file sha256').split()
        if not set(required).issubset(reader.fieldnames or []):
            raise ValueError('Use the supplied evidence.csv fields')
        if len(set(reader.fieldnames)) != len(reader.fieldnames):
            raise ValueError(f'{path} duplicate CSV header')
        for n, r in enumerate(reader, 2):
            if None in r or None in r.values():
                raise ValueError(f'CSV row {n} has the wrong number of fields')
            k = r['id'].strip()
            if not k or k.casefold() in ids:
                raise ValueError(f'Missing or duplicate ID on row {n}')
            ids.add(k.casefold())
            if find and not any(find in r.get(field, '').casefold() for field in SEARCH_FIELDS):
                continue
            for field in ('object', 'source_uri', 'author', 'claim', 'confidence'):
                if not r[field].strip():
                    review.append(f'{k} missing {field}')
            if not (r['capture_date'].strip() or r['effective_from'].strip()):
                review.append(f'{k} period not evidenced')
            scope = r['use_scope'].strip()
            if scope not in ('reference', 'own', 'dependency', 'licensed', 'unknown'):
                raise ValueError(f'{k} unknown use_scope enum')
            if scope == 'unknown':
                blocked.append(f'{k} unknown rights, keep outside deliverables')
            if scope in ('licensed', 'dependency'):
                for field in ('terms_uri', 'permission_record', 'attribution'):
                    if not r[field].strip():
                        blocked.append(f'{k} missing {field}')
            if scope in ('reference', 'dependency'):
                review.append(f'{k} do not embed or redistribute')
            if find:
                state = lookup_file(root, r, hashes)
                if state not in ('verified', 'metadata_only', 'unhashed'):
                    blocked.append(f'{k} local file {state}')
                match = {field: r[field].strip() for field in DISPLAY_FIELDS if r.get(field, '').strip()}
                claim = ' '.join(r['claim'].split())
                match.update(claim=claim[:160] + ('...' if len(claim) > 160 else ''), file_state=state)
                matches.append(match)
            elif r['sha256'].strip():
                rel = r['local_file'].strip()
                file = (root / rel).resolve()
                if not rel or root not in file.parents or not file.is_file():
                    raise ValueError(f'{k} local file not found within ledger folder')
                if checksum(file, hashes) != r['sha256'].strip().lower():
                    raise ValueError(f'{k} source checksum changed')
    if not ids and not find:
        raise ValueError('Empty evidence ledger')
    result = dict(records=len(ids), review=review, blocked=blocked,
                  scope='Record completeness only. Verify terms and final asset inventory manually.')
    if find:
        result.update(matches=matches, scope='Matches only. Verify dates, provenance, accuracy and rights for this use.')
    if related:
        result['related_rows'] = sum(check_references(Path(p), ids, blocked) for p in related)
    return result


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('csv', type=Path)
    mode = p.add_mutually_exclusive_group()
    mode.add_argument('--related', type=Path, action='append', default=[], metavar='TABLE.csv',
                      help='Resolve evidence_id or evidence_ids in a linked table. Repeat for more tables.')
    mode.add_argument('--find', metavar='TEXT', help='Find a case-insensitive substring locally. '
                      'Check files and rights fields for matches only.')
    a = p.parse_args()
    try:
        result = audit(a.csv, a.related, find=a.find)
    except (ValueError, OSError, csv.Error) as exc:
        p.error(str(exc))
    print(json.dumps(result, ensure_ascii=False, indent=2))
    if result['blocked']:
        raise SystemExit(1)
