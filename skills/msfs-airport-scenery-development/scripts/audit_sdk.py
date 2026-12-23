"""Read-only checks on an unpacked MSFS scenery SDK project, not a compiler."""
import argparse
import json
import math
import re
import struct
import xml.etree.ElementTree as ET
from collections import Counter, defaultdict
from pathlib import Path
from urllib.parse import unquote, urlsplit

from _inputs import read_json, require


def reachable(routes, seeds, blocked=()):
    found = set(seeds).difference(blocked)
    todo = list(found)
    while todo:
        for node in routes[todo.pop()]:
            if node not in found and node not in blocked:
                found.add(node)
                todo.append(node)
    return found


def graph(apt, strict, warnings, near, min_parking=0, min_runway_paths=0, check_holds=False, min_jetways=0):
    ident = apt.get('ident', '?')
    parks, keys, points, routes, runway = {}, {}, set(), defaultdict(set), set()
    links = defaultdict(set)
    holds, runway_edges = set(), set()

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
        if p.get('type','').upper() in ('HOLD_SHORT', 'HOLD_SHORT_NO_DRAW'):
            holds.add(i)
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
        if a==b and kind in ('TAXI','RUNWAY','PATH'):
            unresolved(f'self-loop {kind} at {a}')
            continue
        if kind=='PARKING':
            links[b].add(a)
        if kind in ('TAXI','RUNWAY','PATH'):
            routes[a].add(b)
            routes[b].add(a)
            if kind=='RUNWAY':
                runway.update([a,b])
                runway_edges.add(tuple(sorted((a,b))))
    aircraft = [p for p in apt.findall('TaxiwayParking')
                if p.get('type','').upper() not in ('VEHICLE','FUEL','DOCK_GA')]
    require(len(aircraft)>=min_parking, f'{ident} insufficient aircraft parking: {len(aircraft)} < {min_parking}')
    require(len(runway_edges)>=min_runway_paths, f'{ident} insufficient RUNWAY paths: {len(runway_edges)} < {min_runway_paths}')
    connected = reachable(routes, runway)
    bypass = reachable(routes, runway, holds) if check_holds else set()
    if check_holds:
        require(aircraft and runway and holds, f'{ident} need aircraft parking, RUNWAY and hold-short points')
    for p in aircraft:
        starts = links[int(p.attrib['index'])]
        if not (starts & connected):
            unresolved(f'no local route to RUNWAY for {key(p)}')
        if starts & bypass:
            raise ValueError(f'{ident} hold bypass from {key(p)} via {sorted(starts & bypass)}')
    served = {key(p) for p in aircraft if p.get('passengerAccessType', 'JETWAY').upper() == 'JETWAY'}
    seen = set()
    for jet in apt.findall('Jetway'):
        k = key(jet, True)
        if k in seen:
            warnings.append(f'{ident} multiple jetways on {k}, verify independent doors')
        seen.add(k)
        if k not in keys:
            unresolved(f'unresolved jetway {k}')
        elif k not in served:
            unresolved(f'jetway on ineligible stand {k}')
        objects = jet.findall('SceneryObject')
        sims = jet.findall('SceneryObject/SimObject')
        require(len(objects)==len(sims)==1 and sims[0].get('containerTitle','').strip(),
                f'{ident} expected one jetway SceneryObject and named SimObject {k}')
    for p in aircraft:
        if p.get('passengerAccessType','').upper()=='JETWAY' and key(p) not in seen:
            unresolved(f'JETWAY parking without local Jetway {key(p)}')
    eligible = len(seen & served)
    require(eligible>=min_jetways, f'{ident} insufficient jetway stands: {eligible} < {min_jetways}')
    if strict and (not aircraft or not runway):
        warnings.append(f'{ident} empty aircraft parking or RUNWAY set, route coverage incomplete')
    for delete in apt.findall('DeleteAirport'):
        active = [k for k,v in delete.items() if v.lower() in ('1','true','yes')]
        if active:
            warnings.append(f'{ident} review replacement coverage for {active}')
    presets = {p.get('name') for p in apt.findall('LightPreset')}
    for r in apt.findall('ApronEdgeLights/EdgeLights'):
        if r.get('preset') and r.get('preset') not in presets:
            unresolved('missing local light preset ' + r.get('preset'))
    return dict(ident=ident, parking=len(parks), jetways=len(apt.findall('Jetway')),
                aircraft_parking=len(aircraft),jetway_stands=eligible,runway_paths=len(runway_edges),
                hold_points=len(holds),hold_bypass_checked=check_holds,
                points=len(points), paths=len(apt.findall('TaxiwayPath')),
                light_rows=len(apt.findall('ApronEdgeLights/EdgeLights')))


def check_grids(plan, tiles):
    """Compare an independent export plan with the complete inline grid inventory."""
    require(isinstance(plan, list) and plan, 'Expected a nonempty heightmap plan')
    expected = {}
    for row in plan:
        require(isinstance(row, dict) and set(row)=={'file','index','columns','rows'},
                'Each planned heightmap needs file, index, columns and rows')
        path = row['file']
        require(isinstance(path, str) and path.strip() and
                all(type(row[k]) is int for k in ('index','columns','rows')) and
                row['index'] >= 0 and min(row['columns'], row['rows']) > 0,
                'Expected a path, nonnegative tile index and positive grid dimensions')
        key = (path.replace('\\','/'), row['index'])
        require(key not in expected, f'Duplicate planned heightmap {key}')
        expected[key] = row['columns'], row['rows']
    for tile in tiles:
        key = tile['file'], tile['index']
        size = tile['columns'], tile['rows']
        want = expected.pop(key, None)
        require(size == want, f'Heightmap {key} expected {want}, found {size}')
    require(not expected, f'Missing inline heightmaps: {list(expected)[:5]}')


def audit(project, strict=False, bitmaps=False, near=1.0, *, min_parking=0, min_runway_paths=0,
          check_holds=False, min_jetways=0, heightmap_plan=None):
    project = Path(project).resolve(strict=True)
    root = project.parent
    warnings, groups, airports, files = [], [], [], set()
    require(math.isfinite(near) and near>=0, 'Invalid proximity distance')
    require(all(type(k) is int and k>=0 for k in (min_parking,min_runway_paths,min_jetways)), 'Invalid network minima')
    require(strict or not (min_parking or min_runway_paths or min_jetways or check_holds),
            'Network minima and hold checks require --strict-local-network')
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
    heightmaps = []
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
                    airports.append(graph(apt,strict,warnings,near,min_parking,min_runway_paths,check_holds,min_jetways))
                counts['projected_meshes']+=len(doc.findall('.//ProjectedMesh'))
                for rect in doc.iter('Rectangle'):
                    if rect.find('Heightmap') is not None and 'width' in rect.attrib:
                        w = float(rect.get('width'))
                        require(math.isfinite(w) and w>0, f'Invalid Rectangle width in {f}')
                for index,tile in enumerate(doc.iter('Heightmap')):
                    if 'data' not in tile.attrib:
                        warnings.append(f'{f.name} heightmap {index}: no inline data, dimensions not checked')
                        continue
                    values = tile.get('data').split()
                    width = int(tile.attrib['width'])
                    require(width>0 and values and len(values)%width==0 and
                            all(math.isfinite(float(x)) for x in values),
                            f'Invalid heightmap data in {f} tile {index}, columns={width}, samples={len(values)}')
                    rows = len(values)//width
                    if min(rows,width)<2:
                        warnings.append(f'{f.name} heightmap {index}: single row or column, check SDK geometry')
                    heightmaps.append(dict(file=f.relative_to(root).as_posix(), index=index,
                                           columns=width, rows=rows, samples=len(values)))
        elif ext=='.gltf':
            doc = read_json(f)
            require(doc.get('asset',{}).get('version')=='2.0', f'Expected glTF 2.0 in {f}')
            match = re.search(r'_LOD(\d+)$', f.stem, re.I)
            lod = match[1] if match else 'other'
            for mesh in doc.get('meshes',[]):
                for primitive in mesh.get('primitives',[]):
                    counts['primitives']+=1
                    if primitive.get('mode',4)!=4:
                        counts['non_triangle_list_primitives']+=1
                        continue
                    idx=primitive['indices'] if 'indices' in primitive else primitive['attributes']['POSITION']
                    require(type(idx) is int and 0<=idx<len(doc.get('accessors',[])), f'Invalid accessor index in {f}')
                    n=doc['accessors'][idx]['count']
                    require(type(n) is int and n>0 and n%3==0, f'Invalid triangle list in {f}')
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
    if heightmap_plan is not None:
        check_grids(heightmap_plan, heightmaps)
    inventory=dict(heightmaps=heightmaps, triangles_by_filename_lod=dict(triangles),png_pixels=png_pixels,
                   heightmap_plan_checked=heightmap_plan is not None,
                   png_mib_assuming_8bpp_full_mips=round(png_pixels*4/3/2**20,2))
    return dict(groups=groups,counts=dict(counts),airports=airports,warnings=warnings,inventory=inventory,
                scope='Static resource and local graph checks only. Review all warnings.')


if __name__=='__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('project', type=Path)
    p.add_argument('--strict-local-network', action='store_true', help='Require locally resolved fixed-wing taxi and parking graph')
    p.add_argument('--min-parking', type=int, default=0, help='Minimum local aircraft stands per Airport')
    p.add_argument('--min-runway-paths', type=int, default=0, help='Minimum distinct local RUNWAY edges per Airport')
    p.add_argument('--min-jetways', type=int, default=0, help='Minimum distinct served parking keys per Airport')
    p.add_argument('--check-holds', action='store_true', help='Fail if any aircraft stand can bypass local runway holds')
    p.add_argument('--bitmap-config', action='store_true', help='Require adjacent image.xml descriptors for this SDK profile')
    p.add_argument('--heightmap-plan', type=Path, help='Compare all inline tile shapes with an independent JSON list')
    p.add_argument('--near-m', type=float, default=1., help='Report nearby parking centers. Not a clearance test.')
    p.add_argument('--summary', action='store_true', help='Count warnings and inline heightmaps and show the first five of each')
    a = p.parse_args()
    try:
        plan = read_json(a.heightmap_plan) if a.heightmap_plan else None
        require(not a.heightmap_plan or isinstance(plan, list), 'Expected a JSON heightmap list')
        report = audit(a.project, a.strict_local_network, a.bitmap_config, a.near_m, min_parking=a.min_parking,
                       min_runway_paths=a.min_runway_paths, min_jetways=a.min_jetways, check_holds=a.check_holds,
                       heightmap_plan=plan)
        if a.summary:
            warnings = report.pop('warnings')
            tiles = report['inventory'].pop('heightmaps')
            report.update(warning_count=len(warnings), warning_examples=warnings[:5])
            report['inventory'].update(heightmap_count=len(tiles), heightmap_examples=tiles[:5],
                                       heightmap_samples=sum(t['samples'] for t in tiles))
        print(json.dumps(report, indent=2, ensure_ascii=False))
    except (ValueError,OSError,KeyError,TypeError,AttributeError,ET.ParseError) as exc:
        p.error(str(exc))
