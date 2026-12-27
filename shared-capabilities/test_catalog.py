"""用独立进程核对目录摘要、公开样本与边界情况。"""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import unittest


BASE = Path(__file__).resolve().parent
CATALOG = json.loads((BASE / "catalog.json").read_text(encoding="utf-8"))
COMMENTS = "douyin.comment-rows"


class CapabilityTests(unittest.TestCase):
    def invoke(self, name, data, error=False):
        result = subprocess.run(
            [sys.executable, "-I", "-S", str(BASE / name / "main.py")],
            input=json.dumps(data), capture_output=True, text=True, timeout=5,
        )
        if error:
            self.assertNotEqual(result.returncode, 0)
            self.assertEqual(result.stdout, "")
            self.assertEqual(result.stderr, "INVALID_INPUT\n")
            return
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stderr, "")
        return json.loads(result.stdout)

    def test_examples(self):
        self.assertEqual(CATALOG["schema"], 1)
        self.assertEqual(set(CATALOG["capabilities"]), {COMMENTS, "android.ui-tree", "records.dedup"})
        for name, entry in CATALOG["capabilities"].items():
            digest = hashlib.sha256((BASE / name / "main.py").read_bytes()).hexdigest()
            self.assertEqual(digest, entry["sha256"])
            for example in entry["tests"]:
                with self.subTest(name=name, example=example):
                    actual = self.invoke(name, example["input"], example.get("error"))
                    self.assertEqual(actual, example.get("expected"))

    def test_avatar_scope(self):
        row = '<node text="" bounds="[0,5][200,90]" content-desc="乙,问,昨天, · 沪,回复  按钮">{}</node>'
        icon = '<node bounds="[8,6][39,37]" content-desc="乙的头像"/>'
        nested = row.replace("[0,5]", "[5,5]").format(icon)
        for children, tap in [
            ('<node visible-to-user="false">' + icon + '</node>', None),
            ("", None), (icon, [23, 21]), (nested, None),
            (icon.replace("乙", "丙"), None), (icon.replace("8,6", "8,4"), None),
            (icon.replace("39,37", "8,37"), None),
            (icon.replace("<node", '<node enabled="false"'), None),
        ]:
            with self.subTest(children=children):
                xml = "<hierarchy>" + row.format(children) + icon + "</hierarchy>"
                result = self.invoke(COMMENTS, {"xml": xml, "width": 200})
                self.assertEqual([r["tap"] for r in result["rows"]], [tap])

    def test_invalid_inputs(self):
        for xml in ["<hierarchy/>", "<other/>", "<!DOCTYPE hierarchy><hierarchy><node/></hierarchy>"]:
            self.invoke(COMMENTS, {"xml": xml, "width": 10}, True)
            self.invoke("android.ui-tree", {"xml": xml}, True)
        self.invoke(COMMENTS, {"xml": "<hierarchy><node/></hierarchy>", "width": True}, True)
        self.invoke("records.dedup", {"keys": ["甲"], "known": [None]}, True)

    def test_stable_keys(self):
        data = {"known": ["id2"], "keys": ["id1", "id2", "id1", "ID1", "id3"]}
        self.assertEqual(self.invoke("records.dedup", data), {"fresh": [0, 3, 4], "duplicates": [1, 2]})

    def test_single_snapshot(self):
        xml = '<hierarchy><node text="我" clickable="true" bounds="[0,0][8,10]"/></hierarchy>'
        batch = dict(xml=xml, labels=["我", "分享"], screen=[8, 10])
        old = self.invoke("android.ui-tree", batch)
        nodes = self.invoke("android.ui-tree", {"xml": xml})
        combined = self.invoke("android.ui-tree", dict(batch, include_nodes=True))
        self.assertEqual(combined, {**nodes, **old})
        self.invoke("android.ui-tree", dict(batch, include_nodes=1), True)

    def test_lookup(self):
        item = '<node text="我" bounds="[1,2][5,8]"/>'
        parent = '<node bounds="[0,0][8,10]" clickable="true">{}</node>'
        def check(xml, labels=None, screen=None, error=False):
            return self.invoke("android.ui-tree", {
                "xml": "<hierarchy>" + xml + "</hierarchy>",
                "labels": ["我", "分享"] if labels is None else labels,
                "screen": [8, 10] if screen is None else screen,
            }, error)
        box = parent.format(item)
        found = check(box)
        self.assertEqual(found["matches"]["我"], {"count": 1, "center": [4, 5]})
        self.assertEqual(found["matches"]["分享"], {"count": 0, "center": None})
        self.assertEqual(check(box * 2)["matches"]["我"], {"count": 2, "center": None})
        self.assertEqual(check(box.replace('text=', 'content-desc="我" text=')), found)
        for invalid in [item, box.replace("5,8", "3,4"), box.replace("8,10", "9,10"), box.replace("clickable", 'enabled="false" clickable'),
                        box.replace('text="我"', 'text="我的收藏"'), box.replace("clickable", 'visible-to-user="false" clickable')]:
            self.assertIsNone(check(invalid)["matches"]["我"]["center"])
        check(box, labels=[], error=True)
        check(box, labels=["我", "我"], error=True)
        check(box, screen=[True, 10], error=True)

    def test_nested_nodes(self):
        xml = ('<hierarchy><node bounds="[1,1][1,1]"><node resource-id="item" '
               'class="Button" content-desc="选择" bounds="[3,2][10,11]"/></node></hierarchy>')
        hidden = xml.replace("<node ", '<node visible-to-user="false" ', 1)
        self.assertEqual(self.invoke("android.ui-tree", {"xml": hidden}), {"nodes": []})
        self.assertEqual(self.invoke("android.ui-tree", {"xml": xml}), {"nodes": [{
            "id": "item", "class": "Button", "text": "", "desc": "选择",
            "bounds": [3, 2, 10, 11], "center": [6, 6],
        }]})


if __name__ == "__main__":
    unittest.main()
