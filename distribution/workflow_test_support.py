"""在原引用位置核对工作流分发资料，保持授权、交接、收尾的相对顺序。"""
import hashlib
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "business-skills/zenithjoy"
FILES = {row["path"]: row for row in json.loads(
    (ROOT / "distribution/catalog.json").read_text())["profiles"]["zenithjoy"]["files"]}


def workflow_text(path):
    text = path.read_text()
    if not re.fullmatch("douyin-leadgen-10[2-5]", path.parent.name):
        return text
    header = text.split("\n---\n", 1)[0]

    def reference(match):
        relative = match[1]
        name = str((path.parent / relative).relative_to(BASE))
        entry = FILES[name]
        data = (path.parent / relative).read_bytes()
        if (f"    - {name}\n" not in header + "\n" or ROOT / entry["source"] != BASE / name
                or hashlib.sha256(data).hexdigest() != entry["sha256"]):
            raise AssertionError(f"分发资料与工作流引用不一致 {name}")
        return data.decode().split("\n", 1)[1].strip()

    return re.sub(r"(?m)^\[[^\n]+?\]\((references/[a-z-]+\.md)\)\s*。$", reference, text)
