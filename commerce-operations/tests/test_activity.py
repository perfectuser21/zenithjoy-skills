import json
from hashlib import sha256
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ENTRY = Path(__file__).resolve().parents[1] / 'scripts/activity.py'
TASK = 'aaaaaaaa-bbbb-4ccc-8ddd-eeeeeeeeeeee'
SCOPE = '11111111111/22222222222/33333333333'
LIVE = dict(day='2026-12-25', plans=SCOPE.split('/')[1:2], usable=True, pages=50,
            unique=500, total=500, pending=0, audits={'审核通过': 500},
            totals=dict(曝光=10, 点击=1, 消耗分=1, 支付订单=0, 净单=0))
DRIVER = """
import json, os, pathlib, runpy, subprocess, sys
def fake(cmd, **kw):
    assert not kw.get('shell')
    source = kw.get('input', b'').decode()
    if cmd[0] == '/usr/bin/ssh':
        prefix, source = source.split(chr(10), 1)
        assert prefix.startswith('const materialKey = ') and len(json.loads(prefix[20:])) == 64
    pathlib.Path(os.environ['HOME'], 'call').write_text(json.dumps(
        [cmd, kw.get('cwd', os.getcwd()), source], default=str))
    raw = os.environ['DATA']
    if '"at": "NOW"' in raw:
        from datetime import datetime, timezone, timedelta
        data = json.loads(raw)
        now = datetime.now(timezone(timedelta(hours=8)))
        data.update(at=now.isoformat(), day=now.date().isoformat())
        raw = json.dumps(data)
    return subprocess.CompletedProcess(cmd, int(os.environ['RC']), raw.encode(), b'SECRET')
subprocess.run = fake
sys.argv.pop(0)
runpy.run_path(sys.argv[0], run_name='__main__')
"""


class Activity(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name).resolve()
        self.ops = self.home / '运营监察/部门经营'
        self.assets = self.home / '.local/share/zenithjoy/ecommerce-assets'
        self.live = self.ops / '电商只读核验/live'
        self.cfg = self.ops / '电商内部接力/configs' / (TASK + '.json')
        for folder in (self.assets, self.live, self.cfg.parent):
            folder.mkdir(parents=True, mode=0o700)
        (self.assets / 'ops_health.py').write_text(f'SCOPE = "{SCOPE}"')
        self.cfg.write_text(json.dumps(dict(parent_task_id=TASK, scope=['scan'])))
        self.cfg.chmod(0o600)
        self.call = self.home / 'call'

    def invoke(self, name, data, rc=0, expected=0, extra=(), brief='', scope=SCOPE, task=TASK):
        self.call.unlink(missing_ok=True)
        args = [name, '--task-id', task]
        if name in ('live', 'check', 'review', 'market'):
            args += ['--scope', scope]
        cwd = self.ops if name in ('manager', 'discover') else self.assets
        env = dict(os.environ, HOME=str(self.home), RC=str(rc),
                   DATA=data if isinstance(data, str) else json.dumps(dict(data, secret='SECRET')))
        p = subprocess.run([sys.executable, '-I', '-B', '-c', DRIVER, ENTRY, *args, *extra],
                           cwd=cwd, env=env, input=brief, text=True, capture_output=True)
        self.assertEqual(p.returncode, expected, p.stderr)
        self.assertEqual(p.stderr, '')
        self.assertNotIn('SECRET', p.stdout)
        self.assertNotIn(SCOPE, p.stdout)
        receipt = json.loads(p.stdout)
        if task == TASK:
            self.assertEqual(receipt['task_id'], TASK)
        if expected == 2:
            self.assertFalse(self.call.exists())
        return receipt['status']

    def test_readers(self):
        items = [dict(role=k, diff=[], state='ok', healthy=True)
                 for k in ('market', 'production', 'operations', 'review')]
        for name, data, script in [('discover', dict(ok=True, pending=[]), 'discover.py'),
                                   ('check', dict(healthy=True, items=items), 'evidence.py'),
                                   ('review', dict(status='已核'), 'readback.py'),
                                   ('market', dict(status='已核'), 'readback.py')]:
            self.assertEqual(self.invoke(name, data), '已核')
            cmd, cwd, _ = json.loads(self.call.read_text())
            self.assertEqual(Path(cmd[3]).name, script)
            if name == 'discover':
                self.assertEqual(cmd[4:], ['--m4', '--state', '千川200登记对账'])
            else:
                self.assertEqual(cmd[4:7], [name, '--scope', SCOPE])
                if name != 'check':
                    self.assertEqual(cmd[7:], ['--out', str(self.live.parent / name)])
            self.invoke(name, 'SECRET', 1, 1)
        items[2].update(diff=['缺回执摘要'], healthy=False)
        self.assertEqual(self.invoke('check', dict(healthy=False, items=items), 1, 1), '业务阻断')
        self.assertEqual(self.invoke('check', dict(healthy=True), expected=1), '异常')
        self.assertEqual(self.invoke('review', dict(status='待核')), '待核')
        self.assertEqual(self.invoke('discover', dict(ok=True, pending=['SECRET'])), '待核')

    def test_manager(self):
        self.assertEqual(self.invoke('manager', dict(id=TASK), brief='SECRET'), '已接力')
        cmd, cwd, brief = json.loads(self.call.read_text())
        self.assertEqual(cmd[4:], ['start', '--config', str(self.cfg), '--batch', 'scan-' + TASK])
        self.assertEqual(brief, 'SECRET')
        self.invoke('manager', 'SECRET', 1, 1, brief='SECRET')
        self.invoke('manager', {}, expected=2)
        self.cfg.write_text('{}')
        self.invoke('manager', {}, expected=2, brief='SECRET')

    def test_window(self):
        live = dict(LIVE, at='NOW', plan=SCOPE.split('/')[1],
                    product=SCOPE.split('/')[2], scope_hash=sha256(SCOPE.encode()).hexdigest(),
                    status='已核', money=dict(gmv=0, net_gmv=0), settings=[None, None],
                    rejected_paid=0, id_hash='b'*64)
        self.assertEqual(self.invoke('live', live), '已核')
        cmd, cwd, source = json.loads(self.call.read_text())
        self.assertEqual(cwd, str(self.live))
        self.assertEqual(cmd[-2], 'xian-m4')
        self.assertTrue(cmd[-1].endswith(SCOPE.replace('/', ' ') + ' --window'))
        self.assertEqual(source, ENTRY.with_name('live.mjs').read_text())
        path, = self.live.glob('A-*.json')
        self.assertEqual(path.stat().st_mode & 0o777, 0o600)
        self.assertNotIn('SECRET', path.read_text())
        self.assertEqual(json.loads(path.read_text())['plans'], ['2222'])
        self.assertEqual(self.invoke('live', LIVE, expected=1), '待核')
        pending = dict(LIVE, usable=False, reason='商品归属或审核待核', pending=2, audits={'审核通过': 498})
        self.assertEqual(self.invoke('live', pending, 1, 1), '待核')
        self.invoke('live', dict(LIVE, plan='99999999999'), expected=1)
        self.invoke('live', '{}{}', expected=1)
        for bad in [dict(pending, pages=49), dict(pending, unique=499), dict(pending, pending=3),
                    dict(pending, reason='SECRET'), 'SECRET', '{}{}', dict(LIVE, totals={'SECRET': 1})]:
            self.invoke('live', bad, 1, 1)
        for path in self.live.iterdir():
            self.assertNotIn('SECRET', path.read_text())

    def test_rejections(self):
        for name in ['other', 'manager', 'discover', 'review', 'market', 'check', 'live']:
            self.invoke(name, {}, expected=2, extra=['--host', 'SECRET'], brief='SECRET')
            self.invoke(name, {}, expected=2, task='../SECRET')
        for scope in [SCOPE + ';SECRET', SCOPE.replace('1', '9')]:
            for name in ('live', 'review', 'market', 'check'):
                self.invoke(name, {}, expected=2, scope=scope)
        self.cfg.chmod(0o644)
        self.invoke('manager', {}, expected=2, brief='SECRET')
        self.invoke('manager', {}, expected=2, extra=['--sandbox'], brief='SECRET')
        self.invoke('live', {}, expected=2, extra=['--slot', 'B'])


if __name__ == '__main__':
    unittest.main()
