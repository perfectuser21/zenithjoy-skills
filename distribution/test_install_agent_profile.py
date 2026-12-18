import os
import shutil
import tempfile
import tomllib
import unittest
from pathlib import Path
from unittest.mock import patch

import install_agent_profile as installer


class ProfileTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        base = Path(folder.name)
        self.home = base / "worker"
        self.home.mkdir()
        src = Path(__file__).resolve().parents[1] / "agents/general"
        self.src = shutil.copytree(src, base / "profile")
        self.cfg = self.home / "config.toml"
        self.rules = self.home / "AGENTS.md"
        threads = tomllib.loads((self.src / "config.toml").read_text())["agents"]["max_threads"]
        self.original = f'developer_instructions = "本机"\n[plugins.demo]\nenabled = true\n[agents]\nmax_threads = {threads}\n'
        self.cfg.write_text(self.original, encoding="utf-8")

    def install(self, apply=True):
        return installer.install(self.src, self.home, apply)

    def test_installed_batch_recovery_rules(self):
        self.install()
        rules = self.rules.read_text()
        for clause in (
            "同一批次跨来源共用预算",
            "独立复核原始证据",
            "换方法重派未完成部分",
            "未决项不能计为空批",
            "如实报告验收冲突",
        ):
            with self.subTest(clause=clause):
                self.assertIn(clause, rules)

    def test_preview_install_and_change(self):
        self.assertTrue(self.install(False))
        self.assertFalse(self.rules.exists())
        self.assertEqual(self.cfg.read_text(), self.original)
        self.assertTrue(self.install())
        data = tomllib.loads(self.cfg.read_text())
        self.assertEqual(data["developer_instructions"], "本机")
        self.assertTrue(data["plugins"]["demo"]["enabled"])
        spec = self.src / "config.toml"
        profile = tomllib.loads(spec.read_text())
        for key, value in profile.items():
            self.assertEqual(data[key], value)
        for name in ("IDENTITY.md", "SOUL.md", "AGENTS.md"):
            self.assertIn((self.src / name).read_text().strip(), self.rules.read_text())
        self.assertFalse(self.install())
        spec.write_text('model="main-v2"\n[agents]\ndefault_subagent_model="child-v2"\nmax_threads=5\n')
        self.assertTrue(self.install())
        self.assertEqual(tomllib.loads(self.cfg.read_text())["agents"]["max_threads"], 5)
        self.assertFalse(self.install())

    def test_empty_home_and_local_edits(self):
        self.cfg.unlink()
        self.install()
        self.assertFalse(self.install())
        self.rules.write_text(self.rules.read_text() + "本地修改")
        with self.assertRaises(ValueError):
            self.install()

    def test_refuse_overrides_and_unowned_files(self):
        for path in (self.rules, self.home / "AGENTS.override.md"):
            path.write_text("自定义规则")
            with self.assertRaises(ValueError):
                self.install()
            path.unlink()
        self.cfg.write_text('model="existing"\n' + self.original)
        with self.assertRaises(ValueError):
            self.install()
        self.assertFalse(self.rules.exists())

    def test_reject_extra_or_malformed_profile(self):
        spec = self.src / "config.toml"
        original = spec.read_text()
        for invalid in ('sandbox_mode="read-only"\n' + original, original + 'max_depth=4\n',
                        'model="one"\n[agents]\ndefault_subagent_model="two"\nmax_threads=true\n'):
            spec.write_text(invalid)
            with self.assertRaises(ValueError):
                self.install()
        self.assertEqual(self.cfg.read_text(), self.original)

    def test_reject_link_and_config_drift(self):
        self.rules.symlink_to(self.src / "AGENTS.md")
        with self.assertRaises(ValueError):
            self.install()
        self.rules.unlink()
        self.install()
        original = self.cfg.read_text()
        self.cfg.write_text(original.replace("model = \"", "model = \"different-", 1))
        with self.assertRaises(ValueError):
            self.install()

    def test_rollback_second_replace(self):
        replace = os.replace
        def fail_second(src, dst):
            if Path(dst) == self.rules:
                raise OSError("模拟规则写入失败")
            replace(src, dst)
        with patch.object(os, "replace", fail_second), self.assertRaises(OSError):
            self.install()
        self.assertEqual(self.cfg.read_text(), self.original)
        self.assertEqual(list(self.home.iterdir()), [self.cfg])


if __name__ == "__main__":
    unittest.main()
