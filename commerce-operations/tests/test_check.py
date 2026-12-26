import json
import os
import subprocess
import sys
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

ENTRY = Path(__file__).resolve().parents[1] / 'scripts/activity.py'
SCOPE = '11111111111/22222222222/33333333333'
TASK = 'aaaaaaaa-bbbb-4ccc-8ddd-eeeeeeeeeeee'
CONFIG = '自动补片配置已关闭或变化'
ROLES = ('plan', 'm1', 'm4', 'verify', 'send', 'project')


class Check(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name).resolve()
        self.assets = self.home / '.local/share/zenithjoy/ecommerce-assets'
        (self.assets / 'portfolio').mkdir(parents=True)
        self.now = datetime.now(timezone.utc)
        self.row = dict(time=self.now.isoformat(), state='待核', error=CONFIG)
        for role in ROLES:
            self.path(role).write_text(json.dumps(self.row))
        self.flows = {k: dict(at=self.row['time'], state='blocked', summary='SECRET', detail={})
                      for k in ('market', 'production', 'operations', 'review')}
        self.flows['market'].update(state='stale', summary='采样日期或榜单窗口待核')
        self.flows['production']['at'] = (self.now - timedelta(days=2)).isoformat()
        self.flows['review']['state'] = 'waiting'

    def path(self, role):
        return self.assets / 'portfolio' / f'stream-{role}.json'

    def check(self, code=1, scope=SCOPE):
        (self.assets / 'ops_health.py').write_text(
            f'SCOPE = "{SCOPE}"\ndef evaluate(): return {self.flows!r}\n')
        before = {p: p.stat().st_mtime_ns for p in self.home.rglob('*')}
        run = subprocess.run([sys.executable, '-IB', ENTRY, 'check', '--task-id', TASK,
                              '--scope', scope], cwd=self.assets, env=dict(os.environ, HOME=str(self.home)),
                             capture_output=True, text=True)
        self.assertEqual(before, {p: p.stat().st_mtime_ns for p in self.home.rglob('*')})
        self.assertEqual(run.returncode, code)
        self.assertFalse(run.stderr)
        for raw in ('SECRET', '11111111111', str(self.home), 'stream-', self.row['time']):
            self.assertNotIn(raw, run.stdout)
        return json.loads(run.stdout)

    def test_parallel_causes(self):
        result = self.check()
        self.assertEqual(result['status'], '业务阻断')
        self.assertIn('来源时间超出最近24小时', result['blockers']['production'])
        self.assertIn('角色仍在等待', result['blockers']['review'])
        diag = result['diagnostics']
        self.assertIn('榜单窗口', str(diag['business']['market']))
        self.assertNotIn('配置', str(diag['business']))
        self.assertEqual(diag['workers'], {
            'production': {k: CONFIG + '，待核' for k in ROLES[:4]},
            'operations': {k: CONFIG + '，待核' for k in ROLES[4:]}})

    def test_partial_and_untrusted(self):
        self.path('plan').unlink()
        self.path('m1').write_text(json.dumps(dict(self.row, error=CONFIG + 'SECRET')))
        self.path('m4').write_text(json.dumps(dict(self.row, time=(self.now - timedelta(minutes=21)).isoformat())))
        self.path('verify').write_text(json.dumps(dict(self.row, time=(self.now + timedelta(hours=1)).isoformat())))
        self.path('send').unlink()
        self.path('send').symlink_to(self.path('project'))
        self.flows['market']['summary'] += 'SECRET'
        self.flows['operations'].update(summary='读取回执失败', detail={'error': 'SECRET'})
        diag = self.check()['diagnostics']
        self.assertEqual(str(diag).count(CONFIG), 1)
        self.assertIn('过期', diag['workers']['production']['m4'])
        self.assertIn('缺', diag['workers']['production']['plan'])
        self.assertIn('读取失败', str(diag['business']['operations']))
        self.assertIn('待核', str(diag['business']['market']))

    def test_healthy_and_scope(self):
        for flow in self.flows.values():
            flow.update(state='ok', at=self.row['time'])
        for role in ROLES:
            self.path(role).write_text(json.dumps(dict(time=self.row['time'], state='等待新任务')))
        self.assertEqual(self.check(0)['status'], '已核')
        self.assertNotIn('diagnostics', self.check(2, SCOPE[:-1] + '4'))

    def test_invalid_proof_and_record(self):
        self.flows['market'].update(state='blocked', summary='采样或商品研究记录待核')
        self.flows.pop('review')
        for key, change in zip(ROLES, [
                dict(time=self.now.replace(tzinfo=None).isoformat()), dict(role='SECRET'),
                dict(error=['SECRET']), dict(state='推进中'), dict(time='SECRET'), {}]):
            self.path(key).write_text(json.dumps(dict(self.row, **change)))
        self.path('project').write_text('{"state":"SECRET",' + json.dumps(self.row)[1:])
        diag = self.check()['diagnostics']
        self.assertNotIn('policy', diag)
        self.assertNotIn(CONFIG, str(diag))
        self.assertIn('采样或商品研究记录待核', diag['business']['market'])
        self.assertIn('缺角色回执', diag['business']['review'])
