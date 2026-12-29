import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]


class Live(unittest.TestCase):
    def collect(self, scenario, ok=False):
        with tempfile.TemporaryDirectory() as directory:
            browser = Path(directory) / "browser"
            browser.mkdir()
            (browser / "DevToolsActivePort").write_text("9222\n/devtools/browser/abc")
            proc = subprocess.run([
                "node", "--import", ROOT / "tests/mock-browser.mjs", "--input-type=module", "-",
                "100000000000", "200000000000", "300000000000", *(["--window"] if scenario in ("latePages", "allPending", "retryPages", "retryChanged", "window", "settings", "noGMV", "noNet", "rejected") else [])
            ], cwd=directory, input=(ROOT / "scripts/live.mjs").read_text(),
                env=dict(os.environ, SCENARIO=scenario), text=True, capture_output=True, timeout=10)
        self.assertNotIn("PRIVATE", proc.stdout)
        self.assertNotIn("100000000000", proc.stdout)
        self.assertIn("Target.closeTarget\nend", proc.stderr)
        self.trace = proc.stderr.splitlines()
        data = json.loads(proc.stdout)
        self.assertEqual(data["usable"], ok, data)
        self.assertEqual(proc.returncode, 0 if ok else 1)
        return data

    def test_first_page_recovery(self):
        for case, earliest in (("recover", 60000), ("bare", 60000), ("interrupted", 106000)):
            data = self.collect(case, True)
            self.assertEqual((data["pages"], data["unique"], data["totals"]["曝光"]), (2, 11, 22))
            self.assertEqual(self.trace.count("开抽屉"), 1)
            times = [int(line.split()[1]) for line in self.trace if line.startswith("导航 ")]
            self.assertEqual(len(times), 2)
            self.assertGreaterEqual(times[1], earliest)
            self.assertLess(times[1], 150000)

    def test_bounded_recovery(self):
        for case in ("stuck", "navError", "navSlow"):
            with self.subTest(case=case):
                self.collect(case)
                self.assertEqual(self.trace.count("Page.navigate"), 2)
                self.assertNotIn("开抽屉", self.trace)
                self.assertLessEqual(int(self.trace[-1].split()[-1]), 180000)

    def test_no_replay(self):
        for case in ("notCreated", "zeroTotal", "uncreated", "noData", "noPlans", "filtered", "invalidId",
                     "seen", "partialSeen", "duplicate", "missing", "noTarget", "login", "error",
                     "lateEmpty", "expired", "rollover", "wrongDay", "wrongAccount", "date", "repeat", "zero"):
            with self.subTest(case=case):
                self.collect(case, case == "zero")
                self.assertEqual(self.trace.count("Page.navigate"), 1)
                self.assertEqual(self.trace.count("开抽屉"), int(case in ("date", "repeat", "zero")))

    def test_late_pages(self):
        data = self.collect("latePages", True)
        self.assertEqual((data["pages"], data["unique"], data["pending"]), (50, 498, 0))
        self.assertEqual(data["totals"]["曝光"], 996)
        clicks = [line.split()[1:] for line in self.trace if line.startswith("翻页 ")]
        self.assertEqual([int(page) for page, _ in clicks], list(range(1, 50)))
        for page in (2, 48):
            self.assertGreaterEqual(int(clicks[page - 1][1]), 9000)

    def test_revisit_pending_pages(self):
        data = self.collect("retryPages", True)
        self.assertEqual((data["pages"], data["unique"], data["pending"]), (50, 498, 0))
        self.assertEqual(data["totals"]["曝光"], 996)
        self.assertEqual(self.trace.count("开抽屉"), 1)
        self.assertEqual(self.trace.count("Page.navigate"), 1)
        self.assertNotIn("totals", self.collect("retryChanged"))

    def test_all_pending(self):
        data = self.collect("allPending")
        self.assertEqual((data["pages"], data["unique"], data["pending"]), (50, 500, 500))
        self.assertEqual(data["reason"], "商品归属或审核待核")
        self.assertLessEqual(int(self.trace[-1].split()[-1]), 1000 + 50 * 5000 + 20000)

    def test_complete(self):
        for scenario in ["window", "normal", "slow", "loading", "partial", "legacy"]:
            data = self.collect(scenario, True)
            self.assertEqual(data["plans"], ["200000000000", "999999999999"])
            self.assertEqual((data["pages"], data["unique"], data["total"]), (2, 11, 11))
            self.assertEqual(data["totals"], dict(曝光=22, 点击=22, 消耗分=1155, 支付订单=22, 净单=22))
            self.assertEqual(data["audits"], {"审核通过可优化": 11})

    def test_window_proof(self):
        data = self.collect("settings", True)
        self.assertEqual(data["money"], {"gmv": 1110989, "net_gmv": 8811})
        self.assertEqual(data["settings"], [1500, 1.8])
        self.assertEqual(self.collect("window", True)["settings"], [None, None])
        self.assertEqual(self.collect("rejected", True)["rejected_paid"], 1)
        for case in ("noGMV", "noNet"):
            self.collect(case)

    def test_pending(self):
        for scenario in ["extraVideo", "extraProduct", "duplicate", "missing", "date", "wrong", "changed", "gap", "midnight", "close", "bad", "drift", "repeat"]:
            with self.subTest(scenario=scenario):
                self.assertEqual(self.collect(scenario)["status"], "待核")
        deleted = self.collect("deleted")
        self.assertEqual((deleted["pages"], deleted["pending"]), (2, 11))

        self.assertEqual(deleted["audits"], {})
        for scenario in ["unknown", "removed"]:
            data = self.collect(scenario)
            self.assertEqual((data["pages"], data["unique"], data["pending"]), (2, 11, 1))
            self.assertEqual(data["audits"], {"审核通过可优化": 10})
            self.assertEqual(data["totals"], dict(曝光=22, 点击=22, 消耗分=1155, 支付订单=22, 净单=22))
        self.assertNotIn("totals", self.collect("changed"))
