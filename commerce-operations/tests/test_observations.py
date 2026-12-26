import json
import os
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

ENTRY = Path(__file__).resolve().parents[1] / 'scripts/readback.py'


class Observations(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name).resolve()
        self.root = self.home / '.local/share/zenithjoy/ecommerce-assets/auto1226'
        self.archive = self.root / 'status/A8106'
        self.archive.mkdir(parents=True)
        db = self.home / '重力眼罩盘点1225/台账/只读复盘/素材评估/回溯1226/电商部复盘1226/电商部观察样库1226.sqlite'
        db.parent.mkdir(parents=True)
        self.conn = sqlite3.connect(db)
        self.addCleanup(self.conn.close)
        self.conn.executescript("""
            CREATE TABLE scope(scope,account_id,plan_id,product_link);
            INSERT INTO scope VALUES ('A8106','secretA','secretP','secretX');
            CREATE TABLE media(scope,material_id,filename,joined_at);
            CREATE TABLE observation(scope,material_id,observed_bjt,period,window_start,window_end,
                                     views,net1h_orders,source);
        """)
        now = datetime.now(timezone(timedelta(hours=8))).replace(microsecond=0)
        joined = (now - timedelta(days=6)).strftime('%F %T')
        assets = {i: dict(name=i, joined=joined) for i in ('secret1', 'secret2', 'secret3')}
        self.design = dict(code='A8106', scope=['secretA','secretP','secretX'], assets=assets,
                           pairs=[['a','v','secret1','secret2'], ['b','v','secret1','secret3']])
        dates = [str(now.date()-timedelta(days=6)), str(now.date())]
        for i in assets:
            self.conn.execute("INSERT INTO media VALUES ('A8106',?,?,?)", (i,i,joined))
        for delta in (2, 1, 0):
            at = now - timedelta(minutes=delta)
            if at.date() != now.date():
                continue
            self.ok = dict(code='A8106', scope=self.design['scope'], dates=dates, at=at.isoformat(),
                           counts=dict(views=int(delta==0), net=1))
            (self.archive / at.strftime('%Y%m%d-%H%M%S.json')).write_text(json.dumps(self.ok))
            for i in assets:
                self.conn.execute("INSERT INTO observation VALUES ('A8106',?,?,'计划页近7天',?,?,?,?,?)",
                                  (i,at.strftime('%F %T'),*dates,int(delta==0 and i=='secret1'),
                                   int(i=='secret1'),'secret-source'))

    def report(self):
        self.conn.commit()
        (self.root/'design.json').write_text(json.dumps(dict(designs=dict(A8106=self.design))))
        (self.archive.parent/'A8106.ok.json').write_text(json.dumps(self.ok))
        out = self.home / '运营监察/部门经营/电商只读核验/review'
        out.parent.mkdir(parents=True)
        p = subprocess.run([sys.executable,'-I','-B',ENTRY,'review','--scope','A/P/X','--out',out],
                           env=dict(os.environ, HOME=str(self.home)), capture_output=True, text=True)
        self.assertEqual(p.returncode, 0)
        self.assertNotIn('secret', p.stdout+p.stderr)
        self.assertNotIn(str(self.home), p.stdout+p.stderr)
        data = json.loads(p.stdout)
        self.assertEqual(data['status'], '待核')
        return data['batches']['A8106']

    def test_pairs(self):
        self.design['pairs'].append(self.design['pairs'][0])
        row = self.report()
        self.assertEqual(row['eligible'], 2)
        if ENTRY.with_name('experiments.py').exists():
            self.assertEqual(row['due'], 3)
            self.assertEqual(row['net_changes'], 0)
            self.assertEqual(row['exposure_changes'], int(len(list(self.archive.iterdir())) > 1))
        else:
            self.assertEqual(row['rules'], '规则未就绪')

    def test_keys(self):
        self.ok['scope'] = ['wrong','secretP','secretX']
        self.assertIn('归属不符', self.report()['gaps'])

    def test_window(self):
        self.ok['dates'] = []
        self.assertIn('窗口不符', self.report()['gaps'])

    def test_empty(self):
        self.conn.execute('DELETE FROM observation')
        self.assertEqual(self.report()['gaps']['未见'], 3)

    def test_version_and_join(self):
        self.conn.execute("UPDATE media SET joined_at=NULL WHERE material_id='secret1'")
        self.conn.execute("UPDATE media SET filename='changed' WHERE material_id='secret2'")
        row = self.report()
        self.assertEqual(row['eligible'], 0)
        self.assertEqual(row['gaps']['缺加入时间'], 1)
        self.assertEqual(row['gaps']['换版'], 1)

    def test_stale(self):
        self.ok['at'] = (datetime.fromisoformat(self.ok['at']) + timedelta(minutes=5)).isoformat()
        self.assertIn('过期或未来', self.report()['gaps'])

    def test_no_fallback(self):
        self.conn.execute("UPDATE observation SET window_end='wrong' WHERE views=1")
        row = self.report()
        self.assertEqual(row['eligible'], 0)
        self.assertIn('汇总不符', row['gaps'])

    def test_missing_id(self):
        self.design['pairs'][0][2] = None
        row = self.report()
        self.assertEqual(row['eligible'], 1)
        self.assertEqual(row['gaps']['缺ID'], 1)

    def test_same_second_conflict(self):
        when = datetime.fromisoformat(self.ok['at'])
        other = dict(self.ok, at=when.replace(microsecond=500000).isoformat())
        (self.archive / when.strftime('%Y%m%d-%H%M%S.json')).write_text(json.dumps(other))
        row = self.report()
        self.assertIn('存档冲突', row['gaps'])
        self.assertNotIn('valid', row)
