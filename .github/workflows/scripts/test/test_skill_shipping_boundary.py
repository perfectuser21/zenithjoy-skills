#!/usr/bin/env python3
"""The skills lint workflow reports validation and leaves changes to the shipping owner."""

import re
import unittest
from pathlib import Path

WORKFLOW = Path(__file__).resolve().parents[2] / "lint-skills.yml"


class SkillShippingBoundaryTest(unittest.TestCase):
    def test_pr_lint_keeps_its_required_check_without_merge_actions(self):
        workflow = WORKFLOW.read_text()
        jobs = workflow.split("\njobs:\n", 1)[1]
        job_names = re.findall(r"^  ([\w-]+):", jobs, flags=re.MULTILINE)
        self.assertIn("lint-skills", job_names)
        self.assertNotIn("auto-merge", job_names)
        self.assertIn("pull_request:", workflow)
        self.assertNotRegex(workflow, r"\bgh\s+pr\s+merge\b|\benablePullRequestAutoMerge\b")

    def test_workflow_token_cannot_mutate_the_candidate(self):
        workflow = WORKFLOW.read_text()
        self.assertIn("\npermissions:\n  contents: read\n", workflow)
        self.assertNotRegex(workflow, r"(?m)^\s+(?:contents|pull-requests):\s*write\b")


if __name__ == "__main__":
    unittest.main()
