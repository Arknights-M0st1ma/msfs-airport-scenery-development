"""Compare a self-authored GSX airport INI against explicit stand expectations. Never import profile code."""
import argparse
import configparser
import json
import math
from pathlib import Path
import re


def require(ok, message):
    if not ok:
        raise ValueError(message)


def load(path):
    config = configparser.ConfigParser(interpolation=None, strict=True)
    config.read_string(Path(path).read_text(encoding='utf-8-sig'))
    require(not config.defaults(), 'DEFAULT inheritance unsupported')
    sections = {}
    for key in config.sections():
        name = key.strip().casefold()
        require(name and name not in sections, f'Empty or duplicate section: {key}')
        sections[name] = dict(config[key])
    require('general' in sections, 'Missing [general]')
    return sections


def compare(profile, expected, baseline=None):
    sections = load(profile)
    require(isinstance(expected, dict) and expected, 'Provide at least one stand')
    results = []
    seen = set()
    for section, rule in expected.items():
        name = section.strip().casefold()
        require(name and name!='general' and name in sections and name not in seen,
                f'Missing, duplicate or invalid stand: {section}')
        seen.add(name)
        require(isinstance(rule,dict) and rule and
                rule.keys() <= {'airlinecodes','hasjetway','position','pushback'},
                f'{section}: specify supported fields')
        row = sections[name]
        out = dict(stand=section)
        if 'airlinecodes' in rule:
            codes = rule['airlinecodes']
            require(isinstance(codes,list) and all(isinstance(c,str) and re.fullmatch('[A-Z]{3}', c) for c in codes),
                    f'{section}: use a list of uppercase three-letter operator codes')
            actual = row.get('airlinecodes','').upper().split()
            require(sorted(actual)==sorted(codes) and len(set(actual))==len(actual),
                    f'{section}: airlinecodes differ, found {actual}')
        if 'hasjetway' in rule:
            flag = rule['hasjetway']
            require(isinstance(flag,bool) and row.get('hasjetway')==str(int(flag)),
                    f'{section}: hasjetway differs or missing')
        if 'pushback' in rule:
            require(str(rule['pushback'])==row.get('pushback'), f'{section}: pushback differs or missing')
        if 'position' in rule:
            pos=rule['position']
            require(isinstance(pos,dict) and set(pos)=={'lat','lon','heading','tolerance_m','tolerance_deg'},
                    f'{section}: need lat, lon, heading, tolerance_m, tolerance_deg')
            loc=row.get('this_parking_pos','').split()
            require(len(loc)==3,f'{section}: expected this_parking_pos lat lon heading')
            lat,lon,hdg=map(float,loc)
            a,b,h,t,r=(float(pos[k]) for k in ('lat','lon','heading','tolerance_m','tolerance_deg'))
            require(all(math.isfinite(x) for x in (lat,lon,hdg,a,b,h,t,r)) and
                    max(abs(a),abs(lat))<90 and max(abs(b),abs(lon))<=180 and t>=0 and 0<=r<180,
                    f'{section}: invalid position or tolerance')
            delta=math.radians(math.remainder(lon-b,360))
            s=math.sin(math.radians(lat-a)/2)**2+math.cos(math.radians(a))*math.cos(math.radians(lat))*math.sin(delta/2)**2
            dist=12742000*math.asin(min(1,math.sqrt(s)))
            angle=abs(math.remainder(hdg-h,360))
            require(dist<=t and angle<=r, f'{section}: stand mismatch {dist:.3f} m / {angle:.3f} deg')
            out.update(distance_m=dist, heading_error_deg=angle)
        out['checked']=sorted(rule)
        results.append(out)
    if baseline is not None:
        previous=load(baseline)
        require(previous.keys()==sections.keys(), 'Changed INI section set')
        # For operator-only updates, protect even custom waypoints and unknown stand keys.
        for key, old in previous.items():
            for field in old.keys() | sections[key].keys():
                if ((key=='general' and field in ('scenario','creator','notes')) or
                    (key!='general' and field in ('airlinecodes','handlingtexture','cateringtexture'))):
                    continue
                require(old.get(field)==sections[key].get(field), f'{key}: protected field changed: {field}')
    return dict(stands=results, baseline_checked=baseline is not None,
                unchecked_sections=sorted(set(sections)-seen-{'general'}),
                scope='Declared INI values only. Review service providers, sidecar scripts, routes and actual handling separately.')


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('profile',type=Path)
    cli.add_argument('expectations',type=Path)
    cli.add_argument('--baseline',type=Path,help='Protect non-operator fields in an operator-only revision')
    args=cli.parse_args()
    try:
        data=json.loads(args.expectations.read_text(encoding='utf-8-sig'))
        print(json.dumps(compare(args.profile,data,args.baseline),ensure_ascii=False,indent=2))
    except (ValueError,TypeError,KeyError,OSError,configparser.Error) as exc:
        cli.error(str(exc))
