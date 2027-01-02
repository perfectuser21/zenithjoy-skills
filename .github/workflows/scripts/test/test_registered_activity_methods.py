"""Verify the distributed Activity methods as installed by a workflow consumer."""
import hashlib
import json
import re
import shlex
import subprocess
import tempfile
import sys
import unittest
from pathlib import Path

from leadgen_readonly_cases import LeadgenReadonlyCases

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "distribution"))
from workflow_test_support import workflow_text

PROFILE = json.loads((ROOT / "distribution/catalog.json").read_text())["profiles"]["zenithjoy"]
FILES = {item["path"]: item for item in PROFILE["files"]}
CONTROLLER = "services/phone-adb-controller"
SHARED_REFERENCE = "references/foundation-managed-resources.md"


class RegisteredActivityMethods(LeadgenReadonlyCases, unittest.TestCase):
    def source(self, path):
        entry = FILES[path]
        data = (ROOT / entry["source"]).read_bytes()
        self.assertEqual(hashlib.sha256(data).hexdigest(), entry["sha256"])
        return workflow_text(ROOT / entry["source"]) if path.endswith("/SKILL.md") else data.decode()

    def archived_method(self, suffix):
        path = f"business-skills/zenithjoy/{CONTROLLER}/skills/douyin-leadgen-activity-{suffix}/SKILL.md"
        return subprocess.check_output(
            ["git", "-C", str(ROOT), "show", "071f3d34e5819cbc24fd20a862af4ecfc60eeb30:" + path],
            text=True,
        )

    def test_101_assigns_frozen_inputs_and_routes_failed_checks(self):
        directory = f"{CONTROLLER}/skills/douyin-leadgen-101/"
        body = self.source(directory + "SKILL.md")
        self.assertNotRegex(body, r"(?m)^```(sh|bash|python|javascript)|process\.execPath|/bin/bash|分享图标|播放三角")
        for name, owner in (("authorization", "preflight"), ("exceptions", "collect_videos"),
                            ("cleanup", "cleanup"), ("verification", "verify_final")):
            with self.subTest(name=name):
                relative = "references/" + name + ".md"
                self.assertRegex(body, rf"(?m)^`{owner}`[^\n]*\({re.escape(relative)}\)")
                self.assertIn("    - " + directory + relative + "\n", body.split("\n---\n", 1)[0])
                self.assertTrue(self.source(directory + relative).strip())
        for verdict, action in (("FAIL", "差异"), ("UNKNOWN", "补证"), ("verifier_error", "核验环境")):
            self.assertRegex(body, rf"`{verdict}`[^。]*{action}")
        self.assertRegex(body, r"只有[^。]*本版[^。]*PASS[^。]*completed")

    def test_discovery_link_authority_before_copy(self):
        for name in ("101/references/authorization.md", "activity-101-collect-videos/SKILL.md"):
            method = self.source(f"{CONTROLLER}/skills/douyin-leadgen-{name}")
            with self.subTest(name=name):
                gate = method.partition("复制前")[2].split("\n", 1)[0]
                for term in ("规范链接", "原生粘贴", "HTTPS HEAD", "不复制"):
                    self.assertIn(term, gate)

    def test_discovery_blocked_receipt(self):
        workflow = self.source(f"{CONTROLLER}/skills/douyin-leadgen-101/SKILL.md")
        self.assertIn("空 `outputs` 不进入 `deliveries`", workflow)
        sample = json.loads(workflow.split("```jsonl\n", 1)[1].split("\n```", 1)[0])
        self.assertEqual(sample["status"], "needs_review")
        self.assertEqual(sample["deliveries"], [])
        self.assertTrue(sample["evidence"][0]["ref"])

    def test_inbox_independent_window_before_acquire(self):
        workflow = self.source(f"{CONTROLLER}/skills/douyin-leadgen-105/SKILL.md")
        gate = workflow.split("## 领锁前核验发送凭据")[1].split("## 委派前")[0]
        for term in ("confirmed_watermark", "sample_until", "授权有效期", "不申请锁"):
            with self.subTest(term=term):
                self.assertIn(term, gate)

    def test_partial_deliveries_preserve_only_verified_nonempty_outputs(self):
        for name in ("102", "103", "104-readonly"):
            with self.subTest(name=name):
                flow = self.source(f"{CONTROLLER}/skills/douyin-leadgen-{name}/SKILL.md")
                self.assertTrue("空 `outputs` 不进入 `deliveries`" in flow)
                self.assertTrue("`deliveries: []`" in flow)
                self.assertTrue("不得报成功" in flow)

    def test_readonly_cleanup_matches_registered_metrics(self):
        directory = f"{CONTROLLER}/skills/douyin-leadgen-104-readonly"
        flow = self.source(f"{directory}/SKILL.md")
        methods = json.loads(self.source(f"{directory}/references/activity-methods.json"))
        self.assertEqual([row["activity_ref"].split(".")[-1] for row in methods["activities"]],
                         ["preflight", "cleanup"])
        cleanup = self.source(methods["activities"][-1]["skill_path"])
        for method in (cleanup, flow):
            metrics = re.search(r"outputs.Run.metrics=(\{[^}]+\})", method)
            self.assertIsNotNone(metrics)
            self.assertEqual(json.loads(metrics[1]), {"held": False, "sent": False, "written": False})

    def test_reuse_boundaries_in_frozen_methods(self):
        methods = set()
        for number in range(101, 106):
            directory = f"{CONTROLLER}/skills/douyin-leadgen-{number}"
            flow = self.source(f"{directory}/SKILL.md")
            with self.subTest(workflow=number):
                for term in ("实载", "整单", "每次成功", "未登记", "UNKNOWN"):
                    self.assertIn(term, flow)
            index = json.loads(self.source(f"{directory}/references/activity-methods.json"))
            for row in index["activities"]:
                path = row["skill_path"]
                if path in methods:
                    continue
                methods.add(path)
                body = self.source(path)
                with self.subTest(method=path):
                    if number == 105:
                        self.assertNotIn("CECELIA_CAPABILITY_CLI", body)
                        self.assertIn("不推进正式水位", body)
                        continue
                    trial, acceptance = body.split("pending:true", 1)
                    self.assertIn("实载摘要", trial)
                    self.assertIn("另有接纳授权", acceptance.split('CLI" accept', 1)[0])
        self.assertEqual(len(methods), 13)

    def test_discovery_overlapping_screens_and_ambiguous_comment_tree(self):
        catalog = json.loads((ROOT / "shared-capabilities/catalog.json").read_text())

        def batch(activity, capability, data):
            method = self.method(activity)
            declaration = re.search(r'{"shared_capabilities":.*}', method)
            self.assertIn(capability, json.loads(declaration[0])["shared_capabilities"])
            script = ROOT / "shared-capabilities" / capability / "main.py"
            self.assertEqual(hashlib.sha256(script.read_bytes()).hexdigest(),
                             catalog["capabilities"][capability]["sha256"])
            return json.loads(subprocess.check_output(
                [sys.executable, str(script)], input=json.dumps(data), text=True))

        first = batch("101-collect-videos", "records.dedup", {"keys": ["A", "B"], "known": ["B"]})
        second = batch("101-collect-videos", "records.dedup", {"keys": ["B", "C", "A"], "known": ["B", "A"]})
        self.assertEqual(first, {"fresh": [0], "duplicates": [1]})
        self.assertEqual(second, {"fresh": [1], "duplicates": [0, 2]})
        tree = '<hierarchy>' + '<node text="甲" bounds="[0,0][8,10]"/>' * 2 + '</hierarchy>'
        result = batch("102-collection", "android.ui-tree",
                       {"xml": tree, "labels": ["甲"], "screen": [8, 10]})
        self.assertEqual(result["matches"]["甲"], {"count": 2, "center": None})

    def test_frozen_batch_inputs_reach_the_registered_methods(self):
        cases = {
            101: ("collect_videos", ("target_new", "max_attempts", "max_screens", "actual_new")),
            102: ("collection", ("comment_limit", "task_sample.target", "同源、同值", "不相等均在首次派发前退回",
                                 "不得提高小任务上限", "待核也占额度", "不能报采样完成")),
            103: ("scoring", ("check_limit", "committed_partial_ids", "单个", "不接受批量 ID", "排除和未决也计入")),
            104: ("preflight", ("check_limit", "read_only=true", "handoff_limit=1", "不认领",
                                "不发送、不写回", "首张合格即停")),
        }
        for number, (key, required) in cases.items():
            prefix = f"{CONTROLLER}/skills/douyin-leadgen-{number}/"
            flow = self.source(prefix + "SKILL.md")
            index = json.loads(self.source(prefix + "references/activity-methods.json"))
            activity, = (row for row in index["activities"]
                         if row["activity_ref"] == f'{index["workflow_key"]}.{key}')
            method = self.source(activity["skill_path"])
            for body in (flow, method):
                with self.subTest(number=number, entry=body.splitlines()[1]):
                    for term in (*required, "停止原因", "不设默认", "派发前退回"):
                        self.assertIn(term, body)
                    self.assertNotRegex(body, r"默认\s*\d+\s*(词|条|张)|数量缺失先从")
            with self.subTest(number=number):
                rows = re.findall(r"^\| (\d+) \| (\d+) \| (\d+) \| (\d+) \| (\w+) \|$", method, re.M)
                limits = [5, 10, 20]
                if number == 104:
                    doc = json.loads((ROOT / "distribution/workflows/douyin_lead_outreach.json").read_text())
                    scope = doc["runtime"]["input_schema"]["properties"]["business"]["properties"]["scope"]
                    limit = scope["properties"]["check_limit"]["const"]
                    readonly = self.source(f"{CONTROLLER}/skills/douyin-leadgen-104-readonly/SKILL.md")
                    for text in (readonly, method):
                        self.assertIn(f"check_limit={limit}", text)
                    limits = [limit] * 3
                self.assertEqual([int(row[0]) for row in rows], limits)
                for limit, first, second, actual, reason in rows:
                    cap, a, b, count = map(int, (limit, first, second, actual))
                    if number == 101:
                        self.assertLessEqual(count, cap)
                        self.assertEqual(count, a - b)
                        self.assertEqual(reason, "达到目标" if count == cap else "屏数用尽")
                    elif number == 102:
                        self.assertLessEqual(a, cap)
                        self.assertEqual(count, a - b)
                        self.assertEqual(reason, "quota_reached" if count == cap else "partial")
                    elif number == 103:
                        self.assertLessEqual(a, cap)
                        self.assertEqual(count, a - b)
                        self.assertEqual(reason, "检查到限" if a == cap else "队列不足")
                    else:
                        self.assertLessEqual(a, cap)
                        self.assertEqual(b, 0)
                        self.assertIn(count, (0, 1))
                        if count:
                            self.assertEqual(reason, "首张合格")
                        else:
                            self.assertEqual(reason, "检查到限" if a == cap else "队列不足")

    def test_only_workflow_and_activity_instructions_are_distributed(self):
        for number in range(101, 105):
            prefix = f"{CONTROLLER}/skills/douyin-leadgen-{number}/"
            released = {path.removeprefix(prefix) for path in FILES if path.startswith(prefix)}
            with self.subTest(number=number):
                expected = {"SKILL.md", "references/activity-methods.json"}
                if number == 101:
                    expected.update(f"references/{name}.md" for name in
                                    ("authorization", "exceptions", "cleanup", "verification"))
                else:
                    expected.update("references/" + key + ".md" for key in {
                        102: ("inputs", "leases", "verification", "qualification", "handoff", "receipt"),
                        103: ("inputs", "sources", "receipt", "verification", "handoff"),
                        104: ("evidence", "resources", "verification", "handoff"),
                    }[number])
                self.assertEqual(released, expected)
                self.source(prefix + "SKILL.md")
                # 手机发布入口只解析索引原文，附件不能补齐缺失的章节。
                body = (ROOT / FILES[prefix + "SKILL.md"]["source"]).read_text()
                sections = ["通用底座 1.0", "合同、执行提案与独立验收", "活动组织", "输入与交接", "实现与状态", "宿主恢复能力声明"]
                if number != 104:
                    sections.append("工作流之间的异步交接")
                self.assertCountEqual(re.findall(r"^## (.+)$", body, re.M), sections)
                index = json.loads(self.source(prefix + "references/activity-methods.json"))
                for row in index["activities"]:
                    name = row["skill_name"].removeprefix("douyin-leadgen-activity-")
                    expected = ["执行上下文与工具边界", "现场执行", "输入与交付", "操作", "成功条件", "副作用", "结果与验收"]
                    if name != "102-preflight":
                        expected.extend(("合同、执行提案与独立验收", "宿主恢复能力声明"))
                    if name in ("101-collect-videos", "102-cleanup", "102-collection", "102-dedup",
                                "102-qualification", "104-preflight", "104-cleanup"):
                        expected.append("通用底座 1.0 直连设备")
                    self.assertCountEqual(re.findall(r"^## (.+)$", self.source(row["skill_path"]), re.M), expected, name)
                self.assertNotIn(SHARED_REFERENCE, body)
                for requirement in ("主 Agent", "子 Agent", "现场", "不调用自写业务脚本"):
                    self.assertIn(requirement, body)
        for path in FILES:
            if path.startswith(f"{CONTROLLER}/skills/douyin-leadgen-activity-"):
                self.assertTrue(path.endswith("/SKILL.md"), path)
                self.assertIn("不调用自写业务脚本", self.source(path))

    def test_native_client_boundaries_in_each_distributed_method(self):
        methods = [path for path in FILES if re.fullmatch(
            rf"{CONTROLLER}/(?:skills/douyin-leadgen-(?:10[1-4]|activity-10[1-4]-.+)|"
            r"commander/skills/wf-douyin_(?:comment_scoring|lead_outreach|video_discovery|video_processing))/SKILL.md", path)]
        self.assertEqual(len(methods), 20)
        for path in methods:
            with self.subTest(path=path):
                body = self.source(path)
                for token in ("客户端进程内", "连接串", "原生异常", "不调用业务服务", "参数化", "独立读回"):
                    self.assertIn(token, body, f"{path} 缺少 {token}")
                self.assertNotRegex(body, r"record_(read|insert|update)")

    def test_103_preserves_audit_without_embedding_it_in_the_result(self):
        cases = {
            "103": ("32768 字节", "UTF-8", "精简交件", "不得重跑业务", "needs_review"),
            "activity-103-scoring": ("完整审计", "不内嵌", "model_audit.company", "model_audit.material", "score_sha256"),
            "activity-103-mark-leads": ("不内嵌", "payload_sha256", "fields_sha256", "原件引用"),
        }
        for suffix, requirements in cases.items():
            body = self.source(f"{CONTROLLER}/skills/douyin-leadgen-{suffix}/SKILL.md")
            for token in requirements:
                with self.subTest(skill=suffix, requirement=token):
                    self.assertTrue(token in body, token)

    def test_profile_reopen_and_order_delivery_evidence(self):
        cases = {
            "102-collection": ("最多尝试 3 次", "重开动作回执", "完整 HTTPS 链接", "文件时间", "不得入库"),
            "103-scoring": ("重开动作回执", "文件时间", "不得新增评分"),
            "103-mark-leads": ("重开动作回执", "文件时间", "strategic-decisions", "payload.qualification",
                               "outreach-order-locks", "owner.json", "flock", "持锁后", "不重发"),
        }
        for suffix, requirements in cases.items():
            body = self.method(suffix)
            for item in (*requirements, "执行时间、完整 HTTPS 链接、设备标识和成功结果", "原页面切回前台"):
                with self.subTest(skill=suffix, item=item):
                    self.assertIn(item, body, f"{suffix} 缺少 {item}")

    def test_scoring_checks_reopen_before_sample_specific_steps(self):
        common, separator, _ = self.method("103-scoring").partition("仅对 `committed_partial_ids`")
        self.assertTrue(separator)
        self.assertIn("重开动作回执本身须同时载明", common)

    def test_103_restricted_mark_leads(self):
        method = self.method("103-mark-leads")
        flow = self.source(f"{CONTROLLER}/skills/douyin-leadgen-103/SKILL.md")
        columns = {
            "leadgen_leads": "line_key nickname douyin_id profile_url comment_body source_video ai_judgment_reason",
            "leadgen_bridge_outbox": "line_key comment_id lead_id run_tag source_run payload payload_sha256 qualification_status",
        }
        self.assertNotIn("zenithjoy.leadgen_bridge_outbox", method)
        for view, allowed in columns.items():
            row, = re.findall(rf"^\| `{view}` \| `([a-z0-9_, ]+)` \|$", method, re.M)
            self.assertCountEqual(row.split(", "), allowed.split())
        for term in ("has_column_privilege", "RETURNING id", "数据库生成", "不得绕过视图",
                     "真实 lead_id", "结果未知只对账", "确认未提交", "不重复计数"):
            self.assertIn(term, method)
        for term in ("列级权限", "表级", "确认未提交", "结果未知只对账", "不重复评分", "外部配送须另有授权"):
            self.assertIn(term, flow)

    def test_mark_leads_contract_has_no_nested_headings(self):
        body = self.method("103-mark-leads")
        self.assertNotRegex(body, r"(?m)^#{3,6} ")

    def test_production_handoffs_are_in_frozen_methods(self):
        cases = {
            "102-qualification": ("provider_env_files", "DashScope", "原生时间", "同目录"),
            "102-collection": ("dedup_key", "前20字", "line_key", "昵称|抖音号|"),
            "103-mark-leads": ("合规核验状态", "[103 bridge:", "payload_sha256", "原表", "未授权"),
        }
        for suffix, expected in cases.items():
            with self.subTest(method=suffix):
                body = self.method(suffix)
                for term in expected:
                    self.assertIn(term, body, f"{suffix} 缺少 {term}")

    def test_both_device_users_read_the_same_preflight_evidence(self):
        for role in ("local_acquire", "central_acquire"):
            for key in ("preflight", "cleanup"):
                with self.subTest(key=key, role=role):
                    self.assertIn("evidence.handoff." + role, self.method("102-" + key))

    def test_claim_reference_is_shared_by_the_distributed_pair(self):
        producer = self.method("102-dedup")
        consumer = self.method("102-qualification")
        reference = "evidence.claim.readback"
        self.assertIn(reference, consumer)
        self.assertIn(reference, producer)
        for method in (producer, consumer):
            with self.subTest(method=method.splitlines()[1]):
                self.assertIn("相对路径", method)
                self.assertIn("角色", method)
                self.assertNotIn("证据另放 handoff", method)

    def test_continuous_native_evidence_for_dedup_collection_and_scoring(self):
        for token in ("同一 VID", "作者主页", "受影响行数", "防并发"):
            self.assertIn(token, self.method("102-dedup"), f"判重缺少 {token}")
        for suffix in ("102-collection", "103-scoring", "103-mark-leads"):
            with self.subTest(suffix=suffix):
                body = self.method(suffix)
                for token in ("点击前", "行位置", "动作回执", "时间", "返回同一 VID", "原件", "原采集"):
                    self.assertIn(token, body, f"{suffix} 缺少 {token}")

    def test_delivery_paths_match_the_activity_index(self):
        for number, excluded in [(102, set()), (104, {"send_dm", "write_back"})]:
            with self.subTest(number=number):
                index = json.loads(self.source(f"{CONTROLLER}/skills/douyin-leadgen-{number}/references/activity-methods.json"))
                full = [a["activity_ref"].split(".")[-1] for a in index["activities"]]
                body = self.source(f"{CONTROLLER}/skills/douyin-leadgen-{number}/SKILL.md")
                paths = re.findall(r"`([a-z_]+(?: → [a-z_]+)+)`", body)
                expected = [full, [k for k in full if k not in excluded]] if excluded else [full]
                self.assertEqual([p.split(" → ") for p in paths], expected)
                self.assertNotIn("只有交件覆盖本次合同的全部 Activity", body)
                self.assertRegex(body, r"受信宿主.*冻结范围.*独立复核")
                self.assertRegex(body, r"缺证.*全量.*needs_review")

    def test_unknown_is_not_rejected(self):
        self.assertRegex(self.source(f"{CONTROLLER}/skills/douyin-leadgen-102/SKILL.md"), r"逐 VID.*持久判定.*全部.*rejected.*unknown.*不得")
        for body in (self.source(f"{CONTROLLER}/skills/douyin-leadgen-102/SKILL.md"), self.method("102-collection")):
            for field in ("collection", "Comment", "Video", "video_id", "judgment_status", "rejected", "独立", "不送 103"):
                self.assertIn(field, body)

    def test_single_video_scope_and_disjoint_exclusions(self):
        flow = self.source(f"{CONTROLLER}/skills/douyin-leadgen-102/SKILL.md")
        self.assertIn("scope.video_ids", flow)
        self.assertIn("单 VID", flow)
        for body in (flow, self.method("102-collection")):
            self.assertIn("互斥", body)
            self.assertIn("exclusions", body)
            self.assertRegex(body, r"A.*历史排除.*B.*rejected.*Video.*B")

    def test_same_workflow_readonly_index(self):
        prefix = f"{CONTROLLER}/skills/douyin-leadgen-104"
        full = json.loads(self.source(prefix + "/references/activity-methods.json"))
        readonly = json.loads(self.source(prefix + "-readonly/references/activity-methods.json"))
        self.assertEqual(readonly["workflow_key"], full["workflow_key"])
        self.assertEqual(readonly["activities"], [full["activities"][0], full["activities"][-1]])
        def check_version(text, minimum):
            value, = re.findall(r"^  version: (\d+\.\d+\.\d+)$", text.split("\n---\n", 1)[0], re.M)
            self.assertGreaterEqual(tuple(map(int, value.split("."))), tuple(map(int, minimum.split("."))))

        check_version(self.source(prefix + "-readonly/SKILL.md"), "0.15.0")
        for suffix, version, activity_version in [
            ("104-preflight","1.10.0","5.3.12"), ("104-cleanup","0.11.0","3.5.11"),
            ("102-collection","0.13.1","2.8.21"), ("102-qualification","0.12.6","3.6.22")
        ]:
            check_version(self.method(suffix), version)
            self.assertEqual(re.findall(r"^  activity_version: (\S+)$", self.method(suffix), re.M), [activity_version])
        for token in ("runtime_config", "created_at", "payload", "同公司", "空队列",
                      "zenithjoy.yuesheng_outreach_queue_readonly", "qualification_status", "不补读底表"):
            self.assertIn(token, self.method("104-preflight"))
        for token in ("SeekBar", "STOPPED/0", "中间轮"):
            self.assertIn(token, self.method("102-qualification"))
        for token in ("evidence.run", "scope", "qualification", "readback"):
            self.assertIn(token, self.method("102-collection"))

    def test_all_excluded_keeps_real_readbacks(self):
        for step in ("dedup", "qualification", "collection"):
            body = self.method("102-" + step)
            for field in ("历史全部排除", "excluded_count", "eligible_count", "exclusions", "done", "不送 103"):
                self.assertIn(field, body)
        self.assertNotIn("empty/skipped", self.method("102-dedup"))
        self.assertRegex(self.method("104-preflight"), r"unresolved > 0.*保留证据.*needs_review")
        self.assertNotIn("判为 empty，流程进 cleanup", self.method("102-qualification"))
        self.assertIn("activity_version: 3.3.20", self.method("102-dedup"))

    def test_read_only_metrics(self):
        for step, fields in [
            ("preflight", ("checked", "excluded", "unresolved", "unchecked", "candidate_count", "stop_reason")),
            ("cleanup", ("held", "sent", "written")),
        ]:
            for field in fields:
                self.assertIn(field, self.method("104-" + step))

    def test_read_only_does_not_launch_contact_or_acquire_for_evidence(self):
        self.assertRegex(self.source(f"{CONTROLLER}/skills/douyin-leadgen-104/SKILL.md"), r"只读.*不启动.*send_dm.*write_back")
        self.assertIn("残缺 preflight", self.source(f"{CONTROLLER}/skills/douyin-leadgen-104/SKILL.md"))
        for step in ("preflight", "cleanup"):
            with self.subTest(step=step):
                before_device = self.method("104-" + step).split("## 通用底座")[0]
                self.assertRegex(before_device, r"只读.*不触机.*不领锁.*不写回")

    def test_workflow_deliveries_use_contract_keys_and_bounded_evidence(self):
        for number in range(101, 105):
            with self.subTest(number=number):
                body = self.source(f"{CONTROLLER}/skills/douyin-leadgen-{number}/SKILL.md")
                for rule in ("deliveries[].activity_key", "activities[].key", "短名", "不得用 `activity_ref`",
                             "最多 24 条", "仅含非空 `ref`", "500 字", "1–2000 字"):
                    self.assertIn(rule, body, f"{number} 缺少 {rule}")

    def test_qualification_accepts_audio_without_video_frames(self):
        method = self.method("102-qualification")
        self.assertNotRegex(method, "对应画面|校准画面|画面回到起点|对照原图、转写")
        for evidence in ("无需视频帧", "连续音轨", "有效播放时长", "断音", "转写原文"):
            self.assertIn(evidence, method)

    def test_cloud_recorder_keeps_managed_adb_and_forward_only(self):
        method = self.method("102-qualification")
        for token in ("--force-adb-forward", "禁止回退到 reverse", "--audio-codec=flac",
                      "--no-audio-playback", "--require-audio", ".mka", "adb start-server",
                      "受管进程", "原端口", "仅停止本单录音", "不改密钥"):
            with self.subTest(token=token):
                self.assertIn(token, method)
        self.assertNotIn("--no-adb-start-server", method)

    def test_qualification_uses_native_speed_and_only_playback_audio(self):
        method = self.method("102-qualification")
        for token in ("抖音原生", "1.5 倍", "恢复原倍速", "--no-video", "--no-window",
                      "--no-control", "--audio-source=playback", "原生进度", "无视频流",
                      "pcm_s16le", "16000", "百炼", "qwen-audio-3.0-asr-flash",
                      "request_id", "不代签", "unknown", "3.3.4", "DYLD_LIBRARY_PATH",
                      "SCRCPY_SERVER_PATH", "仅对本次录音进程", "完整中间轮",
                      "下一轮开声", "先验切片", "同一原件重新切片"):
            with self.subTest(token=token):
                self.assertIn(token, method)
        self.assertNotRegex(method, "原录像|五帧|签章且无|画面覆盖|音视频轨")

    def test_leadgen_runtime_methods_do_not_depend_on_retired_execution(self):
        workflow_names = {f"douyin-leadgen-{number}" for number in range(101, 105)}
        prefix = f"{CONTROLLER}/skills/"
        retired = re.compile(
            r"FOUNDATION_BUSINESS_SOCKET|/business\b|submit_outreach_action|tap-evidence|"
            r"record_read|record_insert|record_update|company_snapshot|outbox_fields|outbox_deliver|"
            r"foundation-managed-resources|capture_adb_original|capture_audio_original|native-business-cli\.mjs|registered-activity-runner"
        )
        workflow_paths = []
        activity_paths = []
        for path in FILES:
            if not path.startswith(prefix) or not path.endswith("/SKILL.md"):
                continue
            name = path.removeprefix(prefix).split("/", 1)[0]
            if name in workflow_names:
                self.assertNotIn(f"{prefix}{name}/references/runtime-calls.json", FILES)
                workflow_paths.append(path)
            if re.fullmatch(r"douyin-leadgen-activity-10[1-4]-.+", name):
                activity_paths.append(path)
        self.assertEqual(len(workflow_paths), 4)
        self.assertEqual(len(activity_paths), 12)

        skill_directories = {path.rsplit('/', 1)[0] for path in workflow_paths + activity_paths}
        package_paths = [path for path in FILES if any(
            path.startswith(directory + '/') for directory in skill_directories
        )]
        for path in package_paths:
            with self.subTest(path=path):
                self.assertIn(Path(path).suffix, {'.md', '.json'})
                self.assertEqual(FILES[path]['mode'], '100644')
                self.assertNotIn(Path(path).name, {'runtime-calls.json', 'maintenance-scopes.md'})

        violations = []
        for path in sorted(package_paths):
            content = self.source(path)
            for number, line in enumerate(content.splitlines(), 1):
                matches = sorted(set(retired.findall(line)))
                if matches:
                    violations.append(f"{path}:{number}: {', '.join(matches)}")
        self.assertFalse(violations, "发布文件仍引用专用执行层：\n" + "\n".join(violations))

    def test_discovery_preserves_original_evidence_and_provenance(self):
        method = self.method("101-collect-videos")
        self.assertIn("`discovery_metrics` 只填 Agent 现场看到的指标原文、解析值和分档", method)
        self.assertIn("独立的 `evidence` 引用", method)
        self.assertIn("禁止猜值或自行填写系统签名", method)
        self.assertIn("按同一 VID 确认没有产生写入", method)

    def test_discovery_filter_receipt_uses_terminal_path(self):
        body = self.archived_method("101-collect-videos")
        for field in ("filters_receipt", "control_receipt", "state=terminal", "action_name", "path"):
            self.assertIn(field, body)

    def method(self, suffix):
        return self.source(f"{CONTROLLER}/skills/douyin-leadgen-activity-{suffix}/SKILL.md")

    def test_exact_score_readback_in_distributed_method(self):
        block = re.search(r"^```sh\n(jq -se --slurpfile order .*?)\n```$",
                          self.method("103-scoring"), re.S | re.M)
        self.assertIsNotNone(block)
        args = shlex.split(block[1])
        self.assertEqual(args[:-1], ["jq", "-se", "--slurpfile", "order", "../frozen/workflow-run-input.json"])
        resources = dict(tenant_id="t", company_id="c")
        scope = dict(input_mode="committed_partial_ids", comment_ids=["record"], sources={"record": "collection"})
        order = dict(task_id="task", run_id="score", resources=resources, input=dict(business=dict(scope=scope)))
        identity = dict(task_id="task", run_id="score", activity_key="scoring", action_id="a", tool_action="submit-score")
        audit = dict(agent_identity=identity, provider="codex", policy_reference_mode="frozen-fields-v1")
        config = dict(resources, run_id="score", score_sha256="a"*64, model_audit=audit)
        origin = dict(resources, run="collection", task_id="original")
        row = dict(id="record", harvest_batch="collection", recipient_evidence=dict(scope=origin),
                   judgment_config=config)
        with tempfile.TemporaryDirectory() as tmp:
            work = Path(tmp) / "workspace"
            work.mkdir()
            (work.parent / "frozen").mkdir()
            (work / args[-2]).write_text(json.dumps(order))

            def check(expected, count=1):
                out = subprocess.run(args, input=(json.dumps(row)+"\n")*count, capture_output=True, text=True, cwd=work)
                self.assertEqual(out.returncode, 0 if expected else 1, out.stderr)
                self.assertEqual(out.stdout.strip(), json.dumps(expected))

            check(True)
            check(False, 0)
            check(False, 2)
            for prior, expected in (({"record": "other"}, False), ({}, False), ({"record": "original"}, True)):
                scope["source_tasks"] = prior
                (work / args[-2]).write_text(json.dumps(order))
                with self.subTest(source=prior):
                    check(expected)
            for target, key, value in ((row, "id", "alien"), (row, "harvest_batch", "other"),
                                       (origin, "run", "other"), (origin, "task_id", "alien"),
                                       (origin, "tenant_id", "other"),
                                       (config, "company_id", "else"),
                                       (config, "score_sha256", None), (config, "score_sha256", "a"*64+"\n"),
                                       (config, "run_id", "collection"), (identity, "activity_key", "collection"),
                                       (identity, "action_id", None), (identity, "tool_action", ""),
                                       (identity, "task_id", "old"), (identity, "run_id", "other"),
                                       (audit, "provider", "other"), (audit, "policy_reference_mode", "unknown"),
                                       (audit, "agent_identity", None), (row["recipient_evidence"], "scope", {})):
                saved, target[key] = target[key], value
                with self.subTest(field=key, value=value):
                    check(False)
                target[key] = saved
            check(True)

    def test_discovery_uses_the_same_frozen_attempt_limit_from_registered_inputs(self):
        method = self.archived_method("101-collect-videos")
        self.assertIn("当前注册入口从 `context.business` 读取配额", method)
        self.assertIn("首屏卡片多于 N 时仍只尝试前 N 个原槽位", method)
        self.assertIn("超额零候选动作", method)
        self.assertIn("旧合同的运行继续从 `Run.discovery_input` 读取原 schema1 或 schema2", method)
        self.assertIn("混用两种模式时，在打开候选前停止", method)

    def test_preflight_keeps_navigating_from_the_observed_search_page(self):
        method = self.method("102-preflight")
        for token in ("只收起键盘", "页内唯一返回控件", "input tap", "一次点击",
                      "新页面", "原绝对截止", "完整抖音号"):
            with self.subTest(token=token):
                self.assertIn(token, method)

    def test_native_preflight_uses_the_frozen_assignment_and_shared_lease(self):
        method = self.method("102-preflight")
        for token in ("workflow-run-input.json", "managed-device-assignment/v1", "source_sha256",
                      "task_id", "run_id", "tenant_id", "company_id", "binding_key", "adb_serial",
                      "/api/brain/device-locks/acquire", "lease_version", "expected_lease_version",
                      "lock-status", "lock-acquire-new", "lock-release-exact", "registered-<run_id>",
                      "uiautomator dump", "screencap -p", "input tap", "新页面",
                      "evidence.run", "相对路径", "唯一清理责任人", "handoff.local_acquire",
                      "handoff.central_acquire", "不能降级为只凭 owner 释放"):
            with self.subTest(token=token):
                self.assertIn(token, method)
        for first, second in (("device-locks/acquire", "lock-acquire-new"),
                              ("lock-acquire-new", "get-state"),
                              ("uiautomator dump", "screencap -p"),
                              ("screencap -p", "input tap")):
            self.assertLess(method.index(first), method.index(second))
        for retired in ("本 Activity 工具清单", "run_read_fact", "host_receipt_dir",
                        "phone_preflight", "phone_tree", "phone_screenshot", "visual_observe"):
            with self.subTest(retired=retired):
                self.assertNotIn(retired, method)

    def test_native_cleanup_releases_only_the_preflight_owner_and_version(self):
        method = self.method("102-cleanup")
        native = method.split("## 通用底座 1.0 直连设备", 1)[1].split("\n## ", 1)[0]
        for token in ("workflow-run-input.json", "managed-device-assignment/v1",
                      "handoff.local_acquire", "handoff.central_acquire", "registered-<run_id>",
                      "source_sha256", "只读核对", "确证本轮未曾占用", "不操作 ADB",
                      "owner 或版本不符", "在途或结果未知", "lock-status", "lock-release-exact",
                      "expected_lease_version", "版本不匹配（409）", "原始释放回执",
                      "video_release", "video_readback", "不降级为只凭 owner 释放"):
            with self.subTest(token=token):
                self.assertIn(token, native)
        for obsolete in ("run_read_fact", "phone_release", "host_receipt_dir", "lease_release"):
            self.assertNotIn(obsolete, native)
        self.assertLess(native.index("owner 或版本不符"), native.index("lock-release-exact"))
        self.assertLess(native.index("lock-release-exact"), native.index("expected_lease_version"))
        self.assertNotIn("已注册旧版", method)
        self.assertIn("phone_release", self.archived_method("102-cleanup"))

    def test_native_shared_methods_keep_the_distributed_method_structure(self):
        for suffix in ("102-preflight", "102-cleanup"):
            method = self.method(suffix)
            for section in ("执行上下文与工具边界", "输入与交付", "操作", "成功条件", "副作用", "结果与验收"):
                with self.subTest(method=suffix, section=section):
                    self.assertIn("## " + section + "\n", method)

    def test_visual_proofs_belong_to_their_original_screenshot(self):
        discovery = self.archived_method("101-collect-videos")
        for token in ("visual_observe", "当步原图", "原图与该次观测分别归档",
                      "粘贴前空输入框", "粘贴后实际链接", "share_screenshot",
                      "likes、comment_total", "页面指标的原文"):
            self.assertIn(token, discovery)
        qualification = self.archived_method("102-qualification")
        for token in ("visual_observe", "image_action", "observations", "share_bounds",
                      "copy_bounds", "search_value", "EMPTY_FIELD", "search_bounds"):
            self.assertIn(token, qualification)

    def test_discovery_accepts_only_current_native_self_copy_and_keeps_proof_chain(self):
        method = self.archived_method("101-collect-videos")
        for token in ("「复制链接」或「分享链接」", "唯一自复制入口", "image(block)",
                      "链接已复制成功", "复制成功的原始截图", "缺少明确复制确认",
                      "多个候选控件", "前一动作结果未知", "微信、QQ、联系人",
                      "粘贴前空输入框", "同一未提交的聚焦输入框",
                      "www.iesdouyin.com/share/video/<VID>/", "https://www.douyin.com/video/<VID>",
                      "同一 VID 重新打开"):
            with self.subTest(token=token):
                self.assertIn(token, method)

    def test_video_and_profile_copy_keep_the_origin_page(self):
        for activity, origin in (("dedup", "视频详情"), ("qualification", "视频详情"),
                                 ("collection", "公开主页")):
            with self.subTest(activity=activity):
                method = self.source(f"{CONTROLLER}/skills/douyin-leadgen-activity-102-{activity}/SKILL.md")
                self.assertRegex(method, origin + r"[^。]*本页[^。]*搜索入口")
                for term in ("旧词", "禁止清除或粘贴", "占位", "不提交", "本轮草稿", "核空"):
                    self.assertIn(term, method)
                if activity == "qualification":
                    self.assertIn("已核且连续时不重复取链", method)

    def test_dedup_preserves_copy_and_proves_the_editor_after_scan_interruptions(self):
        method = self.archived_method("102-dedup")
        steps = method.split("**粘贴取证的搜索编辑框**", 1)
        self.assertEqual(len(steps), 2)
        instructions = steps[1].split("\n\n", 1)[1].split("\n\n", 1)[0]
        for token in ("扫码入口不能当作清除控件", "不授予扫码或相机权限",
                      "关闭后重新观察", "归属该编辑框的清除控件",
                      "没有明确的清除控件", "不重复打开分享面板",
                      "同一编辑框为空且聚焦", "`paste_before`",
                      "`phone_paste` 一次", "同一编辑框", "不提交搜索"):
            with self.subTest(token=token):
                self.assertIn(token, instructions)
        self.assertLess(instructions.index("`paste_before`"), instructions.index("`phone_paste`"))
        self.assertLess(instructions.index("`phone_paste`"), instructions.index("`paste_after`"))

    def test_dedup_reads_a_fresh_frame_when_the_focused_tree_cannot_distinguish_a_hint(self):
        method = self.archived_method("102-dedup")
        instructions = method.split("**粘贴取证的搜索编辑框**", 1)[1]
        instructions = instructions.split("\n\n使用获授的 `record_read`", 1)[0]
        ordered = ("EditText.text", "聚焦后的当前", "`phone_screenshot`", "`visual_observe`",
                   '`["search_value","search_bounds"]`', "`EMPTY_FIELD`",
                   "`paste_visual`", "`phone_paste` 一次", "`paste_after`")
        missing = [token for token in ordered if token not in instructions]
        self.assertEqual(missing, [])
        indices = [instructions.index(token) for token in ordered]
        self.assertEqual(indices, sorted(indices))
        self.assertIn("聚焦前的截图不能替代", instructions)

    def test_discovery_procedure_keeps_release_admission_section_structure(self):
        method = self.method("101-collect-videos")
        self.assertNotRegex(method, r"(?m)^#{3,6} ")
        self.assertIn("**原生分享面板取链**", method)

    def test_qualification_binds_in_recording_screenshot_and_five_coverage_frames(self):
        method = self.archived_method("102-qualification")
        for token in ("phone_record_frame", "coverage", "label, frame_action, observation_action",
                      "原生总时长", "真实解码 PTS", "五个有序原帧", "独立观察逐张认出播放状态和画面",
                      "缺失的时码保留 null", "不得用录像 PTS 充当屏幕数字"):
            self.assertIn(token, method)

    def test_qualification_agent_controls_recording_and_waits(self):
        method = self.method("102-qualification")
        self.assertIn("自行决定调用方式、开始时机、启动等待和结束条件", method)
        for field in ("recording_path", "audio_path", "两份 SHA256", "duration_seconds"):
            self.assertIn(field, method)
        for host_process_operation in ("capture_audio_original", "SIGINT", "--no-window --no-playback"):
            self.assertNotIn(host_process_operation, method)

    def test_outreach_preflight_only_opens_the_bound_self_tab(self):
        method = self.archived_method("104-preflight")
        for token in ("phone_open_self", "phone_tree", "vision_only", "本人主页"):
            self.assertIn(token, method)

    def test_visual_comment_and_outreach_use_registered_evidence(self):
        fields = {
            "102-qualification": ("registered_proof.duration_anchor", "image_action", "observation_action", "qualification_coverage_seconds", "scope.qualification_input.coverage.source_duration_display_seconds", "capture_max_seconds", "循环边界或明确播放结束", "发生跳转、暂停、换片", "交 unknown"),
            "102-dedup": ("business.producer_key", "scope.upstream", "UUID"),
            "102-collection": ("record_insert", "profile、panel、returned、reopened", "原件动作名", "当前原图", "同一条评论", "个人主页类型"),
            "104-preflight": ("dm_self_tab_bounds", "image_action", "visual_observe", "phone_open_self"),
            "104-send-dm": ("sender_observation", "dm_page", "douyin_id", "vision_only", "observations", "dm_commit_once", "recipient", "send_bounds", "发前发后原件"),
        }
        for suffix, keys in fields.items():
            for key in keys:
                with self.subTest(suffix=suffix, key=key):
                    self.assertIn(key, self.archived_method(suffix))

    def test_registered_handoff_uses_archivable_scope_role_paths(self):
        for suffix in ("102-cleanup", "104-preflight", "104-send-dm", "104-cleanup"):
            with self.subTest(suffix=suffix):
                method = self.archived_method(suffix)
                for key in ("evidence.run", "host_receipt_dir", "resource_identity_ref",
                            "/response/output/result", "终态", "相对路径"):
                    self.assertIn(key, method)
                self.assertNotIn("证据另放 handoff", method)

    def test_outreach_admission_uses_the_assigned_order_and_approved_message(self):
        method = self.archived_method("104-preflight")
        for token in ("Task/run", "执行机器", "联系规则", "暂停开关", "每日额度", "绑定当前原单的批准正文", "不领单"):
            self.assertIn(token, method)

    def test_only_granted_activities_read_scoped_runtime_facts(self):
        for suffix in ("102-cleanup", "104-preflight", "104-cleanup"):
            method = self.archived_method(suffix)
            for token in ("run_read_fact", '["run.identity"]', "brain.task", "run.progress", "phone_lease",
                          "local_ownership", "central_ownership", "unavailable"):
                self.assertIn(token, method)
        self.assertNotIn("run_read_fact", self.archived_method("104-send-dm"))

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
        preflight = self.method("102-preflight")
        self.assertIn("blocked/tool_unavailable", preflight)
        self.assertIn("未知、在途或尚未发生的动作不算完成证据", preflight)

    def test_native_scoring_uses_frozen_audience_and_verbatim_inputs(self):
        operation = self.method("103-scoring").split("## 操作", 1)[1].split("## 成功条件", 1)[0]
        for token in (
            "评分由当前 Agent", "`policy.references.audiences`", "`audience_id` 取该项的 `id`",
            "同一项 `business_fields` 的逐字片段", "`comment_signal` 引 `comment_body` 的逐字片段",
            "`video_signal` 如填写，只引 `video_title` 的逐字片段", "A 必填，B/C 可以用 JSON `null`",
            "`unrelated_criterion`", "`exclusion_signals`",
        ):
            with self.subTest(token=token):
                self.assertIn(token, operation)

    def test_native_workflows_use_independent_activity_skills_and_current_resources(self):
        for number in (101, 102, 103, 104):
            with self.subTest(workflow=number):
                index = self.source(f"{CONTROLLER}/skills/douyin-leadgen-{number}/SKILL.md")
                native = index.split("## 通用底座 1.0", 1)[1].split("\n## ", 1)[0]
                for required in ("fork_turns=none", "Skill 绝对路径", "workflow-run-input.json", "前序真实交件"):
                    self.assertIn(required, native)
                for obsolete in ("open_adb", "resource_provider", "host_checker", "invoke"):
                    self.assertNotIn(obsolete, native)
                if number == 103:
                    self.assertIn("不占手机", native)
                    self.assertNotIn("uiautomator", native)
                else:
                    self.assertIn("managed-device-assignment/v1", native)
                    operation = self.method("101-collect-videos" if number == 101 else f"{number}-preflight")
                    for required in ("adb -P <adb_port> -s <adb_serial>", "uiautomator dump", "screencap -p"):
                        self.assertIn(required, operation)

    def test_discovery_pool_is_explicit_bounded_and_counts_new_vids(self):
        body = self.method("101-collect-videos")
        for token in ("search_filters.pool", "最多点赞", "内容形式选视频", "零评论不点开",
                      "连续两屏无新卡", "只有新增 VID", "近 30 天", "按屏号和槽位", "max_candidates"):
            self.assertIn(token, body)
        self.assertNotIn("每次唯一关键词、单首屏", body)

    def test_recovery_and_sampling_decisions_in_installed_instructions(self):
        cases = {
            "101": ("已完成的词", "运营分单"),
            "activity-101-collect-videos": ("同公司、同业务线已启用", "未测词", "有效线索数", "缺口除以 0.3 再除以 4 向上取整", "最多 12 词", "近半年", "最多点赞", "地区不限", "首屏 4 张", "重新打开同一关键词"),
            "102": ("主 Agent 复核", "零评论不得进入资格判定", "下一个独立候选"),
            "activity-102-preflight": ("页面评论总量", "已采数量"),
            "activity-102-qualification": ("录音前", "零评论不转写", "百炼", "1.5"),
            "activity-102-collection": ("1–10", "11–100", "连续 2 屏无新增即停", "不当作穷尽", "最多 50 条", "不按昵称去重", "同一评论"),
            "103": ("首个未确认环节", "不重复评分"),
            "activity-103-scoring": ("置信度低于 0.6", "首次提交前", "不默认判 C"),
            "activity-103-mark-leads": ("同人新评论", "重复命中次数", "重复轨迹", "同一评论恢复时不重复计数"),
            "104": ("下一轮", "不自动恢复客户暂停"),
            "activity-104-preflight": ("40 分钟", "排除不可用账号", "连续 3 次", "2 小时"),
            "activity-104-send-dm": ("60–120 秒", "连首次在内最多 10 次", "禁止再次点击", "不代表送达"),
            "activity-104-write-back": ("先查再补一次", "已写成功的一侧只读回"),
        }
        for suffix, phrases in cases.items():
            with self.subTest(skill=suffix):
                installed = self.source(f"{CONTROLLER}/skills/douyin-leadgen-{suffix}/SKILL.md")
                for phrase in phrases:
                    self.assertIn(phrase, installed)

    def test_102_renews_before_collection_and_proves_current_owner(self):
        parent = self.source(f"{CONTROLLER}/skills/douyin-leadgen-102/SKILL.md")
        for phrase in ("交接前和等待期间", "剩余不足 10 分钟", "原判重子 Agent", "从原断点继续"):
            self.assertIn(phrase, parent)
        renewal = self.method("102-dedup").split("同单续期。", 1)[-1].split("\n\n", 1)[0]
        for phrase in ("处理中:<run_id>", "harvest_batch", "原 updated_at", "仍未过期",
                       "只刷新 updated_at", "独立读回", "新时间严格晚于原值",
                       "不盲重试", "过期、换主或归属不明时禁止续期"):
            self.assertIn(phrase, renewal)

    def test_zero_public_comment_total_excluded_before_every_claim_route(self):
        body = self.method("102-dedup")
        before_claim = body.split("用条件 `UPDATE`", 1)[0]
        for phrase in ("page_comment_total", "缓存", "旧库", "直接指定", "不认领、不转写、不采集",
                       "不把已采数当总量", "零评论不能单独作为成功空集", "未知", "同片评论面板", "普通采集 1–500", "深采 >500"):
            self.assertIn(phrase, before_claim)
        self.assertNotIn("普通采集 ≤500", body)

    def test_discovery_requires_current_video_comment_evidence_before_writes(self):
        method = self.method("101-collect-videos")
        gate = method.split("从获授权的数据库核实", 1)[0]
        for phrase in ("同一视频详情的可靠正数", "明确为零或显示「暂无评论」",
                       "只显示「评论」", "数字冲突", "同一视频的评论面板",
                       "先读控件树，信息不足再看当前截图", "真实评论正文",
                       "不能把可见条数当总数", "未核实不入库", "下一个已授权槽位"):
            with self.subTest(phrase=phrase):
                self.assertIn(phrase, gate)
        workflow = self.source(f"{CONTROLLER}/skills/douyin-leadgen-101/SKILL.md")
        for phrase in ("逐条核对有评论的证据", "零条合格不能算目标达成", "不追加候选"):
            self.assertIn(phrase, workflow)

    def test_discovery_native_owns_the_observation_and_requires_readback(self):
        method = self.method("101-collect-videos")
        native = method.split("## 通用底座 1.0 直连设备", 1)[1].split("\n## ", 1)[0]
        for token in ("managed-device-assignment/v1", "adb -P <adb_port> -s <adb_serial>",
                      "uiautomator dump", "screencap -p", "已授权且支持原生粘贴",
                      "(line_key, video_id)", "INSERT", "条件 `UPDATE`", "查同一行"):
            self.assertIn(token, native)
        for token in ("open_adb", "invoke", "observation_receipt"):
            self.assertNotIn(token, native)

    def test_outreach_order_authority_and_recovery(self):
        pre = self.method("104-preflight")
        for term in ("tenant_company_profiles", "company_outreach_settings", "不得把空表当作开启", "明确的本单授权", "managed_action_reservations"):
            self.assertIn(term, pre)
        send = self.method("104-send-dm").split("**原生执行**", 1)[1]
        stages = ["leadgen_bridge_outbox", "leadgen_leads", "条件认领", "独立读回", "prepared",
                  "last_modified_time", "managed_action_reservations", "原子登记一次尝试",
                  "input tap <x> <y>", "发后原件"]
        cursor = 0
        for stage in stages:
            with self.subTest(stage=stage):
                self.assertIn(stage, send[cursor:])
                cursor = send.index(stage, cursor) + len(stage)
        for term in ("任一变化", "截图", "禁止再次点击"):
            self.assertIn(term, send)
        write = self.method("104-write-back")
        for term in ("成功触达", "待确认", "reached_at", "已写成功的一侧只读回"):
            self.assertIn(term, write)
        cleanup = self.method("104-cleanup")
        self.assertIn("不得删除尝试登记", cleanup)
        self.assertIn("本人未准备的认领", cleanup)

    def test_outreach_native_keeps_the_original_order_and_once_only_authority(self):
        for suffix in ("104-preflight", "104-send-dm", "104-write-back", "104-cleanup"):
            source = self.method(suffix)
            sections = ["合同、执行提案与独立验收", "执行上下文与工具边界"]
            if suffix in ("104-preflight", "104-cleanup"):
                sections.append("通用底座 1.0 直连设备")
            sections.extend(("现场执行", "输入与交付", "操作", "成功条件", "副作用", "结果与验收", "宿主恢复能力声明"))
            self.assertEqual(re.findall(r"(?m)^## (.+)$", source), sections)
            self.assertNotRegex(source, r"(?m)^#{3,6} ")
            operation = source.split("## 操作", 1)[1].split("\n## ", 1)[0]
            native = operation.split("**原生执行**", 1)[1].split("**已注册旧版**", 1)[0]
            with self.subTest(method=suffix):
                for obsolete in ("open_adb", "invoke", "host_checker", "dm_commit_once"):
                    self.assertNotIn(obsolete, native)
                if suffix != "104-write-back":
                    for token in ("managed-device-assignment/v1", "adb -P <adb_port> -s <adb_serial>"):
                        self.assertIn(token, native)
                if suffix == "104-send-dm":
                    for token in ("`sender`", "`baseline`", "`draft`", "`recipient`", "`returned`",
                                  "同一待发送原单", "该公司和账号实际共用的额度账",
                                  "本进程首次占有唯一尝试", "新出现且能绑定同一账户", "禁止再次点击"):
                        self.assertIn(token, native)
                    tap = "adb -P <adb_port> -s <adb_serial> shell -T input tap <x> <y>"
                    self.assertEqual(native.count(tap), 1)
                    self.assertLess(native.index("原子登记一次尝试"), native.index(tap))
                    self.assertLess(native.index(tap), native.index("发后原件"))


    def test_native_102_claim_is_conditional_and_reads_back_after_uncertainty(self):
        source = self.method("102-dedup")
        for token in ("原处理状态", "资格状态", "原批次", "本轮剩余时间内",
                      "同一事务中核租约", "只接受恰好一行生效",
                      "每个 VID 的认领条件更新只提交一次", "超时、空回包或冲突时先独立读取同一 VID",
                      "不重发认领"):
            with self.subTest(token=token):
                self.assertIn(token, source)
        self.assertLess(source.index("条件 `UPDATE`"), source.index("独立 `SELECT`"))

    def test_native_102_reads_immutable_inputs_without_parent_rollout(self):
        index = self.source(f"{CONTROLLER}/skills/douyin-leadgen-102/SKILL.md")
        native = index.split("## 通用底座 1.0", 1)[1].split("\n## ", 1)[0]
        for token in ("fork_turns=none", "Skill 绝对路径", "workflow-run-input.json",
                      "前序真实交件", "run.deadline_ms", "run.cleanup_deadline_ms",
                      "device_binding.adb_port", "device_binding.adb_serial"):
            self.assertIn(token, native)
        self.assertNotIn("open_adb", native)

    def test_native_recorder_binds_capture_and_transcript_to_the_current_video(self):
        method = self.method("102-qualification")
        native = method.split("## 通用底座 1.0 直连设备", 1)[1].split("\n## ", 1)[0]
        self.assertNotIn("capture_audio_original", native)
        for requirement in ("不自行签章", "同一纯音频原件", "不能把启动延迟算入有效录制",
                            "不并发重录", "同一租约", "额度和时间", "停止自己的进程"):
            self.assertIn(requirement, native)
        for token in ("dumpsys activity top", "getprop ro.serialno", "录前录后身份原件",
                      "原音频 SHA-256", "实际观测时间", "同片自然循环边界", "audio_sha256",
                      "目标音频、转写和原政策", "独立读回原行、同版政策、决策运行"):
            with self.subTest(token=token):
                self.assertIn(token, native)

    def test_native_102_qualification_preserves_history_and_uses_actual_receipts(self):
        method = self.method("102-qualification")
        for token in ("当前采集写入的前置条件", "保留原判断活动与 `judgment_config.run_id`",
                      "不将其作为可采交件", "百炼原始回执及公司政策原件",
                      "不向服务响应补写字段", "`transcript`"):
            self.assertIn(token, method)

    def test_native_102_uses_own_scope_and_independent_business_readback(self):
        expected = {
            "102-dedup": ("SELECT", "UPDATE", "excluded_douyin_ids", "原 Task/run 归属"),
            "102-qualification": ("SELECT", "原始回执", "qwen-audio-3.0-asr-flash", "UPDATE", "policy_quote"),
            "102-collection": ("SELECT", "INSERT", "同一事务中核 Video",
                               "分享名片", "返回同一评论", "独立读本轮评论真身", "按主键", "锁定视频行"),
        }
        for method, tokens in expected.items():
            source = self.method(method)
            native = source.split("## 通用底座 1.0 直连设备", 1)[1].split("\n## ", 1)[0]
            for token in tokens:
                with self.subTest(method=method, token=token):
                    self.assertIn(token, native)
            if method == "102-collection":
                self.assertIn("input keyevent 279", native)
                self.assertRegex(native, r"当前设备通道[^。]*授权")
            self.assertNotIn("open_adb", native)
        cleanup = self.method("102-cleanup")
        for token in ("条件 `UPDATE`", "恢复原倍速", "video_release", "video_readback", "lock-release-exact",
                      "expected_lease_version", "`处理中:<run_id>`", "将 `process_status` 设为 `待判定`",
                      "由数据库刷新 `updated_at`", "`harvest_batch` 和既有业务结果均保留"):
            self.assertIn(token, cleanup)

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
                    self.assertNotRegex(metadata, r"(?m)^  primary_execution:[^\n]*\n +-[ ]")
                    self.assertIn(f'[{binding["skill_name"]}]', index)
                    self.assertNotIn("official-child-v1", metadata)
                    self.assertNotIn("raw-model-v1", metadata)
                    self.assertIn("## 现场执行", method)
                    if workflow != 103 and not binding["activity_ref"].endswith(".write_back"):
                        self.assertRegex(method, r"先[^。\n]*控件树|(?:先|每一步)[^。\n]*uiautomator dump")
                        self.assertRegex(method, r"截图|screencap -p")
                        self.assertNotIn("vision_only", method)

                    self.assertNotRegex(method, r"\b(open_adb|phone_tree|phone_screenshot|phone_record_start|run_read_fact|dm_commit_once)\b|commander_host_tools\.invoke|open-search ENCODED_KEYWORD|open-video VID EID|account-visual-tap X Y|qualify VID WAV")
                    name = binding["skill_name"]
                    self.assertEqual(seen.setdefault(name, binding), binding)
                count += 1
        self.assertEqual((count, len(seen)), (14, 12))


class FieldRecovery(unittest.TestCase):
    def test_activity_recovery_in_distributed_methods(self):
        for suffix, terms in {
            "102-preflight": ("ttl_minutes", "cleanup_deadline_ms"),
            "102-qualification": ("max_asr_calls", "company_config_versions", "company_config_runs", "AudioFlinger"),
            "103-scoring": ("recipient_evidence", "历史缺证"),
            "104-preflight": ("ttl_minutes", "cleanup_deadline_ms"),
        }.items():
            method = f"{CONTROLLER}/skills/douyin-leadgen-activity-{suffix}/SKILL.md"
            text = (ROOT / FILES[method]["source"]).read_text()
            for term in terms:
                with self.subTest(activity=suffix, missing=term):
                    self.assertIn(term, text, msg=f"{suffix} 缺少 {term}")


if __name__ == "__main__":
    unittest.main()
