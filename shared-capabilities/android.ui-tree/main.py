"""按 XML 顺序提取有可见面积的节点。"""
import json
import re
import sys
import xml.etree.ElementTree as ET


def lookup(root, labels, screen):
    """按屏幕尺寸和完整语义标签筛选。只报告候选，绝不控制设备。"""
    if (not isinstance(labels, list) or not 1 <= len(labels) <= 32
            or any(not isinstance(x, str) or not x.strip() or len(x) > 128 for x in labels)
            or len(set(labels)) != len(labels) or not isinstance(screen, list)
            or len(screen) != 2 or any(type(x) is not int or x <= 0 for x in screen)):
        raise ValueError
    width, height = screen
    matches = {label: {"count": 0, "center": None} for label in labels}
    stack = [(root, None, True)]
    while stack:
        node, target, enabled = stack.pop()
        if node.get("visible-to-user") == "false":
            continue
        enabled = enabled and node.get("enabled") != "false"
        if node.tag == "node":
            bounds = rectangle(node)
            if node.get("clickable") == "true":
                target = bounds
            for label in {node.get("text"), node.get("content-desc")} & matches.keys():
                hit = matches[label]
                hit["count"] += 1
                hit["center"] = None
                if hit["count"] != 1 or not enabled or not bounds or not target:
                    continue
                x, y, u, v = target
                left, top, right, bottom = bounds
                if (x <= left < right <= u <= width and y <= top < bottom <= v <= height
                        and left <= (x + u) // 2 < right and top <= (y + v) // 2 < bottom):
                    hit["center"] = [(x + u) // 2, (y + v) // 2]
        stack.extend((child, target, enabled) for child in node)
    return {"matches": matches}


def rectangle(node):
    bounds = re.fullmatch(r"\[([0-9]+),([0-9]+)\]\[([0-9]+),([0-9]+)\]", node.get("bounds", ""))
    if bounds:
        left, top, right, bottom = map(int, bounds.groups())
        if left < right and top < bottom:
            return left, top, right, bottom
    return None


def extract(data):
    if not isinstance(data, dict):
        raise ValueError
    batch = {"xml", "labels", "screen"}
    if set(data) not in ({"xml"}, batch, batch | {"include_nodes"}) or type(data.get("include_nodes", False)) is not bool:
        raise ValueError
    xml = data["xml"]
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
    result = lookup(root, data["labels"], data["screen"]) if "labels" in data else {}
    if result and not data.get("include_nodes"):
        return result
    nodes = []
    for node in root.iter("node"):
        bounds = rectangle(node)
        if not bounds or node.get("visible-to-user") == "false":
            continue
        left, top, right, bottom = bounds
        nodes.append({
            "text": node.get("text", ""), "desc": node.get("content-desc", ""),
            "id": node.get("resource-id", ""), "class": node.get("class", ""),
            "bounds": [left, top, right, bottom],
            "center": [(left + right) // 2, (top + bottom) // 2],
        })
    return {**result, "nodes": nodes}


if __name__ == "__main__":
    try:
        print(json.dumps(extract(json.load(sys.stdin))))
    except (ET.ParseError, ValueError, RecursionError):
        sys.exit("INVALID_INPUT")
