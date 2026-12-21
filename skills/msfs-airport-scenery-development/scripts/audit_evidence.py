"""Check provenance ledger completeness. Never infers permission or legal compliance."""
import argparse
import csv
import json
import hashlib
from pathlib import Path


def audit(path):
    ids, review, blocked = set(), [], []
    with path.open(encoding='utf-8-sig', newline='') as f:
        reader=csv.DictReader(f)
        required='id object source_uri author claim confidence use_scope terms_uri permission_record attribution capture_date effective_from local_file sha256'.split()
        if not set(required).issubset(reader.fieldnames or []):
            raise ValueError('Use the supplied evidence.csv fields')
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
    return dict(records=len(ids),review=review,blocked=blocked,
                scope='Record completeness only. Verify terms and final asset inventory manually.')


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('csv',type=Path)
    a=p.parse_args()
    try:
        result=audit(a.csv)
    except (ValueError,OSError,csv.Error) as exc:
        p.error(str(exc))
    print(json.dumps(result,ensure_ascii=False,indent=2))
    if result['blocked']:
        raise SystemExit(1)
