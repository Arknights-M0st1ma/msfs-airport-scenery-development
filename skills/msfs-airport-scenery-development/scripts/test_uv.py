"""Synthetic source UV checks. Does not require an SDK or a renderer."""
import json
import os
from pathlib import Path
import struct
import subprocess
import sys
import tempfile
import unittest

from audit_uv import audit


class SourceUV(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)/'models'
        self.root.mkdir()
        self.file = self.root/'vehicle_LOD02.gltf'
        # Interleaved position and normalized unsigned-short UV, plus a byte-offset index view.
        vertices = b''.join(struct.pack('<fffHH', x, y, 0, u, v) for x,y,u,v in
                            [(0,0,0,0), (1,0,0,40), (0,1,80,0),
                             (1,1,20,20), (2,1,20,20), (1,2,20,20)])
        buf = vertices + bytes([0,0,1,2,3,4,5])
        (self.root/'test.bin').write_bytes(buf)
        self.primitive = dict(attributes={'POSITION':0, 'TEXCOORD_1':1}, indices=2, material=0)
        self.tex = dict(index=0, texCoord=1)
        self.doc = dict(
            asset={'version':'2.0'}, buffers=[dict(uri='test.bin', byteLength=len(buf))],
            bufferViews=[dict(buffer=0, byteLength=len(vertices), byteStride=16),
                         dict(buffer=0, byteLength=7, byteOffset=len(vertices))],
            accessors=[
                dict(bufferView=0, type='VEC3', componentType=5126, count=6),
                dict(bufferView=0, type='VEC2', componentType=5123, normalized=True, count=6, byteOffset=12),
                dict(bufferView=1, type='SCALAR', componentType=5121, count=6, byteOffset=1)],
            materials=[dict(pbrMetallicRoughness=dict(baseColorTexture=self.tex))],
            textures=[dict(source=0)], images=[dict(uri='visual-only.png')],
            meshes=[dict(primitives=[self.primitive])])

    def save(self):
        self.file.write_text(json.dumps(self.doc), encoding='utf-8')

    def test_indexed_and_cli(self):
        self.save()
        r = audit(self.root)
        self.assertFalse(r['failed'])
        self.assertEqual(r['lods']['2']['ratio'], .5)
        p = r['files'][0]['primitives'][0]
        self.assertEqual((p['uv'],p['triangles'],p['zero_uv'],p['point_uv']), ('TEXCOORD_1',2,1,1))
        for limit, status in [('.50', 0), ('.49', 1), ('nan', 2)]:
            run = subprocess.run([sys.executable, '-B', '-S', '-X', 'utf8', Path(__file__).with_name('audit_uv.py'),
                                  self.file, '--summary', '--max-ratio', limit],
                                 capture_output=True, encoding='utf-8')
            self.assertEqual(run.returncode, status, run.stderr)
            if status != 2:
                report = json.loads(run.stdout)
                self.assertEqual(report['failed'], bool(status))
                self.assertNotIn('files', report)
                self.assertEqual(report['flagged_examples'], [dict(p, file=self.file.name, blocked=bool(status))])

    def test_nonindexed_and_per_primitive_threshold(self):
        del self.primitive['indices']
        self.doc['meshes'][0]['primitives'].append(dict(self.primitive, indices=2))
        self.doc['accessors'][2]['count'] = 3
        self.save()
        r = audit(self.root, max_ratio=.4)
        self.assertLess(r['summary']['ratio'], .4)
        self.assertEqual(r['summary']['blocked'], 1)
        self.assertTrue(r['failed'])

    def test_changed_uv_layer_and_zero_scale(self):
        self.tex.update(texCoord=0, extensions={'KHR_texture_transform':dict(texCoord=1, scale=[1,0])})
        self.save()
        self.assertEqual(audit(self.file)['summary']['ratio'], 1)

    def test_no_uv(self):
        del self.primitive['attributes']['TEXCOORD_1']
        self.save()
        r = audit(self.file)
        self.assertEqual(r['summary']['missing_uv'], 1)
        self.assertFalse(r['failed'])
        self.assertTrue(audit(self.file, max_ratio=1)['failed'])

    def test_material_and_texture_absent(self):
        self.doc['materials'].append(dict())
        self.doc['meshes'][0]['primitives'].append(dict(self.primitive, material=1))
        del self.primitive['material']
        self.save()
        r = audit(self.file, require_base_color=True)
        self.assertEqual(r['summary']['no_material'], 1)
        self.assertEqual(r['summary']['no_base_color_texture'], 1)
        self.assertIsNone(r['summary']['ratio'])
        self.assertTrue(r['failed'])

    def test_unsupported_reported(self):
        self.doc['accessors'][1]['sparse'] = {}
        self.save()
        (self.root/'container.glb').write_bytes(b'')
        r = audit(self.root)
        self.assertEqual(r['summary']['skipped'], 2)
        self.assertTrue(audit(self.root, max_ratio=.2)['failed'])

    def test_packed_offsets_require_a_package_reader(self):
        self.primitive['extras'] = {'ASOBO_primitive': dict(BaseVertexIndex=3)}
        self.save()
        report = audit(self.file, max_ratio=1)
        self.assertTrue(report['failed'])
        self.assertEqual(report['summary']['skipped'], 1)
        self.assertEqual(report['summary']['measured'], 0)

    def test_overflow_rejected(self):
        self.doc['bufferViews'][0]['byteLength'] -= 1
        self.save()
        with self.assertRaisesRegex(ValueError, 'exceeds buffer view'):
            audit(self.root)

    def test_indices_in_range(self):
        data = self.root/'test.bin'
        data.write_bytes(data.read_bytes()[:-1] + b'\x06')
        self.save()
        with self.assertRaisesRegex(ValueError, 'triangle list'):
            audit(self.root)

    def test_escape_or_remote_rejected(self):
        for uri in ('../outside.bin', '%2e%2e%2foutside.bin', 'https://example.invalid/a.bin',
                    '%5c%5cserver%5cshare', 'C:/drive.bin'):
            with self.subTest(uri=uri):
                self.doc['buffers'][0]['uri'] = uri
                self.save()
                with self.assertRaisesRegex(ValueError, 'outside scan root|relative buffer URI'):
                    audit(self.root)
        if os.name == 'nt':
            self.doc['buffers'][0]['uri'] = 'NUL.bin'
            self.save()
            with self.assertRaisesRegex(ValueError, 'Unsafe buffer name'):
                audit(self.root)


if __name__ == '__main__':
    unittest.main()
