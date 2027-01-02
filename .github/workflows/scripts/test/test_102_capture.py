"""复用 QualificationGuard 实载的资格脚本和 WAV 原件夹具。"""
import inspect
import tempfile


class CaptureRecovery:
    def test_hold_until_ready(self):
        from contextlib import contextmanager
        launch = self.guard["held_start"]
        log = ("[server] DEBUG: Using audio encoder: 'c2.android.flac.encoder'\n"
               "INFO: Recording started to matroska file: take.mka\n"
               "DEBUG: Demuxer 'audio': starting thread\n")
        actions = []
        @contextmanager
        def hold():
            actions.append("hold")
            try:
                yield
            finally:
                actions.append("release")
                if case == "disconnect":
                    raise OSError("unknown")
        def zero():
            actions.append("read")
            if case == "preview":
                return False
            return case != "drift" or actions.count("read") == 1
        def read():
            actions.append("log")
            if case == "interrupt":
                raise KeyboardInterrupt
            return dict(log="" if actions.count("log")==1 else log,
                        alive=True, protected=case!="unprotected",
                        remaining_ms=play if case=="expired" and actions.count("read")==2 else play+1000)
        def run():
            return launch(hold,zero,lambda:actions.append("start"),read,
                          lambda:actions.append("stop"),"take.mka",play)
        for duration in (17000,180000):
            _, play = self.guard["audio_plan"]("device","take.mka",duration,1.5,140)
            actions.clear()
            case = "ok"
            before, after = run()
            self.assertLessEqual(before,after)
            self.assertEqual(actions,["hold","read","start","log","log","read","log","release"])
        for case in ("preview","drift","unprotected","expired","interrupt","disconnect"):
            actions.clear()
            error = {"interrupt":KeyboardInterrupt,"disconnect":OSError}.get(case,ValueError)
            with self.assertRaises(error):
                run()
            if case == "preview":
                self.assertEqual(actions,["hold","read","release"])
            else:
                self.assertEqual(actions.count("release"),1)
                self.assertEqual(actions.count("start"),1)
                self.assertEqual(actions.count("stop"),1)

    def test_recorder_readiness_is_not_playback_or_file_size(self):
        check = self.guard["recorder_window"]
        encoder = "[server] DEBUG: Using audio encoder: 'c2.android.flac.encoder'\n"
        opened = "INFO: Recording started to matroska file: evidence/one.mka\n"
        demux = "DEBUG: Demuxer 'audio': starting thread\n"
        complete = encoder + opened + demux
        args, play = self.guard["audio_plan"]("bound", "one.mka", 17000, 1.5, 15)
        self.assertIn("--verbosity=debug",args)
        self.assertFalse(self.guard["probe_started"](True,bytes(32000)))
        def read(log, **overrides):
            args = dict(alive=True, protected=True, remaining_ms=play+1, play_ms=play)
            return check(log,"evidence/one.mka",**{**args,**overrides})
        self.assertEqual(read(opened + demux), "observe")
        for log in (complete,opened+demux+encoder,
                    "2026-12-19T17:54:18.039573+00:00 "+complete):
            self.assertEqual(read(log), "ready")
        for log in (complete+"DEBUG: Server disconnected\n",demux+opened+encoder,
                    complete+opened,complete.replace("one.mka","other/one.mka"),
                    complete.replace("flac","opus"),complete+"ERROR: disconnected\n",
                    complete+"DEBUG: Demuxer 'audio': end of frames\n",
                    complete+"INFO: Recording complete to matroska file: evidence/one.mka\n"):
            self.assertEqual(read(log), "stop")
        for override in (dict(remaining_ms=play),dict(remaining_ms=0),dict(play_ms=True),
                         dict(alive=False),dict(protected=False),dict(protected=1)):
            self.assertEqual(read(complete,**override), "stop")
        self.assertEqual(read(complete.rstrip()), "observe")
        self.assertEqual(read(complete+"ERROR: disconnected"), "stop")
        self.assertEqual(read(""), "observe")

    def test_short_clip_can_recover_only_within_the_original_capture(self):
        # 5055d10b 仅当轮断音，原生 108 整秒按 109 秒上界排期。
        decide = self.guard["capture_action"]
        _, cycle_ms = self.guard["audio_plan"]("device", "one.mka", 109000, 1.5, 89)
        self.assertEqual(cycle_ms, 72667)
        needed = 10200 + cycle_ms + 2000
        facts = dict(vid="v", current_vid="v", ready=True, started=True, remaining_ms=89933)
        # 原版现场把局部损坏传作整次故障。
        if "round_lost" in inspect.signature(decide).parameters:
            facts.update(round_lost=True, recovery_ms=needed)
        else:
            facts.update(failed=True)
        self.assertEqual(decide(**facts), "continue", "一轮失效提前终止了仍有余量的同次录音")
        # 20 秒后同片已自然回绕，新轮已推进 9.8 秒。整轮重新预算会误停。
        later = dict(facts, remaining_ms=69933, recovery_ms=needed - 20000)
        self.assertEqual(decide(**later), "continue")
        self.assertEqual(decide(**dict(later, recovery_ms=needed)), "stop")
        for change in (dict(failed=True), dict(current_vid="other"), dict(remaining_ms=0),
                       dict(remaining_ms=needed), dict(remaining_ms=needed - 1),
                       dict(recovery_ms=None), dict(recovery_ms=True), dict(recovery_ms=0),
                       dict(recovery_ms=-1), dict(round_lost=1)):
            with self.subTest(change=change):
                self.assertEqual(decide(**{**facts, **change}), "stop")
        for missing in ("ready", "started"):
            self.assertNotEqual(decide(**{**facts, missing: False}), "continue")

    def test_only_a_whole_new_native_cycle_can_supply_pcm(self):
        extract = self.guard["verified_pcm"]
        with tempfile.TemporaryDirectory() as folder:
            # 本轮缺 4.24 秒。下一轮实测周期与整秒估算不符，须有独立原生锚点。
            lost = b"\x01\x02" * 1084160 + bytes(67840 * 2)
            clean = b"\x03\x04" * 1168000
            raw = self.wav(folder, "one.wav", lost + clean)
            left, right = 1152000, 2320000
            bounds = dict(duration_ms=None, display_seconds=108, speed=1.5, left=left, right=right)
            self.assertIsNone(extract(raw, "v", "v", left, right, loop_periods=[1168000] * 3, **bounds))
            evidence = dict(bounds, continuous=True, start_us=72000000, end_us=145000000,
                            anchors=[("v", 0, left), ("v", 54000, 1736000), ("v", ("ended", 108), right)])
            self.assertEqual(extract(raw, "v", "v", left, right, **evidence), clean)
            self.assertIsNone(extract(raw, "v", "v", left - 1, right - 1, **evidence))
            self.assertIsNone(extract(raw, "v", "other", left, right, **evidence))
            evidence["continuous"] = False
            self.assertIsNone(extract(raw, "v", "v", left, right, **evidence))
