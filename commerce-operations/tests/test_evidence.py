import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MODULE = """
import os
from datetime import datetime, timedelta, timezone
assert os.environ["PGOPTIONS"] == "-c default_transaction_read_only=on"
SCOPE = "A/P/X"
now = datetime.now(timezone.utc)
row = dict(千川计划ID="P", 审核状态="通过", 曝光=12, 点击=1, 消耗="0.2", 支付订单=0)
row["1小时净订单"] = 0
snapshot = ({"F": row}, {"在计划": 1}, now, None)
roles = {key: dict(state="waiting", at=now.isoformat(), summary="待核", detail={})
         for key in ("operations", "review", "market", "production")}
def _snapshot():
    return snapshot
def evaluate():
    return roles
"""


class Evidence(unittest.TestCase):
    def probe(self, mode, extra="", scope="A/P/X", healthy=False):
        with tempfile.TemporaryDirectory() as home:
            assets = Path(home) / ".local/share/zenithjoy/ecommerce-assets"
            assets.mkdir(parents=True)
            (assets / "ops_health.py").write_text(MODULE + extra)
            env = dict(os.environ, HOME=home, PGOPTIONS="-c default_transaction_read_only=off")
            result = subprocess.run([sys.executable, "-I", "-B", ROOT / "scripts/evidence.py",
                                     mode, "--scope", scope], env=env, cwd=home,
                                    text=True, capture_output=True)
            self.assertEqual(result.returncode, 0 if healthy else 1, result.stderr)
            data = json.loads(result.stdout)
            self.assertIs(data["healthy"], healthy)
            self.assertEqual(data["side_effects"], [])
            self.assertTrue(data["items"])
            for item in data["items"]:
                self.assertEqual(item["side_effects"], [])
                self.assertEqual(bool(item["diff"]), not item["healthy"])
                self.assertTrue(item["summary"])
                self.assertIn("at", item)
                flows = json.loads((ROOT / "flows.json").read_text())
                flow, = [f for f in flows.values() if f["workflow"] == item["workflow"]]
                self.assertIn(item["activity"], [s["key"] for s in flow["steps"]])
            return data["items"]

    def test_hour_independent(self):
        self.probe("hour", "def evaluate(): raise AssertionError()", healthy=True)
        for extra in ['snapshot[1]["在计划"]=2', 'snapshot[1]["在计划"]=True',
                      'snapshot=({"F": row}, {"错误":"未知"}, now, None)',
                      'row["点击"]=0.8', 'row["千川计划ID"]="Q"', 'del row["点击"]', 'row["消耗"]="NaN"',
                      'snapshot[1]["千川计划ID"]="Q"', 'snapshot=({}, snapshot[1], now, 0)',
                      'snapshot=(snapshot[0], snapshot[1], now-timedelta(hours=2), 0)',
                      'snapshot=(snapshot[0], snapshot[1], now.replace(tzinfo=None), 0)',
                      'snapshot=(snapshot[0], snapshot[1], now+timedelta(seconds=60), 0)']:
            with self.subTest(extra=extra):
                self.probe("hour", extra)

    def test_role_isolation(self):
        blocked = 'roles["production"]["state"]="blocked"'
        self.probe("market", blocked, healthy=True)
        self.probe("review", blocked, healthy=True)
        self.assertEqual(len(self.probe("check", blocked)), 4)
        self.probe("check", 'for role in roles.values(): role.update(state="ok")', healthy=True)
        items = self.probe("check", 'roles["review"]["state"]="ok"')
        self.assertEqual([i["role"] for i in items if i["healthy"]], ["review"])
        for extra in ['del roles["review"]', 'roles["review"]["at"]="bad"',
                      'roles["review"]["at"]=now-timedelta(days=2)',
                      'roles["review"]["state"]="done"', 'del roles["review"]["detail"]']:
            self.probe("review", extra)

    def test_scope_and_errors(self):
        for scope in ("A/Q/X", "A/P", " A/P/X", "A//X"):
            self.probe("hour", scope=scope)
        self.probe("market", 'raise RuntimeError("不可回显")')

    def test_activity_contracts(self):
        flows = json.loads((ROOT / "flows.json").read_text())
        rows = [line.split("|")[1:-1] for line in (ROOT / "activities.md").read_text().splitlines()
                if line.startswith("|")][2:]
        expected = {"review": "history window attribution hypothesis",
                    "market": "compass benchmark economics brief",
                    "source": "reverse produce", "mix": "archive"}
        self.assertCountEqual([row[0] for row in rows],
                              [f"{flow}/{key}" for flow, keys in expected.items() for key in keys.split()])
        for route, action, output, stop in rows:
            flow, key = route.split("/")
            step, = [s for s in flows[flow]["steps"] if s["key"] == key]
            self.assertIn(step["output"], output)
            self.assertTrue(action and stop)
