import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
BASE = Path("business-skills/zenithjoy/services/phone-adb-controller")
TESTS = ".github/workflows/scripts/test/"
CLI = "distribution/release_method.py"


class ReleasedReceiptTest(unittest.TestCase):
    def test_102_terminal_projection(self):
        skill = ROOT / BASE / 'skills/douyin-leadgen-102/SKILL.md'
        code = re.search(r'^\x60{3}python workflow-receipt\n(.*?)^\x60{3}', skill.read_text(), re.M | re.S)
        self.assertIsNotNone(code, "102 缺少可执行的终态组装方法")
        keys = ['preflight', 'dedup', 'qualification', 'collection', 'cleanup']
        with tempfile.TemporaryDirectory() as home:
            root = Path(home)
            (root / 'evidence').mkdir()
            files = {k: f'evidence/{k}-delivery.json' for k in keys}
            request = dict(task_id='8619766c-e14e-495c-b2a7-c0f0e71fa213',
                           run_id='405911e1-f9bb-47fb-a277-8cfa8fafc3d1',
                           status='completed', summary='核对完成',
                           evidence=[{'ref': name} for name in files.values()])
            def assemble():
                return subprocess.run([sys.executable, '-I', '-c', code[1]], cwd=root,
                                      input=json.dumps(dict(request, files=files)),
                                      capture_output=True, text=True, timeout=5)
            for k, name in files.items():
                (root / name).write_text(json.dumps(dict(outputs={'Run': k},
                                                          evidence={'Run': {'id': [name]}})))
            ok = assemble()
            self.assertEqual(ok.returncode, 0, ok.stderr)
            self.assertEqual(json.loads(ok.stdout), dict(request, deliveries=[
                {'activity_key': k, 'outputs': {'Run': k}} for k in keys]))
            (root / files['cleanup']).write_text('{"outputs":{"Run":"ok"},"evidence":{}}')
            self.assertNotEqual(assemble().returncode, 0)
            del files['cleanup']
            self.assertNotEqual(assemble().returncode, 0)


class ReleaseTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name) / "source"
        self.root.mkdir()
        self.git("init", "-q")
        self.git("config", "core.hooksPath", "/dev/null")
        objects = subprocess.check_output(
            ["git", "-C", ROOT, "rev-parse", "--path-format=absolute", "--git-path", "objects"], text=True)
        (self.root / ".git/objects/info/alternates").write_text(objects)
        self.base = subprocess.check_output(["git", "-C", ROOT, "rev-parse", "HEAD"], text=True).strip()
        self.git("checkout", "-q", "--detach", self.base)

    def git(self, *args):
        return subprocess.check_output(["git", *args], cwd=self.root, text=True).strip()

    def cli(self, *args, reject=False):
        before = self.git("diff", "--binary", "HEAD")
        run = subprocess.run([sys.executable, CLI, *args], cwd=self.root, capture_output=True, text=True)
        if reject or "--apply" not in args:
            self.assertEqual(self.git("diff", "--binary", "HEAD"), before)
        if reject:
            self.assertNotEqual(run.returncode, 0)
            self.assertNotIn("Traceback", run.stderr)
            return
        self.assertEqual(run.returncode, 0, run.stderr)
        return json.loads(run.stdout)

    def edit(self, suffix):
        method = BASE / f"skills/douyin-leadgen-activity-{suffix}/SKILL.md"
        path = self.root / method
        path.write_text(path.read_text().replace("\n---\n", "\n---\n\n核对本轮证据。\n", 1))
        return method

    def generate(self, suffix, entries, wrappers):
        method = self.edit(suffix)
        plan = self.cli(method)
        workflows = {BASE / f"skills/douyin-leadgen-{name}" for name in entries}
        self.assertEqual({Path(c["workflow"]).parent for c in plan["consumers"]}, workflows)
        skills = {method} | {w / "SKILL.md" for w in workflows}
        skills.update(BASE / f"commander/skills/wf-douyin_{key}/SKILL.md" for key in wrappers)
        expected = skills | {w / "references/activity-methods.json" for w in workflows}
        expected.add(Path("distribution/catalog.json"))
        self.assertEqual(set(map(Path, plan["changes"])), expected)
        args = method, "--apply", plan["digest"], "--method-only"
        self.cli(*args)
        self.assertEqual(set(map(Path, self.git("diff", "--name-only").splitlines())), expected)
        for path in skills:
            before = self.git("show", f"HEAD:{path}")
            prefix, patch = re.search(r"(?m)^ *version: (\d+\.\d+\.)(\d+)$", before).groups()
            self.assertRegex((self.root / path).read_text(), rf"(?m)^ *version: {re.escape(prefix)}{int(patch)+1}$")
        diff = self.git("diff")
        self.assertEqual(self.cli(*args)["changes"], [])
        self.assertEqual(self.git("diff"), diff)
        self.git("-c", "user.name=Fixture", "-c", "user.email=test@example.org", "commit", "-qam", suffix)
        self.assertEqual(self.cli(method)["changes"], [])

    def test_release_and_install(self):
        (self.root / "unrelated").write_text("保留")
        self.generate("102-preflight", ["101", "102"], ["video_discovery", "video_processing"])
        self.generate("104-cleanup", ["104", "104-readonly"], ["lead_outreach"])
        self.generate("104-send-dm", ["104"], ["lead_outreach"])
        self.generate("105-review", ["105"], [])
        self.assertEqual((self.root / "unrelated").read_text(), "保留")
        for test in ("distribution/test_skills_source.py", TESTS + "test_registered_activity_methods.py",
                     TESTS + "test_inbox_distribution.py"):
            subprocess.run([sys.executable, test], cwd=self.root, env=dict(os.environ, METHOD_BASE=self.base),
                           check=True)
        workspace = self.root.parent
        lock = dict(version=1, repository="perfectuser21/zenithjoy-skills",
                    revision=self.git("rev-parse", "HEAD"), profile="zenithjoy")
        (workspace / ".skills-source.json").write_text(json.dumps(lock))
        for command in ("install", "verify"):
            subprocess.run([sys.executable, "distribution/skills_source.py", command, "--workspace", workspace],
                           cwd=self.root, check=True)

    def test_second_method_invalidates_shared_preview(self):
        method = self.edit("102-preflight")
        args = "--apply", self.cli(method)["digest"], "--method-only"
        other = self.edit("102-cleanup")
        self.cli(method, *args, reject=True)
        self.cli(method, reject=True)
        self.git("add", other)
        self.cli(method, *args, reject=True)
        self.assertEqual(self.git("diff", "--cached", "--name-only"), str(other))

    def test_refusals(self):
        method = self.edit("102-cleanup")
        token = self.cli(method)["digest"]
        args = "--apply", token, "--method-only"
        self.cli(method, "--apply", token, reject=True)
        self.cli(method, *args, "--contract-change", reject=True)
        self.cli("../SKILL.md", *args, reject=True)
        self.edit("102-cleanup")
        self.cli(method, *args, reject=True)
        run = subprocess.run([sys.executable, "distribution/test_skills_source.py", "-k", "method_versions"],
                             cwd=self.root, capture_output=True, text=True, env=dict(os.environ, METHOD_BASE=self.base))
        self.assertIn("not greater than", run.stderr)
        args = "--apply", self.cli(method)["digest"], "--method-only"
        target = BASE / "skills/douyin-leadgen-101/SKILL.md"
        (self.root / target).write_text("未提交")
        self.cli(method, *args, reject=True)
        self.git("add", target)
        (self.root / target).write_bytes(subprocess.check_output(["git", "show", f"HEAD:{target}"], cwd=self.root))
        self.cli(method, *args, reject=True)
        self.git("restore", "--staged", target)
        (self.root / target).unlink()
        (self.root / target).symlink_to(self.root / method)
        self.cli(method, *args, reject=True)
        self.git("restore", target)
        path = self.root / method
        original = path.read_text()
        path.write_text(original.replace("max_additional_turns", "other"))
        self.cli(method, reject=True)
        path.write_text(original.replace("activity_version: ", "activity_version: 9"))
        self.cli(method, reject=True)


if __name__ == "__main__":
    unittest.main()
