from hashlib import sha256
import json
import os
import subprocess
import sys
from datetime import datetime, timedelta, timezone

import test_activity as fixture
from test_activity import ENTRY, LIVE, SCOPE, TASK
from test_evidence import MODULE


class Hourly(fixture.unittest.TestCase):
    invoke = fixture.Activity.invoke

    def setUp(self):
        fixture.Activity.setUp(self)
        self.now = datetime.now(timezone(timedelta(hours=8)))
        self.health = self.assets / 'ops_health.py'
        self.configure(SCOPE)

    def configure(self, scope):
        self.health.write_text(MODULE.replace('A/P/X', scope).replace('"P"', '"22222222222"')
                               + '\nroles["review"]["state"]="ok"\n')

    def complete(self, scope=SCOPE):
        _, plan, product = scope.split('/')
        return dict(LIVE, at='NOW', plan=plan, product=product, plans=[plan], status='已核',
                    scope_hash=sha256(scope.encode()).hexdigest(), money=dict(gmv=0, net_gmv=0),
                    settings=[None, None], rejected_paid=0, id_hash='b'*64)

    def collect(self, rc=0, **changes):
        row = self.complete()
        row.update(changes)
        before = set(self.live.glob('A-*.json'))
        self.invoke('live', row, rc, rc)
        path, = set(self.live.glob('A-*.json')) - before
        return path

    def report(self, expected='待核'):
        p = subprocess.run([sys.executable, '-I', '-B', ENTRY, 'review', '--task-id', TASK,
                            '--scope', SCOPE], cwd=self.assets, env=dict(os.environ, HOME=str(self.home)),
                           capture_output=True, text=True)
        self.assertEqual(json.loads(p.stdout)['status'], expected, p.stderr)
        path = max((self.live.parent / 'review').glob('*.json'), key=lambda f: f.stat().st_mtime_ns)
        for value in [*SCOPE.split('/'), 'SECRET']:
            self.assertNotIn(value, path.read_text() + p.stdout + p.stderr)
        data = json.loads(path.read_text())
        self.assertEqual(data['status'], expected)
        return data

    def test_same_tail_and_legacy(self):
        self.report()
        old = self.live / 'A-old.json'
        old.write_text(json.dumps(dict(LIVE, plan_tail='2222')))
        old.chmod(0o600)
        self.assertEqual(self.report()['live']['unbound'], 1)
        for index in range(3):
            parts = SCOPE.split('/')
            parts[index] = '9' + parts[index][1:]
            scope = '/'.join(parts)
            self.configure(scope)
            self.invoke('live', self.complete(scope), scope=scope)
            self.configure(SCOPE)
            self.report()

    def test_latest(self):
        path = self.collect()
        for value in SCOPE.split('/'):
            self.assertNotIn(value, path.read_text())
        self.assertTrue(self.report('已核')['live']['valid'])
        self.collect(1, usable=False, pending=40, total=498, unique=498,
                     audits={'审核通过': 440, '审核不通过': 18}, reason='商品归属或审核待核')
        with self.health.open('a') as f:
            f.write('snapshot=(*snapshot[:2],now-timedelta(hours=2),None)\n')
        data = self.report()
        self.assertTrue(data['legacy']['historical'])
        self.assertNotEqual(data['legacy']['snapshot_at'], data['receipt_at'])
        live = data['live']
        self.assertEqual((live['pending'], live['rejected'], live['task_id']), (40, 18, TASK))
        self.assertEqual(live['totals'], LIVE['totals'])
        self.assertFalse(live['valid'])

    def test_missing_confirmation(self):
        self.collect()
        for missing in ('plan', 'product', 'both', 'day'):
            row = self.complete()
            if missing == 'day':
                row['at'] = '2000-01-01T00:00:00Z'
            elif missing == 'both':
                del row['plan'], row['product']
            else:
                del row[missing]
            self.assertEqual(self.invoke('live', row, expected=1), '待核')
            self.assertFalse(self.report()['live']['valid'])

    def test_bad_latest(self):
        self.collect()
        path = self.collect()
        row = json.loads(path.read_text())
        for patch in [dict(exit=1), dict(pages=49), dict(total=501), dict(audits={}),
                      dict(finished=(self.now + timedelta(hours=2)).isoformat()),
                      dict(day='2000-01-01'), dict(totals={'SECRET': 0}), dict(usable=False)]:
            path.write_text(json.dumps(dict(row, **patch)))
            self.assertFalse(self.report()['live']['valid'])
        path.write_text('{')
        self.report()
        path.write_text(json.dumps(row))
        with self.health.open('a') as f:
            f.write('def evaluate(): raise RuntimeError("SECRET")\n')
        self.assertTrue(self.report()['live']['valid'])
