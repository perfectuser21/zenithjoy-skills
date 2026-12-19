"""从已审阅的片段结构生成单变量对照组。仅处理本地 JSON。"""
import json
import math
import sys


def plan(data, limit):
    clips, rows = data["clips"], data["rows"]
    ids = {r["id"] for r in rows}
    if len(ids) != len(rows) or len(rows) != data["total"] or limit < 0:
        raise ValueError("快照缺页、ID 重复或容量非法")
    if any(not isinstance(i, str) or not i.strip() for i in ids):
        raise ValueError("ID 须为非空文本")
    seen = {tuple(h) for h in data["history"]}
    exposed = []
    for r in rows:
        seen.add(tuple(r["parts"]))
        for k in ("views", "clicks", "cost", "net", "net_orders"):
            if not math.isfinite(r[k]) or r[k] < 0:
                raise ValueError(k)
        if r["audit"] in ("审核通过", "通过可优化") and r["views"] > 0:
            exposed.append(r)
    spend = sum(r["cost"] for r in exposed)
    mean = sum(r["net"] for r in exposed) / spend if spend else 0
    prior = max(1, spend / max(1,len(exposed)))

    def evidence(label):
        matches = [r for r in exposed if label in r["parts"]]
        cost = sum(r["cost"] for r in matches)
        amount = sum(r["net"] for r in matches)
        return dict(label=label, ids=[r["id"] for r in matches],
                    cost=round(cost,2), net=round(amount,2),
                    net_orders=sum(r["net_orders"] for r in matches),
                    views=sum(r["views"] for r in matches),
                    clicks=sum(r["clicks"] for r in matches),
                    rank=round((amount+prior*mean)/(cost+prior),5))

    groups = []
    for design in data["designs"]:
        slots = [j for j,x in enumerate(design) if isinstance(x,list)]
        if len(slots)!=1 or len(design)<3:
            raise ValueError("每组固定其余片段，只开放一个位置")
        j = slots[0]
        variants = []
        for key in design[j]:
            seq = design[:j]+[key]+design[j+1:]
            labels = tuple(clips[i] for i in seq)
            if len(set(labels)) != len(seq) or labels in seen:
                continue
            variants.append((seq,labels,evidence(clips[key])))
        variants.sort(key=lambda x: (-x[2]["rank"],-x[2]["views"]))
        pair = []
        for seq, labels, stats in variants:
            if labels in [x["labels"] for x in pair]:
                continue
            pair.append(dict(clips=seq,labels=labels,evidence=stats))
            if len(pair)==2:
                break
        if len(pair)==2 and (len(groups)+1)*2<=limit:
            seen.update(x["labels"] for x in pair)
            groups.append(dict(position=j+1, pair=pair))
    return groups


if __name__ == "__main__":
    print(json.dumps(plan(json.load(sys.stdin),int(sys.argv[1])),ensure_ascii=False,indent=2))
