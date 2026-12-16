import hashlib
import json
import shlex
import subprocess
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[4]


class RetiredOpenClawCodingEvals(unittest.TestCase):
    def test_board_ignores_archive_move_for_last_edit(self):
        script = ROOT / "leadgen-team-tick/scripts/board_v0.sh"
        query = next(line for line in script.read_text().splitlines()
                     if line.startswith("scr_last=$("))
        args = shlex.split(query.removeprefix("scr_last=$(").removesuffix(")"))
        self.assertEqual(args[:4], ["git", "-C", "$REPO", "log"])
        with tempfile.TemporaryDirectory() as repo:
            def git(*cmd):
                return subprocess.check_output(
                    ["git", "-C", repo, "-c", "user.name=test", "-c",
                     "user.email=test@example.invalid", *cmd], text=True).strip()

            git("init", "-q")
            path = Path(repo) / "openclaw/clawd-media/skills/douyin-leadgen-phone/scripts/douyin-phone-adb.zsh"
            self.assertEqual(args[-1], str(path.relative_to(repo)))
            path.parent.mkdir(parents=True)
            path.write_text("original")
            git("add", ".")
            tree = git("write-tree")
            before = git("commit-tree", tree, "-m", "original")
            git("mv", args[-1], "archive")
            after = git("commit-tree", git("write-tree"), "-p", before, "-m", "archive")
            git("update-ref", "refs/remotes/origin/main", after)
            self.assertIn("--format=%ct", args)
            self.assertEqual(git(*(arg.replace("%ct", "%H") for arg in args[3:])), before)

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
