"""Read-only glTF 2.0 base-color UV check. No rendering or image decoding."""
import argparse
from heapq import nlargest
import json
import math
import os
import re
import stat
import struct
from pathlib import Path
from urllib.parse import unquote

from _inputs import read_json, require


class Unmeasured(Exception):
    """This source uses a representation this check does not decode."""


def entry(items, index):
    require(type(index) is int and 0 <= index < len(items), f'Invalid index {index}')
    return items[index]


def reject_link(path):
    info = path.lstat()
    require(not stat.S_ISLNK(info.st_mode) and not getattr(info, 'st_file_attributes', 0) & 1024,
            f'Link or reparse point not supported: {path}')


def models(folder):
    for child in sorted(folder.iterdir()):
        reject_link(child)
        if child.is_dir():
            yield from models(child)
        elif child.suffix.lower() in ('.gltf', '.glb'):
            yield child


def buffer_path(root, folder, uri):
    if not uri or uri.startswith('data:'):
        raise Unmeasured('absent or embedded buffer')
    name = unquote(uri, errors='strict').replace('\\', '/')
    require(not name.startswith('/') and not any(c in name for c in ':\0?#'),
            'Expected a local relative buffer URI')
    parts = list(folder.relative_to(root).parts)
    for part in name.split('/'):
        if part == '..':
            require(parts, 'Buffer outside scan root')
            parts.pop()
        elif part not in ('', '.'):
            # Windows moved the reserved-name test from pathlib to os.path in Python 3.13.
            if os.name == 'nt':
                reserved = os.path.isreserved(part) if hasattr(os.path, 'isreserved') else Path(part).is_reserved()
                require(not reserved, 'Unsafe buffer name')
            require(not part.endswith((' ', '.')), 'Unsafe buffer name')
            parts.append(part)
    target = root
    for part in parts:
        target = target/part
        reject_link(target)
    require(target.is_file(), 'Expected a local buffer file')
    return target


def accessor(doc, index, kind, buffers):
    a = entry(doc['accessors'], index)
    if 'sparse' in a or 'bufferView' not in a:
        raise Unmeasured('sparse or implicit accessor')
    view = entry(doc['bufferViews'], a['bufferView'])
    if 'EXT_meshopt_compression' in view.get('extensions', {}):
        raise Unmeasured('meshopt')
    count, component = a['count'], a['componentType']
    require(a['type'] == kind and type(count) is int and count > 0, f'Invalid {kind} accessor')
    if kind == 'VEC2':
        if component not in (5121, 5123, 5126):
            raise Unmeasured('UV component type')
        require((component != 5126) == a.get('normalized', False), 'Invalid UV normalization')
    else:
        require(component in (5121, 5123, 5125) and not a.get('normalized'), 'Invalid index component')
    # Uniform normalization of unsigned UVs preserves zero signed area exactly.
    fmt = {5121:'B', 5123:'H', 5125:'I', 5126:'f'}[component]
    unpack = struct.Struct('<'+fmt*(2 if kind == 'VEC2' else 1))
    stride = view.get('byteStride', unpack.size)
    start, offset, length = view.get('byteOffset', 0), a.get('byteOffset', 0), view['byteLength']
    require(all(type(n) is int and n >= 0 for n in (start, offset, stride, length))
            and stride >= unpack.size and offset + (count-1)*stride + unpack.size <= length,
            'Accessor exceeds buffer view')
    data = entry(buffers, view['buffer'])
    if data is None:
        raise Unmeasured('embedded buffer')
    require(start + length <= len(data), 'Buffer view exceeds buffer')
    return [unpack.unpack_from(data, start+offset+i*stride) for i in range(count)]


def measure(doc, primitive, buffers):
    if primitive.get('mode', 4) != 4:
        raise Unmeasured('not TRIANGLES')
    if 'KHR_draco_mesh_compression' in primitive.get('extensions', {}):
        raise Unmeasured('Draco')
    if isinstance(primitive.get('extras'), dict) and 'ASOBO_primitive' in primitive['extras']:
        raise Unmeasured('Packed primitive offsets require a package reader')
    if 'material' not in primitive:
        return dict(status='no_material')
    material = entry(doc['materials'], primitive['material'])
    tex = material.get('pbrMetallicRoughness', {}).get('baseColorTexture')
    if tex is None:
        return dict(status='no_base_color_texture')
    entry(doc['textures'], tex['index'])
    transform = tex.get('extensions', {}).get('KHR_texture_transform', {})
    layer = transform.get('texCoord', tex.get('texCoord', 0))
    require(type(layer) is int and layer >= 0, 'Invalid texCoord')
    name = 'TEXCOORD_'+str(layer)
    attrs = primitive['attributes']
    if name not in attrs:
        return dict(status='missing_uv', uv=name)
    uv = accessor(doc, attrs[name], 'VEC2', buffers)
    require(len(uv) == entry(doc['accessors'], attrs['POSITION'])['count'], 'UV vertex count mismatch')
    require(all(math.isfinite(u) and math.isfinite(v) for u,v in uv), 'Nonfinite UV')
    if 'indices' in primitive:
        indices = [t[0] for t in accessor(doc, primitive['indices'], 'SCALAR', buffers)]
    else:
        indices = range(len(uv))
    require(len(indices) % 3 == 0 and max(indices) < len(uv), 'Malformed triangle list')
    sx, sy = transform.get('scale', (1, 1))
    require(math.isfinite(sx) and math.isfinite(sy), 'Invalid texture transform scale')
    if sx == 0 or sy == 0:
        uv = [(0 if sx == 0 else x, 0 if sy == 0 else y) for x,y in uv]
    zero = point = 0
    for i in range(0, len(indices), 3):
        a,b = uv[indices[i]]
        c,d = uv[indices[i+1]]
        e,f = uv[indices[i+2]]
        if (c-a)*(f-b) == (d-b)*(e-a):
            zero += 1
            point += int(a == c == e and b == d == f)
    n = len(indices)//3
    return dict(status='measured', uv=name, triangles=n, zero_uv=zero, point_uv=point, ratio=zero/n)


def inspect_file(path, root):
    if path.suffix.lower() == '.glb':
        return [dict(status='skipped', reason='GLB')]
    doc = read_json(path)
    require(doc['asset']['version'] == '2.0', 'Expected glTF 2.0')
    buffers = []
    for buf in doc.get('buffers', []):
        try:
            target = buffer_path(root, path.parent, buf.get('uri'))
        except Unmeasured:
            buffers.append(None)
            continue
        require(target.stat().st_size == buf['byteLength'], 'Buffer length mismatch')
        buffers.append(target.read_bytes())
    rows = []
    for i, mesh in enumerate(doc.get('meshes', [])):
        for j, p in enumerate(mesh['primitives']):
            try:
                row = measure(doc, p, buffers)
            except Unmeasured as error:
                row = dict(status='skipped', reason=str(error))
            rows.append(dict(mesh=i, primitive=j, material=p.get('material'),
                             vertex_color='COLOR_0' in p.get('attributes', {}), **row))
    return rows or [dict(status='skipped', reason='no primitives')]


def totals(rows):
    counts = {k:sum(r['status'] == k for r in rows) for k in
              ('measured', 'no_material', 'no_base_color_texture', 'missing_uv', 'skipped')}
    for key in ('triangles', 'zero_uv', 'point_uv'):
        counts[key] = sum(r.get(key, 0) for r in rows)
    n = counts['triangles']
    return dict(counts, ratio=counts['zero_uv']/n if n else None,
                flagged=sum(bool(r.get('flags')) for r in rows),
                blocked=sum(bool(r.get('blocked')) for r in rows))


def audit(path, max_ratio=None, require_base_color=False):
    require(max_ratio is None or 0 <= max_ratio <= 1, 'Use a fraction in [0,1] for --max-ratio')
    path = Path(path)
    require(not str(path).startswith(('\\\\', '//')), 'Use a local model path')
    reject_link(path)
    path = path.resolve(strict=True)
    root = path if path.is_dir() else path.parent
    files, lods, rows = [], {}, []
    for f in models(path) if path.is_dir() else [path]:
        name = f.relative_to(root).as_posix()
        require(f.suffix.lower() in ('.gltf', '.glb'), 'Expected glTF or model directory')
        match = re.search(r'_LOD(\d+)$', f.stem, re.I)
        lod = str(int(match[1])) if match else 'unassigned'
        try:
            primitives = inspect_file(f, root)
        except (ValueError, TypeError, KeyError, OSError, AttributeError, OverflowError) as error:
            raise ValueError(f'{name}: {error}') from error
        for p in primitives:
            status = p['status']
            flags = [] if status == 'measured' else [status]
            if p.get('zero_uv'):
                flags.append('zero_uv')
            p['flags'] = flags
            p['blocked'] = ((require_base_color and status != 'measured')
                            or (max_ratio is not None and (status in ('skipped', 'missing_uv')
                                                           or p.get('ratio', 0) > max_ratio)))
        files.append(dict(file=name, lod=lod, summary=totals(primitives), primitives=primitives))
        lods.setdefault(lod, []).extend(primitives)
        rows.extend(primitives)
    require(files, 'No glTF or GLB files found')
    summary = totals(rows)
    failed = bool(summary['blocked'] or (max_ratio is not None and not summary['measured']))
    return dict(file_count=len(files), summary=summary, failed=failed, files=files,
                lods={k:totals(v) for k, v in sorted(lods.items())},
                scope='Source base-color UV only. LOD from filename. Check images, XML, compiled quantization and appearance separately.')


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('path', type=Path)
    p.add_argument('--max-ratio', type=float, help='Fail above this per-primitive zero-area fraction (0..1), or if UV is unmeasured')
    p.add_argument('--require-base-color', action='store_true', help='Require measurable base-color UV on every primitive')
    p.add_argument('--summary', action='store_true', help='Replace per-file records with up to five flagged locations, blocked first')
    args = p.parse_args()
    try:
        report = audit(args.path, args.max_ratio, args.require_base_color)
    except (ValueError, OSError, RuntimeError) as exc:
        p.error(str(exc))
    if args.summary:
        flagged = (f for f in report.pop('files') if f['summary']['flagged'])
        report['flagged_examples'] = []
        for f in nlargest(5, flagged, key=lambda item: item['summary']['blocked']):
            rows = (row for row in f['primitives'] if row['flags'])
            example = max(rows, key=lambda row: row['blocked'])
            report['flagged_examples'].append(dict(example, file=f['file']))
    print(json.dumps(report, indent=2, ensure_ascii=False))
    if report['failed']:
        raise SystemExit(1)
