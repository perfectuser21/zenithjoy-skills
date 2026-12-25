import json
import subprocess
import tempfile
import time
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
VERIFY = ROOT.parent / "workflow-verification/scripts/local.mjs"


class Delivery(unittest.TestCase):
    def test_independent_readback(self):
        for flow in json.loads((ROOT / "flows.json").read_text()).values():
            with self.subTest(workflow=flow["workflow"]):
                now = time.time_ns() // 1000000
                scope = dict(id="O1", run_id="B", object_id="A/P/X",
                             phase=flow["workflow"] + "/verification/end", side_effects=[])
                output = {flow["steps"][-2]["output"]: "样本/交件"}
                order = dict(scope, actor="owner", source="orders", ref="orders/1",
                             at=now-2, max_age_ms=60000, via="audit", expected=output, semantic=False)
                delivery = dict(scope, actor="worker", source="files", ref="files/1",
                                at=now-1, output=output)
                readback = dict(scope, actor="observer", source="audit", ref="audit/1",
                                at=now, output=output)
                self.check(order, delivery, readback, readback, "PASS")
                self.check(order, delivery, dict(readback, actor="other"), readback, "UNKNOWN")
                self.check(order, delivery, dict(readback, object_id="A/Q/X"), readback, "FAIL")
                self.check(order, delivery, dict(readback, side_effects=["extra:X"]), readback, "FAIL")

    def check(self, order, delivery, readback, trusted, expected):
        with tempfile.TemporaryDirectory() as directory:
            files = []
            for name, data in zip(("order", "delivery", "readback"), (order, delivery, readback)):
                path = Path(directory) / (name + ".json")
                path.write_text(json.dumps(data))
                files.append(path)
            original = Path(directory) / "original.json"
            original.write_text(json.dumps(trusted))
            files.extend(["--original", original])
            result = subprocess.run(["node", VERIFY, "verify", *files], capture_output=True, text=True)
            self.assertEqual(json.loads(result.stdout)["verdict"], expected, result.stdout)
            self.assertEqual(result.returncode == 0, expected == "PASS")
