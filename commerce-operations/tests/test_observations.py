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
        self.entry = [ENTRY]
        if now.hour in (0, 23):
            now += timedelta(hours=12)
            self.entry = ['-c', '''
import datetime, runpy, sys
class Clock(datetime.datetime):
    @classmethod
    def now(cls, tz=None):
        return super().now(tz) + datetime.timedelta(hours=12)
datetime.datetime = Clock
sys.argv.pop(0)
runpy.run_path(sys.argv[0], run_name='__main__')
''', ENTRY]
        joined = (now - timedelta(days=6)).strftime('%F %T')
        assets = {i: dict(name=i, joined=joined) for i in ('secret1', 'secret2', 'secret3')}
        self.design = dict(code='A8106', scope=['secretA','secretP','secretX'], assets=assets,
                           pairs=[['a','v','secret1','secret2'], ['b','v','secret1','secret3']])
        dates = [str(now.date()-timedelta(days=6)), str(now.date())]
        for i in assets:
            self.conn.execute("INSERT INTO media VALUES ('A8106',?,?,?)", (i,i,joined))
        for delta in (2, 1, 0):
            at = now - timedelta(minutes=delta)
            self.ok = dict(code='A8106', scope=self.design['scope'], dates=dates, at=at.isoformat(),
                           counts=dict(views=int(delta==0), net=1))
            (self.archive / at.strftime('%Y%m%d-%H%M%S.json')).write_text(json.dumps(self.ok))
            for i in assets:
                self.conn.execute("INSERT INTO observation VALUES ('A8106',?,?,'计划页近7天',?,?,?,?,?)",
                                  (i,at.strftime('%F %T'),*dates,int(delta==0 and i=='secret1'),
                                   int(i=='secret1'),'secret-source'))

    def report(self, scope='A/P/X'):
        self.conn.commit()
        (self.root/'design.json').write_text(json.dumps(dict(designs=dict(A8106=self.design))))
        (self.archive.parent/'A8106.ok.json').write_text(json.dumps(self.ok))
        out = self.home / '运营监察/部门经营/电商只读核验/review'
        out.parent.mkdir(parents=True, exist_ok=True)
        p = subprocess.run([sys.executable,'-I','-B',*self.entry,'review','--scope',scope,'--out',out],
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

    def rounds(self):
        samples = sorted(self.archive.iterdir())
        self.assertEqual(len(samples), 3)
        for path in samples:
            self.ok = json.loads(path.read_text())
            yield self.ok['at']

    def test_continuity(self):
        self.conn.execute('UPDATE media SET joined_at=NULL')
        seen = []
        for at in self.rounds():
            c = self.report()['continuity']
            self.assertEqual(c['at'], at)
            self.assertEqual(c['previous_at'], seen[-1] if seen else None)
            self.assertEqual(c['escalate'], len(seen) == 1)
            self.assertEqual(c['escalated'], bool(seen))
            seen.append(at)
            repeat = self.report()['continuity']
            self.assertFalse(repeat['escalate'])
            self.assertTrue(repeat['replay'])
            self.assertEqual(repeat['streak'], len(seen))

    def test_recovery(self):
        self.conn.execute('UPDATE media SET joined_at=NULL')
        for n, at in enumerate(self.rounds()):
            if n == 2:
                self.conn.execute('UPDATE media SET joined_at=?', (self.design['assets']['secret1']['joined'],))
            c = self.report()['continuity']
            self.assertEqual(c['recovered'], n == 2)
        self.assertEqual(c['distribution']['单侧分发'], 2)
        self.assertIn('分发', c['action'])
        self.assertTrue(c['owner'] and c['stop'])
        self.assertFalse(self.report()['continuity']['recovered'])

    def test_version_boundary(self):
        self.conn.execute('UPDATE media SET joined_at=NULL')
        for n, at in enumerate(self.rounds()):
            if n == 1:
                self.design['pairs'][0][1] = 'secret-change'
            if n == 2:
                self.design['assets']['secret1']['joined'] = '2024-01-01 12:00:00'
            self.assertIsNone(self.report()['continuity']['previous_at'])

    def test_private_history(self):
        for n, at in enumerate(self.rounds()):
            c = self.report()['continuity']
            self.assertIsNone(c['previous_at'])
            folder = self.home / '运营监察/部门经营/电商只读核验/review'
            path = next(p for p in folder.iterdir() if not p.is_symlink() and p.stat().st_mode & 0o077 == 0)
            if n == 0:
                path.chmod(0o644)
            else:
                target = self.home / str(n)
                path.rename(target)
                path.symlink_to(target)

    def test_distribution(self):
        for n, at in enumerate(self.rounds()):
            c = self.report()['continuity']
            self.assertEqual(c['distribution']['双零'], 2 if n < 2 else 0)
            self.assertEqual(c['due'], 3)
        self.assertEqual(c['delta']['views'], 1)
        repeat = self.report()
        self.assertEqual(repeat['exposure_changes'], 0)

    def test_missing_metrics(self):
        self.conn.execute("UPDATE observation SET views=NULL WHERE material_id='secret2'")
        for n, at in enumerate(self.rounds()):
            if n == 2:
                self.conn.execute("DELETE FROM observation WHERE material_id='secret2'")
            row = self.report()
            if n < 2:
                self.assertNotIn('views', row)
            else:
                self.assertEqual(row['views'], 1)
            self.assertFalse(row['continuity']['recovered'])
            self.assertNotIn('views', row['continuity']['delta'])

    def test_add_joined_to_both_sources(self):
        joined = self.design['assets']['secret1']['joined']
        self.design['assets']['secret1']['joined'] = None
        self.conn.execute("UPDATE media SET joined_at=NULL WHERE material_id='secret1'")
        for n, at in enumerate(self.rounds()):
            if n == 2:
                self.design['assets']['secret1']['joined'] = joined
                self.conn.execute('UPDATE media SET joined_at=?', (joined,))
            self.assertEqual(self.report()['continuity']['recovered'], n == 2)

    def test_stages(self):
        for hours in (24, 48, 72, 96, 120):
            joined = (datetime.fromisoformat(self.ok['at']) - timedelta(hours=hours)).strftime('%F %T')
            for asset in self.design['assets'].values():
                asset['joined'] = joined
            self.conn.execute('UPDATE media SET joined_at=?', (joined,))
            c = self.report()['continuity']
            self.assertEqual(c['status'], '主复查' if hours == 120 else '观察')
            self.assertIsNone(c['previous_at'])

    def test_both_sides(self):
        self.conn.execute('UPDATE observation SET views=1')
        self.ok['counts']['views'] = 3
        when = datetime.fromisoformat(self.ok['at'])
        (self.archive / when.strftime('%Y%m%d-%H%M%S.json')).write_text(json.dumps(self.ok))
        c = self.report()['continuity']
        self.assertEqual(c['distribution']['样本待核'], 2)
        self.assertIn('样本', c['action'])

    def test_review_scope(self):
        for n, at in enumerate(self.rounds()):
            c = self.report(f'secret{n}/P/X')['continuity']
            self.assertIsNone(c['previous_at'])

    def test_sampling_order(self):
        first, second, last = sorted(self.archive.iterdir())
        for path in (second, first, last):
            self.ok = json.loads(path.read_text())
            c = self.report()['continuity']
        self.assertEqual(c['previous_at'], json.loads(second.read_text())['at'])

    def test_no_recovery_after_replacement(self):
        for n, at in enumerate(self.rounds()):
            if n == 0:
                self.conn.execute('UPDATE media SET joined_at=NULL')
            else:
                self.conn.execute('UPDATE media SET joined_at=?', ('2024-01-01 00:00:00',))
                for asset in self.design['assets'].values():
                    asset['joined'] = '2024-01-01 00:00:00'
            c = self.report()['continuity']
            self.assertFalse(c['recovered'])

    def test_partial_repair(self):
        self.conn.execute('UPDATE media SET joined_at=NULL')
        self.conn.execute("UPDATE observation SET net1h_orders=NULL WHERE material_id='secret2'")
        for n, at in enumerate(self.rounds()):
            if n == 2:
                self.conn.execute('UPDATE media SET joined_at=?', (self.design['assets']['secret1']['joined'],))
            row = self.report()
            self.assertEqual(row['gaps']['缺指标或来源'], 1)
            self.assertEqual(row['continuity']['escalated'], n > 0)
            self.assertEqual(row['continuity']['escalate'], n == 1)
            self.assertFalse(row['continuity']['recovered'])

    def test_partial_distribution(self):
        self.conn.execute("DELETE FROM observation WHERE material_id='secret3'")
        for n, at in enumerate(self.rounds()):
            row = self.report()
            c = row['continuity']
            self.assertEqual(row['views'], int(n == 2))
            self.assertEqual(c['coverage'], '部分')
            self.assertIn('分发', c['action'])
        self.assertEqual(c['delta']['views'], 1)
        self.assertEqual(c['delta']['distribution']['单侧分发'], 1)

    def test_different_coverage(self):
        for n, at in enumerate(self.rounds()):
            self.conn.execute("DELETE FROM observation WHERE material_id=? AND observed_bjt=?",
                              ('secret2' if n == 1 else 'secret3', datetime.fromisoformat(at).strftime('%F %T')))
            c = self.report()['continuity']
            self.assertNotIn('views', c['delta'])
            self.assertNotIn('distribution', c['delta'])

    def test_same_sample_fraction(self):
        self.conn.execute('UPDATE media SET joined_at=NULL')
        at = datetime.fromisoformat(next(self.rounds()))
        (self.archive / at.strftime('%Y%m%d-%H%M%S.json')).unlink()
        self.report()
        self.ok['at'] = at.replace(microsecond=123).isoformat()
        c = self.report()['continuity']
        self.assertTrue(c['replay'])
        self.assertFalse(c['escalate'])

    def test_boolean_total(self):
        self.ok['counts']['net'] = True
        self.assertIn('汇总不符', self.report()['gaps'])

    def test_repair_same_sample(self):
        self.conn.execute('UPDATE media SET joined_at=NULL')
        self.report()
        self.conn.execute('UPDATE media SET joined_at=?', (self.design['assets']['secret1']['joined'],))
        self.assertTrue(self.report()['continuity']['recovered'])
        self.assertFalse(self.report()['continuity']['recovered'])

    def test_archive_limit(self):
        samples = list(sorted(self.archive.iterdir()))
        prefix = samples[0].name[:9]
        extras = [self.archive / f'{prefix}extra{i}.json' for i in range(96)]
        for path in extras:
            path.touch()
        for n, path in enumerate(samples):
            if n == 2:
                for extra in extras:
                    extra.unlink()
            self.ok = json.loads(path.read_text())
            c = self.report()['continuity']
            self.assertEqual(c['escalate'], n == 1)
            self.assertEqual(c['recovered'], n == 2)
