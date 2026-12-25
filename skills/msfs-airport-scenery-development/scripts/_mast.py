"""Original Y-up floodlight hardware. All dimensions are in metres."""
import math
import struct


def _offset(point, axis, length):
    return tuple(p + v * length for p, v in zip(point, axis))


def add_mast(doc, stem, mast, heads, lod):
    """Append one rigid mesh to a fresh light scene and return its external buffer."""
    height, shaft = mast['height_m'], mast['width_m']
    width, tall, depth = mast['housing_m']
    steel, lenses = [], []
    xyz = ((1, 0, 0), (0, 1, 0), (0, 0, 1))

    def box(center, size, basis=xyz, lit=False):
        for i, axis in enumerate(basis):
            j, k = (i + 1) % 3, (i + 2) % 3
            for sign in (-1, 1):
                normal = tuple(sign * x for x in axis)
                face = _offset(center, normal, size[i] / 2)
                out = lenses if lit and i == 2 and sign == 1 else steel
                for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                    p = _offset(face, basis[j], sign * a * size[j] / 2)
                    out.append((_offset(p, basis[k], b * size[k] / 2), normal))

    # Suspended heads share an overhead crossarm but can face either side.
    rail = min(shaft / 2, tall / 3)
    top = max([height] + [p[1] for p, _ in heads]) + math.hypot(tall, depth) + mast['clearance_m']
    box((0, top / 2, 0), (shaft, top, shaft))
    if not lod:
        box((0, shaft / 4, 0), (2 * shaft, shaft / 2, 2 * shaft))
        box((0, top, 0), (1.4 * shaft, 2 * rail, 1.4 * shaft))
    ends = [0]
    for origin, axis in heads:
        # Local +Z is the optical axis. Choose a stable roll at the nadir.
        dx, dy, dz = axis
        run = math.hypot(dx, dz)
        right = (dz / run, 0, -dx / run) if run else xyz[0]
        up = (dy * right[2], run, -dy * right[0])
        basis = right, up, axis
        lens = _offset(origin, axis, -mast['clearance_m'])
        x, y, z = _offset(lens, axis, -depth / 2)
        ends.append(x)
        if abs(z) > rail / 2:
            box((x, top, z / 2), (.9 * rail, .9 * rail, abs(z)))
        box((x, (top + y) / 2, z), (.7 * rail, top - y, .7 * rail))
        box(_offset(lens, axis, -.55 * depth), (width, tall, .9 * depth), basis)
        box(_offset(lens, axis, -.05 * depth), (.88 * width, .84 * tall, .1 * depth), basis, True)
        if not lod:
            back = _offset(lens, axis, -1.06 * depth)
            for shift in (-.25, 0, .25):
                box(_offset(back, right, shift * width), (.06 * width, .75 * tall, .12 * depth), basis)
    box(((min(ends) + max(ends)) / 2, top, 0), (max(ends) - min(ends) + 2 * rail, rail, rail))

    data = bytearray()
    accessors, views, primitives = [], [], []

    def store(rows, indices=False):
        # Four vertices and six indices per face keep all views four-byte aligned.
        fmt, component = '<3f', 5126
        if indices:
            fmt, component = ('<H', 5123) if max(rows)[0] < 65535 else ('<I', 5125)
        raw = b''.join(struct.pack(fmt, *row) for row in rows)
        views.append(dict(buffer=0, byteOffset=len(data), byteLength=len(raw),
                          target=34963 if indices else 34962))
        data.extend(raw)
        acc = dict(bufferView=len(views) - 1, componentType=component,
                   count=len(rows), type='SCALAR' if indices else 'VEC3')
        if not indices:
            columns = list(zip(*struct.iter_unpack(fmt, raw)))
            acc.update(min=list(map(min, columns)), max=list(map(max, columns)))
        accessors.append(acc)
        return len(accessors) - 1

    for material, vertices in enumerate((steel, lenses)):
        positions, normals = zip(*vertices)
        indices = [(i + j,) for i in range(0, len(vertices), 4) for j in (0, 1, 2, 0, 2, 3)]
        primitives.append(dict(attributes=dict(POSITION=store(positions), NORMAL=store(normals)),
                               indices=store(indices, True), material=material))
    switch = 'ASOBO_material_day_night_switch'
    if switch not in doc['extensionsUsed']:
        doc['extensionsUsed'].append(switch)
    materials = [
        dict(name='Coated steel', pbrMetallicRoughness=dict(baseColorFactor=[.36, .39, .42, 1],
                                                            metallicFactor=.25, roughnessFactor=.58)),
        dict(name='Lens', pbrMetallicRoughness=dict(metallicFactor=0, roughnessFactor=.28),
             emissiveFactor=[1, .95, .85], extensions={switch: dict(enabled=True)})]
    doc.update(buffers=[dict(uri=stem + '.bin', byteLength=len(data))], bufferViews=views,
               accessors=accessors, materials=materials, meshes=[dict(primitives=primitives)])
    doc['scenes'][doc['scene']]['nodes'].append(len(doc['nodes']))
    doc['nodes'].append(dict(name='MastAssembly', mesh=0))
    return bytes(data)
