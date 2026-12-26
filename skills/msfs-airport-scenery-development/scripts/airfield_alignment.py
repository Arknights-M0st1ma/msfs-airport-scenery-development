"""Compare measured WGS84 scenery points with independent runway-end controls in plan."""
import argparse
import json
import math
from pathlib import Path

from _inputs import read_json, require
from check_axis import check as project_axis, number, summary


def index(data, controls):
    fields = {'points', 'thresholds'} if controls else {'points'}
    name = 'controls' if controls else 'observations'
    require(isinstance(data, dict) and set(data) == fields,
            f'Expected {name} with fields {sorted(fields)}')
    require(isinstance(data['points'], list) and data['points'], f'Provide nonempty {name}')
    keys = {'id', 'source'}
    keys.update({'group', 'end', 'along_m', 'right_m', 'tolerance_m'} if controls else {'lat_lon'})
    rows = {}
    for point in data['points']:
        require(isinstance(point, dict) and set(point) == keys,
                f'Expected {name} point fields {sorted(keys)}')
        for field in ('id', 'source', 'group') if controls else ('id', 'source'):
            text = point[field]
            require(isinstance(text, str) and text and text == text.strip(),
                    f'Expected a nonempty trimmed {field} in {name}')
        key = point['id']
        require(key not in rows, f'Duplicate {name} id {key}')
        if controls:
            require(point['end'] in ('A', 'B'), f'{key} needs end A or B')
            require(number(point['tolerance_m']) > 0, f'{key} needs a positive tolerance')
            number(point['along_m'])
            number(point['right_m'])
        rows[key] = point
    return rows


def check(controls, observed):
    refs = index(controls, True)
    samples = index(observed, False)
    missing, extra = refs.keys() - samples.keys(), samples.keys() - refs.keys()
    require(not missing and not extra,
            f'Observation IDs differ. Missing {sorted(missing)}, unexpected {sorted(extra)}')
    anchors = {p['end'] for p in refs.values() if p['along_m'] == p['right_m'] == 0}
    require(anchors == {'A', 'B'}, 'Include a threshold control at (0, 0) from each end')

    # Project once in the common A-to-B frame. check_axis enforces an off-axis
    # control, local range, WGS84 coordinate checks and antimeridian handling.
    points = []
    for key, ref in refs.items():
        sample = samples[key]
        require(ref['source'].casefold() != sample['source'].casefold(),
                f'{key} needs distinct control and observation sources')
        right = ref['right_m'] if ref['end'] == 'A' else -ref['right_m']
        points.append(dict(id=key, lat_lon=sample['lat_lon'], right_m=right,
                           tolerance_m=ref['tolerance_m']))
    report = project_axis(dict(thresholds=controls['thresholds'], points=points,
                               tolerance_m=points[0]['tolerance_m']))
    length = report['threshold_separation_m']
    groups = {'A': {}, 'B': {}}
    for row in report['points']:
        ref, sample = refs[row['id']], samples[row['id']]
        along, right = row['along_m'], row['right_m']
        if ref['end'] == 'B':
            along, right = length - along, -right
        da, dr = along - ref['along_m'], right - ref['right_m']
        error = math.hypot(da, dr)
        require(math.isfinite(error), 'Plan residual out of numeric range')
        row.update(end=ref['end'], group=ref['group'], lat_lon=sample['lat_lon'],
                   expected_source=ref['source'], observed_source=sample['source'],
                   expected_along_m=ref['along_m'], expected_right_m=ref['right_m'],
                   along_m=along, right_m=right, delta_along_m=da, delta_right_m=dr,
                   error_m=error, passed=error <= row['tolerance_m'])
        groups[ref['end']].setdefault(ref['group'], []).append(row)
    report['groups'] = {end: {k: summary(points) for k, points in group.items()}
                        for end, group in groups.items()}
    report['passed'] = all(row['passed'] for row in report['points'])
    return report


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('controls', type=Path, help='JSON with ordered thresholds and end-relative points')
    cli.add_argument('observed', type=Path, help='JSON with independently measured points by ID')
    args = cli.parse_args()
    try:
        result = check(read_json(args.controls), read_json(args.observed))
        print(json.dumps(result, indent=2, allow_nan=False))
    except (OSError, ValueError, TypeError, OverflowError) as exc:
        cli.error(str(exc))
    return 0 if result['passed'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
