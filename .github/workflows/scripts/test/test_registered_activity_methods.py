"""Verify the distributed Activity methods as installed by a workflow consumer."""
import hashlib
import json
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
PROFILE = json.loads((ROOT / "distribution/catalog.json").read_text())["profiles"]["zenithjoy"]
FILES = {item["path"]: item for item in PROFILE["files"]}
CONTROLLER = "services/phone-adb-controller"


class RegisteredActivityMethods(unittest.TestCase):
    def source(self, path):
        entry = FILES[path]
        data = (ROOT / entry["source"]).read_bytes()
        self.assertEqual(hashlib.sha256(data).hexdigest(), entry["sha256"])
        return data.decode()

    def method(self, suffix):
        return self.source(f"{CONTROLLER}/skills/douyin-leadgen-activity-{suffix}/SKILL.md")

    def test_preflight_keeps_navigating_from_the_observed_search_page(self):
        method = self.method("102-preflight")
        for token in ("只收起键盘", "页内唯一返回控件", "phone_tap", "一次点击",
                      "新页面", "原绝对截止", "完整抖音号"):
            with self.subTest(token=token):
                self.assertIn(token, method)

    def test_preflight_forwards_actual_image_blocks_and_limits_return_navigation(self):
        method = self.method("102-preflight")
        for token in ("`functions.exec`", "image(block)", "不要把整个 MCP 返回交给 `text(...)`",
                      "本 Activity 当前动作", "来自其它 Run", "没有收到实际图像块",
                      "视频详情页", "页内唯一返回", "`phone_tap` 一次", "重新观察",
                      "前一动作结果未知", "本人主页原件"):
            with self.subTest(token=token):
                self.assertIn(token, method)

    def test_cleanup_uses_only_actor_facts_and_single_video_key(self):
        method = self.method("102-cleanup")
        for token in ('args: [JSON.stringify({video_id: vid})]', '当前任务已知 VID',
                      '`brain.device_lock`', '`host.receipts` 和 `pg.rows` 只供独立 Checker',
                      '`run.progress` 不是动作账本', '没有可读取的前驱终态回执', '保留未知',
                      '已验证未认领'):
            with self.subTest(token=token):
                self.assertIn(token, method)

    def test_visual_proofs_belong_to_their_original_screenshot(self):
        discovery = self.method("101-collect-videos")
        for token in ("visual_observe", "当步原图", "原图与该次观测分别归档",
                      "粘贴前空输入框", "粘贴后实际链接", "share_screenshot",
                      "likes、comment_total", "页面指标的原文"):
            self.assertIn(token, discovery)
        qualification = self.method("102-qualification")
        for token in ("visual_observe", "image_action", "observations", "share_bounds",
                      "copy_bounds", "search_value", "EMPTY_FIELD", "search_bounds"):
            self.assertIn(token, qualification)

    def test_qualification_binds_in_recording_screenshot_and_five_coverage_frames(self):
        method = self.method("102-qualification")
        for token in ("phone_record_frame", "coverage", "label, frame_action, observation_action",
                      "playback_elapsed", "playback_total", "playback_state", "frame_observation"):
            self.assertIn(token, method)

    def test_outreach_preflight_only_opens_the_bound_self_tab(self):
        method = self.method("104-preflight")
        for token in ("phone_open_self", "phone_tree", "vision_only", "本人主页"):
            self.assertIn(token, method)

    def test_visual_comment_and_outreach_use_registered_evidence(self):
        fields = {
            "102-qualification": ("playback_total", "qualification_coverage_seconds", "scope.qualification_input.coverage.source_duration_display_seconds", "capture_max_seconds", "完整播放周期", "时码不可见"),
            "102-dedup": ("business.producer_key", "scope.upstream", "UUID"),
            "102-collection": ("record_insert", "profile、panel、returned、reopened", "原件动作名", "当前原图", "同一条评论", "个人主页类型"),
            "104-preflight": ("dm_self_tab_bounds", "image_action", "visual_observe", "phone_open_self"),
            "104-send-dm": ("sender_observation", "dm_page", "douyin_id", "vision_only", "phone_guarded_navigate", "phone_guarded_send", "发前发后原件"),
        }
        for suffix, keys in fields.items():
            for key in keys:
                with self.subTest(suffix=suffix, key=key):
                    self.assertIn(key, self.method(suffix))

    def test_registered_handoff_uses_archivable_scope_role_paths(self):
        for suffix in ("102-preflight", "102-cleanup", "104-preflight", "104-send-dm", "104-cleanup"):
            with self.subTest(suffix=suffix):
                method = self.method(suffix)
                for key in ("evidence.run", "host_receipt_dir", "resource_identity_ref",
                            "/response/output/result", "终态", "相对路径"):
                    self.assertIn(key, method)
                self.assertNotIn("证据另放 handoff", method)

    def test_outreach_admission_uses_the_assigned_order_and_approved_message(self):
        method = self.method("104-preflight")
        for token in ("Task/run", "执行机器", "联系规则", "暂停开关", "每日额度", "绑定当前原单的批准正文", "不领单"):
            self.assertIn(token, method)

    def test_only_granted_activities_read_scoped_runtime_facts(self):
        for suffix in ("102-preflight", "102-cleanup", "104-preflight", "104-cleanup"):
            method = self.method(suffix)
            for token in ("run_read_fact", '["run.identity"]', "brain.task", "run.progress", "phone_lease",
                          "local_ownership", "central_ownership", "unavailable"):
                self.assertIn(token, method)
        self.assertNotIn("run_read_fact", self.method("104-send-dm"))

    def test_processing_facts_use_the_bound_company_and_real_comment_columns(self):
        self.assertIn("runtime_config.platform_accounts", self.method("102-dedup"))
        for token in ("comment_body", "source_video_url", "recipient_evidence"):
            self.assertIn(token, self.method("102-collection"))

    def test_author_score_and_lead_are_verified_at_their_actual_sources(self):
        sources = {
            "101-collect-videos": ("同一 VID", "作者卡片", "没有 author 列"),
            "103-scoring": ("score_sha256", "model_audit", "不建立 Lead", "没有 promoted 列"),
            "103-mark-leads": ("lead_id", "process_status", "没有 intent_grade 列", "原评论"),
            "104-write-back": ("comment.intent_grade", "script_version", "触达时间", "不补评分"),
        }
        for key, tokens in sources.items():
            for token in tokens:
                with self.subTest(key=key, token=token):
                    self.assertIn(token, self.method(key))

    def test_empty_outputs_still_require_evidence_of_the_actual_state(self):
        for suffix in ("102-cleanup", "104-cleanup", "104-send-dm"):
            with self.subTest(suffix=suffix):
                self.assertIn("outputs={}", self.method(suffix))
                self.assertIn("evidence.run", self.method(suffix))
        self.assertIn("host_tool_response_limit", self.method("102-preflight"))

    def test_workflows_resolve_independent_agent_methods(self):
        seen = {}
        count = 0
        for workflow in (101, 102, 103, 104):
            directory = f"{CONTROLLER}/skills/douyin-leadgen-{workflow}"
            index = self.source(f"{directory}/SKILL.md")
            manifest = json.loads(self.source(f"{directory}/references/activity-methods.json"))
            for binding in manifest["activities"]:
                with self.subTest(workflow=workflow, method=binding["skill_name"]):
                    method = self.source(binding["skill_path"])
                    metadata = method.split("---", 2)[1]
                    for key, expected in (("version", binding["skill_version"]),
                                          ("activity_ref", binding["activity_ref"]),
                                          ("primary_execution", "agent-v1")):
                        self.assertRegex(metadata, rf"(?m)^  {key}: {re.escape(expected)}$")
                    self.assertIn(f'[{binding["skill_name"]}]', index)
                    self.assertNotIn("official-child-v1", metadata)
                    self.assertNotIn("raw-model-v1", metadata)
                    self.assertIn("## 现场执行", method)
                    if workflow != 103 and not binding["activity_ref"].endswith(".write_back"):
                        self.assertIn("business.observation_mode", method)
                        self.assertIn("tree_first", method)
                        self.assertIn("vision_only", method)
                        self.assertRegex(method, r"`vision_only` 直接看每一步的当前原图|不调用控件树")
                        self.assertLess(method.index("phone_tree"), method.index("phone_screenshot"))
                    self.assertNotRegex(method, r"commander_host_tools\.invoke|open-search ENCODED_KEYWORD|open-video VID EID|account-visual-tap X Y|qualify VID WAV")
                    name = binding["skill_name"]
                    self.assertEqual(seen.setdefault(name, binding), binding)
                count += 1
        self.assertEqual((count, len(seen)), (14, 12))


if __name__ == "__main__":
    unittest.main()
