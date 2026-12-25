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
        self.assertEqual(after["unknown"], ["4102"])
        self.assertIsNone(after["accounts"][1]["counts"])
        self.assertEqual([e["status"] for e in after["experiments"]], ["review", "disabled", "review"])
        for i in (0, 2):
            self.assertEqual(before["accounts"][i], after["accounts"][i])
        self.accounts[1]["mode"] = "active"
        self.scans.append(scan)
        self.assertEqual(self.report(), before)

    def test_invalid_scan(self):
        for patch in (dict(account="4101"), dict(round="A"), dict(total=2),
                      dict(complete=False), dict(at="2026-12-25T09:00:00Z"),
                      dict(at="2026-12-25T11:00:00Z"), dict(ref=None)):
            with self.subTest(patch=patch):
                self.setUp()
                self.scans[1].update(patch)
                result = self.report()
                self.assertEqual(result["unknown"], ["4102"])
                self.assertEqual(result["confirmed"]["plans"], 6)
                self.assertEqual(result["accounts"][1]["work"], [])

    def test_conflicts(self):
        self.accounts[0]["browser"] = self.accounts[1]["browser"]
        self.assertEqual(self.report()["unknown"], ["4101", "4102"])
        self.setUp()
        self.scans.append(self.scans[0])
        self.assertEqual(self.report()["unknown"], ["4101"])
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
        self.assertEqual(row["routable"], 1)
        self.assertEqual([w["next"] for w in row["work"]], ["scan", "route"])
        self.assertEqual(result["experiments"][0]["status"], "conflict")
        self.assertEqual(result["experiments"][1]["status"], "review")

    def test_duplicate_and_numeric_id(self):
        for bad in (dict(plan="9876543210123456789"), dict(plan=123)):
            self.setUp()
            self.scans[0]["plans"][1].update(bad)
            self.assertEqual(self.report()["unknown"], ["4101"])

    def test_reserve_and_empty(self):
        self.accounts.append(dict(account="新户", mode="reserve", catalog=[]))
        self.scans[0].update(plans=[], total=0)
        result = self.report()
        self.assertEqual(result["unknown"], ["新户"])
        self.assertEqual(result["accounts"][0]["counts"]["plans"], 0)
        self.assertEqual(result["accounts"][-1]["status"], "reserve")

    def test_scope_and_missing_sources(self):
        self.scans[0]["plans"][0]["account"] = "4102"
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

    def test_plan_modes_and_recovery(self):
        catalog = self.accounts[0]["catalog"]
        for row in catalog[1:]:
            self.data["experiments"].append(dict(account="4101", plan=row["plan"],
                                                 product=row["product"], id=row["plan"]))
        before = self.report()
        catalog[1]["mode"] = "disabled"
        catalog[2]["mode"] = "reserve"
        after = self.report()
        self.assertEqual(after["confirmed"], before["confirmed"])
        self.assertEqual(after["accounts"][1:], before["accounts"][1:])
        first = after["accounts"][0]
        self.assertEqual(first["observed"], self.scans[0]["plans"])
        self.assertEqual(first["work"], before["accounts"][0]["work"][:1])
        self.assertEqual([e["status"] for e in after["experiments"]],
                         ["review", "review", "review", "disabled", "reserve"])

        extra = dict(catalog[0], plan="第四条")
        self.scans[0]["plans"].append(extra)
        self.scans[0]["total"] += 1
        catalog.append(dict(extra, shop=None))
        self.data["experiments"].append(dict(self.data["experiments"][0], plan="第四条"))
        mixed = self.report()
        self.assertEqual(mixed["confirmed"], dict(accounts=3, items=2, links=6, plans=10))
        self.assertEqual(mixed["routable"], 7)
        self.assertEqual(mixed["accounts"][0]["work"], first["work"])
        self.assertEqual(mixed["experiments"][-1]["status"], "unknown_shop")
        for row in catalog:
            row["mode"] = "active"
        catalog[-1]["shop"] = extra["shop"]
        restored = self.report()
        self.assertEqual(restored["routable"], 10)
        self.assertEqual(len(restored["accounts"][0]["work"]), 4)
        self.assertTrue(all(e["status"] == "review" for e in restored["experiments"]))

    def test_unverified_binding(self):
        row = self.accounts[0]["catalog"][0]
        del row["shop"]
        for patch, reason in (({}, "unknown_shop"), (dict(shop=" "), "unknown_shop"),
                              (dict(shop="错店"), "conflict"), (dict(shop="店4101", mode="typo"), "invalid_mode")):
            with self.subTest(patch=patch):
                row.update(patch)
                report = self.report()
                self.assertEqual(report["experiments"][0]["status"], reason)
                self.assertEqual([w["plan"] for w in report["accounts"][0]["work"]], ["2969", "9831"])
                self.assertEqual(report["experiments"][1]["status"], "review")
