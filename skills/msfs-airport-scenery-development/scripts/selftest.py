"""Generate a synthetic rehearsal in a NEW directory. These fixtures cannot be installed."""
import argparse
import csv
import json
import struct
import unittest
import zlib
from pathlib import Path
from zipfile import ZipFile

from init_project import create
from audit_evidence import audit as evidence
from geo_check import check
from audit_sdk import audit
from verify_package import inspect, pack


def write(path, data):
    path.parent.mkdir(parents=True,exist_ok=True)
    if not isinstance(data,str):
        data = json.dumps(data,ensure_ascii=False,indent=2)
    path.write_text(data+'\n',encoding='utf-8')
    return path


def rehearsal(d):
    create(d,'new')
    cases=[]
    def passed(label, condition):
        if not condition:
            raise RuntimeError('Unexpected result: '+label)
        cases.append(label)
    def reject(label, operation, reason):
        try:
            operation()
        except (ValueError,OSError) as e:
            passed(label, reason in str(e))
        else:
            raise RuntimeError('Incorrectly accepted: '+label)

    write(d/'SYNTHETIC-ONLY.txt','Not an airport. Do not install or distribute these data fixtures.')
    reject('refuse second initialization',lambda:create(d,'new'),'')
    for mode in ('enhance','port'):
        create(d/'tests'/mode,mode)
        passed('init '+mode,json.loads((d/'tests'/mode/'project.json').read_text())['mode']==mode)
    ledger=d/'evidence/evidence.csv'
    columns=ledger.read_text(encoding='utf-8').strip().split(',')
    with ledger.open('a',newline='',encoding='utf-8') as f:
        row=dict(id='M1',object='synthetic wall',source_uri='local:simulation',author='test',
                 capture_date='2000-01-01',claim='fixture',confidence='synthetic',use_scope='own')
        csv.DictWriter(f,columns).writerow(row)
    passed('original record',not evidence(ledger)['blocked'])
    restricted=d/'tests/unknown.csv'
    restricted.write_bytes(ledger.read_bytes().replace(b',own,',b',unknown,'))
    passed('unknown permission blocked',bool(evidence(restricted)['blocked']))
    lib=d/'tests/dependency.csv'
    lib.write_bytes(ledger.read_bytes().replace(b',own,',b',dependency,'))
    passed('dependency without terms blocked',len(evidence(lib)['blocked'])==3)

    # Equatorial dummy site. A point north must lie LEFT of the eastbound axis.
    geo=dict(origin=[0,0],axis_true_deg=90,axis_endpoints=[[0,-0.005],[0,0.005]],
             points=[dict(id=k,lat_lon=p,expected_m=q,tolerance_m=.1)
                     for k,p,q in [('east',[0,.001],[111.32,0]),('north',[.001,0],[0,-110.57]),
                                   ('corner',[-.001,-.001],[-111.32,110.57])]])
    write(d/'tests/anchors.json',geo)
    result=check(geo)
    passed('three independent control points',all(r['passed'] for r in result['points']))
    passed('axis bearing and length',abs(result['heading_delta_deg'])<.001 and abs(result['separation_m']-1113.19)<.05)
    geo['points'][1]['expected_m'][1]*=-1
    passed('mirror error detected',not check(geo)['points'][1]['passed'])

    sdk=d/'sdk'
    project=write(sdk/'Project.xml','<Project><Packages><Package>Definitions/demo.xml</Package></Packages></Project>')
    write(sdk/'Definitions/demo.xml','<AssetPackage Version="0.0.1"><AssetGroups>'
          '<AssetGroup Name="scene"><Type>BGL</Type><AssetDir>Scene</AssetDir></AssetGroup>'
          '<AssetGroup Name="art"><Type>ModelLib</Type><AssetDir>Art</AssetDir></AssetGroup>'
          '</AssetGroups></AssetPackage>')
    scene = """<FSData><Airport ident="DEMO">
      <TaxiwayPoint index="0"/><TaxiwayPoint index="1"/><TaxiwayPoint index="2"/>
      <TaxiwayParking index="3" type="GATE_SMALL" name="GATE" number="8" lat="0.001" lon="0"/>
      <TaxiwayPath type="RUNWAY" start="0" end="1"/>
      <TaxiwayPath type="TAXI" start="1" end="2"/>
      <TaxiwayPath type="PARKING" start="2" end="3"/>
      <Jetway gateName="GATE" parkingNumber="8"><SceneryObject><SimObject containerTitle="SYNTHETIC"/></SceneryObject></Jetway>
      <LightPreset name="test"/><ApronEdgeLights><EdgeLights preset="test"/></ApronEdgeLights>
      <ProjectedMesh displayName="Test surface"/>
    </Airport><Rectangle><Heightmap width="2" data="1 2 3 4"/></Rectangle></FSData>"""
    xml=write(sdk/'Scene/test.xml',scene)
    art=sdk/'Art'
    write(art/'Sample.xml','<ModelInfo><LODS><LOD minSize="0"/></LODS></ModelInfo>')
    buf=struct.pack('<9f',0,0,0,1,0,0,0,1,0)
    (art/'sample.bin').write_bytes(buf)
    def chunk(tag,b):
        return struct.pack('>I',len(b))+tag+b+struct.pack('>I',zlib.crc32(tag+b))
    (art/'surface.png').write_bytes(b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>IIBBBBB',1,1,8,2,0,0,0))+
                                  chunk(b'IDAT',zlib.compress(bytes((0,127,127,127))))+chunk(b'IEND',b''))
    write(art/'surface.png.xml','<BitmapConfiguration/>')
    model=dict(asset={'version':'2.0'},buffers=[dict(uri='sample.bin',byteLength=len(buf))],
               bufferViews=[dict(buffer=0,byteLength=len(buf))],
               accessors=[dict(bufferView=0,componentType=5126,count=3,type='VEC3',min=[0,0,0],max=[1,1,0])],
               meshes=[dict(primitives=[dict(attributes={'POSITION':0})])],nodes=[dict(mesh=0)],
               scenes=[dict(nodes=[0])],scene=0,images=[dict(uri='surface.png')])
    gltf=write(art/'Sample_LOD00.gltf',model)
    def sdk_check():
        return audit(project,True,True)
    source=sdk_check()
    passed('active SDK inputs',source['counts']['resource_refs']==2 and source['airports'][0]['parking']==1)
    passed('source budget counts',source['inventory']['triangles_by_filename_lod']=={'00':1} and source['inventory']['png_pixels']==1)
    for old,new,reason in [('type="TAXI"','type="CLOSED"','no local route'),
                           ('parkingNumber="8"','parkingNumber="9"','unresolved jetway'),
                           ('preset="test"','preset="unknown"','missing local light preset'),
                           ('data="1 2 3 4"','data="1 2 3"','Invalid heightmap data')]:
        write(xml,scene.replace(old,new))
        reject(reason,sdk_check,reason)
    write(xml,scene)
    write(gltf,dict(model,images=[dict(uri='absent.png')]))
    reject('missing image',sdk_check,'missing')
    write(gltf,dict(model,buffers=[dict(uri='sample.bin',byteLength=52)]))
    reject('buffer mismatch',sdk_check,'Buffer size mismatch')
    write(gltf,dict(model,accessors=[dict(count=4)]))
    reject('triangle count',sdk_check,'Invalid triangle list')
    write(gltf,model)
    passed('restored inputs',sdk_check()==source)

    built=d/'builds/NOT-A-REAL-PACKAGE'
    report=write(d/'tests/synthetic-report.xml','<Report/>')
    write(built/'manifest.json',dict(package_version='0.0.1',content_type='SCENERY',export_type='Community'))
    dummy=write(built/'scenery/fixture.txt','Simulated inventory. No BGL or simulator content.')
    item={'path':'scenery/fixture.txt','size':dummy.stat().st_size}
    layout=write(built/'layout.json',dict(content=[item]))
    def inventory():
        return inspect(built,report,'0.0.1',[item['path']])
    write(report,'<Report><RPTError/></Report>')
    reject('compiler error despite clean inventory',inventory,'RPTError')
    write(report,'<Report/>')
    for items,reason in [([dict(item,size=0)],'wrong size'),([item,item],'Duplicate'),
                         ([dict(item,path='../outside')],'Invalid package path')]:
        write(layout,dict(content=items))
        reject(reason,inventory,reason)
    write(layout,dict(content=[item]))
    root,files,ver=inventory()
    out=d/'tests/NOT-INSTALLABLE.zip'
    sha=pack(root,files,out)
    with ZipFile(out) as z:
        passed('isolated ZIP readback',len(z.namelist())==3 and z.testzip() is None)
    reject('no overwrite',lambda:pack(root,files,out),'already exists')
    # Import only bundled suites, never discover tests under the user's input path.
    from test_airport import Airport, Delivery, Services
    import test_axis, test_controls, test_uv, test_triage, test_floodlights, test_airfield_alignment
    import test_jetway_fleet, test_jetway_mesh, test_jetway_reach, test_jetway_rig
    suite=unittest.TestSuite()
    loader=unittest.defaultTestLoader
    for cls in (Airport, Delivery, Services):
        suite.addTests(loader.loadTestsFromTestCase(cls))
    for module in (test_axis, test_controls, test_uv, test_triage, test_floodlights, test_airfield_alignment,
                   test_jetway_fleet, test_jetway_mesh, test_jetway_reach, test_jetway_rig):
        suite.addTests(loader.loadTestsFromModule(module))
    def case_ids(group):
        for test in group:
            if isinstance(test, unittest.TestSuite):
                yield from case_ids(test)
            else:
                yield test.id()
    added=list(case_ids(suite))
    checks=unittest.TextTestRunner(verbosity=1).run(suite)
    if not checks.wasSuccessful() or checks.skipped or checks.testsRun!=len(added):
        raise RuntimeError('Incomplete extended regression checks')
    cases.extend(added)
    result=dict(cases=cases,passed=len(cases),sdk_input=source,synthetic_hash=sha,
                excluded=['SDK compilation','simulator and AI','GSX','actual visuals','publication'])
    write(d/'tests/results.json',result)
    return len(cases)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('new_directory',type=Path)
    a=p.parse_args()
    print(rehearsal(a.new_directory.resolve()),'synthetic checks passed. SDK and simulation not run.')
