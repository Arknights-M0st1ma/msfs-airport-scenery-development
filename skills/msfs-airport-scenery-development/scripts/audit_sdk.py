"""Read-only checks on an unpacked MSFS scenery SDK project, not a compiler."""
import argparse
import json
import math
import struct
import xml.etree.ElementTree as ET
from collections import Counter, defaultdict
from pathlib import Path
from urllib.parse import unquote, urlsplit


def require(ok, message):
    if not ok:
        raise ValueError(message)


def graph(apt, strict, warnings, near):
    ident = apt.get('ident', '?')
    parks, keys, points, routes, runway = {}, {}, set(), defaultdict(set), set()
    links = defaultdict(set)

    def unresolved(message):
        msg = ident + ': ' + message
        if strict:
            raise ValueError(msg)
        warnings.append(msg + ' (check inherited or external data)')

    def key(node, jet=False):
        return (node.get('gateName' if jet else 'name', 'NONE').upper(),
                int(node.attrib['parkingNumber' if jet else 'number']),
                node.get('suffix','NONE').upper())

    for p in apt.findall('TaxiwayPoint'):
        i = int(p.attrib['index'])
        require(i not in points, f'{ident} duplicate taxi point {i}')
        points.add(i)
    for p in apt.findall('TaxiwayParking'):
        i = int(p.attrib['index'])
        k = key(p)
        require(i not in parks, f'{ident} duplicate parking index {i}')
        if k in keys:
            unresolved(f'ambiguous parking key {k}')
        lat, lon = float(p.attrib['lat']), float(p.attrib['lon'])
        require(abs(lat)<=90 and abs(lon)<=180, f'bad coordinates {k}')
        for old,(a,b) in parks.items():
            distance = math.hypot(lat-a,math.remainder(lon-b,360)*math.cos(math.radians(lat)))*111320
            if distance <= near:
                warnings.append(f'{ident} parking indices {i}/{old} only {distance:.2f} m apart')
        parks[i],keys[k] = (lat,lon),i
    for edge in apt.findall('TaxiwayPath'):
        a,b = int(edge.attrib['start']), int(edge.attrib['end'])
        kind = edge.get('type','').upper()
        if a not in points or b not in (parks if kind=='PARKING' else points):
            unresolved(f'unresolved {kind} path {a}->{b}')
            continue
        if kind=='PARKING':
            links[b].add(a)
        if kind in ('TAXI','RUNWAY','PATH'):
            routes[a].add(b)
            routes[b].add(a)
            if kind=='RUNWAY':
                runway.update([a,b])
    pending = list(runway)
    while pending:
        for i in routes[pending.pop()] - runway:
            runway.add(i)
            pending.append(i)
    for p in apt.findall('TaxiwayParking'):
        if p.get('type','').upper() not in ('VEHICLE','FUEL','DOCK_GA') and not (links[int(p.attrib['index'])] & runway):
            unresolved(f'no local route to RUNWAY for {key(p)}')
    seen = set()
    for jet in apt.findall('Jetway'):
        k = key(jet, True)
        if k in seen:
            warnings.append(f'{ident} multiple jetways on {k}, verify independent doors')
        seen.add(k)
        if k not in keys:
            unresolved(f'unresolved jetway {k}')
        require(jet.find('SceneryObject/SimObject') is not None, f'missing jetway SimObject {k}')
    for delete in apt.findall('DeleteAirport'):
        active = [k for k,v in delete.items() if v.lower() in ('1','true','yes')]
        if active:
            warnings.append(f'{ident} review replacement coverage for {active}')
    presets = {p.get('name') for p in apt.findall('LightPreset')}
    for r in apt.findall('ApronEdgeLights/EdgeLights'):
        if r.get('preset') and r.get('preset') not in presets:
            unresolved('missing local light preset ' + r.get('preset'))
    return dict(ident=ident, parking=len(parks), jetways=len(apt.findall('Jetway')),
                points=len(points), paths=len(apt.findall('TaxiwayPath')),
                light_rows=len(apt.findall('ApronEdgeLights/EdgeLights')))


def audit(project, strict=False, bitmaps=False, near=1.0):
    project = Path(project).resolve(strict=True)
    root = project.parent
    warnings, groups, airports, files = [], [], [], set()
    require(math.isfinite(near) and near>=0, 'Invalid proximity distance')
    def get(parent, relative, directory=False):
        name = relative.replace('\\','/').strip()
        require(name and not name.startswith('/') and ':' not in name, f'bad path {name}')
        path = (parent/name).resolve()
        require(root in path.parents and (path.is_dir() if directory else path.is_file()),
                f'asset outside project or missing: {path}')
        return path

    definitions = ET.parse(project).findall('./Packages/Package')
    require(definitions, 'Expected a Project XML with Packages/Package')
    for pkg in definitions:
        definition = get(root,pkg.text or '')
        spec = ET.parse(definition).getroot()
        assets = spec.findall('./AssetGroups/AssetGroup')
        require(assets, f'No asset groups in {definition}')
        for g in assets:
            if not g.findtext('AssetDir'):
                warnings.append('Unsupported asset group without AssetDir: '+str(g.get('Name')))
                continue
            folder = get(root,g.findtext('AssetDir'),True)
            group_files = set()
            for f in folder.rglob('*'):
                require(root in f.resolve().parents and not f.is_symlink(), f'unsafe entry {f}')
                if f.is_file():
                    group_files.add(f)
            require(group_files, f'Empty asset folder: {folder}')
            files.update(group_files)
            groups.append([definition.stem,spec.get('Version'),g.get('Name'),g.findtext('Type'),len(group_files)])
    require(files,'No supported asset directories')
    counts, guids, triangles = Counter(), {}, Counter()
    png_pixels = 0
    for f in sorted(files):
        ext = f.suffix.lower()
        counts[ext] += 1
        if ext=='.png':
            with f.open('rb') as fp:
                header=fp.read(24)
            require(len(header)==24 and header[:8]==b'\x89PNG\r\n\x1a\n' and header[12:16]==b'IHDR', f'Invalid PNG header {f}')
            w,h=struct.unpack('>II',header[16:24])
            require(w*h>0, f'Empty image {f}')
            png_pixels+=w*h
        elif ext=='.xml':
            doc = ET.parse(f).getroot()
            if doc.tag=='ModelInfo':
                guid = doc.get('guid','').lower().strip('{}')
                if guid:
                    require(guid not in guids,f'Duplicate ModelInfo GUID: {guid} at {f} and {guids.get(guid)}')
                    guids[guid] = f
                for n,lod in enumerate(doc.findall('./LODS/LOD')):
                    name = lod.get('ModelFile') or f'{f.stem}_LOD{n:02}.gltf'
                    require(get(f.parent,name) in files, f'LOD outside active groups: {name}')
            if doc.tag=='FSData':
                for apt in doc.findall('Airport'):
                    airports.append(graph(apt,strict,warnings,near))
                counts['projected_meshes']+=len(doc.findall('.//ProjectedMesh'))
                for tile in doc.iter('Heightmap'):
                    if 'data' in tile.attrib:
                        values = tile.get('data').split()
                        width = int(tile.attrib['width'])
                        require(width>0 and len(values)==width*width and all(math.isfinite(float(x)) for x in values),f'Invalid square heightmap in {f}')
        elif ext=='.gltf':
            doc = json.loads(f.read_text(encoding='utf-8-sig'))
            require(doc.get('asset',{}).get('version')=='2.0', f'Expected glTF 2.0 in {f}')
            lod=f.stem.rpartition('_LOD')[2] or 'other'
            for mesh in doc.get('meshes',[]):
                for primitive in mesh.get('primitives',[]):
                    counts['primitives']+=1
                    if primitive.get('mode',4)!=4:
                        counts['non_triangle_list_primitives']+=1
                        continue
                    idx=primitive['indices'] if 'indices' in primitive else primitive['attributes']['POSITION']
                    require(type(idx) is int and 0<=idx<len(doc.get('accessors',[])), f'Invalid accessor index in {f}')
                    n=doc['accessors'][idx]['count']
                    require(n>0 and n%3==0, f'Invalid triangle list in {f}')
                    triangles[lod]+=n//3
            for kind in ('buffers','images'):
                for obj in doc.get(kind,[]):
                    uri = obj.get('uri')
                    if not uri or uri.startswith('data:'):
                        warnings.append(f'{f.name}: embedded or absent {kind} URI not checked')
                        continue
                    require(not urlsplit(uri).scheme, f'External URI in {f}')
                    path = get(f.parent,unquote(uri))
                    require(path in files, f'Resource outside active groups: {path}')
                    if kind=='buffers':
                        require(path.stat().st_size==obj['byteLength'],f'Buffer size mismatch in {f}')
                    elif bitmaps:
                        require(Path(str(path)+'.xml') in files, f'No bitmap descriptor: {path}')
                    counts['resource_refs']+=1
    if counts['.glb']:
        warnings.append('GLB internals not inspected, run a glTF validator separately')
    if strict:
        require(airports, 'No airport for local network check')
    inventory=dict(triangles_by_filename_lod=dict(triangles),png_pixels=png_pixels,
                   png_mib_assuming_8bpp_full_mips=round(png_pixels*4/3/2**20,2))
    return dict(groups=groups,counts=dict(counts),airports=airports,warnings=warnings,inventory=inventory,
                scope='Static resource and local graph checks only. Review all warnings.')


if __name__=='__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('project', type=Path)
    p.add_argument('--strict-local-network', action='store_true', help='Require locally resolved fixed-wing taxi and parking graph')
    p.add_argument('--bitmap-config', action='store_true', help='Require adjacent image.xml descriptors for this SDK profile')
    p.add_argument('--near-m', type=float, default=1., help='Report nearby parking centers. Not a clearance test.')
    a = p.parse_args()
    try:
        print(json.dumps(audit(a.project,a.strict_local_network,a.bitmap_config,a.near_m),indent=2,ensure_ascii=False))
    except (ValueError,OSError,KeyError,TypeError,ET.ParseError) as exc:
        p.error(str(exc))
