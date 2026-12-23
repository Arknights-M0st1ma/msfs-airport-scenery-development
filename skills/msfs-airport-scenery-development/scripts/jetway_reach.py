"""Screen a rigid, level-cab jetway against a fleet. Sampled feasibility only."""
import argparse
from collections import Counter
from itertools import product
import json
from math import atan2, ceil, cos, degrees, hypot, radians, sin
from pathlib import Path

from jetway_mesh import numbers as vector
from jetway_rig import validate as validate_rig

from _inputs import read_json


def turn(angle):
    return (angle + 180) % 360 - 180


def rotate(r, f, yaw):
    a = radians(yaw)
    return r*cos(a) + f*sin(a), f*cos(a) - r*sin(a)


def clearance(a, b, point):
    x, y = b[0]-a[0], b[1]-a[1]
    u, v = point[0]-a[0], point[1]-a[1]
    t = min(1, max(0, (u*x + v*y) / (x*x + y*y or 1)))
    return hypot(u-t*x, v-t*y)


def shifts(stress, normal):
    bounds = vector([stress[k] for k in ('right_m', 'forward_m', 'yaw_deg', 'sill_m')], 4)
    if min(bounds) < 0 or type(stress['test_normals']) is not bool:
        raise ValueError("Invalid stress settings")
    normals = [normal, -90, -180-normal] if stress['test_normals'] else [normal]
    return product(*[(0, -v, v) if v else (0,) for v in bounds], dict.fromkeys(normals))


def solve(stand, aircraft, mode, delta, rig, stress):
    # Stand-local right and forward. The aircraft origin and pivot have separate grades.
    dr, df, yaw, dh, normal = delta
    if mode == 'bar':
        nr, nf = rotate(aircraft.get('nose_right_m', 0), aircraft['nose_forward_m'], yaw)
        dr += stand['bar_rf_m'][0] - nr
        df += stand['bar_rf_m'][1] - nf
    pr, pf = stand['pivot_rf_m']
    gr, gf = stand['grade_rf']
    r, f = rotate(*aircraft['door_rfu_m'][:2], yaw)
    r, f = r+dr-pr, f+df-pf
    height = aircraft['sill_m'] + dh + gr*(dr-pr) + gf*(df-pf)
    theta = 90 + normal + yaw  # inward normal, clockwise from right toward aft
    c, s = cos(radians(theta)), sin(radians(theta))
    zero = turn(stand['object_true_deg'] - stand['parking_true_deg'] - 180)
    base, length, cab = rig['stow']
    keys = [(base, 0, length, cab)]
    for gap in stress['gaps_m']:
        arm = rig['contact_m'] + gap
        x, aft, rise = r-c*arm, -f-s*arm, height-rig['axis_m']
        angle = degrees(atan2(aft, x))
        base += turn(zero-angle-base)
        cab += turn(angle-theta-cab)
        keys.append((base, degrees(atan2(rise, hypot(x, aft))), hypot(x, aft, rise), cab))
    return keys, (r, f, height, c, s), zero


def evaluate(rig, stand, zero, goal, pose):
    base, bank, length, cab = pose
    a, b = radians(zero-base), radians(bank)
    run = length*cos(b)
    h = rig['axis_m'] + length*sin(b)
    gr, gf = stand['grade_rf']
    lift = (run-rig['setback_m'])*(gr*cos(a)-gf*sin(a)) - h
    hx, hy = run*cos(a), -run*sin(a)
    ca = a-radians(cab)
    x = hx + rig['contact_m']*cos(ca)
    y = hy - rig['contact_m']*sin(ca)
    r, f, height, c, s = goal
    # Use the physical intersection of the tubes, including any rotunda pocket.
    tail = length-rig['inner_m']
    margins = dict(overlap=min(length, rig['outer_m'])-max(0, tail)-rig['min_overlap_m'],
                   pocket=tail+rig['pocket_m'], head=length-rig['outer_m']-rig['head_gap_m'],
                   door_plane=(r-x)*c-(f-y)*s)
    for name, value in zip(('heading', 'bank', 'sleeve', 'swivel', 'lift'), (*pose, lift)):
        lo, hi = rig['limits'][name]
        margins[name+'_low'] = value-lo
        margins[name+'_high'] = hi-value
    if stand['obstacles']:
        pr, pf = stand['pivot_rf_m']
        start = min(0, tail*cos(b), run-rig['setback_m'])
        p = (pr+start*cos(a), pf-start*sin(a))
        q, end = (pr+hx, pf+hy), (pr+x, pf+y)
        for obj in stand['obstacles']:
            point = obj['rf_m']
            dist = min(clearance(p, q, point), clearance(q, end, point))
            margins['clearance/'+obj['id']] = dist-rig['sweep_radius_m']-obj['radius_m']
    return margins, hypot(r-x, f-y, height-h), lift


def run_set(rig, stand, aircraft, mode, stress, sensitivity):
    row = dict(stand=stand['id'], aircraft=aircraft['id'], source=aircraft['source'],
               mode=mode, target=sensitivity)
    worst, targets, failures, examples = {}, {}, Counter(), {}
    cases = completed = samples = skipped = 0
    rates = rig['rates']
    for delta in shifts(stress, aircraft['exit_yaw_deg']):
        cases += 1
        keys, goal, zero = solve(stand, aircraft, mode, delta, rig, stress)
        issues = {}

        def inspect(pose, stage):
            margins, error, lift = evaluate(rig, stand, zero, goal, pose)
            if stage == 'contact':
                margins['fit'] = rig['tolerance_m']-error
            for axis, value in margins.items():
                if value < worst.get(axis, float('inf')):
                    worst[axis] = value
                if stage not in ('stow', 'sweep') and value < targets.get(axis, float('inf')):
                    targets[axis] = value
                if axis in ('fit', 'door_plane'):
                    reserve = 0
                elif axis.split('_')[0] in ('heading', 'bank', 'swivel'):
                    reserve = stress['reserve_deg']
                else:
                    reserve = stress['reserve_m']
                if value < reserve-1e-8:
                    issues.setdefault(axis, stage)
            return lift

        for pose, gap in zip(keys[1:], stress['gaps_m']):
            inspect(pose, 'contact' if gap == 0 else f'approach {gap} m')
        if issues:
            skipped += 1
        else:
            # Synchronized linear joint ramps. Ground lock is solved at each sample.
            # The reverse leg retraces these same poses, including the stowed endpoint.
            last = inspect(keys[0], 'stow')
            steps = 0
            for start, end in zip(keys, keys[1:]):
                diff = [y-x for x, y in zip(start, end)]
                duration = max(abs(d)/rate for d, rate in zip(diff, (rates[0], rates[0], rates[1], rates[2])))
                n = max(1, ceil(duration*stress['hz']))
                for i in range(1, n+1):
                    pose = tuple(x+d*i/n for x, d in zip(start, diff))
                    lift = inspect(pose, 'sweep')
                    if abs(lift-last)*stress['hz'] > rates[3]+1e-8:
                        issues['lift_rate'] = 'sweep'
                    last = lift
                steps += n
            samples += steps+1
            completed += not issues
        for axis, stage in issues.items():
            failures[axis] += 1
            examples.setdefault(axis, dict(stage=stage, offsets_and_normal=delta))
    row.update(cases=cases, feasible=completed, skipped_paths=skipped, unique_path_samples=samples,
               target_margins={k: round(v, 7) for k, v in targets.items()},
               margins={k: round(v, 7) for k, v in worst.items()}, failures=dict(failures), first=examples)
    return row


def variants(aircraft, mode, gsx):
    yield 'native', aircraft
    delta = aircraft.get('gsx_minus_native') if gsx else None
    if delta:
        if mode == 'bar' and 'nose_forward_m' in delta:
            dn, = vector([delta['nose_forward_m']], 1)
            yield 'gsx_nose', dict(aircraft, nose_forward_m=aircraft['nose_forward_m']+dn)
        offset = vector(delta['door_rfu_m'], 3)
        door = [a+b for a, b in zip(aircraft['door_rfu_m'], offset)]
        yield 'gsx_door', dict(aircraft, door_rfu_m=door, sill_m=aircraft['sill_m']+offset[2])


def validate(design):
    rig, s = design['rig'], design['stress']
    validate_rig(rig)
    gaps = vector(s['gaps_m'], len(s['gaps_m']))
    if (min(vector([rig['sweep_radius_m'], rig['tolerance_m'], s['hz']], 3)) <= 0
            or min(vector([s['reserve_m'], s['reserve_deg']], 2)) < 0
            or len(gaps) < 2 or gaps[-1] != 0 or any(a <= b for a, b in zip(gaps, gaps[1:]))):
        raise ValueError('Check dimensions, rates, reserves and strictly decreasing gaps ending at zero')
    if not design['stands'] or len({g['id'] for g in design['stands']}) != len(design['stands']):
        raise ValueError('Provide unique stands')
    for g in design['stands']:
        for key in ('pivot_rf_m', 'bar_rf_m', 'grade_rf'):
            vector(g[key], 2)
        if vector([g['parking_true_deg'], g['object_true_deg'], g['span_limit_m']], 3)[2] <= 0:
            raise ValueError('Invalid stand span')
        if len({o['id'] for o in g['obstacles']}) != len(g['obstacles']):
            raise ValueError('Duplicate obstacle id')
        for obj in g['obstacles']:
            vector(obj['rf_m'], 2)
            if vector([obj['radius_m']], 1)[0] < 0:
                raise ValueError('Invalid obstacle radius')


def screen(design, fleet, gsx=False, summary=False):
    validate(design)
    rows, excluded, seen, gsx_issues = [], [], set(), []
    unresolved = fleet.get('unresolved', [])
    for a in fleet['aircraft']:
        if a['id'] in seen or a['source'] not in ('addon', 'default', 'ai', 'reference', 'envelope'):
            raise ValueError('Duplicate aircraft ID or unknown evidence source')
        seen.add(a['id'])
        if gsx and 'gsx_issue' in a:
            gsx_issues.append(dict(id=a['id'], reason=a['gsx_issue']))
        vector(a['door_rfu_m'], 3)
        vector([a['nose_forward_m'], a.get('nose_right_m', 0), a['exit_yaw_deg']], 3)
        if min(vector([a['span_m'], a['sill_m']], 2)) <= 0:
            raise ValueError('Invalid wingspan or sill')
        for stand in design['stands']:
            if a['span_m'] > stand['span_limit_m']:
                excluded.append(dict(stand=stand['id'], aircraft=a['id'], source=a['source'],
                                     reason='over supplied wingspan limit', span_m=a['span_m']))
                continue
            for mode in ('spawn', 'bar'):
                for label, plane in variants(a, mode, gsx):
                    rows.append(run_set(design['rig'], stand, plane, mode, design['stress'], label))
    failed = [r for r in rows if r['failures']]
    limits = {}
    for row in rows:
        if row['target'] != 'native':
            continue
        for key, margin in row['target_margins'].items():
            if key in ('fit', 'door_plane'):
                continue
            if key.startswith('clearance/') or key.startswith('lift_'):
                margin = row['margins'][key]
            if key not in limits or margin < limits[key][0]:
                limits[key] = [margin, row['stand'], row['aircraft'], row['source'], row['mode']]
    covered = {r['stand'] for r in rows}
    groups = {}
    for r in rows:
        key = r['source'] if r['target'] == 'native' else r['source']+'/'+r['target']
        bucket = groups.setdefault(key, Counter())
        bucket.update({k: r[k] for k in ('cases', 'feasible', 'skipped_paths')})
    report = dict(scope='Offline sampled feasibility. No runtime, hull, seal or passenger assessment.',
                  sets_by_source=dict(Counter(r['source'] for r in rows if r['target'] == 'native')),
                  by_source=groups,
                  uncovered_stands=[g['id'] for g in design['stands'] if g['id'] not in covered],
                  gsx_issues=len(gsx_issues),
                  sensitivity_sets=sum(r['target'] != 'native' for r in rows), failed_sets=len(failed),
                  cases=sum(r['cases'] for r in rows), feasible=sum(r['feasible'] for r in rows),
                  skipped_paths=sum(r['skipped_paths'] for r in rows), boundaries=limits,
                  unique_path_samples=sum(r['unique_path_samples'] for r in rows),
                  excluded=len(excluded), unresolved=len(unresolved))
    if summary:
        report['first_failures'] = [{k: r[k] for k in ('stand', 'aircraft', 'mode', 'target', 'failures')}
                                    for r in failed[:5]]
    else:
        report.update(rows=rows, exclusions=excluded, unknowns=unresolved, gsx_errors=gsx_issues)
    return report


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('design', type=Path)
    cli.add_argument('fleet', type=Path, nargs='?', help='Replaces inline aircraft')
    cli.add_argument('--gsx', action='store_true', help='Add separate sidecar sensitivity sets')
    cli.add_argument('--summary', action='store_true')
    args = cli.parse_args()
    try:
        design = read_json(args.design)
        fleet = read_json(args.fleet) if args.fleet else design
        result = screen(design, fleet, args.gsx, args.summary)
        print(json.dumps(result, allow_nan=False, indent=None if args.summary else 2))
    except (OSError, ValueError, TypeError, KeyError, OverflowError, AttributeError) as error:
        cli.error(str(error))
    raise SystemExit(int(any(result[k] for k in ('failed_sets', 'unresolved', 'uncovered_stands', 'gsx_issues'))))
