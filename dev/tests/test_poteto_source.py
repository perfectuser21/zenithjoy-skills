"""Verify the actual shared reader and its fixed upstream source."""
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

READER = Path(__file__).resolve().parents[1] / "scripts/read-poteto-play.sh"
ROOT = ("https://raw.githubusercontent.com/cursor/plugins/"
        "2f87c854fe3e2fcda44ca86b46ede35aad3c46b7/pstack/skills")


class PotetoSourceTest(unittest.TestCase):
    def read(self, *args):
        with tempfile.TemporaryDirectory() as directory:
            curl = Path(directory) / "curl"
            curl.write_text('#!/bin/bash\nprintf "%s\\n" "${@: -1}"\n')
            curl.chmod(0o700)
            return subprocess.run(["bash", str(READER), *args], capture_output=True, text=True,
                                  env={**os.environ, "PATH": directory + os.pathsep + os.environ["PATH"]})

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
