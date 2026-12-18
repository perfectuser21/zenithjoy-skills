"""Verify the distributed Activity methods as installed by a workflow consumer."""
import hashlib
import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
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

    def source(self, path):
        entry = FILES[path]
        data = (ROOT / entry["source"]).read_bytes()
        self.assertEqual(hashlib.sha256(data).hexdigest(), entry["sha256"])
        return data.decode()


if __name__ == "__main__":
    unittest.main()
