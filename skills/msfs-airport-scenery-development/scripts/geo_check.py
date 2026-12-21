"""Short-baseline WGS84 tangent-plane check. Horizontal only, not for navigation."""
import argparse
import json
import math
from pathlib import Path


def check(data):
    def pair(p):
        lat, lon = map(float, p)
        if not (-90 < lat < 90 and -180 <= lon <= 180):
            raise ValueError('Invalid lat/lon degrees')
        return math.radians(lat), math.radians(lon)

    lat, lon = pair(data['origin'])
    if abs(math.degrees(lat)) >= 85:
        raise ValueError('Use a suitable local projected CRS at high latitudes')
    angle = float(data['axis_true_deg'])
    if not 0 <= angle < 360:
        raise ValueError('Axis must be a true heading in [0,360)')
    s, c = math.sin(math.radians(angle)), math.cos(math.radians(angle))
    e2 = 6.6943799901413165e-3
    w = 1 - e2*math.sin(lat)**2
    north_scale = 6378137*(1-e2)/w**1.5
    east_scale = 6378137*math.cos(lat)/math.sqrt(w)

    def local(ll):
        a,b = pair(ll)
        e = math.remainder(b-lon, 2*math.pi)*east_scale
        n = (a-lat)*north_scale
        if math.hypot(e,n) > 10000:
            raise ValueError('Outside this quick check. Use a projected CRS or geodesic solution.')
        return s*e+c*n, c*e-s*n

    rows = []
    for item in data['points']:
        x,z = local(item['lat_lon'])
        row = dict(id=item['id'], along_m=x, right_m=z)
        if 'expected_m' in item:
            u,v = map(float, item['expected_m'])
            err = math.hypot(x-u,z-v)
            tol = float(item['tolerance_m'])
            if not math.isfinite(err+tol) or tol < 0:
                raise ValueError('Invalid expectation or tolerance')
            row.update(error_m=err, passed=err <= tol)
        rows.append(row)
    if not rows:
        raise ValueError('Provide at least one independent point')
    result = {'points':rows, 'tested':sum('passed' in t for t in rows)}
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
    args = p.parse_args()
    try:
        result = check(json.loads(args.input.read_text(encoding='utf-8-sig')))
    except (OSError, ValueError, TypeError, KeyError) as e:
        p.error(str(e))
    print(json.dumps(result, ensure_ascii=False, indent=2))
    if any(row.get('passed') is False for row in result['points']):
        raise SystemExit(1)
