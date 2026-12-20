"""按单计划已核实的库存和队列快照，计算整组操作上限。"""
import json
import sys


def decide(payload):
    if not isinstance(payload, dict) or type(payload.get('blocked')) is not bool:
        raise ValueError('缺少未决状态或类型错误')
    for key in ('visible', 'approved', 'waiting', 'reserved', 'ready'):
        if type(payload.get(key)) is not int or payload[key] < 0:
            raise ValueError(f'{key} 必须为非负整数')
    if 'used' not in payload:
        raise ValueError('未提供商品视频占用，待核时传 null')
    used, visible = payload['used'], payload['visible']
    approved, waiting = payload['approved'], payload['waiting']
    reserved, ready = payload['reserved'], payload['ready']
    if not approved + waiting <= visible <= 500:
        raise ValueError('审核数量与列表总数冲突')
    if used is not None and (type(used) is not int or not visible <= used <= 500):
        raise ValueError('商品占用与列表或容量冲突')
    if ready > reserved or ready % 2 or reserved % 2:
        raise ValueError('排队和待加入数量须为完整对照组，排队数量含待加入数量')

    available = None if used is None else 500 - used

    def plan(state, reason, join=0, upload=0, produce=0):
        return dict(state=state, available=available, join=join, upload=upload,
                    produce=produce, reason=reason)

    if payload['blocked']:
        return plan('blocked', '存在未决回执或异常，先核对再继续')
    if available is None:
        return plan('unknown', '视频容量待核对')
    if available == 0:
        return plan('full', '商品视频容量已满')
    if available == 1:
        return plan('wait_pair', '仅余 1 个位置，等待完整对照组名额')

    batch = min(10, available // 2 * 2)
    if approved < 100:
        gap = max(0, 100 - approved - waiting)
        batch = min(batch, (gap + 1) // 2 * 2)
    join = min(ready, batch)
    upload = 0 if ready else min(reserved, batch)
    produce = min(8, max(0, available - reserved) // 2 * 2)
    if join:
        return plan('join', f'优先将已入库的 {join} 条加入计划', join=join, produce=produce)
    if upload:
        return plan('upload', f'核验已排队成片后最多入库 {upload} 条', upload=upload, produce=produce)
    if produce:
        return plan('produce', f'扣除排队数量后可新设计 {produce} 条', produce=produce)
    return plan('wait', '等待在审素材结果，暂缓入库和加入计划')


if __name__ == '__main__':
    try:
        print(json.dumps(decide(json.load(sys.stdin)), ensure_ascii=False))
    except ValueError as error:
        sys.exit(str(error))
