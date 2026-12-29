import json
import os
import shutil
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from install_agent_catalog import install
from install_agent_profile import install as install_profile


class AgentCatalogTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.home = self.root / "worker"
        self.home.mkdir()
        self.source = self.root / "agents"
        self.bindings = self.source / "bindings.json"
        self.target = self.home / "workflow-agents.json"
        shutil.copytree(Path(__file__).resolve().parents[1] / "agents", self.source)

    def publish(self, bindings):
        self.bindings.write_text(json.dumps(bindings))
        install(self.root, self.home, True)

    def test_readonly_workflows(self):
        install(self.root, self.home, True)
        catalog = json.loads(self.target.read_text())
        base = Path(__file__).resolve().parents[1] / "business-skills/zenithjoy/services/phone-adb-controller/skills"
        for number, workflow, keys in [
            ("104-readonly", "douyin_lead_outreach", ["preflight", "cleanup"]),
            ("105", "douyin_inbox_review", ["review"]),
        ]:
            index = json.loads((base / f"douyin-leadgen-{number}/references/activity-methods.json").read_text())
            self.assertEqual(index["workflow_key"], workflow)
            self.assertEqual([a["activity_ref"] for a in index["activities"]],
                             [f"{workflow}.{key}" for key in keys])
        self.assertEqual(catalog["workflows"]["douyin_lead_outreach"], {
            "agent": "general", "activities": {"preflight": "operator", "cleanup": "operator"}})
        self.assertNotIn("douyin_inbox_review", catalog["workflows"])
        self.assertEqual(catalog["default"], "general")

    def test_rollback_profiles_match_the_four_workflow_indexes(self):
        rollback = json.loads(self.bindings.read_text())
        rollback["workflows"]["douyin_lead_outreach"]["activities"].update(
            send_dm="operator", write_back="operator")
        self.publish(rollback)
        catalog = json.loads(self.target.read_text())
        base = Path(__file__).resolve().parents[1] / "business-skills/zenithjoy/services/phone-adb-controller/skills"
        self.assertEqual(catalog["default"], "general")
        self.assertEqual(catalog["agents"]["general"]["default_subagent_model"], "gpt-6.1-terra")
        for number, count in [(101, 3), (102, 5), (103, 2), (104, 4)]:
            index = json.loads((base / f"douyin-leadgen-{number}/references/activity-methods.json").read_text())
            binding = catalog["workflows"][index["workflow_key"]]
            self.assertEqual(binding["agent"], "general")
            keys = {a["activity_ref"].rsplit(".", 1)[1] for a in index["activities"]}
            self.assertEqual(len(keys), count)
            self.assertEqual(set(binding.get("activities", {})), keys)
            for key in keys:
                role = binding["activities"][key]
                analytical = (number, key) == (102, "qualification")
                self.assertEqual(role, "analyst" if analytical else "operator")
                self.assertEqual(catalog["agents"][role]["model"],
                                 "gpt-6.2-sol" if analytical else "gpt-6.1-terra")

    def test_preview_publish_and_repeat(self):
        self.assertTrue(install(self.root, self.home))
        self.assertFalse(self.target.exists())
        self.assertTrue(install(self.root, self.home, True))
        data = json.loads(self.target.read_text())
        self.assertEqual(set(data), {"agents", "default", "workflows", "schema_version"})
        self.assertEqual(data["schema_version"], 1)
        self.assertEqual(data["workflows"], json.loads(self.bindings.read_text())["workflows"])
        for workflow, activity, role, model in [
            ("douyin_comment_scoring", "scoring", "operator", "gpt-6.1-terra"),
            ("douyin_video_processing", "qualification", "analyst", "gpt-6.2-sol"),
        ]:
            published = data["workflows"][workflow]["activities"][activity]
            self.assertEqual(published, role)
            self.assertEqual(data["agents"][published]["model"], model)
        for key, agent in data["agents"].items():
            self.assertEqual(set(agent), {"model", "default_subagent_model", "max_threads", "instructions"})
            for file in ["AGENTS.md", "SOUL.md", "IDENTITY.md"]:
                self.assertIn((self.source / key / file).read_text().strip(), agent["instructions"])
        self.assertFalse(install(self.root, self.home, True))
        self.assertEqual(list(self.home.iterdir()), [self.target])
        self.assertEqual(self.target.stat().st_mode & 0o077, 0)

    def test_general_agent_checks_blockers_before_ending_a_run(self):
        install(self.root, self.home, True)
        rules = json.loads(self.target.read_text())["agents"]["general"]["instructions"]
        for rule in ("独立复核", "从首个未完成步骤继续", "不自行设置重试次数", "整单截止"):
            self.assertIn(rule, rules)

    def test_owner_checks_resource_lifetime_before_delegation(self):
        install(self.root, self.home, True)
        rules = json.loads(self.target.read_text())["agents"]["general"]["instructions"]
        for rule in ("每次交接前", "到期时间", "有续期权限的步骤", "独立读回新期限", "已过期或归属不明"):
            self.assertIn(rule, rules)

    def test_change_publish_and_replay(self):
        original = json.loads(self.bindings.read_text())
        self.publish(original)
        first = self.target.read_bytes()
        new = {"default": "analyst", "workflows": {
            "plan": {"activities": {"score": "general"}},
            "review": {"agent": "general", "activities": {"step-1": "analyst"}}}}
        self.publish(new)
        self.assertEqual(json.loads(self.target.read_bytes())["workflows"], new["workflows"])
        config = self.source / "analyst/config.toml"
        saved = config.read_text()
        config.write_text('model="changed"\n[agents]\ndefault_subagent_model="child"\nmax_threads=4\n')
        self.publish(new)
        self.assertEqual(json.loads(self.target.read_bytes())["agents"]["analyst"]["model"], "changed")
        config.write_text(saved)
        self.publish(original)
        self.assertEqual(self.target.read_bytes(), first)

    def test_reject_unknown_agents_bad_keys_and_extra_fields(self):
        install(self.root, self.home, True)
        saved = self.target.read_bytes()
        for bad in [{"default": "unknown", "workflows": {}},
                    {"default": "general", "workflows": {"../bad": {}}},
                    {"default": "general", "workflows": []},
                    {"default": "general", "workflows": {}, "extra": {}}]:
            with self.assertRaises(ValueError):
                self.publish(bad)
        for bad in [{"agent": "missing"}, {"agent": "../../escape"}, {"agent": None},
                    {"activities": {"score": "missing"}}, {"activities": {"bad key": "general"}},
                    {"activities": []}, {"model": "extra"}, {"agent": "General"}]:
            with self.assertRaises(ValueError):
                self.publish({"default": "general", "workflows": {"flow": bad}})
        self.bindings.write_text('{"default":"general","workflows":{"a":{},"a":{}}}')
        with self.assertRaises(ValueError):
            install(self.root, self.home, True)
        self.assertEqual(self.target.read_bytes(), saved)

    def test_refuse_non_profile_files_and_links(self):
        config = self.source / "general/config.toml"
        saved = config.read_text()
        config.write_text('api_key="forbidden"\n' + saved)
        with self.assertRaises(ValueError):
            install(self.root, self.home, True)
        config.write_text(saved)
        self.target.symlink_to(config)
        with self.assertRaises(ValueError):
            install(self.root, self.home, True)
        self.target.unlink()
        (self.source / "alias").symlink_to(self.source / "general")
        with self.assertRaises(ValueError):
            self.publish({"default": "alias", "workflows": {}})

    def test_worker_limits(self):
        config = self.source / "general/config.toml"
        old = config.read_text()
        config.write_text('model="a"\n[agents]\ndefault_subagent_model="b"\nmax_threads=9007199254740992\n')
        with self.assertRaises(ValueError):
            install(self.root, self.home, True)
        config.write_text(old)
        for invalid in ("文字\0含无效字符", "a" * (1024 * 1024)):
            (self.source / "general/SOUL.md").write_text(invalid)
            with self.assertRaises(ValueError):
                install(self.root, self.home, True)
        self.assertFalse(self.target.exists())

    def test_retire_only_verified_rules_and_preserve_local_config(self):
        install_profile(self.source / "general", self.home, True)
        active = self.home / "AGENTS.md"
        retired = self.home / "AGENTS.md.retired"
        config = self.home / "config.toml"
        rules, previous_config = active.read_bytes(), config.read_bytes()
        with self.assertRaisesRegex(ValueError, "--retire-managed-rules"):
            install(self.root, self.home, True)
        self.assertTrue(install(self.root, self.home, retire_managed_rules=True))
        self.assertEqual(active.read_bytes(), rules)
        self.assertFalse(retired.exists())
        self.assertFalse(self.target.exists())
        self.assertTrue(install(self.root, self.home, True, retire_managed_rules=True))
        self.assertEqual(retired.read_bytes(), rules)
        self.assertFalse(active.exists())
        self.assertEqual(config.read_bytes(), previous_config)
        self.assertFalse(install(self.root, self.home, True, retire_managed_rules=True))

    def test_refuse_unmanaged_rules_overrides_and_collision(self):
        install_profile(self.source / "general", self.home, True)
        active = self.home / "AGENTS.md"
        original = active.read_bytes()
        for name in ("AGENTS.override.md", "AGENTS.md.retired", "AGENTS.md", "config.toml"):
            path = self.home / name
            old = path.read_bytes() if path.exists() else None
            changed = b"local" if name != "config.toml" else b'model="changed"\n'
            path.write_bytes(changed)
            with self.assertRaises(ValueError):
                install(self.root, self.home, True, retire_managed_rules=True)
            self.assertEqual(path.read_bytes(), changed)
            self.assertFalse(self.target.exists())
            if old is None:
                path.unlink()
            else:
                path.write_bytes(old)
            self.assertEqual(active.read_bytes(), original)

    def test_retire_failure_restores_both_files(self):
        install_profile(self.source / "general", self.home, True)
        active = self.home / "AGENTS.md"
        old = active.read_bytes()
        self.target.write_bytes(b"older")
        unlink = Path.unlink

        def fail_retirement(path, *args, **kwargs):
            if path == active:
                raise OSError("模拟移动指令失败")
            return unlink(path, *args, **kwargs)

        with patch.object(Path, "unlink", fail_retirement), self.assertRaises(OSError):
            install(self.root, self.home, True, retire_managed_rules=True)
        self.assertEqual(self.target.read_bytes(), b"older")
        self.assertEqual(active.read_bytes(), old)
        self.assertFalse((self.home / "AGENTS.md.retired").exists())

    def test_replace_error_preserves_previous_catalog(self):
        install(self.root, self.home, True)
        before = self.target.read_bytes()
        with patch.object(os, "replace", side_effect=OSError("模拟发布失败")), self.assertRaises(OSError):
            self.publish({"default": "analyst", "workflows": {}})
        self.assertEqual(self.target.read_bytes(), before)
        self.assertEqual(list(self.home.iterdir()), [self.target])


if __name__ == "__main__":
    unittest.main()
