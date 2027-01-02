# 五项验收与两次核验均通过，才用冻结的 workflow-receipt 组装成功回执

**成功回执组装。** 五项独立验收通过且 004 的阶段、最终核验均为 PASS 后，主 Agent 在本轮工作目录调用一次冻结的 `workflow-receipt`。标准输入为主文“实现与状态”的终态字段，将 `deliveries` 换成 `files`，五个活动短名各映射一个 `evidence/` 下的本单已核交件 JSON 相对路径。脚本从 `../frozen/workflow-run-input.json` 核 Task、run 和 VID 范围，按活动核交件和批次。收尾只采纳已独验的成功状态（`success`、`completed`、`done` 或 `cleanup_completed`）。每条评论的身份原件在顶层或 `scope` 内须同时对应本单、运行和视频。历史排除和全拒绝沿用各自的只读交件。

受管评论组装前，先按原 ID 交叉核对 `collection` 交件、提交后的独立查询和采集原件。核政策版本、批次、正文、身份、原件引用及 `original_sha256`，后者按原提交字节核对，禁止重排序数据库 JSON 后替代。以下脚本只核能从交件和冻结输入复算的部分。

成功时将标准输出原样保存为 `workflow-result.json`。每项只交 `activity_key` 和 `outputs`，完整 `evidence` 留在活动原件，顶层引用沿用已核清单。组装不代替验收。组装失败只核对本单原件和映射，不改写状态、不重做采集。缺证、收尾空对象或业务未完成时按主文交失败或待核回执。

```python workflow-receipt
import hashlib
import json
import sys
from pathlib import Path

keys = ("preflight", "dedup", "qualification", "collection", "cleanup")

def require(ok):
    if not ok:
        raise ValueError

def nonblank(value):
    return isinstance(value, str) and value.strip()

def by_id(rows, field="video_id"):
    require(isinstance(rows, list))
    indexed = {row[field]: row for row in rows}
    require(len(indexed) == len(rows) and all(map(nonblank, indexed)))
    return indexed

def check_scoring_source(row, identity, frozen):
    scope = identity["scope"]
    resources = frozen["resources"]
    require(identity["version"] == 3 and identity["status"] == "observed")
    digest = identity["original_sha256"]
    require(nonblank(digest) and len(digest) == 64 and all(x in "0123456789abcdef" for x in digest))
    version = scope["policy_version"]
    require(type(version) is int or nonblank(version))
    originals = identity["originals"]
    require(isinstance(originals, dict))
    for role in ("panel", "profile", "reopened", "returned"):
        require(originals[role] and (isinstance(originals[role], dict) or nonblank(originals[role])))
    for k in ("tenant_id", "company_id"):
        require(nonblank(resources[k]) and scope[k] == resources[k])
    require(scope["task_id"] == frozen["task_id"] and scope["run"] == frozen["run_id"])
    for k in ("line_key", "nickname", "douyin_id", "profile_url", "video_id"):
        require(nonblank(row[k]) and scope[k] == row[k])
    require(nonblank(row["dedup_key"]) and nonblank(row["body"]))
    require(row.get("comment_body", row["body"]) == row["body"])
    require(scope["comment_body_sha256"] == hashlib.sha256(row["body"].encode()).hexdigest())


def check_deliveries(records, frozen):
    run = frozen["run_id"]
    tag = frozen["input"].get("run_tag", run)
    business = frozen["input"]["business"]
    ids = business["scope"]["video_ids"]
    require(isinstance(ids, list) and ids and all(map(nonblank, ids)) and len(set(ids)) == len(ids))
    pre, dedup, qualification, collection, cleanup = (records[k]["outputs"] for k in keys)
    require(set(pre) == {"Device", "Account", "Run"} and set(cleanup) == {"Device", "Run"})
    require(all(isinstance(obj, dict) and obj for obj in (*pre.values(), *cleanup.values())))
    require(pre["Run"]["run_tag"] == tag and cleanup["Run"].get("run_tag", tag) == tag)
    require(cleanup["Run"]["status"] in ("success", "completed", "done", "cleanup_completed"))

    claimed, judged, collected = (by_id(out["Video"]) for out in (dedup, qualification, collection))
    comments = by_id(collection["Comment"], "id")
    require(claimed.keys() == judged.keys() <= set(ids))
    require(records["dedup"] != records["qualification"])
    if not claimed:
        require(not collected and not comments)
        for key in ("dedup", "qualification", "collection"):
            out = records[key]["outputs"]
            require(set(out) <= {"Video", "Comment", "Run"} and out.get("Comment", []) == [])
            require(out["Run"] == {"metrics": {"excluded_count": len(ids), "eligible_count": 0}})
            require({"scope", "exclusions", "readback"} <= records[key]["evidence"]["run"].keys())
        return
    require(set(dedup) == set(qualification) == {"Video"} and set(collection) == {"Video", "Comment"})
    for row in claimed.values():
        require({"author", "comment_count", "keyword"} <= row.keys())
    for row in judged.values():
        require(row["judgment_status"] in ("matched", "rejected") and {"judgment_reason", "transcript"} <= row.keys())
    for row in (*claimed.values(), *judged.values(), *collected.values()):
        if "harvest_batch" in row:
            require(row["harvest_batch"] == run)
    matched = {vid for vid, row in judged.items() if row["judgment_status"] == "matched"}
    require(collected.keys() == (matched or judged.keys()))
    limit = business.get("comment_limit")
    if "comment_limit" in business:
        require(type(limit) is int and 1 <= limit <= 100 and len(comments) <= limit)
    sample = business["scope"].get("collection_scope", {})
    if matched and sample.get("kind") == "task_sample":
        target = sample.get("target")
        require(type(target) is int and target == limit == len(comments))
    for vid, row in collected.items():
        require(row["judgment_status"] == judged[vid]["judgment_status"])
    if not matched:
        require(all(set(row) == {"video_id", "judgment_status"} for row in collected.values()))
        require({"scope", "qualification", "readback"} <= records["collection"]["evidence"]["run"].keys())
    for row in comments.values():
        require(row["video_id"] in matched and row["harvest_batch"] == run)
        identity = row["recipient_evidence"]
        require(isinstance(identity, dict) and identity)
        binding = dict(video_id=row["video_id"], task_id=frozen["task_id"], run=run, run_id=run)
        if frozen.get("resources") is not None:
            check_scoring_source(row, identity, frozen)
        sources = (identity, identity.get("scope", {}))
        for source in sources:
            require(all(source[k] == binding[k] for k in source.keys() & binding.keys()))
        require(any({"task_id", "video_id"} <= s.keys() and ("run_id" in s or "run" in s) for s in sources))

try:
    result = json.load(sys.stdin)
    files = result.pop("files")
    require(set(result) == {"task_id", "run_id", "status", "summary", "evidence"})
    require(result["status"] == "completed" and isinstance(files, dict) and set(files) == set(keys))
    require(all(nonblank(result[k]) for k in ("task_id", "run_id", "summary")) and len(result["summary"]) <= 2000)
    frozen = json.loads(Path("../frozen/workflow-run-input.json").read_text(encoding="utf-8"))
    require(all(result[k] == frozen[k] for k in ("task_id", "run_id")))
    refs = result["evidence"]
    require(isinstance(refs, list) and 1 <= len(refs) <= 24)
    for item in refs:
        require(isinstance(item, dict) and set(item) == {"ref"} and nonblank(item["ref"]) and len(item["ref"]) <= 500)
    root = Path.cwd() / "evidence"
    seen = set()
    records = {}
    for key in keys:
        path = Path(files[key])
        require(not path.is_absolute() and path.parts[0] == "evidence" and ".." not in path.parts)
        path = path.resolve(strict=True)
        require(root in path.parents and path.is_file() and path not in seen)
        seen.add(path)
        data = json.loads(path.read_text(encoding="utf-8"))
        require(set(data) == {"outputs", "evidence"} and all(isinstance(v, dict) and v for v in data.values()))
        for group in data["evidence"].values():
            require(isinstance(group, dict) and group and all(map(nonblank, group.values())))
        records[key] = data
    check_deliveries(records, frozen)
    result["deliveries"] = [{"activity_key": key, "outputs": records[key]["outputs"]} for key in keys]
    print(json.dumps(result, ensure_ascii=False, allow_nan=False))
except (OSError, ValueError, KeyError, TypeError, IndexError, AttributeError, RuntimeError):
    sys.exit("终态摘要或活动交件不完整，请核对本单原件")
```
