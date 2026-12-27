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


def comments(data, height=None):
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
            "region": tail[2], "author": author, "tap": (None if height and (box[1] < 0 or box[3] > height)
                                    else avatar_center(row, nick, box)),
        }))
    rows.sort(key=lambda item: item[0])
    return {"rows": [fields for _, fields in rows]}


def panel(snapshot):
    if not isinstance(snapshot, dict) or set(snapshot) != {"xml", "width", "height"}:
        raise ValueError
    height = snapshot["height"]
    if type(height) is not int or height < 1:
        raise ValueError
    return comments({"xml": snapshot["xml"], "width": snapshot["width"]}, height)["rows"]


def relocate(data):
    if set(data) != {"before", "returned", "index"}:
        raise ValueError
    old, new = panel(data["before"]), panel(data["returned"])
    index = data["index"]
    if type(index) is not int or not 0 <= index < len(old):
        raise ValueError
    source = old[index]
    if source["author"] or source["tap"] is None:
        return {"review": "source"}

    def matches(rows):
        return [i for i, row in enumerate(rows)
                if row["nick"] == source["nick"] and row["body"] == source["body"]]

    candidates = matches(new)
    if len(matches(old)) != 1 or len(candidates) > 1:
        return {"review": "ambiguous"}
    if not candidates:
        return {"review": "missing"}
    current = new[candidates[0]]
    if any(current[k] != source[k] for k in ("author", "date", "region")):
        return {"review": "conflict"}
    if current["tap"] is None:
        return {"review": "incomplete"}
    return {"candidate_index": candidates[0]}


def process(data):
    if isinstance(data, dict):
        if "pages" in data:
            return select_batch(data)
        if "returned" in data:
            return relocate(data)
    return comments(data)


def stable_key(value):
    if not isinstance(value, str) or not value.strip():
        raise ValueError
    return value


def select_batch(data):
    if set(data) != {"pages", "remaining", "known", "bindings"}:
        raise ValueError
    remaining = data["remaining"]
    if type(remaining) is not int or remaining < 1 or not data["pages"]:
        raise ValueError
    if any(not isinstance(data[field], list) for field in ("pages", "known", "bindings")):
        raise ValueError
    seen = {stable_key(key) for key in data["known"]}
    rows, repeats, unreadable = {}, {}, []
    for page, snapshot in enumerate(data["pages"]):
        parsed = panel(snapshot)
        if not parsed:
            unreadable.append(page)
        for index, row in enumerate(parsed):
            anchor = (row["nick"], row["body"])
            rows[page, index] = row
            if not row["author"]:
                repeats[anchor] = repeats.get(anchor, 0) + 1

    bindings = {}
    for item in data["bindings"]:
        if not isinstance(item, dict) or set(item) != {"page", "row", "nick", "body", "key"}:
            raise ValueError
        pos = (item["page"], item["row"])
        if any(type(n) is not int for n in pos) or pos not in rows or pos in bindings:
            raise ValueError
        if any(item[field] != rows[pos][field] for field in ("nick", "body")):
            raise ValueError
        bindings[pos] = stable_key(item["key"])

    eligible, review = [], []
    excluded = {"author": 0, "duplicate": 0}
    for pos, row in rows.items():
        key = bindings.get(pos)
        if row["author"]:
            excluded["author"] += 1
        elif key in seen:
            excluded["duplicate"] += 1
        elif row["tap"] is None or (not key and repeats[row["nick"], row["body"]] > 1):
            review.append(pos)
        else:
            eligible.append(pos)
            if key:
                seen.add(key)
    return {"selected": eligible[:remaining], "reserve": eligible[remaining:],
            "excluded": excluded, "review": review, "unreadable": unreadable}


if __name__ == "__main__":
    try:
        data = json.load(sys.stdin)
        print(json.dumps(process(data)))
    except (ET.ParseError, ValueError, RecursionError):
        sys.exit("INVALID_INPUT")
