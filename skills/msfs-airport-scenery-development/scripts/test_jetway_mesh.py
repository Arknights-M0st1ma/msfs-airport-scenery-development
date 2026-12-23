"""Synthetic jetway geometry checks. The indexed mesh has an unused outlier."""
import json
from pathlib import Path
import struct
import subprocess
import sys
import tempfile
import unittest

from jetway_mesh import measure


class JetwayMesh(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name)/'bridge.gltf'
        self.rig = dict(outer_m=12, inner_m=13, contact_m=3, mouth_m=[1.3, -.2, 2.4], tolerance_m=.001)
        data = b''.join(struct.pack('<Ifff', 0, *p) for p in
                        [(-1,0,1), (1,0,1), (0,-1,0), (40,40,40)]) + bytes([1,0,2])
        self.path.with_suffix('.bin').write_bytes(data)
        self.nodes = [
            dict(name='BaseAxis', children=[1,2]),
            dict(name='Tunnel', mesh=0, scale=[12,1,1]),
            dict(name='Sleeve', children=[3,4,8,10], translation=[15,0,0]),
            dict(name='Extend', mesh=0, scale=[13,.1,1]),
            dict(name='Swivel', children=[5,6]),
            dict(name='Contact', translation=[3,0,0]),
            dict(name='Cabin', children=[7], rotation=[0,.5**.5,0,.5**.5], translation=[1,0,0]),
            dict(name='Sill', mesh=0, scale=[1,1,2]),
            dict(name='Hydraulics', children=[9]),
            dict(name='Rolling', mesh=0, translation=[0,1,0]),
            dict(name='SleeveDetail3', mesh=0, scale=[12,.15,1.2])]
        self.doc = dict(asset={'version':'2.0'}, buffers=[dict(uri='bridge.bin', byteLength=len(data))],
            bufferViews=[dict(buffer=0, byteLength=64, byteStride=16), dict(buffer=0, byteOffset=64, byteLength=3)],
            accessors=[dict(bufferView=0, byteOffset=4, componentType=5126, count=4, type='VEC3'),
                       dict(bufferView=1, componentType=5121, count=3, type='SCALAR')],
            meshes=[dict(primitives=[dict(attributes={'POSITION':0}, indices=1)])],
            nodes=self.nodes, scenes=[dict(nodes=[0])])

    def check(self):
        self.path.write_text(json.dumps(self.doc), encoding='ascii')
        return measure(self.path, self.rig)

    def test_frames_and_extents(self):
        result = self.check()
        self.assertEqual(result['status'], 'measured')
        self.assertAlmostEqual(result['gaps_m']['floor'], .05)
        self.nodes[6]['translation'][0] += .05
        self.nodes[9]['translation'][1] += .03
        self.nodes[10]['scale'][2] += .2
        self.rig.update(outer_m=11, inner_m=12)
        self.assertCountEqual(self.check()['failed'], ['sill','wheel','outer','inner','side'])

    def test_missing_and_invalid(self):
        self.nodes[2]['children'].remove(10)
        self.nodes.pop()
        self.assertEqual(self.check()['status'], 'measured')
        del self.nodes[7]['mesh']
        with self.assertRaisesRegex(ValueError, 'Missing mesh'):
            self.check()
        self.nodes[7]['mesh'] = 0
        self.nodes[7]['children'] = [0]
        with self.assertRaisesRegex(ValueError, 'Cycle'):
            self.check()
        self.doc['buffers'][0]['uri'] = '%2e%2e/other.bin'
        with self.assertRaisesRegex(ValueError, 'outside scan root'):
            self.check()

    def test_cli(self):
        self.check()
        design = self.path.with_suffix('.json')
        design.write_text(json.dumps(dict(rig=self.rig)), encoding='ascii')
        cmd = [sys.executable, '-B', '-S', Path(__file__).with_name('jetway_mesh.py'), design, self.path]
        self.assertEqual(subprocess.run(cmd, capture_output=True).returncode, 0)
        run = subprocess.run(cmd+[self.path.with_suffix('.glb')], capture_output=True)
        self.assertEqual(run.returncode, 1, run.stderr)
        self.assertEqual([r['status'] for r in json.loads(run.stdout)['models']], ['measured','unsupported'])


if __name__ == '__main__':
    unittest.main()
