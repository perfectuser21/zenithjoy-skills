"""独立窗口的脱敏回执。金额以分计，时间以采集端为准。"""
from datetime import datetime, timedelta, timezone
from hashlib import sha256
import json
import os
from pathlib import Path
import re

TZ = timezone(timedelta(hours=8))
PENDING = '商品归属或审核待核'
AUDITS = {'审核通过', '审核通过可优化', '审核不通过'}
TOTALS = {'曝光', '点击', '消耗分', '支付订单', '净单'}
FIELDS = ('day', 'at', 'scope_hash', 'id_hash', 'total', 'unique', 'pages', 'pending',
          'audits', 'totals', 'money', 'settings', 'rejected_paid')


class Invalid(ValueError):
    pass


def require(condition, reason='独立窗口证据不全'):
    if not condition:
        raise Invalid(reason)


def count(value):
    return type(value) is int and 0 <= value < 2**53


def verify(row, scope, start, finish):
    require(row['scope_hash'] == sha256(scope.encode()).hexdigest(), '独立窗口范围不符')
    at = datetime.fromisoformat(row['at'].replace('Z', '+00:00'))
    require(at.utcoffset() is not None and start <= at <= finish and
            start.date() == finish.date() and row['day'] == finish.date().isoformat(),
            '独立窗口采集时间不符')
    require(all(count(row[k]) for k in ('pages', 'total', 'unique', 'pending', 'rejected_paid')))
    require(0 < row['total'] == row['unique'] <= 500 and row['pages'] == (row['total'] + 9) // 10)
    require(not row['pending'], PENDING)
    require(re.fullmatch('[a-f0-9]{64}', row['id_hash']))
    for key, allowed in [('audits', AUDITS), ('totals', TOTALS), ('money', {'gmv', 'net_gmv'})]:
        values = row[key]
        require(isinstance(values, dict) and values.keys() <= allowed and
                (key == 'audits' or values.keys() == allowed) and all(map(count, values.values())))
    require(sum(row['audits'].values()) == row['total'] and
            row['rejected_paid'] <= min(row['audits'].get('审核不通过', 0), row['totals']['支付订单']))
    settings = row['settings']
    require(isinstance(settings, list) and len(settings) == 2 and
            all(x is None or (type(x) in (float, int) and 0 < x < 10**12) for x in settings))
    proof = {key: row[key] for key in FIELDS}
    proof['at'] = at.isoformat()
    return proof


def received(data, rc, scope, start, finish):
    _, plan, product = scope.split('/')
    require(rc == 0 and data['usable'] is True and data['status'] == '已核' and not data.get('reason'),
            PENDING if data.get('reason') == PENDING else '独立窗口采集失败')
    plans = data['plans']
    require(isinstance(plans, list) and all(re.fullmatch('[0-9]{10,}', p) for p in plans)
            and len(set(plans)) == len(plans) and plan in plans
            and data['plan'] == plan and data['product'] == product, '独立窗口范围不符')
    return verify(data, scope, start, finish)


def private(path):
    return path.resolve() == path and path.stat().st_uid == os.getuid() and not path.stat().st_mode & 0o077


def read_report(path, stamp, scope):
    require(private(path) and path.is_file(), '独立窗口文件不可信')
    row = json.loads(path.read_bytes())
    require(row['status'] == '已核' and row['usable'] is True and count(row['exit'])
            and row['exit'] == 0 and not row.get('reason'),
            PENDING if row.get('reason') == PENDING else '独立窗口待核')
    start, finish = (datetime.fromisoformat(row[k]) for k in ('started', 'finished'))
    require(start.utcoffset() == finish.utcoffset() == timedelta(hours=8), '独立窗口采集时间不符')
    tail = scope.split('/')[1][-4:]
    require(row['slot'] == 'A' and row['plan_tail'] == tail and isinstance(row['plans'], list)
            and all(re.fullmatch('[0-9]{4}', value) for value in row['plans'])
            and tail in row['plans'], '独立窗口范围不符')
    require(start.strftime('%FT%T%z') == stamp, '独立窗口采集时间不符')
    return finish, verify(row, scope, start, finish)


def latest(scope):
    folder = Path.home() / '运营监察/部门经营/电商只读核验/live'
    try:
        if not folder.exists() and not folder.is_symlink():
            return None
        require(private(folder) and folder.is_dir(), '独立窗口目录不可信')
        paths = list(folder.glob('A-*.json'))
        if not paths:
            return None
        stamp = max(p.name[2:26] for p in paths)
        reports = (read_report(p, stamp, scope) for p in paths if p.name[2:26] == stamp)
        finish, proof = max(reports, key=lambda pair: pair[0])
        now = datetime.now(TZ)
        require(finish <= now, '独立窗口采集时间不符')
        require(now.date() == finish.date() and now - datetime.fromisoformat(proof['at'])
                <= timedelta(hours=1), '独立窗口已过期')
        return proof
    except Invalid:
        raise
    except (OSError, ValueError, TypeError, KeyError, AttributeError, OverflowError, RecursionError) as exc:
        raise Invalid('独立窗口证据不全') from exc
