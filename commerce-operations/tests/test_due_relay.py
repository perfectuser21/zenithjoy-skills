import json
import sys
import os
from datetime import datetime, timezone
from unittest.mock import patch

import test_relay

ROW = '【跟进】H1|运营|曝光与退款|私有缺口|反例|报告#1|2025-12-27T06:00:00+08:00|待验证'


class DueRelay(test_relay.Relay):
    def test_due_handoff(self):
        self.invoke(self.start, brief=ROW)
        self.invoke(self.worker())
        self.invoke(self.worker())
        reports = [json.loads((self.batch / (name + '.json')).read_text())
                   for name in ('start', 'scan', 'review', 'inbox')]
        for report in reports:
            self.assertEqual(report['due'][0]['id'], 'H1')
            self.assertEqual(report['due'][0]['review_at'], '2025-12-27T06:00:00+08:00')
        self.assertEqual(reports[1]['due'][0]['scan'], {})
        self.assertEqual(reports[3]['due'][0]['review'], {})
        self.assertEqual(reports[2], reports[3])
        self.assertEqual(len(self.tasks), 2)
        for text in self.models + [json.dumps(reports, ensure_ascii=False)]:
            self.assertNotIn('私有缺口', text)
            self.assertNotIn('报告#1', text)
        self.start[2] = 'slot2'
        self.invoke(self.start, brief=ROW)
        self.assertNotIn('due', json.loads((self.state / 'slot2/start.json').read_text()))

    def test_only_verified_readback(self):
        observed = dict(batches=dict(A3413=dict(counts=dict(views=20, net=3), at='t1'),
                                     B6073=dict(status='待核')))
        folder = self.root / '运营监察/部门经营/千川200登记对账'
        folder.mkdir(parents=True)
        self.data['snapshot'] = str(folder)
        self.config.write_text(json.dumps(self.data))
        data = dict(ok=True, at=datetime.now(timezone.utc).isoformat(), coverage='registration_only',
                    accounts=1, plans=1, records={'test': 1}, pending=[], changed=[], missing=[])
        (folder/'latest.json').write_text(json.dumps(data))
        sys.path.insert(0, str(test_relay.ENTRY.parent))
        self.addCleanup(sys.path.pop, 0)
        with patch.dict(os.environ, HOME=str(self.root)), patch('relay_coverage.observe', return_value=observed):
            self.invoke(self.start, brief=ROW)
            self.invoke(self.worker())
            self.invoke(self.worker())
        item = json.loads((self.batch/'inbox.json').read_text())['due'][0]
        self.assertEqual(item['scan'], {'A3413': {'views': 20}})
        self.assertEqual(item['review'], item['scan'])
        self.assertEqual(item['review_sample_at'], {'A3413': 't1'})
        self.assertEqual(item['status'], '待验证')

    def test_due_without_delivery_must_retry(self):
        self.invoke(self.start, brief=ROW)
        self.start[2] = 'slot2'
        self.invoke(self.start, brief=ROW)
        self.assertEqual(json.loads((self.state/'slot2/start.json').read_text())['due'][0]['id'], 'H1')
