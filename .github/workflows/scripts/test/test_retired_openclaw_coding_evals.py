import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[4]


class RetiredOpenClawCodingEvals(unittest.TestCase):
    def test_retired_coding_pipeline_has_no_openclaw_eval_files(self):
        root = ROOT / "openclaw/clawd-dev/skills"
        self.assertEqual(sorted(root.glob("coding-*/eval.json")), [])


if __name__ == "__main__":
    unittest.main()
