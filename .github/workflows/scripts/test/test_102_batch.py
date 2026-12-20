"""核对实际分发给主、子 Agent 的独立方法。"""
import unittest

import test_registered_activity_methods as registered


class QualificationAudio(unittest.TestCase):
    def test_playback_cannot_consume_stop_commands_or_delay_timer(self):
        # dfde4a39：adb 读走 heredoc 的后续命令，返回成功却没执行停录。
        body = registered.RegisteredActivityMethods().method("102-qualification")
        rule = next((line for line in body.splitlines() if "adb shell -n -T" in line), "")
        for term in ("独立文件", "-c", "heredoc", "</dev/null", "独立停录保护",
                     "不等 adb 返回", "进程退出", "解码"):
            self.assertIn(term, rule)
        self.assertLess(rule.index("独立停录保护"), rule.index("启动播放"))
        self.assertLess(rule.index("进程退出"), rule.index("解码"))
        self.assertIn("不设固定短超时", body)
        self.assertIn("实际有效播放", body)

    def test_slow_screenshot_cannot_stop_the_recorder(self):
        # 3577ce89：第 78 秒同步取图超时触发收尾，原件只有 81.542 秒。
        body = registered.RegisteredActivityMethods().method("102-qualification")
        rule = next((line for line in body.splitlines() if "静默录音" in line), "")
        for step in ("核实起点", "启动播放", "不截图", "不读控件树", "不点击", "独立计时",
                     "停录", "确认退出", "核实终点", "截图超时"):
            self.assertIn(step, rule)
        self.assertLess(rule.index("启动播放"), rule.index("停录"))
        self.assertLess(rule.index("确认退出"), rule.index("核实终点"))
        for guard in ("不能用估算替代实测", "断音", "剩余额度", "unknown"):
            self.assertIn(guard, body)


class CollectionBatch(unittest.TestCase):
    def setUp(self):
        installed = registered.RegisteredActivityMethods()
        self.workflow = installed.source(f"{registered.CONTROLLER}/skills/douyin-leadgen-102/SKILL.md")
        self.collect = installed.method("102-collection")

    def test_local_renewal_requires_a_single_owner_and_fresh_readback(self):
        rule = next((p for p in self.workflow.split("\n\n") if "lock-refresh" in p), "")
        for term in ("Worker", "不并发续期", "收尾前", "registered-<run_id>", "lease_version",
                     "lock=held", "stale=false", "age < ttl", "过期", "独立读回"):
            self.assertIn(term, rule)
        before, after = rule.split("lock-refresh", 1)
        self.assertIn("lock-status", before)
        self.assertIn("lock-status", after)

    def test_click_needs_own_receipt_before_reading_the_next_page(self):
        rule = next((p for p in self.collect.split("\n\n") if "点击退出码" in p), "")
        for term in ("头像", "下一条命令", "原回执", "不得重放", "未决", "不得入库"):
            self.assertIn(term, rule)

    def test_shortfall_is_local_and_verified_rows_survive(self):
        for rule in (self.workflow, self.collect):
            with self.subTest(method=rule.splitlines()[1]):
                for term in ("指定评论", "下一位", "未决不占", "已读回"):
                    self.assertIn(term, rule)
        self.assertIn("前序异常", self.workflow)


if __name__ == "__main__":
    unittest.main()
