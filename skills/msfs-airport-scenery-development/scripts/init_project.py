"""Create a new planning workspace only. No SDK, game, Git or network calls."""
import argparse
import json
import shutil
from pathlib import Path

from _inputs import read_json


def create(target, mode, ident=None):
    assets = Path(__file__).resolve().parents[1] / 'assets'
    cfg = read_json(assets / 'project.json')
    cfg.update(project_id=target.name, mode=mode, airport_ident=ident)
    target.mkdir(parents=True, exist_ok=False)
    for name in ('evidence/private', 'source/models', 'source/textures', 'source/gis',
                 'source/airport', 'sdk', 'tests', 'builds', 'release'):
        (target/name).mkdir(parents=True)
    for name, sub in [('evidence.csv','evidence'), ('needs.csv','evidence'), ('facilities.csv','source/airport'),
                      ('ownership.csv','source/airport'), ('test-runs.csv','tests'),
                      ('assets.csv','source'), ('gates.csv','tests'), ('regression.csv','tests'),
                      ('release.md','release')]:
        shutil.copyfile(assets/name, target/sub/name)
    (target/'project.json').write_text(json.dumps(cfg, indent=2, ensure_ascii=False)+'\n', encoding='utf-8')
    (target/'.gitignore').write_text('/evidence/private/\n/builds/\n/release/*.zip\n/sdk/Packages/\n/sdk/_PackageInt/\n.env*\n',encoding='utf-8')


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('target', type=Path)
    p.add_argument('--mode', choices=['new','enhance','port'], required=True)
    p.add_argument('--ident', help='Confirmed airport identifier. Leave unset if unknown.')
    a = p.parse_args()
    try:
        create(a.target, a.mode, a.ident)
    except FileExistsError:
        p.error('Target already exists. Use an unused folder, or adapt the templates manually.')
    except (OSError, ValueError) as exc:
        p.error(str(exc))
    print(a.target.resolve(), 'Planning files only. SDK inputs still required.')
