"""Verify the distributed Activity methods as installed by a workflow consumer."""
import hashlib
import json
import sys
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "distribution"))
from workflow_test_support import workflow_text

PROFILE = json.loads((ROOT / "distribution/catalog.json").read_text())["profiles"]["zenithjoy"]
FILES = {item["path"]: item for item in PROFILE["files"]}
CONTROLLER = "services/phone-adb-controller"


class InboxDistribution(unittest.TestCase):
    def test_inbox_skill_is_distributed_with_readonly_activity(self):
        root = f"{CONTROLLER}/skills/douyin-leadgen-105"
        workflow = self.source(root + "/SKILL.md")
        index = json.loads(self.source(root + "/references/activity-methods.json"))
        self.assertEqual(index["workflow_key"], "douyin_inbox_review")
        activity, = index["activities"]
        self.assertEqual(activity["activity_ref"], "douyin_inbox_review.review")
        method = self.source(activity["skill_path"])
        for name, text in [("douyin-leadgen-105", workflow), (activity["skill_name"], method)]:
            self.assertIn("name: " + name + "\n", text)
            self.assertEqual(sum(x["name"] == name for x in PROFILE["entrypoints"]), 1)
        for condition in ("不发送", "拒收", "未接入", "水位", "不报零"):
            self.assertIn(condition, method)

    def test_caller_acquires_before_review_and_releases_original_version(self):
        root = f"{CONTROLLER}/skills/douyin-leadgen-105"
        workflow = self.source(root + "/SKILL.md")
        activity, = json.loads(self.source(root + "/references/activity-methods.json"))["activities"]
        review = self.source(activity["skill_path"])
        self.assertIn("  version: " + activity["skill_version"] + "\n", review)
        for rule in ("workflow-run-input.json", "local=worker", "central=caller",
                     "device_name", "locked_by", "task_id", "run_id", "host",
                     "他人持有", "结果未知", "覆盖操作和收尾", "不操作手机",
                     "cleanup_deadline_ms", "向上取整", "ttl_minutes", "expires_at",
                     "本地锁", "在途", "409", "不追新版本"):
            self.assertIn(rule, workflow)
        remaining = workflow
        for step in ("GET /api/brain/device-locks", "空闲", "POST /api/brain/device-locks/acquire",
                     "读回", "lease_version", "召唤子 Agent", "POST /api/brain/device-locks/release",
                     "expected_lease_version", "读回"):
            _, found, remaining = remaining.partition(step)
            self.assertTrue(found, step)
        for rule in ("Worker", "本地锁", "主 Agent", "lease_version", "有效期",
                     "不操作手机", "不发送", "不写客户记录", "不推进正式水位"):
            self.assertIn(rule, review)
        self.assertNotIn("POST /api/brain/device-locks", review)

    def test_local_lock_spans_review_inside_central_lease(self):
        workflow = self.source(f"{CONTROLLER}/skills/douyin-leadgen-105/SKILL.md")
        remaining = workflow
        for step in ("lease_version", "lock-status", "空闲", "lock-acquire-new",
                     "registered-<run_id>", "lock-status", "stale=false", "召唤子 Agent",
                     "动作终态", "lock-status", "lock-release-exact", "原 owner",
                     "lock-status", "POST /api/brain/device-locks/release"):
            _, found, remaining = remaining.partition(step)
            self.assertTrue(found, step)

        acquire, cleanup = workflow.split("## 收尾")
        for rule in ("受管入口", "同一 `profile`", "Worker 续期",
                     "申请结果未知只查原请求，不补领", "过期或缺证时不委派"):
            self.assertIn(rule, acquire)
        for rule in ("原 `profile`", "保留中央租约，只查原动作，不重发",
                     "从未取得本机锁且未执行设备动作"):
            self.assertIn(rule, cleanup)

    def test_sent_order_proof_precedes_lock_and_device_access(self):
        root = f"{CONTROLLER}/skills/douyin-leadgen-105"
        workflow = self.source(root + "/SKILL.md")
        before, _ = workflow.split("GET /api/brain/device-locks", 1)
        for term in ("source_order_id", "业务订单", "杭州", "105授权范围.json",
                     "属主", "权限", "核验依据", "核验时间", "授权决定", "scope",
                     "发送方", "收件人", "发送状态", "发送时间", "话术版本", "不申请锁"):
            self.assertIn(term, before)

    def test_review_authority_and_navigation_before_lock_and_device_access(self):
        root = f"{CONTROLLER}/skills/douyin-leadgen-105"
        workflow = self.source(root + "/SKILL.md")
        activity, = json.loads(self.source(root + "/references/activity-methods.json"))["activities"]
        review = self.source(activity["skill_path"])
        prelock, after = workflow.split("GET /api/brain/device-locks", 1)
        preflight = review.split("核对前台实际账号", 1)[0]
        for role, text in (("主 Agent", prelock), ("review", preflight)):
            with self.subTest(role=role, check="授权"):
                for rule in ("独立决定直接核本单原件", "仅在引用批次时核对批次决定原件",
                             "105 单次授权", "授权原件或受信宿主的一次分配记录",
                             "task_id", "run_id", "任务或运行不符",
                             "101", "不得反推", "缺失或冲突"):
                    self.assertTrue(rule in text, f"{role} 缺少 {rule}")
            with self.subTest(role=role, check="导航"):
                for rule in ("受管导航入口", "宿主", "原生", "只读", "不操作手机"):
                    self.assertTrue(rule in text, f"{role} 缺少 {rule}")
        handoff = after.split("召唤子 Agent", 1)[1].split("## 收尾")[0]
        self.assertIn("受管导航上下文", handoff)
        self.assertIn("本单授权及绑定依据", handoff)
        self.assertIn("受管导航上下文", preflight)
        self.assertIn("无共享脚本不能判定入口缺失", preflight)

    def test_activity_checks_proof_and_current_screen(self):
        root = f"{CONTROLLER}/skills/douyin-leadgen-105"
        activity, = json.loads(self.source(root + "/references/activity-methods.json"))["activities"]
        review = self.source(activity["skill_path"])
        before, navigation = review.split("核对前台实际账号", 1)
        for term in ("source_order_id", "发送凭据", "冻结", "不操作手机"):
            self.assertIn(term, before)
        for term in ("原始像素", "显示尺寸", "方向", "控件树为空", "信息流",
                     "收藏", "误触", "不撤销", "保留水位"):
            self.assertIn(term, navigation)

    def test_readonly_metrics_against_originals(self):
        subprocess.run(["node", Path(__file__).with_name("check_inbox_receipts.mjs"), "--metrics"], check=True)

    def test_workflow_receipts(self):
        workflow = self.source(f"{CONTROLLER}/skills/douyin-leadgen-105/SKILL.md")
        self.assertIn("workflow-result.json", workflow)
        examples = workflow.split("```jsonl\n")[1].split("```")[0]
        receipts = [json.loads(line) for line in examples.splitlines()]
        self.assertEqual([r["status"] for r in receipts],
                         ["completed", "failed", "needs_review", "needs_review"])
        for receipt, covered in zip(receipts, (True, None, True, None)):
            if covered is None:
                self.assertEqual(receipt["deliveries"], [])
            else:
                delivery, = receipt["deliveries"]
                self.assertEqual(set(delivery), {"activity_key", "outputs"})
                self.assertEqual(delivery["activity_key"], "review")
                self.assertEqual(delivery["outputs"], {"Run": {"metrics": {
                    "replied": True, "consented_lead": False, "refused": False,
                    "drafted": True, "attributed": True, "coverage_complete": covered,
                    "watermark_advanced": False, "sent": False,
                }}})
            self.assertEqual(set(receipt), {"task_id", "run_id", "status", "summary", "evidence", "deliveries"})
            self.assertEqual((receipt["task_id"], receipt["run_id"]), ("T", "R"))
            self.assertTrue(receipt["summary"].strip())
            self.assertLessEqual(len(receipt["summary"]), 2000)
            self.assertIsInstance(receipt["evidence"], list)
            self.assertLessEqual(len(receipt["evidence"]), 24)
            if receipt["status"] == "completed":
                self.assertTrue(receipt["evidence"])
            for item in receipt["evidence"]:
                self.assertEqual(set(item), {"ref"})
                self.assertTrue(item["ref"].strip())
                self.assertLessEqual(len(item["ref"]), 500)

    def source(self, path):
        entry = FILES[path]
        data = (ROOT / entry["source"]).read_bytes()
        self.assertEqual(hashlib.sha256(data).hexdigest(), entry["sha256"])
        return workflow_text(ROOT / entry["source"]) if path.endswith("/SKILL.md") else data.decode()


if __name__ == "__main__":
    unittest.main()
