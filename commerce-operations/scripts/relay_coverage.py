from collections import Counter
from datetime import datetime, timedelta
import hashlib
import re

from observations import BJT, PERIODS, load


INVALID = (OSError, ValueError, TypeError, KeyError, AttributeError, OverflowError, RecursionError)
PAIR_FIELDS = ('total', 'missing', 'audit_incomplete', 'approved', 'neither', 'one',
               'both', 'mature_both', 'mature_clicked', 'unique_shown_ids')


class Gap(ValueError):
    pass


def check(ok, reason):
    if not ok:
        raise Gap(reason)


def valid_scope(scope):
    return len(scope) == 3 and all(isinstance(k, str) and re.fullmatch('[0-9]+', k) for k in scope)


def registered(data):
    records = data['records']
    check(isinstance(records, dict), '登记格式异常')
    accounts = {k.split(':', 1)[1] for k in records if k.startswith('account:')}
    check(all(re.fullmatch('[0-9]+', a) for a in accounts), '账号异常')
    plans = set()
    for key, value in records.items():
        if key.startswith('plan:'):
            scope = (*key.split(':')[1:], value['product'])
            check(valid_scope(scope) and scope[0] in accounts, '登记三键不全')
            plans.add(scope)
    check(len(accounts) == data['accounts'] and len(plans) == data['plans'], '登记数量不符')
    return accounts, plans


def metrics(row, daily):
    pairs = {k: row['review']['pairs'][k] for k in PAIR_FIELDS}
    check(all(type(n) is int and 0 <= n < 2**63 for n in pairs.values())
          and pairs['total'] == pairs['missing'] + pairs['audit_incomplete'] + pairs['approved']
          and pairs['approved'] == pairs['neither'] + pairs['one'] + pairs['both']
          and pairs['mature_clicked'] <= pairs['mature_both'] <= pairs['both'], '配对不符')
    counts = {k: row['counts'][k] for k in ('views', 'clicks', 'cost', 'paid', 'net', 'revenue')}
    for key, value in counts.items():
        if daily and key == 'clicks' and value is None:
            continue
        types = (int, float) if key in ('cost', 'revenue') else (int,)
        check(type(value) in types and 0 <= value < 2**63, '指标不符')
    return pairs, counts


def batch(folder, code, run, now):
    exit_code = run['exit'][code]
    check(type(exit_code) is int and exit_code == 0, '本批失败')
    failed = any(type(v) is int and v != 0 for v in run['exit'].values())
    check(run['verified'] is True or (run['verified'] is False and failed), '本轮未核验')
    end = datetime.fromisoformat(run['at'])
    row = load(folder/f'{code}.ok.json')
    scope = row['scope']
    check(row['code'] == code and isinstance(scope, list) and valid_scope(scope), '批次或三键异常')
    at = datetime.fromisoformat(row['at'])
    check(at.tzinfo == end.tzinfo == BJT and at <= end <= now, '时区、顺序或未来时间异常')
    check(at.date() == now.date() and now-at <= timedelta(hours=1), '过期')
    check(at.hour == end.hour, '错轮')
    daily = code == 'B6073'
    dates = [str(at.date()-timedelta(days=0 if daily else 6)), str(at.date())]
    check(row['dates'] == dates, '日期不符')
    pairs, counts = metrics(row, daily)
    return tuple(scope), dict(at=at.isoformat(), dates=dates, period=PERIODS[code],
                              net_basis='当日' if daily else '一小时', pairs=pairs, counts=counts)


def observe(data, root, now):
    try:
        accounts, plans = registered(data)
    except INVALID:
        return dict(status='登记三键待核')
    folder = root/'.local/share/zenithjoy/ecommerce-assets/auto1226/status'
    try:
        run = load(folder/'run.json')
    except INVALID:
        run = {}
    batches, scopes = {}, {}
    for code in PERIODS:
        try:
            scopes[code], batches[code] = batch(folder, code, run, now.astimezone(BJT))
        except INVALID as exc:
            reason = str(exc) if isinstance(exc, Gap) else '缺证或格式异常'
            batches[code] = dict(status='待核', reason=reason)
    frequency = Counter(scopes.values())
    plan_index = {scope: i for i, scope in enumerate(sorted(plans))}
    matched = set()
    for code, scope in scopes.items():
        if frequency[scope] > 1:
            batches[code] = dict(status='待核', reason='重复三键')
        elif scope not in plans:
            batches[code] = dict(status='未匹配')
        else:
            matched.add(scope)
            batches[code]['plan_index'] = plan_index[scope]
            batches[code]['status'] = '已匹配' if batches[code]['pairs']['total'] else '无可比配对'
    gaps = sorted(plans-matched)
    sample = [hashlib.sha256(':'.join(key).encode()).hexdigest()[:12] for key in gaps[:8]]
    result = dict(batches=batches, gap_sample=sample, matched=len(matched), unmatched=len(gaps),
                  accounts_without_match=len(accounts-{key[0] for key in matched}))
    if not scopes:
        result['status'] = '待核'
    else:
        result['run_at'] = datetime.fromisoformat(run['at']).isoformat()
        if not run['verified']:
            result['status'] = '全轮未核验，仅单批证据'
    return result


def recheck(previous, current):
    changes, incomparable, refreshed = {}, {}, []
    for code in PERIODS:
        old = previous.get('batches', {}).get(code, {})
        new = current.get('batches', {}).get(code, {})
        if old == new:
            continue
        if 'counts' in old and 'counts' in new:
            if old.get('plan_index') != new.get('plan_index'):
                incomparable[code] = '登记身份待核'
            elif any(old[k] != new[k] for k in ('period', 'dates', 'net_basis')):
                incomparable[code] = '窗口不同'
            elif any(old[k] != new[k] for k in ('counts', 'pairs', 'status')):
                changes[code] = '新证'
            else:
                refreshed.append(code)
        elif 'counts' in new:
            changes[code] = '恢复'
        else:
            changes[code] = new.get('reason', new.get('status', '待核'))
    result = dict(current, changes=changes)
    if incomparable:
        result['incomparable'] = incomparable
    if refreshed:
        result['refreshed'] = refreshed
    return result


def fact_summary(evidence):
    facts = evidence['facts']
    fields = ('status', 'coverage', 'at', 'accounts', 'plans', 'changed', 'missing',
              'pending', 'pending_by_kind')
    result = {k: facts[k] for k in fields if k in facts}
    result['说明'] = '登记与复查事实以本摘要为准，advice 仅为模型建议。待核不代表失败。'
    current = evidence.get('recheck')
    if current is None:
        result['recheck_status'] = '缺复查'
        return result
    for key in ('scan_changes', 'scan_incomparable', 'scan_refreshed'):
        if key in evidence:
            result[key] = evidence[key]
    for key in ('run_at', 'changes', 'incomparable', 'refreshed', 'batches'):
        if key in current:
            result[key] = current[key]
    if 'status' in current:
        result['observation_status'] = current['status']
    if 'run_at' in current:
        for key in ('matched', 'unmatched', 'accounts_without_match'):
            result[key] = current[key]
    if current['changes'] or result.get('scan_changes'):
        status = '实质变化'
    elif (not current.get('matched') or current.get('incomparable')
          or result.get('scan_incomparable')):
        status = '证据不足'
    else:
        status = '有复查无变化'
    result['recheck_status'] = status
    return result
