import json
import os
import shutil
import subprocess
import sys
import unittest
from uuid import UUID

import test_check
from test_check import ENTRY, SCOPE, TASK


class BrainCheck(unittest.TestCase):
    def setUp(self):
        self.fixture = test_check.Check()
        self.fixture.setUp()
        self.addCleanup(self.fixture.doCleanups)
        self.home = self.fixture.home
        self.assets = self.fixture.assets
        self.health = self.assets / 'ops_health.py'
        self.file = self.home / '运营监察/部门经营/电商只读核验/check' / (TASK + '.json')
        self.entry = ENTRY
        self.fixture.closed_fixture()
        self.manual = self.fixture.check()

    def invoke(self, action='check', tail=('--brain',), cwd=None, scope=SCOPE):
        result = subprocess.run([sys.executable, '-I', '-B', self.entry, action, '--task-id', TASK,
                                 '--scope', scope, *tail], cwd=cwd or self.assets,
                                env=dict(os.environ, HOME=str(self.home)), capture_output=True, text=True)
        self.assertEqual(result.stderr, '')
        self.assertNotIn('SECRET', result.stdout)
        row = json.loads(result.stdout)
        self.assertEqual(row['exit'], result.returncode)
        return row

    def failed(self, **kw):
        row = self.invoke(**kw)
        self.assertIn(row['status'], ('异常', '拒绝'))
        self.assertNotEqual(row['exit'], 0)


    def summarize(self, rows, code=0):
        result = subprocess.run(
            [sys.executable, '-I', '-B', ENTRY.with_name('brain_check.py'),
             '2026-12-29T00:00:00+08:00', '2026-12-30T00:00:00+08:00'],
            input=''.join(json.dumps(row) + '\n' for row in rows), capture_output=True, text=True)
        self.assertEqual(result.returncode, code, result.stderr)
        self.assertNotIn('SECRET', result.stdout + result.stderr)
        self.assertNotIn(SCOPE, result.stdout + result.stderr)
        if code:
            self.assertEqual(result.stdout, '')
            return
        return json.loads(result.stdout)

    def test_group_verified_check_receipts(self):
        rows = []
        for i in range(21):
            receipt = dict(self.manual, task_id=str(UUID(int=i+1)))
            if i >= 8:
                receipt['blockers'] = dict(receipt['blockers'], review=['商品归属或审核待核'])
            rows.append(dict(receipt=receipt, at=f'2026-12-29T{i:02}:55:00+08:00', scope=SCOPE))
        outside = dict(rows[0], at='2026-12-29T16:00:00Z', receipt=dict(self.manual))
        summary = self.summarize([outside, *reversed(rows), rows[0]])
        self.assertEqual(summary, self.summarize(rows))
        self.assertEqual(summary['blocked_tasks'], 21)
        self.assertEqual([g['count'] for g in summary['groups']], [8, 13])
        self.assertEqual(summary['groups'][0]['first'], rows[0]['at'])
        self.assertEqual(summary['groups'][1]['last'], rows[-1]['at'])
        self.assertEqual(summary['groups'][1]['latest_task_id'], rows[-1]['receipt']['task_id'])
        self.assertEqual(summary['groups'][1]['blockers'], rows[-1]['receipt']['blockers'])
        changed = dict(rows[-1]['receipt']['diagnostics'], policy='SECRET')
        rows[-1]['receipt']['diagnostics'] = changed
        self.assertEqual([g['count'] for g in self.summarize(rows)['groups']], [8, 12, 1])

    def test_reject_unbound_or_conflicting_checks(self):
        row = dict(receipt=self.manual, at='2026-12-29T01:00:00+08:00', scope=SCOPE)
        for other in [dict(row, at='2026-12-29T01:00:00'), dict(row, scope=None),
                      dict(row, scope=SCOPE+'2', receipt=dict(self.manual, task_id=str(UUID(int=5)))),
                      dict(row, receipt=dict(self.manual, activity='live')),
                      dict(row, receipt=dict(self.manual, blockers={'review': ['SECRET']})),
                      dict(row, at='2026-12-29T02:00:00+08:00')]:
            self.summarize([row, other], 2)

    def test_receipt(self):
        expected = self.manual.copy()
        self.assertIn('无需重复核查', expected.pop('diagnostics')['policy'])
        self.assertEqual(self.invoke(), expected)
        raw = self.file.read_text()
        self.assertEqual(json.loads(raw), self.manual)
        for secret in ('SECRET', SCOPE, str(self.home), '8.375', '713', self.fixture.row['time']):
            self.assertNotIn(secret, raw)
        self.assertEqual(self.file.stat().st_mode & 0o777, 0o600)
        inode = self.file.stat().st_ino
        self.assertEqual(self.invoke(), expected)
        self.assertEqual(self.file.stat().st_ino, inode)

    def test_health_and_arguments(self):
        for flow in self.fixture.flows.values():
            flow.update(state='ok', at=self.fixture.row['time'])
        self.assertFalse(self.file.exists())
        manual = self.fixture.check(0)
        self.assertEqual(self.invoke(), manual)
        self.failed(action='market')
        self.failed(tail=('--brain', '--brain'))
        self.failed(cwd=self.home)
        self.failed(scope=SCOPE[:-1] + '0')
        self.assertFalse(self.file.exists())

    def test_storage(self):
        outside = self.home / 'outside'
        outside.mkdir()
        parent = self.home / '运营监察'
        parent.symlink_to(outside)
        self.failed()
        self.assertFalse(list(outside.iterdir()))
        parent.unlink()
        self.file.parent.mkdir(parents=True, mode=0o700)
        target = outside / 'existing'
        target.write_text('SECRET')
        self.file.symlink_to(target)
        self.failed()
        self.assertEqual(target.read_text(), 'SECRET')
        self.file.unlink()
        self.file.write_text('existing')
        self.file.chmod(0o600)
        self.failed()
        self.assertEqual(self.file.read_text(), 'existing')
        self.file.unlink()
        self.file.parent.chmod(0o777)
        self.failed()
        self.assertFalse(self.file.exists())

    def test_errors(self):
        self.fixture.flows['operations']['detail'] = {'error': 'SECRET'}
        self.fixture.check()
        self.failed()
        for body in ['raise RuntimeError("SECRET")', 'return {}', 'return None']:
            self.health.write_text(f'SCOPE={SCOPE!r}\ndef evaluate(): {body}\n')
            self.failed()
        self.health.unlink()
        self.failed()
        self.assertFalse(self.file.exists())

    def test_child(self):
        root = self.home / 'skill'
        shutil.copytree(ENTRY.parents[1] / 'scripts', root / 'scripts')
        shutil.copy(ENTRY.parents[1] / 'flows.json', root)
        self.entry = root / 'scripts/activity.py'
        child = self.entry.with_name('evidence.py')
        source = child.read_text().split('if __name__ ==')[0]
        for patch in ['sys.exit(1)', 'sys.exit(0)', 'print("SECRET", file=sys.stderr)',
                      'result.update(mode="review")', 'result.update(scope="SECRET")',
                      'result.update(task_id="fake")', 'result["items"][1]["issue"]="read_error"',
                      'result.update(verdict="通过")', 'result["items"][0]["activity"]="fake"',
                      'result["items"][1]["healthy"]=True', 'result["items"][0]["diff"]=["SECRET"]',
                      'result.update(side_effects=["write"])', 'result.clear()', 'pass']:
            code = 2 if patch == 'pass' else 1
            child.write_text(source + f"""
if __name__ == "__main__":
    result = probe('check', {SCOPE!r})
    {patch}
    print(json.dumps(result))
    sys.exit({code})
""")
            with self.subTest(patch=patch):
                self.failed()
                self.assertFalse(self.file.exists())
