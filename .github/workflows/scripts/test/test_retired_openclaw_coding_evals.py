import hashlib
import json
import os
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


class WorkflowAuthoringTests(unittest.TestCase):
    skill = ROOT / "workflow-authoring/SKILL.md"
    task_id = "12345678-1234-4321-8888-123456789abc"

    def start(self, *args):
        # 走真实命令行解析，在进程内截获所有请求，隔离生产 API。
        script = """
            import { main } from './workflow-authoring/scripts/client.mjs';
            const [id, ...args] = process.argv.slice(1);
            const calls = [];
            globalThis.fetch = async (url, {method, body}) => {
                const path = new URL(url).pathname;
                calls.push([method, path, body && JSON.parse(body)]);
                const row = {id, status:'in_progress',
                    payload:{workflow_authoring:true, source:'openclaw'}};
                return {ok:true, json:async () => path === '/tasks/' + id ? row : {id}};
            };
            const result = await main(args);
            process.stdout.write(JSON.stringify({result, calls}));
        """
        with tempfile.TemporaryDirectory() as directory:
            request = Path(directory) / "request.json"
            request.write_text(json.dumps(dict(request_key="msg:42", operation="create",
                                               goal="创建测试流程", actor="test")))
            output = subprocess.check_output(
                ["node", "--input-type=module", "-e", script, self.task_id,
                 "start", "--request", str(request), *args], cwd=ROOT,
                env={"PATH": os.environ["PATH"], "CECELIA_API_BASE_URL": "http://test.invalid"})
        run = json.loads(output)
        self.assertEqual(run["result"]["task_id"], self.task_id)
        return run["calls"]

    def test_new_task_source_and_identity(self):
        method, path, body = self.start()[0]
        self.assertEqual((method, path), ("POST", "/tasks"))
        self.assertEqual(body["source_id"], "workflow-authoring:msg:42")
        self.assertEqual(body["payload"]["source"], "workflow-authoring")

    def test_resume_legacy_task_without_recreating_or_rewriting(self):
        calls = self.start("--task-id", self.task_id)
        self.assertEqual([(method, path) for method, path, _ in calls], [
            ("GET", f"/tasks/{self.task_id}"),
            ("POST", f"/tasks/{self.task_id}/claim"),
            ("POST", f"/workflow-authoring/runs/{self.task_id}/init"),
        ])

    def test_local_instructions(self):
        guide = self.skill.read_text().lower()
        for retired in ("gateway_exec", "openclaw", "网关"):
            self.assertFalse(retired in guide, retired)
        self.assertIn("payload.source", guide)
        self.assertIn("start --request", guide)

    def test_distributed_guide_digest(self):
        catalog = json.loads((ROOT / "distribution/catalog.json").read_text())
        files = catalog["profiles"]["cecelia"]["files"]
        self.assertEqual([item["sha256"] for item in files
                          if item["source"] == "workflow-authoring/SKILL.md"],
                         [hashlib.sha256(self.skill.read_bytes()).hexdigest()])


if __name__ == "__main__":
    unittest.main()
