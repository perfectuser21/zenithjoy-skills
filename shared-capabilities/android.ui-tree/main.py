"""按 XML 顺序提取有可见面积的节点。"""
import json
import re
import sys
import xml.etree.ElementTree as ET


def extract(data):
    if not isinstance(data, dict) or set(data) != {"xml"}:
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
    nodes = []
    for node in root.iter("node"):
        bounds = re.fullmatch(r"\[([0-9]+),([0-9]+)\]\[([0-9]+),([0-9]+)\]", node.get("bounds", ""))
        if bounds is None or node.get("visible-to-user") == "false":
            continue
        left, top, right, bottom = map(int, bounds.groups())
        if left >= right or top >= bottom:
            continue
        nodes.append({
            "text": node.get("text", ""), "desc": node.get("content-desc", ""),
            "id": node.get("resource-id", ""), "class": node.get("class", ""),
            "bounds": [left, top, right, bottom],
            "center": [(left + right) // 2, (top + bottom) // 2],
        })
    return {"nodes": nodes}


if __name__ == "__main__":
    try:
        print(json.dumps(extract(json.load(sys.stdin))))
    except (ET.ParseError, ValueError, RecursionError):
        sys.exit("INVALID_INPUT")
