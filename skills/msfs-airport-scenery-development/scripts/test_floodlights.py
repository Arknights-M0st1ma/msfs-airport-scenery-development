"""Synthetic beam, receiver and exported mast regression tests."""
import json
import math
from pathlib import Path
import struct
import subprocess
import sys
import tempfile
import unittest

from _inputs import read_json
from floodlights import KEY, aim, coverage, direct, models_on_disk, placed, prepare, unit

HERE = Path(__file__).parent


class Floodlights(unittest.TestCase):
    def setUp(self):
        self.design = read_json(HERE.parent/'assets/floodlights.json')
        self.rack = self.design['fixtures'][0]

    def test_aim_and_placement(self):
        for direction in ([0, 0, 1], [0, 0, -1], [0, -1, 0], [1, -3, 2], [1e-7, 0, -1]):
            d = unit(direction)
            x, y, z, w = aim(d)
            axis = [2*(x*z+w*y), 2*(y*z-w*x), 1-2*(x*x+y*y)]
            self.assertLess(math.dist(axis, d), 1e-10)
        p, d = placed([0, 5, 2], [0, 0, 1], dict(base_m=[10, 1, 3], yaw_deg=90))
        self.assertLess(math.dist(p, [12, 6, 3]), 1e-10)
        self.assertLess(math.dist(d, [1, 0, 0]), 1e-10)

    def test_throw_incidence_and_occlusion(self):
        source = ([0, 10, 0], [0, -1, 0], 500, math.cos(math.radians(30)))
        point, up = [0, 0, 0], [0, 1, 0]
        self.assertEqual(direct(point, up, [source]*2, []), (10, 0))
        self.assertEqual(direct([0, -10, 0], up, [source], []), (1.25, 0))
        self.assertEqual(direct([6, 0, 0], up, [source], []), (0, 0))
        self.assertEqual(direct(point, [1, 0, 0], [source], []), (0, 0))
        self.assertEqual(direct(point, up, [source], [[[-1, 1, -1], [2, 3, 1]]]), (0, 1))
        for box in ([[1, 1, 1], [2, 3, 3]], [[-1, 11, -1], [1, 12, 1]]):
            self.assertEqual(direct(point, up, [source], [box]), (5, 0))

    def test_shared_receivers_and_bounds(self):
        _, baseline = prepare(self.design)
        for h in self.rack['heads']:
            for beam in h['beams']:
                beam['intensity'] *= 2
        _, sources = prepare(self.design)
        self.design['zones'][0]['min_p10'] = 1e8
        self.design['zones'][-1]['max_peak'] = 0
        report = coverage(self.design, sources, baseline)
        self.assertEqual(len(report['failed']), 2)
        self.assertGreater(report['zones']['Forward']['blocked_rays'], 0)
        for row in report['zones'].values():
            for field in ('p10', 'median', 'p90', 'peak'):
                self.assertAlmostEqual(row['current'][field], 2*row['baseline'][field])

    def test_mast_and_lod_binding(self):
        models, sources = prepare(self.design)
        name = self.rack['id']
        mast, heads, beams = models[name]
        self.assertEqual((len(heads), len(beams), len(sources)), (4, 5, 10))
        with tempfile.TemporaryDirectory() as tmp:
            library = Path(tmp)/'masts'
            self.assertEqual(models_on_disk(models, library, True), 2)
            with self.assertRaises(FileExistsError):
                models_on_disk(models, library, True)
            counts = []
            for lod in (0, 1):
                path = library/name/f'{name}_LOD0{lod}.gltf'
                doc = read_json(path)
                data = path.with_suffix('.bin').read_bytes()
                self.assertEqual(len(data), doc['buffers'][0]['byteLength'])
                steel, lens = doc['meshes'][0]['primitives']
                counts.append(doc['accessors'][steel['indices']]['count'])
                pos = doc['accessors'][lens['attributes']['POSITION']]
                offset = doc['bufferViews'][pos['bufferView']]['byteOffset']
                for i, (p, d) in enumerate(heads):
                    vertices = [struct.unpack_from('<fff', data, offset+(4*i+j)*12) for j in range(4)]
                    center = [sum(v)/4 for v in zip(*vertices)]
                    self.assertLess(math.dist(center, [x-u*mast['clearance_m'] for x,u in zip(p,d)]), 1e-5)
            self.assertGreater(counts[0], counts[1])
            for fault in ('binding', 'time', 'pose', 'buffer'):
                broken = json.loads(json.dumps(doc))
                node = broken['nodes'][0]
                if fault == 'binding':
                    broken['scenes'][0]['nodes'].remove(0)
                elif fault == 'time':
                    node['extensions'][KEY]['day_night_cycle'] = False
                elif fault == 'buffer':
                    broken['buffers'][0]['byteLength'] += 4
                else:
                    node['translation'][1] += .3
                path.write_text(json.dumps(broken), encoding='utf-8')
                with self.assertRaises(ValueError):
                    models_on_disk(models, library, False)

    def test_light_only_and_cli(self):
        del self.rack['mast']
        with tempfile.TemporaryDirectory() as tmp:
            design, folder = Path(tmp)/'input.json', Path(tmp)/'result'
            self.design['zones'][0]['min_p10'] = 1e6
            design.write_text(json.dumps(self.design), encoding='utf-8')
            args = [sys.executable, '-B', '-S', HERE/'floodlights.py', design]
            run = subprocess.run(args+['--out', folder], capture_output=True)
            self.assertEqual(run.returncode, 1, run.stderr)
            self.assertEqual(json.loads(run.stdout)['light_files_checked'], 1)
            self.assertFalse(list(folder.rglob('*.xml')))
            self.rack['id'] = '../unsafe'
            design.write_text(json.dumps(self.design), encoding='utf-8')
            self.assertEqual(subprocess.run(args, capture_output=True).returncode, 2)

    def test_reject_invalid_beam(self):
        beam = self.rack['heads'][0]['beams'][0]
        for change in (dict(cone_deg=200), dict(intensity=True), dict(rgb=[0, 0, 0]),
                       dict(target_m=[-1.2, 18, .85]), dict(decay=2), dict(id='Far')):
            self.rack['heads'][0]['beams'][0] = {**beam, **change}
            with self.assertRaises(ValueError):
                prepare(self.design)
