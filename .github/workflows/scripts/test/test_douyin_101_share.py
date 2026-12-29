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
