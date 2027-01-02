import hashlib
import json
from pathlib import Path
import re
import struct
import subprocess
import sys
import tempfile
import time
import unittest
import zlib

ROOT = Path(__file__).resolve().parents[4]
PARSER = ROOT / "shared-capabilities/android.ui-tree/main.py"
SKILLS = ROOT / "business-skills/zenithjoy/services/phone-adb-controller/skills"
METHOD = (SKILLS / "douyin-leadgen-activity-101-collect-videos/SKILL.md").read_text()
POOL = METHOD.partition("**多屏补池**")[2].partition("## 操作")[0]
REVIEW = METHOD.partition("`matches` 与输入同序")[2].partition("原生搜索：")[0]
PANEL = METHOD.split("**原生分享面板取链**")[1].split("## 输入与交付")[0]
WORKFLOW = (SKILLS / "douyin-leadgen-101/SKILL.md").read_text()
REFERENCES = SKILLS / "douyin-leadgen-101/references"
EXCEPTIONS = (REFERENCES / "exceptions.md").read_text()
CLEANUP = (REFERENCES / "cleanup.md").read_text()
AUTHORIZATION = (REFERENCES / "authorization.md").read_text()
VERIFICATION = (REFERENCES / "verification.md").read_text()

# e32a73e8，collect-share-cancel-input.json，原件 SHA-256
# 9ade2604c8d7c51bf170c8673fc1dc14d874b609c37fe8f4184287f5215681d2
# 这是取消选择后仍在面板的树，不能拿它替代先前已勾选的截图。
CANCEL = '<node content-desc="取消" clickable="true" bounds="[654,762][696,804]"/>'
LINK = '<node content-desc="分享链接" clickable="true" bounds="[595,1031][702,1159]"/>'
RECIPIENT = '<node clickable="true" bounds="[595,836][702,986]"/>'
IDLE = "ERROR: could not get idle state.\n"
DUMP = "uiautomator dump /sdcard/window.xml"


def screenshot(width=720, rows=1280, level=-1):
    def chunk(tag, data):
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data))

    header = struct.pack(">IIBBBBB", width, 1280, 8, 2, 0, 0, 0)
    pixels = zlib.compress(bytes((1 + width * 3) * rows), level)
    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", header) + chunk(b"IDAT", pixels) + chunk(b"IEND", b"")


class ScreenObservation(unittest.TestCase):
    def setUp(self):
        block = re.search(r"```python\n# observe-101\n(.+?)\n```", METHOD, re.S)
        self.assertIsNotNone(block, "101 缺少可跨帧复用的单次观察入口")
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        (self.root / "observe101.py").write_text(block[1])
        (self.root / "evidence").mkdir()
        (self.root / "current.png").write_bytes(screenshot())
        self.version = hashlib.sha256(PARSER.read_bytes()).hexdigest()
        self.deadline = str(int(time.time() * 1000) + 30000)
        self.install_tool("adb", """
import os, sys
from pathlib import Path
assert sys.argv[1:7] == ['-P', '5550', '-s', 'phone:1234', 'shell', '-T']
op = ' '.join(sys.argv[7:])
with open('calls', 'a') as log:
    print(op, file=log)
if op == 'uiautomator dump /sdcard/window.xml':
    sys.stdout.write(os.getenv('DUMP', 'UI hierchary dumped to: /sdcard/window.xml'))
    sys.stderr.write(os.getenv('DUMP_ERROR', ''))
    sys.exit(int(os.getenv('DUMP_CODE', '0')))
elif op == 'cat /sdcard/window.xml':
    sys.stdout.buffer.write(Path('current.xml').read_bytes())
elif op == 'screencap -p':
    sys.stdout.buffer.write(Path('current.png').read_bytes())
    sys.stderr.write(os.getenv('CAPTURE_ERROR', ''))
    sys.exit(int(os.getenv('CAPTURE_CODE', '0')))
else:
    sys.exit(1)
""")
        self.install_tool("node", """
import hashlib, json, os, subprocess, sys
from pathlib import Path
cli, op, name, path = sys.argv[1:]
assert cli == 'managed-cli.mjs' and op == 'run' and name == 'android.ui-tree'
assert not Path(path).is_absolute()
with open('calls', 'a') as log:
    print(name, file=log)
parser = Path(os.environ['PARSER'])
result = subprocess.check_output([sys.executable, str(parser)], input=Path(path).read_bytes())
print(json.dumps(dict(ok=True, id=name, version=hashlib.sha256(parser.read_bytes()).hexdigest(),
                      pending='PENDING' in os.environ, result=json.loads(result))))
""")

    def install_tool(self, name, code):
        tool = self.root / name
        tool.write_text(f"#!{sys.executable}\n" + code)
        tool.chmod(0o700)

    def observe(self, frame, nodes, mode="tree", labels=("分享链接", "取消"), **env):
        tree = f'<hierarchy>{nodes}<node text="隐私" bounds="[1,2][5,9]"/></hierarchy>' if nodes else '<hierarchy/>'
        (self.root / "current.xml").write_text(tree)
        result = subprocess.run(
            [sys.executable, "-I", "observe101.py", "5550", "phone:1234", "720", "1280",
             self.deadline, self.version, "evidence/" + frame, mode],
            cwd=self.root, input=json.dumps(labels, ensure_ascii=False), text=True, capture_output=True, timeout=5,
            env=dict(PATH=str(self.root), CECELIA_CAPABILITY_CLI="managed-cli.mjs",
                     PARSER=str(PARSER), **env))
        for value in ("隐私", "分享链接", "phone:1234", "Traceback"):
            self.assertNotIn(value, result.stdout + result.stderr)
        if result.returncode:
            self.assertEqual(result.stdout, "")
        return result

    def test_one_script_fresh_trees_and_explicit_visual_observation(self):
        for index, nodes in enumerate((LINK, LINK + LINK, CANCEL)):
            frame = str(index)
            observation = self.observe(frame, nodes, "png" if index == 2 else "tree")
            self.assertEqual(observation.returncode, 0, observation.stderr)
            summary = json.loads(observation.stdout)
            self.assertNotIn("image_only", summary)
            self.assertEqual(summary["dir"], "evidence/" + frame)
            dest = self.root / summary["dir"]
            xml = (dest / "tree.xml").read_bytes()
            self.assertIn(nodes, xml.decode())
            self.assertEqual(summary["sha256"]["tree.xml"], hashlib.sha256(xml).hexdigest())
            self.assertEqual(summary["matches"][0], {
                "count": (1, 2, 0)[index], "center": [648, 1095] if index == 0 else None})
            self.assertEqual(summary["matches"][1]["center"], [675, 783] if index == 2 else None)
            self.assertEqual((dest / "frame.png").exists(), index == 2)
            if index == 2:
                self.assertEqual((dest / "frame.png").read_bytes(), (self.root / "current.png").read_bytes())
            receipt = json.loads((dest / "receipt.json").read_text())
            self.assertEqual(receipt["result"]["nodes"][-1]["text"], "隐私")
            self.assertEqual(json.loads((dest / "input.json").read_text())["xml"], xml.decode())
        calls = (self.root / "calls").read_text().splitlines()
        self.assertCountEqual(calls, [DUMP, "cat /sdcard/window.xml", "android.ui-tree"] * 3 + ["screencap -p"])

    def test_idle_png_returns_only_a_fresh_frame_for_review(self):
        self.assert_idle_frame("return", ["分享链接", "取消"])
        self.assertEqual((self.root / "calls").read_text().splitlines(), [DUMP, "screencap -p"])

    def assert_idle_frame(self, name, labels):
        result = self.observe(name, LINK, "png", labels, DUMP="", DUMP_ERROR=IDLE)
        self.assertEqual(result.returncode, 0, result.stderr)
        dest = self.root / "evidence" / name
        self.assertEqual({p.name for p in dest.iterdir()}, {"frame.png", "summary.json"})
        frame = (dest / "frame.png").read_bytes()
        self.assertEqual(frame, (self.root / "current.png").read_bytes())
        summary = json.loads(result.stdout)
        self.assertEqual(summary, json.loads((dest / "summary.json").read_text()))
        self.assertEqual(summary["dir"], f"evidence/{name}")
        self.assertEqual(summary["sha256"], {"frame.png": hashlib.sha256(frame).hexdigest()})
        self.assertIs(summary["image_only"], True)
        self.assertIs(summary["review_required"], True)
        self.assertEqual((summary["tree_error"], summary["review"]), ("idle", "待人工或 Agent 复核原图"))
        self.assertIs(summary["action_authorized"], False)
        self.assertFalse({"matches", "nodes"} & summary.keys())

    def assert_idle_pair(self, screen, labels):
        for name, level in ((screen + "-a", 1), (screen + "-b", 9)):
            (self.root / "current.png").write_bytes(screenshot(level=level))
            self.assert_idle_frame(name, labels)

    def test_search_from_returned_detail_keeps_the_exact_control(self):
        step = PANEL.partition("5. ")[2].partition("input keyevent 279")[0]
        batch = re.search(r"`(\[.*?\])`", step)
        self.assertIsNotNone(batch, "返回详情后缺少交给观察脚本的查询")
        labels = json.loads(batch[1])
        self.assertEqual(labels, ["搜索"])
        comment = '<node class="android.widget.EditText" clickable="true" focused="false" bounds="[5,1002][333,1050]"/>'
        button = ('<node clickable="true" bounds="[23,26][700,104]"><node clickable="false">'
                  '<node text="搜索" content-desc="搜索" enabled="true" clickable="true" '
                  'bounds="[431,36][487,96]"/></node></node>')
        for name, nodes, expected in (
                ("detail", comment + button, [459, 66]),
                ("comment-only", comment, None),
                ("ambiguous", button + button, None),
                ("disabled", button.replace('enabled="true"', 'enabled="false"'), None),
                ("editor", '<node text="搜索" clickable="false" bounds="[2,2][7,9]"/>', None)):
            with self.subTest(name=name):
                frame = self.observe(name, nodes, "png", labels)
                self.assertEqual(frame.returncode, 0, frame.stderr)
                self.assertEqual(json.loads(frame.stdout)["matches"][0]["center"], expected)
        self.assertIn("留在同片详情", step)
        self.assertIn("不退回结果页", step)
        self.assertIn("顶栏", step)
        self.assertIn("center", step)
        self.assertIn("原关键词", step)
        self.assertIn("占位", step)
        self.assertIn("已证实为空且聚焦", step)

    def test_current_page_search_before_home(self):
        search = '<node content-desc="搜索" enabled="true" clickable="true" bounds="[10,10][58,58]"/>'
        for n in (1, 2):
            result = self.observe(f"me-{n}", search * n, labels=["搜索"])
            self.assertEqual(json.loads(result.stdout)["matches"], [{"count": n, "center": [34, 34] if n == 1 else None}])
        for rule in (REVIEW, EXCEPTIONS):
            self.assertRegex(rule, r"当前页[^。]*我页[^。]*批查[^。]*搜索[^。]*直达", "首屏有唯一全局搜索时应直达")

    def test_idle_home_to_filter_requires_a_unique_entry_and_fresh_readback(self):
        self.assert_idle_pair("home", ["首页", "推荐", "搜索"])
        self.assertEqual((self.root / "calls").read_text().splitlines(), [DUMP, "screencap -p"] * 2)
        self.assertRegex(REVIEW, r"首页[^。]*唯一[^。]*放大镜[^。]*搜索页", "首页两帧只取证后缺少搜索入口与读回条件")
        self.assertRegex(REVIEW, r"同词[^。]*筛选入口[^。]*筛选面板")
        self.assertRegex(REVIEW, r"遮挡[^。]*冲突[^。]*不唯一[^。]*停")
        self.assertRegex(EXCEPTIONS, r"首页[^。]*筛选入口[^。]*原图")

    def test_idle_filter_observations_supply_two_independent_frames_without_taps(self):
        self.assert_idle_pair("filter", ["排序依据", "最多点赞", "发布时间", "一周内", "内容形式", "视频", "查看结果"])
        self.assertEqual((self.root / "calls").read_text().splitlines(), [DUMP, "screencap -p"] * 2)
        self.assertIn("筛选面板", REVIEW, "纯 idle 已产出两份原图，但复核用途仍限复制返回")
        self.assertNotIn("该图只供复核已执行的返回", REVIEW)
        candidates = METHOD.partition("从当前窗口提取操作候选")[2].splitlines()[0]
        self.assertIn("筛选面板", candidates)
        self.assertNotIn("仅下文搜索历史可", candidates)

    def test_idle_results_use_fresh_observations_without_scripted_navigation(self):
        for screen in ("excluded", "overlap", "last-screen-positive"):
            self.assert_idle_pair(screen, ["综合", "评论"])
        self.assertEqual((self.root / "calls").read_text().splitlines(), [DUMP, "screencap -p"] * 6)
        self.assertRegex(REVIEW, r"结果列表[^。]*详情", "纯 idle 的原图复核未覆盖结果列表与详情")
        self.assertRegex(POOL, r"唯一视频主体[^。]*详情入口", "末屏同卡正评论双帧仍无可辨识的详情入口")
        self.assertRegex(POOL, r"不唯一[^。]*不点[^。]*未知[^。]*不重[试放做]")
        self.assertRegex(POOL, r"同屏复核[^。]*详情[^。]*不加屏")
        self.assertNotIn("尝试或屏数上限、截止、真实到底即停", POOL)
        self.assertIn("视频主体", EXCEPTIONS)
        self.assertNotIn("仅搜索历史和补池综合页筛选面板可", METHOD.split("## 通用底座")[0])

    def test_excluded_card_blocks_interaction_but_not_the_next_results_screen(self):
        for pattern in (r"已排除[^。]*不进入[^。]*不互动", r"留白[^。]*上滑一次", r"滑后[^。]*锚点", r"结果未知[^。]*不重[做放试]"):
            self.assertRegex(POOL, pattern)
        self.assertIn("末卡锚点", EXCEPTIONS)

    def test_tree_only_signals_the_exact_idle_case_for_explicit_png_recovery(self):
        idle = self.observe("tree-idle", LINK, DUMP="", DUMP_ERROR=IDLE)
        conflict = self.observe("tree-conflict", LINK, DUMP="", DUMP_ERROR=IDLE + "device offline")
        self.assertEqual((self.root / "calls").read_text().splitlines(), [DUMP, DUMP])
        self.assertNotIn(0, (idle.returncode, conflict.returncode))
        self.assertEqual(("png" in conflict.stderr, "png" in idle.stderr), (False, True), "纯 idle 与设备异常须区分")

    def test_detail_share_distinguishes_disabled_page_and_disabled_button(self):
        button = '<node content-desc="分享12，按钮" clickable="true" enabled="true" bounds="[610,800][684,870]"/>'
        page = '<node class="android.view.ViewGroup" enabled="false" clickable="false" bounds="[0,0][720,1208]">'
        nested = page + '<node enabled="true">' + button + '</node></node>'
        for i, nodes in enumerate((button, nested, button.replace('enabled="true"', 'enabled="false"'))):
            frame = self.observe(f"share-{i}", nodes, "png", ["分享12，按钮"])
            self.assertEqual(json.loads(frame.stdout)["matches"], [{"count": 1, "center": [647, 835] if i == 0 else None}])
        self.assertRegex(POOL, r"整页[^。]*容器[^。]*center=null", "同一批查结果未区分局部禁用与非交互外层")
        self.assertRegex(POOL, r"局部禁用[^。]*不点[^。]*不重[放试]")
        self.assertIn("分享图标", EXCEPTIONS)

    def test_detail_pauses_only_via_a_unique_control_and_still_requires_xml(self):
        labels = ["评论12，按钮", "播放视频，按钮", "暂停视频，按钮"]
        self.assert_idle_pair("playing", labels)
        button = '<node content-desc="播放视频，按钮" enabled="true" clickable="true" bounds="[0,0][720,1208]"/>'
        for i, state in enumerate(("", button, button, button.replace("播放", "暂停"))):
            nodes = '<node content-desc="评论12，按钮"/>' * 2 + f'<node enabled="false">{state}</node>'
            paused = self.observe(f"paused-{i}", nodes, "png", labels)
            counts = (2, int(i in (1, 2)), int(i == 3))
            self.assertEqual(json.loads(paused.stdout)["matches"], [{"count": n, "center": None} for n in counts])
        self.assertIn(json.dumps(labels[1:], ensure_ascii=False, separators=(",", ":")), POOL, "无三角时缺少原生播放状态复核")
        self.assertRegex(EXCEPTIONS, r"主 Agent[^。]*原图[^。]*暂停")
        self.assertRegex(POOL, r"播放面[^。]*暂停目标", "独立详情连续 idle，无独立按钮时缺安全暂停与新树读回")
        self.assertRegex(POOL, r"唯一[^。]*暂停控件[^。]*一次")
        self.assertRegex(POOL, r"已暂停[^。]*新[^。]*XML")
        self.assertIn("聚焦框 XML", POOL)

    def test_filter_recovery_stops_on_conflict_or_an_unconfirmed_change(self):
        rule = METHOD.partition("**多屏补池**")[2].partition("分屏调用")[0]
        self.assertIn("image_only", rule, "综合页的筛选面板没有空闲错误复核路径")
        for pattern in (r"连续两次[^。]*原图", r"已选不点[^。]*未选[^。]*点一次", r"两图冲突[^。]*不点", r"无变化[^。]*不重试"):
            self.assertRegex(rule, pattern)

    def test_only_unambiguous_idle_in_png_mode_permits_a_capture(self):
        for name, mode, out, err, code in (
            ("tree", "tree", "", IDLE, "0"), ("failed", "png", "", IDLE, "1"), ("stdout", "png", IDLE, "", "0"),
            ("unauthorized", "png", "", "error: device unauthorized", "0"),
            ("mixed", "png", "", IDLE + "error: device unauthorized", "0"),
            ("conflict", "png", "UI hierarchy dumped to: /sdcard/window.xml", IDLE, "0"),
            ("prefix", "png", IDLE + "UI hierchary dumped to: /sdcard/window.xml", "", "0"),
            ("suffix", "tree", "UI hierarchy dumped to: /sdcard/window.xml\n" + IDLE, "", "0"),
            ("wrongfile", "tree", "UI hierarchy dumped to: /sdcard/window.xml.old", "", "0"),
        ):
            with self.subTest(name=name):
                result = self.observe(name, LINK, mode, DUMP=out, DUMP_ERROR=err, DUMP_CODE=code)
                self.assertNotEqual(result.returncode, 0)
                self.assertEqual(list((self.root / "evidence" / name).iterdir()), [])
        self.assertEqual(set((self.root / "calls").read_text().splitlines()), {DUMP})

    def test_png_rejects_incomplete_or_untrusted_captures(self):
        frame = screenshot()
        cases = (("header", frame[:8], {}), ("truncated", frame[:-12], {}), ("crc", frame[:-1] + b"\0", {}),
                 ("missing_rows", screenshot(rows=1), {}), ("wrong_size", screenshot(width=360), {}),
                 ("denied", frame, {"CAPTURE_CODE": "1"}), ("conflict", frame, {"CAPTURE_ERROR": "error: device unauthorized"}))
        for name, data, env in cases:
            (self.root / "current.png").write_bytes(data)
            for key, flags, expected in [(name, dict(DUMP="", DUMP_ERROR=IDLE), set()), (name+"-tree", {}, {"tree.xml"})]:
                with self.subTest(name=key):
                    self.assertNotEqual(self.observe(key, LINK, "png", **flags, **env).returncode, 0)
                    self.assertEqual({p.name for p in (self.root / "evidence" / key).iterdir()}, expected)
        calls = [DUMP, "screencap -p", DUMP, "cat /sdcard/window.xml", "screencap -p"]
        self.assertEqual((self.root / "calls").read_text().splitlines(), calls * len(cases))

    def test_idle_cannot_reuse_an_old_directory_or_exceed_the_deadline(self):
        stale = self.root / "evidence/stale"
        stale.mkdir()
        (stale / "tree.xml").write_text(LINK)
        self.assertNotEqual(self.observe("stale", LINK, "png", DUMP="", DUMP_ERROR=IDLE).returncode, 0)
        self.assertEqual((stale / "tree.xml").read_text(), LINK)
        self.deadline = "0"
        self.assertNotEqual(self.observe("expired", LINK, "png", DUMP="", DUMP_ERROR=IDLE).returncode, 0)
        self.assertFalse((self.root / "calls").exists())

    def test_no_hit_is_not_an_empty_tree(self):
        absent = self.observe("absent", RECIPIENT)
        self.assertEqual(absent.returncode, 0, absent.stderr)
        self.assertEqual(json.loads(absent.stdout)["matches"], [{"count": 0, "center": None}] * 2)
        empty = self.observe("empty", "", "png")
        self.assertNotEqual(empty.returncode, 0)
        self.assertTrue((self.root / "evidence/empty/frame.png").exists())
        self.assertTrue("空树" in METHOD and "独立调用" in METHOD)

    def test_stale_tree_unverified_result_or_expired_budget_cannot_locate(self):
        self.assertNotEqual(self.observe("stale", LINK, DUMP="ERROR: 隐私").returncode, 0)
        self.assertNotIn("cat", (self.root / "calls").read_text())
        self.assertNotEqual(self.observe("pending", LINK, PENDING="1").returncode, 0)
        self.version = "0" * 64
        self.assertNotEqual(self.observe("changed", LINK).returncode, 0)
        calls = (self.root / "calls").read_text()
        self.assertNotEqual(self.observe("changed", CANCEL).returncode, 0)
        self.deadline = "0"
        self.assertNotEqual(self.observe("late", LINK).returncode, 0)
        self.assertEqual((self.root / "calls").read_text(), calls)


class CollectionHandoff(unittest.TestCase):
    gate = VERIFICATION.partition("**主 Agent 核验与交接**")[2]
    def test_three_deliveries_are_verified_before_phase_facts(self):
        requirements, marker, _ = self.gate.partition("PHASE_FACTS")
        self.assertTrue(marker, "主线程缺少提交阶段事实前的三份交件核对")
        for key in ("delivery.schema", "Device.lock_holder", "Run.status"):
            self.assertIn(key, requirements)
        self.assertRegex(requirements, r"三份[^。]*非空")
        self.assertRegex(requirements, r"原线程[^。]*补交")

    def test_run_screen_cannot_replace_a_later_hit_before_phase_facts(self):
        before = self.gate.partition("PHASE_FACTS")[0].partition("`evidence.run`")[2].partition("委派收尾")[0]
        self.assertRegex(before, r"video_page_\*[^。]*选[^。]*cards_\*[^。]*筛选后首屏")
        self.assertRegex(before, r"逐 VID[^。]*原卡[^。]*结果屏[^。]*同片详情[^。]*取链[^。]*读回")
        self.assertRegex(before, r"首屏[^。]*不得代替[^。]*后屏")

    def test_inventory_handoff_preserves_source_and_uses_canonical_path(self):
        self.assertIn("逐跳 Location 完整保存在原取证位置", METHOD)
        self.assertIn("仅去掉查询参数和片段", METHOD)
        self.assertIn("路径数字须与本片 VID 全等", METHOD)
        self.assertIn("`INSERT` 列表省略 `comment_count`", METHOD)
        self.assertIn("读回两处地址及实际已采数", METHOD)

    def test_correcting_only_evidence_requires_a_fresh_final_readback(self):
        after = self.gate.partition("PHASE_FACTS")[2].partition("仅演示读回格式")[0]
        self.assertRegex(after, r"交件字节或相对路径[^。]*outputs[^。]*旧[^。]*失效")
        self.assertRegex(after, r"重读[^。]*scope[^。]*重发 `PHASE_FACTS`[^。]*新[^。]*线程")
        self.assertIn("/root/verify_final_readback", after)
        self.assertIn("verify_final_readback__retry_2", after)
        self.assertNotIn("宿主只认 `/root/verify_final_readback`", after)
        self.assertIn("psql -X -Atq -c", after)
        self.assertRegex(after, r"独立[^。]*交件[^。]*上游[^。]*另名[^。]*报告")
        self.assertRegex(self.gate, r"仅宿主[^。]*本版[^。]*PASS[^。]*放行")

    def test_final_readback_example_binds_raw_digests_in_scope_order(self):
        example = re.search(r"```json\n(.*?\"checks\".*?)\n```", self.gate, re.S)
        self.assertIsNotNone(example, "独验交接缺少可核对的 verify_final 读回原件示例")
        proof = json.loads(example[1])
        index = SKILLS / "douyin-leadgen-101/references/activity-methods.json"
        phase, = json.loads(index.read_text())["verification"]["instances"]
        self.assertEqual(proof["phase"], phase["key"])
        originals = [f'{{"outputs":{{"sample":"{key}"}}}}'.encode() for key in phase["scope"]]
        self.assertEqual(proof["checks"], [hashlib.sha256(data).hexdigest() for data in originals])
        self.assertEqual(proof["query_sha256"], hashlib.sha256(b" 1\n".strip()).hexdigest())
        self.assertRegex(proof["assessment"], r"\S")

    def test_plan_uses_the_next_cards_comment_row_and_remaining_screens(self):
        pool = METHOD.partition("**同词同筛选的综合单列列表。**")[2].partition("**详情与取链交接。**")[0]
        formula = re.search(r"`参考净位移 = ([^`\n]+)`", pool)
        self.assertIsNotNone(formula, "旧策略两次实移 434、362 后仍只露出第二卡视频，评论栏在屏外")
        for bottom, limit, margin, remaining, expected in ((2162, 1208, 16, 2, 485), (2162 - 434, 1208, 16, 1, 536),
                                                          (1081, 604, 8, 2, 242.5), (1050, 1208, 16, 1, 0)):
            with self.subTest(bottom=bottom, remaining=remaining):
                code = f"预计栏底,可见底界,余量,剩余屏数={bottom, limit, margin, remaining}\nprint({formula[1]})"
                distance = subprocess.check_output([sys.executable, "-I", "-c", code], text=True, timeout=5)
                self.assertEqual(float(distance), expected)
        self.assertNotIn("短距离上滑", pool)
        self.assertRegex(pool, r"前卡[^。]*不[^。]*后卡")

    def test_probe_runs_with_real_node_module_rules_before_claim(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder).resolve()
            (root / "package.json").write_text('{"type":"module"}')
            node = subprocess.check_output(["node", "-p", "process.execPath"], text=True).strip()
            (root / "probe.js").write_text('require("node:path")')
            subprocess.run([node, "--check", "probe.js"], cwd=root, check=True, timeout=5)
            failed = subprocess.run([node, "probe.js"], cwd=root, capture_output=True, timeout=5)
            self.assertIn(b"require is not defined", failed.stderr)
            for body in (EXCEPTIONS, METHOD.partition("## 操作")[2].partition("逐 VID")[0]):
                gate = body.partition("native-action` 认领前")[2].split("\n", 1)[0]
                receipts = {}
                for suffix, code in re.findall(r"`(\.[cm]js)`[^。`]*`([^`]+)`", gate):
                    path = root / ("probe" + suffix)
                    path.write_text(code)
                    output = subprocess.check_output([node, path], cwd=root, timeout=5)
                    receipts[suffix] = json.loads(output)
                expected = {s: [node, str(root / ("probe" + s))] for s in (".cjs", ".mjs")}
                self.assertEqual(receipts, expected, "写入前缺少同目录同解释器的实跑探针")
                self.assertIn("不换键", gate)
            probe = re.search(r"```sh\n((?!# ).+?)\n```", CLEANUP, re.S)
            self.assertIsNotNone(probe, "缺少按收尾实际解释器运行且排他写入的非空探针")
            (root / "probe.sh").write_text(probe[1])
            cmd = ["/bin/bash", "probe.sh", "probe.txt"]
            self.assertEqual(subprocess.check_output(cmd, cwd=root, timeout=5), b"ok\n")
            self.assertNotEqual(subprocess.run(cmd, cwd=root, capture_output=True, timeout=5).returncode, 0)
            self.assertEqual((root / "probe.txt").read_bytes(), b"ok\n")


class LinkAuthority(unittest.TestCase):
    def test_missing_independent_authority_stops_before_device(self):
        # 1478209c 只有补池参数，进分享页后才发现无完整授权。
        self.assertRegex(WORKFLOW, r"委派及领锁前[^。]*references/authorization.md")
        self.assertRegex(WORKFLOW, r"无可行路径不派发、不领锁、不触机")
        before, sep, rest = AUTHORIZATION.partition("**领设备前核对取链授权**")
        self.assertTrue(sep, "缺少领设备前的原单核对")
        self.assertNotIn("启动子 Agent", before)
        gate = rest.split("**取链与采集交接**", 1)[0]
        for term in ("委派 `preflight` 前", "参数、标题", "不能授权",
                     "不申请锁", "不触机", "needs_review", "不得报空结果",
                     "直接读取", "规范链接", "不推定", "旧合同", "双锁",
                     "不得先开分享页试探", "不补默认权限"):
            with self.subTest(term=term):
                self.assertIn(term, gate)
        self.assertLess(gate.index("不申请锁"), gate.index("交给 `preflight`"))

    def test_scope_and_handoff_are_checked_at_both_ends(self):
        for body in (AUTHORIZATION, METHOD):
            for forbidden in ("101取链授权/", "独立签发"):
                self.assertNotIn(forbidden, body)
            for term in ("用户原单或受信派单", "后续更正", "单次授权不得复用", "不得外发",
                         "`decision_ref` 可省略", "business.link_check", "native_copy=true", "native_paste=true",
                         "method=HEAD", "entry_hosts", "redirect_hosts", "max_hops=2",
                         "v.douyin.com", "www.douyin.com", "www.iesdouyin.com",
                         "decision_ref", "UUID", "target_new=1", "max_attempts≤20",
                         "max_screens≤3", "授权原件引用", "有效期", "Task/run"):
                with self.subTest(term=term, workflow=body is AUTHORIZATION):
                    self.assertIn(term, body, term)
        self.assertIn("business.link_check", METHOD.partition("**原生分享面板取链**")[0], "首次设备操作前缺范围核对")
        self.assertTrue("首次设备操作前" in METHOD and "未确认的动作不得重发" in METHOD)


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
        observed = json.loads(subprocess.check_output([sys.executable, str(PARSER)], input=json.dumps(request).encode()))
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
        return json.loads(subprocess.check_output([sys.executable, str(PARSER)], input=json.dumps(request).encode()))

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
        for term in ("禁止点关闭坐标", "已选联系人", "不再触碰"):
            self.assertIn(term, PANEL)
        self.assertIn("送达未知", EXCEPTIONS)

    def test_live_panel_controls_and_safe_exit(self):
        hits = self.observe(CANCEL + LINK)["matches"]
        self.assertEqual(hits["取消"]["center"], [675, 783])
        self.assertEqual(hits["分享链接"], {"count": 1, "center": [648, 1095]})
        self.assertEqual([hits[label]["count"] for label in ("复制链接", "发送")], [0, 0])
        for term in ("连续两次", "系统返回一次", "原槽位"):
            self.assertIn(term, PANEL)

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
        self.assertIn("采集和收尾合计", EXCEPTIONS)
        self.assertIn("不重放", EXCEPTIONS.partition("采集和收尾合计")[2].splitlines()[0])

    def test_return_review_keeps_the_pre_action_proof_and_single_back(self):
        rule = PANEL.partition("4. ")[2].partition("5. ")[0]
        before, _, after = rule.partition("系统返回一次")
        self.assertIn("连续两次独立获取当前树和原始截图", before)
        self.assertNotIn("image_only", before)
        for text in (after, *(doc.partition("采集和收尾合计")[2] for doc in (EXCEPTIONS, CLEANUP))):
            for term in ("image_only", "返回回执", "原槽位", "两张", "作者", "文案",
                         "原图", "冲突", "不重放"):
                with self.subTest(term=term):
                    self.assertIn(term, text)
        self.assertIn("收尾不得恢复采集或粘贴", EXCEPTIONS)
        self.assertIn("已证实为空且聚焦", PANEL)

    def test_missing_duplicate_and_competing_targets(self):
        # 从原件派生的反例，不计作实机回执。
        self.assertEqual(self.observe(CANCEL)["matches"]["分享链接"]["count"], 0)
        self.assertIsNone(self.observe(LINK + LINK)["matches"]["分享链接"]["center"])
        hits = self.observe(LINK + CANCEL.replace("取消", "复制链接"))["matches"]
        self.assertEqual(hits["复制链接"]["count"] + hits["分享链接"]["count"], 2)
        self.assertIn("两标签合计仅一个", PANEL)
        self.assertIn("不重复复制或粘贴", PANEL)


if __name__ == "__main__":
    unittest.main()
