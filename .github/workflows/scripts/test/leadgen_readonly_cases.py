"""使用现有分发测试装载器核对只读分支。"""


class LeadgenReadonlyCases:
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
