"""Verify the actual shared reader and its fixed upstream source."""
import os
import json
import shutil
from pathlib import Path
import subprocess
import tempfile
import unittest

READER = Path(__file__).resolve().parents[1] / "scripts/read-poteto-play.sh"
LOCK = json.loads((READER.parents[1] / "pstack.lock.json").read_text())
REVISION = LOCK["revision"]
ROOT = ("https://raw.githubusercontent.com/cursor/plugins/"
        f"{REVISION}/pstack/skills")


class PotetoSourceTest(unittest.TestCase):
    def read(self, *args):
        with tempfile.TemporaryDirectory() as directory:
            curl = Path(directory) / "curl"
            curl.write_text('#!/bin/bash\nprintf "%s\\n" "${@: -1}"\n')
            curl.chmod(0o700)
            return subprocess.run(["bash", str(READER), *args], capture_output=True, text=True,
                                  env={**os.environ, "HOME": directory,
                                       "PATH": directory + os.pathsep + os.environ["PATH"]})

    def test_revision_is_read_from_the_installed_release(self):
        result = self.read("--revision")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, REVISION + "\n")

    def test_upgrade_and_resume_use_separate_release_locks(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            dev = base / "dev"
            shutil.copytree(READER.parent.parent, dev)
            def git(*args):
                return subprocess.check_output(["git", "-C", tmp, *args], text=True).strip()

            git("init", "-q")
            git("remote", "add", "origin", "https://github.com/cursor/plugins.git")
            play = base / "pstack/skills/poteto-mode"
            directory = play / "playbooks"
            directory.mkdir(parents=True)
            for name in LOCK["playbooks"]:
                (directory / f"{name}.md").write_text(name)
            for name in ("worker.md", "SKILL.md"):
                (play / name).write_text(name)
            for skill in ("sharpen", "unslop"):
                (play.parent / skill).mkdir()
                (play.parent / skill / "SKILL.md").write_text("abc")
            for name in LOCK["watch_pr"]:
                script = play / "scripts" / name
                script.parent.mkdir(parents=True, exist_ok=True)
                script.write_text(name)
            entry = play / "scripts/watch-pr/watch-pr"
            entry.chmod(0o755)

            def commit():
                git("add", "pstack")
                git("-c", "core.hooksPath=/dev/null", "-c", "user.email=test@example.org", "-c", "user.name=Test",
                    "-c", "commit.gpgsign=false", "commit", "-qm", "fixture")
                git("update-ref", "refs/remotes/origin/main", "HEAD")
                return git("rev-parse", "HEAD")

            def update(revision):
                return subprocess.run(["python3", str(dev / "scripts/update-pstack.py"), tmp, revision],
                                      capture_output=True, text=True)

            revision = commit()
            result = update(revision)
            self.assertEqual(result.returncode, 0, result.stderr)
            lock = dev / "pstack.lock.json"
            expected = lock.read_bytes()
            self.assertEqual(json.loads(expected)["resources"]["pstack/skills/sharpen/SKILL.md"]["size"], 3)
            self.assertEqual(json.loads(expected)["playbooks"]["shipping"],
                             git("hash-object", str(directory / "shipping.md")))
            self.assertEqual(subprocess.check_output(
                ["bash", str(dev / "scripts/read-poteto-play.sh"), "--revision"], text=True).strip(), revision)
            self.assertEqual(self.read("--revision").stdout.strip(), REVISION)
            entry.chmod(0o644)
            self.assertNotEqual(update(commit()).returncode, 0)
            entry.chmod(0o755)
            (directory / "shipping.md").unlink()
            for invalid in ("HEAD", commit()):
                self.assertNotEqual(update(invalid).returncode, 0)
                self.assertEqual(lock.read_bytes(), expected)
            lock.write_text('{"revision":"HEAD"}')
            self.assertNotEqual(subprocess.call(["bash", str(dev / "scripts/read-poteto-play.sh"),
                                                  "--revision"], stderr=subprocess.DEVNULL), 0)

    def test_all_inputs_use_the_same_immutable_revision(self):
        routes = {
            ("--mode",): "/poteto-mode/SKILL.md",
            ("bug-fix",): "/poteto-mode/playbooks/bug-fix.md",
            ("feature",): "/poteto-mode/playbooks/feature.md",
            ("investigation",): "/poteto-mode/playbooks/investigation.md",
            ("prototype",): "/poteto-mode/playbooks/prototype.md",
            ("authoring-a-skill",): "/poteto-mode/playbooks/authoring-a-skill.md",
            ("--skill", "sharpen"): "/sharpen/SKILL.md",
            ("--skill", "figure-it-out"): "/figure-it-out/SKILL.md",
            ("--worker",): "/poteto-mode/worker.md",
            ("--script", "worktree-audit.sh"): "/poteto-mode/scripts/worktree-audit.sh",
            ("--script", "watch-pr/cli.ts"): "/poteto-mode/scripts/watch-pr/cli.ts",
            ("--reference", "bugbot-triage"): "/poteto-mode/references/bugbot-triage.md",
            ("--skill", "principle-prove-it-works"): "/principle-prove-it-works/SKILL.md",
        }
        for args, path in routes.items():
            with self.subTest(args=args):
                result = self.read(*args)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(result.stdout.strip(), ROOT + path)

    def test_offline_reader_uses_exact_blob_instead_of_worktree(self):
        with tempfile.TemporaryDirectory() as directory:
            home = Path(directory)
            cache = home / ".local/share/pstack-upstream-20261108"
            cache.mkdir(parents=True)
            (cache / ".git").mkdir()
            # Model the signed-off local object without keeping an upstream Git pack in this repo.
            target = f"{REVISION}:pstack/skills/poteto-mode/playbooks/bug-fix.md"
            git = home / "git"
            git.write_text(
                '#!/bin/sh\n'
                '[ "$GIT_NO_LAZY_FETCH" = 1 ] && [ "$GIT_ALLOW_PROTOCOL" = file ] && '
                '[ "$GIT_NO_REPLACE_OBJECTS" = 1 ] || exit 1\n'
                f'[ "$1" = -C ] && [ "$2" = "{cache}" ] && '
                f'[ "$3" = cat-file ] && [ "$5" = "{target}" ] || exit 1\n'
                'case "$4" in -t) echo blob;; blob) printf "fixed bytes\\n\\n";; *) exit 1;; esac\n'
            )
            git.chmod(0o700)
            curl = home / "curl"
            curl.write_text("#!/bin/sh\nexit 6\n")
            curl.chmod(0o700)
            env = {**os.environ, "HOME": directory, "PATH": directory + os.pathsep + os.environ["PATH"]}
            result = subprocess.run(["bash", str(READER), "bug-fix"], env=env, capture_output=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(result.stdout, b"fixed bytes\n\n")
            missing = subprocess.run(["bash", str(READER), "nonexistent"], env=env, capture_output=True)
            self.assertEqual(missing.returncode, 3)
            self.assertEqual(missing.stdout, b"")

    def test_paths_and_unused_arguments_are_rejected_before_fetch(self):
        invalid = [
            ("--worker", "ignored"), ("--skill", "../other"), ("--skill",),
            ("--reference", "%2e%2e"), ("--script", "../worker.md"),
            ("--script", "watch-pr/../worktree-audit.sh"), ("--script", "/etc/passwd"), ("bug-fix", "unexpected"), ("--mode", "unexpected"),
        ]
        for args in invalid:
            with self.subTest(args=args):
                result = self.read(*args)
                self.assertEqual(result.returncode, 2)
                self.assertEqual(result.stdout, "")


if __name__ == "__main__":
    unittest.main()
