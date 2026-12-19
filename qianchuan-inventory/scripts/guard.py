"""只读预算。eligible 为人工复核候选，不能直接提交。"""
import json
import sys


def preflight(rows, total, floor):
    ids = {r["id"] for r in rows}
    if type(floor) is not int or floor < 1 or type(total) is not int or total < 1:
        raise ValueError("数量非法或空快照")
    if len(ids)!=len(rows) or len(rows)!=total:
        raise ValueError("清单缺页或重复")
    if any(not isinstance(i,str) or not i.strip() for i in ids):
        raise ValueError("素材 ID 必须是非空文本")
    free = max(0,total-floor)
    eligible = [r["id"] for r in rows if r["audit"]=="审核不通过"
                and all(type(r.get(k)) in (int,float) and r[k]==0
                        for k in ("views","clicks","cost","orders"))
                and r.get("warning") is False]
    return {"active":total, "approved":sum(r["audit"] in ("审核通过","通过可优化") for r in rows),
            "capacity":free, "eligible":eligible[:free]}


if __name__ == "__main__":
    print(json.dumps(preflight(**json.load(sys.stdin)),ensure_ascii=False))
