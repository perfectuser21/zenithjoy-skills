"""核对本机已采集的快照或角色回执。"""
import argparse
import contextlib
import importlib.util
import json
import os
import sys
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import window_proof

FLOWS = json.loads(Path(__file__).resolve().parents[1].joinpath("flows.json").read_text())
TARGETS = {
    "hour": ("scan", "capture", 1),
    "review": ("review", "history", 3),
    "market": ("market", "compass", 24),
    "production": ("mix", "archive", 24),
    "operations": ("ops", "receipts", 3),
}


def load_health():
    os.environ["PGOPTIONS"] = "-c default_transaction_read_only=on"
    root = Path.home() / ".local/share/zenithjoy/ecommerce-assets"
    source = root / "ops_health.py"
    if not source.is_file() or source.is_symlink():
        raise FileNotFoundError()
    sys.path.insert(0, str(root))
    spec = importlib.util.spec_from_file_location("ops_health", source)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def timestamp(item, at, hours):
    if isinstance(at, str):
        at = datetime.fromisoformat(at.replace("Z", "+00:00"))
    if not isinstance(at, datetime) or at.utcoffset() is None:
        item["diff"].append("缺带时区的来源时间")
        return
    item["at"] = at.isoformat()
    age = (datetime.now(timezone.utc) - at).total_seconds()
    if not 0 <= age <= hours * 3600:
        item["diff"].append(f"来源时间超出最近{hours}小时")


def present(value):
    return isinstance(value, str) and bool(value.strip())


def metric(field, value):
    try:
        number = Decimal(str(value))
        return (number.is_finite() and number >= 0
                and (field == "消耗" or number == number.to_integral_value()))
    except InvalidOperation:
        return False


def snapshot(item, data, plan_id, hours):
    facts, plan, observed, cap = data
    timestamp(item, observed, hours)
    if not isinstance(facts, dict) or not facts:
        item["diff"].append("缺素材快照")
        return
    if not isinstance(plan, dict) or not plan:
        item["diff"].append("缺计划汇总")
    else:
        count = plan.get("在计划")
        if type(count) is not int or count != len(facts):
            item["diff"].append("汇总数量不符")
        for field in ("千川计划ID", "plan_id"):
            if field in plan and str(plan[field]) != plan_id:
                item["diff"].append("汇总计划不符")
    item["capacity_available"] = bool(cap)
    item["summary"] = f"快照含{len(facts)}条素材"
    fields = ("曝光", "点击", "消耗", "支付订单", "1小时净订单")
    for key, row in facts.items():
        if not present(key) or not isinstance(row, dict):
            item["diff"].append("素材标识或记录无效")
            continue
        if str(row.get("千川计划ID", "")) != plan_id:
            item["diff"].append(f"{key} 计划不符")
        if not present(row.get("审核状态")):
            item["diff"].append(f"{key} 缺审核状态")
        for field in fields:
            if not metric(field, row.get(field)):
                item["diff"].append(f"{key} {field}缺失或无效")


def receipt(item, record, hours):
    if not isinstance(record, dict):
        item["diff"].append("缺角色回执")
        return
    try:
        timestamp(item, record.get("at"), hours)
    except (ValueError, OverflowError):
        item["diff"].append("来源格式错误")
    state = record.get("state")
    item["state"] = state if state in ("ok", "waiting", "blocked") else None
    if item["state"] not in ("ok", "waiting"):
        item["diff"].append("角色状态阻断或未知")
    if present(record.get("summary")):
        item["summary"] = "有角色摘要"
        if any(marker in record["summary"] for marker in ("绑定停用", "绑定已停用", "绑定失效")):
            item["diff"].append("旧库绑定停用或失效")
    else:
        item["diff"].append("缺回执摘要")
    if not isinstance(record.get("detail"), dict):
        item["diff"].append("缺回执明细")


def probe(mode, scope):
    keys = ["market", "production", "operations", "review"] if mode == "check" else [mode]
    parts = scope.split("/")
    error = None
    authorized = False
    try:
        if len(parts) != 3 or any(not p or p != p.strip() for p in parts):
            error = "范围格式错误"
        else:
            health = load_health()
            if health.SCOPE != scope:
                error = "本机范围不符"
            else:
                authorized = True
                data = health._snapshot() if mode == "hour" else health.evaluate()
    except Exception as exc:
        error = f"读取失败 {type(exc).__name__}"

    items = []
    for key in keys:
        flow, activity, hours = TARGETS[key]
        item = dict(workflow=FLOWS[flow]["workflow"], activity=activity, role=key,
                    at=None, summary="缺有效证据", diff=[], side_effects=[])
        if error:
            item["diff"].append(error)
        else:
            try:
                if key == "hour":
                    snapshot(item, data, parts[1], hours)
                else:
                    receipt(item, data.get(key), hours)
            except Exception:
                item["diff"].append("来源格式错误")
        if key == "review" and authorized:
            try:
                proof = window_proof.latest(scope)
                if proof:
                    item["window"] = proof
            except window_proof.Invalid as exc:
                item["window_issue"] = str(exc)
                item["diff"].append(str(exc))
        if mode == "check" and item.get("state") == "waiting":
            item["diff"].append("角色仍在等待")
        item["healthy"] = not item["diff"]
        items.append(item)
    healthy = all(i["healthy"] for i in items)
    return dict(mode=mode, scope=scope, items=items, healthy=healthy,
                verdict="通过" if healthy else "业务阻断", side_effects=[])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("hour", "review", "check", "market"))
    parser.add_argument("--scope", required=True)
    args = parser.parse_args()
    with contextlib.redirect_stdout(None), contextlib.redirect_stderr(None):
        result = probe(args.mode, args.scope)
    print(json.dumps(result, ensure_ascii=False, allow_nan=False))
    sys.exit(0 if result["healthy"] else 1)
