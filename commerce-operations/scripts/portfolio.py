"""按浏览器核对单轮离线清单，输出确认范围和逐计划建议。"""
import json
import sys
from collections import defaultdict
from datetime import datetime, timedelta

from route import text

FIELDS = ("plan", "product", "shop", "link", "item")


def timestamp(value):
    if text(value):
        try:
            stamp = datetime.fromisoformat(value)
            if stamp.tzinfo:
                return stamp
        except ValueError:
            pass
    return None


def group(rows, key):
    invalid = []
    groups = defaultdict(list)
    for index, row in enumerate(rows):
        if not isinstance(row, dict) or not text(row.get(key)):
            invalid.append(index)
            continue
        groups[row[key]].append(row)
    return groups, invalid


def inventory(rows, account, *, catalog=False):
    if not isinstance(rows, list):
        return None
    required = ("plan", "product", "link", "item") if catalog else FIELDS
    plans = {}
    for row in rows:
        if not isinstance(row, dict) or not all(text(row.get(k)) for k in required):
            return None
        if row.get("account", account) != account or row["plan"] in plans:
            return None
        plan = {k: row.get(k) for k in FIELDS}
        if catalog and "mode" in row:
            plan["mode"] = row["mode"]
        plans[row["plan"]] = plan
    return plans


def counts(rows):
    return dict(items=len({r["item"] for r in rows}),
                links=len({(r["shop"], r["link"]) for r in rows}), plans=len(rows))


def plan_blocker(expected, observed):
    mode = expected.get("mode", "active")
    if mode != "active":
        return mode if mode in ("disabled", "reserve") else "invalid_mode"
    if not text(expected["shop"]):
        return "unknown_shop"
    if any(expected[k] != observed[k] for k in FIELDS):
        return "conflict"
    return None


def inspect_account(account, entries, bindings, scans, batch, now):
    entry = entries[0]
    browser = entry.get("browser")
    mode = entry.get("mode")
    result = dict(account=account, browser=browser, mode=mode, counts=None,
                  changes=[], work=[], observed=[])
    if len(entries) != 1 or (text(browser) and len(bindings[browser]) != 1):
        return dict(result, status="binding_conflict")
    if mode in ("disabled", "reserve"):
        return dict(result, status=mode, unexpected_scan=text(browser) and browser in scans)
    if mode != "active" or not text(browser):
        return dict(result, status="invalid_binding")
    samples = scans.get(browser, [])
    if len(samples) != 1:
        return dict(result, status="duplicate_scan" if samples else "missing_scan")
    scan = samples[0]
    result.update(actual=scan.get("account"), ref=scan.get("ref"), at=scan.get("at"))
    if scan.get("account") != account:
        return dict(result, status="wrong_account")
    at = timestamp(scan.get("at"))
    if scan.get("round") != batch or not at or not timedelta() <= now - at <= timedelta(hours=1):
        return dict(result, status="invalid_window")
    plans = inventory(scan.get("plans"), account)
    if (not text(scan.get("ref")) or scan.get("complete") is not True or plans is None
            or type(scan.get("total")) is not int or scan["total"] != len(plans)):
        return dict(result, status="incomplete")
    observed = list(plans.values())
    result.update(observed=observed, counts=counts(observed), status="confirmed")
    catalog = inventory(entry.get("catalog"), account, catalog=True)
    if catalog is None:
        return dict(result, reconciliation="invalid_catalog")
    result["reconciliation"] = "checked"
    for plan, row in plans.items():
        expected = catalog.get(plan)
        if not expected:
            result["changes"].append(dict(status="new", observed=row, expected=None))
        else:
            reason = plan_blocker(expected, row)
            if reason:
                result["changes"].append(dict(status=reason, observed=row, expected=expected))
                continue
        result["work"].append(dict(row, account=account, browser=browser, batch=batch,
                                   ref=scan["ref"], next="route" if expected else "scan"))
    for plan, row in catalog.items():
        if plan not in plans:
            result["changes"].append(dict(status="missing", expected=row))
    return result


def experiment_status(experiment, reports):
    report = reports.get(experiment["account"])
    if not report:
        return "unknown_account"
    if report["status"] != "confirmed":
        return report["status"]
    if report["reconciliation"] != "checked":
        return report["reconciliation"]
    for row in report["work"]:
        if row["plan"] == experiment["plan"]:
            if row["product"] != experiment["product"]:
                return "conflict"
            return "review" if row["next"] == "route" else "new"
    for change in report["changes"]:
        if change.get("observed", {}).get("plan") == experiment["plan"]:
            return change["status"]
    return "missing"


def portfolio(data):
    if not isinstance(data, dict) or not all(isinstance(data.get(k), list)
                                             for k in ("accounts", "scans", "experiments")):
        raise ValueError("需要账户、采集和实验数组")
    now = timestamp(data.get("as_of"))
    if not now or not text(data.get("round")) or not data["accounts"]:
        raise ValueError("需要带时区的核对时间、轮次和非空预期清单")
    accounts, invalid_accounts = group(data["accounts"], "account")
    bindings, _ = group(data["accounts"], "browser")
    scans, invalid_scans = group(data["scans"], "browser")
    reports = {key: inspect_account(key, entries, bindings, scans, data["round"], now)
               for key, entries in accounts.items()}
    for report in reports.values():
        report["routable"] = sum(w["next"] == "route" for w in report["work"])
    unknown = [key for key, row in reports.items() if row["counts"] is None]
    observed = [plan for row in reports.values() for plan in row["observed"]]
    confirmed = len(reports) - len(unknown)
    totals = counts(observed) if confirmed else dict(items=None, links=None, plans=None)
    experiments = []
    tracked = defaultdict(list)
    for index, entry in enumerate(data["experiments"]):
        fields = ("account", "plan", "product", "id")
        if not isinstance(entry, dict) or not all(text(entry.get(k)) for k in fields):
            experiments.append(dict(index=index, status="invalid"))
            continue
        row = {k: entry[k] for k in fields}
        tracked[tuple(row.values())].append(row)
        experiments.append(row)
    for entries in tracked.values():
        for row in entries:
            row["status"] = "duplicate" if len(entries) > 1 else experiment_status(row, reports)
    return dict(round=data["round"], as_of=data["as_of"], confirmed=dict(totals, accounts=confirmed),
                routable=sum(r["routable"] for r in reports.values()),
                unknown=unknown, invalid_accounts=invalid_accounts, invalid_scans=invalid_scans,
                unbound=[key for key in scans if key not in bindings],
                accounts=list(reports.values()), experiments=experiments, side_effects=[])


if __name__ == "__main__":
    try:
        print(json.dumps(portfolio(json.load(sys.stdin)), ensure_ascii=False, indent=2))
    except ValueError as error:
        print(json.dumps(dict(error=str(error), side_effects=[]), ensure_ascii=False))
        sys.exit(1)
