"""单计划只读复测建议。无网络和平台写操作。"""
import json
import math
import sys

WEIGHTS = {
    'cold': (0, 30, 50, 20),
    'early': (30, 30, 25, 15),
    'stable': (45, 25, 15, 15),
    'mature': (50, 20, 15, 15),
}
APPROVED = ('审核通过', '通过可优化', '审核通过可优化')
PENDING = ('审核中', '未审核', '未送审')
METRICS = ('views', 'clicks', 'cost', 'orders', 'net')


def allocate(stage, size):
    # 最大余数法。同余时优先新素材和未充分测试的组合。
    parts = [divmod(size * weight, 100) for weight in WEIGHTS[stage]]
    counts = [whole for whole, _ in parts]
    order = sorted(range(4), key=lambda i: (parts[i][1], i), reverse=True)
    for i in order[:size - sum(counts)]:
        counts[i] += 1
    return dict(zip(('derive', 'compare', 'untested', 'new'), counts))


def text(value):
    return isinstance(value, str) and bool(value) and value.strip() == value


def number(value):
    return (type(value) is int or (type(value) is float and math.isfinite(value))) and value >= 0


def video_slots(capacity, scope, total):
    if not isinstance(capacity, dict) or capacity.get('fresh') is not True or capacity.get('scope') != scope:
        return None
    used, selected, available = (capacity.get(k) for k in ('used', 'selected', 'available'))
    if not all(type(n) is int for n in (used, selected, available)):
        return None
    if selected != 0 or not total <= used <= 500 or used + available != 500:
        return None
    return available


def decide(snapshot):
    if not isinstance(snapshot, dict) or snapshot.get('fresh') is not True:
        raise ValueError('缺失或过期快照')
    scope = snapshot.get('scope')
    if not isinstance(scope, dict) or not all(text(scope.get(k)) for k in ('account','plan','product')):
        raise ValueError('缺失账号、计划或商品')
    stage, limit = snapshot.get('stage'), snapshot.get('limit')
    if not text(stage) or stage not in WEIGHTS or type(limit) is not int or limit < 0:
        raise ValueError('阶段或批量上限无效')
    rows, total = snapshot.get('rows'), snapshot.get('total')
    if not isinstance(rows, list) or type(total) is not int or not 0 < total == len(rows) <= 500:
        raise ValueError('计划缺页、空白或超量')
    seen = set()
    approved = rejected = shown = spent = 0
    protected, review = [], []
    for row in rows:
        if not isinstance(row, dict) or not text(row.get('id')) or row['id'] in seen:
            raise ValueError('素材 ID 无效或重复')
        key = row['id']
        seen.add(key)
        if type(row.get('protected')) is not bool or not all(number(row.get(k)) for k in METRICS):
            raise ValueError('历史保护或投放指标缺失或非法')
        if 'age_hours' not in row or (row['age_hours'] is not None and not number(row['age_hours'])):
            raise ValueError('观察时长无效')
        audit = row.get('audit')
        if audit in APPROVED:
            approved += 1
            shown += row['views'] > 0
            spent += row['cost'] > 0
        elif audit == '审核不通过':
            rejected += 1
            if row['protected'] or any(row[k] for k in METRICS):
                protected.append(key)
            elif row['age_hours'] is not None and row['age_hours'] >= 72:
                review.append(key)
        elif audit not in PENDING:
            raise ValueError('未知审核状态')
    review = sorted(review)[:max(0, total - 100)] if approved >= 100 else []
    slots = video_slots(snapshot.get('capacity'), scope, total)
    size = min(limit, slots or 0)
    actions = [
        f'采集完成，核对 {total} 条唯一素材',
        f'分析完成，过审 {approved} 条，其中有曝光 {shown} 条、有消耗 {spent} 条，拒审 {rejected} 条',
        '视频容量待核对，暂停分配' if slots is None else f'分配 {size} 个测试名额，仅供规划',
        '库存保底保护中，暂停清理' if approved < 100 or total <= 100 else
        f'库存核对完成，待人工复核 {len(review)} 条，不自动删除',
    ]
    return dict(total=total, approved=approved, rejected=rejected, shown=shown, spent=spent,
                zero_views=approved-shown, protected_ids=sorted(protected), review_ids=review,
                available_slots=slots, allocation=allocate(stage, size), actions=actions)


if __name__ == '__main__':
    try:
        print(json.dumps(decide(json.load(sys.stdin)), ensure_ascii=False))
    except ValueError as exc:
        sys.exit(str(exc))
