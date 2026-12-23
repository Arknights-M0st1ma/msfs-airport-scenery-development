"""Short-baseline WGS84 tangent-plane check. Horizontal only, not for navigation."""
import argparse
import json
import math
from pathlib import Path

from check_axis import coordinates, number, project, xyz

from _inputs import read_json


def calibration(controls):
    """Compare a well-spread triangle in measured and expected coordinates."""
    if len(controls) < 3:
        raise ValueError('Calibration needs at least three points with expected_m and tolerance_m')
    for side in (1, 2):
        if len({t[side] for t in controls}) != len(controls):
            raise ValueError('Duplicate control position in measured or expected coordinates')

    # Longest baseline from one anchor, then greatest distance off that line.
    # The same three IDs must have a defined orientation in BOTH coordinate sets.
    a = controls[0]
    b = max(controls, key=lambda t: math.dist(a[1], t[1]))

    def signed_height(t, side):
        x, y = a[side]
        u, v = b[side]
        p, q = t[side]
        length = math.hypot(u-x, v-y)
        return ((u-x)/length)*(q-y) - ((v-y)/length)*(p-x)

    c = max(controls, key=lambda t: abs(signed_height(t, 1)))
    measured, expected = (signed_height(c, side) for side in (1, 2))
    # Numerical floor for ECEF subtraction, not a survey accuracy requirement.
    if not all(math.isfinite(h) and abs(h) > 64 * math.ulp(6378137.0)
               for h in (measured, expected)):
        raise ValueError('Collinear controls in measured or expected coordinates')
    orientation = (measured > 0) == (expected > 0)
    return dict(triangle=[t[0]['id'] for t in (a, b, c)], orientation_match=orientation,
                passed=orientation and all(t[0]['passed'] for t in controls))


def check(data, calibrate=False):
    origin = coordinates(data['origin'])
    centre = xyz(origin)
    angle = number(data['axis_true_deg'])
    if not 0 <= angle < 360:
        raise ValueError('Axis must be a true heading in [0,360)')
    s, c = math.sin(math.radians(angle)), math.cos(math.radians(angle))

    def local(ll):
        point = coordinates(ll)
        if math.dist(centre, xyz(point)) > 10000:
            raise ValueError('Outside this quick check. Use a projected CRS or geodesic solution.')
        e, n = project(origin, point, origin)
        return s*e+c*n, c*e-s*n

    rows, controls, ids = [], [], set()
    for item in data['points']:
        key = str(item['id']).strip().casefold()
        if type(item['id']) not in (str, int) or not key or key in ids:
            raise ValueError('Provide distinct nonempty point IDs')
        ids.add(key)
        x,z = local(item['lat_lon'])
        row = dict(id=item['id'], along_m=x, right_m=z)
        if 'expected_m' in item:
            u,v = map(number, item['expected_m'])
            err = math.hypot(x-u,z-v)
            tol = number(item['tolerance_m'])
            if not math.isfinite(err+tol) or tol < 0:
                raise ValueError('Invalid expectation or tolerance')
            row.update(error_m=err, passed=err <= tol)
            controls.append((row, (x, z), (u, v)))
        rows.append(row)
    if not rows:
        raise ValueError('Provide at least one independent point')
    result = {'points':rows, 'tested':sum('passed' in t for t in rows)}
    if calibrate:
        result['calibration'] = calibration(controls)
    if 'axis_endpoints' in data:
        a,b = map(local, data['axis_endpoints'])
        dx,dz = b[0]-a[0],b[1]-a[1]
        if math.hypot(dx,dz)<0.01:
            raise ValueError('Coincident endpoints')
        offset = math.degrees(math.atan2(dz,dx))
        result.update(separation_m=math.hypot(dx,dz), true_deg=(angle+offset)%360,
                      heading_delta_deg=offset)
    return result


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('input', type=Path)
    p.add_argument('--calibrate', action='store_true',
                   help='Require three non-collinear control points with independent expected values')
    args = p.parse_args()
    try:
        result = check(read_json(args.input), args.calibrate)
    except (OSError, ValueError, TypeError, KeyError, OverflowError) as e:
        p.error(str(e))
    print(json.dumps(result, ensure_ascii=False, indent=2))
    if (any(row.get('passed') is False for row in result['points'])
            or not result.get('calibration', {}).get('passed', True)):
        raise SystemExit(1)
