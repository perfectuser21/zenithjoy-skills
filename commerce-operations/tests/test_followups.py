import io
import json
import uuid
import os
from unittest.mock import patch

import test_relay


def line(i, status='待验证'):
    return f'【跟进】H{i}|主管|曝光|缺对照|曝光下降|登记#{i}|2025-12-27T06:00:00+08:00|{status}'


FULL = [line(i) for i in range(1, 8)]
PROOF = '|整项|报告#3|全轮曝光提高两成|2025-01-02T12:00:00Z'


class Followups(test_relay.Relay):
    def start_round(self, name, lines):
        self.start[2] = name
        with patch.dict(os.environ, HOME=str(self.root)):
            self.invoke(self.start, brief='姓名：张三\n' + '\n'.join(lines) + '\n【登记复核】A8106 双侧有量几组？')
        return self.state/name/'followups.json'

    def test_chain(self):
        first = self.start_round('z', FULL)
        content = first.read_bytes()
        self.assertEqual(first.stat().st_mode & 0o777, 0o600)
        self.invoke(self.worker())
        self.invoke(self.worker())
        for report in [*self.models, json.dumps(self.tasks, ensure_ascii=False),
                       *(p.read_text() for p in first.parent.glob('*.json')
                         if p.name not in ('plan.json', 'followups.json'))]:
            self.assertNotRegex(report, '缺对照|张三|【跟进】')
        self.assertIn('双侧有量几组', self.models[-1])
        second = self.start_round('a', [line(1, '成立'+PROOF), *FULL[1:5], line(5), line(6)])
        report = json.loads(second.read_text())
        self.assertEqual(len(report['items']), 7)
        self.assertEqual(report['items'][0]['status'], '成立')
        self.assertEqual(len(report['actions']), 6)
        self.assertIn('H2', report['escalate'])
        for key in ['H5', 'H7']:
            self.assertIn(key, str(report['issues']))
        self.start_round('z', [line(1)])
        self.assertEqual(first.read_bytes(), content)
        third = self.start_round('b', [line(1, '证伪'+PROOF.replace('全轮', '仅局部')), *FULL[1:]])
        data = json.loads(third.read_text())
        self.assertEqual(data['items'][0], report['items'][0])
        self.assertEqual(len(data['rounds']), 3)

    def test_due_from_partial_round(self):
        first = self.start_round('first', [line(1)])
        frozen = first.parent / 'plan.json'
        data = json.loads(frozen.read_text())
        data['followup_at'] = '2025-12-27T05:00:00+08:00'
        frozen.write_text(json.dumps(data))
        first.unlink()
        second = self.start_round('second', [line(1).replace('2025', '2099')])
        report = json.loads(second.read_text())
        self.assertEqual([a['id'] for a in report['actions']], ['H1'])
        self.assertEqual(report['actions'][0]['review_at'], '2025-12-27T06:00:00+08:00')
        self.assertTrue(report['issues'])
        self.assertEqual(len(report['incomplete']), 2)
        third = self.start_round('third', [line(1).replace('2025', '2099')])
        self.assertEqual(json.loads(third.read_text())['actions'], [])

    def test_partial(self):
        rows = [line(1, '成立'), line(2, '成立'+PROOF.replace('2025', '2099')),
                line(3, '成立'+PROOF.replace('整项', '子项')), line(4, '成立'+PROOF.replace('全轮曝光提高两成', '暂无证据')),
                line(5).replace('主管', '姓名：张三')]
        report = self.start_round('partial', rows).read_text()
        self.assertNotIn('张三', report)
        data = json.loads(report)
        self.assertEqual([r['status'] for r in data['items']], ['待验证'] * 5)
        self.assertIn('H6', str(data['issues']))

    def test_damage(self):
        path = self.start_round('one', FULL)
        path.write_text('{')
        report = json.loads(self.start_round('two', []).read_text())
        self.assertTrue(report['issues'])
        self.assertEqual(len(report['items']), 7)
        link = self.state/'three'
        link.mkdir(mode=0o700)
        (link/'followups.json').symlink_to(path)
        self.start_round('three', FULL)
        self.invoke(self.worker())
        self.invoke(self.worker())
        self.assertEqual(path.read_text(), '{')

    def test_boundaries(self):
        original = self.start_round('original', FULL)
        self.data['project_id'] = str(uuid.uuid4())
        self.config.write_text(json.dumps(self.data))
        (self.state/'alias').symlink_to(original.parent)
        empty = json.loads(self.start_round('old', ['长简报']).read_text())
        self.assertFalse(empty['items'])
        self.assertTrue(empty['issues'])
        path = self.start_round('later', FULL)
        self.assertFalse(json.loads(path.read_text())['escalate'])
        path.unlink()
        self.start_round('newest', [*FULL, line(8)])
        recovered = json.loads(self.start_round('later', [line(9)]).read_text())
        self.assertEqual(len(recovered['items']), 7)
        self.assertFalse(recovered['escalate'])

    def test_write_failure(self):
        replace = os.replace

        def fail_followups(src, dst):
            if dst.name == 'followups.json':
                raise OSError()
            replace(src, dst)

        with patch('os.replace', fail_followups), patch('sys.stderr', new_callable=io.StringIO) as err:
            self.assertFalse(self.start_round('one', FULL).exists())
            self.invoke(self.worker())
            self.invoke(self.worker())
        self.assertEqual(err.getvalue(), '主管跟进文件未核，请复查私有计划。\n')
        report = json.loads(self.start_round('two', FULL).read_text())
        self.assertEqual(len(report['escalate']), 7)
        self.assertTrue(report['issues'])

    def test_negative_observations(self):
        observations = ['尚无观测', '无可用观测', '无记录', '未采集', '未获取', '未实测', '只验证了点击',
                        '仅一侧有量', '暂无数据', '未有原件', '无可核证据', 'N/A', '子问题通过',
                        '缺乏证据', '尚待采集', '未开展测试', '只统计了首日', '未做观测',
                        '未找到任何证据', '证据为空', '原件未回传', '数据尚缺', '找不到记录', '观测值不存在',
                        '汇报整理完毕', '个人觉得应该成立', '未能确认', '当前无法判断', '未作实测', '资料为空',
                        '待客户确认', '结论正确', '无有效样本', '原件不存在', '未能提供有效记录', '未返回数据',
                        '仅一组曝光提高两成', '局部完成3/5', '0/0']
        rows = [line(i, '成立'+PROOF.replace('全轮曝光提高两成', text))
                for i, text in enumerate(observations, 1)]
        report = json.loads(self.start_round('negative', rows).read_text())
        self.assertEqual([row['status'] for row in report['items']], ['待验证'] * len(rows))
        self.assertEqual(len(report['issues']), len(rows))

    def test_frozen_gap_and_precision(self):
        rows = [s.replace('00+08', '00.123456+08') for s in FULL]
        first = json.loads(self.start_round('first', rows).read_text())
        self.assertEqual(len(first['items']), 7)
        proof = PROOF.replace('00Z', '00.654321Z')
        invalid = line(2, '成立').replace('缺对照', '已补齐').replace('2025', '2099')
        report = json.loads(self.start_round('second', [line(1, '成立'+proof), invalid, *FULL[2:]]).read_text())
        self.assertEqual(report['items'][0]['evidence']['at'], '2025-01-02T12:00:00.654321Z')
        self.assertEqual(first['items'][1], report['items'][1])
        self.assertIn('H2', report['escalate'])

    def test_warning(self):
        with patch('sys.stderr', new_callable=io.StringIO) as err:
            path = self.start_round('again', FULL)
            self.start_round('again', FULL)
            self.assertEqual(err.getvalue(), '')
            path.write_text('{}')
            self.start_round('again', FULL)
            self.assertEqual(err.getvalue(), '主管跟进文件未核，请复查私有计划。\n')
            self.assertEqual(path.read_text(), '{}')

    def test_negative_result_with_evidence(self):
        rows = [line(i, '证伪'+PROOF.replace('全轮曝光提高两成', text))
                for i, text in enumerate(['全量净单2笔未达标', '全量净单从五降至零', '净单数为零',
                                             '全轮有效3/8', '全部由通过转为拒绝', '全轮有量→无量'], 1)]
        report = json.loads(self.start_round('counter', rows + FULL[6:]).read_text())
        self.assertEqual([row['status'] for row in report['items'][:6]], ['证伪'] * 6)

    def test_markdown_breaks(self):
        rows = [row + '  ' for row in FULL[:5]] + [line(6)]
        path = self.start_round('markdown', rows)
        content = path.read_bytes()
        data = json.loads(content)
        self.assertEqual(len(data['items']), 6)
        self.assertFalse(data['issues'])
        self.start_round('markdown', [])
        self.assertEqual(path.read_bytes(), content)

    def test_padded_fields(self):
        proof = PROOF.replace('00Z', '00.654321Z')
        rows = [line(1, '成立'+proof), *FULL[1:6]]
        rows = ['\t  ' + row.replace('00+08', '00.123456+08').replace('】', '】 \t').replace('|', '\t | \t') + '  '
                for row in rows]
        brief = '\r\n'.join(['正文  保留', *rows, '【登记复核】双侧有量几组？'])
        self.invoke(self.start, brief=brief)
        self.assertEqual(json.loads((self.batch/'plan.json').read_text())['brief'], brief)
        report = json.loads((self.batch/'followups.json').read_text())
        self.assertFalse(report['issues'])
        self.assertEqual(len(report['items']), 6)
        self.assertEqual(report['items'][0]['evidence']['at'], '2025-01-02T12:00:00.654321Z')
        self.invoke(self.worker())
        self.invoke(self.worker())
        self.assertIn('双侧有量几组', self.models[-1])
        self.assertNotRegex(str(self.models) + str(self.tasks), '缺对照|【跟进】|654321')

    def test_padded_invalid(self):
        rows = [line(1), line(1).replace('H1', '\tH1 '), line(2).replace('主管', ' \t'),
                line(3).replace('曝光', '曝\n光'), line(4).replace('00+08', '00.123456+28'),
                line(5, '成立'+PROOF.replace('00Z', '00.654321Zx')), line(6, '成立'+PROOF.replace('全轮', '局部')),
                line(7, '待验\r证')]
        path = self.start_round('invalid', [row.replace('|', ' | ') for row in rows])
        frozen = json.loads((path.parent/'plan.json').read_text())['brief']
        self.assertNotRegex(frozen, '123456|654321')
        data = json.loads(path.read_text())
        self.assertEqual([(r['id'], r['status']) for r in data['items']], [('H5', '待验证'), ('H6', '待验证')])
        self.assertIn('H1 重复未核', data['issues'])

    def test_indented_duplicate_and_split_status(self):
        rows = [line(1, '成立'+PROOF), ' \t' + line(1), line(2, '成\v立'+PROOF), *FULL[2:6]]
        report = json.loads(self.start_round('split', rows).read_text())
        self.assertEqual([r['id'] for r in report['items']], ['H3', 'H4', 'H5', 'H6'])
        self.assertIn('H1 重复未核', report['issues'])
        self.assertIn('H2 字段未核', report['issues'])
