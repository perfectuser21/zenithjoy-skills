import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]


@unittest.skipUnless(sys.platform == "darwin", "macOS AX")
class Overall(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        folder = tempfile.TemporaryDirectory()
        cls.addClassCleanup(folder.cleanup)
        source = ROOT / "scripts/overall.swift"
        cls.helper = Path(folder.name) / "overall"
        cls.replay = Path(folder.name) / "replay"
        subprocess.run(["swiftc", source, "-o", cls.helper], check=True)
        main = Path(folder.name) / "main.swift"
        main.write_text(source.read_text())
        subprocess.run(["swiftc", "-D", "OFFLINE", main, ROOT / "tests/mock-ax.swift",
                        "-o", cls.replay], check=True)

    def test_reject_before_access(self):
        for args in [[], ["0", "1", "2", "3"], ["123", "1a", "2", "3"], ["1", "2", "3", "4", "5"]]:
            run = subprocess.run([self.helper, *args], capture_output=True, text=True)
            self.assertNotEqual(run.returncode, 0)
            self.assertFalse(json.loads(run.stdout)["usable"])

    successes = ("ok", "mirror", "suffix", "drawer", "mirrorTag", "reuse", "drawerFalse", "transition", "delayed")

    def read(self, scenario):
        run = subprocess.run([self.replay, "321", "123", "456", "789"], capture_output=True,
                             env={"CASE": scenario}, text=True, timeout=15)
        data = json.loads(run.stdout)
        self.assertNotIn("PRIVATE", run.stdout)
        self.assertEqual(run.returncode, 0 if scenario in self.successes else 1)
        self.assertEqual(data["usable"], scenario in self.successes, data)
        return data

    def test_inventory(self):
        for scenario in [*self.successes, "pending"]:
            data = self.read(scenario)
            self.assertEqual((data["pages"], data["unique"]), (50, 500))
            count = 2 if scenario == "pending" else 0
            self.assertEqual(data["pending"], count)
            self.assertEqual(data["audits"], {"审核通过": 500 - count})

    def test_scope(self):
        self.assertEqual(self.read("missing")["pages"], 1)
        for case in ["constantFalse", "stuck", "mirrorBadTag", "twoWeb", "drawerWrongPlan", "mirrorName", "mirrorID", "mirrorTotal", "mirrorDuplicate",
                     "duplicateWindow", "fragment", "account", "date", "path", "host", "stale",
                     "plan", "dates", "total", "product", "repeat", "page", "drift", "name"]:
            with self.subTest(case=case):
                self.assertLess(self.read(case)["pages"], 50)
