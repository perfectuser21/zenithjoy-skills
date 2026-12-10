"""Verify the actual shared reader and its fixed upstream source."""
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

READER = Path(__file__).resolve().parents[1] / "scripts/read-poteto-play.sh"
REVISION = "2f87c854fe3e2fcda44ca86b46ede35aad3c46b7"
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
