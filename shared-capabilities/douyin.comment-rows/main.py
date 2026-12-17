"""按屏幕位置提取主评论，无法确定头像归属时不提供坐标。"""
import json
import re
import sys
import xml.etree.ElementTree as ET


BOUNDS = re.compile(r"\[([0-9]+),([0-9]+)\]\[([0-9]+),([0-9]+)\]")
TAIL = re.compile(r",([^,]*),\s*·\s*([^,]*),回复\s*按钮.*$", re.S)


def rectangle(node):
    match = BOUNDS.fullmatch(node.get("bounds", ""))
    if match:
        left, top, right, bottom = map(int, match.groups())
        if left < right and top < bottom:
            return left, top, right, bottom
    return None


def avatar_center(row, nick, box):
    matches = []
    pending = list(row)
    while pending:
        child = pending.pop()
        desc = child.get("content-desc", "")
        if child.tag != "node" or TAIL.search(desc):
            continue
        if desc == nick + "的头像":
            matches.append(child)
        pending.extend(child)
    if len(matches) != 1:
        return None
    avatar = matches[0]
    if any(n.get("enabled") == "false" or n.get("visible-to-user") == "false"
           for n in (row, avatar)):
        return None
    bounds = rectangle(avatar)
    if bounds:
        x1, y1, x2, y2 = bounds
        left, top, right, bottom = box
        if left <= x1 and top <= y1 and x2 <= right and y2 <= bottom:
            return [(x1 + x2) // 2, (y1 + y2) // 2]
    return None


def comments(data):
    if not isinstance(data, dict) or set(data) != {"xml", "width"}:
        raise ValueError
    xml, width = data["xml"], data["width"]
    if type(width) is not int or width <= 0:
        raise ValueError
    if not isinstance(xml, str) or "<!DOCTYPE" in xml or "\x00" in xml:
        raise ValueError
    root = ET.fromstring(xml)
    if root.tag != "hierarchy" or root.find("node") is None:
        raise ValueError
    # 父容器不可见时，子节点即使没有独立标记也不可操作。
    for parent in root.iter():
        if parent.get("visible-to-user") == "false":
            for child in parent:
                child.set("visible-to-user", "false")
    rows = []
    for row in root.iter("node"):
        if row.get("visible-to-user") == "false":
            continue
        box = rectangle(row)
        if not box or box[0] != 0 or box[2] != width or row.get("text") != "":
            continue
        nick, _, rest = row.get("content-desc", "").partition(",")
        author = rest.startswith("作者,")
        if author:
            rest = rest[len("作者,"):]
        tail = TAIL.search(rest)
        if not nick.strip() or not tail or not rest[:tail.start()].strip():
            continue
        rows.append((box[1], {
            "nick": nick, "body": rest[:tail.start()], "date": tail[1],
            "region": tail[2], "author": author, "tap": avatar_center(row, nick, box),
        }))
    rows.sort(key=lambda item: item[0])
    return {"rows": [fields for _, fields in rows]}


if __name__ == "__main__":
    try:
        print(json.dumps(comments(json.load(sys.stdin))))
    except (ET.ParseError, ValueError, RecursionError):
        sys.exit("INVALID_INPUT")
