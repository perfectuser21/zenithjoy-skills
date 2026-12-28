import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
LINKS = "activity-authoring workflow-verification workflow-improvement run-verify workflow-authoring".split()


class SyncManagement(unittest.TestCase):
    def git(self, *args):
        return subprocess.check_output(["git", *args], cwd=self.repo, env=self.env, text=True).strip()

    def commit(self):
        self.git("add", ".")
        self.git("-c", "user.name=test", "-c", "user.email=test@example.org", "commit", "-qm", "fixture")
        return self.git("rev-parse", "HEAD")

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        home = Path(tmp.name).resolve()
        self.env = dict(os.environ, HOME=str(home))
        self.repo = home / "repo"
        self.repo.mkdir()
        self.git("init", "-q", "-b", "fixture")
        self.git("remote", "add", "origin", "https://github.com/perfectuser21/zenithjoy-skills.git")
        for name in LINKS + ["skill-creator"]:
            shutil.copytree(ROOT / name, self.repo / name)
        self.old = self.commit()
        self.releases = home / ".local/share/zenithjoy-skills/management-releases"
        base = self.releases / self.old
        shutil.copytree(self.repo, base, ignore=shutil.ignore_patterns(".git"))
        self.skills = home / ".agents/skills"
        self.creator = self.skills / "zj-skill-creator/SKILL.md"
        self.creator.parent.mkdir(parents=True)
        self.creator.write_text(f"读取 [skill-creator]({base}/skill-creator/SKILL.md)")
        for name in LINKS:
            (self.skills / name).symlink_to(base / name)
        (self.repo / "run-verify/SKILL.md").write_text("新版")
        self.new = self.commit()
        self.git("update-ref", "refs/remotes/origin/main", self.new)

    def sync(self, old, new, candidate=None, *, success=True):
        result = subprocess.run(
            [sys.executable, str(ROOT / "distribution/sync_management.py"),
             "--from", old, "--to", new, "--candidate", candidate or new],
            cwd=self.repo, env=self.env, capture_output=True, text=True)
        if success:
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(json.loads(result.stdout)["current"], new)
        else:
            self.assertEqual(result.returncode, 1, result.stderr)

    def check_entries(self, sha):
        for name in LINKS:
            self.assertEqual((self.skills / name).resolve(strict=True), self.releases / sha / name)
        source = self.creator.read_text().split("](")[1].rstrip(")")
        self.assertEqual(Path(source).resolve(strict=True), self.releases / sha / "skill-creator/SKILL.md")

    def test_update_retry_and_rollback(self):
        self.sync(self.old, self.new)
        self.check_entries(self.new)
        self.assertEqual((self.skills / "run-verify/SKILL.md").read_text(), "新版")
        self.sync(self.old, self.new)
        self.sync(self.new, self.old)
        self.check_entries(self.old)

    def test_refuse_wrong_version_candidate_or_unmerged_target(self):
        self.sync("a" * 40, self.new, success=False)
        self.sync(self.old, self.new, self.old, success=False)
        self.git("update-ref", "refs/remotes/origin/main", self.old)
        self.sync(self.old, self.new, success=False)
        self.check_entries(self.old)

    def test_refuse_local_edit(self):
        (self.skills / "workflow-authoring/scripts/factory.mjs").write_text("本地改动")
        self.sync(self.old, self.new, success=False)
        self.check_entries(self.old)

    def test_failed_readback_restores_all_entries(self):
        (self.repo / "workflow-authoring/scripts/factory.mjs").write_text("console.log('[{\"scene\":\"01\"}]')")
        broken = self.commit()
        self.git("update-ref", "refs/remotes/origin/main", broken)
        self.sync(self.old, broken, success=False)
        self.check_entries(self.old)


if __name__ == "__main__":
    unittest.main()
