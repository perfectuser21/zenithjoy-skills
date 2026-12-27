"""Behavioral checks for pinned, generated business-repository skill files."""
import base64
import importlib.util
import hashlib
import json
from pathlib import Path
import subprocess
import tempfile
import unittest
import sys
import os


class DistributionTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.workspace = self.root / "workspace"
        self.source = self.root / "source"
        self.workspace.mkdir()
        self.source.mkdir()
        self.payload = b"# Real skill\n"
        (self.source / "example.md").write_bytes(self.payload)
        self.entry = {"path": "skills/example/SKILL.md", "source": "example.md",
                      "sha256": hashlib.sha256(self.payload).hexdigest(), "mode": "100644"}
        self.catalog = {"version": 1, "profiles": {"example": {"files": [self.entry]}}}
        self.write_catalog()
        loader = Path(__file__).with_name("skills_source.py")
        if loader.exists():
            (self.source / "distribution/skills_source.py").write_bytes(loader.read_bytes())
        subprocess.run(["git", "init", "-q", str(self.source)], check=True)
        # Fixture repositories contain data, not project changes or project hooks.
        (self.source / ".git/fixture-hooks").mkdir()
        subprocess.run(["git", "-C", str(self.source), "config", "core.hooksPath",
                        str(self.source / ".git/fixture-hooks")], check=True)
        self.commit_source()
        spec = importlib.util.spec_from_file_location("skills_source", Path(__file__).with_name("skills_source.py"))
        if not spec.origin or not Path(spec.origin).exists():
            self.fail("Pinned skill loader has not been implemented")
        self.module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(self.module)

    def write_catalog(self):
        (self.source / "distribution").mkdir(exist_ok=True)
        (self.source / "distribution/catalog.json").write_text(json.dumps(self.catalog))

    def commit_source(self):
        subprocess.run(["git", "-C", str(self.source), "add", "."], check=True)
        subprocess.run(["git", "-C", str(self.source), "-c", "user.name=Fixture",
                        "-c", "user.email=fixture@example.invalid", "-c", "commit.gpgsign=false",
                        "commit", "-qm", "fixture"], check=True)
        revision = subprocess.check_output(["git", "-C", str(self.source), "rev-parse", "HEAD"], text=True).strip()
        lock = {"version": 1, "repository": "perfectuser21/zenithjoy-skills",
                "revision": revision, "profile": "example",
                "loader_sha256": hashlib.sha256((self.source / "distribution/skills_source.py").read_bytes()).hexdigest()}
        (self.workspace / ".skills-source.json").write_text(json.dumps(lock))

    def run_plan_entry(self, command, supplied):
        return subprocess.run([sys.executable, str(self.source / "distribution/skills_source.py"), command,
                               "--source", str(self.source), "--lock-name", "skillsSource.json"],
                              input=json.dumps(supplied), text=True, capture_output=True, cwd=self.workspace)

    def test_nested_git_cat_reads_exact_committed_lock_for_both_names(self):
        nested = self.workspace / ".claude/skills"
        nested.mkdir(parents=True)
        lock = (self.workspace / ".skills-source.json").read_bytes()
        (nested / "skillsSource.json").write_bytes(lock)
        (nested / ".skills-source.json").write_bytes(lock)
        # A root lock with another profile catches accidental reads from the Git root.
        (self.workspace / ".skills-source.json").write_text('{"profile":"wrong-root"}')
        subprocess.run(["git", "init", "-q", str(self.workspace)], check=True)
        subprocess.run(["git", "-C", str(self.workspace), "add", "."], check=True)
        subprocess.run(["git", "-C", str(self.workspace), "-c", "user.name=Fixture",
                        "-c", "user.email=fixture@example.invalid", "-c", "core.hooksPath=/dev/null",
                        "-c", "commit.gpgsign=false", "commit", "-qm", "fixture lock"], check=True)
        for name in (".skills-source.json", "skillsSource.json"):
            with self.subTest(name=name):
                (nested / name).write_text('{"profile":"wrong-working-tree"}')
                args = [] if name.startswith(".") else ["--lock-name", name]
                result = subprocess.run([sys.executable, str(Path(__file__).with_name("bootstrap.py")), "cat",
                                         "--workspace", str(nested), "--source", str(self.source),
                                         "--ref", "HEAD", "--path", self.entry["path"], *args], capture_output=True)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(result.stdout, self.payload)

    def test_product_plan_uses_a_read_only_snapshot_with_binary_content_and_drift_checks(self):
        lock_path = self.workspace / ".skills-source.json"
        lock = json.loads(lock_path.read_text())
        target = self.entry["path"]
        old = "other/obsolete.md"
        old_hash = hashlib.sha256(b"original obsolete").hexdigest()
        state_bytes = json.dumps({"revision": lock["revision"], "files": {old: old_hash}}).encode()
        snapshot = {"lock": lock, "state_base64": base64.b64encode(state_bytes).decode()}
        untouched = {str(path.relative_to(self.workspace)): path.read_bytes()
                     for path in self.workspace.rglob("*") if path.is_file()}
        manifest = self.run_plan_entry("manifest", snapshot)
        self.assertEqual(manifest.returncode, 0, manifest.stderr)
        manifest = json.loads(manifest.stdout)
        self.assertEqual(manifest["paths"], [target, old])
        self.assertEqual(manifest["state_path"], "skillsSourceState.json")
        response = self.run_plan_entry("plan", {**snapshot, "current": {target: None, old: old_hash}})
        self.assertEqual(response.returncode, 0, response.stderr)
        plan = json.loads(response.stdout)
        write, remove = plan["operations"]
        self.assertEqual(write, {"action": "write", "path": target, "old_sha256": None,
                                "sha256": self.entry["sha256"], "mode": "100644",
                                "content_base64": base64.b64encode(self.payload).decode()})
        self.assertEqual(remove, {"action": "remove", "path": old, "old_sha256": old_hash,
                                 "sha256": None, "mode": None, "content_base64": None})
        state = plan["state"]
        self.assertEqual(state["old_sha256"], hashlib.sha256(state_bytes).hexdigest())
        self.assertEqual(json.loads(base64.b64decode(state["content_base64"])), {
            "revision": lock["revision"], "files": {target: self.entry["sha256"]}})
        for current in ({target: None}, {target: "c" * 64, old: old_hash}, {target: None, old: "c" * 64}):
            result = self.run_plan_entry("plan", {**snapshot, "current": current})
            self.assertNotEqual(result.returncode, 0)
            self.assertEqual(result.stdout, "")
        self.assertEqual({str(path.relative_to(self.workspace)): path.read_bytes()
                          for path in self.workspace.rglob("*") if path.is_file()}, untouched)

    def test_plan_and_legacy_install_share_update_and_obsolete_decisions(self):
        target = self.entry["path"]
        self.module.install(self.workspace, self.source)
        original = self.entry.copy()
        old_state = (self.workspace / ".skills-source-state.json").read_bytes()
        new = "skills/new/script.sh"
        content = b"\x00\xff\x80\n"
        (self.source / "new.bin").write_bytes(content)
        self.catalog["profiles"]["example"]["files"] = [{
            "path": new, "source": "new.bin", "sha256": hashlib.sha256(content).hexdigest(), "mode": "100755"}]
        self.write_catalog()
        self.commit_source()
        lock = json.loads((self.workspace / ".skills-source.json").read_bytes())
        snapshot = {"lock": lock, "state_base64": base64.b64encode(old_state).decode(),
                    "current": {new: None, target: original["sha256"]}}
        result = self.run_plan_entry("plan", snapshot)
        self.assertEqual(result.returncode, 0, result.stderr)
        plan = json.loads(result.stdout)
        self.assertFalse((self.workspace / new).exists())
        self.module.install(self.workspace, self.source)
        for entry in plan["operations"]:
            if entry["action"] == "remove":
                self.assertFalse((self.workspace / entry["path"]).exists())
                continue
            installed = self.workspace / entry["path"]
            self.assertEqual(installed.read_bytes(), base64.b64decode(entry["content_base64"]))
            self.assertTrue(os.access(installed, os.X_OK))
        self.assertEqual((self.workspace / ".skills-source-state.json").read_bytes(),
                         base64.b64decode(plan["state"]["content_base64"]))

    def test_readonly_plan_rejects_unpinned_inputs_and_unsafe_old_state(self):
        lock = json.loads((self.workspace / ".skills-source.json").read_bytes())
        samples = [
            ({**lock, "revision": "c" * 40}, None, "revision"),
            ({**lock, "loader_sha256": "c" * 64}, None, "loader checksum"),
            (lock, "not valid base64", "base64"),
        ]
        for relative in ("../escape", "skillsSource.json", "skillsSourceState.json", "non//canonical"):
            state = {"revision": lock["revision"], "files": {relative: "a" * 64}}
            samples.append((lock, base64.b64encode(json.dumps(state).encode()).decode(), "path"))
        for supplied_lock, state, error in samples:
            with self.subTest(error=error, state=state):
                result = self.run_plan_entry("manifest", {"lock": supplied_lock, "state_base64": state})
                self.assertNotEqual(result.returncode, 0)
                self.assertIn(error.lower(), result.stderr.lower())
                self.assertEqual(result.stdout, "")
        (self.source / "example.md").write_bytes(b"not the pinned source")
        result = self.run_plan_entry("manifest", {"lock": lock, "state_base64": None})
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("source checksum mismatch", result.stderr)

    def test_install_restores_original_path_and_checks_content(self):
        self.assertEqual(self.module.install(self.workspace, self.source), 1)
        restored = self.workspace / self.entry["path"]
        self.assertEqual(restored.read_bytes(), self.payload)
        self.assertEqual(self.module.verify(self.workspace, self.source), 1)
        self.assertEqual(self.module.install(self.workspace, self.source), 1)

    def test_official_child_support_is_pinned_materialized_and_tamper_rejected(self):
        root = Path(__file__).resolve().parents[1]
        self.catalog = json.loads((root / "distribution/catalog.json").read_text())
        entries = self.catalog["profiles"]["zenithjoy"]["files"]
        relative = "services/phone-adb-controller/skills/leadgen-official-child-host.md"
        support = next(e for e in entries if e["path"] == relative)
        for entry in entries:
            target = self.source / entry["source"]
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes((root / entry["source"]).read_bytes())
        self.write_catalog()
        self.commit_source()
        lock = json.loads((self.workspace / ".skills-source.json").read_text())
        lock["profile"] = "zenithjoy"
        (self.workspace / ".skills-source.json").write_text(json.dumps(lock))
        self.module.install(self.workspace, self.source)
        self.assertEqual((self.workspace / relative).read_bytes(), (root / support["source"]).read_bytes())
        self.module.verify(self.workspace, self.source)
        (self.source / support["source"]).write_bytes(b"unapproved actor compatibility")
        with self.assertRaisesRegex(ValueError, "source checksum mismatch"):
            self.module.install(self.workspace, self.source)
        self.assertEqual((self.workspace / relative).read_bytes(), (root / support["source"]).read_bytes())

    def bootstrap_business_profile(self, profile):
        # Exercise the real catalog, bootstrap and pinned loader in a fresh
        # business workspace. The fixture commit pins candidate bytes without
        # requiring the working source repository to be committed first.
        root = Path(__file__).resolve().parents[1]
        self.catalog = json.loads((root / "distribution/catalog.json").read_text())
        entries = self.catalog["profiles"][profile]["files"]
        for entry in entries:
            target = self.source / entry["source"]
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes((root / entry["source"]).read_bytes())
        self.write_catalog()
        self.commit_source()
        lock = json.loads((self.workspace / ".skills-source.json").read_text())
        lock["profile"] = profile
        (self.workspace / ".skills-source.json").write_text(json.dumps(lock))
        subprocess.run(["git", "init", "-q", str(self.workspace)], check=True)
        subprocess.run(["git", "-C", str(self.workspace), "config", "core.hooksPath", "/dev/null"], check=True)
        subprocess.run(["git", "-C", str(self.workspace), "add", ".skills-source.json"], check=True)
        subprocess.run(["git", "-C", str(self.workspace), "-c", "user.name=Fixture", "-c",
                        "user.email=fixture@example.invalid", "-c", "commit.gpgsign=false",
                        "commit", "-qm", "pinned business skill source"], check=True)
        bootstrap = Path(__file__).with_name("bootstrap.py")
        for command in ["install", "verify"]:
            result = subprocess.run([sys.executable, str(bootstrap), command,
                                     "--workspace", str(self.workspace), "--source", str(self.source)],
                                    capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stderr)
        return root, bootstrap

    def test_cecelia_bootstrap_restores_dev_without_reviving_retired_packages(self):
        root, bootstrap = self.bootstrap_business_profile("cecelia")
        self.assertFalse((self.workspace / "packages/engine").exists())
        self.assertFalse((self.workspace / "packages/quality").exists())
        restored = self.workspace / ".claude/skills/dev/SKILL.md"
        self.assertEqual(restored.read_bytes(), (root / "dev/SKILL.md").read_bytes())
        reader = restored.parent / "scripts/read-poteto-play.sh"
        self.assertEqual(reader.read_bytes(), (root / "dev/scripts/read-poteto-play.sh").read_bytes())
        self.assertEqual(subprocess.check_output(["bash", str(reader), "--revision"], text=True).strip(),
                         json.loads((root / "dev/pstack.lock.json").read_text())["revision"])
        self.assertNotIn("coding_workflow", restored.read_text())
        for retired in ("PSTACK_RUNTIME_CLI", "PSTACK_FULL_DELIVERY", "autopilot-full", "autonomous-run"):
            self.assertNotIn(retired, restored.read_text())
        for marker in ("read-poteto-play.sh --mode", "coding_pathway_selection", "pr_only"):
            self.assertIn(marker, restored.read_text())
        self.assertNotIn("packages/engine/", restored.read_text())
        self.assertFalse((restored.parent / "steps").exists())
        release = restored.parent.parent
        handoff_files = (
            "engine-worktree/SKILL.md",
            "engine-ship/SKILL.md",
            "engine-ship/scripts/record-candidate.py",
            "engine-ship/scripts/candidate_retry.py",
            "engine-pr-watchdog/SKILL.md",
            "engine-pr-watchdog/scripts/record-terminal.py",
            "engine-pr-watchdog/scripts/managed_branch.py",
            "engine-pr-watchdog/scripts/heartbeat.py",
            "engine-pr-watchdog/scripts/registered_check_policy.py",
            "engine-pr-watchdog/scripts/registered_action_checks.py",
            "dev/scripts/watch-pr",
        )
        for relative in handoff_files:
            with self.subTest(relative=relative):
                self.assertEqual((release / relative).read_bytes(), (root / relative).read_bytes())
        self.assertTrue(os.access(release / "dev/scripts/watch-pr", os.X_OK))
        read = subprocess.run([sys.executable, str(bootstrap), "cat", "--workspace", str(self.workspace),
                               "--source", str(self.source), "--path", ".claude/skills/dev/SKILL.md"],
                              capture_output=True)
        self.assertEqual(read.returncode, 0, read.stderr)
        self.assertEqual(read.stdout, (root / "dev/SKILL.md").read_bytes())

    def test_independent_coding_bootstrap_keeps_workspace_business_snapshot(self):
        self.bootstrap_business_profile("zenithjoy")
        business = self.workspace
        business_lock = business / ".skills-source.json"
        locked = business_lock.read_bytes()
        release = business / ".claude/skills"
        self.assertFalse((release / "dev/SKILL.md").exists())
        release.mkdir(parents=True, exist_ok=True)
        self.workspace = release
        root, _ = self.bootstrap_business_profile("coding")
        shared = (
            "dev/SKILL.md",
            "dev/scripts/read-poteto-play.sh",
            "dev/pstack.lock.json",
            "engine-ship/SKILL.md",
            "engine-ship/scripts/record-candidate.py",
            "engine-ship/scripts/candidate_retry.py",
            "engine-pr-watchdog/SKILL.md",
            "engine-pr-watchdog/scripts/record-terminal.py",
            "engine-pr-watchdog/scripts/managed_branch.py",
            "engine-pr-watchdog/scripts/heartbeat.py",
            "engine-pr-watchdog/scripts/registered_check_policy.py",
            "engine-pr-watchdog/scripts/registered_action_checks.py",
            "dev/scripts/watch-pr",
        )
        for relative in shared:
            with self.subTest(relative=relative):
                self.assertEqual((release / relative).read_bytes(), (root / relative).read_bytes())
        self.assertTrue(os.access(release / "dev/scripts/watch-pr", os.X_OK))
        self.assertEqual(business_lock.read_bytes(), locked)
        self.assertTrue((business / ".agents/skills/multi-platform-publish/SKILL.md").is_file())
        self.assertFalse((release / "packages/workflows/skills").exists())
        self.assertFalse((release / "engine-worktree").exists())

    def test_readonly_coding_profile_resolves_the_installed_files(self):
        self.bootstrap_business_profile("coding")
        lock = json.loads((self.workspace / ".skills-source.json").read_bytes())
        request = {"lock": lock, "state_base64": None}
        manifest = self.run_plan_entry("manifest", request)
        self.assertEqual(manifest.returncode, 0, manifest.stderr)
        paths = json.loads(manifest.stdout)["paths"]
        installed = json.loads((self.workspace / ".skills-source-state.json").read_bytes())
        self.assertCountEqual(paths, installed["files"].keys())
        self.assertIn("engine-pr-watchdog/scripts/heartbeat.py", paths)
        actual = {path: hashlib.sha256((self.workspace / path).read_bytes()).hexdigest() for path in paths}
        result = self.run_plan_entry("plan", {**request, "current": actual})
        self.assertEqual(result.returncode, 0, result.stderr)
        plan = json.loads(result.stdout)
        for entry in plan["operations"]:
            self.assertEqual(entry["old_sha256"], entry["sha256"])
            self.assertEqual(base64.b64decode(entry["content_base64"]), (self.workspace / entry["path"]).read_bytes())
        self.assertEqual((self.workspace / ".skills-source-state.json").read_bytes(),
                         base64.b64decode(plan["state"]["content_base64"]))
        self.assertFalse((self.workspace / "skillsSourceState.json").exists())

    def test_local_edit_is_never_overwritten(self):
        self.module.install(self.workspace, self.source)
        restored = self.workspace / self.entry["path"]
        restored.write_text("local edit")
        with self.assertRaisesRegex(ValueError, "modified"):
            self.module.install(self.workspace, self.source)
        self.assertEqual(restored.read_text(), "local edit")

    def test_corrupt_source_fails_before_any_output_is_written(self):
        self.catalog["profiles"]["example"]["files"].append(
            {**self.entry, "path": "skills/second/SKILL.md", "sha256": "0" * 64})
        self.write_catalog()
        self.commit_source()
        with self.assertRaisesRegex(ValueError, "checksum"):
            self.module.install(self.workspace, self.source)
        self.assertFalse((self.workspace / self.entry["path"]).exists())

    def test_path_escape_and_symlink_escape_are_rejected(self):
        self.entry["path"] = "../outside.md"
        self.write_catalog()
        self.commit_source()
        with self.assertRaisesRegex(ValueError, "path"):
            self.module.install(self.workspace, self.source)
        self.entry["path"] = "linked/SKILL.md"
        self.write_catalog()
        self.commit_source()
        (self.workspace / "linked").symlink_to(self.root, target_is_directory=True)
        with self.assertRaisesRegex(ValueError, "path"):
            self.module.install(self.workspace, self.source)

    def test_source_must_match_pinned_commit(self):
        lock = json.loads((self.workspace / ".skills-source.json").read_text())
        lock["revision"] = "0" * 40
        (self.workspace / ".skills-source.json").write_text(json.dumps(lock))
        with self.assertRaisesRegex(ValueError, "revision"):
            self.module.install(self.workspace, self.source)

    def test_removed_entrypoints_are_pruned_without_discarding_local_edits(self):
        self.module.install(self.workspace, self.source)
        target = self.workspace / self.entry["path"]
        self.catalog["profiles"]["example"]["files"] = []
        self.write_catalog()
        self.commit_source()
        target.write_text("local edit")
        with self.assertRaisesRegex(ValueError, "modified"):
            self.module.install(self.workspace, self.source)
        self.assertEqual(target.read_text(), "local edit")
        target.write_bytes(self.payload)
        self.assertEqual(self.module.install(self.workspace, self.source), 0)
        self.assertFalse(target.exists())

    def test_bootstrap_checks_loader_before_running_it(self):
        bootstrap = Path(__file__).with_name("bootstrap.py")
        self.assertTrue(bootstrap.exists(), "Business bootstrap has not been implemented")
        command = [sys.executable, str(bootstrap), "install", "--workspace", str(self.workspace),
                   "--source", str(self.source)]
        result = subprocess.run(command, capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual((self.workspace / self.entry["path"]).read_bytes(), self.payload)
        loader = self.source / "distribution/skills_source.py"
        loader.write_text("raise RuntimeError('MUST NOT EXECUTE')")
        result = subprocess.run(command, capture_output=True, text=True)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("loader checksum", result.stderr)
        self.assertNotIn("MUST NOT EXECUTE", result.stderr)

    def test_git_reference_reader_uses_the_reference_lock_not_the_working_copy(self):
        bootstrap = Path(__file__).with_name("bootstrap.py")
        subprocess.run(["git", "init", "-q", str(self.workspace)], check=True)
        (self.workspace / ".git/fixture-hooks").mkdir()
        subprocess.run(["git", "-C", str(self.workspace), "config", "core.hooksPath",
                        str(self.workspace / ".git/fixture-hooks")], check=True)
        subprocess.run(["git", "-C", str(self.workspace), "add", ".skills-source.json"], check=True)
        subprocess.run(["git", "-C", str(self.workspace), "-c", "user.name=Fixture",
                        "-c", "user.email=fixture@example.invalid", "-c", "commit.gpgsign=false",
                        "commit", "-qm", "business lock"], check=True)
        (self.workspace / ".skills-source.json").write_text("broken working copy")
        command = [sys.executable, str(bootstrap), "cat", "--workspace", str(self.workspace),
                   "--source", str(self.source), "--ref", "HEAD", "--path", self.entry["path"]]
        result = subprocess.run(command, capture_output=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, self.payload)

    def test_cached_checkout_preserves_bytes_with_windows_autocrlf_enabled(self):
        cache = self.workspace / ".skills-source"
        subprocess.run(["git", "init", "-q", str(cache)], check=True)
        subprocess.run(["git", "-C", str(cache), "config", "core.autocrlf", "true"], check=True)
        revision = json.loads((self.workspace / ".skills-source.json").read_text())["revision"]
        subprocess.run(["git", "-C", str(cache), "fetch", "-q", str(self.source), revision], check=True)
        command = [sys.executable, str(Path(__file__).with_name("bootstrap.py")), "install",
                   "--workspace", str(self.workspace)]
        result = subprocess.run(command, capture_output=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual((self.workspace / self.entry["path"]).read_bytes(), self.payload)

    def test_shell_loader_restores_an_archive_without_business_git_metadata(self):
        scripts = self.workspace / "scripts"
        scripts.mkdir()
        (scripts / "skills-source.py").write_bytes(Path(__file__).with_name("bootstrap.py").read_bytes())
        env = os.environ.copy()
        env["SKILLS_SOURCE_DIR"] = str(self.source)
        result = subprocess.run(["bash", str(Path(__file__).with_name("ensure.sh")), str(self.workspace)],
                                env=env, capture_output=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertFalse((self.workspace / ".git").exists())
        self.assertEqual((self.workspace / self.entry["path"]).read_bytes(), self.payload)

    def test_ssh_identity_is_written_with_lf_for_windows_openssh(self):
        spec = importlib.util.spec_from_file_location("bootstrap", Path(__file__).with_name("bootstrap.py"))
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        self.assertTrue(hasattr(module, "write_identity"), "SSH identity bytes need explicit newline handling")
        key = "-----BEGIN TEST KEY-----\r\nfixture\r\n-----END TEST KEY-----\r\n"
        path = module.write_identity(self.root, key)
        self.assertEqual(path.read_bytes(), b"-----BEGIN TEST KEY-----\nfixture\n-----END TEST KEY-----\n")


class PhoneDependencyTests(DistributionTests):
    def configure_runtime_dependency(self):
        self.entry["path"] = ".skills-runtime/android-publish/SKILL.md"
        self.write_catalog()
        self.commit_source()

    def test_phone_routes_have_fixed_runtime_documents(self):
        root = Path(__file__).resolve().parents[1]
        profile = json.loads((root / "distribution/catalog.json").read_text())["profiles"]["zenithjoy"]
        routes = json.loads((root / "business-skills/zenithjoy/.agents/skills/multi-platform-publish/references/catalog.json").read_text())
        required = {"android-publish/SKILL.md"}
        for route in routes["routes"]:
            phone = route["channels"].get("phone", {})
            for key in ("source", "instruction"):
                resource = phone.get(key, {})
                if resource.get("root") == "skills":
                    required.add(resource["path"])
        files = {entry["path"]: entry for entry in profile["files"]}
        for resource in required:
            entry = files.get(".skills-runtime/" + resource)
            self.assertIsNotNone(entry, resource + " is not pinned for runtime")
            self.assertEqual(entry["source"], resource)
            self.assertEqual(hashlib.sha256((root / resource).read_bytes()).hexdigest(), entry["sha256"])
        runtime_sources = {e["source"] for e in profile["files"] if e["path"].startswith(".skills-runtime/")}
        self.assertTrue(required.issubset(runtime_sources))

    def test_all_existing_route_skill_dependencies_are_distributed(self):
        root = Path(__file__).resolve().parents[1]
        profile = json.loads((root / "distribution/catalog.json").read_text())["profiles"]["zenithjoy"]
        routes = json.loads((root / "business-skills/zenithjoy/.agents/skills/multi-platform-publish/references/catalog.json").read_text())
        required = {"android-publish/SKILL.md"}
        for route in routes["routes"]:
            for channel in route["channels"].values():
                for key in ("source", "instruction"):
                    resource = channel.get(key, {})
                    if resource.get("root") == "skills":
                        required.add(resource["path"])
        files = {entry["path"]: entry for entry in profile["files"]}
        missing = set()
        for resource in required:
            if not (root / resource).is_file():
                missing.add(resource)
                continue
            self.assertIn(".skills-runtime/" + resource, files, resource)
        self.assertEqual(missing, {"kuaishou-publisher/SKILL.md", "toutiao-publisher/SKILL.md",
                                   "xiaohongshu-publisher/SKILL.md"},
                         "Existing catalog contains archived sources; do not restore them silently")

    def test_runtime_missing_or_modified_dependency_is_rejected(self):
        self.configure_runtime_dependency()
        self.module.install(self.workspace, self.source)
        target = self.workspace / self.entry["path"]
        target.unlink()
        with self.assertRaisesRegex(ValueError, "missing"):
            self.module.verify(self.workspace, self.source)
        self.module.install(self.workspace, self.source)
        target.write_text("unverified runtime edits")
        with self.assertRaisesRegex(ValueError, "modified"):
            self.module.verify(self.workspace, self.source)
        with self.assertRaisesRegex(ValueError, "modified"):
            self.module.install(self.workspace, self.source)

    def test_two_release_workspaces_keep_their_own_runtime_bytes(self):
        self.configure_runtime_dependency()
        self.module.install(self.workspace, self.source)
        old_source = self.root / "old-source"
        subprocess.run(["git", "clone", "-q", str(self.source), str(old_source)], check=True)
        old_workspace = self.root / "old-workspace"
        old_workspace.mkdir()
        (old_workspace / ".skills-source.json").write_bytes((self.workspace / ".skills-source.json").read_bytes())
        self.module.install(old_workspace, old_source)
        (self.source / "example.md").write_bytes(b"# Improved skill\n")
        self.entry["sha256"] = hashlib.sha256(b"# Improved skill\n").hexdigest()
        self.write_catalog()
        self.commit_source()
        self.module.install(self.workspace, self.source)
        self.assertEqual((old_workspace / self.entry["path"]).read_bytes(), self.payload)
        self.assertEqual((self.workspace / self.entry["path"]).read_bytes(), b"# Improved skill\n")
        self.module.verify(old_workspace, old_source)
        self.module.verify(self.workspace, self.source)


class CatalogTests(unittest.TestCase):
    def test_foundation_run_optimization_uses_only_the_two_versioned_skills(self):
        root = Path(__file__).resolve().parents[1]
        profile = json.loads((root / "distribution/catalog.json").read_text())["profiles"]["cecelia"]
        names = ("foundation-run-optimization", "foundation-run-optimization-analyze")
        resources = [item for item in profile["files"] if item["source"].startswith(names[0])]
        self.assertCountEqual([item["source"] for item in resources], [f"{name}/SKILL.md" for name in names])
        for name in names:
            with self.subTest(skill=name):
                path = f".claude/skills/{name}/SKILL.md"
                self.assertIn((path, name), [(e["path"], e["name"]) for e in profile["entrypoints"]])
                self.assertIn((path, f"{name}/SKILL.md"), [(e["path"], e["source"]) for e in resources])
                body = (root / name / "SKILL.md").read_text()
                header = body.split("---", 2)[1].splitlines()
                self.assertIn(f"name: {name}", header)
                self.assertIn("version: 1.0.0", header)
                self.assertIn("run_insights", body)
                self.assertIn("through_run_id", body)
                self.assertIn("隔离", body)
                self.assertNotIn("```", body)
        workflow = (root / names[0] / "SKILL.md").read_text()
        self.assertIn(f".claude/skills/{names[1]}/SKILL.md", workflow)
        self.assertIn("workflow-result.json", workflow)
        self.assertIn("deliveries", workflow)

    def test_foundation_challenge_bindings_have_versioned_skill_metadata(self):
        root = Path(__file__).resolve().parents[1]
        for name in ("foundation-hash-challenge", "foundation-hash-challenge-digest"):
            with self.subTest(skill=name):
                header = (root / name / "SKILL.md").read_text().split("---", 2)[1]
                self.assertIn(f"name: {name}", header.splitlines())
                self.assertRegex(header, r"(?m)^version: [0-9]+\.[0-9]+\.[0-9]+$")

    def test_every_distributed_resource_is_present_and_matches_its_digest(self):
        root = Path(__file__).resolve().parents[1]
        catalog = json.loads((root / "distribution/catalog.json").read_text())
        sources = set()
        for name, profile in catalog["profiles"].items():
            files = {entry["path"]: entry for entry in profile["files"]}
            self.assertEqual(len(files), len(profile["files"]), name)
            self.assertFalse(set(files).intersection(profile["runtime_files"]), name)
            for entry in files.values():
                path = (root / entry["source"]).resolve()
                self.assertTrue(path.is_relative_to(root))
                self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(), entry["sha256"], entry["source"])
                sources.add(path)
            self.assertEqual({e["path"] for e in profile["entrypoints"]},
                             {path for path in files if path.endswith("/SKILL.md")})
            for entry in profile.get("retired_files", []):
                self.assertEqual(entry["status"], "retired-business-distribution")
                self.assertNotIn(entry["path"], files, "Retired outputs must not be restored")
                path = (root / entry["source"]).resolve()
                self.assertTrue(path.is_relative_to(root))
                self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(), entry["sha256"], entry["source"])
                sources.add(path)
        for path in (root / "business-skills").rglob("*"):
            if path.is_file():
                self.assertIn(path.resolve(), sources, str(path))



class CommanderRecoveryContractTests(unittest.TestCase):

    def test_frozen_read_only_capability_scope_and_repair(self):
        import re
        activities, workflows, _, _ = self.skills()
        publish = self.root / "business-skills/zenithjoy/.agents/skills/multi-platform-publish/SKILL.md"
        scopes = {}
        marker = "<!-- shared-capabilities -->"
        for path in activities + workflows + [publish]:
            name = path.parent.name
            with self.subTest(skill=name):
                body = path.read_text()
                self.assertEqual(body.count(marker), 1, name)
                block = body.split(marker)[1]
                match = re.match(r"\n```json\n(.*?)\n```", block, re.S)
                self.assertIsNotNone(match)
                expected = ["records.dedup"]
                if "103" not in name and not name.endswith("-write-back"):
                    expected.insert(0, "android.ui-tree")
                if name in ("douyin-leadgen-102", "douyin-leadgen-activity-102-collection"):
                    expected.append("douyin.comment-rows")
                self.assertEqual(json.loads(match[1]), {"shared_capabilities": expected})
                for capability in expected:
                    self.assertTrue((self.root / "shared-capabilities" / capability / "main.py").is_file())
                scopes[name] = set(expected)
                if path in workflows:
                    self.assertIn("交集", body)
                    self.assertIn("只传已授权的原生工具、只读能力、", body)
                else:
                    for command in ("run", "show", "propose", "accept"):
                        self.assertIn(f'node "$CECELIA_CAPABILITY_CLI" {command} ', body)
                    self.assertLess(body.index("pending:true"), body.index('node "$CECELIA_CAPABILITY_CLI" accept '))
                    for term in ("只读", "独立验收", "原件", "禁止重放", "稳定版"):
                        self.assertIn(term, body)
                if path != publish:
                    self.assertNotIn("只用本单授权的原生工具。", body)
                    self.assertIn("不调用自写业务脚本", body)
                if path in activities:
                    self.assertTrue(body.rstrip().endswith('{"agent_recovery":{"max_additional_turns":1}}\n```'))
        self.assertEqual(len(scopes), 17)
        for path in workflows:
            manifest = json.loads((path.parent / "references/activity-methods.json").read_text())
            used = set().union(*(scopes[row["skill_name"]] for row in manifest["activities"]))
            self.assertEqual(scopes[path.parent.name], used)

    def test_102_return_and_cost_contract(self):
        activities, workflows, _, _ = self.skills()
        method = next(p for p in activities if p.parent.name.endswith("102-collection")).read_text()
        workflow = next(p for p in workflows if p.parent.name.endswith("-102")).read_text()
        for text in ("仅回显变化行", "排除作者", "首屏无新行不等于结束", "原页面栈",
                     "逐层返回", "旧坐标作废", "不得重放", "连续 2 屏无新增即停",
                     "重开动作回执", "同一 VID", "不得入库"):
            self.assertIn(text, method, text)
        for text in ("同片同批", "不得扩大配额", "只传差量", "不轮询子线程", "最早介入时间", "不按固定短周期唤醒"):
            self.assertIn(text, workflow, text)

    def test_rpa_context_boundaries_in_installed_methods(self):
        activities, workflows, _, _ = self.skills()
        for path in workflows:
            with self.subTest(workflow=path.parent.name):
                body = path.read_text()
                for term in ("交件事件", "租约", "独立核验", "原件引用"):
                    self.assertIn(term, body)
        for path in activities:
            with self.subTest(activity=path.parent.name):
                body = path.read_text()
                self.assertIn("按字段", body)
                self.assertIn("保留完整原件", body)
                if path.parent.name.endswith("-cleanup"):
                    for term in ("关闭应用", "返回桌面", "分别保存", "退出码", "不为补证重放"):
                        self.assertIn(term, body)
                if "adb -P" in body or "screencap" in body:
                    for term in ("候选编号", "同一行", "页面变化即失效", "截图"):
                        self.assertIn(term, body)
        for entry in ("skill-creator", "workflow-authoring", "skill-distill"):
            with self.subTest(entry=entry):
                body = (self.root / entry / "SKILL.md").read_text()
                self.assertIn("候选编号", body)
                self.assertIn("每次成功成本", body)
                self.assertIn("逐动作回执", body)

    def test_activity_role_and_recovery_handoffs(self):
        for number, evidence in [(101, "模型流"), (102, "ASR_RESPONSE_HAVE_NO_WORDS"),
                                 (103, "表内交付"), (104, "补写回执")]:
            body = (self.base / f"skills/douyin-leadgen-{number}/SKILL.md").read_text()
            with self.subTest(number=number):
                self.assertIn("本单绑定的 agent_type", body)
                self.assertIn(evidence, body)
                self.assertNotIn("gpt-", body)

    def archived_method(self, suffix):
        path = (self.base / f"skills/douyin-leadgen-activity-{suffix}/SKILL.md").relative_to(self.root)
        return subprocess.check_output(
            ["git", "-C", str(self.root), "show", "071f3d34e5819cbc24fd20a862af4ecfc60eeb30:" + str(path)],
            text=True,
        )

    def test_102_dedup_requires_verified_upstream_or_native_author_before_atomic_claim(self):
        body = self.archived_method("102-dedup")
        for required in (
            "原生作者抖音号", "实际 VID", "抖音号",
            "昵称", "未映射的 sec_uid", "身份不足保留 unknown，不认领",
            "缺原件或跨公司时保持未认领",
            "`evidence.<VID>.upstream`", "以同轮原生分享链接核对实际 VID",
        ):
            self.assertIn(required, body)

    root = Path(__file__).resolve().parents[1]
    base = root / "business-skills/zenithjoy/services/phone-adb-controller"

    def skills(self):
        activity = sorted((self.base / "skills").glob("douyin-leadgen-activity-*/SKILL.md"))
        # 105 的单次只读核查由 test_inbox_distribution 独立验收，不适用 101–104 的发送与恢复约定。
        inbox = self.base / "skills/douyin-leadgen-activity-105-review/SKILL.md"
        self.assertIn(inbox, activity)
        activity.remove(inbox)
        workflows = [self.base / f"skills/douyin-leadgen-{n}/SKILL.md" for n in range(101, 105)]
        wrappers = [p for p in (self.base / "commander/skills").glob("wf-douyin_*/SKILL.md")
                    if p.parent.name != "wf-douyin_video_publish"]
        commander = self.base / "commander/skills/workflow-commander/SKILL.md"
        self.assertEqual((len(activity), len(workflows), len(wrappers)), (12, 4, 4))
        return activity, workflows, wrappers, commander

    def test_recovery_policy_is_explicit_and_identical_across_frozen_methods(self):
        # Preserve the optional capability declaration; selected runtime repair
        # authority is checked separately and is never granted by this example.
        import re
        activity, workflows, wrappers, commander = self.skills()
        for path in activity + workflows + wrappers + [commander]:
            with self.subTest(path=path.relative_to(self.root)):
                text = path.read_text()
                blocks = re.findall(r'<!-- agent-recovery-policy -->\n```json\n(.*?)\n```', text, re.S)
                self.assertEqual(len(blocks), 1, "Missing unambiguous frozen opt-in policy")
                policy = json.loads(blocks[0])
                self.assertEqual(policy, {"agent_recovery": {"max_additional_turns": 1}})
                self.assertIs(type(policy["agent_recovery"]["max_additional_turns"]), int)

    def test_workflow_owner_recovers_before_closing(self):
        for number in range(101, 105):
            body = (self.base / f"skills/douyin-leadgen-{number}/SKILL.md").read_text()
            with self.subTest(workflow=number):
                for rule in ("从首个未完成处继续", "硬性阻碍的证据", "恢复成功也要记录", "未确认的动作不得重发"):
                    self.assertIn(rule, body)
        method = (self.base / "skills/douyin-leadgen-activity-102-qualification/SKILL.md").read_text()
        for rule in ("启动未就绪", "计次依据", "不重置额度"):
            self.assertIn(rule, method)

    def test_leadgen_native_handoffs_keep_evidence_and_shared_deadlines(self):
        activity, workflows, wrappers, _ = self.skills()
        for path in activity + workflows + wrappers:
            with self.subTest(path=path.relative_to(self.root)):
                body = path.read_text()
                # Capability documentation must not become selected retry authority.
                required_fields = ("deadline_ms", "cleanup_deadline_ms")
                if path in wrappers:
                    required_fields += ("checker_repair", "agent_recovery", "独立通用Checker", "执行提案")
                else:
                    for legacy in ("checker_repair", "check_start", "check_end", "allowed_tools"):
                        self.assertNotIn(legacy, body)
                    required_fields += ("主 Agent", "证据", "读回")
                for required in required_fields:
                    self.assertIn(required, body)
                for obsolete in ("raw 回合原冻结上限仍为 1～64", "旧controller可能需要300000ms",
                                 "当前合同Activity预算上限600秒", "当前合同Activity预算上限300秒",
                                 "须包含 `out_delivery_result_verified` 硬探针", "最终仅原独立verify决定继续"):
                    self.assertNotIn(obsolete, body)
                self.assertIn("未知", body)

    def test_parent_methods_keep_activity_and_ordinary_handoff_boundaries(self):
        discovery = (self.base / "commander/skills/wf-douyin_video_discovery/SKILL.md").read_text()
        collect = (self.base / "skills/douyin-leadgen-activity-101-collect-videos/SKILL.md").read_text()
        self.assertNotIn("collect_videos 5.1.1", discovery)
        self.assertNotIn("显式加载冻结的 douyin-leadgen-102", discovery)
        self.assertIn("douyin-leadgen-activity-102-preflight", discovery)
        self.assertIn("douyin-leadgen-activity-102-cleanup", discovery)
        for body in (discovery, collect):
            self.assertNotIn("discovery_metrics_verified", body)
            self.assertIn("PG", body)
            self.assertIn("原件", body)
        for rel in ("skills/douyin-leadgen-101/SKILL.md", "commander/skills/wf-douyin_comment_scoring/SKILL.md"):
            body = (self.base / rel).read_text()
            self.assertIn("ordinary", body)
            self.assertIn("committed_partial_ids", body)
            self.assertIn("formal", body)
            self.assertNotIn("这些行不能据此提前评分", body)

    def test_preflight_start_does_not_require_execution_outputs(self):
        for number in (102, 104):
            body = (self.base / f"skills/douyin-leadgen-activity-{number}-preflight/SKILL.md").read_text()
            with self.subTest(number=number):
                self.assertIn("开始条件只核配置、冻结身份与截止", body)
                self.assertIn("登录态和取得锁的回执是执行后产物", body)
                self.assertIn("不把尚未生成的产物当作开始输入", body)
                self.assertIn("其他 owner", body)

    def test_cleanup_without_run_actions_requires_independent_absence_evidence(self):
        for number in (102, 104):
            body = (self.base / f"skills/douyin-leadgen-activity-{number}-cleanup/SKILL.md").read_text()
            with self.subTest(number=number):
                self.assertIn("不能以尚未生成的锁回执阻止开始收尾核对", body)
                self.assertIn("独立证明本run没有动作、在途请求、锁或租约", body)
                self.assertIn("不操作手机、不关闭应用、不领取或释放资源", body)
                self.assertIn("缺回执不等于没有动作", body)
                self.assertIn("未知保留", body)

    def test_preflight_reuses_frozen_run_and_original_acquire_receipt(self):
        for number in (102, 104):
            body = (self.base / f"skills/douyin-leadgen-activity-{number}-preflight/SKILL.md").read_text()
            with self.subTest(number=number):
                if number == 102:
                    expected = ("Worker 生成的 `workflow-run-input.json`", "主 Agent 按原单读回本轮 Brain Task",
                                "不另建 Run", "已有同一轮 owner 则读回后沿用原回执", "身份冲突则停止")
                else:
                    expected = ("宿主已正式分配并持久化的同一 Run", "独立 Brain 只读核对",
                                "不另创建运行账本", "同一 run_tag 读回不是重复创建",
                                "保留实际 acquire receipt", "身份冲突则停止")
                for text in expected:
                    self.assertIn(text, body)

    def test_shared_preflight_hands_over_report_source_roles(self):
        body = (self.base / "skills/douyin-leadgen-activity-102-preflight/SKILL.md").read_text()
        for role in ("identity.frozen", "identity.company", "handoff.account", "handoff.local_acquire", "handoff.central_acquire"):
            self.assertIn(f"`{role}`", body)
        self.assertIn("managed-device-assignment/v1", body)
        self.assertNotIn("phone_preflight", body)
        self.assertIn("主 Agent 按原单读回本轮 Brain Task", body)

    def test_cleanup_output_is_activity_stage_not_future_workflow_terminal(self):
        for number in (102, 104):
            body = (self.base / f"skills/douyin-leadgen-activity-{number}-cleanup/SKILL.md").read_text()
            with self.subTest(number=number):
                for text in ("本 Activity 只交本轮收尾阶段状态", "Workflow 真正终态只能在收尾通过后由宿主生成", "可核验账本和锁/租约原件"):
                    self.assertIn(text, body)
                if number == 104:
                    self.assertIn("原生在途或资源归属未知时，保留对应本人资源", body)
                    self.assertIn("保留原发送依据及必要的订单保护，不补发", body)
                    self.assertIn("设备锁仍按原合同安全归还", body)
                else:
                    self.assertIn("未知仍保留本人资源、未决状态及原发送依据", body)
                self.assertNotIn("最终真实业务状态", body)

    def test_preflight_reads_nested_verification_for_selected_binding(self):
        body = (self.base / "skills/douyin-leadgen-activity-102-preflight/SKILL.md").read_text()
        for field in ("bindings[binding_key].context.verification", "policy_id", "policy_version", "主 Agent 独立复核"):
            self.assertIn(field, body)

    def test_shared_preflight_hands_off_original_tool_and_lock_readback_evidence(self):
        body = (self.base / "skills/douyin-leadgen-activity-102-preflight/SKILL.md").read_text()
        for required in (
            "中央租约取得与状态读回", "本地锁取得与状态读回", "运行目录内相对路径",
        ):
            self.assertIn(required, body)

    def test_shared_preflight_acquires_both_leases_before_native_phone_access(self):
        body = (self.base / "skills/douyin-leadgen-activity-102-preflight/SKILL.md").read_text()
        for required in (
            "中央租约确认后", "双锁确认后", "device_binding.adb_serial",
            "他人持有", "已持锁只沿用本轮可证明的版本",
        ):
            self.assertIn(required, body)

    def test_shared_cleanup_covers_only_real_resources_and_current_receipts(self):
        body = self.archived_method("102-cleanup")
        for required in (
            "独立证明本run没有动作、在途请求、锁或租约", "不重复业务动作", "归属不明或在途未知",
            "分别读回", "请求不能当成锁已释放", "101 纯发现没有视频认领须有账本及原行依据",
            '["phone_lease"]', "`video_readback`", "初始前台只能作为操作前状态",
        ):
            self.assertIn(required, body)

    def test_101_checks_focus_and_ime_before_insert_even_when_already_selected(self):
        body = self.archived_method("101-collect-videos")
        self.assertIn("无论是否切换输入法", body)
        start = body.index("无论是否切换输入法")
        ime = body.index("`phone_input_ime [input_session]`", start)
        focus = body.index("`phone_input_focus [input_session]`", ime)
        insert = body.index("`phone_input_insert [input_session,本轮冻结关键词]`", focus)
        self.assertLess(start, ime)
        self.assertLess(ime, focus)
        self.assertLess(focus, insert)

    def test_101_delivery_keeps_full_rows_and_per_video_receipt_index(self):
        body = (self.base / "skills/douyin-leadgen-activity-101-collect-videos/SKILL.md").read_text()
        for required in (
            "outputs.Video", "comment_count", "discovery_metrics",
            "inserted", "judgment_status", "写前状态",
            "写后读回", "PG 已采评论数分别保存", "实际停止原因",
        ):
            self.assertIn(required, body)

    def test_101_final_video_rows_are_inline_with_original_evidence(self):
        body = (self.base / "skills/douyin-leadgen-activity-101-collect-videos/SKILL.md").read_text()
        for required in (
            "每一行 outputs.Video 都交完整业务字段", "video_url", "大 XML 引用实际归档",
            "不能事后补写前状态", "company_binding", "source_commit",
            "evidence_id", "comment_tier", "observed_at",
            "digest",
        ):
            self.assertIn(required, body)

    def test_101_links_and_metrics_derive_from_the_same_observation(self):
        body = self.archived_method("101-collect-videos")
        for required in (
            "同轮证据保留详情、打开分享、复制、粘贴前空输入框、粘贴后实际链接和解析回执",
            "精度不足或缺失", "唯一自复制入口", "「复制链接」或「分享链接」", "链接已复制成功",
            "完整作品链接", "同一次详情原件关联 VID", "不按标题猜 VID",
        ):
            self.assertIn(required, body)

    def test_native_qualification_agent_selects_capture_and_preserves_provenance(self):
        body = (self.base / "skills/douyin-leadgen-activity-102-qualification/SKILL.md").read_text()
        workflow = (self.base / "skills/douyin-leadgen-102/SKILL.md").read_text()
        for instruction in (body, workflow):
            self.assertNotIn("capture_audio_original", instruction)
        for token in ("scrcpy", "ffmpeg", "ffprobe", "录前录后身份原件", "同一租约", "录前", "录后",
                      "纯音频", "WAV", "uiautomator dump", "screencap -p", "duration_seconds",
                      "独立读回", "启动等待", "已退出", "剩余额度", "签章", "audio_sha256"):
            self.assertIn(token, body)
        for command in ("record-start", "record-stop", "record-extract-audio", "current-video-link", "douyin-phone-adb"):
            self.assertNotIn(command, body)

    def test_scoring_separates_competition_from_purchase_intent(self):
        body = (self.base / "skills/douyin-leadgen-activity-103-scoring/SKILL.md").read_text()
        for token in ("同一客户", "竞品偏好", "人群匹配与购买意向", "继续处理本批其余评论", "不写评分或排除"):
            self.assertIn(token, body)

    def test_102_agent_qualification_commits_verified_original_evidence(self):
        body = self.archived_method("102-qualification")
        for required in (
            "同一原视频", "音频、转写和画面的成功动作名", "record_update",
            "逐字引文、帧标签", "唯一判定", "独立读取",
            "缺少本次已获授权的证据", "保留 unknown",
        ):
            self.assertIn(required, body)

    def test_company_workspace_selection_is_explicit_per_agent(self):
        for name in ("103", "104", "activity-103-mark-leads", "activity-104-preflight",
                     "activity-104-send-dm", "activity-104-write-back", "activity-104-cleanup"):
            body = (self.base / f"skills/douyin-leadgen-{name}/SKILL.md").read_text()
            with self.subTest(name=name):
                for term in ("workspace.platform", "notion", "feishu", "tenant_id", "company_id"):
                    self.assertIn(term, body)
        for name, table in (("103-mark-leads", "leads"), ("104-write-back", "outreach")):
            body = (self.base / f"skills/douyin-leadgen-activity-{name}/SKILL.md").read_text()
            self.assertIn("data_sources." + table, body)
            self.assertIn("记录标识", body)

        wrapper = (self.base / "commander/skills/wf-douyin_lead_outreach/SKILL.md").read_text()
        self.assertIn("notion 固定 PG outbox.id", wrapper)
        self.assertIn("只读筛选，不领取", wrapper)
        mark = (self.base / "skills/douyin-leadgen-activity-103-mark-leads/SKILL.md").read_text()
        self.assertIn("置 confirmed 并推进同一条评论为已分拣", mark)

    def test_same_batch_empty_scoring_and_bounded_selection(self):
        rules = {
            "103": ("实际委派 `mark_leads` 核验空输入", "不得代填标记交件"),
            "activity-103-scoring": ("可评分数与上游待处理数分列", "成功查询且合法队列为零", "空 ID 清单"),
            "104": ("按原批次核对两端 ID", "拒收批外候选", "未决不算空队列"),
            "activity-104-preflight": ("冻结首批 PG 主键", "缺飞书记录 ID 也计入", "禁止在飞书重新排序取单", "首张合格候选立即停查"),
        }
        for name, clauses in rules.items():
            with self.subTest(name=name):
                body = (self.base / f"skills/douyin-leadgen-{name}/SKILL.md").read_text()
                for clause in clauses:
                    self.assertIn(clause, body)

    def test_103_independent_review_of_observed_originals(self):
        workflow = (self.base / "skills/douyin-leadgen-103/SKILL.md").read_text()
        scoring = (self.base / "skills/douyin-leadgen-activity-103-scoring/SKILL.md").read_text()
        self.assertIn("独立核验回执", workflow)
        self.assertNotRegex(scoring.split("## 操作\n", 1)[1].split("\n## ", 1)[0], r"(?m)^#{1,6} ")
        for expected in ("observed", "panel", "profile", "reopened", "returned", "SHA-256",
                         "不改写", "缺失或冲突", "不得评分", "核验回执", "同一 VID"):
            self.assertIn(expected, scoring)

    def test_103_readback_uses_outbox_ids_and_preserves_single_score(self):
        body = self.archived_method("103-mark-leads")
        for required in (
            "outbox_deliver", "outbox", "feishu_record_id",
            "不由新模型再评", "未知", "确认外部原单后才把评论收尾",
        ):
            self.assertIn(required, body)
        scoring = self.archived_method("103-scoring")
        for required in ("转写", "单次评分", "不再次评分", "receipts.material", "receipts.company", "独立读回同一评论、政策、原视频、原输入和已存评分"):
            self.assertIn(required, scoring)

    def test_frozen_opt_in_is_bound_to_new_activity_contract_versions(self):
        import re
        activity, _, _, _ = self.skills()
        expected = {'101-collect-videos': '5.7.1', '102-preflight': '2.6.13', '102-dedup': '3.3.20', '102-qualification': '3.6.22', '102-collection': '2.8.21', '102-cleanup': '2.6.16', '103-scoring': '2.10.10', '103-mark-leads': '3.11.1', '104-preflight': '5.3.11', '104-send-dm': '6.3.1', '104-write-back': '4.2.1', '104-cleanup': '3.5.11'}
        for path in activity:
            with self.subTest(method=path.parent.name):
                actual = re.search(r"^  activity_version: (\S+)$", path.read_text(), re.M)[1]
                self.assertEqual(actual, expected[path.parent.name.removeprefix("douyin-leadgen-activity-")])

    def test_104_send_method_requires_frozen_exact_order_scope(self):
        body = self.archived_method("104-send-dm")
        for required in ("飞书 record_id", "comment_id", "公司", "来源", "不领取旁单", "未匹配则拒发"):
            self.assertIn(required, body)
        for required in ("company_queue", "exact", "冻结的唯一原飞书 record_id 与原 comment_id", "独占执行权", "通用坐标点击或文本输入不能承担发送动作"):
            self.assertIn(required, body)

    def test_104_final_click_is_distinct_from_agent_navigation(self):
        body = self.archived_method("104-send-dm")
        self.assertNotIn("dm_phone_step", body)
        for op in ("open_adb","ADB_SERVER_SOCKET","dm_commit_once","send_bounds","observations","sender","baseline","draft","recipient","returned"):
            self.assertIn(op, body)
        self.assertNotIn("phone_guarded_navigate", body)
        self.assertNotIn("phone_guarded_send", body)
        self.assertNotIn('"op":"input"', body)

    def test_qualification_allows_continuous_playback_when_native_clock_hides(self):
        body = self.archived_method("102-qualification")
        for required in ("duration_anchor", "同一连续原件", "缺失的时码保留 null", "开头、末尾和循环边界"):
            self.assertIn(required, body)
        self.assertNotIn("五帧 A–E 内原生可见的", body)

    def test_collection_binds_panel_profile_return_and_same_video(self):
        body = (self.base / "skills/douyin-leadgen-activity-102-collection/SKILL.md").read_text()
        for required in (
            "当前详情或评论面板", "沿其头像进入原生主页", "返回同一视频的同一条评论",
            "保存前后配对原件", "完整正文和昵称", "同一主页的原生回读通过后才提交",
            "未确认的链接或昵称相似不能当同一身份",
        ):
            self.assertIn(required, body)
        start = body.index("逐屏按配额读取")
        profile = body.index("沿其头像进入原生主页", start)
        self.assertGreater(body.index("返回同一视频的同一条评论", profile), profile)

    def test_collection_returned_evidence_fallback(self):
        body = (self.base / "skills/douyin-leadgen-activity-102-collection/SKILL.md").read_text()
        self.assertNotIn("返回对应评论之树", body)
        cases = {
            "树可核": ("返回评论面板先读当前树", "树足以核清原行就保存 XML"),
            "三次不空闲": ("三次 could not get idle state", "不得用截图覆盖树中已发现的冲突", "本次原生 PNG 截图作为 `returned`"),
            "截图可核": ("独立查看原图", "同一设备", "时间顺序", "同一 VID", "头像、昵称和完整正文", "唯一匹配原行"),
            "证据不足": ("错人、错视频、正文截断、同名同评无法区分", "留未决，不入库、不计数"),
            "身份与回执": ("都须保留主页身份树", "截图不能替代头像点击回执或完整重开回执"),
        }
        rule = body.partition("首次进入和重开")[2].partition("首人前一次")[0]
        for case, requirements in cases.items():
            with self.subTest(case=case):
                for requirement in requirements:
                    self.assertIn(requirement, rule)

    def test_queue_scope_and_partial_handoffs(self):
        cases = {
            "103": ["单条未决不终止整批", "全批未决不算空队列"],
            "activity-103-scoring": ["按评论 ID 去重", "未决行保留待分拣", "继续下一条", "不得扩到池外"],
            "104": ["指定单不换人", "历史核验不计本次发送"],
            "activity-104-preflight": ["仅在授权公司队列内", "已发且回执齐全", "首张合格单", "认领后不得换单"],
        }
        for name, rules in cases.items():
            body = (self.base / f"skills/douyin-leadgen-{name}/SKILL.md").read_text()
            for rule in [*rules, "company_queue"]:
                with self.subTest(skill=name, rule=rule):
                    self.assertIn(rule, body)

    def test_bounded_collection_delivers_verified_samples_without_marking_video_exhausted(self):
        collection = (self.base / "skills/douyin-leadgen-activity-102-collection/SKILL.md").read_text()
        flow = (self.base / "skills/douyin-leadgen-102/SKILL.md").read_text()
        completed_sample = next(
            (block for block in collection.split("\n\n") if block.startswith("有界采样达标：")), ""
        )
        for required in ("`comment_limit`", "逐条独立读回", "`status=completed`", "`outputs.Comment`",
                         "`outputs.Video`", "不更新视频行", "quota_reached", "不改变视频状态"):
            self.assertIn(required, completed_sample)
        rejected_sample = next(
            (block for block in collection.split("\n\n") if block.startswith("有界采样未达标：")), ""
        )
        for required in ("未达配额", "身份", "PG 读回", "`partial` 或 `blocked`"):
            self.assertIn(required, rejected_sample)
        terminal = next((block for block in collection.split("\n\n") if block.startswith("全量采集：")), "")
        for required in ("真实页尾或穷尽", "条件 `UPDATE`", "本轮租约", "实际 `comment_count`"):
            self.assertIn(required, terminal)
        self.assertIn("正式有界采样的 `collection` 完成交件可进入本轮最终 `deliveries`", flow)
        self.assertIn("不进入 103 默认队列", flow)
        self.assertIn("未完成或失败来源不能靠改状态放行", flow)

    def test_discovery_screenshot_path_uses_observation_and_one_tap(self):
        body = (self.base / "skills/douyin-leadgen-activity-101-collect-videos/SKILL.md").read_text()
        for required in (
            "video_page_screenshot", "cards_screenshot", "video_page_xml",
            "cards_xml", "按原首屏顺序记录槽位",
            "逐 VID", "截图路径和摘要不能代替实际画面", "已选项不再点击",
        ):
            self.assertIn(required, body)

    def test_shared_preflight_visual_fallback_preserves_native_account_proof(self):
        body = (self.base / "skills/douyin-leadgen-activity-102-preflight/SKILL.md").read_text()
        for required in (
            "business.observation_mode=tree_first", "uiautomator dump", "screencap -p", "下一步重新先读树",
            "本人主页标识", "完整抖音号和昵称", "登录挑战、身份不符",
        ):
            self.assertIn(required, body)

    def test_shared_preflight_resolves_detail_start_without_restarting_or_switching_devices(self):
        body = (self.base / "skills/douyin-leadgen-activity-102-preflight/SKILL.md").read_text()
        for required in (
            "详情页起始", "现场确认的返回", "在途或尚未发生的动作不算完成证据",
            "登录挑战、身份不符", "双锁", "不在每个 ADB 动作前重复执行本预检",
        ):
            self.assertIn(required, body)

    def test_leadgen_readback_contracts(self):
        def method(name):
            return (self.base / f"skills/douyin-leadgen-{name}/SKILL.md").read_text()

        for activity in ("101-collect-videos", "102-dedup"):
            with self.subTest(activity=activity):
                body = method("activity-" + activity)
                for rule in ("原生 HTTPS HEAD", "不带凭据", "最多两跳", "不自动跟跳",
                             "v.douyin.com", "www.douyin.com", "www.iesdouyin.com"):
                    self.assertIn(rule, body)
        cases = {
            "activity-102-dedup": ("shared_capabilities 不列 HTTPS", "旧短链", "保持未认领"),
            "activity-103-scoring": ("来源未决", "不算空批"),
            "activity-104-preflight": ("尝试时间", "回执是否存在", "未读", "不得发送"),
            "104-readonly": ("checked = excluded + unresolved + candidate_count", "unchecked"),
        }
        for name, rules in cases.items():
            with self.subTest(name=name):
                for rule in rules:
                    self.assertIn(rule, method(name))

    def test_commander_delivery_boundaries(self):
        cases = {
            "video_discovery": ["outputs.Run", "status", "stop_reason", "all_results_scanned",
                                "Video.keyword", "统计不进 Run 或 Video", "不重采"],
            "lead_outreach": ["preflight", "Device", "Account", "Run", "不进 deliveries",
                              "不进入发送", "按实际占用收尾", "候选不构成发送授权"],
        }
        for workflow, rules in cases.items():
            body = (self.base / f"commander/skills/wf-douyin_{workflow}/SKILL.md").read_text()
            for rule in rules:
                with self.subTest(workflow=workflow, rule=rule):
                    self.assertIn(rule, body)

    def test_method_versions_and_all_workflow_dependency_rows_are_upgraded_together(self):
        import re
        activity, workflows, wrappers, commander = self.skills()
        def version(text):
            value, = re.findall(r"^(?:  )?version: (\S+)$", text.split("\n---\n", 1)[0], re.M)
            self.assertRegex(value, r"^\d+\.\d+\.\d+$")
            return value

        def semver(value):
            return tuple(map(int, value.split(".")))

        send_method = (self.base / "skills/douyin-leadgen-activity-104-send-dm/SKILL.md").read_text()
        tap = "shell -T input tap <x> <y>"
        self.assertLess(send_method.index("原子登记一次尝试"), send_method.index(tap))
        self.assertIn("禁止再次点击", send_method)
        expected_versions = {
            "douyin-leadgen-activity-101-collect-videos": "0.16.4",
            "douyin-leadgen-activity-102-cleanup": "0.13.3",
            "douyin-leadgen-activity-102-collection": "0.13.1",
            "douyin-leadgen-activity-102-dedup": "0.11.0",
            "douyin-leadgen-activity-102-preflight": "0.14.2",
            "douyin-leadgen-activity-102-qualification": "0.12.6",
            "douyin-leadgen-activity-103-mark-leads": "0.22.3",
            "douyin-leadgen-activity-103-scoring": "0.23.3",
            "douyin-leadgen-activity-104-cleanup": "0.11.0",
            "douyin-leadgen-activity-104-preflight": "1.10.0",
            "douyin-leadgen-activity-104-send-dm": "1.9.2",
            "douyin-leadgen-activity-104-write-back": "1.5.2",
            "douyin-leadgen-101": "0.15.5",
            "wf-douyin_video_discovery": "0.15.5",
            "douyin-leadgen-102": "0.17.1",
            "wf-douyin_video_processing": "0.15.1",
            "douyin-leadgen-103": "0.27.5",
            "wf-douyin_comment_scoring": "0.25.4",
            "douyin-leadgen-104": "0.15.0",
            "wf-douyin_lead_outreach": "0.15.0",
            "douyin-leadgen-104-readonly": "0.15.0",
            "douyin-leadgen-105": "0.4.0",
            "douyin-leadgen-activity-105-review": "0.3.0",
        }
        other = [self.base / f"skills/douyin-leadgen-{name}/SKILL.md" for name in ("104-readonly", "105")]
        review = self.base / "skills/douyin-leadgen-activity-105-review/SKILL.md"
        self.assertIn("\n  activity_version: 0.1.0\n", review.read_text())
        paths = activity + workflows + wrappers + other + [review]
        self.assertEqual(version(commander.read_text()), "2.2.0")
        versions = {path.parent.name: version(path.read_text()) for path in paths + [commander]}
        base = os.environ.get("METHOD_BASE", "HEAD")
        changed = set()
        for path in paths:
            before = subprocess.check_output(
                ["git", "-C", self.root, "show", f"{base}:{path.relative_to(self.root)}"], text=True)
            current = semver(versions[path.parent.name])
            self.assertGreaterEqual(current, semver(expected_versions[path.parent.name]), path)
            if before != path.read_text():
                self.assertGreater(current, semver(version(before)), path)
                changed.add(path)
        for path in paths + [commander]:
            for name, mentioned in re.findall(r"(douyin-leadgen-[a-z0-9-]+)@(\d+\.\d+\.\d+)", path.read_text()):
                self.assertEqual(mentioned, versions[name], f"Stale prose dependency in {path}")
        seen = set()
        for workflow in workflows + other:
            manifest = json.loads((workflow.parent / "references/activity-methods.json").read_text())
            for row in manifest["activities"]:
                method = self.base / Path(row["skill_path"]).relative_to("services/phone-adb-controller")
                self.assertEqual(row["skill_version"], version(method.read_text()))
                if method in changed:
                    self.assertIn(workflow, changed)
                    for wrapper in wrappers:
                        if wrapper.parent.name == "wf-" + manifest["workflow_key"]:
                            self.assertIn(wrapper, changed)
                if workflow in other:
                    continue
                slot = row["activity_ref"].split(".")[-1]
                index_row = f'| `{slot}` | [{row["skill_name"]}](../{row["skill_name"]}/SKILL.md) | `{row["skill_version"]}` |'
                self.assertIn(index_row, workflow.read_text())
                seen.add(method.resolve())
        self.assertEqual(seen, {p.resolve() for p in activity})


if __name__ == "__main__":
    unittest.main()
