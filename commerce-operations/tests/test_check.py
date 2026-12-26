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

    def check(self, code=1, scope=SCOPE, imported=False):
        binding = 'from hourly_review import SCOPE' if imported else f'SCOPE = "{SCOPE}"'
        health = self.assets / 'ops_health.py'
        health.write_text(f'{binding}\ndef evaluate(): return {self.flows!r}\n')
        health.chmod(0o600)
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

    def closed_fixture(self):
        self.assets.chmod(0o700)
        for role in ROLES:
            self.path(role).chmod(0o600)
        source = self.assets / 'stream.py'
        source.write_text(f"""
SCOPE = {SCOPE!r}
from pathlib import Path as P
import json
raise RuntimeError("SECRET")

def enabled(c):
    return (c.get('auto_reviewed') is True and c.get('scope') == SCOPE
            and c.get('budget') == 713 and c.get('roi') == 8.375)

def mode():
    c = json.loads(P('fixture/options.json').read_text())
    if not P('portfolio/flag').exists() or not enabled(c):
        raise RuntimeError('SECRET')
    return c
""")
        source.chmod(0o600)
        self.marker = self.assets / 'portfolio/flag'
        self.marker.touch()
        self.marker.chmod(0o644)
        self.config = self.assets / 'fixture/options.json'
        self.config.parent.mkdir()
        self.config.parent.chmod(0o755)
        self.options = dict(scope=SCOPE, auto_reviewed=False, budget=713, roi=8.375, join=[7])
        self.config.write_text(json.dumps(self.options))
        self.config.chmod(0o600)

    def test_confirmed_off_preserves_blockers(self):
        before = self.check()
        self.closed_fixture()
        after = self.check()
        new = after.pop('diagnostics')
        old = before.pop('diagnostics')
        self.assertEqual(before, after)
        self.assertEqual(old['business'], new['business'])
        self.assertIn('自动补片已关闭，保持关闭', new['policy'])
        self.assertNotIn('未确认', str(new))
        self.assertNotIn('713', str(new))
        self.assertNotIn('8.375', str(new))

    def assert_uncertain(self):
        self.assertNotIn('保持关闭', str(self.check()))

    def test_unconfirmed_options(self):
        self.closed_fixture()
        for change in [dict(auto_reviewed=v) for v in (True, 0, None, 'false')] + [
                dict(scope=SCOPE+'0'), dict(budget=714), dict(roi=8.5), dict(join=['SECRET'])]:
            self.config.write_text(json.dumps(dict(self.options, **change)))
            self.assert_uncertain()
        for raw in ['{', '[]', '{"scope":"SECRET",' + json.dumps(self.options)[1:],
                    json.dumps(self.options).replace('8.375', 'NaN')]:
            self.config.write_text(raw)
            self.assert_uncertain()

    def test_partial_confirmation(self):
        self.closed_fixture()
        path = self.path('send')
        for row in [dict(time=self.row['time'], state='推进中'), dict(self.row, error=CONFIG+'SECRET'),
                    dict(self.row, time=(self.now - timedelta(minutes=21)).isoformat())]:
            path.write_text(json.dumps(row))
            self.assert_uncertain()
        path.unlink()
        self.assert_uncertain()

    def test_untrusted_files(self):
        self.closed_fixture()
        for path, mode in [(self.assets, 0o755), (self.config.parent, 0o777),
                           (self.marker.parent, 0o775), (self.config, 0o644),
                           (self.marker, 0o666), (self.path('plan'), 0o644)]:
            original = path.stat().st_mode
            path.chmod(mode)
            self.assert_uncertain()
            path.chmod(original)
        for path in (self.config, self.marker, self.path('verify'), self.config.parent):
            other = path.rename(path.with_suffix('.other'))
            self.assert_uncertain()
            path.symlink_to(other)
            self.assert_uncertain()
            path.unlink()
            other.rename(path)

    def test_proof_cannot_escape_or_alias(self):
        self.closed_fixture()
        source = self.assets / 'stream.py'
        original = source.read_text()
        for alias in ('../ecommerce-assets/fixture/options.json', str(self.config),
                      'fixture/../fixture/options.json'):
            source.write_text(original.replace('fixture/options.json', alias))
            self.assert_uncertain()
        source.write_text(original.replace('8.375)', '8.375 and c.get("extra"))'))
        self.assert_uncertain()
        source.write_text(original)
        for path in (self.config, self.marker, self.path('project'), source):
            alias = self.home / 'alias'
            os.link(path, alias)
            self.assert_uncertain()
            alias.unlink()

    def test_normal_roles_stay_normal_when_off(self):
        self.closed_fixture()
        for flow in self.flows.values():
            flow.update(state='ok', at=self.row['time'])
        for role in ROLES:
            self.path(role).write_text(json.dumps(dict(time=self.row['time'], state='推进中')))
        result = self.check(0)
        self.assertEqual(result['status'], '已核')
        self.assertNotIn('保持关闭', str(result))

    def test_conflicting_business_contract(self):
        self.closed_fixture()
        source = self.assets / 'stream.py'
        original = source.read_text()
        for changed in (original.replace(SCOPE, SCOPE+'0'), original.replace(f'SCOPE = {SCOPE!r}', ''),
                        original + '\nenabled = lambda c: False', original + '\nSCOPE = "SECRET"'):
            source.write_text(changed)
            self.assert_uncertain()

    def test_imported_scope_must_have_same_source(self):
        self.closed_fixture()
        source = self.assets / 'stream.py'
        source.write_text(source.read_text().replace(f'SCOPE = {SCOPE!r}', 'from port_run import SCOPE'))
        (self.assets / 'hourly_review.py').write_text(f'SCOPE = {SCOPE!r}')
        bridge = self.assets / 'port_run.py'
        bridge.write_text('from hourly_review import SCOPE\nfrom port_rules import *')
        bridge.chmod(0o600)
        rules = self.assets / 'port_rules.py'
        rules.write_text('raise RuntimeError("SECRET")')
        self.assertIn('保持关闭', self.check(imported=True)['diagnostics']['policy'])
        rules.write_text('SCOPE = "SECRET"')
        self.assertNotIn('保持关闭', str(self.check(imported=True)))
