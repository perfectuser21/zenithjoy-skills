import json
import sqlite3
from collections import Counter
from contextlib import closing
from datetime import datetime, timedelta, timezone
from itertools import islice
from pathlib import Path

import continuity
from supervisor import unique

BJT = timezone(timedelta(hours=8))
PERIODS = {'A3413': '四川复查', 'A3544': '滚动七天自动观察',
           'A8106': '计划页近7天', 'B6073': '乘方当日'}


def load(path):
    if path.resolve() != path:
        raise ValueError()
    return json.loads(path.read_bytes(), object_pairs_hook=unique)


def snapshot(db, code, receipt, dates, assets, gaps, starts=None):
    at = datetime.fromisoformat(receipt['at'])
    stamp = at.strftime('%F %T')
    rows = db.execute("""
        SELECT o.material_id, m.filename, m.joined_at, o.views, o.net1h_orders, o.source
        FROM observation o LEFT JOIN media m USING(scope,material_id)
        WHERE o.scope=? AND o.observed_bjt=? AND o.period=? AND o.window_start=? AND o.window_end=?
    """, (code, stamp, PERIODS[code], *dates))
    seen = set()
    materials = {}
    views = net = 0
    for key, name, joined, impressions, orders, source in rows:
        if key in seen or key not in assets:
            gaps['重复或未知素材'] += 1
            return {}, None
        seen.add(key)
        asset = assets[key]
        if starts is not None:
            starts[key] = asset.get('joined') or joined
        if type(impressions) is not int or impressions < 0:
            gaps['曝光无效'] += 1
        if type(impressions) is int:
            views += impressions
        if type(orders) is int:
            net += orders
        invalid = not source or any(type(v) is not int or v < 0 for v in (impressions, orders))
        if invalid:
            gaps['缺指标或来源'] += 1
        if type(orders) is not int or orders < 0:
            gaps['净单无效'] += 1
        if not key or not name:
            gaps['缺ID'] += 1
        elif name != asset['name']:
            gaps['换版'] += 1
        elif not joined or not asset.get('joined'):
            gaps['缺加入时间'] += 1
        elif joined != asset['joined'] or joined > stamp:
            gaps['换版'] += 1
        elif not invalid:
            start = datetime.strptime(joined, '%Y-%m-%d %H:%M:%S').replace(tzinfo=BJT)
            materials[key] = dict(id=key, joined_at=start.isoformat(), impressions=impressions, net=orders)
    missing = assets.keys() - seen
    if missing:
        gaps['未见'] += len(missing)
    counts = receipt['counts']
    if (type(counts['views']) is not int or views != counts['views']
            or code != 'B6073' and (type(counts['net']) is not int or net != counts['net'])):
        gaps['汇总不符'] += 1
        return {}, len(seen)
    return materials, len(seen)


def evaluate(groups, now, previous):
    path = Path(__file__).with_name('experiments.py')
    if not path.is_file() or path.is_symlink():
        return dict(rules='规则未就绪')
    import experiments
    if Path(experiments.__file__).resolve() != path.resolve():
        return dict(rules='规则未就绪')
    reports = experiments.reviews(groups, now)
    if len(reports) != len(groups):
        raise ValueError()
    due = set()
    changes = set()
    distribution = dict.fromkeys(continuity.DISTRIBUTIONS, 0)
    next_at = []
    valid = 0
    for group, report in zip(groups, reports):
        if report['id'] != group['id'] or report['status'] not in ('观察', '主复查', '阻断'):
            raise ValueError()
        if report['status'] == '阻断':
            continue
        distribution[report['distribution']] += 1
        next_at.append(report['next_at'])
        valid += 1
        due.update(report['due'])
        latest = group['observations'][-1]['source']
        for event in report['signals']:
            if event['source'] == latest and event.get('previous'):
                change = (event['kind'], event['id'])
                if change not in previous:
                    changes.add(change)
    return dict(distribution=distribution, next_at=min(next_at, default=None),
                valid=valid, blocked=len(groups)-valid, due=len(due),
                exposure_changes=sum(kind == '零转有' for kind, _ in changes),
                net_changes=sum(kind == '首单' for kind, _ in changes))


def batch(db, folder, code, design, now, result, review_scope):
    gaps = result['gaps']
    ok = load(folder / (code + '.ok.json'))
    scope = db.execute('SELECT account_id, plan_id, product_link FROM scope WHERE scope=?',
                       (code,)).fetchone()
    if (not scope or not all(scope) or list(scope) != design['scope'] or ok['scope'] != list(scope)
            or ok['code'] != code or design['code'] != code):
        gaps['归属不符'] += 1
        return
    at = datetime.fromisoformat(ok['at'])
    days = 0 if code == 'B6073' else 6
    dates = [str(at.date()-timedelta(days=days)), str(at.date())]
    if at.tzinfo != BJT or ok.get('dates') != dates:
        gaps['窗口不符'] += 1
        return
    assets = design['assets']
    result.update(at=at.isoformat(), dates=dates, total=len(assets), pairs=len(design['pairs']))
    if not now - timedelta(hours=1) <= at <= now or at.date() != now.date():
        gaps['过期或未来'] += 1
        return
    starts = {}
    current, observed = snapshot(db, code, ok, dates, assets, gaps, starts)
    version = None
    if not gaps['换版'] and not gaps['重复或未知素材']:
        version = continuity.identity(design, dates, starts, current, review_scope)
    result.update(usable=len(current), eligible=0, observed=observed)
    if observed and not gaps['汇总不符'] and not gaps['曝光无效']:
        result['views'] = ok['counts']['views']
    if not design['pairs']:
        return version
    pairs = {}
    for number, variable, left, right in design['pairs']:
        key = tuple(sorted((left, right))) if left and right else ()
        if not key or not number or not variable or left not in assets or right not in assets:
            gaps['缺ID'] += 1
        elif left == right or key in pairs:
            gaps['重复配对'] += 1
        elif left in current and right in current:
            pairs[key] = number
    history = {}
    current_stem = at.strftime('%Y%m%d-%H%M%S')
    archive = folder / code
    if archive.resolve() != archive:
        gaps['历史不符'] += 1
        return
    paths = list(islice(archive.glob(at.strftime('%Y%m%d-*.json')), 97))
    if len(paths) > 96:
        gaps['存档超限'] += 1
        return version
    for path in sorted(paths):
        if path.stem == current_stem:
            if load(path) != ok:
                gaps['存档冲突'] += 1
                return
            continue
        try:
            old = load(path)
            when = datetime.fromisoformat(old['at'])
            if (when.tzinfo != BJT or path.stem != when.strftime('%Y%m%d-%H%M%S')
                    or old['dates'] != dates or old['scope'] != list(scope) or old['code'] != code):
                gaps['历史不符'] += 1
            elif when < at:
                past, _ = snapshot(db, code, old, dates, assets, Counter())
                if past:
                    history[when] = past
                else:
                    gaps['历史缺证'] += 1
        except (ValueError, KeyError, TypeError, OSError):
            gaps['历史不符'] += 1
    result['eligible'] = len(pairs)
    previous = {(kind, key) for rows in history.values() for key, row in rows.items()
                for kind, metric in [('零转有', 'impressions'), ('首单', 'net')] if row[metric]}
    history[at] = current
    groups = []
    for (left, right), number in pairs.items():
        observations = [dict(source=f'{code}#{when.isoformat()}', at=when.isoformat(),
                             coverage='material', window='~'.join(dates),
                             materials=[rows[left], rows[right]])
                        for when, rows in history.items() if left in rows and right in rows]
        groups.append(dict(account=scope[0], plan=scope[1], product=scope[2], id=number,
                           owner='电商主管', observations=observations))
    try:
        result.update(evaluate(groups, now, previous))
    except Exception:
        result['rules'] = '规则未就绪'
    return version


def summary(at, directory=None, review_scope=None):
    home = Path.home()
    root = home / '.local/share/zenithjoy/ecommerce-assets/auto1226'
    db = home / '重力眼罩盘点1225/台账/只读复盘/素材评估/回溯1226/电商部复盘1226/电商部观察样库1226.sqlite'
    designs = load(root / 'design.json')['designs']
    now = datetime.fromisoformat(at).astimezone(BJT)
    history = list(continuity.reports(directory, now)) if directory else []
    results = {}
    if db.resolve() != db:
        raise ValueError()
    with closing(sqlite3.connect(db.as_uri() + '?mode=ro', uri=True, timeout=1)) as conn:
        conn.execute('BEGIN')
        for code in PERIODS:
            row = results[code] = dict(gaps=Counter())
            try:
                version = batch(conn, root / 'status', code, designs[code], now, row, review_scope)
                row['continuity'] = continuity.handoff(code, row, history, version)
            except Exception:
                row['gaps']['来源缺失或异常'] += 1
                row['continuity'] = continuity.handoff(code, row, [], None)
            if code == 'B6073':
                try:
                    import plan_creation
                    row['plan_creation'] = plan_creation.summary(conn, root, designs[code], row)
                except Exception:
                    design = designs.get(code) if isinstance(designs, dict) else None
                    assets = design.get('assets') if isinstance(design, dict) else None
                    missing = len(assets) if isinstance(assets, dict) else None
                    row['plan_creation'] = dict(count=0, missing=missing, windows=[], gap='计划素材创建缺证')
    return results
