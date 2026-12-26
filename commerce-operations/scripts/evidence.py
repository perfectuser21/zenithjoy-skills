"""核对本机已采集的快照或角色回执。"""
import argparse
import ast
import contextlib
import importlib.util
import json
import math
import os
import re
import stat
import sys
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import window_proof

FLOWS = json.loads(Path(__file__).resolve().parents[1].joinpath("flows.json").read_text())
WORKERS = {"production": ("plan", "m1", "m4", "verify"), "operations": ("send", "project")}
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


def unique_fields(pairs):
    row = dict(pairs)
    if len(row) != len(pairs):
        raise ValueError()
    return row


def original(root, relative, limit, *, public=False, heartbeat=False):
    if root.resolve() != root or not re.fullmatch(r"[\w.-]+(?:/[\w.-]+)?", relative, re.ASCII):
        raise ValueError()
    parts = relative.split("/")
    if any(part in (".", "..") for part in parts):
        raise ValueError()
    with contextlib.ExitStack() as stack:
        directory = None
        trusted = True
        for name in (root, *parts[:-1]):
            directory = os.open(name, os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=directory)
            stack.callback(os.close, directory)
            info = os.fstat(directory)
            trusted &= info.st_uid == os.getuid() and not info.st_mode & (0o077 if name == root else 0o022)
        fd = os.open(parts[-1], os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=directory)
        stack.callback(os.close, fd)
        info = os.fstat(fd)
        if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1 or info.st_size > limit:
            raise ValueError()
        trusted &= info.st_uid == os.getuid() and not info.st_mode & (0o022 if public else 0o077)
        # 保留旧心跳诊断，但权限不足的原件不能证明配置关闭。
        if not trusted and not heartbeat:
            raise ValueError()
        raw = os.read(fd, limit + 1)
        if len(raw) != info.st_size or os.fstat(fd).st_ctime_ns != info.st_ctime_ns:
            raise ValueError()
        return raw, trusted


def scope_source(tree, scope, *, bridge=None):
    bindings = []
    for node in tree.body:
        if (isinstance(node, ast.Assign) and len(node.targets) == 1
                and isinstance(node.targets[0], ast.Name) and node.targets[0].id == "SCOPE"
                and isinstance(node.value, ast.Constant) and node.value.value == scope):
            bindings.append((node.targets[0], None))
        if isinstance(node, ast.ImportFrom) and not node.level:
            bindings.extend((alias, node.module) for alias in node.names
                            if alias.name == "SCOPE" and alias.asname is None)
    (binding, module), = bindings
    allowed = {binding}
    if bridge is not None:
        for stmt in tree.body:
            if not isinstance(stmt, ast.ImportFrom) or stmt.level or stmt.names[0].name != "*":
                continue
            if stmt.lineno < binding.lineno:
                allowed.add(stmt.names[0])
            elif stmt.module == "port_rules":
                raw, _ = original(bridge, "port_rules.py", 131072, public=True)
                rules = ast.parse(raw.decode("utf-8"))
                if any(isinstance(t, ast.alias) and t.name == "*" or
                       getattr(t, "id", None) == "SCOPE" or getattr(t, "name", None) == "SCOPE"
                       or getattr(t, "asname", None) == "SCOPE" for t in ast.walk(rules)):
                    raise ValueError()
                allowed.add(stmt.names[0])
    for node in ast.walk(tree):
        if node in allowed:
            continue
        if isinstance(node, ast.Name) and not isinstance(node.ctx, ast.Load):
            name = node.id
        elif isinstance(node, ast.alias):
            name = node.asname or node.name.split(".")[0]
        elif isinstance(node, (ast.ClassDef, ast.AsyncFunctionDef, ast.FunctionDef)):
            if isinstance(node, ast.FunctionDef) and node in tree.body and node.name in ("enabled", "mode"):
                continue
            name = node.name
        else:
            continue
        if name in {"SCOPE", "enabled", "mode", "*"}:
            raise ValueError()
    return module


def stream_contract(root, scope):
    source, _ = original(root, "stream.py", 131072)
    tree = ast.parse(source.decode("utf-8"))
    module = scope_source(tree, scope)
    if module is not None:
        if module != "port_run":
            raise ValueError()
        for filename in ("port_run.py", "ops_health.py"):
            raw, _ = original(root, filename, 131072)
            bridge = root if filename == "port_run.py" else None
            if scope_source(ast.parse(raw.decode("utf-8")), scope, bridge=bridge) != "hourly_review":
                raise ValueError()
    # 只认已核对的两个函数结构。业务逻辑变化时退回待核，绝不导入执行。
    functions = [node for node in tree.body
                 if isinstance(node, ast.FunctionDef) and node.name in ("enabled", "mode")]
    enabled, mode = functions
    budget, roi = (term.comparators[0] for term in enabled.body[0].value.values[2:])
    config = mode.body[0].value.args[0].func.value.args[0]
    marker = mode.body[1].test.values[0].operand.func.value.args[0]
    message = mode.body[1].body[0].exc.args[0]
    fields = (budget, roi, config, marker, message)
    if any(not isinstance(node, ast.Constant) for node in fields):
        raise ValueError()
    values = tuple(node.value for node in fields)
    if tuple(map(type, values)) != (int, float, str, str, str) or not math.isfinite(roi.value):
        raise ValueError()
    for node in fields:
        node.value = None
    expected = ast.parse("""
def enabled(c):
    return (c.get('auto_reviewed') is True and c.get('scope') == SCOPE
            and c.get('budget') == None and c.get('roi') == None)

def mode():
    c = json.loads(P(None).read_text())
    if not P(None).exists() or not enabled(c):
        raise RuntimeError(None)
    return c
""")
    if ast.dump(ast.Module(body=functions, type_ignores=[])) != ast.dump(expected):
        raise ValueError()
    return values[:4]


def confirmed_off(root, scope):
    try:
        if not re.fullmatch(r"[0-9]{10,}(?:/[0-9]{10,}){2}", scope):
            return False
        budget, roi, config, marker = stream_contract(root, scope)
        if config.count("/") != 1 or not config.endswith(".json") or not marker.startswith("portfolio/"):
            return False
        raw, _ = original(root, config, 16384)
        row = json.loads(raw.decode("utf-8"), object_pairs_hook=unique_fields, parse_float=Decimal)
        if not isinstance(row, dict) or set(row) != {"auto_reviewed", "scope", "budget", "roi", "join"}:
            return False
        if not (row["auto_reviewed"] is False and row["scope"] == scope
                and type(row["budget"]) is int and row["budget"] == budget
                and isinstance(row["roi"], Decimal) and row["roi"] == Decimal(str(roi))
                and isinstance(row["join"], list) and all(type(v) is int for v in row["join"])):
            return False
        original(root, marker, 0, public=True)
        return True
    except Exception:
        return False


def worker_status(root, role):
    try:
        raw, trusted = original(root, f"portfolio/stream-{role}.json", 4096, heartbeat=True)
        row = json.loads(raw.decode("utf-8"), object_pairs_hook=unique_fields)
        if not isinstance(row, dict) or set(row) not in ({"time", "state"}, {"time", "state", "error"}):
            return "invalid"
        stamp = row["time"]
        if not re.fullmatch(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d(?:\.\d{1,6})?(?:Z|[+-]\d\d:[0-5]\d)", stamp):
            return "invalid"
        at = datetime.fromisoformat(stamp.replace("Z", "+00:00"))
        age = (datetime.now(timezone.utc) - at).total_seconds()
        if age < 0:
            return "invalid"
        if age > 20 * 60:
            return "stale"
        if row["state"] == "待核" and row.get("error") == "自动补片配置已关闭或变化":
            return "trusted_config" if trusted else "config"
        if "error" in row:
            return "unknown"
        return {"推进中": "running", "等待新任务": "waiting"}.get(row["state"], "unknown")
    except FileNotFoundError:
        return "missing"
    except OSError:
        return "read_error"
    except (ValueError, TypeError, OverflowError, RuntimeError):
        return "invalid"


def check_issue(key, record):
    if not isinstance(record, dict):
        return None
    state, summary = record.get("state"), record.get("summary")
    detail = record.get("detail")
    if state == "blocked" and (summary == "读取回执失败" or isinstance(detail, dict) and "error" in detail):
        return "read_error"
    if key == "market" and state not in ("ok", "waiting"):
        if state == "stale" and summary == "采样日期或榜单窗口待核":
            return "market_window"
        if state == "blocked" and summary == "采样或商品研究记录待核":
            return "market_record"
        return "market_unknown"
    if state == "stale":
        return "stale"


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

    workers = {}
    if mode == "check" and authorized:
        root = Path(health.__file__).parent
        workers = {role: worker_status(root, role) for group in WORKERS.values() for role in group}
        closed = all(state == "trusted_config" for state in workers.values()) and confirmed_off(root, scope)
        for role, state in workers.items():
            if state == "trusted_config":
                workers[role] = "closed" if closed else "config"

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
                    record = data.get(key)
                    receipt(item, record, hours)
                    if mode == "check":
                        issue = check_issue(key, record)
                        if issue:
                            item["issue"] = issue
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
        if mode == "check":
            if error and error.startswith("读取失败"):
                item["issue"] = "read_error"
            if authorized and key in WORKERS:
                item["workers"] = {role: workers[role] for role in WORKERS[key]}
            if item.get("state") == "waiting":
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
