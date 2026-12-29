import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

TASK = "944d0947-e4a9-48ab-a038-20a1a8007194"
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

    def sync(self, old, new, candidate=None, *, success=True, task=None, observe=False):
        result = subprocess.run(
            [sys.executable, str(ROOT / "distribution/sync_management.py"),
             "--from", old, "--to", new, "--candidate", candidate or new,
             *(["--task-id", task] if task is not None else []), *(["--observe"] if observe else [])],
            cwd=self.repo, env=self.env, capture_output=True, text=True)
        if success:
            self.assertEqual(result.returncode, 0, result.stderr)
            data = json.loads(result.stdout)
            if not observe:
                self.assertEqual(data["current"], new)
            return data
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

    def test_independent_observation_and_same_version_retry(self):
        self.env["CODEX_THREAD_ID"] = "delivery"
        self.git("-c", "user.name=test", "-c", "user.email=test@example.org",
                 "commit", "--allow-empty", "-qm", "same tree")
        merge = self.git("rev-parse", "HEAD")
        self.git("update-ref", "refs/remotes/origin/main", merge)
        args = (self.old, merge, self.new)
        delivery = self.sync(*args, task=TASK)
        target = self.releases / merge
        current = self.releases / "current"
        paths = [current, target, self.creator, *(self.skills / name for name in LINKS)]
        before = [p.lstat().st_mtime_ns for p in paths]
        self.env["CODEX_THREAD_ID"] = "observer"
        observed = self.sync(*args, task=TASK, observe=True)
        self.assertEqual(observed["actor"], "codex:" + hashlib.sha256(b"observer").hexdigest())
        self.assertNotEqual(delivery["actor"], observed["actor"])
        for key in ("id", "run_id", "object_id", "phase", "output"):
            self.assertEqual(delivery[key], observed[key])
        self.assertEqual(observed["id"], TASK)
        self.assertEqual(observed["object_id"], str(current))
        self.assertGreaterEqual(observed["at"], delivery["at"])
        tree = self.git("rev-parse", "HEAD^{tree}")
        entries = {name: str(target / name / "SKILL.md") for name in LINKS}
        entries["zj-skill-creator"] = str(target / "skill-creator/SKILL.md")
        self.assertEqual(observed["output"], dict(
            pin=dict(old=self.old, merge=merge, candidate=self.new), merge_tree=tree, candidate_tree=tree,
            current_path=str(target), entries=entries, scenes=[f"{i:02d}" for i in range(1, 35)]))
        del self.env["CODEX_THREAD_ID"]
        retry = self.sync(*args, task=TASK)
        self.assertNotIn("actor", retry)
        self.assertEqual(retry["run_id"], observed["run_id"])
        self.assertEqual(retry["previous"], merge)
        self.assertEqual(before, [p.lstat().st_mtime_ns for p in paths])

    def test_observation_never_installs_or_repairs(self):
        self.sync(self.old, self.new, observe=True, success=False)
        self.sync(self.old, self.new, task="invalid", success=False)
        self.sync(self.old, self.new, task=TASK, observe=True, success=False)
        self.assertFalse((self.releases / self.new).exists())
        self.assertFalse((self.releases / "current").is_symlink())
        self.sync(self.old, self.new, task=TASK)
        self.sync(self.old, self.new, self.old, task=TASK, observe=True, success=False)
        link = self.skills / LINKS[0]
        link.unlink()
        link.symlink_to(self.releases / self.old / link.name)
        self.sync(self.old, self.new, task=TASK, observe=True, success=False)
        self.assertEqual(link.resolve(), self.releases / self.old / link.name)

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
        self.sync(self.old, broken, task=TASK, success=False)
        self.check_entries(self.old)


if __name__ == "__main__":
    unittest.main()
