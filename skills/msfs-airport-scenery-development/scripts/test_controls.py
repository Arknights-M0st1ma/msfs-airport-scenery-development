"""Synthetic tests for horizontal controls, evidence lookups and linked records."""
import csv
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from audit_evidence import audit
from geo_check import check
from init_project import create


HERE = Path(__file__).resolve().parent


def cli(script, *args):
    return subprocess.run([sys.executable, '-B', '-S', '-X', 'utf8', HERE/script, *args],
                          encoding='utf-8', capture_output=True)


class Controls(unittest.TestCase):
    def setUp(self):
        self.site = dict(origin=[0, 0], axis_true_deg=90, points=[
            dict(id='E', lat_lon=[0, .001], expected_m=[111.3195, 0], tolerance_m=.01),
            dict(id='W', lat_lon=[0, -.001], expected_m=[-111.3195, 0], tolerance_m=.01),
            dict(id='N', lat_lon=[.001, 0], expected_m=[0, -110.5743], tolerance_m=.01)])
        self.points = self.site['points']

    def test_mixed_input(self):
        self.points.append(dict(id='estimate', lat_lon=[0, 0]))
        result = check(self.site, calibrate=True)
        self.assertEqual(result['tested'], 3)
        self.assertTrue(result['calibration']['passed'])
        self.assertEqual(set(result['calibration']['triangle']), {'E', 'W', 'N'})

    def test_conversion_only(self):
        for p in self.points:
            del p['expected_m'], p['tolerance_m']
        self.assertEqual(check(self.site)['tested'], 0)
        with self.assertRaisesRegex(ValueError, 'three'):
            check(self.site, calibrate=True)

    def test_two_controls_insufficient(self):
        del self.points[-1]['expected_m']
        with self.assertRaisesRegex(ValueError, 'three'):
            check(self.site, calibrate=True)

    def test_duplicate_ids_or_positions(self):
        for key in ('id', 'lat_lon', 'expected_m'):
            with self.subTest(key=key):
                before = self.points[1][key]
                self.points[1][key] = self.points[0][key]
                with self.assertRaises(ValueError):
                    check(self.site, calibrate=True)
                self.points[1][key] = before

    def test_collinear_measured(self):
        self.points[2]['lat_lon'] = [0, 0]
        with self.assertRaisesRegex(ValueError, 'Collinear'):
            check(self.site, calibrate=True)

    def test_collinear_expected(self):
        self.points[2]['expected_m'] = [0, 0]
        with self.assertRaisesRegex(ValueError, 'Collinear'):
            check(self.site, calibrate=True)

    def test_off_axis_point_after_collinear_triple(self):
        self.points.insert(2, dict(id='origin', lat_lon=[0, 0], expected_m=[0, 0], tolerance_m=0))
        self.assertTrue(check(self.site, calibrate=True)['calibration']['passed'])

    def test_mirror_with_loose_tolerance(self):
        self.points[2].update(expected_m=[0, 110.5743], tolerance_m=300)
        result = check(self.site, calibrate=True)
        self.assertTrue(all(p['passed'] for p in result['points']))
        self.assertFalse(result['calibration']['orientation_match'])
        with tempfile.TemporaryDirectory() as d:
            f = Path(d)/'controls.json'
            f.write_text(json.dumps(self.site), encoding='utf-8')
            run = cli('geo_check.py', f, '--calibrate')
            self.assertEqual(run.returncode, 1, run.stderr)
            self.assertFalse(json.loads(run.stdout)['calibration']['passed'])

    def test_outside_tolerance(self):
        self.points[0]['expected_m'][0] += 1
        result = check(self.site, calibrate=True)
        self.assertTrue(result['calibration']['orientation_match'])
        self.assertFalse(result['points'][0]['passed'])
        self.assertFalse(result['calibration']['passed'])


class References(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        root = Path(temp.name)
        self.facilities = root/'facilities.csv'
        self.assets = root/'assets.csv'
        self.ledger = root/'evidence.csv'
        self.write_ledger(dict(id='A'), dict(id='B'))
        self.facilities.write_text('id,evidence_id\nF1,a\n', encoding='utf-8-sig')

    def write_ledger(self, *rows):
        header = (HERE.parent/'assets/evidence.csv').read_text(encoding='utf-8-sig').strip().split(',')
        defaults = dict(object='sample', source_uri='local:test', author='test',
                        capture_date='2000-01-01', claim='fixture', confidence='synthetic', use_scope='own')
        with self.ledger.open('w', encoding='utf-8-sig', newline='') as f:
            writer = csv.DictWriter(f, header)
            writer.writeheader()
            for row in rows:
                writer.writerow({**defaults, **row})

    def test_find_matches_only_and_leaves_ledger_intact(self):
        self.write_ledger(dict(id='A', claim='Apron\n' + 'detail ' * 60, use_scope='reference',
                               source_uri='https://example.invalid/chart', effective_to='2000-02-01',
                               permission_record='private details'),
                          dict(id='B', use_scope='unknown', local_file='missing', sha256='0' * 64))
        before = self.ledger.read_bytes()
        run = cli('audit_evidence.py', self.ledger, '--find', ' APRON ')
        self.assertEqual(run.returncode, 0, run.stderr)
        result = json.loads(run.stdout)
        self.assertEqual(result['records'], 2)
        item, = result['matches']
        self.assertEqual((item['id'], item['effective_to'], item['use_scope'], item['file_state']),
                         ('A', '2000-02-01', 'reference', 'metadata_only'))
        self.assertTrue(item['claim'].startswith('Apron detail') and item['claim'].endswith('...'))
        self.assertTrue(result['review'])
        self.assertNotIn('private details', run.stdout)
        self.assertEqual(before, self.ledger.read_bytes())
        self.assertEqual(audit(self.ledger, find='INVALID/chart')['matches'], [item])
        with patch('audit_evidence.lookup_file', return_value='metadata_only') as lookup:
            self.assertIn('unknown rights', audit(self.ledger)['blocked'][0])
            self.assertEqual(lookup.call_count, 1)

    def test_shared_file_hashed_once_and_each_claim_checked(self):
        cache = self.ledger.parent/'private/photo.bin'
        cache.parent.mkdir()
        cache.write_bytes(b'synthetic')
        expected = hashlib.sha256(cache.read_bytes()).hexdigest()
        self.write_ledger(dict(id='A', local_file='private/photo.bin', sha256=expected.upper()),
                          dict(id='B', local_file='private/photo.bin', sha256='0' * 64))
        with patch('audit_evidence.hashlib.sha256', wraps=hashlib.sha256) as digest:
            result = audit(self.ledger, find='PHOTO.bin')
            digest.assert_called_once_with()
        self.assertEqual([r['file_state'] for r in result['matches']], ['verified', 'changed'])
        self.assertEqual(result['blocked'], ['B local file changed'])
        self.assertEqual(len(audit(self.ledger, find=expected)['matches']), 1)
        with self.assertRaisesRegex(ValueError, 'B source checksum changed'):
            audit(self.ledger)

    def test_find_file_problems_and_rights(self):
        self.write_ledger(dict(id='A', local_file='facilities.csv', use_scope='unknown'),
                          dict(id='B', local_file='missing.jpg'), dict(id='C', local_file='../out.jpg'),
                          dict(id='D', local_file='//example.invalid/share/photo.jpg'))
        run = cli('audit_evidence.py', self.ledger, '--find', 'sample')
        self.assertEqual(run.returncode, 1, run.stderr)
        result = json.loads(run.stdout)
        self.assertEqual([r['file_state'] for r in result['matches']],
                         ['quarantined', 'missing', 'unsafe', 'unsafe'])
        self.assertEqual(len(result['blocked']), 4)
        self.assertIn('unknown rights', result['blocked'][0])
        self.assertEqual(audit(self.ledger)['blocked'], result['blocked'])

    def test_declared_material_and_observation(self):
        self.write_ledger(dict(id='A', permission_record='creator log', permitted_uses='author|runtime'),
                          dict(id='B', use_scope='reference'), dict(id='C', use_scope='unknown'),
                          dict(id='D', use_scope='licensed', permission_record='license',
                               terms_uri='local:terms', attribution='credit', permitted_uses='runtime,modify'))
        self.assets.write_text('asset_id,evidence_ids,material_ids\nM1,B,a;D\nM2,,A\n', encoding='utf-8')
        args = ('audit_evidence.py', self.ledger, '--assets', self.assets)
        success = cli(*args, '--use', 'runtime')
        self.assertEqual(success.returncode, 0, success.stderr)
        result = json.loads(success.stdout)
        self.assertEqual((result['related_rows'], result['materials']), (2, 2))
        self.assertTrue(result['review'])
        self.assertEqual(cli(*args).returncode, 2)
        self.assertEqual(cli(*args, '--use', 'source').returncode, 1)
        self.assertEqual(cli('audit_evidence.py', self.ledger, '--use', 'source').returncode, 2)

    def test_material_permissions_and_missing_inputs(self):
        self.assets.write_text('asset_id,material_ids\nM1,A\n', encoding='utf-8')
        valid = dict(id='A', permission_record='record', attribution='credit',
                     permitted_uses='modify', terms_uri='local:terms')
        for change in (dict(use_scope='unknown'), dict(use_scope='reference'),
                       dict(use_scope='dependency'), dict(use_scope='licensed', terms_uri=''),
                       dict(author=''), dict(source_uri=''), dict(permission_record=''),
                       dict(permitted_uses='*'), dict(permitted_uses='modify;invalid')):
            self.write_ledger({**valid, **change})
            with self.subTest(change=change), patch('audit_evidence.lookup_file') as lookup:
                self.assertTrue(audit(self.ledger, assets=[self.assets], use='modify')['blocked'])
                lookup.assert_not_called()
        self.assets.write_text('asset_id,evidence_ids,material_ids\nM1,A,\nM2,A,U\n', encoding='utf-8')
        blocked = audit(self.ledger, assets=[self.assets], use='author')['blocked']
        self.assertIn('M1', blocked[0])
        self.assertIn('unresolved evidence ID U', blocked[-1])

    def test_effective_windows_and_historical_capture(self):
        self.write_ledger(dict(id='chart', effective_from='2026-01-01', effective_to='2026-02-01'),
                          dict(id='photo', capture_date='2014-02-02'))
        self.assertFalse(audit(self.ledger, as_of='2026-02-01')['blocked'])
        self.assertEqual(len(audit(self.ledger, as_of='2026-02-02')['blocked']), 1)
        photo = audit(self.ledger, as_of='2026-02-02', find='photo')
        self.assertFalse(photo['blocked'])
        self.assertEqual(photo['windows_checked'], 0)
        self.assertTrue(any('currency unconfirmed' in issue for issue in photo['review']))
        self.write_ledger(dict(id='chart', effective_from='2026-01-01'))
        self.assertIn('incomplete', audit(self.ledger, as_of='2026-01-02')['blocked'][0])
        for day in ('2026-02-30', '20260102'):
            with self.assertRaises(ValueError):
                audit(self.ledger, as_of=day)

    def test_reference_cache_requires_permission(self):
        self.write_ledger(dict(id='A', use_scope='reference', local_file='photo.jpg'))
        with patch('audit_evidence.lookup_file') as lookup:
            result = audit(self.ledger, find='photo')
            lookup.assert_not_called()
        self.assertIn('permission to cache', result['blocked'][0])
        self.assertEqual(result['matches'][0]['file_state'], 'quarantined')

    def test_full_cache_check(self):
        self.write_ledger(dict(id='A', local_file='missing.bin', sha256='0'*64))
        with self.assertRaisesRegex(ValueError, 'file not found'):
            audit(self.ledger)
        self.write_ledger(dict(id='A', local_file='../elsewhere', sha256='0'*64))
        with patch.object(Path, 'lstat', side_effect=AssertionError('unexpected cache access')):
            self.assertEqual(audit(self.ledger, find='sample')['matches'][0]['file_state'], 'unsafe')

    def test_find_empty_and_invalid_queries(self):
        self.assertEqual(audit(self.ledger, find='not present')['matches'], [])
        self.write_ledger()
        self.assertEqual(audit(self.ledger, find='apron')['matches'], [])
        with self.assertRaisesRegex(ValueError, 'Empty evidence ledger'):
            audit(self.ledger)
        for args in (('--find', ' '), ('--find', 'apron', '--related', self.facilities)):
            self.assertEqual(cli('audit_evidence.py', self.ledger, *args).returncode, 2)

    def test_several_tables_and_sources(self):
        self.assets.write_text('asset_id,evidence_ids\nM1,A; B\nM2,a|B\nM3,"A,B"\n', encoding='utf-8')
        result = audit(self.ledger, related=[self.assets, self.facilities])
        self.assertEqual(result['related_rows'], 4)
        self.assertEqual(result['blocked'], [])

    def test_absent_source_reports_table_line_and_object(self):
        self.assets.write_text('asset_id,evidence_ids,note\nM1,A,"one\ntwo"\nM2,A;X,bad\n',
                               encoding='utf-8')
        run = cli('audit_evidence.py', self.ledger, '--related', self.facilities, '--related', self.assets)
        self.assertEqual(run.returncode, 1, run.stderr)
        result = json.loads(run.stdout)
        self.assertEqual(result['related_rows'], 3)
        self.assertEqual(len(result['blocked']), 1)
        for name in ('assets.csv:4', 'M2', 'X'):
            self.assertIn(name, result['blocked'][0])

    def test_blank_or_incomplete_reference(self):
        self.assets.write_text('facility_id,evidence_ids\nF2,\nF3,A;\n,B\n', encoding='utf-8')
        self.assertEqual(len(audit(self.ledger, [self.assets])['blocked']), 3)

    def test_reject_empty_or_malformed_related_table(self):
        for content in ('id,evidence_id\n', 'id,other\nF4,A\n', 'id,evidence_id\nF5,A,B\n'):
            with self.subTest(content=content):
                self.assets.write_text(content, encoding='utf-8')
                with self.assertRaises(ValueError):
                    audit(self.ledger, related=[self.assets])


    def plan(self, changes=None, extra=None):
        self.needs = self.ledger.parent/'needs.csv'
        with (HERE.parent/'assets/needs.csv').open(encoding='utf8', newline='') as source:
            rows = list(csv.DictReader(source))
        with self.needs.open('w', encoding='utf8', newline='') as f:
            writer = csv.DictWriter(f, rows[0].keys())
            writer.writeheader()
            for row in rows:
                values = (changes or {}).get(row['module'], {})
                if values is not None:
                    row.update(status='na', summary='Outside requested scope', next_action='')
                    writer.writerow({**row, **values})
            if extra:
                writer.writerow({**row, **extra})

    def handoff(self):
        return audit(self.ledger, handoff=self.needs, as_of='2000-01-15')

    def test_handoff_new_and_incomplete(self):
        create(self.ledger.parent/'new', 'new')
        root = self.ledger.parent/'new/evidence'
        args = ('audit_evidence.py', root/'evidence.csv', '--handoff', root/'needs.csv')
        self.assertEqual(cli(*args).returncode, 2)
        run = cli(*args, '--as-of', '2000-01-15')
        self.assertEqual(run.returncode, 1, run.stderr)
        self.assertEqual(len(json.loads(run.stdout)['modules']), 12)
        planned = root/'needs.csv'
        planned.write_text(planned.read_text(encoding='utf8').replace(',gap,', ',na,'), encoding='utf8')
        report = audit(root/'evidence.csv', handoff=planned, as_of='2000-01-15')
        self.assertIn('template summary', report['blocked'][0])
        self.plan({'terrain': None})
        issues = self.handoff()['blocked']
        self.assertIn('terrain missing reference need', issues)
        self.assertIn('No ready needs', issues)
        self.plan(extra=dict(id='ops'))
        with self.assertRaisesRegex(ValueError, 'duplicate ID'):
            self.handoff()

    def test_handoff_current_and_open_period(self):
        self.plan({'navigation': dict(status='ready', evidence_ids='A', summary='Aid status verified')})
        chart = dict(id='A', category='chart', method='Authority index', published_date='1999-12-31',
                     effective_from='2000-01-01', effective_to='2000-01-15', accessed_date='2000-01-17')
        for changes in ({}, dict(effective_to='', verified_through='2000-01-16')):
            self.write_ledger({**chart, **changes})
            self.assertEqual(self.handoff()['blocked'], [])
        for changes in (dict(category='photo'), dict(method=''), dict(published_date=''),
                        dict(effective_to=''), dict(effective_from=''), dict(effective_to='2000-01-14'),
                        dict(published_date='2000-01-16'), dict(accessed_date='1999-12-01'),
                        dict(effective_to='', verified_through='2000-01-18'),
                        dict(effective_to='2000-01-10', verified_through='2000-01-16')):
            self.write_ledger({**chart, **changes})
            with self.subTest(change=changes):
                self.assertEqual(self.handoff()['modules']['navigation']['gaps'], ['NAV'])

    def test_handoff_lookup_consistency(self):
        self.plan({'operations': dict(status='ready', evidence_ids='A', summary='Hours confirmed')})
        source = dict(id='A', category='operations', method='Authority index', published_date='1999-12-20',
                      effective_from='2000-01-01', accessed_date='2000-01-17', verified_through='2000-01-15')
        for end, valid in [('2000-01-15', True), ('2000-01-14', False), ('2000-01-18', False)]:
            self.write_ledger({**source, 'verified_through':end})
            report = audit(self.ledger, find='sample', as_of='2000-01-15')
            self.assertEqual(report['windows_checked'], 1)
            self.assertEqual(not report['blocked'], valid)
            self.assertEqual(not self.handoff()['blocked'], valid)
        self.plan({'primary': dict(status='ready', evidence_ids='A', summary='Door count')})
        self.write_ledger(dict(id='A', category='video', accessed_date='2000-01-15'))
        self.assertIn('missing video', self.handoff()['blocked'][0])

    def test_handoff_mixed_readiness(self):
        self.write_ledger(dict(id='A', category='video', use_scope='reference', view_or_page='00:31',
                               source_uri='https://example.invalid/view', accessed_date='2000-01-15'),
                          dict(id='B', use_scope='unknown', local_file='missing'))
        ready = dict(status='ready', evidence_ids='A', summary='Confirmed view')
        self.plan({'lighting': ready}, extra=dict(id='ice', module='seasonal', kind='reference', **ready))
        run = cli('audit_evidence.py', self.ledger, '--handoff', self.needs, '--as-of', '2000-01-15')
        self.assertEqual(run.returncode, 0, run.stderr)
        self.assertEqual(json.loads(run.stdout)['modules']['seasonal']['ready'], ['ice'])
        self.plan({'lighting': ready, 'materials': ready, 'secondary': ready,
                   'terrain': dict(status='conflict', evidence_ids='a;B', next_action='Obtain survey'),
                   'jetways': dict(status='ready', evidence_ids='missing')})
        with patch('audit_evidence.lookup_file', return_value='metadata_only') as lookup:
            result = self.handoff()
            self.assertEqual(lookup.call_count, 2)
        self.assertEqual(result['modules']['lighting']['ready'], ['LGT'])
        for module in ('materials', 'terrain', 'jetways'):
            self.assertTrue(result['modules'][module]['gaps'])
        self.plan({'primary': dict(status='conflict', evidence_ids='A;a')})
        issues = self.handoff()['blocked'][0]
        self.assertIn('both conflicting claims', issues)
        self.assertIn('next_action', issues)

    def test_module_intake(self):
        self.write_ledger(dict(id='A', category='video', use_scope='reference', view_or_page='01:43:20',
                               accessed_date='2000-01-12', permission_record='private credit note'),
                          dict(id='B', category='photo', accessed_date='2000-01-13', local_file='missing'))
        ready = dict(status='ready', evidence_ids='a', summary='Opaque canopy')
        self.plan({'primary': ready, 'terrain': dict(ready, evidence_ids='B')})
        with patch('audit_evidence.lookup_file', return_value='metadata_only') as lookup:
            report = audit(self.ledger, handoff=self.needs, module='primary', as_of='2000-01-15')
            self.assertEqual(lookup.call_count, 1)
        self.assertFalse(report['blocked'])
        self.assertEqual(report['decisions']['BLD']['sources'], ['A'])
        self.assertEqual(list(report['sources']), ['A'])
        self.assertNotIn('private credit note', json.dumps(report))
        self.assertTrue(audit(self.ledger, handoff=self.needs, module='terrain', as_of='2000-01-15')['blocked'])
        with self.assertRaises(ValueError):
            audit(self.ledger, handoff=self.needs, module='typo', as_of='2000-01-15')

    def test_handoff_material_cache_and_grant(self):
        self.plan({'materials': dict(status='ready', evidence_ids='A', summary='For authoring')})
        (self.ledger.parent/'image.bin').write_bytes(b'fixture')
        item = dict(id='A', category='texture', accessed_date='2000-01-01', use_scope='licensed',
                    attribution='credit', permission_record='grant', terms_uri='urn:license',
                    permitted_uses='author', local_file='image.bin', sha256=hashlib.sha256(b'fixture').hexdigest())
        self.write_ledger(item)
        self.assertEqual(self.handoff()['blocked'], [])
        for changes in (dict(sha256=''), dict(sha256='1'*64), dict(local_file='missing'),
                        dict(local_file='', sha256=''), dict(permitted_uses='runtime'),
                        dict(permission_record=''), dict(confidence='unverified')):
            self.write_ledger({**item, **changes})
            with self.subTest(change=changes):
                self.assertEqual(self.handoff()['modules']['materials']['gaps'], ['MAT'])


if __name__ == '__main__':
    unittest.main()
