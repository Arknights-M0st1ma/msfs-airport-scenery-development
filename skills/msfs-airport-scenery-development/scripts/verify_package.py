"""Check a single built scenery directory and optionally create a verified local ZIP."""
import argparse
import hashlib
import json
from pathlib import Path, PurePosixPath
import xml.etree.ElementTree as ET
from zipfile import ZipFile, ZIP_DEFLATED


def require(ok, msg):
    if not ok:
        raise ValueError(msg)


def digest(stream):
    h = hashlib.sha256()
    for chunk in iter(lambda: stream.read(1024*1024), b''):
        h.update(chunk)
    return h.hexdigest()


def clean(path):
    parts = path.replace('\\','/').split('/')
    require(all(p not in ('','.','..') and ':' not in p and p==p.strip() and
                not p.endswith('.') for p in parts), f'Invalid package path: {path}')
    return PurePosixPath(*parts).as_posix()


def inspect(root, report=None, version=None, expected=()):
    root = Path(root).resolve(strict=True)
    require(root.is_dir(), 'Expected package folder')
    if report:
        tree = ET.parse(report)
        require(not any(n.tag.split('}')[-1].lower()=='rpterror' for n in tree.iter()),
                'SDK error report contains RPTError')
    files = {}
    for f in root.rglob('*'):
        require(not f.is_symlink() and root in f.resolve().parents, f'Unsafe package entry: {f}')
        if f.is_file():
            rel = clean(f.relative_to(root).as_posix())
            require(rel.casefold() not in files, f'Case collision: {rel}')
            files[rel.casefold()] = f
    manifest = json.loads(files['manifest.json'].read_text(encoding='utf-8-sig'))
    layout = json.loads(files['layout.json'].read_text(encoding='utf-8-sig'))
    require(manifest.get('content_type')=='SCENERY' and manifest.get('package_version'), 'Missing scenery version/type')
    require(manifest.get('export_type','Community')=='Community', 'Not a Community export')
    if version is not None:
        require(manifest['package_version']==version,'Wrong package version')
    listed = set()
    for entry in layout['content']:
        key = clean(entry['path']).casefold()
        require(key not in listed and key not in ('layout.json','manifest.json'), f'Duplicate or reserved path: {key}')
        listed.add(key)
        require(key in files and type(entry['size']) is int and
                entry['size']==files[key].stat().st_size, f'Missing or wrong size: {key}')
    require(listed and listed==set(files)-{'manifest.json','layout.json'},
            'Unexpected files outside layout: '+str(sorted(set(files)-listed-{'manifest.json','layout.json'})[:10]))
    for name in expected:
        key=clean(name).casefold()
        require(key in listed and files[key].stat().st_size>0, 'Missing required output: '+key)
    return root, sorted(files.values()), manifest['package_version']


def pack(root, files, out):
    out = Path(out).resolve()
    require(out.suffix.lower()=='.zip' and root not in out.parents, 'Use a ZIP outside the package')
    sums = Path(str(out)+'.sha256')
    require(not out.exists() and not sums.exists(),'ZIP or digest already exists')
    contents = {clean(root.name+'/'+f.relative_to(root).as_posix()): f for f in files}
    with ZipFile(out,'x',compression=ZIP_DEFLATED,compresslevel=3) as z:
        for name, f in contents.items():
            z.write(f,name)
    with ZipFile(out) as z:
        require(len(z.namelist())==len(contents) and set(z.namelist())==set(contents), 'ZIP inventory mismatch')
        for name, f in contents.items():
            with z.open(name) as member, f.open('rb') as original:
                require(digest(member)==digest(original),f'ZIP mismatch: {name}')
    with out.open('rb') as stream:
        sha = digest(stream)
    with sums.open('x',encoding='utf-8') as handle:
        handle.write(f'{sha}  {out.name}\n')
    return sha


if __name__ == '__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('package',type=Path)
    p.add_argument('--report',type=Path,help='SDK XML containing RPTError entries, if available')
    p.add_argument('--version')
    p.add_argument('--expect',action='append',default=[],help='Expected nonempty layout path. Repeat as needed.')
    p.add_argument('--zip',type=Path,help='New ZIP path, requires explicit version, report and expected output')
    a=p.parse_args()
    try:
        root,files,version=inspect(a.package,a.report,a.version,a.expect)
        result=dict(package=root.name,version=version,files=len(files),report_supplied=bool(a.report),
                    scope='Inventory only. Confirm SDK success, rights, runtime behavior and publication separately.')
        if a.zip:
            require(a.report and a.version and a.expect,'ZIP requires --report --version --expect')
            result['sha256']=pack(root,files,a.zip)
        print(json.dumps(result,ensure_ascii=False,indent=2))
    except (ValueError,KeyError,TypeError,OSError,ET.ParseError) as exc:
        p.error(str(exc))
