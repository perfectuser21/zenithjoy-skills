import hashlib
import json
import os
import stat
from datetime import datetime
from itertools import islice

from supervisor import unique

MAX_BYTES = 256 * 1024
DISTRIBUTIONS = ('双零', '单侧分发', '样本待核')


def private(info):
    return info.st_uid == os.getuid() and not info.st_mode & 0o077


def reports(directory, now):
    try:
        if directory.resolve() != directory or not private(directory.stat()):
            return
        with os.scandir(directory) as entries:
            names = [e.name for e in islice(entries, 4096)
                     if e.name.startswith('review-') and e.name.endswith('.json')]
        for name in sorted(names, reverse=True)[:64]:
            try:
                path = directory / name
                info = path.lstat()
                if not (stat.S_ISREG(info.st_mode) and private(info)
                        and info.st_nlink == 1 and info.st_size <= MAX_BYTES):
                    continue
                fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
                with os.fdopen(fd, 'rb') as stream:
                    if not os.path.samestat(info, os.fstat(fd)):
                        continue
                    data = json.loads(stream.read(MAX_BYTES + 1), object_pairs_hook=unique)
                saved = datetime.fromisoformat(data['at'])
                if (data['mode'] == 'review' and saved <= now and isinstance(data['batches'], dict)
                        and name.startswith('review-' + data['at'].replace(':', '-'))):
                    yield saved, data['batches']
            except (OSError, ValueError, TypeError, KeyError, OverflowError, RecursionError):
                continue
    except (OSError, RuntimeError):
        return


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(',', ':')).encode()).hexdigest()


def identity(design, dates, joined, usable, scope):
    assets = {k: {f: v for f, v in a.items() if f != 'joined'} for k, a in design['assets'].items()}
    window = digest([scope, dates, design['scope'], design['code']])
    version = digest([window, dict(design, assets=assets)])
    starts = [joined.get(k) or design['assets'][k].get('joined') or None for k in sorted(assets)]
    unknown = sum(1 << i for i, start in enumerate(starts) if not start)
    return dict(window=window, version=version, seen_set=digest(sorted(joined)),
                usable_set=digest(sorted(usable)), unknown=format(unknown, 'x'), starts=digest(starts)), starts


def previous(history, code, row, key, starts):
    at = datetime.fromisoformat(row['at']).replace(microsecond=999999)
    candidates = []
    for saved, batches in history:
        try:
            old = batches[code]
            c = old['continuity']
            when = datetime.fromisoformat(c['at'])
            if (c['window'] != key['window'] or old['dates'] != row['dates']
                    or not when <= min(at, saved) or when.tzinfo != at.tzinfo
                    or old['at'] != c['at'] or when.date() != at.date()
                    or type(c['streak']) is not int or c['streak'] < 0
                    or not isinstance(c['reasons'], list) or type(c['escalated']) is not bool):
                continue
            unknown = int(c['unknown'], 16)
            if unknown < 0 or unknown.bit_length() > len(starts):
                continue
            projected = [None if unknown >> i & 1 else v for i, v in enumerate(starts)]
            changed = any(start and start > when.strftime('%Y-%m-%d %H:%M:%S')
                          for start, known in zip(starts, projected) if known is None)
            compatible = c['version'] == key['version'] and not changed and digest(projected) == c['starts']
            candidates.append((when.replace(microsecond=0), saved, old if compatible else None))
        except (ValueError, TypeError, KeyError, OverflowError):
            continue
    return max(candidates, key=lambda item: item[:2])[2] if candidates else None


def handoff(code, row, history, version):
    c = dict(at=row.get('at'), previous_at=None, delta={}, owner='电商主管',
             status='待核', action='核对归属、窗口与采样原件', stop='原件齐全再复查，不判胜负',
             replay=False, escalate=False, escalated=False, recovered=False, streak=0)
    distribution = row.pop('distribution', None)
    next_at = row.pop('next_at', None)
    if not version:
        return c
    key, starts = version
    c.update(key)
    c['coverage'] = '完整' if row['observed'] == row['total'] else '部分' if row['observed'] else '未见'
    old = previous(history, code, row, key, starts)
    prior = old['continuity'] if old else {}
    reasons = sorted(k for k, count in row['gaps'].items() if count and not k.startswith('历史'))
    if row.get('blocked') or row.get('rules'):
        reasons.append('规则阻断')
    c['reasons'] = reasons
    if row.get('valid'):
        c.update(distribution=distribution, due=row['due'], next_at=next_at)
    if old:
        c['previous_at'] = old['at']
        c['replay'] = old['at'][:19] == row['at'][:19]
        if c['replay']:
            for metric in ('exposure_changes', 'net_changes'):
                if metric in row:
                    row[metric] = 0
        if prior.get('seen_set') == key['seen_set'] and type(old.get('views')) is int and 'views' in row:
            c['delta']['views'] = row['views'] - old['views']
        if type(old.get('usable')) is int:
            c['delta']['usable'] = row['usable'] - old['usable']
        if (prior.get('usable_set') == key['usable_set'] and row.get('valid')
                and not row['blocked'] and not old.get('blocked')):
            for k in ('eligible', 'valid', 'due'):
                if type(old.get(k)) is int:
                    c['delta'][k] = row[k] - old[k]
            before = prior.get('distribution')
            if isinstance(before, dict) and all(type(before.get(k)) is int for k in DISTRIBUTIONS):
                c['delta']['distribution'] = {k: distribution[k] - before[k] for k in DISTRIBUTIONS}
    if reasons:
        same = any(reason in prior.get('reasons', []) for reason in reasons)
        streak = prior['streak'] + int(not c['replay']) if same else 1
        escalate = streak == 2 and not c['replay']
        c.update(streak=streak, escalated=streak >= 2, escalate=escalate,
                 status='持续缺证' if streak >= 2 else '缺证',
                 action='升级主管复核并补齐原件' if escalate else '按缺口补证并复查',
                 stop='同窗同版原件补齐并通过复查后停止追证，不判胜负')
        if c.get('due'):
            c['action'] += '，已到龄配对另核分发和样本'
        return c
    if not row['total'] or row['usable'] != row['total']:
        return c
    c['recovered'] = bool(prior.get('reasons'))
    c['stop'] = '到龄复查并核清分发与样本后结束，不判胜负'
    if not row.get('valid'):
        c.update(status='无配对', action='核对实验设计与对照组', stop='无对照只看汇总，不判胜负')
    elif not row['due']:
        c.update(status='观察', action='24/48/72/96 小时只观察，满 120 小时复查')
    elif c['distribution']['双零'] or c['distribution']['单侧分发']:
        c.update(status='主复查', action='核对未分发片的归属、审核和分发原件')
    else:
        c.update(status='主复查', action='双侧分发仍待核样本和分母')
    return c
