"""只读核对小时复盘、罗盘样本或本轮可见计划。"""
import argparse
import contextlib
import hashlib
import hmac
import json
import os
import re
import sys
import tempfile
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal
from pathlib import Path
from uuid import UUID

sys.path.insert(0, str(Path(__file__).resolve().parent))
import activity
from activity import require
import window_proof as window
import evidence
from discover import identifier


def hourly(scope, result):
    folder = activity.REPORTS / "live"
    live = dict(source="live/A", valid=False, unbound=0)
    result["live"] = live
    require(folder.resolve() == folder and folder.is_dir() and folder.stat().st_uid == os.getuid()
            and not folder.stat().st_mode & 0o077)
    paths = []
    live["comparison"] = dict(available=False, reason="缺同范围完整逐条原件")
    tag = None
    for path in sorted(folder.glob("A-*.json"), reverse=True):
        require(path.resolve() == path and path.is_file() and path.stat().st_uid == os.getuid()
                and not path.stat().st_mode & 0o077)
        parts = path.stem.rsplit("-", 2)
        if len(parts) < 3 or len(parts[-2]) != 64:
            require("scope_tag" not in json.loads(path.read_bytes()))
            live["unbound"] += 1
            continue
        if tag is None:
            tag = activity.scope_tag(folder, scope)
        if parts[-2] == tag:
            paths.append(path)
    if not paths:
        live["reason"] = "无同范围现场"
        return
    now = datetime.fromisoformat(result["at"]).astimezone(window.TZ)
    current, proof = observation(paths[0], scope, tag, now, live)
    if current is None or len(paths) < 2:
        return proof
    try:
        previous, _ = observation(paths[1], scope, tag, now, {})
        require(previous and datetime.fromisoformat(previous["finished"]) <= datetime.fromisoformat(current["started"]))
        live["comparison"] = compare_materials(previous, current)
    except (OSError, ValueError, KeyError, TypeError, AttributeError, OverflowError, RecursionError):
        live["comparison"]["reason"] = "前次缺证、异常、过期、采集重叠或毫秒时刻未递增"
    return proof


def observation(latest, scope, tag, now, live):
    row = json.loads(latest.read_bytes())
    require(row["slot"] == "A" and row["scope_tag"] == tag
            and row["plan_tail"] == scope.split("/")[1][-4:]
            and str(UUID(row["task_id"])) == row["task_id"])
    start, end = (datetime.fromisoformat(row[k]) for k in ("started", "finished"))
    require(latest.name.startswith(f"A-{start.strftime('%FT%T%z')}-{start.microsecond:06d}-")
            and start.utcoffset() == end.utcoffset() == now.utcoffset())
    live.update(task_id=row["task_id"], started=start.isoformat(), finished=end.isoformat())
    if row.get("reason") not in (None, window.PENDING):
        require(row["reason"] in activity.REASONS | {"无有效回执", "独立窗口采集失败", "独立窗口范围不符",
                                                  "独立窗口采集时间不符", "独立窗口证据不全"})
        live["reason"] = row["reason"]
        return None, None
    if not (now - timedelta(hours=1) <= start <= end <= now
            and str(start.date()) == row.get("day") == str(now.date())):
        live["reason"] = "超出当日最近一小时或时间异常"
        return None, None
    detailed = any(k in row for k in ("materials", "material_hash", "receipt_mac"))
    if detailed:
        require(hmac.compare_digest(row["receipt_mac"], activity.receipt_mac(latest.parent, row)))
        activity.check_materials(row)
    if row.get("reason") is None:
        _, proof = window.read_report(latest, latest.name[2:26], scope)
        live.update(valid=True, at=proof["at"], pages=proof["pages"], total=proof["total"],
                    pending=0, rejected=proof["audits"].get("审核不通过", 0), totals=proof["totals"])
        return (row if detailed else None), proof
    require(row["pending"] > 0 and row["usable"] is False and row["status"] == "待核")
    total = row["total"]
    audits, totals = row["audits"], row["totals"]
    require(all(window.count(row[k]) for k in ("pages", "unique", "pending", "total"))
            and 0 < total <= 500 and row["unique"] == total and row["pages"] == (total + 9) // 10
            and audits.keys() <= window.AUDITS
            and all(map(window.count, audits.values())) and sum(audits.values()) + row["pending"] == total
            and totals.keys() == window.TOTALS
            and all(map(window.count, totals.values())))
    if detailed:
        require(window.count(row["exit"]) and row["exit"] == 1)
    live.update(pages=row["pages"], total=total, pending=row["pending"], reason=window.PENDING,
                rejected=audits.get("审核不通过", 0), totals=totals)
    return (row if detailed else None), None


def snapshot(row):
    at = datetime.fromisoformat(row["at"]).astimezone(window.TZ)
    return dict(at=at.isoformat(timespec="milliseconds"), pages=row["pages"], total=row["total"],
                unique=row["unique"], pending=row["pending"], rejected=row["audits"].get("审核不通过", 0))


def compare_materials(previous, current):
    first, last = snapshot(previous), snapshot(current)
    require(first["at"] < last["at"])
    before, after = ({m["tag"]: m for m in row["materials"]} for row in (previous, current))
    pending_a, pending_b = ({k for k, m in batch.items() if not m["audit"] or not m["product"]}
                            for batch in (before, after))
    changes = []
    recovered, missing = {}, {}
    seen_both = sorted(before.keys() & after.keys())
    for tag in seen_both:
        a, b = before[tag], after[tag]
        for field in ("audit", "product"):
            if a[field] and not b[field]:
                missing.setdefault(field, []).append(tag)
            elif b[field] and not a[field]:
                recovered.setdefault(field, []).append(tag)
        if a["audit"] and b["audit"] and a["audit"] != b["audit"]:
            changes.append(dict(tag=tag, before=a["audit"], after=b["audit"]))
    return dict(available=True, before=previous["at"], after=current["at"],
                snapshots=dict(before=first, after=last),
                pending_both=sorted(pending_a & pending_b),
                pending_before_only=sorted(pending_a - pending_b),
                pending_after_only=sorted(pending_b - pending_a),
                only_before=sorted(before.keys() - after.keys()), only_after=sorted(after.keys() - before.keys()),
                seen_both=seen_both, audit_changes=changes,
                recovered=recovered, new_missing=missing,
                limit="仅为两次观察，不能据此认定平台改审、删片或补片")


def hourly_review(scope, result):
    issues = result["issues"]
    try:
        proof = hourly(scope, result)
        if proof:
            window_totals(result, proof)
    except (OSError, ValueError, KeyError, TypeError, AttributeError, OverflowError, RecursionError):
        result["live"]["reason"] = "缺现场或回执异常"
    if not result["live"]["valid"]:
        issues.append(result["live"]["reason"])
    legacy = dict(source="旧库", issues=[])
    result.update(legacy=legacy, receipt_at=None)
    try:
        health = evidence.load_health()
        require(health.SCOPE == scope)
        item = dict(diff=[], at=None)
        evidence.receipt(item, health.evaluate().get("review"), evidence.TARGETS["review"][2])
        result.update(receipt_at=item["at"], state=item.get("state"))
        issues.extend(item["diff"])
        if item.get("state") == "waiting":
            issues.append("旧回执仍在等待")
        if "旧库绑定停用或失效" not in issues:
            review(health, scope.split("/")[1], legacy)
    except Exception:
        legacy["issues"].append("旧库读取失败")
    issues.extend(legacy["issues"])


def window_totals(result, proof):
    totals, audits = proof["totals"], proof["audits"]
    rejected = audits.get("审核不通过", 0)
    result.update(source="window", snapshot_at=proof["at"], historical=False,
                  id_hash=proof["id_hash"], count=proof["unique"], settings=proof["settings"],
                  totals={"曝光": totals["曝光"], "点击": totals["点击"],
                          "消耗": format(Decimal(totals["消耗分"]) / 100, ".2f"),
                          "支付订单": totals["支付订单"], "1小时净订单": totals["净单"],
                          "GMV": format(Decimal(proof["money"]["gmv"]) / 100, ".2f"),
                          "净GMV": format(Decimal(proof["money"]["net_gmv"]) / 100, ".2f"),
                          "过审": proof["unique"] - rejected, "拒审": rejected,
                          "拒审仍出单": proof["rejected_paid"]})


def review(health, plan, result):
    data = health._snapshot()
    if not data:
        result["issues"].append("缺素材快照")
        return
    check = dict(diff=[], at=None)
    evidence.snapshot(check, data, plan, 1)
    observed = datetime.fromisoformat(check["at"]) if check["at"] else None
    historical = bool(observed and observed < datetime.now(timezone.utc) - timedelta(hours=1))
    result.update(snapshot_at=check["at"], historical=historical)
    if check["diff"]:
        result["issues"].extend(sorted({issue.rsplit(" ", 1)[-1] for issue in check["diff"]}))
        if not historical or check["diff"] != ["来源时间超出最近1小时"]:
            return
    rows = data[0].values()
    totals = {field: sum(Decimal(str(row[field])) for row in rows)
              for field in ("曝光", "点击", "消耗", "支付订单", "1小时净订单")}
    result["totals"] = {key: str(value) if key == "消耗" else int(value)
                        for key, value in totals.items()}
    statuses = [row["审核状态"] for row in rows]
    passed = ("通过", "过审", "审核通过", "通过可优化", "审核通过可优化")
    rejected = ("拒审", "拒绝", "审核拒绝", "审核不通过", "不通过")
    pending = ("审核中", "待审核", "未审核", "未送审")
    if any(s not in passed + rejected + pending for s in statuses):
        result["issues"].append("未知审核状态")
        return
    result["totals"].update(过审=sum(s in passed for s in statuses),
                            拒审=sum(s in rejected for s in statuses),
                            拒审仍出单=sum(row["审核状态"] in rejected and
                                       Decimal(str(row["支付订单"])) > 0 for row in rows))


MARKET = """
SELECT coalesce(jsonb_agg(observation), '[]')
FROM (
    SELECT DISTINCT ON (keyword)
           CASE WHEN ranked THEN jsonb_build_object(
               'keyword', keyword, 'window_end', stamp,
               'rows', jsonb_agg(jsonb_build_object(
                   'category', j->'research_scope', 'video_key', j->'video_key',
                   'shop', j->'payload'->'shop', 'product', j->'payload'->'product',
                   'scope', j->'payload'->'category', 'period', j->'payload'->'period',
                   'state', j->'payload'->'state', 'key', j->'payload'->'key')))
           ELSE jsonb_build_object('keyword', keyword, 'day', stamp, 'samples', count(*))
           END AS observation
    FROM (
        SELECT coalesce(nullif(j->'keyword', 'null'::jsonb), j->'关键词') AS keyword, ranked,
               CASE WHEN ranked THEN j->>'window_end'
                    ELSE coalesce(j->>'date', j->>'day', j->>'日期', j->>'dt', j->>'stat_date', j->>'sample_date')::date::text
               END AS stamp, j
        FROM (SELECT to_jsonb(m) AS j FROM portfolio.market AS m) AS source
        CROSS JOIN LATERAL (SELECT j ?| array['window_end','window_start','payload','video_key',
                                              'research_scope','captured_at','start_date','end_date'] AS ranked) AS kind
    ) AS samples
    GROUP BY keyword, ranked, stamp
    ORDER BY keyword, ranked DESC, (ranked AND stamp = '{cutoff}') DESC NULLS LAST, stamp DESC
) AS observations
"""


def market_batch(health, result, today, rows):
    require(result["state"] == "ok" and not result["issues"])
    require(health.SCOPE == "/".join((health.ACCOUNT, health.PLAN, health.PID)))
    anchor = json.loads((Path(health.__file__).parent / "portfolio/anchor.json").read_text())
    plan, category, shop = (str(UUID(anchor[k])) for k in ("plan", "cat", "research_shop"))
    q = health.q
    batch = json.loads(health.db.sql(f"""
        SELECT json_build_object('at', r.at, 'status', r.status, 'slot', r.details->'slot',
                                 'end', b.window_end, 'product', b.product, 'body', b.body)
        FROM (SELECT * FROM portfolio.runs AS runs WHERE phase='调度' AND scope='market'
              ORDER BY at DESC, id DESC LIMIT 1) AS r
        CROSS JOIN portfolio.briefs AS b
        WHERE b.shop='{shop}'::uuid AND b.research_scope='{category}'::uuid AND b.keyword='消毒片'
          AND b.product=(SELECT (array_agg(product))[1] FROM portfolio.bindings AS binding WHERE active
              AND plan_page='{plan}'::uuid AND category='{category}'::uuid
              AND account={q(health.ACCOUNT)} AND plan={q(health.PLAN)}
              AND platform_product={q(health.PID)} HAVING count(*)=1)
        ORDER BY b.window_end DESC LIMIT 1
    """))
    at = datetime.fromisoformat(batch["at"])
    require(batch["status"] == "完成" and batch["slot"] == str(today)
            and at.utcoffset() is not None and at == datetime.fromisoformat(result["receipt_at"])
            and at.astimezone(window.TZ).date() == today and at <= datetime.now(timezone.utc))
    end = str(today - timedelta(days=1))
    start = str(today - timedelta(days=7))
    body = batch["body"]
    product = str(UUID(batch["product"]))
    require(batch["end"] == end and body["keyword"] == "消毒片" and body["shop"] == shop
            and body["category"] == category and body["product"] == product)
    keys = body["samples"]
    require(isinstance(keys, list) and keys and all(re.fullmatch("[a-f0-9]{64}", key) for key in keys))
    expected = set(keys)
    require(len(keys) == len(expected))
    group, = (row for row in rows if row["keyword"] == "消毒片" and row["window_end"] == end)
    require(isinstance(group["rows"], list))
    prefix = "/".join((shop, category, product, "消毒片", end))
    matched = []
    for row in group["rows"]:
        if (row["shop"] == shop and row["category"] == row["scope"] == category
                and row["product"] == product and row["period"] == start
                and row["state"] == "待核洗衣口播" and row["key"] in expected
                and row["video_key"] == hashlib.sha256((prefix + row["key"]).encode()).hexdigest()):
            matched.append(row["key"])
    require(len(matched) == len(expected) and set(matched) == expected)
    return dict(keyword="消毒片", day=str(today), samples=len(matched))


def market(health, result):
    today = datetime.now(window.TZ).date()
    rows = health.db.sql(MARKET.format(cutoff=today - timedelta(days=1)))
    result.update(current=[], historical=[])
    try:
        if isinstance(rows, str):
            if rows.lstrip().startswith("[") and rows.rstrip().endswith("]"):
                rows = json.loads(rows)
            else:
                rows = [line.split("\t" if "\t" in line else "|") for line in rows.strip().splitlines()]
        if not rows:
            result["issues"].append("缺罗盘样本")
            return
        require(isinstance(rows, (list, tuple)))
        if any(isinstance(row, dict) and "window_end" in row for row in rows):
            result["current"].append(market_batch(health, result, today, rows))
            return
        for row in rows:
            if isinstance(row, dict):
                require(row.keys() == {"keyword", "day", "samples"})
                key, day, count = row["keyword"], row["day"], row["samples"]
            else:
                require(isinstance(row, (list, tuple)))
                key, day, count = row
            require(evidence.present(key) and key.isprintable() and day and identifier(str(count)) and int(count) > 0)
            observed = date.fromisoformat(str(day))
            require(str(observed) == str(day))
            if observed > today:
                result["issues"].append("样本日期在未来")
                continue
            bucket = "current" if observed == today else "historical"
            result[bucket].append(dict(keyword=key, day=str(day), samples=int(count)))
        if result["historical"]:
            result["issues"].append("含历史样本")
    except (OSError, KeyError, ValueError, TypeError, AttributeError, OverflowError):
        result["issues"].append("缺同批完整罗盘采样证据")


def local(mode, scope, result):
    item, = evidence.probe(mode, scope)["items"]
    issues = result["issues"]
    issues.extend(item["diff"])
    state = item.get("state")
    result.update(receipt_at=item["at"], state=state if state in ("ok", "waiting") else None)
    if state == "waiting":
        issues.append("旧回执仍在等待")
    if "window_issue" in item:
        result.update(source="window", historical=item["window_issue"] == "独立窗口已过期")
        return 0
    if "window" in item:
        proof = item["window"]
        window_totals(result, proof)
        return 0
    if "旧库绑定停用或失效" in issues:
        return 0
    if any(i.startswith("读取失败 ") for i in issues):
        return int("读取失败 FileNotFoundError" not in issues)
    if "范围格式错误" in issues or "本机范围不符" in issues:
        return 0
    health = evidence.load_health()
    if health.SCOPE != scope:
        issues.append("本机范围不符")
    elif mode == "review":
        review(health, scope.split("/")[1], result)
    else:
        market(health, result)
    return 0


def fresh(record, key, issues):
    item = dict(diff=[])
    try:
        evidence.timestamp(item, record.get("at"), 3)
    except ValueError:
        item["diff"].append("时间无效")
    issues.extend(f"{key} {issue}" for issue in item["diff"])


def coverage(latest, pages, result):
    issues = result["issues"]
    registry = json.loads(latest.read_text())
    fresh(registry, "200", issues)
    partial = latest.with_name("partial.json")
    if partial.exists() and registry.get("at"):
        failed = json.loads(partial.read_text())
        if datetime.fromisoformat(failed["at"]) >= datetime.fromisoformat(registry["at"]):
            issues.append(f"200 新近失败 {failed.get('errors')}")
    records = registry.get("records") or {}
    accounts = {k: v.get("slot") for k, v in records.items() if k.startswith("account:")}
    plans = {k: v.get("product") for k, v in records.items() if k.startswith("plan:")}
    if (registry.get("ok") is not True or registry.get("coverage") != "registration_only"
            or registry.get("errors") or not accounts or registry.get("accounts") != len(accounts)
            or registry.get("plans") != len(plans) or len(set(accounts.values())) != len(accounts)):
        issues.append(f"200 登记不完整 {registry.get('errors')}")
    for key in registry.get("missing", []):
        if key.startswith(("account:", "plan:")):
            issues.append(f"{key} 登记缺失")
    seen, visible, added = set(), set(), []
    batch = json.loads(pages.read_text())
    if not isinstance(batch, list):
        raise TypeError()
    for index, page in enumerate(batch, 1):
        account = page.get("account")
        if page.get("error"):
            issues.append(f"第{index}户 {page['error']}")
        if not isinstance(account, str) or not identifier(account):
            issues.append("缺完整账户ID")
            continue
        key = f"account:{account}"
        fresh(page, key, issues)
        if page.get("binding_active", True) is not True:
            issues.append(f"{key} 旧库绑定停用或未知")
        if key in seen:
            issues.append(f"{key} 重复")
        seen.add(key)
        if key not in accounts:
            added.append(key)
        elif not evidence.present(accounts[key]) or accounts[key] != page.get("slot"):
            issues.append(f"{key} 入口不符")
        rows = page.get("plans")
        if not isinstance(rows, list):
            issues.append(f"{key} 缺计划页")
            continue
        if (page.get("complete") is not True or type(page.get("total")) is not int
                or page["total"] != len(rows)):
            issues.append(f"{key} 分页不完整")
        for row in rows:
            plan, product = row.get("plan"), row.get("product")
            if not isinstance(plan, str) or not identifier(plan):
                issues.append(f"{key} 缺计划ID")
                continue
            ref = f"plan:{account}:{plan}"
            if ref in visible:
                issues.append(f"{ref} 重复")
            visible.add(ref)
            if ref not in plans:
                added.append(ref)
            if (not isinstance(product, str) or not identifier(product)
                    or ref in plans and product != plans[ref]):
                issues.append(f"{ref} 商品未核或不符")
    issues.extend(f"{key} 未见" for key in sorted((accounts.keys() - seen) | (plans.keys() - visible)))
    if added:
        issues.append("新增待核")
    result.update(new=sorted(added), visible=sorted(visible), accounts=sorted(seen))


def save(directory, result):
    if directory.parent.resolve() != Path(os.path.abspath(directory.parent)):
        raise PermissionError()
    directory.mkdir(mode=0o700, exist_ok=True)
    if (directory.is_symlink() or directory.stat().st_uid != os.getuid()
            or directory.stat().st_mode & 0o077):
        raise PermissionError()
    prefix = result["mode"] + "-" + result["at"].replace(":", "-")
    with tempfile.NamedTemporaryFile(dir=directory, prefix=prefix, delete=False, mode="w") as f:
        json.dump(result, f, ensure_ascii=False, allow_nan=False)
    path = Path(f.name)
    path.rename(path.with_name(path.name + ".json"))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="mode", required=True)
    for mode in ("review", "market", "coverage"):
        command = commands.add_parser(mode)
        command.add_argument("--out", type=Path)
        if mode == "coverage":
            command.add_argument("--latest", type=Path, required=True)
            command.add_argument("--pages", type=Path, required=True)
        else:
            command.add_argument("--scope", required=True)
    args = parser.parse_args()
    result = dict(mode=args.mode, at=datetime.now(timezone.utc).isoformat(), issues=[])
    code = 0
    with contextlib.redirect_stdout(None), contextlib.redirect_stderr(None):
        try:
            if args.mode == "coverage":
                coverage(args.latest, args.pages, result)
            elif args.mode == "review" and args.out == activity.REPORTS / "review":
                hourly_review(args.scope, result)
                try:
                    import observations
                    result["batches"] = observations.summary(result["at"], args.out, args.scope)
                except Exception:
                    result["batches"] = {"gap": "观测来源不可用"}
            else:
                code = local(args.mode, args.scope, result)
        except FileNotFoundError:
            result["issues"].append("缺来源文件 FileNotFoundError")
        except Exception as exc:
            result["issues"].append(type(exc).__name__)
            code = 1
        result["status"] = "异常" if code else "待核" if result["issues"] else "已核"
        if args.out:
            try:
                save(args.out, result)
            except OSError as exc:
                result["issues"].append(type(exc).__name__)
                result["status"] = "异常"
                code = 1
    print(json.dumps(result, ensure_ascii=False, allow_nan=False))
    return code


if __name__ == "__main__":
    sys.exit(main())
