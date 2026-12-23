"""Measure named rigid jetway parts in source glTF. Run once per design, with all LODs."""
import argparse
import json
import math
from pathlib import Path
import struct

from audit_uv import Unmeasured, accessor, buffer_path, entry, reject_link, require


def numbers(values, count):
    require(len(values) == count and all(type(x) in (float, int) and math.isfinite(x) for x in values),
            f'Expected {count} finite numbers')
    return values


def transform(node, points):
    """Apply local scale, unit quaternion and translation to reach the parent frame."""
    if 'matrix' in node or 'skin' in node or 'EXT_mesh_gpu_instancing' in node.get('extensions', {}):
        raise Unmeasured('Expected rigid TRS on the measurement path')
    t = numbers(node.get('translation', (0, 0, 0)), 3)
    s = numbers(node.get('scale', (1, 1, 1)), 3)
    x, y, z, w = numbers(node.get('rotation', (0, 0, 0, 1)), 4)
    require(min(s) > 0 and abs(x*x+y*y+z*z+w*w-1) < 1e-5, 'Invalid scale or rotation')
    rows = ((1-2*(y*y+z*z), 2*(x*y-z*w), 2*(x*z+y*w)),
            (2*(x*y+z*w), 1-2*(x*x+z*z), 2*(y*z-x*w)),
            (2*(x*z-y*w), 2*(y*z+x*w), 1-2*(x*x+y*y)))
    return [numbers(tuple(t[i]+sum(a*b*c for a,b,c in zip(row, s, p))
                          for i,row in enumerate(rows)), 3) for p in points]


def vertices(doc, buffers, p):
    if p.get('mode', 4) != 4 or 'targets' in p or 'KHR_draco_mesh_compression' in p.get('extensions', {}):
        raise Unmeasured('Expected rigid, uncompressed TRIANGLES')
    if 'ASOBO_primitive' in p.get('extras', {}):
        raise Unmeasured('Packed primitive offsets require a package reader')
    a = entry(doc['accessors'], p['attributes']['POSITION'])
    if ('sparse' in a or 'bufferView' not in a or a['componentType'] != 5126 or
            a['type'] != 'VEC3' or a.get('normalized')):
        raise Unmeasured('Expected dense float VEC3 positions')
    v = entry(doc['bufferViews'], a['bufferView'])
    if 'EXT_meshopt_compression' in v.get('extensions', {}):
        raise Unmeasured('meshopt')
    data = entry(buffers, v['buffer'])
    start, size, stride = v.get('byteOffset', 0), v['byteLength'], v.get('byteStride', 12)
    offset, count = a.get('byteOffset', 0), a['count']
    require(all(type(n) is int and n >= 0 for n in (start, size, offset, count, stride))
            and start+size <= len(data) and stride >= 12 and count >= 3
            and offset+(count-1)*stride+12 <= size, 'Invalid position bounds')
    indices = range(count)
    if 'indices' in p:
        indices = [x for x, in accessor(doc, p['indices'], 'SCALAR', buffers)]
    require(len(indices) % 3 == 0 and max(indices) < count, 'Invalid triangle list')
    return [numbers(struct.unpack_from('<fff', data, start+offset+i*stride), 3) for i in set(indices)]


def load_model(path):
    if path.suffix.lower() != '.gltf':
        raise Unmeasured('Expected source .gltf')
    require(not str(path).startswith(('\\\\', '//')), 'Use local models')
    reject_link(path)
    doc = json.loads(path.read_text(encoding='utf-8-sig'))
    require(doc['asset']['version'] == '2.0', 'Expected glTF 2.0')
    buffers = []
    for b in doc.get('buffers', []):
        file = buffer_path(path.parent, path.parent, b.get('uri'))
        require(file.stat().st_size == b['byteLength'], 'Buffer length mismatch')
        buffers.append(file.read_bytes())
    nodes, parent, named = doc['nodes'], {}, {}
    roots = entry(doc['scenes'], doc.get('scene', 0))['nodes']
    require(len(roots) == 1, 'Expected a single scene root')
    todo = [(roots[0], None)]
    while todo:
        i, prev = todo.pop()
        node = entry(nodes, i)
        require(i not in parent, 'Cycle or multiple parents')
        parent[i] = prev
        if 'name' in node:
            name = node['name']
            require(name not in named, f'Duplicate node {name}')
            named[name] = i
        todo.extend((child, i) for child in node.get('children', []))
    require(len(parent) == len(nodes), 'Detached nodes')
    return doc, buffers, parent, named


def measure(path, rig):
    doc, buffers, parent, named = load_model(path)
    nodes = doc['nodes']

    def points(name, frame, marker=False):
        i = named[name]
        pts = [(0, 0, 0)]
        if not marker:
            require('mesh' in nodes[i], f'Missing mesh on {name}')
            mesh = entry(doc['meshes'], nodes[i]['mesh'])
            pts = [v for p in mesh['primitives'] for v in vertices(doc, buffers, p)]
            require(len(pts) >= 3, f'Empty mesh on {name}')
        while i != named[frame]:
            require(i is not None, f'{name} must descend from {frame}')
            pts = transform(nodes[i], pts)
            i = parent[i]
        return pts

    outer, inner, arm, tol = numbers([rig[k] for k in ('outer_m', 'inner_m', 'contact_m', 'tolerance_m')], 4)
    half, bottom, top = numbers(rig['mouth_m'], 3)
    require(min(outer, inner, arm, half, tol) > 0 and bottom < top, 'Invalid rig dimensions')
    sill = points('Sill', 'Swivel')
    end = max(x for x,y,z in sill)
    edge = [p for p in sill if end-p[0] <= tol]
    high = max(p[1] for p in edge)
    edge = [p for p in edge if high-p[1] <= tol]
    require(max(p[2] for p in edge) > min(p[2] for p in edge), 'Missing upper sill edge')
    middle = [(min(axis)+max(axis))/2 for axis in zip(*edge)]
    contact, = points('Contact', 'Swivel', True)
    fixed = points('Tunnel', 'BaseAxis')
    moving = points('Extend', 'Sleeve')
    errors = dict(contact=math.dist(contact, (arm, 0, 0)), sill=math.dist(middle, contact),
                  wheel=abs(min(y for x,y,z in points('Rolling', 'Hydraulics'))),
                  outer=abs(max(x for x,y,z in fixed)-outer), inner=abs(min(x for x,y,z in moving)+inner))
    if 'SleeveDetail3' in named:
        moving += points('SleeveDetail3', 'Sleeve')
    gaps = dict(side=half-max(abs(z) for x,y,z in moving), floor=min(y for x,y,z in moving)-bottom,
                roof=top-max(y for x,y,z in moving))
    failed = [k for k,v in errors.items() if v > tol] + [k for k,v in gaps.items() if v <= 0]
    return dict(status='failed' if failed else 'measured', errors_m=errors, gaps_m=gaps, failed=failed)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('design', type=Path)
    parser.add_argument('models', nargs='+', type=Path)
    args = parser.parse_args()
    invalid = (KeyError, ValueError, TypeError, AttributeError, OSError, OverflowError)
    try:
        rig = json.loads(args.design.read_text(encoding='utf-8-sig'))['rig']
    except invalid as exc:
        parser.error(str(exc))
    rows = []
    for model in args.models:
        try:
            result = measure(model, rig)
        except Unmeasured as exc:
            result = dict(status='unsupported', reason=str(exc))
        except invalid as exc:
            result = dict(status='invalid', reason=str(exc))
        rows.append(dict(file=str(model), **result))
    print(json.dumps(dict(models=rows, scope='Source bind pose and declared mouth only. No IK or simulator test.')))
    raise SystemExit(int(any(r['status'] != 'measured' for r in rows)))
