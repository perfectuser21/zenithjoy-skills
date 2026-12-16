import hashlib
import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[4]


class RetiredOpenClawCodingEvals(unittest.TestCase):
    def test_runtime_archived_without_losing_skills_or_support_files(self):
        self.assertFalse((ROOT / "openclaw").exists())
        self.assertFalse((ROOT / "openclaw").is_symlink())
        archive = ROOT / "_archive/2026-12-16"
        entries = json.loads((archive / "manifest.json").read_text())["entries"]
        self.assertEqual(len(entries), 278)
        names = {item["original_path"] for item in entries}
        self.assertEqual(len(names), len(entries))
        self.assertEqual(sum(path.endswith("/SKILL.md") for path in names), 56)
        self.assertEqual(names, {p.relative_to(archive).as_posix()
                                 for p in (archive / "openclaw").rglob("*") if p.is_file()})
        for item in entries:
            path = archive / item["original_path"]
            self.assertEqual(path, ROOT / item["archive_path"])
            self.assertEqual(path.resolve(), path)
            self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(), item["sha256"])

    def test_retired_coding_pipeline_has_no_openclaw_eval_files(self):
        root = ROOT / "openclaw/clawd-dev/skills"
        self.assertEqual(sorted(root.glob("coding-*/eval.json")), [])


if __name__ == "__main__":
    unittest.main()
