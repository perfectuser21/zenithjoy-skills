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
    def setUp(self):
        skill = ROOT / BASE / 'skills/douyin-leadgen-102/SKILL.md'
        self.assertIn("(references/receipt.md)", skill.read_text())
        skill = skill.parent / 'references/receipt.md'
        code = re.search(r'^\x60{3}python workflow-receipt\n(.*?)^\x60{3}', skill.read_text(), re.M | re.S)
        self.assertIsNotNone(code, "102 缺少可执行的终态组装方法")
        self.code = code[1]
        home = tempfile.TemporaryDirectory()
        self.addCleanup(home.cleanup)
        self.root = Path(home.name) / 'workspace'
        (self.root / 'evidence').mkdir(parents=True)
        (self.root.parent / 'frozen').mkdir()
        self.input = self.root.parent / 'frozen/workflow-run-input.json'
        task = '8619766c-e14e-495c-b2a7-c0f0e71fa213'
        run = '405911e1-f9bb-47fb-a277-8cfa8fafc3d1'
        vid = '1234567890123456789'
        self.frozen = dict(task_id=task, run_id=run, input={'business': {'scope': {'video_ids': [vid]}}})
        self.input.write_text(json.dumps(self.frozen))
        self.comment = dict(id='c1', video_id=vid, harvest_batch=run,
                            recipient_evidence=dict(task_id=task, run_id=run, video_id=vid))
        self.outputs = {
            'preflight': dict(Device=dict(online=True, call_state='idle', lock_holder=task),
                              Account=dict(logged_in=True), Run=dict(run_tag=run, profile='p', serial='s')),
            'dedup': dict(Video=[dict(video_id=vid, harvest_batch=run, author='甲', comment_count=0,
                                      keyword='', judgment_status='pending')]),
            'qualification': dict(Video=[dict(video_id=vid, harvest_batch=run, judgment_status='matched',
                                              judgment_reason='符合', transcript='原文')]),
            'collection': dict(Video=[dict(video_id=vid, judgment_status='matched')], Comment=[self.comment]),
            'cleanup': dict(Device=dict(lock_holder=None), Run=dict(run_tag=run, status='success')),
        }
        self.files = {k: f'evidence/{i}.json' for i, k in enumerate(self.outputs)}
        self.request = dict(task_id=task, run_id=run, status='completed', summary='核对完成',
                            evidence=[{'ref': name} for name in self.files.values()])
        self.evidence = {k: {'run': {'readback': name + '.readback'}} for k, name in self.files.items()}

    def assemble(self):
        originals = {}
        for key, name in self.files.items():
            path = self.root / name
            originals[path] = json.dumps(dict(outputs=self.outputs[key], evidence=self.evidence[key]))
            path.write_text(originals[path])
        result = subprocess.run([sys.executable, '-I', '-c', self.code], cwd=self.root,
                                input=json.dumps(dict(self.request, files=self.files)),
                                capture_output=True, text=True, timeout=5)
        for path, original in originals.items():
            self.assertEqual(path.read_text(), original)
        return result

    def assertRejected(self):
        result = self.assemble()
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(result.stdout, '')

    def assertProjected(self):
        ok = self.assemble()
        self.assertEqual(ok.returncode, 0, ok.stderr)
        self.assertEqual(json.loads(ok.stdout), dict(self.request, deliveries=[
            {'activity_key': k, 'outputs': v} for k, v in self.outputs.items()]))

    def test_102_terminal_projection(self):
        self.outputs['qualification']['Video'][0]['judgment_config'] = dict(run_id='原判断')
        self.outputs['dedup']['Video'][0]['judgment_status'] = 'matched'
        self.assertProjected()
        self.evidence['cleanup'] = {}
        self.assertRejected()
        del self.files['cleanup']
        self.assertRejected()

    def test_102_qualification_handoff(self):
        self.evidence['dedup'] = {'claim': {'readback': 'evidence/renewed-lease.json'}}
        self.evidence['qualification'] = {'run': {'readback': 'evidence/current-review.json'}}
        self.assertProjected()
        for invalid in ({'scope': 'evidence/current-review.json'},
                        {'recovery': {'script_failed': True}}, {'run': {'readback': '  '}}):
            with self.subTest(evidence=invalid):
                self.evidence['qualification'] = invalid
                self.assertRejected()

    def test_102_managed_comment_for_scoring(self):
        import hashlib
        row = self.comment
        self.frozen["resources"] = dict(tenant_id="tenant", company_id="company")
        self.input.write_text(json.dumps(self.frozen))
        row.update(line_key="line", dedup_key="author|user|原文", nickname="author",
                   douyin_id="user", profile_url="https://www.douyin.com/user/example", body="原文")
        identifiers = {k: row[k] for k in ("line_key", "nickname", "douyin_id", "profile_url", "video_id")}
        scope = dict(**identifiers, **self.frozen["resources"], policy_version=7,
                     task_id=self.frozen["task_id"], run=self.frozen["run_id"],
                     comment_body_sha256=hashlib.sha256(row["body"].encode()).hexdigest())
        originals = {name: {"reference": name + ".xml", "sha256": hashlib.sha256(name.encode()).hexdigest()}
                     for name in ("profile", "panel", "reopened", "returned")}
        digest = hashlib.sha256(json.dumps(originals, separators=(",", ":")).encode()).hexdigest()
        row["recipient_evidence"] = dict(version=3, status="observed", scope=scope,
                                         originals=originals, original_sha256=digest)
        self.assertProjected()
        for field in ("body", "nickname", "line_key", "profile_url", "dedup_key", "douyin_id"):
            value = row.pop(field)
            with self.subTest(missing=field):
                self.assertRejected()
            row[field] = value
        for key, value in (("tenant_id", "other"), ("company_id", "other"), ("policy_version", None), ("policy_version", ""),
                           ("nickname", "other"), ("line_key", "other"), ("douyin_id", "other"),
                           ("profile_url", "other"), ("comment_body_sha256", "0" * 64)):
            saved, scope[key] = scope[key], value
            with self.subTest(mismatch=key):
                self.assertRejected()
            scope[key] = saved
        for role in list(originals):
            saved = originals.pop(role)
            with self.subTest(missing_role=role):
                self.assertRejected()
            originals[role] = saved
        row["comment_body"] = "另一条"
        self.assertRejected()
        del row["comment_body"]
        row["recipient_evidence"]["original_sha256"] = "not-a-digest"
        self.assertRejected()
        row["recipient_evidence"].pop("original_sha256")
        self.assertRejected()

    def test_102_swapped_files_even_with_unchanged_names(self):
        for a, b in [('preflight', 'collection'), ('dedup', 'qualification'), ('preflight', 'cleanup')]:
            for data in (self.outputs, self.evidence):
                data[a], data[b] = data[b], data[a]
            with self.subTest(first=a, second=b):
                self.assertRejected()
            for data in (self.outputs, self.evidence):
                data[a], data[b] = data[b], data[a]

    def test_102_same_file(self):
        self.files['qualification'] = self.files['dedup']
        self.assertRejected()

    def sampling(self, limit, target):
        business = self.frozen['input']['business']
        business['comment_limit'] = limit
        business['scope']['collection_scope'] = dict(kind='task_sample', target=target)
        self.input.write_text(json.dumps(self.frozen))

    def test_102_sample_completion_matches_the_frozen_target(self):
        self.sampling(2, 2)
        for count in (0, 1, 2, 3):
            with self.subTest(count=count):
                self.outputs['collection']['Comment'] = [dict(self.comment, id=f'c{i}') for i in range(count)]
                if count == 2:
                    self.assertProjected()
                else:
                    self.assertRejected()

    def test_102_sample_never_rounds_or_coerces_a_target(self):
        for limit, target in ((2,1), (True,1), (1,True), (1,1.0), (1,None), (0,0)):
            with self.subTest(limit=limit, target=target):
                self.sampling(limit,target)
                self.assertRejected()

    def test_102_limit_only_is_not_a_target(self):
        self.frozen['input']['business']['comment_limit'] = 2
        self.input.write_text(json.dumps(self.frozen))
        self.assertProjected()
        self.outputs['collection']['Comment'] = [dict(self.comment, id=f'c{i}') for i in range(3)]
        self.assertRejected()

    def test_102_no_new_comments(self):
        self.outputs['collection']['Comment'] = []
        self.assertProjected()

    def test_102_identity_and_evidence(self):
        for row, field, wrong in [
            (self.request, 'task_id', '别单'),
            (self.request, 'run_id', '别次'),
            (self.outputs['preflight']['Run'], 'run_tag', '别次'),
            (self.outputs['dedup']['Video'][0], 'harvest_batch', '别次'),
            (self.outputs['qualification']['Video'][0], 'video_id', '9876543210987654321'),
            (self.outputs['qualification']['Video'][0], 'judgment_status', 'rejected'),
            (self.outputs['collection']['Video'][0], 'video_id', '9876543210987654321'),
            (self.comment, 'video_id', '9876543210987654321'),
            (self.comment, 'harvest_batch', '别次'),
            (self.comment, 'recipient_evidence', {}),
            (self.comment, 'recipient_evidence', {'scope': {'run': '别次'}}),
            (self.comment['recipient_evidence'], 'task_id', '别单'),
            (self.outputs['collection'], 'Comment', [self.comment, self.comment]),
            (self.evidence['cleanup']['run'], 'readback', '  '),
            (self.outputs, 'cleanup', {}),
        ]:
            value, row[field] = row[field], wrong
            with self.subTest(field=field, wrong=wrong):
                self.assertRejected()
            row[field] = value
        self.frozen['input']['business']['scope']['video_ids'] = ['9876543210987654321']
        self.input.write_text(json.dumps(self.frozen))
        self.assertRejected()

    def test_102_completion_requires_cleanup_and_bound_identity(self):
        status = self.outputs['cleanup']['Run']
        for value in ('failed', 'needs_review', 'completed_with_unresolved', '', None):
            with self.subTest(status=value):
                status['status'] = value
                self.assertRejected()
        identity = self.comment['recipient_evidence']
        self.comment['recipient_evidence'] = {'scope': dict(identity, run=identity['run_id'])}
        del self.comment['recipient_evidence']['scope']['run_id']
        for value in ('success', 'completed', 'done', 'cleanup_completed'):
            status['status'] = value
            self.assertProjected()
        for value in ({'unrelated': 'yes'}, {'task_id': identity['task_id']}, {'video_id': identity['video_id']}):
            with self.subTest(binding=value):
                self.comment['recipient_evidence'] = value
                self.assertRejected()

    def test_102_mixed_batch(self):
        other = '9876543210987654321'
        self.frozen['input']['business']['scope']['video_ids'].append(other)
        self.input.write_text(json.dumps(self.frozen))
        for key in ('dedup', 'qualification'):
            rows = self.outputs[key]['Video']
            rows.append(dict(rows[0], video_id=other))
        self.outputs['qualification']['Video'][1]['judgment_status'] = 'rejected'
        self.assertProjected()
        self.comment['video_id'] = other
        self.assertRejected()

    def test_102_rejected_video(self):
        self.sampling(2, 2)
        self.outputs['qualification']['Video'][0]['judgment_status'] = 'rejected'
        self.outputs['collection']['Video'][0]['judgment_status'] = 'rejected'
        self.outputs['collection']['Comment'] = []
        self.evidence['collection']['run'].update(scope='范围', qualification='判定')
        self.assertProjected()
        self.outputs['collection']['Video'][0]['process_status'] = '评论已采'
        self.assertRejected()

    def test_102_exclusions_require_independent_receipts(self):
        self.sampling(2, 2)
        for key in ('dedup', 'qualification', 'collection'):
            self.outputs[key] = dict(Video=[], Run=dict(metrics=dict(excluded_count=1, eligible_count=0)))
            self.evidence[key]['run'].update(scope='范围', exclusions='原件')
        self.outputs['collection']['Comment'] = []
        self.assertProjected()
        self.outputs['dedup']['Comment'] = [self.comment]
        self.assertRejected()
        del self.outputs['dedup']['Comment']
        self.evidence['qualification'] = self.evidence['dedup']
        self.assertRejected()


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
