"""核对实际分发给主、子 Agent 的独立方法。"""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import wave

import test_registered_activity_methods as registered
from test_102_capture import CaptureRecovery


def embedded_python(body, name):
    marker = f"```python\n# {name}\n"
    _, block = body.split(marker)
    code, _ = block.split("\n```", 1)
    return code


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
        rule = body.split("**录前试读，录中被动只读。**", 1)[1].split("**启播后", 1)[0]
        for step in ("起点", "试读", "控件树", "原生时间条", "不点击", "不暂停", "不录屏",
                     "独立限时", "截图超时", "不阻塞本机停录保护", "独立计时"):
            self.assertIn(step, rule)
        for term in ("只读展开原生时间条", "不会跳转或暂停", "展开前后复核", "不能确认则不点"):
            self.assertIn(term, rule)
        self.assertLess(rule.index("试读"), rule.index("启播后"))
        self.assertLess(rule.index("停录退出"), rule.index("复核终点"))
        for guard in ("不能用估算替代实测", "断音", "剩余额度", "unknown"):
            self.assertIn(guard, body)


class CollectionBatch(unittest.TestCase):
    def setUp(self):
        installed = registered.RegisteredActivityMethods()
        self.workflow = installed.source(f"{registered.CONTROLLER}/skills/douyin-leadgen-102/SKILL.md")
        self.collect = installed.method("102-collection")

    def collection_helpers(self):
        scope = {}
        exec(embedded_python(self.collect, "verified-subset-v1"), scope)
        return scope

    def test_reserve_review_and_cleanup_before_next_candidate(self):
        margin = self.collection_helpers()["remaining_margin"]
        self.assertEqual(margin(100, 200, 240, 250, 60, 30, 30), 10)
        self.assertEqual(margin(110, 200, 240, 250, 60, 30, 30), 0)
        self.assertEqual(margin(100, 200, 210, 250, 60, 30, 30), -10)
        self.assertEqual(margin(100, 200, 240, 215, 60, 30, 30), -5)
        for missing in (None, 0, -1, True):
            self.assertIsNone(margin(100, 200, 240, 250, 60, missing, 30))
        self.assertIn("复核和收尾", self.workflow)

    def test_partial_handoff_requires_commit_readback_and_original(self):
        self.assertNotIn("已写入或已独立读回", self.collect)
        subset = self.collection_helpers()["verified_subset"]
        committed = {"4": "甲", "2": "乙，乙，乙", "3": "丙", "1": "丁"}
        original = {**committed, "2": "乙,乙,乙", "5": "仅见原件"}
        readback = {**committed, "5": "仅见原件"}
        self.assertEqual(subset(committed, readback, original), ["4", "3", "1"])
        self.assertEqual(subset(committed, {"1": "丁", "3": "不同"}, original), ["1"])
        self.assertEqual(subset(committed, readback, {}), [])
        self.assertEqual(subset({}, readback, original), [])
        self.assertEqual(subset({"1": ""}, {"1": ""}, {"1": ""}), [])
        for rule in ("committed_partial_ids", "source_run=null", "完整spans", "正式凭证"):
            self.assertIn(rule, self.workflow)

    def test_single_snapshot_is_fresh_private_and_unambiguous(self):
        code = embedded_python(self.collect, "observe-screen")
        self.assertIn(code[:80], self.collect.split("## 通用底座")[1][:1800])
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            # 模拟设备端执行原命令，失败时仍在目标文件中放入可解析的旧树。
            adb = root / "adb"
            adb.write_text("""#!/bin/sh
[ "$#:$1:$2:$3:$4:$5:$6:$7" = '8:-P:5550:-s:phone:1234:shell:-n:-T' ] || exit 2
echo call >> calls
cmd=$(printf '%s' "$8" | sed 's|/data/local/tmp/|./device/|g')
uiautomator() {
    [ "$1" = dump ] || return 2
    printf '%s' "$TREE" > "$2"
    echo status
    return "$RC"
}
eval "$cmd"
""")
            adb.chmod(0o700)
            (root / "device").mkdir()
            tree = '<hierarchy><node text="秘密"/><node text="重"/><node content-desc="重"/></hierarchy>'

            def observe(xml, rc=0, name="screen.xml", budget="3000"):
                result = subprocess.run(
                    [sys.executable, "-c", code, "5550", "phone:1234", name, budget],
                    cwd=root, input='["秘密","重","缺"]', text=True, capture_output=True,
                    env=dict(os.environ, PATH=tmp + ":/usr/bin:/bin", TREE=xml, RC=str(rc)),
                    timeout=5)
                self.assertNotIn("秘密", result.stdout + result.stderr)
                self.assertEqual(list((root / "device").iterdir()), [])
                return result

            target = root / "screen.xml"
            for xml, rc in [(tree, 1), ("<hierarchy/>", 0), (tree[:-1], 0)]:
                self.assertNotEqual(observe(xml, rc).returncode, 0)
                self.assertFalse(target.exists())
            self.assertNotEqual(observe(tree, budget="0").returncode, 0)
            self.assertNotEqual(observe(tree, name="../escape.xml").returncode, 0)
            result = observe(tree)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(json.loads(result.stdout), {
                "sha256": hashlib.sha256(tree.encode()).hexdigest(), "matches": [0, None, None]})
            self.assertNotEqual(observe(tree.replace("秘密", "新")).returncode, 0)
            self.assertEqual(target.read_text(), tree)
            self.assertEqual((root / "calls").read_text().splitlines(), ["call"] * 4)

    def test_local_renewal_requires_a_single_owner_and_fresh_readback(self):
        preflight = registered.RegisteredActivityMethods().method("102-preflight")
        rule = next((p for p in preflight.split("\n\n") if "lock-refresh" in p), "")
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


class MethodOwnership(unittest.TestCase):
    def test_workflows_delegate_concrete_operations(self):
        installed = registered.RegisteredActivityMethods()
        for number in range(101, 105):
            body = installed.source(f"{registered.CONTROLLER}/skills/douyin-leadgen-{number}/SKILL.md")
            with self.subTest(number=number):
                for operation in ("adb -P", "uiautomator dump", "screencap -p", "lock-refresh",
                                  "runtime_config.workspace.platform", "leadgen_bridge_outbox",
                                  "缺口除以", "有剩余额度时复试"):
                    self.assertNotIn(operation, body)

    def test_partial_scoring_and_simulated_outreach(self):
        installed = registered.RegisteredActivityMethods()
        prefix = f"{registered.CONTROLLER}/skills/douyin-leadgen-"
        scoring = installed.source(prefix + "103/SKILL.md")
        for rule in ("单项缺证", "继续其余独立项", "全批未决不算空队列", "同租户",
                     "上游提交", "原生身份", "评分已独立读回", "不重复评分"):
            self.assertIn(rule, scoring)
        outreach = installed.source(prefix + "104/SKILL.md")
        for rule in ("发送未知只对账，不重发", "一次性额度", "飞书另核已确认配送", "不串单、不双写"):
            self.assertIn(rule, outreach)
        for name in ("preflight", "send-dm", "write-back", "cleanup"):
            method = installed.method("104-" + name)
            self.assertIn("模拟只在隔离样本", method)
            self.assertIn("禁止认领、占额、实发或写回真实记录", method)

    def test_shortfall_and_single_submission(self):
        installed = registered.RegisteredActivityMethods()
        discovery = installed.method("101-collect-videos")
        for phrase in ("actual_new", "target_new", "未满不等同失败"):
            self.assertIn(phrase, discovery)
        self.assertNotIn("新摘要的 WAV 重提", installed.method("102-qualification"))


class QualificationGuard(CaptureRecovery, unittest.TestCase):
    def setUp(self):
        body = registered.RegisteredActivityMethods().method("102-qualification")
        self.guard = {}
        self.code = embedded_python(body, "qualification-guard-v1")
        exec(self.code, self.guard)

    def wav(self, tmp, name, pcm):
        path = str(Path(tmp) / name)
        with wave.open(path, "wb") as stream:
            stream.setparams((1, 2, 16000, 0, "NONE", ""))
            stream.writeframes(pcm)
        return path

    def test_offline_audio_review(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "guard.py").write_text(self.code)
            (root / "take.mka").write_bytes(b"private")
            pcm = b"\xfd\xff\x04\x00" * 8000
            self.wav(tmp, "all.wav", bytes(8000) + pcm + bytes(8000))
            clip = Path(self.wav(tmp, "cut.wav", pcm))
            probe = dict(format=dict(size="7", format_name="matroska,webm"),
                         streams=[dict(codec_type="audio", codec_name="flac", sample_rate="48000", time_base="1/1000")],
                         frames=[dict(pts=t, nb_samples=24000) for t in (15, 515, 1015)])
            facts = dict(recording_path="take.mka", probe="probe.json", source="all.wav", audio_path="cut.wav",
                         vid="private", recorded_vid="private", start=4000, end=20000, speed=1.5, continuous=True,
                         duration_ms=None, display_seconds=1, left=4000, right=20000, start_us=250000, end_us=1250000,
                         anchors=[("private", 0, 4000), ("private", 600, 10400), ("private", ("ended", 1), 20000)],
                         capture_max_seconds=2, asr_max_request_seconds=1)

            def review(rc=0, **changes):
                (root / "probe.json").write_text(json.dumps(probe))
                run = subprocess.run([sys.executable, "-I", "-S", "guard.py"], cwd=root, capture_output=True,
                                     text=True, input=json.dumps({**facts, **changes}), timeout=5)
                self.assertEqual((run.returncode, run.stderr), (rc, ""))
                self.assertTrue(run.stdout, "缺少音轨核验摘要")
                self.assertNotIn("private", run.stdout)
                return json.loads(run.stdout)

            result = review()
            self.assertEqual(result, review())
            self.assertEqual((result["source_samples"], result["duration_seconds"], result["peak"]), (24000, 1, 4))
            self.assertEqual(result["audio_sha256"], hashlib.sha256(clip.read_bytes()).hexdigest())
            self.assertEqual(result["recording_sha256"], hashlib.sha256(b"private").hexdigest())
            for field, value, issue in (("anchors", [], "bounds"), ("recorded_vid", "other", "vid"),
                                        ("capture_max_seconds", 1, "limits"), ("asr_max_request_seconds", 0.9, "limits"),
                                        ("source", "missing.wav", "source"), ("probe", "../probe.json", "probe")):
                self.assertEqual(review(1, **{field: value})["review"], issue)
            (root / "take.mka").write_bytes(b"changed file")
            self.assertEqual(review(1), {"review": "probe"})
            (root / "take.mka").write_bytes(b"private")
            (root / "all.wav").write_bytes((root / "all.wav").read_bytes()[:-2])
            self.assertEqual(review(1)["review"], "slice")
            self.wav(tmp, "all.wav", bytes(8000) + pcm + bytes(8000))
            probe["frames"][1]["pts"] += 8
            measured = review()
            self.assertEqual((measured["gap_frame"], measured["gap_ms"]), (1, 8))
            probe["frames"][1]["pts"] = 15
            self.assertEqual(review(1), {"review": "pts", "frame": 1})

    def test_slice_matches_one_verified_cycle_or_long_prefix(self):
        check = self.guard["check_slice"]
        with tempfile.TemporaryDirectory() as tmp:
            cycle = b"\x10\x02" * 8000 + b"\x80\x03" * 8000
            raw = self.wav(tmp, "raw.wav", cycle * 3)
            clip = self.wav(tmp, "clip.wav", cycle)
            bounds = dict(duration_ms=1500, left=16000, right=32000, speed=1.5)
            self.assertTrue(check(raw, clip, start=16000, end=32000, **bounds))
            extract = self.guard["verified_pcm"]
            evidence = dict(bounds, continuous=True, start_us=1000000, end_us=2000000,
                            anchors=[("v", 0, 16000), ("v", 750, 24000), ("v", 1500, 32000)])
            self.assertEqual(extract(raw, "v", "v", 16000, 32000, **evidence), cycle)
            self.assertIsNone(extract(raw, "v", "other", 16000, 32000, **evidence))
            self.assertIsNone(extract(clip, "v", "v", 16000, 32000, **evidence))
            shifted = self.wav(tmp, "shift.wav", cycle[8000:] + cycle[:8000])
            self.assertFalse(check(raw, shifted, start=20000, end=36000, **bounds))
            self.assertFalse(check(raw, shifted, start=16000, end=32000, **bounds))
            for change in (dict(speed=1), dict(left=None), dict(duration_ms=3000)):
                self.assertFalse(check(raw, clip, start=16000, end=32000, **{**bounds, **change}))
            silence = self.wav(tmp, "silent.wav", bytes(96000))
            self.assertFalse(check(silence, self.wav(tmp, "empty.wav", bytes(32000)), start=16000, end=32000, **bounds))
            self.assertTrue(check(self.wav(tmp, "long.wav", cycle * 125), self.wav(tmp, "prefix.wav", cycle * 120),
                                  start=0, end=1920000, left=0, right=1920000, duration_ms=190000, speed=1.5,
                                  vid="vid", continuous=True, start_us=0, end_us=120000000,
                                  anchors=(("vid", 0, 0), ("vid", 90000, 960000), ("vid", 180000, 1920000))))

    def test_native_seconds_are_not_exact_loop_durations(self):
        check = self.guard["check_slice"]
        with tempfile.TemporaryDirectory() as tmp:
            cycle = b"\x07\x01" * 32000 + b"\x19\x02" * 1033920 + b"\x34\x03" * 32000
            raw = self.wav(tmp, "source.wav", cycle * 2)
            clip = self.wav(tmp, "cycle.wav", cycle)
            bounds = dict(speed=1.5, left=0, right=1097920, start=0, end=1097920)
            self.assertTrue(check(raw, clip, duration_ms=102930, **bounds))
            self.assertFalse(check(raw, clip, duration_ms=102000, **bounds))
            measured = dict(duration_ms=None, display_seconds=102,
                            loop_periods=(1097920, 1098000, 1098080), **bounds)
            self.assertTrue(check(raw, clip, **measured))
            for change in (dict(start=1, end=1097921), dict(end=1097919),
                           dict(loop_periods=None), dict(loop_periods=(1097920,)),
                           dict(loop_periods=(1097921, 1098000, 1098080)),
                           dict(loop_periods=(1097920, 1098000, 1100000)),
                           dict(display_seconds=103), dict(duration_ms=102000)):
                with self.subTest(change=change):
                    self.assertFalse(check(raw, clip, **{**measured, **change}))

    def test_held_start_needs_live_native_progress_not_a_drag_preview(self):
        check = self.guard["bar_advanced"]
        def point(t,x,mode="playing",vid="same"):
            return (vid,mode,t,15,704,x,1)
        # 6b5cf7c2 起播原件，横坐标来自原生进度条读回。
        start = point(0,15)
        advanced = check("same", start, point(2500,24.5))
        self.assertTrue(advanced)
        self.assertTrue(self.guard["probe_started"](advanced, b"\x01\x04"))
        self.assertFalse(self.guard["probe_started"](advanced, b""))
        self.assertFalse(check("same", ("same","playing",0,15,704,15,4.75),
                               ("same","playing",2500,15,704,24.5,4.75)))
        for other in (point(100,15.5),point(100,24.5,"preview"),point(100,24.5,vid="other"),
                      point(0,24.5),("same","playing",100,0,704,25,1),point(100,800),
                      point(100,float("nan")),None):
            self.assertFalse(check("same",start,other))
        self.assertFalse(check("same",point(-1,14.5,"held"),start))
        self.assertFalse(check("same",point(100,664.5),point(200,664.5)))

    def test_anchor_progress_cannot_exceed_selected_speed(self):
        check = self.guard["valid_bounds"]
        def valid(mid, end):
            return check(duration_ms=190000, speed=1.5, start=0, left=0, end=end, right=end,
                         start_us=0, end_us=end*1000000//16000, vid="vid", continuous=True,
                         anchors=[("vid",0,0),("vid",90000,mid),("vid",180000,end)])
        self.assertTrue(valid(960000, 1920000))
        self.assertFalse(valid(8000, 16000))
        self.assertFalse(valid(8000, 1920000))
        self.assertFalse(valid(1912000, 1920000))

    def test_last_anchor_can_fall_inside_the_final_display_second(self):
        check = self.guard["valid_bounds"]
        self.assertTrue(check(duration_ms=None, display_seconds=1, speed=1.5, start=0, left=0,
                              end=19200, right=19200, start_us=0, end_us=1200000,
                              vid="v", continuous=True,
                              anchors=[("v",0,0),("v",1500,16000),("v",("ended",1),19200)]))

    def test_native_progress_over_nominal_speed(self):
        check = self.guard["check_slice"]
        with tempfile.TemporaryDirectory() as tmp:
            source = self.wav(tmp, "raw.wav", b"\x07\x01" * 2100000)
            for duration, display, frames in ((190000, None, 2057143), (None, 102, 1170000)):
                with self.subTest(duration=duration):
                    clip = self.wav(tmp, "cut.wav", b"\x07\x01" * frames)
                    args = dict(duration_ms=duration, display_seconds=display, start=0, end=frames,
                                left=0, right=frames, speed=1.5)
                    self.assertFalse(check(source, clip, **args))
                    stop = 180000 if duration else ("ended", 102)
                    anchors = (("vid", 0, 0), ("vid", 70000, 800000), ("vid", stop, frames))
                    args.update(vid="vid", anchors=anchors, continuous=True,
                                start_us=0, end_us=128571438 if duration else 73125000)
                    self.assertTrue(check(source, clip, **args))
                    if duration:
                        self.assertTrue(check(source, clip, **{**args, "duration_ms": None, "display_seconds": 190}))
                    else:
                        self.assertFalse(check(source, clip, **{**args, "display_seconds": 103}))
                    for change in (dict(vid="other"), dict(continuous=False), dict(anchors=anchors[1:]),
                                   dict(start_us=None), dict(end_us=120000000),
                                   dict(anchors=(anchors[0], anchors[-1])),
                                   dict(anchors=(anchors[0], ("vid", 0, 800000), anchors[-1])),
                                   dict(anchors=anchors[:2] + (("other", stop, frames),)),
                                   dict(anchors=anchors[:2] + (("vid", stop, frames - 1),)),
                                   dict(anchors=anchors[:2] + (("vid", 180001, frames),)),
                                   dict(anchors=anchors[:2] + (("vid", 179999, frames),)),
                                   dict(end=frames - 1), dict(speed=1)):
                        with self.subTest(change=change):
                            self.assertFalse(check(source, clip, **{**args, **change}))

    def test_nonzero_pts_round_each_boundary(self):
        with tempfile.TemporaryDirectory() as tmp:
            pcm = b"\x80\x01" * 2073144
            source = self.wav(tmp, "raw.wav", pcm)
            clip = self.wav(tmp, "cut.wav", pcm[32000:])
            args = dict(duration_ms=190000, start=16000, left=16000, end=2073144, right=2073144,
                        speed=1.5, continuous=True, vid="vid", start_us=1000021, end_us=129571479,
                        anchors=(("vid", 0, 16000), ("vid", 70000, 816000), ("vid", 180000, 2073144)))
            self.assertTrue(self.guard["check_slice"](source, clip, **args))
            for change in (dict(start_us=1000040), dict(end_us=129571458)):
                self.assertFalse(self.guard["check_slice"](source, clip, **{**args, **change}))

    def test_whole_second_prefix(self):
        check = self.guard["check_slice"]
        with tempfile.TemporaryDirectory() as tmp:
            pcm = b"\x17\x01" * 1000000 + b"\x23\x02" * 1100000
            source = self.wav(tmp, "source.wav", pcm)
            clip = self.wav(tmp, "clip.wav", pcm[32000:4140000])
            args = dict(duration_ms=None, display_seconds=612, speed=1.5, vid="v", continuous=True,
                        left=16000, right=2070000, start=16000, end=2070000)
            self.assertFalse(check(source, clip, **args))
            points = [("v", 0, 16000, 16100), ("v", 4, 62000, 62500),
                      ("v", 90, 1040000, 1040500), ("v", 179, 2059000, 2059500),
                      ("v", 180, 2069500, 2070000)]
            args.update(seconds=points, authorized=(16000, 2070000))
            self.assertTrue(check(source, clip, **args))
            self.assertFalse(check(self.wav(tmp, "partial.wav", pcm[:1794048]), clip, **args))
            self.assertFalse(check(source, self.wav(tmp, "wrong.wav", pcm[:4108000]), **args))
            for change in (dict(seconds=points[:-1]), dict(seconds=points[1:]),
                           dict(seconds=points[:1] + points[-2:]), dict(vid="other"),
                           dict(seconds=points[:2] + [("v", 90, 64000, 65000)] + points[3:]),
                           dict(seconds=points[:2] + [("v", 90, 61000, 65000)] + points[3:]),
                           dict(seconds=points[:-1] + [("v", 181, 2069500, 2070000)]),
                           dict(seconds=points[:3] + points[-1:]), dict(continuous=False),
                           dict(authorized=None), dict(authorized=(16001, 2070000)),
                           dict(authorized=(16000, 2069999)), dict(authorized=(0, True)),
                           dict(display_seconds=179), dict(start_us=1000000), dict(anchors=[]),
                           dict(end=2069999), dict(left=15999), dict(speed=1)):
                with self.subTest(change=change):
                    self.assertFalse(check(source, clip, **{**args, **change}))

    def test_hidden_bar_183_second_video_54d93896(self):
        check = self.guard["check_slice"]
        points = [("v", 0, 8000, 8100), ("v", 4, 51000, 51500),
                  ("v", 90, 968100, 968500), ("v", 177, 1896100, 1896600)]
        policy = dict(prefix_seconds=180, padding_policy="仅限长片原生连续覆盖下限175秒、上限180秒。")
        args = dict(duration_ms=None, display_seconds=183, speed=1.5, vid="v", continuous=True,
                    left=8000, start=8000, seconds=points, authorized=(8000, 1930000))
        with tempfile.TemporaryDirectory() as tmp:
            pcm = bytes(16200) + b"\x17\x01" * 1930000
            source = self.wav(tmp, "source.wav", pcm)

            def accepts(end=1896600, **changes):
                clip = self.wav(tmp, "clip.wav", pcm[16000:2 * end])
                return check(source, clip, right=end, end=end, **{**args, **changes})

            self.assertFalse(accepts())
            self.assertTrue(accepts(**policy))
            for change in (dict(prefix_seconds=179), dict(padding_policy="175到180秒"),
                           dict(display_seconds=179), dict(continuous=False), dict(vid="other"),
                           dict(authorized=(8000, 1896599)), dict(seconds=points[:1] + points[-1:]),
                           dict(seconds=points[:2] + [("v", 90, 53000, 54000)] + points[-1:])):
                with self.subTest(change=change):
                    self.assertFalse(accepts(**{**policy, **change}))
            for second, low, high, end, valid in (
                (174, 1864100, 1864600, 1864600, False),
                (175, 1875100, 1875600, 1875600, True),
                (175, 1875100, 1875600, 1875599, False),
                (178, 1906800, 1917467, 1917467, False),
                (179, 1917500, 1918000, 1917500, True),
                (179, 1917500, 1918000, 1917501, False),
                (180, 1928100, 1928600, 1928100, False),
            ):
                with self.subTest(second=second, end=end):
                    observations = points[:-1] + [("v", second, low, high)]
                    self.assertEqual(accepts(end, seconds=observations, **policy), valid)
            source = self.wav(tmp, "missing.wav", pcm[:32000])
            self.assertFalse(accepts(**policy))
            pcm = bytes(len(pcm))
            source = self.wav(tmp, "silent.wav", pcm)
            self.assertFalse(accepts(**policy))

    def test_whole_second_probe(self):
        probe = self.guard["probe_started"]
        pcm = b"\x01\x00" * 63954 + bytes(2 * (96939 - 63954))
        zero = ("v", 0, 0, 100)
        points = [zero, ("v", 6, 70000, 70500)]
        self.assertTrue(probe(False, pcm, vid="v", seconds=points))
        self.assertFalse(probe(False, bytes(len(pcm)), vid="v", seconds=points))
        for last in (("other", 6, 70000, 70500), ("v", 0, 70000, 70500),
                     ("v", 90, 70000, 70500), ("v", 6, 99, 60000), ("v", True, 50000, 51000)):
            self.assertFalse(probe(False, pcm, vid="v", seconds=[zero, last]))
        body = registered.RegisteredActivityMethods().method("102-qualification")
        self.assertNotIn("直到停录前不截图、不读控件树", body)
        for term in ("被动只读", "原生时间条", "更换观测方法", "authorized", "seconds"):
            self.assertIn(term, body)

    def test_capture_limits_and_optional_timeouts(self):
        plan = self.guard["audio_plan"]
        decide = self.guard["capture_action"]
        for duration, expected in [(90000, 60000), (240000, 120000)]:
            args, play_ms = plan("device", "one.mka", duration, 1.5, 130)
            self.assertEqual(play_ms, expected)
            for flag in ("--no-video", "--no-control", "--require-audio", "--audio-source=playback",
                         "--force-adb-forward", "--audio-codec=flac", "--time-limit=130"):
                self.assertIn(flag, args)
        for duration, speed, budget in [(0, 1.5, 60), (30000, 1, 60), (180000, 1.5, 119)]:
            with self.assertRaises(ValueError):
                plan("device", "one.mka", duration, speed, budget)
        for elapsed, ready, started in [(9388, False, False), (19718, True, False), (18433, True, True)]:
            self.assertEqual(decide("v", "v", ready, started, 130000 - elapsed),
                             "continue" if started else "observe")
        for vid, track, remaining in [("other", True, 1000), ("v", None, 1000), ("v", True, 0)]:
            self.assertEqual(decide("v", vid, track, True, remaining), "stop")
        self.assertEqual(decide("v", "v", True, False, 1000, failed=True), "stop")

    def test_start_probe(self):
        probe = self.guard["probe_started"]
        self.assertTrue(probe(True, b"\x20\x01" * 16000))
        self.assertFalse(probe(False, b"\x20\x01" * 16000))
        self.assertFalse(probe(True, bytes(32000)))
        self.assertFalse(probe(True, b""))
        self.assertFalse(probe(True, b"\x01"))
        body = registered.RegisteredActivityMethods().method("102-qualification")
        for rule in ("独立保护提前停本单 PID", "不自动重录", "不发百炼", "不因等待或重试顺延"):
            self.assertIn(rule, body)

    def test_transport_diagnostics_preserve_type_without_leaking_message(self):
        from urllib.error import URLError
        failure = self.guard["transport_kind"]
        self.assertEqual(failure(TimeoutError("secret")), "timeout")
        self.assertEqual(failure(URLError(TimeoutError("secret"))), "url_timeout")
        self.assertEqual(failure(URLError("secret")), "url_error")
        self.assertEqual(failure(ConnectionResetError("secret")), "connection_reset")
        self.assertEqual(failure(ValueError("secret")), "other")

    def test_execution_contract_matches_declared_version(self):
        for activity in ("qualification", "collection", "cleanup"):
            with self.subTest(activity=activity):
                method = registered.RegisteredActivityMethods().method(f"102-{activity}")
                version = method.split("activity_version: ", 1)[1].splitlines()[0]
                self.assertIn(f"使用业务合同版本 `{version}`", method)

    def test_cleanup_needs_real_takeover_and_separate_device_evidence(self):
        cleanup = registered.RegisteredActivityMethods().method("102-cleanup")
        for fact in ("standalone_review_required", "续租不等于接管", "接管回执", "无在途设备动作", "不得重发转写", "不回收旧锁"):
            self.assertIn(fact, cleanup)

    def test_partial_revalidation_needs_originals_and_successful_source(self):
        method = registered.RegisteredActivityMethods().method("102-collection")
        for fact in ("原单补验", "原始提交回执", "不凭 PG 行", "不改写原终态", "正式交接仍需"):
            self.assertIn(fact, method)

    def test_errors_never_grant_a_second_submission(self):
        classify = self.guard["classify"]
        for stage in ("prepare", "connect", "submit", "response", "decode", "persist", "readback"):
            with self.subTest(stage=stage):
                self.assertEqual(classify(stage, "unknown", "", 1), "reconcile")
                self.assertEqual(classify(stage, "not_sent", "ref", 1),
                                 "recover" if stage in ("prepare", "connect") else "reconcile")
                self.assertEqual(classify(stage, "sent", "ref", 0),
                                 "resume_local" if stage in ("decode", "persist", "readback") else "reconcile")
        for budget in (0, True, 2):
            self.assertEqual(classify("connect", "not_sent", "ref", budget), "blocked")
        self.assertEqual(classify("prepare", "not_sent", "", 1), "blocked")



class ClaimReceipt(unittest.TestCase):
    def test_returning_projects_one_claim_and_never_replays_stale_input(self):
        import sqlite3
        from contextlib import closing

        body = registered.RegisteredActivityMethods().method("102-dedup")
        clause = body.split("```sql\n-- 102-claim-returning\n")[1].split("\n```")[0]
        with closing(sqlite3.connect(":memory:")) as db:
            db.executescript("""
                ATTACH ':memory:' AS zj_yuesheng_acq;
                CREATE TABLE zj_yuesheng_acq.leadgen_videos
                    (id PRIMARY KEY, line_key, video_id, process_status, harvest_batch, updated_at);
                INSERT INTO zj_yuesheng_acq.leadgen_videos VALUES (1,'line','V','待采评论','old',1);
            """)
            statement = """
                UPDATE zj_yuesheng_acq.leadgen_videos
                SET process_status='处理中:R', harvest_batch='R', updated_at=2
                WHERE id=1 AND line_key='line' AND video_id='V' AND harvest_batch='old'
            """ + clause
            db.execute("EXPLAIN " + statement).fetchall()
            self.assertEqual(db.execute(statement).fetchall(), [(1, "line", "V", "处理中:R", "R", 2)])
            self.assertEqual(db.execute(statement).fetchall(), [])


class CachedJudgmentReadback(unittest.TestCase):
    """在隔离表运行分发原文中的两个只读查询。"""

    def test_current_claim_and_original_judgment_have_separate_owners(self):
        import sqlite3
        from contextlib import closing

        body = registered.RegisteredActivityMethods().source(
            f"{registered.CONTROLLER}/skills/douyin-leadgen-102/references/verification.md")
        original = {
            "task_id": "old-task", "run_id": "old-run", "tenant_id": "tenant",
            "company_id": "company", "policy_id": "policy", "policy_version": "version",
            "audio_sha256": "audio", "asr_response_sha256": "asr",
            "policy_receipt_sha256": "receipt",
        }
        params = ["vid", "line", "current-run", *original.values()]
        with closing(sqlite3.connect(":memory:")) as db:
            db.executescript("""
                ATTACH ':memory:' AS zj_yuesheng_acq;
                CREATE TABLE zj_yuesheng_acq.leadgen_videos
                    (id, video_id, line_key, video_url, harvest_batch, judgment_status, judgment_config);
                CREATE TABLE zj_yuesheng_acq.leadgen_comments (id, line_key, source_video_url, harvest_batch);
                INSERT INTO leadgen_comments VALUES ('comment','line','url','current-run');
            """)
            db.execute("INSERT INTO leadgen_videos VALUES (1,'vid','line','url','current-run','matched',?)",
                       (json.dumps(original),))

            def lookup(phase, args):
                query = body.split(f"```sql\n-- 102-cache-{phase}\n")[1].split("\n```")[0]
                return db.execute(query, {str(i): arg for i, arg in enumerate(args, 1)}).fetchall()

            for phase in ("stage", "final"):
                if phase == "final":
                    params.append("comment")
                    self.assertFalse(lookup(phase, params))
                    db.execute("UPDATE leadgen_videos SET harvest_batch=NULL")
                    self.assertFalse(lookup("stage", params[:-1]))
                self.assertEqual(len(lookup(phase, params)), 1)
                for index in range(len(params)):
                    with self.subTest(phase=phase, parameter=index + 1):
                        changed = params.copy()
                        changed[index] = "unrelated"
                        self.assertFalse(lookup(phase, changed))
            db.execute("UPDATE leadgen_comments SET source_video_url='different'")
            self.assertFalse(lookup("final", params))

if __name__ == "__main__":
    unittest.main()
