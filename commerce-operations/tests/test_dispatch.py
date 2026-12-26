import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class Dispatch(unittest.TestCase):
    def setUp(self):
        self.data = json.loads((ROOT / 'examples/dispatch.json').read_text())
        self.manager, self.scan, self.review = self.data['tasks']

    def result(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'tasks'
            original = json.dumps(self.data)
            path.write_text(original)
            p = subprocess.run([sys.executable, '-I', '-B', ROOT / 'scripts/dispatch.py', path],
                               capture_output=True, text=True, cwd=tmp, check=True)
            self.assertEqual(path.read_text(), original)
            self.assertEqual(list(Path(tmp).iterdir()), [path])
            return json.loads(p.stdout)

    def state(self):
        return self.result()['slots'][1]['state']

    def test_delivery(self):
        data = self.result()
        self.assertEqual(data['slots'][0]['state'], '缺定时单')
        self.assertEqual(data['slots'][1]['state'], '已交件')
        self.assertEqual(data['recoveries'], self.data['recoveries'])
        inbox = self.data['inboxes'][0]
        for key in inbox:
            value = inbox[key]
            inbox[key] = 'other'
            self.assertNotEqual(self.state(), '已交件')
            inbox[key] = value
        self.data['inboxes'] = []
        self.assertEqual(self.state(), '收件待核')

    def test_chain(self):
        self.review['status'] = 'paused'
        self.assertEqual(self.state(), '复核暂停')
        self.review['status'] = 'completed'
        for row in [self.scan, self.review]:
            for field in ['source_id', 'parent', 'trigger', 'exit']:
                value = row[field]
                row[field] = 'other'
                self.assertNotEqual(self.state(), '已交件')
                row[field] = value
        self.data['recoveries'] = []
        self.data['tasks'].pop()
        self.assertEqual(self.state(), '缺复核单')
        self.data['tasks'].pop()
        self.assertEqual(self.state(), '缺中间单')

    def test_wake(self):
        self.manager.update(status='failed', exit=1)
        self.assertEqual(self.state(), '主管运行失败')
        self.manager.update(status='cancelled', exit=None, error='unclaimed_expired', claimed_at=None, started_at=None)
        self.assertEqual(self.state(), '领取前过期')
        self.manager.update(started_at=self.manager['slot'])
        self.assertNotEqual(self.state(), '领取前过期')
        self.manager['trigger'] = 'manual'
        self.assertEqual(self.state(), '缺定时单')
