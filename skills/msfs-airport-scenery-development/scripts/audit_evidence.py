"""Check provenance ledger completeness. Never infers permission or legal compliance."""
import argparse
import csv
import json
import hashlib
import re
from pathlib import Path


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


def audit(path, related=()):
    ids, review, blocked = set(), [], []
    with path.open(encoding='utf-8-sig', newline='') as f:
        reader=csv.DictReader(f)
        required='id object source_uri author claim confidence use_scope terms_uri permission_record attribution capture_date effective_from local_file sha256'.split()
        if not set(required).issubset(reader.fieldnames or []):
            raise ValueError('Use the supplied evidence.csv fields')
        if len(set(reader.fieldnames)) != len(reader.fieldnames):
            raise ValueError(f'{path} duplicate CSV header')
        for n,r in enumerate(reader,2):
            if None in r or None in r.values():
                raise ValueError(f'CSV row {n} has the wrong number of fields')
            k=r['id'].strip()
            if not k or k.casefold() in ids:
                raise ValueError(f'Missing or duplicate ID on row {n}')
            ids.add(k.casefold())
            for field in ('object','source_uri','author','claim','confidence'):
                if not r[field].strip():
                    review.append(f'{k} missing {field}')
            if not (r['capture_date'].strip() or r['effective_from'].strip()):
                review.append(f'{k} period not evidenced')
            scope=r['use_scope'].strip()
            if scope not in ('reference','own','dependency','licensed','unknown'):
                raise ValueError(f'{k} unknown use_scope enum')
            if scope=='unknown':
                blocked.append(f'{k} unknown rights, keep outside deliverables')
            if scope in ('licensed','dependency'):
                for field in ('terms_uri','permission_record','attribution'):
                    if not r[field].strip():
                        blocked.append(f'{k} missing {field}')
            if scope in ('reference','dependency'):
                review.append(f'{k} do not embed or redistribute')
            if r['sha256'].strip():
                rel=r['local_file'].strip()
                p=(path.parent/rel).resolve()
                if not rel or path.parent.resolve() not in p.parents or not p.is_file():
                    raise ValueError(f'{k} local file not found within ledger folder')
                h=hashlib.sha256()
                with p.open('rb') as stream:
                    for block in iter(lambda:stream.read(1048576), b''):
                        h.update(block)
                if h.hexdigest()!=r['sha256'].strip().lower():
                    raise ValueError(f'{k} source checksum changed')
    if not ids:
        raise ValueError('Empty evidence ledger')
    result = dict(records=len(ids),review=review,blocked=blocked,
                  scope='Record completeness only. Verify terms and final asset inventory manually.')
    if related:
        result['related_rows'] = sum(check_references(Path(p), ids, blocked) for p in related)
    return result


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('csv',type=Path)
    p.add_argument('--related', type=Path, action='append', default=[], metavar='TABLE.csv',
                   help='Resolve evidence_id or evidence_ids in a linked table. Repeat for more tables.')
    a=p.parse_args()
    try:
        result=audit(a.csv, a.related)
    except (ValueError,OSError,csv.Error) as exc:
        p.error(str(exc))
    print(json.dumps(result,ensure_ascii=False,indent=2))
    if result['blocked']:
        raise SystemExit(1)
