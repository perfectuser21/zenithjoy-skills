import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from supervisor import check, fields, instant, run


def problem(row, role):
    status = row['status']
    if status == 'paused':
        return role + '暂停'
    if status == 'failed' or row.get('timed_out') or row.get('exit') not in (None, 0):
        return role + '运行失败'
    if status != 'completed' or type(row.get('exit')) is not int:
        return role + '待核'


def trace(slot, managers, tasks, inboxes):
    result = dict(slot=slot.isoformat())
    if len(managers) != 1:
        return dict(result, state='缺定时单' if not managers else '定时单重复')
    manager, = managers
    root = manager['id']
    result['manager'] = root
    if (manager['status'] == 'cancelled' and manager.get('error') == 'unclaimed_expired'
            and all(manager.get(k, '') is None for k in ('claimed_at', 'started_at', 'exit'))):
        return dict(result, state='领取前过期')
    issue = problem(manager, '主管')
    if issue:
        return dict(result, state=issue)
    parent = root
    batch = rf'commerce:[^:]+:scan-{re.escape(root)}'
    for key, role in [('scan', '中间'), ('review', '复核')]:
        children = [t for t in tasks if t['trigger'] == 'auto' and t.get('parent') == parent
                    and re.fullmatch(batch + ':' + key, t.get('source_id', ''))]
        if len(children) != 1:
            return dict(result, state='缺' + role + '单' if not children else role + '单重复')
        child, = children
        result[key] = parent = child['id']
        batch = re.escape(child['source_id'].rsplit(':', 1)[0])
        issue = problem(child, role)
        if issue:
            return dict(result, state=issue)
    receipts = [i for i in inboxes if i.get('manager') == root]
    if len(receipts) == 1:
        receipt, = receipts
        digest = receipt.get('inbox_sha256', '')
        if (receipt.get('scan') == result['scan'] and receipt.get('review') == result['review']
                and receipt.get('receiver') == '主管收件' and re.fullmatch('[0-9a-f]{64}', digest)
                and digest == receipt.get('review_sha256')):
            return dict(result, state='已交件')
    return dict(result, state='收件待核')


def audit(data, now):
    """核对外部主管时段、接力子单和独立收件摘要。"""
    fields(data, 'schedule')
    expected = [instant(slot) for slot in data['expected']]
    check(expected and len(set(expected)) == len(expected), '缺少时段或时段重复')
    tasks = data['tasks']
    managers = {}
    ids = set()
    for task in tasks:
        fields(task, 'id', 'trigger', 'status')
        check(task['id'] not in ids, '任务编号重复')
        ids.add(task['id'])
        if task['trigger'] == 'recurring' and task['schedule'] == data['schedule']:
            check(not task.get('parent'), '定时单不应有上游')
            managers.setdefault(instant(task['slot']), []).append(task)
    recoveries = data.get('recoveries', [])
    for item in recoveries:
        fields(item, 'task', 'source')
        check(item['task'] in ids, '恢复记录缺原单')
    slots = [trace(slot, managers.get(slot, []), tasks, data['inboxes']) if slot <= now
             else dict(slot=slot.isoformat(), state='未到时') for slot in sorted(expected)]
    return dict(slots=slots, recoveries=recoveries,
                unexpected=[t['id'] for slot, rows in managers.items() if slot not in expected for t in rows])


if __name__ == '__main__':
    sys.exit(run(audit))
