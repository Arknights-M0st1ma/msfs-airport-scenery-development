"""Selective reuse must fail closed when evidence or dependent inputs change."""
import csv
import hashlib
import json
from pathlib import Path
import tempfile
import unittest

from init_project import create
from triage import select


class Triage(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name) / 'site'
        create(self.root, 'new')
        self.path = self.root / 'project.json'
        self.plan = json.loads(self.path.read_text(encoding='utf8'))
        self.plan['checks'] = {
            'grade': dict(kind='static', context='datum v1', inputs=['dem']),
            'beam': dict(kind='view', context='lens v1', inputs=['lamp'], after=['grade']),
            'final': dict(kind='sim', context='weather v1', inputs=['lamp'], after=['beam']),
            'paint': dict(kind='static', context='ink v1', inputs=['atlas'])}
        for name in ('dem', 'lamp', 'atlas'):
            (self.root / name).write_bytes(b'fixture')
        self.save()
        self.keys = select(self.root, keys=True)['input_sha256']
        self.assertEqual(select(self.root)['reuse_candidates'], [])
        for name in self.keys:
            self.record(name, 'pass')

    def save(self):
        self.path.write_text(json.dumps(self.plan), encoding='utf8')

    def record(self, name, status):
        log = self.root / 'tests/test-runs.csv'
        fields = log.read_text(encoding='utf8').splitlines()[0].split(',')
        proof = name + '.log'
        (self.root / proof).write_bytes(b'evidence')
        with log.open('a', newline='', encoding='utf8') as stream:
            csv.DictWriter(stream, fields).writerow(dict(case_id=name, status=status,
                input_sha256=self.keys[name], evidence_path=proof,
                evidence_sha256=hashlib.sha256(b'evidence').hexdigest()))

    def test_reuse_and_full(self):
        self.assertEqual(set(select(self.root)['reuse_candidates']), set(self.keys))
        self.assertEqual(select(self.root, full=True)['reuse_candidates'], [])

    def test_transitive(self):
        (self.root / 'dem').write_bytes(b'changed')
        self.assertEqual(select(self.root)['run'], dict(static=['grade'], view=['beam'], sim=['final']))

    def test_changed_environment(self):
        self.plan['checks']['final']['context'] = 'snow'
        self.save()
        self.assertEqual(select(self.root)['run'], dict(static=[], view=[], sim=['final']))

    def test_latest_failure(self):
        self.record('beam', 'fail')
        self.assertEqual(select(self.root)['run']['sim'], ['final'])

    def test_proof_and_missing_input(self):
        (self.root / 'paint.log').write_bytes(b'different proof')
        (self.root / 'lamp').unlink()
        result = select(self.root)
        self.assertEqual(result['reuse_candidates'], ['grade'])
        self.assertEqual(result['missing_inputs'], ['beam', 'final'])

    def test_bad_dependency(self):
        for dep in ('final', 'absent'):
            self.plan['checks']['grade']['after'] = [dep]
            self.save()
            with self.assertRaises(ValueError):
                select(self.root)

    def test_outside_project(self):
        self.plan['checks']['paint']['inputs'] = ['../elsewhere']
        self.save()
        with self.assertRaises(ValueError):
            select(self.root)
