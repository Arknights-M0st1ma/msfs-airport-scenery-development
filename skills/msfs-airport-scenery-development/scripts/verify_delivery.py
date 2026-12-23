"""Read a frozen SHA256SUMS against a local release root, including optional artifacts."""
import argparse
import json
from pathlib import Path
import re
from zipfile import BadZipFile, ZipFile

from verify_package import clean, digest, require


def check(root, sums, expected=(), page_only=False, keep_txt=()):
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
    results, blocked = [], []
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
        if page_only and rel.lower().endswith('.zip'):
            with ZipFile(file) as z:
                for member in z.infolist():
                    if member.is_dir():
                        continue
                    path = rel + '/' + clean(member.filename)
                    if path.lower().endswith('.txt') and path not in allowed:
                        blocked.append('Review TXT in distribution: ' + path)
    return dict(files=results, blocked=blocked,
                scope='Listed file bytes only. Verify trust, archive members and applicability separately.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path)
    parser.add_argument('sums', type=Path)
    parser.add_argument('--expect', action='append', default=[], help='Required relative path, repeatable')
    parser.add_argument('--page-only', action='store_true', help='Flag TXT files inside listed distribution ZIPs')
    parser.add_argument('--keep-txt', action='append', default=[], help='Exact archive.zip/path/required.txt exception')
    args = parser.parse_args()
    try:
        result = check(args.root, args.sums, args.expect, args.page_only, args.keep_txt)
    except (OSError, ValueError, RuntimeError, BadZipFile) as exc:
        parser.error(str(exc))
    print(json.dumps(result, ensure_ascii=False, indent=2))
    raise SystemExit(1 if result['blocked'] else 0)
