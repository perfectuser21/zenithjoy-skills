import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).parent / "scripts/read.py"


class ReadTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.video = self.root / "clip.mkv"
        self.pack = self.root / "pack"
        self.output = self.root / "source.txt"

    def clip(self, filters):
        subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i",
                        "color=black:s=80x80:r=4:d=2," + filters,
                        "-fps_mode", "passthrough", "-c:v", "ffv1", self.video], check=True)
        self.call("scan", self.video, self.pack)
        return json.loads((self.pack / "review.json").read_text())

    def call(self, *args, fail=False):
        process = subprocess.run([sys.executable, SCRIPT, *args], capture_output=True)
        self.assertEqual(process.returncode != 0, fail, process.stderr)
        if fail:
            self.assertFalse(self.output.exists())

    def test_missing(self):
        self.call("scan", self.video, self.pack, fail=True)
        self.assertFalse(self.pack.exists())

    def test_single(self):
        review = self.clip("null")
        self.assertEqual(len(review["shots"]), 1)
        self.assertFalse((self.pack / "audio.wav").exists())

    def test_audio(self):
        subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "color=s=96x96:d=1",
                        "-f", "lavfi", "-i", "sine=duration=1", self.video], check=True)
        self.call("scan", self.video, self.pack)
        self.assertGreater((self.pack / "audio.wav").stat().st_size, 1000)
        evidence = json.loads((self.pack / "evidence.json").read_text())
        self.assertTrue(evidence["audio"])
        self.assertEqual(evidence["opening"], list(range(25)))

    def test_invalid_observations(self):
        review = self.clip("null")
        shot = review["shots"][0]
        shot.update(initial="黑色画面", camera="固定全景", handoff="定格", packaging="无",
                    overlay="无", events=[{"frame": 0, "detail": "画面静止"}])
        for value in ("第99.8秒向左转动", "00:23 转动", "待确认", "无音轨"):
            with self.subTest(action=value):
                shot["action"] = value
                (self.pack / "review.json").write_text(json.dumps(review))
                self.call("render", self.video, self.pack, self.output, fail=True)

    def test_vfr(self):
        review = self.clip("negate=enable='gte(n,4)',setpts='PTS+gte(N,3)*2'")
        self.assertEqual([s["start"] for s in review["shots"]], [0, 4])
        self.assertEqual(len(list(self.pack.glob("*.jpg"))), 8)
        args = ("render", self.video, self.pack, self.output)
        self.call(*args, fail=True)
        for shot in review["shots"]:
            shot.update(initial="手掌朝上", action="向右平移", camera="固定近景",
                        handoff="停住", packaging="无包装", overlay="广告贴纸",
                        events=[{"frame": shot["start"], "detail": "细节记录"}])
        draft = self.pack / "review.json"
        draft.write_text(json.dumps(review))
        other = self.root / "other"
        other.write_bytes(b"wrong")
        self.call("render", other, self.pack, self.output, fail=True)
        event = review["shots"][0]["events"][0]
        event["frame"] = 4
        draft.write_text(json.dumps(review))
        self.call(*args, fail=True)
        event["frame"] = 1
        draft.write_text(json.dumps(review))
        evidence = self.pack / "evidence.json"
        original = evidence.read_text()
        forged = json.loads(original)
        forged["pts"][4] = 1.49
        evidence.write_text(json.dumps(forged))
        self.call(*args, fail=True)
        evidence.write_text(original)
        self.call(*args)
        text = self.output.read_text()
        self.assertIn("1.500", text)
        self.assertIn("向右平移", text)
        self.assertNotIn("广告贴纸", text)
        self.assertNotIn("细节记录", text)


if __name__ == "__main__":
    unittest.main()
