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

    def test_due_before_reschedule(self):
        first = self.rounds[0]['items']
        first[1]['review_at'] = '2026-12-26T11:00:00+08:00'
        first[2]['review_at'] = '2026-12-26T11:00:01+08:00'
        later = [dict(row, review_at='2026-12-26T14:00:00+08:00') for row in first]
        later[0].update(owner='新负责人', metric='净单', gap='新缺口', counter='净单下降', source='journal#9')
        later[3].update(status='成立', evidence=dict(source='proof#1', observation='净单3单',
                                                     at='2026-12-26T10:55:00+08:00'))
        later[4]['review_at'] = '2026-12-26T11:30:00+08:00'
        self.rounds.append(dict(at='2026-12-26T11:00:00+08:00', items=later))
        self.rounds.reverse()
        report = self.invoke()
        self.assertEqual([a['id'] for a in report['actions']], ['H1', 'H2', 'H5', 'H6'])
        self.assertEqual(report['actions'][0], dict(id='H1', owner='主管', metric='分钟曝光',
                         collect='缺同窗对照', counter='分钟曝光无改善', source='journal#1',
                         review_at='2026-12-26T10:30:00+08:00'))
        self.assertEqual(report['items'], later)
        self.rounds.append(dict(at=self.data['as_of'], items=later))
        self.assertEqual([a['id'] for a in self.invoke()['actions']], ['H5'])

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


class Experiments(unittest.TestCase):
    invoke = Hypotheses.invoke

    def setUp(self):
        self.data = json.loads((ROOT / 'examples/experiments.json').read_text())
        self.group = self.data['experiments'][0]
        self.first, self.last = self.group['observations']

    def review(self):
        return self.invoke()['experiment_reviews'][0]

    def test_late_start(self):
        result = self.review()
        self.assertEqual(result['status'], '观察')
        self.assertEqual(result['sources'], ['演示#1', '演示#2'])
        self.assertEqual([s['kind'] for s in result['signals']], ['零转有', '首单'])
        self.assertIn('保护', result['advice'])
        a, b = result['materials']
        self.assertEqual((a['hours'], b['hours']), (74.64, 48))
        self.assertEqual(a['due_at'], '2026-12-28T09:21:36+08:00')
        self.group['read_through'] = self.last['source']
        self.assertEqual(self.review()['signals'], [])

    def test_mixed(self):
        old = json.loads((ROOT / 'examples/hypotheses.json').read_text())
        self.data.update(old)
        result = self.invoke()
        self.assertEqual(result.pop('experiment_reviews')[0]['id'], 'E-demo')
        self.data = old
        self.assertEqual(result, self.invoke())

    def test_due(self):
        for obs in (self.first, self.last):
            for row in obs['materials']:
                row['joined_at'] = '2026-12-21T04:00:00Z'
        for counts, reason in [((9, 0), '单侧分发'), ((0, 0), '双零'), ((2, 3), '样本待核')]:
            for row, count in zip(self.last['materials'], counts):
                row.update(impressions=count, net=0)
            result = self.review()
            self.assertEqual(result['status'], '主复查')
            self.assertEqual(result['distribution'], reason)
            self.assertIn('不判胜负', result['advice'])

    def test_no_replay(self):
        self.first.update(coverage='registration_only', materials=[])
        self.group['observations'] = [self.first, dict(self.first, at=self.last['at'])]
        self.assertFalse(self.review()['escalate'])
        self.group['observations'][1]['source'] = '演示#3'
        result = self.review()
        self.assertTrue(result['escalate'])
        self.assertEqual(result['status'], '阻断')
        self.assertFalse(result['materials'])
        self.group['read_through'] = '演示#3'
        self.assertFalse(self.review()['escalate'])

    def test_isolate(self):
        good = dict(self.group, id='08')
        for change in [dict(account='乙'), dict(materials=[]), dict(at='2027-01-01T00:00Z'),
                       dict(materials=[dict(self.last['materials'][0], joined_at=None)]),
                       dict(coverage='registration_only'), dict(materials=self.last['materials'][:1])]:
            self.data['experiments'] = [dict(self.group, observations=[self.first, dict(self.last, **change)]), good]
            bad, valid = self.invoke()['experiment_reviews']
            self.assertEqual((bad['status'], valid['status']), ('阻断', '观察'))
            self.assertFalse(bad['signals'])
            self.assertFalse(bad['escalate'])

    def test_insufficient_evidence(self):
        for change in [dict(net=True), dict(impressions=-1), dict(plan='错计划'),
                       dict(experiment_id='Q'), dict(joined_at='2026-12-21T00:00Z')]:
            old = self.last['materials'][0]
            self.last['materials'][0] = dict(old, **change)
            self.assertEqual(self.review()['status'], '阻断')
            self.last['materials'][0] = old
        self.data['as_of'] = '2026-12-26T13:00:01+08:00'
        self.assertEqual(self.review()['status'], '阻断')

    def test_separate_scopes(self):
        self.data['experiments'].extend(dict(self.group, **{key: '乙'})
                                        for key in ('account', 'plan', 'product', 'id'))
        self.assertEqual([r['status'] for r in self.invoke()['experiment_reviews']], ['观察'] * 5)
        self.data['experiments'].append(self.group)
        self.assertEqual(self.review()['status'], '阻断')

    def test_staggered_due_and_read(self):
        for obs in (self.first, self.last):
            obs['materials'][1]['joined_at'] = '2026-12-21T01:21:36Z'
        result = self.review()
        self.assertEqual(result['due'], ['片乙'])
        self.assertTrue(result['escalate'])
        self.group['read_through'] = self.last['source']
        result = self.review()
        self.assertFalse(result['due'])
        self.assertFalse(result['escalate'])

    def test_replay_order(self):
        original = self.review()
        replay = dict(self.first, at=self.last['at'])
        self.group['observations'] = [replay, self.last, self.first]
        self.assertEqual(self.review(), original)

    def test_late_reader(self):
        self.group['observations'] = [
            dict(self.first, coverage='registration_only', materials=[],
                 at=f'2026-12-26T{hour}:00:00+08:00', source=f'记录#{hour}')
            for hour in range(10, 13)]
        self.assertTrue(self.review()['escalate'])
        for hour in range(10, 13):
            self.group['read_through'] = f'记录#{hour}'
            self.assertEqual(self.review()['escalate'], hour == 10)

    def test_window_and_first_seen(self):
        self.first['window'] = '当日'
        self.last['window'] = '近七日'
        result = self.review()
        self.assertEqual(result['status'], '阻断')
        self.assertFalse(result['signals'])
        self.group['observations'] = [self.last]
        result = self.review()
        self.assertEqual(result['signals'][0]['kind'], '首单')
        self.assertIn('样本内首见净单', result['signals'][0]['meaning'])
