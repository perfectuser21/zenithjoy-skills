import re
from collections import Counter
from datetime import timedelta

from supervisor import check, fields, instant

SCOPE = ('account', 'plan', 'product', 'id')
HOUR = timedelta(hours=1)


def pointer(source):
    check(re.fullmatch(r'[^\s#]+#[^\s#]+', source), '来源须指向具体记录')


def timeline(group, now):
    observations = group.get('observations')
    check(isinstance(observations, list) and observations, '缺观测原件')
    sources = {}
    for obs in observations:
        fields(obs, 'source', 'at')
        source = obs['source']
        pointer(source)
        at = instant(obs['at'])
        check(at <= now, '未来观测')
        if source in sources:
            earliest, old = sources[source]
            check(dict(old, at=obs['at']) == obs, '同来源内容冲突')
            if at >= earliest:
                continue
        sources[source] = (at, obs)
    rounds = sorted(sources.values(), key=lambda item: item[0])
    check(len({at for at, obs in rounds}) == len(rounds), '同轮来源冲突')
    windows = [obs.get('window', group.get('window')) for at, obs in rounds
               if obs.get('coverage') == 'material']
    if any(w is not None for w in windows):
        check(all(isinstance(w, str) and w.strip() and w == windows[0] for w in windows),
              '统计窗口不一致，请按同窗原件复核')
    cursor = group.get('read_through')
    check(cursor is None or cursor in sources, '已读来源不在原件中')
    return rounds, sources[cursor][0] if cursor is not None else None


def snapshot(group, at, obs, joined):
    check(all(obs.get(k, group[k]) == group[k] for k in SCOPE), '观测归属冲突')
    check(obs.get('experiment_id', group['id']) == group['id'], '实验编号冲突')
    check(obs['coverage'] != 'registration_only', '仅登记，待核逐片分发与审核原件')
    check(obs['coverage'] == 'material', '覆盖不明')
    rows = obs.get('materials')
    check(isinstance(rows, list) and rows, '缺素材')
    current = {}
    for row in rows:
        fields(row, 'id')
        key = row['id']
        check(all(row.get(k, group[k]) == group[k] for k in SCOPE[:-1]), '素材归属冲突')
        check(row.get('experiment_id', group['id']) == group['id'], '素材实验编号冲突')
        check(key not in current, '素材编号重复')
        check(row.get('joined_at'), '缺加入时间 ' + key)
        start = instant(row['joined_at'])
        check(start <= at, '加入时间晚于观测')
        check(joined.get(key, start) == start, '加入时间冲突')
        for metric in ('impressions', 'net'):
            check(type(row.get(metric)) is int and row[metric] >= 0, '缺有效指标 ' + metric)
        current[key] = (start, row['impressions'], row['net'])
    check(joined.keys() <= current.keys(), '缺历史素材')
    joined.update({key: values[0] for key, values in current.items()})
    return current


def review(group, now, result):
    rounds, cursor = timeline(group, now)
    result['sources'] = [obs['source'] for at, obs in rounds]
    joined = {}
    previous = {}
    signals = []
    seen = set()
    escalation_at = None
    reviewed = set()
    reason = None
    for at, obs in rounds:
        try:
            current = snapshot(group, at, obs, joined)
        except ValueError as error:
            current = None
            gap = str(error)
        else:
            gap = tuple(sorted(k for k, (start, views, _) in current.items()
                               if at >= start + 120 * HOUR and not views))
        if gap != reason:
            escalation_at = None
        elif gap and escalation_at is None:
            escalation_at = at
        reason = gap
        if current is None:
            continue
        for key, (start, impressions, net) in current.items():
            if cursor is not None and at <= cursor and at >= start + 120 * HOUR:
                reviewed.add(key)
            for kind, count in [('零转有', impressions), ('首单', net)]:
                event = (key, kind)
                if count and event not in seen:
                    seen.add(event)
                    if (key in previous or kind == '首单') and (cursor is None or at > cursor):
                        meaning = '可比样本内首见净单' if kind == '首单' else '曝光从零转正'
                        signals.append(dict(id=key, kind=kind, meaning=meaning, at=obs['at'],
                                            source=obs['source'], previous=previous.get(key)))
            previous[key] = obs['source']
    check(now - at <= HOUR, '最新观测过期')
    escalate = escalation_at is not None and (cursor is None or escalation_at > cursor)
    if current is None:
        result.update(reason=reason, escalate=escalate,
                      advice='请主管补核原件，' + reason)
        if result['escalate']:
            result['advice'] += '，建议升级复核'
        return
    summarize(result, current, at, now, reviewed, seen, signals, escalate)


def summarize(result, current, at, now, reviewed, seen, signals, escalate):
    materials = []
    next_at = at + HOUR
    for key, (start, impressions, net) in current.items():
        due = start + 120 * HOUR
        check(not (at < due <= now), '到龄后缺新观测')
        hours = (at - start) / HOUR
        stage = min(120, int(hours // 24) * 24)
        if stage < 120:
            next_at = min(next_at, start + (stage + 24) * HOUR)
        materials.append(dict(id=key, hours=hours, stage=stage, due_at=due.isoformat(),
                              impressions=impressions, net=net, protect=(key, '首单') in seen or (key, '零转有') in seen))
    exposed = sum(m['impressions'] > 0 for m in materials)
    due_count = sum(m['stage'] == 120 for m in materials)
    if len(materials) < 2:
        distribution = '缺对照'
    elif not exposed:
        distribution = '双零'
    elif exposed < len(materials):
        distribution = '单侧分发'
    else:
        distribution = '样本待核'
    if any(m['stage'] == 120 and not m['impressions'] for m in materials):
        advice = '先核到龄零曝光片的计划归属、审核和分发原件'
    elif due_count < len(materials):
        advice = '继续逐片观察，未到龄片等满120小时'
    elif distribution == '样本待核':
        advice = '交经营分析核对实验门槛和样本分母'
    else:
        advice = '补核对照组原件'
    if due_count:
        advice = '主复查先核分发，' + advice
    if seen:
        advice += '，保护已起量或有净单的素材'
    if escalate:
        advice += '，建议升级复核'
    result.update(escalate=escalate, due=[m['id'] for m in materials
                                        if m['stage'] == 120 and m['id'] not in reviewed],
                  status='主复查' if due_count else '观察', distribution=distribution,
                  materials=materials, signals=signals, advice=advice + '，不判胜负',
                  next_at=max(next_at, now).isoformat())


def reviews(groups, now):
    check(isinstance(groups, list), '实验须为数组')
    scopes = [tuple(g.get(k) if isinstance(g, dict) and isinstance(g.get(k), str) else None
                    for k in SCOPE) for g in groups]
    counts = Counter(scopes)
    reports = []
    for group, scope in zip(groups, scopes):
        result = dict(zip(SCOPE, scope))
        result.update(owner=None, status='阻断', sources=[], signals=[], materials=[],
                      escalate=False, next_at=now.isoformat(), advice='请主管核对范围并补采原件')
        reports.append(result)
        try:
            fields(group, *SCOPE, 'owner')
            result['owner'] = group['owner']
            check(counts[scope] == 1, '实验重复，请合并原始观测')
            review(group, now, result)
        except ValueError as error:
            result['reason'] = str(error)
        except (TypeError, KeyError, AttributeError, OverflowError):
            result['reason'] = '原件格式无效'
    return reports
