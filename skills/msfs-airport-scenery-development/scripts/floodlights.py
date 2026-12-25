"""Generate native apron lights and compare direct-light proxies on shared receiver grids."""
import argparse
import json
import math
from pathlib import Path
import re
import uuid
import xml.etree.ElementTree as ET

from _inputs import read_json, require
from _mast import add_mast

KEY = 'ASOBO_macro_light'


def number(x):
    require(type(x) in (int, float) and math.isfinite(x), 'Expected a finite number')
    return x


def vector(v):
    require(isinstance(v, list) and len(v) == 3, 'Expected a three-component vector')
    return [number(x) for x in v]


def dot(a, b):
    return sum(x*y for x, y in zip(a, b))


def unit(v):
    length = math.hypot(*v)
    require(length > 1e-9 and math.isfinite(length), 'Degenerate direction or normal')
    return [x/length for x in v]


def aim(d):
    """Rotate local +Z onto the target, including a directly backward beam."""
    x, y, z = d
    radial = math.hypot(x, y)
    if not radial:
        return [0, 1, 0, 0] if z < 0 else [0, 0, 0, 1]
    half = math.atan2(radial, z)/2
    return [-y/radial*math.sin(half), x/radial*math.sin(half), 0, math.cos(half)]


def placed(position, direction, placement):
    require(set(placement) == {'base_m', 'yaw_deg'}, 'Expected placement base_m and yaw_deg')
    a = math.radians(number(placement['yaw_deg']))
    c, s = math.cos(a), math.sin(a)

    def rotate(v):
        x, y, z = v
        return [c*x+s*z, y, -s*x+c*z]

    origin = [x+b for x, b in zip(rotate(position), vector(placement['base_m']))]
    return origin, rotate(direction)


def unique(row, used):
    key = row['id']
    require(isinstance(key, str) and re.fullmatch(r'[A-Za-z0-9_-]+', key)
            and not re.fullmatch(r'CON|PRN|AUX|NUL|COM\d|LPT\d', key, re.I)
            and key.lower() not in used, f'Unsafe or duplicate ID: {key}')
    used.add(key.lower())
    return key


def prepare(data):
    require(set(data) <= {'fixtures', 'occluders_m', 'zones'}, 'Unknown lighting input')
    models, sources, names = {}, [], set()
    for fixture in data['fixtures']:
        name = unique(fixture, names)
        require(set(fixture) <= {'id', 'mast', 'heads', 'placements'} and fixture['placements'],
                f'{name}: check fixture fields and placements')
        mast = fixture.get('mast')
        height = 0
        if mast is not None:
            require(set(mast) == {'height_m', 'width_m', 'housing_m', 'clearance_m', 'lod_min_size'}
                    and min(number(mast['height_m']), number(mast['width_m']), number(mast['clearance_m']),
                            number(mast['lod_min_size']), *vector(mast['housing_m'])) > 0,
                    f'{name}: invalid mast dimensions or threshold')
            height = mast['height_m']
        heads, nodes, ids = [], [], {'mastassembly'}
        for head in fixture['heads']:
            require(set(head) == {'offset_m', 'beams'} and head['beams'], f'{name}: empty or invalid head')
            p = vector(head['offset_m'])
            p[1] += height
            require(not mast or p[1] > 0, f'{name}: head below base')
            for i, beam in enumerate(head['beams']):
                label = unique(beam, ids)
                require(set(beam) == {'id', 'target_m', 'intensity', 'cone_deg', 'rgb'},
                        f'{label}: unknown or missing beam field')
                d = unit([t-x for t, x in zip(vector(beam['target_m']), p)])
                if not i:
                    heads.append((p, d))
                power, angle, rgb = number(beam['intensity']), number(beam['cone_deg']), vector(beam['rgb'])
                edge = math.cos(math.radians(angle/2))
                require(power > 0 and 0 < angle < 180 and edge < 1 and min(rgb) >= 0 and 0 < max(rgb) <= 1,
                        f'{label}: invalid directional beam')
                settings = dict(color=rgb, intensity=power, cone_angle=angle, day_night_cycle=True,
                                has_symmetry=False, flash_frequency=0, flash_duration=0, flash_phase=0, rotation_speed=0)
                nodes.append(dict(name=label, translation=p, rotation=aim(d), extensions={KEY: settings}))
                for instance in fixture['placements']:
                    sources.append((*placed(p, d, instance), power, edge))
        require(nodes, f'{name}: empty fixture')
        models[name] = mast, heads, nodes
    require(sources, 'No placed beams')
    return models, sources


def obstructed(p, delta, boxes):
    """Segment vs opaque boxes. Only the open interval between source and sample counts."""
    for low, high in boxes:
        enter, leave = 0., 1.
        for x, v, a, b in zip(p, delta, low, high):
            if not v:
                if not a <= x <= b:
                    break
            else:
                s, t = (a-x)/v, (b-x)/v
                enter, leave = max(enter, min(s, t)), min(leave, max(s, t))
                if enter >= leave:
                    break
        else:
            return True
    return False


def direct(point, normal, sources, boxes):
    total, blocked = 0., 0
    for p, axis, power, edge in sources:
        delta = [x-y for x, y in zip(point, p)]
        r = math.hypot(*delta)
        require(r > 1e-6 and math.isfinite(r), 'Invalid sample distance')
        incidence = -dot(delta, normal)/r
        cosine = dot(delta, axis)/r
        if incidence <= 0 or cosine <= edge:
            continue
        if obstructed(p, delta, boxes):
            blocked += 1
            continue
        # Smooth the outer part of the cone. This approximates an edge, not engine photometry.
        t = min(1., (cosine-edge)/(.61*(1-edge)))
        total += power * t*t*(3-2*t) * incidence / (r*r)
    return total, blocked


def samples(zone):
    keys = {'id', 'normal', 'min_p10', 'max_peak'}
    if 'points_m' in zone:
        require(set(zone) <= keys | {'points_m'} and zone['points_m'], 'Expected explicit receiver points')
        for p in zone['points_m']:
            yield vector(p)
        return
    require(set(zone) <= keys | {'origin_m', 'du_m', 'dv_m', 'count'}, 'Unknown grid field')
    origin, u, v = (vector(zone[k]) for k in ('origin_m', 'du_m', 'dv_m'))
    nx, ny = zone['count']
    require(all(type(n) is int and n > 0 for n in (nx, ny)), 'Invalid receiver count')
    for n, delta in ((nx, u), (ny, v)):
        require(n == 1 or math.hypot(*delta) > 0, 'Repeated grid points')
    if min(nx, ny) > 1:
        require(abs(dot(unit(u), unit(v))) < 1-1e-9, 'Collinear grid axes')
    for j in range(ny):
        for i in range(nx):
            yield [a+i*b+j*c for a, b, c in zip(origin, u, v)]


def summarize(values):
    values.sort()

    def percentile(p):
        pos = p * (len(values)-1)
        a, b = math.floor(pos), math.ceil(pos)
        return values[a] + (pos-a)*(values[b]-values[a])

    return dict(p10=percentile(.1), median=percentile(.5), p90=percentile(.9), peak=values[-1],
                unlit=values.count(0))


def coverage(data, sources, previous=None):
    boxes = []
    for a, b in data.get('occluders_m', []):
        require(all(x < y for x, y in zip(vector(a), vector(b))), 'Invalid opaque box')
        boxes.append((a, b))
    zones, ids, failures = {}, set(), []
    for zone in data['zones']:
        name = unique(zone, ids)
        normal = unit(vector(zone['normal']))
        values, old, blocked = [], [], 0
        for point in samples(zone):
            value, hits = direct(point, normal, sources, boxes)
            values.append(value)
            blocked += hits
            if previous:
                old.append(direct(point, normal, previous, boxes)[0])
        stats = summarize(values)
        zones[name] = dict(count=len(values), blocked_rays=blocked, current=stats)
        if previous:
            zones[name]['baseline'] = summarize(old)
        for key, metric in [('min_p10', 'p10'), ('max_peak', 'peak')]:
            if key in zone:
                limit = number(zone[key])
                require(limit >= 0, 'Negative relative limit')
                if (stats[metric] < limit if metric == 'p10' else stats[metric] > limit):
                    failures.append(f'{name}: {metric} outside {key} {limit}')
    require(zones, 'No receiver zones')
    return dict(placed_beams=len(sources), boxes=len(boxes), zones=zones, failed=failures,
                scope='Relative direct light with declared boxes only. No lux, exposure or runtime prediction.')


def model_info(name, mast):
    guid = uuid.uuid5(uuid.NAMESPACE_URL, 'msfs:floodlight:' + name.lower())
    root = ET.Element('ModelInfo', version='1.1', guid='{'+str(guid)+'}')
    lods = ET.SubElement(root, 'LODS')
    for i, size in enumerate((mast['lod_min_size'], 0)):
        ET.SubElement(lods, 'LOD', minSize=str(size), ModelFile=f'{name}_LOD0{i}.gltf')
    return root


def inspect_lights(path, expected, mast):
    doc = read_json(path)
    require(KEY in doc.get('extensionsUsed', []), f'{path.name}: missing {KEY}')
    nodes = doc['nodes']
    scene = doc.get('scene', 0)
    require(type(scene) is int and 0 <= scene < len(doc['scenes']), 'Invalid active scene')
    active = doc['scenes'][scene]['nodes']
    require(len(active) == len(set(active)) and
            all(type(i) is int and 0 <= i < len(nodes) for i in active), 'Invalid scene roots')
    if mast:
        require(any('mesh' in nodes[i] for i in active) and doc.get('meshes'),
                f'{path.name}: missing mast mesh')
        binary = path.with_suffix('.bin')
        require(len(doc['buffers']) == 1 and doc['buffers'][0]['uri'] == binary.name
                and binary.stat().st_size == doc['buffers'][0]['byteLength'] > 0,
                f'{path.name}: missing or changed buffer layout')
    children = {i for node in nodes for i in node.get('children', [])}
    remaining = {node['name']: node for node in expected}
    for i, node in enumerate(nodes):
        if KEY not in node.get('extensions', {}):
            continue
        label = node.get('name')
        ref = remaining.pop(label, None)
        require(ref and i in active and i not in children and 'matrix' not in node
                and vector(node.get('scale', [1, 1, 1])) == [1, 1, 1], f'Inactive or unexpected light: {label}')
        q = node['rotation']
        require(isinstance(q, list) and len(q) == 4, 'Invalid quaternion')
        q = [number(x) for x in q]
        require(min(math.dist(q, ref['rotation']), math.dist(q, [-v for v in ref['rotation']])) < 1e-5
                and math.dist(vector(node['translation']), ref['translation']) < 1e-4,
                f'{path.name}: changed optical pose for {label}')
        fields = node['extensions'][KEY]
        require(fields == ref['extensions'][KEY] and fields['day_night_cycle'] is True
                and fields['has_symmetry'] is False, f'{path.name}: changed light settings for {label}')
    require(not remaining, f'{path.name}: missing lights {list(remaining)}')


def models_on_disk(models, directory, write):
    base = Path(directory).resolve()
    if write:
        require(Path(__file__).resolve().parents[1] not in base.parents, 'Generate outside the skill')
        base.mkdir(parents=True, exist_ok=False)
    checked = 0
    for name, (mast, heads, nodes) in models.items():
        folder = base/name
        if write:
            folder.mkdir()
        if mast:
            xml = folder/(name+'.xml')
            model = model_info(name, mast)
            if write:
                ET.ElementTree(model).write(xml, encoding='utf-8', xml_declaration=True)
            require(ET.canonicalize(from_file=xml, strip_text=True) ==
                    ET.canonicalize(ET.tostring(model), strip_text=True), f'Changed model binding: {name}')
        for lod in range(2 if mast else 1):
            stem = f'{name}_LOD0{lod}' if mast else name
            path = folder/(stem+'.gltf')
            if write:
                doc = dict(asset={'version': '2.0'}, scene=0, scenes=[dict(nodes=list(range(len(nodes))))],
                           nodes=nodes.copy(), extensionsUsed=[KEY])
                if mast:
                    (folder/(stem+'.bin')).write_bytes(add_mast(doc, stem, mast, heads, lod))
                path.write_text(json.dumps(doc, allow_nan=False, indent=2), encoding='utf-8')
            inspect_lights(path, nodes, mast)
            checked += 1
    return checked


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('design', type=Path)
    parser.add_argument('--baseline', type=Path, help='Sample earlier fixtures with current zones and blockers')
    action = parser.add_mutually_exclusive_group()
    action.add_argument('--out', type=Path, help='Generate in a new directory outside the skill')
    action.add_argument('--check', type=Path, help='Compare generated light roots and LOD bindings to the design')
    args = parser.parse_args()
    try:
        design = read_json(args.design)
        models, sources = prepare(design)
        previous = prepare(read_json(args.baseline))[1] if args.baseline else None
        result = coverage(design, sources, previous)
        if args.out or args.check:
            result['light_files_checked'] = models_on_disk(models, args.out or args.check, bool(args.out))
        print(json.dumps(result, allow_nan=False))
    except (OSError, ValueError, TypeError, AttributeError, KeyError, IndexError, OverflowError, ET.ParseError) as exc:
        parser.error(str(exc))
    raise SystemExit(1 if result['failed'] else 0)
