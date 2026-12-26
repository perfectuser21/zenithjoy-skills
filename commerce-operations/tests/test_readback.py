import json
import os
import subprocess
import sys
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

from test_evidence import MODULE, ROOT

NOW = datetime.now(timezone.utc)
OLD = (NOW - timedelta(days=4)).isoformat()


class Readback(unittest.TestCase):
    def setUp(self):
        home = tempfile.TemporaryDirectory()
        self.addCleanup(home.cleanup)
        self.root = Path(home.name)
        self.assets = self.root / ".local/share/zenithjoy/ecommerce-assets"
        self.assets.mkdir(parents=True)
        self.records = {"account:123": {"slot": "A"}, "account:124": {"slot": "B"},
                        "plan:123:9": {"product": "5"}, "plan:124:9": {"product": "6"}}
        self.pages = [dict(account=a, slot=s, total=1, complete=True, at=NOW.isoformat(),
                           plans=[dict(plan="9", product=p)])
                      for a, s, p in [("123", "A", "5"), ("124", "B", "6")]]

    def cli(self, *args, code=0):
        result = subprocess.run([sys.executable, "-I", "-B", ROOT / "scripts/readback.py", *args],
                                env=dict(os.environ, HOME=str(self.root)), cwd=self.root,
                                capture_output=True, text=True)
        self.assertEqual(result.returncode, code, result.stderr)
        self.assertNotIn("PRIVATE", result.stdout + result.stderr)
        return json.loads(result.stdout)

    def local(self, mode, extra="", code=0):
        (self.assets / "ops_health.py").write_text(MODULE + """
for role in roles.values():
    role.update(state="ok", summary="PRIVATE")
""" + extra)
        return self.cli(mode, "--scope", "A/P/X", code=code)

    def test_review(self):
        extra = """
row.update(审核状态="拒审", 支付订单=2)
snapshot[0]["PRIVATE"] = dict(row, 审核状态="通过")
snapshot[1]["在计划"] = 2
"""
        data = self.local("review", extra)
        self.assertEqual(data["status"], "已核")
        self.assertEqual(data["totals"], {"曝光": 24, "点击": 2, "消耗": "0.4", "支付订单": 4,
                                          "1小时净订单": 0, "过审": 1, "拒审": 1, "拒审仍出单": 1})
        old = self.local("review", extra + "snapshot=(*snapshot[:2],now-timedelta(hours=2),None)")
        self.assertEqual(old["status"], "待核")
        self.assertTrue(old["historical"])
        self.assertEqual(old["totals"], data["totals"])
        invalid = self.local("review", 'row["曝光"] = -1')
        self.assertNotIn("totals", invalid)
        self.assertFalse(invalid["historical"])
        future = self.local("review", "snapshot=(*snapshot[:2],now+timedelta(hours=2),None)")
        self.assertNotIn("totals", future)
        self.assertFalse(future["historical"])
        self.assertNotIn("totals", self.local("review", 'del row["点击"]'))
        self.assertEqual(self.local("review", 'roles["review"]["state"]="waiting"')["status"], "待核")

    def test_audit_labels(self):
        for label, approved in [("通过可优化", 1), ("审核通过可优化", 1), ("未送审", 0), ("未审核", 0)]:
            with self.subTest(label=label):
                data = self.local("review", f'row["审核状态"] = "{label}"')
                self.assertEqual(data["status"], "已核")
                self.assertEqual(data["totals"]["过审"], approved)
                self.assertEqual(data["totals"]["拒审"], 0)
        self.assertEqual(self.local("review", 'row["审核状态"]="未知"')["status"], "待核")

    def test_market_window_end(self):
        extra = """
class db:
    def sql(query):
        assert "coalesce(j->>'window_end', j->>'date'" in query
        today = now.astimezone(timezone(timedelta(hours=8))).date()
        return f"甲|{today}|3"
"""
        data = self.local("market", extra)
        self.assertEqual(data["status"], "已核")
        self.assertEqual(data["current"][0]["samples"], 3)

    def test_market(self):
        extra = """
class db:
    def sql(query):
        assert "portfolio.market" in query and query.strip().upper().startswith("SELECT")
        return [{"keyword":"甲", "day":now.astimezone(timezone(timedelta(hours=8))).date().isoformat(), "samples":4}]
"""
        self.assertEqual(self.local("market", extra)["current"][0]["samples"], 4)
        data = self.local("market", extra.replace('return [{', f'return [{{"keyword":"乙","day":"{OLD[:10]}","samples":2}},{{'))
        self.assertEqual(data["status"], "待核")
        self.assertEqual(data["historical"][0]["keyword"], "乙")
        self.assertEqual(len(data["current"]), 1)

    def test_errors(self):
        self.assertEqual(self.cli("review", "--scope", "A/P/X")["status"], "待核")
        data = self.local("review", 'def evaluate(): raise OSError("PRIVATE")', 1)
        self.assertIn("读取失败 OSError", data["issues"])
        self.assertEqual(self.local("market", "class db:\n def sql(q): raise RuntimeError('PRIVATE')", 1)["status"], "异常")

    def compare(self, **options):
        latest = dict(ok=True, coverage="registration_only", records=self.records,
                      at=NOW.isoformat(), errors=[], accounts=2, plans=2, missing=[])
        (self.root / "latest.json").write_text(json.dumps(latest | options))
        (self.root / "pages.json").write_text(json.dumps(self.pages))
        return self.cli("coverage", "--latest", "latest.json", "--pages", "pages.json", "--out", "reports")

    def test_accounts(self):
        data = self.compare()
        self.assertEqual(data["status"], "已核")
        report, = (self.root / "reports").glob("*.json")
        self.assertEqual(report.stat().st_mode & 0o777, 0o600)
        self.assertEqual(json.loads(report.read_text()), data)
        self.assertEqual(self.compare(at=OLD)["status"], "待核")
        self.pages[1].update(total=2)
        self.pages[1]["plans"].append(dict(plan="8", product="4"))
        self.assertEqual(self.compare()["new"], ["plan:124:8"])
        self.pages.pop()
        self.assertIn("account:124", str(self.compare()["issues"]))

    def test_partial(self):
        for patch in [dict(total=True), dict(slot="B"), dict(complete=False), dict(at=OLD),
                      dict(plans=[dict(plan="9", product="6")]), dict(plans=[dict(plan="9")]),
                      dict(binding_active=False), dict(error="旧库绑定停用"), dict(account="23")]:
            with self.subTest(patch=patch):
                saved = self.pages[0]
                self.pages[0] = saved | patch
                data = self.compare()
                self.assertEqual(data["status"], "待核")
                if "error" in patch:
                    self.assertIn(patch["error"], str(data["issues"]))
                self.pages[0] = saved

    def test_invalid_and_partial_receipts(self):
        (self.root / "partial.json").write_text(json.dumps(dict(at=NOW.isoformat(), errors=["02/3"])))
        self.assertIn("02/3", str(self.compare()["issues"]))
        (self.root / "pages.json").write_text("PRIVATE")
        self.cli("coverage", "--latest", "latest.json", "--pages", "pages.json", code=1)
        (self.root / "public").mkdir(mode=0o755)
        (self.root / "public").chmod(0o755)
        self.cli("review", "--scope", "A/P/X", "--out", "public", code=1)
        self.assertFalse(list((self.root / "public").iterdir()))
