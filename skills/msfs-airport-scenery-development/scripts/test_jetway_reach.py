"""Synthetic stand checks including failures invisible at final contact."""
import json
import math
from pathlib import Path
import unittest

from jetway_reach import evaluate, screen, solve


class Reach(unittest.TestCase):
    def setUp(self):
        self.d = json.loads((Path(__file__).resolve().parents[1]/'assets/jetway.json').read_bytes())
        self.r = self.d['rig']
        self.g = self.d['stands'][0]
        self.s = self.d['stress']
        self.s.update(right_m=0, forward_m=0, yaw_deg=0, sill_m=0, test_normals=False)
        self.a = self.d['aircraft'].pop()
        self.d['aircraft'] = [self.a]

    def rows(self):
        return screen(self.d, self.d)['rows']

    def test_analytic_target_and_rotated_gear(self):
        self.g.update(parking_true_deg=350, object_true_deg=170)
        self.a.update(nose_right_m=.2)
        for mode, distance in (('spawn', math.hypot(16.6, 4, .2)),
                               ('bar', math.hypot(16.4, 6, .2))):
            keys, goal, zero = solve(self.g, self.a, mode, (0, 0, 0, 0, -90), self.r, self.s)
            self.assertAlmostEqual(keys[-1][2], distance)
            self.assertAlmostEqual(evaluate(self.r, self.g, zero, goal, keys[-1])[1], 0)
        _, goal, _ = solve(self.g, self.a, 'bar', (0, 0, 90, 0, -90), self.r, self.s)
        self.assertAlmostEqual(goal[0], 22)
        self.assertAlmostEqual(goal[1], -4.8)

    def test_approach_requires_more_compression(self):
        self.assertTrue(all(r['feasible'] for r in self.rows()))
        self.s['gaps_m'] = [6, 0]
        row = self.rows()[0]
        self.assertEqual(row['first']['sleeve_low']['stage'], 'approach 6 m')
        self.assertEqual(row['skipped_paths'], 1)
        self.assertEqual(row['unique_path_samples'], 0)
        self.assertEqual(row['feasible'], 0)

    def test_sweep_and_reserve(self):
        self.r['sweep_radius_m'] = .25
        self.g['obstacles'] = [dict(id='post', rf_m=[-6.3, 11.1], radius_m=.4)]
        row = self.rows()[0]
        self.assertEqual(row['first']['clearance/post']['stage'], 'sweep')
        self.assertGreater(row['target_margins']['clearance/post'], 0)
        self.assertEqual(row['feasible'], 0)
        self.g['obstacles'] = []
        self.r['limits']['sleeve'][1] = 17.1
        row = self.rows()[0]
        self.assertGreater(row['margins']['sleeve_high'], 0)
        self.assertEqual(row['failures']['sleeve_high'], 1)

    def test_hydraulics_and_orientation(self):
        self.g['grade_rf'] = [.04, 0]
        self.r['limits']['lift'][0] = -4.12
        self.assertIn('lift_low', self.rows()[0]['failures'])
        self.r['limits']['lift'][0] = -5
        self.g.update(grade_rf=[0, 0], object_true_deg=270)
        self.assertIn('heading_high', self.rows()[0]['failures'])
        self.g['object_true_deg'] = 180
        self.r['rates'][-1] = .001
        self.assertIn('lift_rate', self.rows()[0]['failures'])

    def test_structural_limits(self):
        for name, value in [('pocket_m', 0), ('head_gap_m', 1), ('min_overlap_m', 2)]:
            with self.subTest(name=name), self.assertRaises(ValueError):
                screen(dict(self.d, rig=dict(self.r, **{name:value})), self.d)
        self.s['gaps_m'] = [0]
        with self.assertRaises(ValueError):
            self.rows()

    def test_evidence_and_sensitivity(self):
        self.a.update(source='addon', gsx_minus_native=dict(door_rfu_m=[0, 0, -2], nose_forward_m=1))
        fleet = dict(aircraft=[self.a, dict(self.a, id='proxy', source='ai', gsx_minus_native=None),
                               dict(self.a, id='wide', span_m=42)],
                     unresolved=[dict(id='unknown', reason='missing exit')])
        report = screen(self.d, fleet, gsx=True)
        self.assertEqual(report['sets_by_source'], dict(ai=2, addon=2))
        self.assertEqual(report['sensitivity_sets'], 3)
        self.assertEqual(report['failed_sets'], 2)
        self.assertEqual(report['by_source']['addon/gsx_door']['feasible'], 0)
        self.assertEqual(report['by_source']['ai']['feasible'], 2)
        self.assertEqual(report['unresolved'], 1)
        self.assertEqual(report['excluded'], 1)
        self.assertTrue(all(r['feasible'] for r in report['rows'] if r['target'] != 'gsx_door'))
        self.assertNotIn('rows', screen(self.d, fleet, summary=True))

    def test_uncovered_stand_and_bad_sidecar(self):
        self.d['stands'].append(dict(self.g, id='smaller', span_limit_m=25))
        self.a.update(gsx_issue="No usable exit")
        report = screen(self.d, self.d, gsx=True)
        self.assertEqual(report['uncovered_stands'], ['smaller'])
        self.assertEqual(report['gsx_issues'], 1)
        self.assertEqual(report['sensitivity_sets'], 0)
