"""Offline regression cases with synthetic taxi networks, rectangular grids and packaging."""
import hashlib
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from zipfile import ZipFile, ZipInfo

from audit_sdk import audit
from audit_gsx import compare
from verify_package import inspect,compare_zip
from verify_delivery import check


class Fixture(unittest.TestCase):
    def setUp(self):
        folder=tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root=Path(folder.name)

    def write(self, name, text):
        p=self.root/name
        p.parent.mkdir(parents=True,exist_ok=True)
        p.write_text(text if isinstance(text,str) else json.dumps(text),encoding='utf8')
        return p


class Airport(Fixture):
    net="""<Airport ident="TEST"><TaxiwayPoint index="0"/><TaxiwayPoint index="1"/>
    <TaxiwayPoint index="2" type="HOLD_SHORT_NO_DRAW"/><TaxiwayPoint index="3"/>
    <TaxiwayParking index="4" lat="0" lon="0" name="GATE" number="5" passengerAccessType="JETWAY"/>
    <TaxiwayPath start="0" end="1" type="RUNWAY"/>
    <TaxiwayPath start="1" end="2" type="PATH"/><TaxiwayPath start="2" end="3" type="TAXI"/>
    <TaxiwayPath start="3" end="4" type="PARKING"/>
    <Jetway gateName="GATE" parkingNumber="5"><SceneryObject><SimObject containerTitle="sample"/></SceneryObject></Jetway>
    </Airport>"""

    def source(self,inner,strict=True,**kwargs):
        project=self.write('project.xml','<Project><Packages><Package>main.xml</Package></Packages></Project>')
        self.write('main.xml','<AssetPackage><AssetGroups><AssetGroup><AssetDir>src</AssetDir></AssetGroup></AssetGroups></AssetPackage>')
        self.write('src/site.xml','<FSData>'+inner+'</FSData>')
        return audit(project,strict,**kwargs)

    def test_non_square(self):
        for cols,rows in [(2,3),(3,2)]:
            result=self.source(f'<Rectangle width="95.2"><Heightmap width="{cols}" data="1 2 3 4 5 6"/></Rectangle>',False)
            tile=result['inventory']['heightmaps'][0]
            self.assertEqual((tile['columns'],tile['rows']),(cols,rows))

    def test_independent_heightmap_plan(self):
        tile = dict(file='src/site.xml', index=0, columns=2, rows=3)
        xml = '<Heightmap width="2" data="1 2 3 4 5 6"/>'
        self.assertTrue(self.source(xml,False,heightmap_plan=[tile])['inventory']['heightmap_plan_checked'])
        for content, plan in [(xml.replace(' 5 6',''), [tile]), (xml*2, [tile]), ('', [tile]),
                              (xml, [tile,tile]), (xml,[dict(tile,index=False)]),
                              (xml,[dict(tile, columns=3, rows=2)])]:
            with self.subTest(content=content,plan=plan), self.assertRaises(ValueError):
                self.source(content,False,heightmap_plan=plan)

    def test_lod_budget_uses_only_numeric_suffixes(self):
        primitive = dict(attributes={'POSITION': 0})
        model = dict(asset={'version': '2.0'}, accessors=[dict(count=3)],
                     meshes=[dict(primitives=[primitive])])
        for name in ('cart', 'wall_LOD02_backup', 'cart_lod01', 'truck_LOD01'):
            self.write('src/' + name + '.gltf', model)
        result = self.source('<Rectangle/>', False)
        self.assertEqual(result['inventory']['triangles_by_filename_lod'], {'other': 2, '01': 2})

    def test_fractional_accessor_type(self):
        model = dict(asset={'version':'2.0'}, accessors=[dict(count=3.0)],
                     meshes=[dict(primitives=[dict(indices=0)])])
        self.write('src/bad.gltf', model)
        with self.assertRaisesRegex(ValueError, 'Invalid triangle list'):
            self.source('<Rectangle/>', False)

    def test_summary(self):
        full = self.source('<Heightmap width="2" data="0 1"/>' * 12, False)
        run = subprocess.run([sys.executable, '-B', '-S', Path(__file__).with_name('audit_sdk.py'),
                              self.root/'project.xml', '--summary'], capture_output=True)
        self.assertEqual(run.returncode, 0, run.stderr)
        report = json.loads(run.stdout)
        inv = report['inventory']
        self.assertEqual(report['warning_count'], 12)
        self.assertEqual(report['warning_examples'], full['warnings'][:5])
        self.assertEqual((inv['heightmap_count'], inv['heightmap_samples']), (12, 24))
        self.assertEqual(inv['heightmap_examples'], full['inventory']['heightmaps'][:5])
        self.assertNotIn('warnings', report)
        self.assertNotIn('heightmaps', inv)

    def test_bad_heightmap(self):
        for width,values in [(0,'1'),(3,'1 2 3 4'),(2,''),(2,'1 nan 3 4'),(2,'inf 2 3 4')]:
            with self.subTest(width=width,values=values),self.assertRaisesRegex(ValueError,'heightmap'):
                self.source(f'<Rectangle><Heightmap width="{width}" data="{values}"/></Rectangle>',False)

    def test_empty_graph(self):
        with self.assertRaisesRegex(ValueError,'insufficient aircraft'):
            self.source('<Airport/>',min_parking=1)
        self.assertFalse(self.source('<Rectangle/>',False)['airports'])

    def test_missing_runway(self):
        with self.assertRaisesRegex(ValueError,'insufficient RUNWAY'):
            self.source(self.net.replace('RUNWAY','TAXI'),min_runway_paths=1)

    def test_break(self):
        with self.assertRaisesRegex(ValueError,'no local route'):
            self.source(self.net.replace('TAXI','CLOSED'),check_holds=True)

    def test_bypass(self):
        detour='<TaxiwayPath type="TAXI" start="3" end="0"/></Airport>'
        with self.assertRaisesRegex(ValueError,'hold bypass'):
            self.source(self.net.replace('</Airport>',detour),check_holds=True)

    def test_bound(self):
        result=self.source(self.net,min_parking=1,min_jetways=1,min_runway_paths=1,check_holds=True)
        self.assertTrue(result['airports'][0]['hold_bypass_checked'])

    def test_jetway_eligibility(self):
        for revised in ('type="VEHICLE"', 'passengerAccessType="RAMP"'):
            site=self.net.replace('passengerAccessType="JETWAY"', revised)
            with self.subTest(revised=revised), self.assertRaisesRegex(ValueError, 'ineligible stand'):
                self.source(site, min_jetways=1)
            self.assertEqual(self.source(site, False)['airports'][0]['jetway_stands'], 0)
        legacy=self.net.replace('passengerAccessType="JETWAY"', '')
        self.assertEqual(self.source(legacy, min_jetways=1)['airports'][0]['jetway_stands'], 1)

    def test_orphan_jetway(self):
        nojet=self.net.partition('<Jetway')[0]+'</Airport>'
        with self.assertRaisesRegex(ValueError,'JETWAY parking without'):
            self.source(nojet)
        with self.assertRaisesRegex(ValueError,'insufficient jetway'):
            self.source(nojet.replace('JETWAY','RAMP'),min_jetways=1)
        with self.assertRaisesRegex(ValueError,'one jetway'):
            self.source(self.net.replace('</Jetway>','<SceneryObject/></Jetway>'))

    def test_inheritance(self):
        with self.assertRaisesRegex(ValueError,'strict-local-network'):
            self.source(self.net,False,min_parking=1)
        self.assertTrue(self.source(self.net.replace('parkingNumber="5"','parkingNumber="6"'),False)['warnings'])


class Delivery(Fixture):
    def receipt(self):
        return self.write('SHA256SUMS', hashlib.sha256(self.archive.read_bytes()).hexdigest()+'  out.zip')

    def test_required_member(self):
        with ZipFile(self.archive, 'w') as z:
            z.writestr('pkg/LICENSE', 'terms')
            z.writestr('pkg/NOTICE.txt', '')
        receipt = self.receipt()
        cmd = [sys.executable, '-B', '-S', Path(__file__).with_name('verify_delivery.py'),
               self.root, receipt, '--require-member', 'out.zip/pkg/LICENSE']
        run = subprocess.run(cmd, capture_output=True)
        self.assertEqual(run.returncode, 0, run.stderr)
        verified = json.loads(run.stdout)['verified_members']
        self.assertEqual(verified[0]['sha256'], hashlib.sha256(b'terms').hexdigest())
        changed = self.write('changed', '0'*64+'  out.zip')
        failed = check(self.root, changed, require_member=['out.zip/pkg/LICENSE'])
        self.assertEqual(failed['verified_members'], [])
        self.assertIn('SHA-256 mismatch: out.zip', failed['blocked'])
        for missing in ('out.zip/pkg/license', 'out.zip/pkg/NOTICE.txt', 'other.zip/pkg/LICENSE'):
            run = subprocess.run(cmd + ['--require-member', missing], capture_output=True)
            self.assertEqual(run.returncode, 1, run.stderr)
            self.assertIn(missing, json.loads(run.stdout)['blocked'][0])
        for notice in ('out.zip/pkg/NOTICE.txt', 'out.zip/missing.txt'):
            result = check(self.root, receipt, page_only=True, keep_txt=[notice])
            self.assertIn('Missing or empty ZIP member: '+notice, result['blocked'])

    def test_zip_entry_types(self):
        link = ZipInfo('pkg/link')
        link.create_system = 3
        link.external_attr = 0o120777 << 16
        for entries in [('pkg/a','PKG/A'), ('../unsafe/',), (link,), ('pkg','pkg/file'), ('pkg/file','pkg')]:
            with self.subTest(entries=entries):
                with ZipFile(self.archive, 'w') as z:
                    for key in entries:
                        z.writestr(key, '')
                with self.assertRaises(ValueError):
                    check(self.root, self.receipt())

    def test_page_only(self):
        with ZipFile(self.archive,'w') as z:
            z.writestr('docs/README.TXT','installation')
            z.writestr('pkg/terms.txt','required notice')
        sums=self.write('SHA256SUMS',hashlib.sha256(self.archive.read_bytes()).hexdigest()+'  out.zip')
        result=check(self.root,sums,page_only=True,keep_txt=['out.zip/pkg/terms.txt'])
        self.assertEqual(result['blocked'],['Review TXT in distribution: out.zip/docs/README.TXT'])

    def test_repacked_attachment(self):
        profile=self.root/'extras'/'optional.zip'
        profile.parent.mkdir()
        with ZipFile(profile,'w') as z:
            z.writestr('service.ini','unchanged')
            z.writestr('readme.txt','instructions')
        frozen=hashlib.sha256(profile.read_bytes()).hexdigest()
        sums=self.write('SHA256SUMS',frozen+'  extras/optional.zip\n')
        self.assertFalse(check(self.root,sums,['extras/optional.zip'])['blocked'])
        with ZipFile(profile,'w') as z:
            z.writestr('service.ini','unchanged')
        self.assertIn('SHA-256 mismatch: extras/optional.zip',check(self.root,sums)['blocked'])

    def test_missing_delivery(self):
        sums=self.write('SHA256SUMS','0'*64+' *main.zip')
        self.assertEqual(len(check(self.root,sums,['optional.zip'])['blocked']),2)

    def test_invalid_list(self):
        line='0'*64+'  '
        for data in ('','bad',line+'../other',line+'a\n'+line+'A'):
            with self.subTest(data=data),self.assertRaises(ValueError):
                check(self.root,self.write('SHA256SUMS',data))

    def setUp(self):
        super().setUp()
        self.d=self.root/'demo'
        self.history=self.write('demo/ContentInfo/demo/ContentHistory.json',{'package-name':'demo'})
        size=self.history.stat().st_size
        self.write('demo/layout.json',dict(content=[dict(path='contentinfo/demo/contenthistory.json',size=size)]))
        self.meta=dict(content_type='SCENERY',package_version='1.0.0',total_package_size=str(size))
        self.write('demo/manifest.json',self.meta)
        self.archive=self.root/'out.zip'

    def test_renamed_root(self):
        with self.assertRaisesRegex(ValueError,'Unexpected package folder'):
            inspect(self.d,package_id='other')

    def test_history(self):
        self.write('demo/ContentInfo/demo/ContentHistory.json',{'package-name':'prev'})
        with self.assertRaisesRegex(ValueError,'ID mismatch'):
            inspect(self.d,package_id='demo')

    def test_total(self):
        self.write('demo/manifest.json',dict(self.meta,total_package_size='0'))
        with self.assertRaisesRegex(ValueError,'payload'):
            inspect(self.d,package_id='demo')

    def test_zip(self):
        root,files,_=inspect(self.d,package_id='demo')
        for condition in ('ok','edited','extra','missing'):
            with ZipFile(self.archive,'w') as z:
                for f in files:
                    if condition=='missing' and f==self.history:
                        continue
                    z.writestr(f.relative_to(self.root).as_posix(),f.read_bytes().replace(b'demo',b'prev')
                               if condition=='edited' else f.read_bytes())
                if condition=='extra':
                    z.writestr('other/file.txt','unexpected')
            if condition=='ok':
                self.assertEqual(len(compare_zip(root,files,self.archive)),64)
            else:
                with self.subTest(condition=condition), self.assertRaises(ValueError):
                    compare_zip(root,files,self.archive)


class Services(Fixture):
    sample='[general]\nscenario=sim\n[gate 1]\nthis_parking_pos=0 0 359.9\nairlinecodes=AAA BBB\nhasjetway=1\npushback=3\npushbackleftpos=0 1 2\n'
    rule={'gate 1':dict(airlinecodes=['BBB','AAA'],hasjetway=True,pushback=3,
                        position=dict(lat=0,lon=0,heading=0.1,tolerance_deg=0.3,tolerance_m=1))}

    def test_profile(self):
        profile=self.write('sample.ini',self.sample)
        old=self.write('old.ini',self.sample.replace('AAA','CCC'))
        self.assertTrue(compare(profile,self.rule,old)['baseline_checked'])

    def test_ambiguous_expectations(self):
        profile = self.write('profile.ini', self.sample)
        for obj in ('{"gate 1":{"hasjetway":false},"gate 1":{"hasjetway":true}}',
                    '{"gate 1":{"hasjetway":false,"hasjetway":true}}'):
            run = subprocess.run([sys.executable, '-B', '-S', Path(__file__).with_name('audit_gsx.py'),
                                  profile, self.write('stands.json', obj)], capture_output=True)
            self.assertEqual(run.returncode, 2)
            self.assertIn(b'Duplicate JSON key', run.stderr)

    def test_drift(self):
        for a,b in [('359.9','2.0'),('AAA','CCC'),('=1\n','=0\n'),('0 0 359','1 0 359'),('gate 1','gate 2')]:
            with self.subTest(a=a),self.assertRaises(ValueError):
                compare(self.write('edited.ini',self.sample.replace(a,b)),self.rule)

    def test_protected(self):
        old=self.write('old.ini',self.sample.replace('0 1 2','0 1 3'))
        with self.assertRaisesRegex(ValueError,'protected field'):
            compare(self.write('new.ini',self.sample),self.rule,old)


if __name__=='__main__':
    unittest.main()
