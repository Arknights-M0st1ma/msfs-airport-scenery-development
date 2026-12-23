"""Read WGS84 threshold and sample coordinates for a local scenery check, not navigation."""
import argparse
from heapq import nlargest
import json
import math
from pathlib import Path


def number(value):
    if type(value) not in (int, float) or not math.isfinite(value):
        raise ValueError('Expected a finite JSON number')
    return float(value)


def coordinates(pair):
    if not isinstance(pair, list) or len(pair) != 2:
        raise ValueError('Expected [latitude, longitude] in degrees')
    lat, lon = map(number, pair)
    if not (-85 < lat < 85 and -180 <= lon <= 180):
        raise ValueError('Invalid longitude or latitude outside this local check')
    return math.radians(lat), math.radians(lon)


def xyz(ll):
    # WGS84 ECEF on the ellipsoid. Heights intentionally do not enter plan offsets.
    lat, lon = ll
    e2 = 6.6943799901413165e-3
    n = 6378137.0 / math.sqrt(1 - e2 * math.sin(lat)**2)
    r = n * math.cos(lat)
    return r * math.cos(lon), r * math.sin(lon), n * (1 - e2) * math.sin(lat)


def project(a, b, at):
    """East and north components of chord a->b in the tangent plane at 'at'."""
    x, y, z = (v - u for u, v in zip(xyz(a), xyz(b)))
    lat, lon = at
    east = y * math.cos(lon) - x * math.sin(lon)
    north = z * math.cos(lat) - (x * math.cos(lon) + y * math.sin(lon)) * math.sin(lat)
    return east, north


def bearing(a, b, at):
    return math.degrees(math.atan2(*project(a, b, at))) % 360


def summary(rows):
    count = len(rows)
    stations = [p['along_m'] for p in rows]
    errors = [p['delta_right_m'] for p in rows]
    x0 = math.fsum(stations) / count
    y0 = math.fsum(errors) / count
    span = max(stations) - min(stations)
    slope = None
    if span >= 1.0:
        num = math.fsum((x-x0)*(y-y0) for x, y in zip(stations, errors))
        slope = 1000 * num / math.fsum((x-x0)**2 for x in stations)
    return dict(count=count, failures=sum(not p['passed'] for p in rows),
                span_m=span, mean_delta_right_m=y0, max_abs_right_error_m=max(map(abs, errors)),
                drift_m_per_km=slope)


def check(data):
    if not isinstance(data, dict) or set(data) != {'thresholds', 'points', 'tolerance_m'}:
        raise ValueError('Expected thresholds, points and tolerance_m')
    ends = data['thresholds']
    if not isinstance(ends, list) or len(ends) != 2:
        raise ValueError('Provide the two ordered runway thresholds')
    a, b = map(coordinates, ends)
    # Wrap the longitude difference, including when the runway straddles 180 degrees.
    mid = (a[0]+b[0])/2, a[1]+math.remainder(b[1]-a[1], 2*math.pi)/2
    east, north = project(a, b, mid)
    length = math.hypot(east, north)
    if length < 1 or math.dist(xyz(a), xyz(b)) > 10000:
        raise ValueError('Thresholds coincident or outside the 1 m to 10 km local baseline')
    s, c = east / length, north / length
    default = number(data['tolerance_m'])
    if default <= 0:
        raise ValueError('tolerance_m must be positive')
    if not isinstance(data['points'], list) or not data['points']:
        raise ValueError('Provide non-empty points')
    rows, groups, ids = [], {}, set()
    controls = 0
    for p in data['points']:
        if (not isinstance(p, dict) or not {'id', 'lat_lon', 'right_m'} <= p.keys()
                or p.keys() - {'id', 'lat_lon', 'right_m', 'group', 'along_m', 'tolerance_m'}):
            raise ValueError('Invalid sample fields. See references/survey.md')
        key, group = p['id'], p.get('group', 'default')
        if any(not isinstance(v, str) or not v.strip() for v in (key, group)) or key in ids:
            raise ValueError('Expected unique nonempty string id and nonempty group')
        ids.add(key)
        point = coordinates(p['lat_lon'])
        if math.dist(xyz(mid), xyz(point)) > 10000:
            raise ValueError(f'{key} lies more than 10 km from the reference midpoint')
        e, n = project(a, point, mid)
        along, right = s*e + c*n, c*e - s*n
        expected = number(p['right_m'])
        tol = number(p.get('tolerance_m', default))
        if tol <= 0:
            raise ValueError(f'{key} has nonpositive tolerance')
        # A centreline-only dataset cannot distinguish a mirror from a correct transform.
        controls += abs(expected) > tol
        dr = right - expected
        da = along - number(p['along_m']) if 'along_m' in p else None
        err = math.hypot(dr, da or 0)
        row = dict(id=key, group=group, along_m=along, right_m=right, delta_right_m=dr,
                   delta_along_m=da, error_m=err, tolerance_m=tol, passed=err <= tol)
        groups.setdefault(group, []).append(row)
        rows.append(row)
    if not controls:
        raise ValueError('Include an independent side check with abs(right_m) > tolerance_m')
    return dict(threshold_separation_m=length, mid_true_deg=bearing(a, b, mid),
                inward_true_deg=[bearing(a, b, a), bearing(b, a, b)],
                groups={k: summary(v) for k, v in groups.items()}, points=rows,
                passed=all(p['passed'] for p in rows))


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('input', type=Path, help='UTF-8 JSON as described in references/survey.md')
    cli.add_argument('--summary', action='store_true', help='Keep group statistics and the five largest errors over tolerance')
    args = cli.parse_args()
    try:
        result = check(json.loads(args.input.read_text(encoding='utf-8-sig')))
        if args.summary:
            points = result.pop('points')
            failed = (p for p in points if not p['passed'])
            result.update(count=len(points), failures=sum(g['failures'] for g in result['groups'].values()),
                          worst_failures=nlargest(5, failed, key=lambda p: p['error_m']))
        print(json.dumps(result, indent=2, allow_nan=False))
    except (OSError, ValueError, TypeError, OverflowError) as exc:
        cli.error(str(exc))
    return 0 if result['passed'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
