import copy
import json
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PLAN = json.loads((ROOT / "examples/plans.json").read_text())[0]


def run(*plans):
    result = subprocess.run([sys.executable, ROOT / "scripts/route.py"],
                            input=json.dumps(plans), capture_output=True, text=True, check=True)
    return json.loads(result.stdout)


class Routes(unittest.TestCase):
    def test_routes(self):
        for update, expected in [
            ({}, "mix"), ({"stock": 9}, "ops"), ({"remaining": 0}, "无余位"),
            ({"stock": 8}, "不足整组"), ({"sources": False}, "source"),
            ({"research": False, "sources": False}, "market"),
            ({"fresh": False}, "补采"), ({"complete": False}, "补采"),
            ({"exposed": False}, "查分发"), ({"observed": False}, "观察"),
            ({"remaining": None}, "补采"), ({"stock": True}, "补采"),
            ({"pending": -1}, "补采"), ({"group": 0}, "补采"),
            ({"scope": dict(PLAN["scope"], product="Y")}, "补采")
        ]:
            with self.subTest(update=update):
                plan = copy.deepcopy(PLAN)
                plan["snapshot"].update(update)
                self.assertEqual(run(plan)[0]["next"], expected)

    def test_batch(self):
        other = copy.deepcopy(PLAN)
        other["scope"]["plan"] = other["snapshot"]["scope"]["plan"] = "P2"
        other["snapshot"]["exposed"] = False
        results = run(PLAN, other, PLAN)
        self.assertEqual([r["next"] for r in results], ["mix", "查分发", "同批复用"])
        self.assertEqual(results[0]["quantity"], 6)
        self.assertEqual(results[0]["protect"], "拒审有单保护")
        self.assertEqual(results[0]["review"], "未认领")
        self.assertEqual(results, run(PLAN, other, PLAN))
        self.assertEqual(run(PLAN, dict(PLAN, review={}))[0]["next"], "同批冲突")

    def test_receipts(self):
        for state, action in [("done", "复用回执"), ("pending", "查回执"),
                              ("unknown", "查回执"), ("other", "查回执")]:
            receipt = dict(scope=PLAN["scope"], ref="样本/回执", state=state)
            plan = dict(PLAN, receipt=receipt, review={"claimed": True})
            self.assertEqual(run(plan)[0]["next"], action)
            self.assertEqual(run(plan)[0]["review"], "查历史")
            receipt["scope"] = {}
            self.assertEqual(run(plan)[0]["next"], "查回执")

    def test_flows(self):
        flows = json.loads((ROOT / "flows.json").read_text())
        for key, count in dict(scan=6, review=4, market=4, source=4, mix=5, ops=5).items():
            *steps, end = flows[key]["steps"]
            self.assertEqual(len(set(s["key"] for s in steps)), count)
            self.assertEqual(end["key"], "verification")
            self.assertEqual(end["executor"], "workflow-verification")
            for step in steps + [end]:
                for field in ("input", "output", "executor", "evidence", "branch"):
                    self.assertTrue(step[field])
