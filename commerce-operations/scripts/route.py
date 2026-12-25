"""逐计划核对离线快照，只向标准输出交建议。"""
import json
import sys
from collections import defaultdict
from pathlib import Path

FLOWS = json.loads((Path(__file__).resolve().parents[1] / "flows.json").read_text())


def text(value):
    return isinstance(value, str) and value.strip() == value and bool(value)


def identity(plan):
    scope = plan.get("scope") if isinstance(plan, dict) else None
    if not isinstance(scope, dict) or set(scope) != {"account", "plan", "product", "batch"}:
        return None
    if all(map(text, scope.values())):
        return scope["account"], scope["plan"], scope["batch"]


def review_status(review):
    if not isinstance(review, dict) or not text(review.get("history")):
        return "查历史"
    return "核对窗口" if review.get("claimed") is True else "未认领"


def advise(plan):
    scope = plan["scope"]
    snap = plan.get("snapshot")
    receipt = plan.get("receipt")
    result = dict(scope=scope, review=review_status(plan.get("review")),
                  protect="保留待核", next="补采", quantity=0)
    if not isinstance(snap, dict) or snap.get("scope") != scope or not text(snap.get("ref")):
        return result
    result["evidence"] = snap["ref"]
    orders = snap.get("rejected_orders")
    if type(orders) is int and orders > 0:
        result["protect"] = "拒审有单保护"
    if snap.get("fresh") is not True or snap.get("complete") is not True:
        return result
    if receipt != {"state": "none"}:
        result["next"] = "查回执"
        if isinstance(receipt, dict) and receipt.get("scope") == scope and text(receipt.get("ref")):
            result["receipt"] = receipt["ref"]
            if receipt.get("state") == "done":
                result["next"] = "复用回执"
        return result
    if snap.get("observed") is False:
        return dict(result, next="观察")
    if snap.get("observed") is not True:
        return result
    if snap.get("exposed") is False:
        return dict(result, next="查分发")
    if snap.get("exposed") is not True:
        return result
    remaining, pending, stock = (snap.get(k) for k in ("remaining", "pending", "stock"))
    if any(type(n) is not int or n < 0 for n in (orders, remaining, pending, stock)):
        return result
    slots = max(0, remaining - pending)
    gap = max(0, slots - stock)
    result.update(slots=slots, gap=gap)
    if not slots:
        return dict(result, next="无余位" if not remaining else "查回执")
    if not gap:
        return dict(result, next="ops", quantity=slots)
    for field, target in (("research", "market"), ("sources", "source")):
        if snap.get(field) is False:
            return dict(result, next=target)
        if snap.get(field) is not True:
            return result
    group = snap.get("group")
    if type(group) is not int or group < 2:
        return result
    quantity = gap // group * group
    return dict(result, next="mix" if quantity else "不足整组", quantity=quantity)


def route(plans):
    groups = defaultdict(list)
    for index, plan in enumerate(plans):
        groups[identity(plan)].append(index)
    results = [None] * len(plans)
    for key, indices in groups.items():
        first = indices[0]
        plan = plans[first]
        if key is None:
            for index in indices:
                results[index] = dict(next="补采", quantity=0, protect="保留待核")
            continue
        variants = {json.dumps(plans[i], sort_keys=True) for i in indices}
        for index in indices:
            if len(variants) > 1:
                results[index] = dict(scope=plans[index]["scope"], next="同批冲突",
                                      protect="保留待核", quantity=0)
            elif index != first:
                results[index] = dict(scope=plan["scope"], next="同批复用", prior=first, quantity=0)
            else:
                results[index] = advise(plan)
    for row in results:
        row["workflow"] = FLOWS.get(row["next"], FLOWS["scan"])["workflow"]
        row["side_effects"] = []
    return results


if __name__ == "__main__":
    try:
        data = json.load(sys.stdin)
        if not isinstance(data, list) or not data:
            raise ValueError("需要非空计划数组")
        print(json.dumps(route(data), ensure_ascii=False, indent=2))
    except ValueError as error:
        sys.exit(str(error))
