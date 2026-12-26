from datetime import datetime, timedelta, timezone
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from test_activity import ENTRY, SCOPE, TASK
from test_evidence import MODULE, ROOT

DRIVER = """
import os, runpy, subprocess, sys
run = subprocess.run
def remote(cmd, **opts):
    assert cmd[0] == '/usr/bin/ssh' and cmd[-2] == 'xian-m4'
    return run(['node', '--import', os.environ['MOCK'], '--input-type=module', '-',
                *cmd[-1].split()[-4:]], **opts)
subprocess.run = remote
sys.argv.pop(0)
runpy.run_path(sys.argv[0], run_name='__main__')
"""


class Window(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        home = Path(tmp.name).resolve()
        self.assets = home / '.local/share/zenithjoy/ecommerce-assets'
        self.folder = home / '运营监察/部门经营/电商只读核验/live'
        for path in (self.assets, self.folder):
            path.mkdir(parents=True, mode=0o700)
        (self.folder / 'browser').mkdir()
        (self.folder / 'browser/DevToolsActivePort').write_text('9222\n/devtools/browser/abc')
        self.env = dict(os.environ, HOME=str(home), MOCK=str(ROOT / 'tests/mock-browser.mjs'))
        self.roles()

    def roles(self, extra=''):
        (self.assets / 'ops_health.py').write_text(MODULE.replace('A/P/X', SCOPE) + """
def _snapshot(): raise AssertionError('PRIVATE')
for role in roles.values(): role.update(state='ok', summary='PRIVATE')
""" + extra)

    def cli(self, *args, rc=0, case='window'):
        proc = subprocess.run([sys.executable, '-I', '-B', *args, '--scope', SCOPE],
                              env=dict(self.env, SCENARIO=case), cwd=self.assets,
                              capture_output=True, text=True, timeout=15)
        self.assertEqual(proc.returncode, rc, proc.stderr + proc.stdout)
        self.assertNotIn('PRIVATE', proc.stdout + proc.stderr)
        return json.loads(proc.stdout)

    def collect(self, case='window', rc=0):
        result = self.cli('-c', DRIVER, ENTRY, 'live', '--task-id', TASK, case=case, rc=rc)
        self.assertEqual(result['status'], '待核' if rc else '已核')
        path = max(self.folder.glob('A-*.json'), key=lambda p: p.stat().st_mtime_ns)
        for token in ['PRIVATE', '4000000000000010', *SCOPE.split('/')]:
            self.assertNotIn(token, path.read_text())
        return path

    def review(self):
        return self.cli(ENTRY.with_name('readback.py'), 'review')

    def test_full(self):
        self.collect('rejected')
        data = self.review()
        self.assertEqual(data['status'], '已核')
        self.assertEqual(data['totals'], {'曝光': 22, '点击': 22, '消耗': '11.55', '支付订单': 22,
                         '1小时净订单': 22, '过审': 10, '拒审': 1, '拒审仍出单': 1,
                         'GMV': '11109.89', '净GMV': '88.11'})
        self.roles("""
roles['review']['at'] = now - timedelta(days=2)
roles['production']['state'] = 'blocked'
roles['operations']['state'] = 'waiting'
del roles['market']
""")
        data = self.review()
        self.assertEqual(data['status'], '待核')
        self.assertIn('来源时间超出最近3小时', data['issues'])
        self.assertEqual(data['totals']['GMV'], '11109.89')
        check = self.cli(ENTRY, 'check', '--task-id', TASK, rc=1)
        self.assertEqual(check['blockers'], {'review': ['来源时间超出最近3小时'],
                         'operations': ['角色仍在等待'], 'market': ['缺角色回执'],
                         'production': ['角色状态阻断或未知']})
        self.roles("def evaluate(): raise RuntimeError('PRIVATE')")
        self.assertEqual(self.review()['status'], '待核')
        self.assertEqual(len(self.cli(ENTRY, 'check', '--task-id', TASK, rc=1)['blockers']), 4)

    def test_invalid(self):
        path = self.collect()
        row = json.loads(path.read_text())
        for patch in [dict(scope_hash='a'*64), dict(pages=1), dict(exit=1), dict(money={}),
                      dict(audits={'未知': 11}), dict(pending=1), dict(unique=10),
                      dict(at='2099-01-01T00:00:00Z'), dict(at='2000-01-01T00:00:00Z')]:
            with self.subTest(patch=patch):
                path.write_text(json.dumps(dict(row, **patch)))
                self.assertEqual(self.review()['status'], '待核')
        old = datetime.now(timezone(timedelta(hours=8))) - timedelta(hours=2)
        path.write_text(json.dumps(dict(row, started=old.isoformat(), at=old.isoformat(),
                                       finished=old.isoformat(), day=old.date().isoformat())))
        path.rename(path.with_name(f'A-{old.strftime("%FT%T%z")}-expired.json'))
        self.assertTrue(self.review()['historical'])
        self.assertIn('独立窗口已过期', self.review()['issues'])

    def test_pending_overrides_success(self):
        previous = self.collect()
        data = json.loads(self.collect('pending40', 1).read_text())
        previous.touch()
        self.assertEqual((data['unique'], data['pending']), (500, 40))
        self.assertIn('商品归属或审核待核', self.review()['issues'])
        self.assertEqual(self.cli(ENTRY, 'check', '--task-id', TASK, rc=1)['blockers'],
                         {'review': ['商品归属或审核待核']})
