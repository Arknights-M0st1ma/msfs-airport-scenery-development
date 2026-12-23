"""Check a single built scenery directory and optionally create a verified local ZIP."""
import argparse
import hashlib
import json
from pathlib import Path, PurePosixPath
import xml.etree.ElementTree as ET
from zipfile import BadZipFile, ZipFile, ZIP_DEFLATED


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


def inspect(root, report=None, version=None, expected=(), package_id=None):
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
    if package_id is not None:
        require(root.name==package_id, f'Unexpected package folder {root.name}, expected {package_id}')
        # Some Community packages have no content history. Check it when present.
        histories=[k for k in listed if k.endswith('/contenthistory.json') or k=='contenthistory.json']
        for k in histories:
            require(k==f'contentinfo/{package_id.casefold()}/contenthistory.json',
                    f'Unexpected ContentHistory path: {k}')
            record=json.loads(files[k].read_text(encoding='utf-8-sig'))
            require(record.get('package-name')==package_id, f'ContentHistory ID mismatch: {k}')
        if 'total_package_size' in manifest:
            size=str(manifest['total_package_size'])
            require(size.isdecimal() and int(size)==sum(entry['size'] for entry in layout['content']),
                    'total_package_size differs from layout payload')
    for name in expected:
        key=clean(name).casefold()
        require(key in listed and files[key].stat().st_size>0, 'Missing required output: '+key)
    return root, sorted(files.values()), manifest['package_version']


def compare_zip(root, files, archive):
    """Single-directory distribution only. Compare bytes without extracting or running files."""
    required={root.name+'/'+p.relative_to(root).as_posix():p for p in files}
    folders={parent.as_posix() for k in required for parent in PurePosixPath(k).parents}
    seen=set()
    with ZipFile(archive) as z:
        for member in z.infolist():
            key=clean(member.filename[:-1] if member.is_dir() else member.filename)
            require(key not in seen, f'Duplicate ZIP member: {key}')
            seen.add(key)
            require((member.external_attr >> 16) & 0o170000 != 0o120000, f'ZIP symlink: {key}')
            if member.is_dir():
                require(key in folders and member.file_size==0, f'Unexpected ZIP directory: {key}')
                continue
            source=required.pop(key,None)
            require(source and member.file_size==source.stat().st_size, f'Unexpected ZIP file or size: {key}')
            require(not member.flag_bits & 1, f'Encrypted ZIP member: {key}')
            with z.open(member) as packed, source.open('rb') as original:
                require(digest(packed)==digest(original), f'ZIP content differs: {key}')
    require(not required, f'Missing ZIP files: {list(required)[:4]}')
    with archive.open('rb') as f:
        return digest(f)


def pack(root, files, out):
    out = Path(out).resolve()
    require(out.suffix.lower()=='.zip' and root not in out.parents, 'Use a ZIP outside the package')
    sums = Path(str(out)+'.sha256')
    require(not out.exists() and not sums.exists(),'ZIP or digest already exists')
    contents = {clean(root.name+'/'+f.relative_to(root).as_posix()): f for f in files}
    with ZipFile(out,'x',compression=ZIP_DEFLATED,compresslevel=3) as z:
        for name, f in contents.items():
            z.write(f,name)
    sha=compare_zip(root,files,out)
    with sums.open('x',encoding='utf-8') as handle:
        handle.write(f'{sha}  {out.name}\n')
    return sha


if __name__ == '__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('package',type=Path)
    p.add_argument('--report',type=Path,help='SDK XML containing RPTError entries, if available')
    p.add_argument('--version')
    p.add_argument('--expect',action='append',default=[],help='Expected nonempty layout path. Repeat as needed.')
    p.add_argument('--package-id', help='Check Community folder, optional content history and payload total')
    actions=p.add_mutually_exclusive_group()
    actions.add_argument('--check-zip',type=Path, help='Compare existing single-directory ZIP with this exact folder')
    actions.add_argument('--zip',type=Path,help='New ZIP path, requires explicit version, report and expected output')
    a=p.parse_args()
    try:
        root,files,version=inspect(a.package,a.report,a.version,a.expect,a.package_id)
        result=dict(package=root.name,version=version,files=len(files),report_supplied=bool(a.report),
                    scope='Inventory only. Confirm SDK success, rights, runtime behavior and publication separately.')
        if a.check_zip:
            result['sha256']=compare_zip(root,files,a.check_zip)
        if a.zip:
            require(a.report and a.version and a.expect,'ZIP requires --report --version --expect')
            result['sha256']=pack(root,files,a.zip)
        print(json.dumps(result,ensure_ascii=False,indent=2))
    except (ValueError,KeyError,TypeError,OSError,ET.ParseError,BadZipFile,RuntimeError) as exc:
        p.error(str(exc))
