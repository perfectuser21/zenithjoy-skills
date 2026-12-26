import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class Hypotheses(unittest.TestCase):
    def setUp(self):
        self.data = json.loads((ROOT / 'examples/hypotheses.json').read_text())
        self.rounds = self.data['rounds']

    def invoke(self, code=0):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'ledger'
            original = json.dumps(self.data)
            path.write_text(original)
            p = subprocess.run([sys.executable, '-I', '-B', ROOT / 'scripts/hypotheses.py', path],
                               capture_output=True, text=True, cwd=tmp)
            self.assertEqual(p.returncode, code, p.stderr)
            self.assertEqual(path.read_text(), original)
            self.assertEqual(list(Path(tmp).iterdir()), [path])
            return json.loads(p.stdout)

    def test_due(self):
        report = self.invoke()
        self.assertEqual(len(report['actions']), 6)
        self.assertFalse(report['escalate'])
        self.rounds.append(self.rounds[0])
        self.assertEqual(self.invoke(), report)
        self.rounds[-1] = dict(self.rounds[0], at='2026-12-26T11:00:00+08:00')
        self.assertEqual(self.invoke()['escalate'], ['H1', 'H2', 'H3', 'H4', 'H5', 'H6'])
        self.rounds[-1]['items'] = self.rounds[-1]['items'][1:]
        self.invoke(1)

    def test_fields(self):
        row = self.rounds[0]['items'][0]
        for field in ['id', 'owner', 'metric', 'gap', 'review_at', 'source', 'counter']:
            value = row.pop(field)
            self.invoke(1)
            row[field] = value
        row['review_at'] = '2026-12-25'
        self.invoke(1)

    def test_evidence(self):
        row = self.rounds[0]['items'][0]
        for status in ['成立', '证伪']:
            row['status'] = status
            self.invoke(1)
        row['evidence'] = dict(source='observations#7', observation='对照净单持平',
                               at='2026-12-26T09:00:00+08:00')
        self.assertEqual(len(self.invoke()['actions']), 5)
