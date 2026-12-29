"""101 原生分享面板。只回放脱敏几何和标签，不连接设备。"""
import json
from pathlib import Path
import re
import subprocess
import sys
import unittest

ROOT = Path(__file__).resolve().parents[4]
SKILLS = ROOT / "business-skills/zenithjoy/services/phone-adb-controller/skills"
METHOD = (SKILLS / "douyin-leadgen-activity-101-collect-videos/SKILL.md").read_text()
PANEL = METHOD.split("**原生分享面板取链**")[1].split("## 输入与交付")[0]
WORKFLOW = (SKILLS / "douyin-leadgen-101/SKILL.md").read_text()

# e32a73e8，collect-share-cancel-input.json，原件 SHA-256
# 9ade2604c8d7c51bf170c8673fc1dc14d874b609c37fe8f4184287f5215681d2
# 这是取消选择后仍在面板的树，不能拿它替代先前已勾选的截图。
CANCEL = '<node content-desc="取消" clickable="true" bounds="[654,762][696,804]"/>'
LINK = '<node content-desc="分享链接" clickable="true" bounds="[595,1031][702,1159]"/>'


RECIPIENT = '<node clickable="true" bounds="[595,836][702,986]"/>'


class LinkAuthority(unittest.TestCase):
    def test_missing_independent_authority_stops_before_device(self):
        # 1478209c 只有补池参数，进分享页后才发现无完整授权。
        before, sep, rest = WORKFLOW.partition("**领设备前核对取链授权**")
        self.assertTrue(sep, "缺少领设备前的独立授权核对")
        self.assertNotIn("启动子 Agent", before)
        gate = rest.split("**取链与采集交接**", 1)[0]
        for term in ("委派 `preflight` 前", "独立受管来源", "参数、标题", "不能授权",
                     "不申请锁", "不触机", "needs_review", "不得报空结果",
                     "直接读取", "规范链接", "不推定", "旧合同", "双锁",
                     "运营监察/悦升获客/101取链授权/<decision_ref>.json", "独立签发",
                     "单次派发绑定", "禁止枚举", "软链", "不得自行补写"):
            with self.subTest(term=term):
                self.assertIn(term, gate)
        self.assertLess(gate.index("不申请锁"), gate.index("交给 `preflight`"))

    def test_scope_and_handoff_are_checked_at_both_ends(self):
        for body in (WORKFLOW, METHOD):
            for term in ("business.link_check", "native_copy=true", "native_paste=true",
                         "method=HEAD", "entry_hosts", "redirect_hosts", "max_hops=2",
                         "v.douyin.com", "www.douyin.com", "www.iesdouyin.com",
                         "decision_ref", "UUID", "target_new=1", "max_attempts≤20",
                         "max_screens≤3", "授权原件引用", "有效期", "Task/run"):
                with self.subTest(term=term, workflow=body is WORKFLOW):
                    self.assertIn(term, body, term)
        self.assertIn("business.link_check", METHOD.partition("**原生分享面板取链**")[0], "首次设备操作前缺范围核对")
        self.assertIn("首次设备操作前", METHOD)
        self.assertIn("未确认的动作不得重发", METHOD)


class SearchHistory(unittest.TestCase):
    def test_unique_history_label_without_clickable_ancestor(self):
        # 3a6aabf6 的两帧搜索树，同一行几何，替换原关键词。
        row = (
            '<node content-desc="，测试词，按钮" clickable="false" enabled="true" bounds="[24,120][654,180]">'
            '<node content-desc="测试词" clickable="false" enabled="true" bounds="[60,133][160,167]"/>'
            '</node><node content-desc="删除按钮" bounds="[654,120][708,180]"/>'
        )
        request = {"xml": f"<hierarchy>{row}</hierarchy>", "labels": ["测试词"],
                   "screen": [720, 1280], "include_nodes": True}
        result = subprocess.run(
            [sys.executable, str(ROOT / "shared-capabilities/android.ui-tree/main.py")],
            input=json.dumps(request), text=True, capture_output=True, check=True)
        observed = json.loads(result.stdout)
        self.assertEqual(observed["matches"]["测试词"], {"count": 1, "center": None})
        self.assertEqual(observed["nodes"][1]["bounds"], [60, 133, 160, 167])
        search = METHOD.partition("原生搜索：")[2].partition("复制前复核")[0]
        self.assertIn("搜索历史", search, "唯一历史词无可点击祖先时缺少受限视觉恢复")
        for term in ("本单已授权", "空且聚焦", "连续两次", "当前树和原始截图",
                     "同屏唯一", "完整匹配", "可见且启用", "center=null",
                     "删除", "文字中心点一次", "禁止猜点", "结果页", "不得重试"):
            with self.subTest(term=term):
                self.assertIn(term, search)


class SharePanel(unittest.TestCase):
    def observe(self, nodes):
        query = re.search(r'\{"xml":"…","labels":\[.*?\],"screen":\[.*?\],"include_nodes":true\}', PANEL)
        self.assertIsNotNone(query, "分享面板缺少同帧自复制及风险标签批查")
        request = json.loads(query.group())
        request["xml"] = f"<hierarchy>{nodes}</hierarchy>"
        result = subprocess.run(
            [sys.executable, str(ROOT / "shared-capabilities/android.ui-tree/main.py")],
            input=json.dumps(request), text=True, capture_output=True, check=True)
        return json.loads(result.stdout)

    def lookup(self, nodes):
        return self.observe(nodes)["matches"]

    def test_shift_and_pending_recipient(self):
        # collect-slot1-card-share.png → collect-card-share-closed.png
        # 旧关闭中心取自首图，选中态见次图。末列占区用取消选择后的真实树交叉核对。
        x, y = 675, 934
        observed = self.observe(CANCEL + RECIPIENT + LINK)
        regions = [node["bounds"] for node in observed["nodes"]
                   if node["bounds"][0] <= x < node["bounds"][2]
                   and node["bounds"][1] <= y < node["bounds"][3]]
        self.assertEqual(regions, [[595, 836, 702, 986]])
        self.assertNotEqual([x, y], observed["matches"]["取消"]["center"])
        self.assertIn("禁止点关闭坐标", PANEL)
        self.assertIn("已选联系人", PANEL)
        self.assertIn("不再触碰", PANEL)
        self.assertIn("送达未知", WORKFLOW)

    def test_live_panel_controls_and_safe_exit(self):
        hits = self.lookup(CANCEL + LINK)
        self.assertEqual(hits["取消"]["center"], [675, 783])
        self.assertEqual(hits["分享链接"], {"count": 1, "center": [648, 1095]})
        self.assertEqual(hits["复制链接"]["count"], 0)
        self.assertEqual(hits["发送"]["count"], 0)
        self.assertIn("连续两次", PANEL)
        self.assertIn("系统返回一次", PANEL)
        self.assertIn("原槽位", PANEL)

    def test_copy_confirmation_privacy_check(self):
        # 7bc3e83d 截图可见标签与区域的脱敏重建，非实机树。批查不输出勾选归属。
        title = "链接已复制成功，去粘贴分享："
        option = "可以通过分享的链接找到我"
        card = (
            f'<node text="{title}" bounds="[24,909][336,935]"/>'
            '<node text="微信" bounds="[48,1070][84,1089]"/>'
            '<node text="微信朋友圈" bounds="[135,1070][225,1089]"/>'
            '<node text="微博" bounds="[276,1070][312,1089]"/>'
            f'<node checked="true" text="{option}" bounds="[36,1132][306,1154]"/>'
        )
        for background in ("助力成功", "项目收尾"):
            frame = self.observe(f'<node text="{background}" bounds="[250,430][475,490]"/>' + card)
            self.assertEqual([n["text"] for n in frame["nodes"][1:]],
                             [title, "微信", "微信朋友圈", "微博", option])
            self.assertEqual(frame["matches"]["发送"]["count"], 0)
        # 已选联系人同样可能没有「发送」标签，不能拿零命中放行。
        unsafe = self.observe(RECIPIENT.replace('clickable', 'checked') + card)
        self.assertEqual(unsafe["matches"]["发送"]["count"], 0)
        rule = PANEL.partition("4. ")[2].partition("5. ")[0]
        self.assertIn(option, rule, "复制成功面板缺少唯一隐私勾选的归属核对")
        for term in (title, "微信、微信朋友圈、微博", "连续两次", "原始截图", "唯一勾选",
                     "已选联系人", "草稿", "发送", "背景", "归属不明", "不改选项",
                     "系统返回一次", "立即", "原槽位", "不连退"):
            with self.subTest(term=term):
                self.assertIn(term, rule)
        self.assertNotIn("已选联系人、勾选、", PANEL)
        self.assertIn("采集和收尾合计", WORKFLOW)
        self.assertIn("不重放", WORKFLOW.partition("采集和收尾合计")[2].splitlines()[0])

    def test_missing_duplicate_and_competing_targets(self):
        # 从原件派生的反例，不计作实机回执。
        self.assertEqual(self.lookup(CANCEL)["分享链接"]["count"], 0)
        self.assertIsNone(self.lookup(LINK + LINK)["分享链接"]["center"])
        hits = self.lookup(LINK + CANCEL.replace("取消", "复制链接"))
        self.assertEqual(hits["复制链接"]["count"] + hits["分享链接"]["count"], 2)
        self.assertIn("两标签合计仅一个", PANEL)
        self.assertIn("不重复复制或粘贴", PANEL)


if __name__ == "__main__":
    unittest.main()
