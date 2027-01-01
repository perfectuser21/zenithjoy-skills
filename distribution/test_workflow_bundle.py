import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
DISCOVERY = "douyin_video_discovery"
PROCESSING = "douyin_video_processing"
OUTREACH = "douyin_lead_outreach"
INBOX = "douyin_inbox_review"
STEPS = {
    DISCOVERY: ["preflight", "collect_videos", "cleanup"],
    PROCESSING: ["preflight", "dedup", "qualification", "collection", "cleanup"],
    "douyin_comment_scoring": ["scoring", "mark_leads"],
    OUTREACH: ["preflight", "cleanup"],
    INBOX: ["review"],
}


def git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT)


def sha(data):
    return hashlib.sha256(data).hexdigest()


class WorkflowBundle(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.command = ROOT / "distribution/workflow_bundle.py"
        self.revision = git("rev-parse", "HEAD").decode().strip()

    def build(self, key, name, revision=None, reject=False):
        output = self.root / name
        process = subprocess.run(
            [sys.executable, "-I", str(self.command),
             key, revision or self.revision, str(output)],
            cwd=self.root, capture_output=True, text=True, timeout=45)
        if reject:
            self.assertNotEqual(process.returncode, 0)
            self.assertIn("构建失败", process.stderr)
            self.assertNotIn("Traceback", process.stderr)
            return
        self.assertEqual(process.returncode, 0, process.stderr)
        receipt = json.loads((output / "bundle.json").read_bytes())
        self.assertEqual(receipt["status"], "built_not_registered")
        self.assertEqual(receipt["revision"], revision or self.revision)
        self.assertEqual(receipt["repo"], "perfectuser21/zenithjoy-skills")
        expected = receipt.pop("digest")
        encoded = json.dumps(receipt, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
        self.assertEqual(expected, "sha256:" + sha(encoded.encode()))
        [workflow] = receipt["workflows"]
        self.assertEqual(workflow["key"], key)
        base = output / receipt["repo"] / receipt["revision"]
        files = {}
        for component in receipt["components"]:
            if component["kind"] == "repo":
                continue
            path = component["path"]
            self.assertNotIn(path, files)
            files[path] = (base / path).read_bytes()
            self.assertEqual(component["digest"], "sha256:" + sha(files[path]))
            source = receipt["source_origins"][receipt["revision"] + ":" + path]
            if path == workflow["runtime"]["profile_ref"]["path"]:
                self.assertEqual(source["kind"], "derived")
                continue
            self.assertEqual(source["repo"], receipt["repo"])
            self.assertEqual(files[path], git("-C", self.command.parents[1], "show", source["revision"] + ":" + source["path"]))
        self.assertEqual(set(files), {str(p.relative_to(base)) for p in base.rglob("*") if p.is_file()})
        return workflow, files

    def test_workflows_preserve_scope_and_pinned_files(self):
        for key, steps in STEPS.items():
            with self.subTest(key=key):
                workflow, files = self.build(key, key)
                doc = json.loads(files[workflow["runtime"]["profile_ref"]["path"]])
                self.assertEqual(doc["contract"]["workflow"], key)
                self.assertEqual([a["key"] for a in doc["contract"]["activities"]], steps)
                self.assertEqual(list(doc["profile"]["skill_runtime"]["activities"]), steps)
                for path, expected in doc["profile"]["files"].items():
                    self.assertEqual(sha(files[path]), expected)
                checks = workflow["verification"]["instances"]
                expected = [steps] if key != PROCESSING else [steps[:3], steps]
                self.assertEqual([item["scope"] for item in checks], expected)
                self.assertEqual(checks[-1]["key"], "verify_final")
                self.assertEqual(len(workflow["verification_files"]), 4)
                if key == DISCOVERY:
                    agent = doc["profile"]["workflow_agent"]
                    main = files[agent["workflow_skill"]].decode()
                    prefix = agent["workflow_skill"].removesuffix("SKILL.md")
                    for name in ("authorization", "exceptions", "cleanup", "verification"):
                        relative = "references/" + name + ".md"
                        self.assertIn("(" + relative + ")", main)
                        self.assertIn(prefix + relative, agent["support_files"])
                        self.assertEqual(sha(files[prefix + relative]), doc["profile"]["files"][prefix + relative])
                    self.assertIn("distribution/workflows/" + PROCESSING + ".json", files)
                    self.assertIn("shared-capabilities/android.ui-tree/main.py", files)
                    self.assertIn("shared-capabilities/records.dedup/main.py", files)
                if key in (OUTREACH, INBOX):
                    business = workflow["runtime"]["input_schema"]["properties"]["business"]
                    self.assertIn("scope", business["required"])
                    scope = business["properties"]["scope"]
                    for field in ["read_only"] + (["draft_only"] if key == INBOX else []):
                        self.assertIn(field, scope["required"])
                        self.assertIs(scope["properties"][field]["const"], True)
                    if key == OUTREACH:
                        self.assertTrue(workflow["workflow_skill"]["path"].endswith("/douyin-leadgen-104-readonly/SKILL.md"))
                        self.assertFalse(any("send-dm" in path for path in files))

    def test_one_workflow_revision_replay_and_invalid_inputs(self):
        repo = self.root / "sandbox"
        repo.mkdir()

        def run(*args):
            return subprocess.check_output(["git", *args], cwd=repo).decode().strip()

        run("init", "-q")
        objects = git("rev-parse", "--path-format=absolute", "--git-path", "objects").decode().strip()
        (repo / ".git/objects/info/alternates").write_text(objects + "\n")
        run("config", "user.name", "Fixture")
        run("config", "user.email", "test@example.invalid")
        run("checkout", "-q", self.revision, "--", "distribution", "business-skills/zenithjoy")
        run("read-tree", self.revision)

        def snapshot(*paths):
            run("add", "--", *paths)
            return run("commit-tree", run("write-tree"), "-m", "隔离版本")

        self.command = repo / "distribution/workflow_bundle.py"
        old, first = self.build(DISCOVERY, "old")
        _, original = self.build(INBOX, "untouched")
        contract = Path("distribution/workflows/" + DISCOVERY + ".json")
        doc = json.loads((repo / contract).read_bytes())
        doc["implementation"]["foundation_registration"]["goal"] = "隔离候选目标"
        (repo / contract).write_text(json.dumps(doc))
        next_revision = snapshot(contract)
        changed, second = self.build(DISCOVERY, "new", next_revision)
        self.assertEqual(json.loads(second[changed["runtime"]["profile_ref"]["path"]])["contract"]["goal"],
                         "隔离候选目标")
        self.assertNotEqual(old["runtime"]["profile_ref"]["digest"], changed["runtime"]["profile_ref"]["digest"])
        self.assertEqual(self.build(DISCOVERY, "rollback")[1], first)
        self.assertEqual(self.build(INBOX, "still-pinned")[1], original)

        doc["activities"][0]["ref"] = PROCESSING + ".missing"
        (repo / contract).write_text(json.dumps(doc))
        self.build(DISCOVERY, "missing", snapshot(contract), reject=True)
        run("checkout", "-q", self.revision, "--", str(contract))
        verifier = Path("distribution/verification-source.json")
        pin = json.loads((repo / verifier).read_bytes())
        pin["files"]["workflow-verification/scripts/local.mjs"] = "0" * 64
        (repo / verifier).write_text(json.dumps(pin))
        self.build(DISCOVERY, "wrong", snapshot(verifier), reject=True)
        run("checkout", "-q", self.revision, "--", str(verifier))
        source = Path("business-skills/zenithjoy") / old["workflow_skill"]["path"]
        (repo / source).write_text("drift")
        self.build(DISCOVERY, "drift", snapshot(source), reject=True)
        for case in ("missing", "wrong", "drift"):
            self.assertFalse((self.root / case).exists())

    def test_exact_rebuild_and_no_overwrite(self):
        self.build(DISCOVERY, "a")
        self.build(DISCOVERY, "b")
        original = (self.root / "a/bundle.json").read_bytes()
        self.assertEqual(original, (self.root / "b/bundle.json").read_bytes())
        self.build(PROCESSING, "a", reject=True)
        self.assertEqual(original, (self.root / "a/bundle.json").read_bytes())
        self.build("../" + DISCOVERY, "invalid", reject=True)
        self.build(DISCOVERY, "mutable", "HEAD", reject=True)
        self.assertFalse((self.root / "invalid").exists())
        self.assertFalse((self.root / "mutable").exists())


if __name__ == "__main__":
    unittest.main()
