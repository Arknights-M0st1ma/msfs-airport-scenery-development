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
        with self.assertRaisesRegex(ValueError, 'file not found'):
            audit(self.ledger)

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
                         ['unhashed', 'missing', 'unsafe', 'unsafe'])
        self.assertEqual(len(result['blocked']), 4)
        self.assertIn('unknown rights', result['blocked'][0])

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


if __name__ == '__main__':
    unittest.main()
