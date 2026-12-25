import csv
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


class Discovery(unittest.TestCase):
    def setUp(self):
        home = tempfile.TemporaryDirectory()
        self.addCleanup(home.cleanup)
        self.root = Path(home.name)
        self.state = self.root / 'state'
        self.accounts = [['A', 'A', 'ID123', '可用'], ['B', 'B', 'ID124', '待核']]
        self.plans = [['A', 'ID123', 'ID%d' % n, 'ID100'] for n in range(6)]
        self.write('04', '实验编号,目标账户,商品链接,计划ID', [['OLD', '', '', '']])

    def write(self, key, header, rows):
        with (self.root / (key + ' 表.csv')).open('w', encoding='utf-8-sig') as f:
            csv.writer(f).writerows([header.split(','), *rows])

    def scan(self, code=0):
        self.write('01', '内部编号,M4入口,千川账户ID,状态', self.accounts)
        self.write('02', '内部编号,账户ID,计划ID,商品链接ID', self.plans)
        script = Path(__file__).resolve().parents[1] / 'scripts/discover.py'
        run = subprocess.run([sys.executable, script, '--source', self.root, '--state', self.state],
                             capture_output=True, text=True)
        self.assertEqual(run.returncode, code, run.stderr)
        return json.loads(run.stdout)

    def test_reconcile(self):
        self.assertEqual(self.scan()['plans'], 6)
        self.plans.append(['B', 'ID124', 'ID0', 'ID101'])
        self.write('04', '实验编号,目标账户,商品链接,计划ID', [['OLD', 'B', 'ID101', 'ID0']])
        first = self.scan()
        self.assertEqual(first['plans'], 7)
        self.assertIn('plan:124:0', first['changed'])
        self.assertIn('experiment:OLD', first['changed'])
        again = self.scan()
        self.assertFalse(again['changed'])
        self.assertEqual(first['pending'], again['pending'])
        self.plans.pop()
        self.assertIn('plan:124:0', self.scan(1)['missing'])
        self.assertIn('plan:124:0', self.scan(1)['missing'])

    def test_source_and_binding(self):
        self.scan()
        state = self.state / 'latest.json'
        old = state.read_bytes()
        (self.root / '04 表.csv').unlink()
        self.assertFalse(self.scan(1)['ok'])
        self.assertEqual(old, state.read_bytes())
        self.write('04', '实验编号,目标账户,商品链接,计划ID', [])
        self.plans.append(['B', 'ID123', 'ID21', 'ID105'])
        self.assertEqual(self.scan(1)['plans'], 6)
        self.accounts[1][1] = 'A'
        self.assertEqual(self.scan(1)['plans'], 0)
        self.accounts[1][1] = 'B'
        self.plans.pop()
        self.assertEqual(self.scan()['plans'], 6)

    def test_restored(self):
        self.scan()
        plan = self.plans.pop()
        self.assertEqual(self.scan()['missing'], ['plan:123:5'])
        self.plans.append(plan)
        self.assertEqual(self.scan()['changed'], ['plan:123:5'])
        self.accounts[1][2] = '123'
        self.assertEqual(self.scan(1)['accounts'], 0)
