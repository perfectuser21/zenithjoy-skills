import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from supervisor import check, fields, instant, run


def pointer(source):
    check(re.fullmatch(r'[^\s#]+#[^\s#]+', source), '来源须指向具体记录')


def audit(data, now):
    """按外部台账逐轮核对 H1 至 H6。"""
    rounds = {}
    for batch in data['rounds']:
        at = instant(batch['at'])
        check(at <= now, '轮次晚于复查时间')
        items = {}
        for row in batch['items']:
            fields(row, 'id', 'owner', 'metric', 'gap', 'review_at', 'source', 'counter', 'status')
            key = row['id']
            check(re.fullmatch(r'H[1-9][0-9]*', key) and key not in items, '编号无效或重复')
            instant(row['review_at'])
            pointer(row['source'])
            if row['status'] != '待验证':
                check(row['status'] in ('成立', '证伪'), '未知结论')
                proof = row.get('evidence')
                check(isinstance(proof, dict), '结论缺证据')
                fields(proof, 'source', 'observation', 'at')
                pointer(proof['source'])
                check(instant(proof['at']) <= at, '证据晚于结论')
            items[key] = row
        check(rounds.setdefault(at, items) == items, '同轮记录冲突')
    check(rounds, '缺复查轮次')
    required = {f'H{i}' for i in range(1, 7)}
    blocked = {}
    for at in sorted(rounds):
        items = rounds[at]
        check(required <= items.keys(), '遗漏历史编号 ' + ','.join(sorted(required - items.keys())))
        required = items.keys()
        pending = {k: r['gap'] for k, r in items.items() if r['status'] == '待验证'}
        escalate = sorted(k for k, gap in pending.items() if blocked.get(k) == gap)
        blocked = pending
    actions = [dict(id=k, owner=r['owner'], collect=r['gap'], metric=r['metric'],
                    source=r['source'], counter=r['counter'], review_at=r['review_at'])
               for k, r in sorted(items.items()) if k in pending and instant(r['review_at']) <= now]
    return dict(rounds=len(rounds), latest=at.isoformat(), actions=actions, escalate=escalate,
                items=[items[k] for k in sorted(items)])


if __name__ == '__main__':
    sys.exit(run(audit))
