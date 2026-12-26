"""Run with python -B -S scripts/test_airfield_alignment.py. All data are synthetic."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from airfield_alignment import check


def fixture():
    # Eastbound on the equator. One millidegree is 111.319 m east or 110.574 m north.
    controls = dict(thresholds=[[0, 0], [0, .01]], points=[])
    observed = dict(points=[])
    for key, end, group, along, right, lat, lon in [
        ('a', 'A', 'threshold', 0, 0, 0, 0),
        ('b', 'B', 'threshold', 0, 0, 0, .01),
        ('paint', 'A', 'stripe', 556.597, 0, 0, .005),
        ('west', 'A', 'approach', -111.319, 0, 0, -.001),
        ('east', 'B', 'approach', -222.639, 0, 0, .012),
        ('papi-a', 'A', 'papi', 222.639, -33.172, .0003, .002),
        ('papi-b', 'B', 'papi', 333.958, -44.230, -.0004, .007),
        ('sock', 'B', 'wind', 445.278, 110.574, .001, .006),
    ]:
        controls['points'].append(dict(id=key, end=end, group=group, along_m=along, right_m=right,
                                       tolerance_m=.02, source='survey'))
        observed['points'].append(dict(id=key, lat_lon=[lat, lon], source='export'))
    return controls, observed


class TestAirfieldAlignment(unittest.TestCase):
    def test_both_ends_and_shuffled_observations(self):
        controls, observed = fixture()
        observed['points'].reverse()
        out = check(controls, observed)
        self.assertTrue(out['passed'])
        self.assertEqual(out['groups']['B']['papi']['count'], 1)
        self.assertEqual(out['groups']['A']['papi']['count'], 1)
        for ref, row in zip(controls['points'], out['points']):
            self.assertEqual(row['id'], ref['id'])
            self.assertAlmostEqual(row['along_m'], ref['along_m'], places=2)
            self.assertAlmostEqual(row['right_m'], ref['right_m'], places=2)
            self.assertEqual((row['expected_source'], row['observed_source']), ('survey', 'export'))

    def test_wrong_side_and_station_at_reciprocal_end(self):
        controls, observed = fixture()
        observed['points'][-2]['lat_lon'] = [.0004, .006]
        observed['points'][4]['lat_lon'] = [0, .008]
        out = check(controls, observed)
        self.assertFalse(out['passed'])
        self.assertAlmostEqual(out['points'][-2]['delta_right_m'], 88.46, places=2)
        self.assertAlmostEqual(out['points'][-2]['delta_along_m'], 111.32, places=2)
        self.assertAlmostEqual(out['points'][4]['delta_along_m'], 445.28, places=2)
        self.assertEqual(out['groups']['A']['papi']['failures'], 0)
        self.assertEqual(out['groups']['B']['approach']['failures'], 1)

    def test_planar_tolerance_and_shifted_threshold(self):
        controls, observed = fixture()
        observed['points'][0]['lat_lon'] = [.00000015, .00000015]
        out = check(controls, observed)
        self.assertFalse(out['passed'])
        row = out['points'][0]
        self.assertLess(abs(row['delta_along_m']), .02)
        self.assertLess(abs(row['delta_right_m']), .02)
        self.assertGreater(row['error_m'], .02)
        controls['points'][0]['tolerance_m'] = .03
        self.assertTrue(check(controls, observed)['passed'])

    def test_incomplete_or_surplus_evidence(self):
        controls, observed = fixture()
        for rows in ([], observed['points'][:-1], observed['points'] * 2,
                     observed['points'] + [dict(observed['points'][0], id='extra')]):
            with self.assertRaises(ValueError):
                check(controls, dict(points=rows))
        for indices in (slice(1, None), slice(None, 5)):
            with self.assertRaises(ValueError):
                check(dict(controls, points=controls['points'][indices]),
                      dict(points=observed['points'][indices]))
        with self.assertRaisesRegex(ValueError, 'Duplicate'):
            check(dict(controls, points=controls['points'] * 2), observed)

    def test_bad_inputs(self):
        for patch in (dict(end='West'), dict(id=' '), dict(group=''), dict(source='EXPORT'),
                      dict(tolerance_m=True), dict(tolerance_m=0), dict(along_m=None),
                      dict(right_m=float('nan')), dict(tolerance=10)):
            controls, observed = fixture()
            controls['points'][3].update(patch)
            with self.subTest(patch=patch), self.assertRaises(ValueError):
                check(controls, observed)
        controls, observed = fixture()
        del controls['points'][4]['tolerance_m']
        with self.assertRaises(ValueError):
            check(controls, observed)

    def test_cli_read_only_and_exit_status(self):
        controls, observed = fixture()
        with tempfile.TemporaryDirectory() as folder:
            files = [Path(folder, name) for name in ('plan.json', 'readback.json')]
            for code in (0, 1, 2):
                if code == 1:
                    observed['points'][2]['lat_lon'] = [0, .006]
                if code == 2:
                    observed['points'].pop()
                before = [json.dumps(x).encode('utf-8-sig') for x in (controls, observed)]
                for path, raw in zip(files, before):
                    path.write_bytes(raw)
                script = Path(__file__).with_name('airfield_alignment.py')
                run = subprocess.run([sys.executable, '-B', '-S', script, *files], capture_output=True)
                self.assertEqual(run.returncode, code, run.stderr)
                if code == 2:
                    self.assertIn(b'Missing', run.stderr)
                else:
                    self.assertEqual(json.loads(run.stdout)['passed'], code == 0)
                self.assertEqual([path.read_bytes() for path in files], before)


if __name__ == '__main__':
    unittest.main()
