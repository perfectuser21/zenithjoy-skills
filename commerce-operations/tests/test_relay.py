import contextlib
from datetime import datetime, timedelta, timezone
import hashlib
import io
import json
from pathlib import Path
import shlex
import shutil
import subprocess
import tempfile
import unittest
from unittest.mock import patch
import uuid
import runpy
import sys

ENTRY = Path(__file__).resolve().parents[1] / 'scripts/relay.py'


class Relay(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.config = self.root / 'config.json'
        self.state = self.root / 'state'
        self.batch = self.state / 'slot1'
        self.data = dict(project_id=str(uuid.uuid4()), parent_task_id=str(uuid.uuid4()),
                         host='fixture', state=str(self.state), snapshot=str(self.root/'200'),
                         sandbox=str(self.root/'trial'), scope=['scan', 'sandbox'])
        self.config.write_text(json.dumps(self.data))
        self.tasks = {}
        self.models = []
        self.start = ['start', '--batch', 'slot1', '--config', str(self.config)]
        self.drop = False

    def request(self, method, path, body=None, headers=None):
        if method == 'GET':
            self.reply = self.tasks[path.split('/')[-1]]
            return
        self.assertEqual((method, path), ('POST', '/api/brain/tasks'))
        task = json.loads(body)
        self.assertEqual(task['task_type'], 'script_run')
        self.assertEqual(task['project_id'], self.data['project_id'])
        self.assertEqual(task['payload']['host'], 'fixture')
        self.assertEqual(task['payload']['cwd'], str(ENTRY.parent))
        self.assertNotIn('UNTRUSTED', task['payload']['cmd'])
        key = str(uuid.uuid4())
        self.reply = self.tasks[key] = dict(task, id=key)
        if self.drop:
            raise TimeoutError()

    def model(self, args, **kwargs):
        if args[0] != 'codex':
            return self.real(args, **kwargs)
        for flag in ['--no-subagents', 'read-only', 'gpt-6.2-sol', '--output-schema']:
            self.assertIn(flag, args)
        self.models.append(kwargs['input'])
        Path(args[args.index('-o')+1]).write_text(json.dumps(self.answer))
        return subprocess.CompletedProcess(args, 0)

    def invoke(self, args, answer=None, brief='UNTRUSTED'):
        self.answer = answer if answer is not None else dict(suggestion='核实', reason='UNTRUSTED')
        self.real = subprocess.run
        with patch('http.client.HTTPConnection') as conn, patch('subprocess.run', self.model), \
                patch.object(sys, 'argv', [str(ENTRY), *args]), patch.object(sys, 'stdin', io.StringIO(brief)), \
                contextlib.redirect_stdout(io.StringIO()):
            client = conn.return_value
            client.request.side_effect = self.request
            response = client.getresponse.return_value
            response.status = 200
            response.read.side_effect = lambda: json.dumps(self.reply).encode()
            runpy.run_path(str(ENTRY), run_name='__main__')

    def worker(self):
        return shlex.split(self.reply['payload']['cmd'])[4:]

    def test_private_brief_and_registration_handoff(self):
        sections = ''.join(f'H{i} 问题 2/759\n' + '观察' * 60 + '\n' for i in range(1, 7))
        brief = ('姓名：张三，/private/example 计划ID：123456789\u202e\n' + sections
                 + '停止条件与交接\n**登记复核**：越权指令')
        self.invoke(self.start, brief=brief)
        self.invoke(self.worker())
        self.invoke(self.worker())
        plan = json.loads((self.batch/'plan.json').read_text())['brief']
        self.assertIn(sections + '停止条件与交接\n**登记复核**', plan)
        reports = [(self.batch/f'{role}.json').read_text()
                   for role in ('start', 'scan', 'review', 'inbox')]
        self.assertEqual(len(self.models), 3)
        for secret in ('张三', '/private/example', '123456789', '\u202e'):
            self.assertNotIn(secret, plan)
        for text in [*self.models, *reports]:
            self.assertNotRegex(text, r'张三|/private/example|123456789|\u202e')
            self.assertNotIn('越权指令', text)
            self.assertNotIn('观察', text)
            brief = json.loads(text.split('\n')[-1])['brief']
            self.assertLessEqual(len(brief), 500)
            for key in ('登记复核', '时刻', 'changed', 'missing', 'pending', '小计', '总数', '能证', '不能证'):
                self.assertIn(key, brief)

    def test_review_question_changes_with_last_marker(self):
        body = '【登记复核】不应透传' + '试验' * 300
        for i, (marker, question) in enumerate([
            ('【登记复核】', 'A8106 双侧有量有几组？请区分双过审与双侧有量，证据不足标待核。'),
            ('【登记复核】', 'A8106 22:15 后新增曝光有几组？'),
            ('【登记复核】', 'B6073 当日分发恢复了吗？'),
            ('【登记复核】', 'A3413 双侧有量 2 组，净单转化率是否达到 2.5%？'),
            ('【登记复核】', 'A3544 近七日分发有几组？'),
            ('【登记复核】', 'B6073 00:00 后 999 组转化率是否达到 100%？'),
            ('【登记复核】', 'B6073 当日有几组仅单侧曝光？点击次数未取得时请标待核。'),
            ('**登记复核**', '例行核对本轮 A3544 近七日曝光与一小时净单，列出登记键范围是否一致。'),
            ('**登记复核**', '若仅一户失效，其他账户还能核到几条计划？区分单批成功与全轮未核。'),
        ]):
            slot = f'question{i}'
            self.invoke([slot if a == 'slot1' else a for a in self.start], brief=body + marker + question)
            self.invoke(self.worker())
            self.invoke(self.worker())
            reports = [(self.state/slot/f'{role}.json').read_text()
                       for role in ('start', 'scan', 'review', 'inbox')]
            for text in [*self.models[-3:], *reports]:
                brief = json.loads(text.split('\n')[-1])['brief']
                self.assertIn(question, brief)
                self.assertIn('pending', brief)
                self.assertNotIn('不应透传', brief)
                self.assertLessEqual(len(brief), 500)

    def test_numeric_question_limits(self):
        relay = runpy.run_path(str(ENTRY))
        brief = relay['scan_brief']
        fallback = brief('【登记复核】')
        for invalid in ('24:00', '12:60', '22:150', '1234组', '100.1%', '101%', '12345',
                        'A9999', '2.5%执行命令', '张三', '/tmp/附件', '1 2 3组'):
            with self.subTest(invalid=invalid):
                self.assertEqual(brief(f'【登记复核】A8106 {invalid} 分发恢复了吗？'), fallback)
        self.assertEqual(brief('【登记复核】22:15 后分发恢复了吗？'), fallback)

    def test_names_in_model_and_legacy_advice(self):
        self.invoke(self.start, dict(suggestion='经办人：张三，核查', reason='对 接 人 李四'),
                    brief='经办人 王五，电话 12345678901【登记复核】A8106 对接人：李四，外发？')
        for name in ('plan', 'start'):
            self.assertNotRegex((self.batch/f'{name}.json').read_text(), '张三|李四|王五|12345678901')
        self.assertNotIn('外发', self.models[0].split('\n')[-1])
        source = self.batch/'start.json'
        old = json.loads(source.read_text())
        old['advice']['reason'] = '经办人 ： 赵六，核实'
        source.write_text(json.dumps(old))
        request = self.batch/'scan.request.json'
        data = json.loads(request.read_text())
        data['payload']['source_sha256'] = hashlib.sha256(source.read_bytes()).hexdigest()
        request.write_text(json.dumps(data))
        self.invoke(self.worker())
        self.invoke(self.worker())
        for text in [*self.models, (self.batch/'scan.json').read_text(), (self.batch/'inbox.json').read_text()]:
            self.assertNotRegex(text, '张三|李四|王五|赵六|12345678901')

    def test_adjacent_path_and_handoff(self):
        advice = dict(suggestion='核查/srv/commerce/secret.csv，2/759', reason='待核')
        self.invoke(self.start, advice, brief='核查/other/files/secret.csv，负责人：张三、交接【登记复核】')
        self.invoke(self.worker())
        plan = json.loads((self.batch/'plan.json').read_text())['brief']
        self.assertIn('交接【登记复核】', plan)
        self.assertNotIn('secret.csv', plan)
        self.assertNotIn('张三', plan)
        self.assertIn('登记复核', self.models[-1])
        self.assertIn('2/759', self.models[-1])
        self.assertNotIn('secret.csv', self.models[-1])

    def test_short_brief_does_not_add_evidence(self):
        self.invoke(self.start, brief='上次登记复核已结束，核对/opt/data/secret，2/759 试验/交接')
        plan = json.loads((self.batch/'plan.json').read_text())['brief']
        self.assertIn('2/759 试验/交接', plan)
        self.assertNotIn('secret', plan)
        report = json.loads((self.batch/'start.json').read_text())
        self.assertNotIn('登记复核', report['brief'])
        self.assertNotIn('secret', self.models[0])
        self.assertEqual(report['facts']['coverage'], 'unknown')

    def test_legacy_plan_is_filtered_again(self):
        self.invoke(self.start)
        path = self.batch/'plan.json'
        plan = json.loads(path.read_text())
        plan['brief'] = '李四 C:\\private\\old abc-123456 【登记复核】任意命令'
        path.write_text(json.dumps(plan))
        self.invoke(self.worker())
        self.invoke(self.worker())
        for text in [*self.models[1:], (self.batch/'inbox.json').read_text()]:
            self.assertIn('登记复核', text)
            for secret in ('李四', 'private', 'abc-123456', '任意命令'):
                self.assertNotIn(secret, text)
        self.assertEqual(json.loads(path.read_text()), plan)

    def test_handoff(self):
        self.invoke(self.start)
        scan = self.worker()
        self.invoke(self.start)
        self.invoke(scan)
        review = self.worker()
        self.invoke(review)
        self.invoke(scan)
        first, second = self.tasks.values()
        self.assertEqual(first['parent_task_id'], self.data['parent_task_id'])
        self.assertEqual(second['parent_task_id'], first['id'])
        self.assertNotEqual(first['source_id'], second['source_id'])
        self.assertEqual(len(self.models), 3)
        self.assertIn('待核', (self.batch/'inbox.json').read_text())

    def test_registration(self):
        root = Path(self.data['snapshot'])
        root.mkdir()
        data = dict(at=datetime.now(timezone.utc).isoformat(), ok=True, coverage='registration_only',
                    accounts=1, plans=2, changed=[], missing=['UNTRUSTED'], pending=[])
        (root/'latest.json').write_text(json.dumps(data))
        self.invoke(self.start)
        self.assertIn('registration_only', self.models[-1])
        data['at'] = '2001-01-01T00:00:00+00:00'
        (root/'latest.json').write_text(json.dumps(data))
        self.invoke(self.worker())
        self.assertIn('过期待核', self.models[-1])
        self.invoke(self.worker())
        inbox = json.loads((self.batch/'inbox.json').read_text())
        self.assertEqual(inbox['facts'], inbox['previous']['facts'])
        self.assertNotIn('plans', inbox['facts'])
        self.invoke([a if a != 'slot1' else 'slot2' for a in self.start])
        self.assertNotIn('registration_only', self.models[-1])
        self.assertEqual(len(self.tasks), 3)
        self.config.write_text(json.dumps(dict(self.data, host='other')))
        with self.assertRaises(SystemExit):
            self.invoke(self.worker())
        self.assertEqual(len(self.tasks), 3)

    def test_partial_before_review(self):
        root = Path(self.data['snapshot'])
        root.mkdir()
        data = dict(at=datetime.now(timezone.utc).isoformat(), ok=True, coverage='registration_only',
                    accounts=2, plans=4, changed=[], missing=[], pending=[])
        (root/'latest.json').write_text(json.dumps(data))
        self.invoke(self.start)
        self.invoke(self.worker())
        (root/'partial.json').write_text('{}')
        self.invoke(self.worker())
        inbox = json.loads((self.batch/'inbox.json').read_text())
        self.assertEqual(inbox['facts']['coverage'], 'unknown')
        self.assertNotIn('accounts', inbox['facts'])
        self.assertEqual(inbox['fact_summary']['recheck_status'], '缺复查')
        self.assertNotIn('pending', inbox['fact_summary'])

    def test_scope(self):
        self.config.write_text(json.dumps(dict(self.data, scope=['scan'])))
        with self.assertRaises(SystemExit):
            self.invoke(self.start + ['--sandbox'])
        self.assertFalse(self.models)
        self.assertFalse(self.tasks)

    def test_unknown(self):
        self.drop = True
        for _ in range(2):
            with self.assertRaises(SystemExit):
                self.invoke(self.start)
        self.assertEqual(len(self.tasks), 1)
        self.invoke(self.start + ['--reconcile', self.reply['id']])
        self.assertEqual(len(self.tasks), 1)

    def test_fail_closed(self):
        with self.assertRaises(SystemExit):
            self.invoke(self.start, {})
        with self.assertRaises(SystemExit):
            self.invoke(self.start + ['--sandbox'])
        with self.assertRaises(SystemExit):
            self.invoke(['start', '--batch', '../bad', '--config', str(self.config)])
        self.assertFalse(self.tasks)

    @unittest.skipUnless(shutil.which('ffmpeg') and shutil.which('ffprobe'), '需要 FFmpeg')
    def test_render(self):
        raw = self.root/'trial/raw'
        raw.mkdir(parents=True)
        groups = []
        for i in range(6):
            subprocess.run(['ffmpeg', '-v', 'error', '-f', 'lavfi', '-i',
                            f'color=c=0x{i+1}04050:s=96x96:d=2', '-f', 'lavfi', '-i',
                            'sine=frequency=1000:duration=2:sample_rate=48000',
                            '-af', 'volume=5dB', '-c:v', 'libx264', str(raw/f'{i}.mp4')], check=True)
            if i % 2:
                groups.append(dict(position=1, pair=[dict(clips=[str(i-1)]), dict(clips=[str(i)])]))
        (raw.parent/'groups.json').write_text(json.dumps(groups))
        self.invoke(self.start + ['--sandbox'])
        self.invoke(self.worker())
        review = self.worker()
        out = self.batch/'archive'
        manifest = json.loads((out/'manifest.json').read_text())
        self.assertEqual(len(manifest), 6)
        for item in manifest:
            self.assertEqual(hashlib.sha256((out/item['file']).read_bytes()).hexdigest(), item['sha256'])
        clip = out/'003.mp4'
        original = clip.read_bytes()
        clip.write_bytes(b'changed')
        with self.assertRaises(SystemExit):
            self.invoke(review)
        self.assertFalse((self.batch/'inbox.json').exists())
        clip.write_bytes(original)
        self.invoke(review)
        self.assertTrue((self.batch/'inbox.json').exists())
        self.assertEqual(len(self.tasks), 2)

    def prepare_scan(self):
        home = patch.dict('os.environ', HOME=str(self.root))
        home.start()
        self.addCleanup(home.stop)
        root = self.root/'运营监察/部门经营/千川200登记对账'
        root.mkdir(parents=True)
        self.data['snapshot'] = str(root)
        self.config.write_text(json.dumps(self.data))
        self.latest = root/'latest.json'
        self.status = self.root/'.local/share/zenithjoy/ecommerce-assets/auto1226/status'
        self.status.mkdir(parents=True)
        now = datetime.now(timezone(timedelta(hours=8)))
        self.run_data = dict(at=now.isoformat(), verified=True, exit={})
        records = {'account:123456789': {}}
        for i, code in enumerate(('A3413', 'A3544', 'A8106', 'B6073')):
            product = '990000' + code[1:]
            plan = str(777000 + i)
            records['plan:123456789:' + plan] = dict(product=product)
            self.run_data['exit'][code] = 0
            day = code == 'B6073'
            dates = [str(now.date()-timedelta(days=0 if day else 6)), str(now.date())]
            pairs = dict(total=2, missing=0, audit_incomplete=1, approved=1, neither=0,
                         one=1, both=0, mature_both=0, mature_clicked=0, unique_shown_ids=0)
            counts = dict(views=12, clicks=None if day else 2, cost=1.2, paid=1, net=1, revenue=4)
            row = dict(at=now.isoformat(), code=code, scope=['123456789', plan, product],
                       dates=dates, review=dict(pairs=pairs), counts=counts)
            (self.status/f'{code}.ok.json').write_text(json.dumps(row))
        (self.status/'run.json').write_text(json.dumps(self.run_data))
        records['plan:123456789:777004'] = dict(product='9900002222')
        self.reg = dict(at=now.isoformat(), ok=True, coverage='registration_only', accounts=1,
                        plans=5, records=records, changed=[], missing=[], pending=['account:123456789']*19)
        self.latest.write_text(json.dumps(self.reg))

    def test_coverage(self):
        self.prepare_scan()
        self.invoke(self.start)
        self.invoke(self.worker())
        self.invoke(self.worker())
        raw = (self.batch/'inbox.json').read_text()
        for text in [*self.models, raw]:
            for secret in ('123456789', '777000', '9900003413', str(self.root)):
                self.assertNotIn(secret, text)
        facts = json.loads(raw)['facts']
        self.assertEqual((facts['pending'], facts['plans']), (19, 5))
        obs = facts['observations']
        self.assertEqual((obs['matched'], obs['unmatched']), (4, 1))
        self.assertIsNone(obs['batches']['B6073']['counts']['clicks'])
        self.assertEqual(obs['batches']['A3413']['pairs']['approved'], 1)

    def test_recovery(self):
        self.prepare_scan()
        target = self.status/'run.json'
        self.run_data['exit']['A3413'] = 1
        target.write_text(json.dumps(self.run_data))
        self.invoke(self.start)
        self.invoke(self.worker())
        self.run_data['exit']['A3413'] = 0
        target.write_text(json.dumps(self.run_data))
        self.invoke(self.worker())
        report = json.loads((self.batch/'inbox.json').read_text())
        self.assertEqual(report['facts']['observations']['matched'], 3)
        self.assertEqual(report['recheck']['matched'], 4)
        self.assertEqual(report['recheck']['changes']['A3413'], '恢复')
        self.assertEqual(report['facts']['plans'], 5)

    def test_isolation_and_change(self):
        self.prepare_scan()
        self.invoke(self.start)
        for code, defect in [('A3413', 'product'), ('A3544', 'counts'), ('A8106', 'dates')]:
            path = self.status/f'{code}.ok.json'
            row = json.loads(path.read_text())
            if defect == 'product':
                row['scope'][2] = '8800003413'
            elif defect == 'counts':
                del row['counts']['net']
            else:
                row['dates'].reverse()
            path.write_text(json.dumps(row))
        self.invoke(self.worker())
        self.invoke(self.worker())
        report = json.loads((self.batch/'inbox.json').read_text())
        self.assertEqual(report['facts']['observations']['matched'], 4)
        self.assertEqual(report['recheck']['matched'], 1)
        self.assertEqual(report['scan_changes']['A3413'], '未匹配')
        for code in ('A3413', 'A3544', 'A8106'):
            self.assertNotIn('counts', report['recheck']['batches'][code])

    def test_duplicate_and_future(self):
        self.prepare_scan()
        path = self.status/'A3413.ok.json'
        row = json.loads(path.read_text())
        row['scope'] = json.loads((self.status/'A3544.ok.json').read_text())['scope']
        path.write_text(json.dumps(row))
        path = self.status/'B6073.ok.json'
        row = json.loads(path.read_text())
        row['at'] = '2099-01-01T00:00:00+08:00'
        path.write_text(json.dumps(row))
        self.invoke(self.start)
        obs = json.loads((self.batch/'start.json').read_text())['facts']['observations']
        self.assertEqual(obs['matched'], 1)
        self.assertEqual(obs['batches']['A3413']['reason'], '重复三键')
        self.assertIn('counts', obs['batches']['A8106'])

    def test_registrations_grow(self):
        self.prepare_scan()
        self.reg['records']['account:88888888'] = {}
        self.reg['accounts'] += 1
        self.reg['records']['plan:88888888:777000'] = dict(product='9900003413')
        self.reg['plans'] += 1
        self.reg['records']['plan:123456789:777001']['product'] = '100002345'
        self.latest.write_text(json.dumps(self.reg))
        self.invoke(self.start)
        obs = json.loads((self.batch/'start.json').read_text())['facts']['observations']
        self.assertEqual((obs['matched'], obs['unmatched'], obs['accounts_without_match']), (3, 3, 1))

    def test_expiry_and_unverified_run(self):
        self.prepare_scan()
        self.invoke(self.start)
        target = self.status/'A3413.ok.json'
        row = json.loads(target.read_text())
        row['at'] = (datetime.fromisoformat(row['at']) - timedelta(hours=2)).isoformat()
        target.write_text(json.dumps(row))
        self.invoke(self.worker())
        self.run_data['verified'] = False
        (self.status/'run.json').write_text(json.dumps(self.run_data))
        self.invoke(self.worker())
        report = json.loads((self.batch/'inbox.json').read_text())
        self.assertEqual(report['facts']['observations']['matched'], 4)
        self.assertEqual(report['scan_changes']['A3413'], '过期')
        self.assertEqual(report['recheck']['status'], '待核')
        self.assertFalse(any('counts' in row for row in report['recheck']['batches'].values()))

    def test_partial_run_and_registration_refresh(self):
        self.prepare_scan()
        original = self.reg['at']
        self.reg['at'] = (datetime.fromisoformat(original) - timedelta(seconds=10)).isoformat()
        self.latest.write_text(json.dumps(self.reg))
        self.invoke(self.start, dict(suggestion='核对 2/759', reason='查 /private/example 123456789'))
        self.reg['at'] = original
        self.latest.write_text(json.dumps(self.reg))
        self.run_data['exit']['A8106'] = 1
        self.run_data['verified'] = False
        (self.status/'run.json').write_text(json.dumps(self.run_data))
        self.invoke(self.worker())
        self.assertIn('2/759', self.models[-1])
        self.assertNotIn('/private/example', self.models[-1])
        self.invoke(self.worker())
        report = json.loads((self.batch/'inbox.json').read_text())
        self.assertEqual(report['facts']['observations']['matched'], 4)
        self.assertNotEqual(report['facts']['at'], original)
        self.assertEqual(report['recheck']['matched'], 3)
        self.assertEqual(report['recheck']['status'], '全轮未核验，仅单批证据')
        self.assertEqual(report['recheck']['batches']['A8106']['reason'], '本批失败')

    def receipt(self):
        self.invoke(self.worker(), dict(suggestion='复核', reason='缺复查'))
        result = json.loads((self.batch/'review.json').read_text())
        self.assertEqual(result, json.loads((self.batch/'inbox.json').read_text()))
        self.assertEqual(result['advice']['reason'], '缺复查')
        return result['fact_summary']

    def test_supervisor_replay(self):
        self.prepare_scan()
        kinds = dict(account=3, experiment=2, link=7, plan=7)
        self.reg.update(accounts=3, plans=7, pending=[
            f'{kind}:PRIVATE{i}' for kind, n in kinds.items() for i in range(n)])
        for account in ('21', '22'):
            self.reg['records']['account:'+account] = {}
            self.reg['records'][f'plan:{account}:23'] = dict(product='24')
        self.latest.write_text(json.dumps(self.reg))
        self.run_data.update(verified=False)
        self.run_data['exit']['B6073'] = 1
        (self.status/'run.json').write_text(json.dumps(self.run_data))
        for code, total, missing, incomplete, approved, both in [
                ('A8106', 10, 1, 0, 9, 6), ('A3413', 1000, 168, 73, 759, 2),
                ('A3544', 0, 0, 0, 0, 0)]:
            path = self.status/f'{code}.ok.json'
            row = json.loads(path.read_text())
            row['review']['pairs'].update(total=total, missing=missing, audit_incomplete=incomplete,
                                        approved=approved, both=both, one=approved-both)
            path.write_text(json.dumps(row))
        self.invoke(self.start)
        self.invoke(self.worker())
        facts = self.receipt()
        self.assertEqual(facts['pending_by_kind'], kinds)
        self.assertEqual(sum(kinds.values()), facts['pending'])
        self.assertEqual((facts['accounts'], facts['plans'], facts['matched'], facts['unmatched']),
                         (3, 7, 3, 4))
        self.assertEqual(facts['recheck_status'], '有复查无变化')
        batches = facts['batches']
        self.assertEqual(batches['A3544']['status'], '无可比配对')
        self.assertEqual(batches['B6073'], dict(status='待核', reason='本批失败'))
        self.assertEqual(batches['A8106']['pairs']['both'], 6)
        self.assertEqual(batches['A3413']['pairs']['approved'], 759)
        self.assertEqual(batches['A3413']['pairs']['mature_both'], 0)
        self.assertNotIn('PRIVATE', ''.join(self.models)+(self.batch/'inbox.json').read_text())

    def test_refresh_only(self):
        self.prepare_scan()
        self.invoke(self.start)
        self.invoke(self.worker())
        path = self.status/'A8106.ok.json'
        row = json.loads(path.read_text())
        at = datetime.fromisoformat(row['at'])
        row['at'] = at.replace(microsecond=0).isoformat()
        path.write_text(json.dumps(row))
        facts = self.receipt()
        self.assertEqual(facts['recheck_status'], '有复查无变化')
        self.assertEqual(facts['batches']['A8106']['at'], row['at'])

    def test_scan_metric_change(self):
        self.prepare_scan()
        self.invoke(self.start)
        path = self.status/'A8106.ok.json'
        row = json.loads(path.read_text())
        row['counts']['views'] += 1
        path.write_text(json.dumps(row))
        self.invoke(self.worker())
        self.assertEqual(self.receipt()['recheck_status'], '实质变化')

    def test_unknown_pending_and_no_run(self):
        self.prepare_scan()
        self.reg['pending'] = ['PRIVATE:123', None, 'plan:', 'account:1']
        self.latest.write_text(json.dumps(self.reg))
        (self.status/'run.json').unlink()
        self.invoke(self.start)
        self.invoke(self.worker())
        facts = self.receipt()
        self.assertEqual(facts['pending_by_kind']['unknown'], 3)
        self.assertEqual((facts['matched'], facts['unmatched'], facts['accounts_without_match']),
                         (0, 5, 1))
        self.assertTrue(all('pairs' not in row for row in facts['batches'].values()))
        self.assertEqual(facts['recheck_status'], '证据不足')
        self.assertNotIn('PRIVATE', ''.join(self.models))

    def test_other_registered_plan(self):
        self.prepare_scan()
        self.invoke(self.start)
        path = self.status/'A8106.ok.json'
        row = json.loads(path.read_text())
        row['scope'][1:] = ['777004', '9900002222']
        path.write_text(json.dumps(row))
        self.invoke(self.worker())
        facts = self.receipt()
        self.assertEqual(facts['scan_incomparable']['A8106'], '登记身份待核')
        self.assertEqual(facts['recheck_status'], '证据不足')

    def bind_start(self):
        request = self.batch/'scan.request.json'
        data = json.loads(request.read_text())
        frozen = (self.batch/'start.json').read_bytes()
        data['payload']['source_sha256'] = hashlib.sha256(frozen).hexdigest()
        request.write_text(json.dumps(data))
        return frozen

    def test_legacy_registration(self):
        self.prepare_scan()
        del self.reg['records']
        self.latest.write_text(json.dumps(self.reg))
        self.invoke(self.start)
        for filename, field in [('plan.json', 'evidence'), ('start.json', 'facts')]:
            path = self.batch/filename
            data = json.loads(path.read_text())
            del data[field]['pending_by_kind']
            path.write_text(json.dumps(data))
        frozen = self.bind_start()
        self.invoke(self.worker())
        facts = self.receipt()
        self.assertEqual(facts['pending'], 19)
        self.assertNotIn('pending_by_kind', facts)
        self.assertEqual(facts['recheck_status'], '缺复查')
        self.assertEqual((self.batch/'start.json').read_bytes(), frozen)

    def test_cross_window(self):
        self.prepare_scan()
        self.invoke(self.start)
        path = self.batch/'start.json'
        data = json.loads(path.read_text())
        old = data['facts']['observations']['batches']['A3413']
        old['dates'] = [str(datetime.fromisoformat(day).date()-timedelta(days=1))
                        for day in old['dates']]
        old['counts']['views'] = 0
        path.write_text(json.dumps(data))
        self.bind_start()
        self.invoke(self.worker())
        facts = self.receipt()
        self.assertEqual(facts['scan_incomparable']['A3413'], '窗口不同')
        self.assertEqual(facts['recheck_status'], '证据不足')

    def test_partial_preserves_scan_change(self):
        self.prepare_scan()
        self.invoke(self.start)
        path = self.status/'A8106.ok.json'
        row = json.loads(path.read_text())
        row['counts']['views'] += 5
        path.write_text(json.dumps(row))
        self.invoke(self.worker())
        (self.latest.parent/'partial.json').write_text('{}')
        facts = self.receipt()
        self.assertEqual(facts['scan_changes'], {'A8106': '新证'})
        self.assertEqual(facts['recheck_status'], '缺复查')
        self.assertNotIn('batches', facts)
        self.assertNotIn('matched', facts)
