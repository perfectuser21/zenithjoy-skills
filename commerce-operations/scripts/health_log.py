"""Private, opt-in activity ledger. Never converts a blocked run into success."""
from collections import Counter
from datetime import datetime, timedelta
import fcntl
from hashlib import sha256
import json
import os
import tempfile
from uuid import UUID

NAMES = {'discover': '登记对账', 'live': '计划盘点', 'review': '小时复盘',
         'check': '四流程巡检', 'market': '市场采样', 'manager': '主管接力'}
ROLES = {'market':'市场', 'production':'生产', 'operations':'运营', 'review':'复盘'}
STATES = ('已核', '待核', '业务阻断', '已接力', '异常', '拒绝')


def digest(value):
    return sha256(json.dumps(value, sort_keys=True).encode()).hexdigest()


def report(rows, day):
    counts = Counter()
    previous = {}
    lines = []
    for row in sorted(rows.values(), key=lambda r: r['at']):
        at = datetime.fromisoformat(row['at'])
        state, name = row['state'], row['name']
        if state not in STATES or name not in NAMES or at.date().isoformat() != day:
            raise ValueError('回执内容异常')
        counts[state] += 1
        counts['失败'] += row['failed']
        change = ''
        if name == 'check':
            old = previous.get(row['scope'])
            recent = old and at - old[0] <= timedelta(minutes=90)
            if state == '业务阻断':
                same = recent and old[1:] == (state, row['key'])
                change = '重复' if same else '首次或变化'

            elif state == '已核' and recent and old[1] == '业务阻断':
                change = '恢复'
            counts[change] += 1
            previous[row['scope']] = (at, state, row['key'])
        if change != '重复':
            roles = '、'.join(label for key, label in ROLES.items() if key in row['roles'])
            lines.append(f"| {at:%H:%M} | {NAMES[name]} | {state} | {change} | {roles} |")
    return '\n'.join([
        f'# 电商活动核验 {day}', '',
        f"收到 {len(rows)} 单，执行失败 {counts['失败']}。同日同任务以最新一次为准。",
        '、'.join(f'{s} {counts[s]}' for s in STATES) + '。已接力只表示交接成功。',
        f"巡检首次或变化 {counts['首次或变化']}，重复 {counts['重复']}，恢复 {counts['恢复']}。",
        '仅汇总已收到的活动回执。重复项只计次数，业务阻断仍计执行失败。', '',
        '| 时间 | 活动 | 业务状态 | 巡检变化 | 阻断角色 |', '|---|---|---|---|---|', *reversed(lines), ''
    ])


def replace(path, text):
    with tempfile.NamedTemporaryFile(mode='w', encoding='utf8', dir=path.parent, delete=False) as f:
        f.write(text)
        f.flush()
        os.fsync(f.fileno())
    os.replace(f.name, path)


def record(folder, task, name, state, code, scope, details, at):
    if folder.resolve() != folder or folder.stat().st_uid != os.getuid() or folder.stat().st_mode & 0o077:
        raise ValueError('核验目录不可信')
    if str(UUID(task)) != task or at.utcoffset() != timedelta(hours=8):
        raise ValueError('编号或时间异常')
    day = at.date().isoformat()
    path = folder / (day + '.json')
    # A directory lock stays stable when either output is replaced.
    fd = os.open(folder, os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        fcntl.flock(fd, fcntl.LOCK_EX)
        if path.is_symlink() or (path.exists() and not path.is_file()):
            raise ValueError('核验文件异常')
        rows = json.loads(path.read_bytes()) if path.exists() else {}
        roles = details[0] if state == '业务阻断' else {}
        if task not in rows or rows[task]['at'] <= at.isoformat(timespec='microseconds'):
            rows[task] = dict(at=at.isoformat(timespec='microseconds'), name=name, state=state,
                              failed=code != 0, scope=digest(scope), key=digest(details),
                              roles=[k for k in ROLES if k in roles])
        text = report(rows, day)
        replace(path, json.dumps(rows, ensure_ascii=False))
        replace(path.with_suffix('.md'), text)
    finally:
        os.close(fd)
