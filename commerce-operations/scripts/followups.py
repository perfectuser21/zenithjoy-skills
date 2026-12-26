import json
import os
import re
import stat
from collections import defaultdict
from itertools import groupby

from experiments import pointer
from hypotheses import history
from supervisor import check, fields, instant, unique

COLUMNS = ('id', 'owner', 'metric', 'gap', 'counter', 'source', 'review_at', 'status')
REQUIRED = {f'H{i}' for i in range(1, 7)}
INVALID = (OSError, ValueError, KeyError, TypeError, AttributeError, OverflowError, RecursionError)
EVIDENCE = r'(?:证据|凭据|依据|数据|观测|记录|样本|原件|读数|材料|结果|明细|报告|凭证|回执|素材|佐证)'
ABSENT = r'(?:缺|空|无|未|待|没有|不(?:存在|足|可用|详|明|全)|不到|为零|为0)'
WEAK = re.compile(
    rf'{ABSENT}.{{0,10}}{EVIDENCE}|{EVIDENCE}.{{0,6}}{ABSENT}|'
    r'…|局部|子项|子问题|子集|子组|片段|仅|只|单侧|单点|部分|个别|'
    r'(?:尚|暂|仍)(?:未|无|待)|未[开做执进采查获实有见测收拿取核验观提供知]|'
    r'待[核验补采取定查]|没有|缺[证少失乏]|不详|空白|不足|不明|未知|'
    r'^[-—无空?？]+$|^(?:否|无可用|未提供|none|null|n/?a|unknown|tbd|pending|partial|noevidence|nodata)$', re.I)


NUMBER = r'(?:[0-9]+(?:[.][0-9]+)?|[零〇一二两三四五六七八九十百千万亿点]+)'
MEASURE = re.compile(
    rf'{NUMBER}(?:万|千|亿)?(?:个百分点|百分比|小时|分钟|秒|元|笔|单|组|条|次|户|件|个|人|款|台|批|份|成|倍|%|％|天|日|周)|'
    rf'百分之{NUMBER}|[0-9]+[/／][1-9][0-9]*(?![0-9])|'
    rf'(?:净单|订单|曝光|点击|成交|转化|消耗|留存|流量|销量|GMV|ROI)(?:数|率|量)?(?:为|达到|增至|降至|从|由|[=:：])?{NUMBER}', re.I)
TRANSITION = re.compile(
    r'(?:从|由).+?(?:变为|变成|转为|转至|切换到|改为|恢复为|升至|降至|到|至).+|'
    r'.+(?:→|->|转为|变为|变成|改为).+|(?:之前|此前|原先|原来|前为).+?(?:现在|当前|之后|现为|后为).+')


def timestamp(text):
    pattern = (r'[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}'
               r'(:[0-9]{2}(\.[0-9]+)?)?(Z|[+-][0-9]{2}:[0-5][0-9])')
    check(re.fullmatch(pattern, text), '时间无效')
    return instant(text)


def redact_brief(brief, redact):
    lines = []
    for raw in brief.splitlines(keepends=True):
        line = raw.splitlines()[0]
        ending = raw[len(line):]
        if not line.lstrip(' \t').startswith('【跟进】'):
            lines.append(redact(line) + ending)
            continue
        parts = line.split('|')
        for index, value in enumerate(parts):
            if index in (6, 11):
                try:
                    timestamp(value.strip(' \t'))
                    continue
                except ValueError:
                    pass
            parts[index] = redact(value)
        lines.append('|'.join(parts) + ending)
    return ''.join(lines)


def parse(parts, at, issues):
    row = dict(zip(COLUMNS, parts))
    fields(row, *COLUMNS)
    pointer(row['source'])
    timestamp(row['review_at'])
    if row['status'] == '待验证':
        check(len(parts) == 8, '多余字段')
        return row
    check(row['status'] in ('成立', '证伪'), '状态无效')
    try:
        scope, source, observation, when = parts[8:]
        proof = dict(source=source, observation=observation, at=when)
        fields(proof, 'source', 'observation', 'at')
        pointer(source)
        text = ''.join(observation.split())
        check(scope == '整项' and timestamp(when) <= at, '结论范围或时间无效')
        check(not any(WEAK.search(s) for s in [*source.split('#'), row['source'], text]), '证据不足')
        check(MEASURE.search(text) or TRANSITION.search(text), '缺实际观测')
        row['evidence'] = proof
    except (ValueError, OverflowError):
        issues.append(row['id'] + ' 整项结论未核')
        row['status'] = '待验证'
    return row


def advance(previous, brief, at, issues):
    groups = defaultdict(list)
    for raw in brief.splitlines():
        line = raw.lstrip(' \t')
        if line.startswith('【跟进】'):
            parts = [value.strip(' \t') for value in line[4:].split('|')]
            if re.fullmatch(r'H[1-9][0-9]*', parts[0]):
                groups[parts[0]].append(parts)
            else:
                issues.append('编号未核')
    current = previous.copy()
    for key, rows in groups.items():
        if len(rows) != 1:
            issues.append(key + ' 重复未核')
            continue
        try:
            row = parse(rows[0], at, issues)
        except INVALID:
            issues.append(key + ' 字段未核')
            continue
        old = previous.get(key)
        if old and rows[0][7] != row['status']:
            continue
        if old and old['status'] != '待验证' and row['status'] == '待验证':
            issues.append(key + ' 保留历史结论，变更未核')
            continue
        current[key] = row
    for key in sorted((REQUIRED | previous.keys()) - groups.keys()):
        issues.append(key + ' 漏项未核')
    return current


def private(path, kind):
    info = path.lstat()
    check(kind(info.st_mode) and info.st_uid == os.getuid() and not info.st_mode & 0o077, '非私有')
    if kind == stat.S_ISREG:
        check(info.st_nlink == 1, '链接无效')


def verify_report(path, at):
    private(path, stat.S_ISREG)
    report = json.loads(path.read_bytes(), object_pairs_hook=unique)
    check(report['as_of'] == at and all(isinstance(report[key], list)
          for key in ('items', 'actions', 'escalate', 'issues', 'rounds')), '跟进文件未核')


def plans(batch, cfg, now, issues):
    for folder in batch.parent.iterdir():
        if not re.fullmatch('[A-Za-z0-9_-]{1,80}', folder.name):
            continue
        try:
            private(folder, stat.S_ISDIR)
            path = folder/'plan.json'
            private(path, stat.S_ISREG)
            plan = json.loads(path.read_bytes(), object_pairs_hook=unique)
            config = plan['config']
            if (plan['mode'] != 'scan' or config['project_id'] != cfg['project_id']
                    or config['state'] != cfg['state'] or 'followup_at' not in plan):
                continue
            check(plan['batch'] == folder.name and isinstance(plan['brief'], str), '批次无效')
            at = instant(plan['followup_at'])
            if folder != batch:
                if at >= now:
                    continue
                report = folder/'followups.json'
                try:
                    verify_report(report, plan['followup_at'])
                except INVALID:
                    issues.append('历史跟进未核，按冻结简报恢复')
            yield at, plan['brief']
        except INVALID:
            issues.append('历史批次未核')


def record(batch, frozen, save):
    target = batch/'followups.json'
    if os.path.lexists(target):
        verify_report(target, frozen['followup_at'])
        return
    now = instant(frozen['followup_at'])
    issues = []
    incomplete = []
    current = {}
    complete = []
    timeline = sorted(plans(batch, frozen['config'], now, issues))
    for at, group in groupby(timeline, key=lambda pair: pair[0]):
        briefs = {brief for _, brief in group}
        if len(briefs) != 1:
            issues.append('历史同刻冲突未核')
            continue
        brief = briefs.pop()
        previous = current
        current = advance(previous, brief, at, issues if at == now else [])
        entry = dict(at=at.isoformat(), items=[current[k] for k in sorted(current)])
        if REQUIRED <= current.keys():
            complete.append(entry)
        else:
            incomplete.append(entry)
    check(timeline and timeline[-1][0] == now, '缺当前批次')
    if complete:
        result = history(dict(rounds=complete), now)
        actions = result['actions']
        escalate = result['escalate']
    else:
        actions = [dict(id=k, collect=r['gap'], **{f: r[f] for f in ('owner', 'metric', 'source', 'counter', 'review_at')})
                   for k, r in sorted(current.items()) if r['status'] == '待验证' and instant(r['review_at']) <= now]
    if incomplete and len(complete) < 2:
        escalate = sorted(k for k, r in current.items() if k in previous
                          and previous[k]['status'] == r['status'] == '待验证' and previous[k]['gap'] == r['gap'])
    save(target, dict(as_of=now.isoformat(), items=entry['items'], actions=actions,
                      escalate=escalate, issues=issues, rounds=complete, incomplete=incomplete))
