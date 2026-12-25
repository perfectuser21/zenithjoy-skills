import json
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class Portfolio(unittest.TestCase):
    def setUp(self):
        self.data = json.loads((ROOT / "examples/portfolio.json").read_text())
        self.accounts = self.data["accounts"]
        self.scans = self.data["scans"]

    def report(self):
        result = subprocess.run([sys.executable, ROOT / "scripts/portfolio.py"],
                                input=json.dumps(self.data), text=True, capture_output=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        return json.loads(result.stdout)

    def test_three(self):
        report = self.report()
        self.assertEqual(report["confirmed"], dict(accounts=3, items=2, links=6, plans=9))
        self.assertEqual(report["unknown"], [])
        for row in report["accounts"]:
            self.assertEqual(row["counts"], dict(items=2, links=2, plans=3))
            self.assertEqual(len(row["work"]), 3)
            self.assertEqual(row["work"][0]["plan"], "9876543210123456789")
        self.assertEqual(report["side_effects"], [])

    def test_disabled_experiment_and_recovery(self):
        before = self.report()
        self.accounts[1]["mode"] = "disabled"
        scan = self.scans.pop(1)
        after = self.report()
        self.assertEqual(after["unknown"], ["9831"])
        self.assertIsNone(after["accounts"][1]["counts"])
        self.assertEqual([e["status"] for e in after["experiments"]], ["review", "disabled", "review"])
        for i in (0, 2):
            self.assertEqual(before["accounts"][i], after["accounts"][i])
        self.accounts[1]["mode"] = "active"
        self.scans.append(scan)
        self.assertEqual(self.report(), before)

    def test_invalid_scan(self):
        for patch in (dict(account="2969"), dict(round="A"), dict(total=2),
                      dict(complete=False), dict(at="2026-12-25T09:00:00Z"),
                      dict(at="2026-12-25T11:00:00Z"), dict(ref=None)):
            with self.subTest(patch=patch):
                self.setUp()
                self.scans[1].update(patch)
                result = self.report()
                self.assertEqual(result["unknown"], ["9831"])
                self.assertEqual(result["confirmed"]["plans"], 6)
                self.assertEqual(result["accounts"][1]["work"], [])

    def test_conflicts(self):
        self.accounts[0]["browser"] = self.accounts[1]["browser"]
        self.assertEqual(self.report()["unknown"], ["2969", "9831"])
        self.setUp()
        self.scans.append(self.scans[0])
        self.assertEqual(self.report()["unknown"], ["2969"])
        self.setUp()
        self.accounts.append(self.accounts[1])
        self.assertEqual(self.report()["confirmed"]["accounts"], 2)

    def test_diff(self):
        rows = self.scans[0]["plans"]
        rows[0]["product"] = "错品"
        rows[1]["plan"] = "新增"
        result = self.report()
        row = result["accounts"][0]
        self.assertEqual([x["status"] for x in row["changes"]], ["conflict", "new", "missing"])
        self.assertEqual([w["next"] for w in row["work"]], ["scan", "route"])
        self.assertEqual(result["experiments"][0]["status"], "conflict")
        self.assertEqual(result["experiments"][1]["status"], "review")

    def test_duplicate_and_numeric_id(self):
        for bad in (dict(plan="9876543210123456789"), dict(plan=123)):
            self.setUp()
            self.scans[0]["plans"][1].update(bad)
            self.assertEqual(self.report()["unknown"], ["2969"])

    def test_reserve_and_empty(self):
        self.accounts.append(dict(account="新户", mode="reserve", catalog=[]))
        self.scans[0].update(plans=[], total=0)
        result = self.report()
        self.assertEqual(result["unknown"], ["新户"])
        self.assertEqual(result["accounts"][0]["counts"]["plans"], 0)
        self.assertEqual(result["accounts"][-1]["status"], "reserve")

    def test_scope_and_missing_sources(self):
        self.scans[0]["plans"][0]["account"] = "9831"
        self.accounts[1]["catalog"] = None
        self.accounts.append(dict(account=123))
        self.scans.extend([{}, dict(browser="陌生")])
        result = self.report()
        self.assertEqual(result["invalid_accounts"], [3])
        self.assertEqual(result["invalid_scans"], [3])
        self.assertEqual(result["unbound"], ["陌生"])
        self.assertEqual([e["status"] for e in result["experiments"]],
                         ["incomplete", "invalid_catalog", "review"])
        self.scans.clear()
        self.assertIsNone(self.report()["confirmed"]["plans"])

    def test_experiment_identity(self):
        first, second, third = self.data["experiments"]
        second["id"] = first["id"]
        self.data["experiments"].extend([first, dict(third, product="错品"), None])
        self.assertEqual([e["status"] for e in self.report()["experiments"]],
                         ["duplicate", "review", "review", "duplicate", "conflict", "invalid"])
