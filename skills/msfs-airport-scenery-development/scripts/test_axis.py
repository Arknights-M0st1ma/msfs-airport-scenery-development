"""Synthetic cases for check_axis, run with python -B scripts/test_axis.py."""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from check_axis import check
from geo_check import check as local


def fixture():
    # Independent equator check. South is right looking east.
    return dict(thresholds=[[0, 0], [0, 0.01]], tolerance_m=0.02, points=[
        dict(id='inbound', group='line', lat_lon=[0, -0.002], right_m=0, along_m=-222.639),
        dict(id='far', group='line', lat_lon=[0, 0.011], right_m=0, along_m=1224.514),
        dict(id='south', group='side', lat_lon=[-0.0002, 0.005], right_m=22.115),
        dict(id='north', group='side', lat_lon=[0.0002, 0.005], right_m=-22.115),
    ])


class TestAxis(unittest.TestCase):
    def test_origin_plane_and_chord_limit(self):
        # Same parallel across the dateline. Meridian convergence matters at this scale.
        site = dict(origin=[70, 179.94], axis_true_deg=90, points=[
            dict(id='east', lat_lon=[70, -179.92], expected_m=[5346.11046, -6.13761], tolerance_m=.001)])
        self.assertTrue(local(site)['points'][0]['passed'])
        site['points'][0]['lat_lon'] = [-70, -.06]
        with self.assertRaisesRegex(ValueError, 'Outside'):
            local(site)

    def test_invalid_control_types(self):
        point = dict(id='p', lat_lon=[0, 0], expected_m=[0, 0], tolerance_m=.1)
        site = dict(origin=[0, 0], axis_true_deg=90, points=[point])
        for patch in (dict(axis_true_deg=False), dict(origin='00'), dict(points=[point, point]),
                      dict(points=[dict(point, id=' ')]), dict(points=[dict(point, tolerance_m=True)]),
                      dict(points=[dict(point, lat_lon=[False, 0])]), dict(points=[dict(point, expected_m='00')])):
            with self.subTest(patch=patch), self.assertRaises(ValueError):
                local({**site, **patch})

    def test_signed_coordinates(self):
        out = check(fixture())
        self.assertTrue(out['passed'])
        self.assertAlmostEqual(out['threshold_separation_m'], 1113.195, places=2)
        self.assertEqual(out['inward_true_deg'], [90, 270])
        self.assertIsNone(out['groups']['side']['drift_m_per_km'])
        self.assertAlmostEqual(out['groups']['line']['drift_m_per_km'], 0)
        self.assertIsNone(out['points'][2]['delta_along_m'])
        self.assertLess(out['points'][0]['along_m'], 0)
        self.assertGreater(out['points'][1]['along_m'], out['threshold_separation_m'])

    def test_mirror_and_reversed_runway(self):
        data = fixture()
        data['points'][2]['right_m'] *= -1
        out = check(data)
        self.assertFalse(out['passed'])
        self.assertGreater(out['points'][2]['delta_right_m'], 44)
        rev = fixture()
        rev['thresholds'].reverse()
        out = check(rev)
        self.assertEqual(out['groups']['side']['failures'], 2)
        self.assertFalse(out['passed'])

    def test_displacement_and_drift(self):
        data = fixture()
        data['points'][0]['along_m'] += 1
        data['points'][1]['lat_lon'][0] = -0.0001
        out = check(data)
        self.assertEqual(out['groups']['line']['failures'], 2)
        self.assertAlmostEqual(out['points'][0]['delta_along_m'], -1, places=2)
        self.assertAlmostEqual(out['groups']['line']['drift_m_per_km'], 7.64, places=2)
        data['points'][0]['tolerance_m'] = 2
        data['points'][1]['tolerance_m'] = 12
        self.assertTrue(check(data)['passed'])

    def test_antimeridian_and_meridian(self):
        data = fixture()
        data['thresholds'] = [[0, 179.995], [0, -179.995]]
        for p, lon in zip(data['points'], [179.993, -179.994, 180, -180]):
            p['lat_lon'][1] = lon
        self.assertTrue(check(data)['passed'])
        data['thresholds'] = [[0, 0], [0.01, 0]]
        data['points'] = [dict(id='right', lat_lon=[0, 0.001], right_m=111.319)]
        self.assertTrue(check(data)['passed'])

    def test_inadequate_reference(self):
        data = fixture()
        cases = [
            {'points': []}, {'points': data['points'][:2]},
            {'points': data['points'] * 2}, {'tolerance_m': 0}, {'tolerance_m': float('inf')},
            {'thresholds': [[0, 0], [0, 0]]}, {'thresholds': [[0, 0], [1, 0]]},
            {'thresholds': [[0, 0], [0, 180]]}, {'thresholds': [[89, 0], [89, 0.01]]},
        ]
        for sample in [{'right_m': float('nan')}, {'along': 0}, {'id': ''},
                       {'lat_lon': [0, 1]}, {'lat_lon': [False, 0]}, {'tolerance_m': -1}]:
            cases.append({'points': [dict(data['points'][2], **sample)]})
        for patch in cases:
            with self.subTest(patch=patch), self.assertRaises(ValueError):
                check({**data, **patch})

    def test_summary(self):
        data = fixture()
        data['points'].extend(dict(data['points'][0], id=str(i), right_m=i) for i in range(1, 1001))
        with tempfile.TemporaryDirectory() as tmp:
            f = Path(tmp) / 'samples.json'
            f.write_text(json.dumps(data), encoding='utf-8')
            run = subprocess.run([sys.executable, '-B', '-S', Path(__file__).with_name('check_axis.py'),
                                  f, '--summary'], capture_output=True)
            self.assertEqual(run.returncode, 1, run.stderr)
            out = json.loads(run.stdout)
            self.assertNotIn('points', out)
            self.assertEqual((out['count'], out['failures']), (1004, 1000))
            self.assertEqual(out['groups'], check(data)['groups'])
            self.assertEqual([p['id'] for p in out['worst_failures']], ['1000','999','998','997','996'])

    def test_cli_codes_and_read_only(self):
        with tempfile.TemporaryDirectory() as tmp:
            f = Path(tmp) / 'test.json'
            data = fixture()
            for code in (0, 1, 2):
                if code == 1:
                    data['points'][0]['right_m'] = 1.0
                if code == 2:
                    data['points'] = []
                raw = json.dumps(data).encode('utf-8-sig')
                f.write_bytes(raw)
                p = subprocess.run([sys.executable, '-B', Path(__file__).with_name('check_axis.py'), f],
                                   capture_output=True)
                self.assertEqual(p.returncode, code, p.stderr)
                if code != 2:
                    self.assertEqual(json.loads(p.stdout)['passed'], code == 0)
                self.assertEqual(f.read_bytes(), raw)
                self.assertEqual(list(f.parent.iterdir()), [f])


if __name__ == '__main__':
    unittest.main()
