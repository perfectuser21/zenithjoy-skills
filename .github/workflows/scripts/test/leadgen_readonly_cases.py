"""使用现有分发测试装载器核对只读分支。"""

import json
import re
import subprocess


class LeadgenReadonlyCases:
    def test_run_brief_keeps_frozen_limits_and_omits_raw_records(self):
        scope = {
            "video_ids": ["private-1", "private-2"], "comment_ids": ["private-3"],
            "check_limit": 3, "handoff_limit": 1, "read_only": False, "draft_only": True,
            "conversation_id": "private-4", "source_order_id": "private-5",
            "collection_scope": {"target": 5},
            "qualification_input": {"coverage": {"prefix_seconds": 180, "max_asr_calls": 1}},
        }
        business = {
            "keyword": "private-6", "max_attempts": 20, "comment_limit": 5, "scope": scope,
            "search_filters": {"pool": {"max_screens": 3, "target_new": 2}},
        }
        for name, expected in {
            "101": {"max_attempts": 20, "max_screens": 3, "target_new": 2},
            "102": {"comment_limit": 5, "target": 5, "videos": 2, "prefix_seconds": 180, "max_asr_calls": 1},
            "103": {"check_limit": 3, "comments": 1},
            "104-readonly": {"check_limit": 3, "handoff_limit": 1, "read_only": False},
            "105": {"read_only": False, "draft_only": True, "has_window": False},
        }.items():
            with self.subTest(name=name):
                self.assertEqual(self.brief(name, business), expected)
                missing = self.brief(name, {})
                self.assertFalse(any(v is not None for k, v in missing.items() if k != "has_window"))
        scope.update(confirmed_watermark="2026-12-01T00:00:00Z", sample_until="2026-12-02T00:00:00Z")
        self.assertTrue(self.brief("105", business)["has_window"])
        self.assertEqual(self.brief("103", {"scope": {"check_limit": 20}}), {"check_limit": 20, "comments": None})
        self.assertEqual(self.brief("103", {"scope": {"comment_ids": []}}), {"check_limit": None, "comments": 0})
        scope.update(check_limit="private", comment_ids="private")
        self.assertEqual(self.brief("103", business), {"check_limit": None, "comments": None})

    def test_window_before_lease(self):
        start = "2026-12-01T00:00:00.1Z"
        for end, allowed in [
            ("2026-12-01T00:00:00.101Z", True),
            ("2026-12-01T00:00:00.100Z", False),
            ("2026-12-01T00:00:00Z", False),
            ("2026-12-02T00:00:00Z\n", False), ("2026-12-02", False), ("2027-02-30T12:00:00Z", False), (None, False)
        ]:
            brief = self.brief("105", {"scope": {"confirmed_watermark": start, "sample_until": end}})
            self.assertEqual(brief["has_window"], allowed, end)

    def test_queue_metrics_use_readonly_batch(self):
        body = self.method("104-preflight").split("只读至此返回")[0]
        expr = re.search(r"jq -e '([.]outputs[.]Run[.]metrics[^']+)'", body).group(1)
        values = dict(checked=2, unchecked=1, candidate_count=1, excluded=1, unresolved=0)
        for change, expected in [({}, True), ({"excluded": 2}, False), ({"checked": 3}, False),
                ({"unchecked": 2}, False), ({"checked": 1.5, "excluded": .5}, False),
                ({"candidate_count": 0, "checked": 0, "unchecked": 3, "excluded": 0}, False),
                ({"candidate_count": 0, "checked": 0, "unchecked": 0, "excluded": 0}, True),
                ({"candidate_count": 0, "checked": 3, "unchecked": 0, "excluded": 3}, True),
                ({"candidate_count": 0, "unresolved": 1}, False), ({"checked": None}, False)]:
            raw = {"outputs": {"Run": {"metrics": {**values, **change}}}}
            result = subprocess.run(["jq", "-e", expr], input=json.dumps(raw), capture_output=True, text=True)
            self.assertEqual(result.returncode == 0, expected, change)

    def brief(self, name, business):
        text = self.source(f"services/phone-adb-controller/skills/douyin-leadgen-{name}/SKILL.md")
        if name == "101":
            self.assertIn("(references/authorization.md)", text)
            text = self.source("services/phone-adb-controller/skills/douyin-leadgen-101/references/authorization.md")
        if name == "102":
            self.assertIn("(references/inputs.md)", text)
            text = self.source("services/phone-adb-controller/skills/douyin-leadgen-102/references/inputs.md")
        match = re.search(r"jq -ce '([^']+)' \.\./frozen/workflow-run-input\.json", text, re.S)
        self.assertIsNotNone(match)
        raw = {"input": {"business": business}, "resources": {"host": "private"}}
        data = subprocess.check_output(["jq", "-ce", match[1]], input=json.dumps(raw), text=True)
        return json.loads(data)


    def test_discovery_pool_history_is_readonly_before_write(self):
        method = self.method("101-collect-videos")
        gate = method.split("从获授权的数据库核实", 1)[1].split("发现业务字段", 1)[0]
        before_write = gate.split("`INSERT`", 1)[0]
        for phrase in ("补池命中历史 VID", "只读跳过", "耗一次尝试", "不算新增",
                       "写入结果未知", "不得改判只读",
                       "不创建写入动作", "不刷新指标", "不进 `outputs.Video`", "继续下一新槽位"):
            self.assertIn(phrase, before_write)
        self.assertIn("仅非补池", gate.split("条件 `UPDATE`", 1)[0])
        self.assertIn("本单明确授权刷新", gate)
        self.assertNotIn("历史 VID 无在途认领且本单授权更新时", method)
        workflow = self.source("services/phone-adb-controller/skills/douyin-leadgen-101/SKILL.md")
        for phrase in ("只读重复命中", "未发起写入", "仅对实际写入", "零新增不报达标"):
            self.assertIn(phrase, workflow)

    def test_unresolved_queue_counts_stay_in_review_evidence(self):
        flow = self.source("services/phone-adb-controller/skills/douyin-leadgen-104-readonly/SKILL.md")
        preflight = self.method("104-preflight").partition("只读至此返回")[0]
        expr = re.search(r"jq -e '([.]outputs[.]Run[.]metrics[^']+)'", preflight).group(1)
        for pending in (3, 1, 0):
            counts = dict(checked=3, excluded=3-pending, unresolved=pending, unchecked=0,
                          candidate_count=0, stop_reason="limit")
            result = subprocess.run(["jq", "-e", expr], input=json.dumps({"outputs": {"Run": {"metrics": counts}}}),
                                    text=True, capture_output=True, check=False)
            self.assertEqual(result.returncode, 1 if pending else 0)
        self.assertIn("unresolved > 0", flow)
        self.assertRegex(flow, r"预检[^。]*不进入 `deliveries`")
        self.assertIn("真实计数", flow)
        self.assertIn("deliveries: []", flow)
        self.assertIn("无候选、未决或预检中断仍委派 cleanup", flow)

    def test_readonly_history_and_side_effect_evidence(self):
        flow = self.source("services/phone-adb-controller/skills/douyin-leadgen-104-readonly/SKILL.md")
        before, _, after = flow.partition("委派 preflight")
        for term in ("派发前", "account_bindings", "history_assets", "仅有本机绑定", "不能据此判定订单历史缺失",
                     "同批订单原件",
                     "不扫描无关账本", "权限不足", "不重复探查"):
            with self.subTest(before_dispatch=term):
                self.assertIn(term, before)
        for term in ("未查订单计 unchecked", "历史缺失或回执矛盾计 unresolved",
                     "空目录", "空文件", "仅凭锁", "覆盖本轮",
                     "不得报成功", "不填默认值"):
            with self.subTest(evidence=term):
                self.assertIn(term, after)

    def test_readonly_preflight_can_check_rows_without_parent_instructions(self):
        flow = self.source("services/phone-adb-controller/skills/douyin-leadgen-104-readonly/SKILL.md")
        dispatch = flow.split("委派 preflight", 1)[1].split("\n", 1)[0]
        method = self.method("104-preflight").split("只读至此返回", 1)[0]
        for term in ("绑定核对结果", "同批原件引用", "权限缺口"):
            with self.subTest(dispatch=term):
                self.assertIn(term, dispatch)
        for term in ("account_bindings", "history_assets", "跨绑定", "本机同公司、同账号",
                     "仅能读队列", "不能证明", "逐单核对", "独立字段", "不得推进依赖",
                     "未读计 unchecked", "unresolved", "needs_review"):
            with self.subTest(preflight=term):
                self.assertIn(term, method)
