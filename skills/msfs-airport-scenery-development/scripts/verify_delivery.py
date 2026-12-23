"""Read a frozen SHA256SUMS against a local release root, including optional artifacts."""
import argparse
import json
from pathlib import Path
import re
from zipfile import BadZipFile, ZipFile

from verify_package import clean, digest, zip_members

from _inputs import require


def check(root, sums, expected=(), page_only=False, keep_txt=(), require_member=()):
    root = Path(root).resolve(strict=True)
    require(root.is_dir(), 'Expected release directory')
    entries = {}
    for n, line in enumerate(Path(sums).read_text(encoding='utf-8-sig').splitlines(), 1):
        if not line.strip():
            continue
        match = re.fullmatch(r'([a-fA-F0-9]{64}) [ *](.+)', line)
        require(match, f'Expected SHA-256, two spaces or space-star and relative path on line {n}')
        rel = clean(match[2])
        require(rel.casefold() not in entries, f'Duplicate path: {rel}')
        entries[rel.casefold()] = (rel, match[1].lower())
    require(entries, 'Empty digest list')
    require(page_only or not keep_txt, '--keep-txt requires --page-only')
    allowed = {clean(p) for p in keep_txt}
    require(all(p.lower().endswith('.txt') for p in allowed), 'Expected .txt for --keep-txt')
    needed = allowed | {clean(p) for p in require_member}
    require(all('.zip/' in p.lower() for p in needed), 'Expected archive.zip/path for required members')
    results, blocked, verified = [], [], []
    for required in expected:
        if clean(required).casefold() not in entries:
            blocked.append('Not in digest list: ' + required)
    for rel, frozen in entries.values():
        file = root / rel
        require(root in file.resolve().parents, 'Outside release directory: ' + rel)
        if not file.is_file():
            blocked.append('Missing file: ' + rel)
            continue
        with file.open('rb') as stream:
            actual = digest(stream)
        results.append(dict(path=rel, size=file.stat().st_size, expected=frozen, actual=actual))
        if actual != frozen:
            blocked.append('SHA-256 mismatch: ' + rel)
            continue
        if rel.lower().endswith('.zip'):
            with ZipFile(file) as z:
                for name, member in zip_members(z):
                    if member.is_dir():
                        continue
                    path = rel + '/' + name
                    if path in needed and member.file_size:
                        with z.open(member) as stream:
                            verified.append(dict(path=path, sha256=digest(stream)))
                        needed.remove(path)
                    if page_only and path.lower().endswith('.txt') and path not in allowed:
                        blocked.append('Review TXT in distribution: ' + path)
    blocked.extend('Missing or empty ZIP member: ' + p for p in sorted(needed))
    return dict(files=results, verified_members=verified, blocked=blocked,
                scope='Listed bytes, ZIP names and requested members. Review inventory, trust and rights separately.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path)
    parser.add_argument('sums', type=Path)
    parser.add_argument('--expect', action='append', default=[], help='Required relative path, repeatable')
    parser.add_argument('--page-only', action='store_true', help='Flag TXT files inside listed distribution ZIPs')
    parser.add_argument('--keep-txt', action='append', default=[], help='Require and allow this nonempty archive.zip/path.txt with --page-only')
    parser.add_argument('--require-member', action='append', default=[], help='Required nonempty archive.zip/path, exact and repeatable')
    args = parser.parse_args()
    try:
        result = check(args.root, args.sums, args.expect, args.page_only, args.keep_txt, args.require_member)
    except (OSError, ValueError, RuntimeError, BadZipFile) as exc:
        parser.error(str(exc))
    print(json.dumps(result, ensure_ascii=False, indent=2))
    raise SystemExit(1 if result['blocked'] else 0)
