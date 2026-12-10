#!/usr/bin/env bash
# ci-poll.sh — CI 状态轮询真身，供 engine-pr-watchdog 复用。
# 用法：scripts/ci-poll.sh <PR_NUMBER> <owner/repo> [DEV_MODE_FILE]
# 兼容调用保留既有退出码；watchdog 调用另传 mode、phase、expected head。
# 依赖 gh、python3；只报状态，不执行 merge/rebase/fix。
set -euo pipefail

PR_NUMBER="${1:?需要 PR 号}"
REPO="${2:?需要 repo（格式：owner/repo）}"
DEV_MODE_FILE="${3:-}"
MANAGED_WORKSPACE="${POTETO_WORKSPACE_MANAGED:-}"
WATCHDOG_MODE="${4:-}"
WATCHDOG_PHASE="${5:-babysit}"
EXPECTED_HEAD="${6:-}"
CHECK_FIELDS=mergeStateStatus,statusCheckRollup
IDENTITY_FIELDS=number,url,state,headRefName,headRefOid,baseRefName,baseRefOid
WORKSPACE_SIGNATURE=0
TOONFLOW_REPO=perfectuser21/zenithjoy-toonflow
lease_rounds=0
poll_seconds=30

unknown() { echo "CI_UNKNOWN: $1" >&2; exit 12; }
command -v python3 >/dev/null 2>&1 || unknown '缺少 JSON 解析器 python3'
if [[ "$REPO" == perfectuser21/zenithjoy-workspace && ( -f "$DEV_MODE_FILE" || "$MANAGED_WORKSPACE" == 1 ) ]]; then
  WORKSPACE_SIGNATURE=1
  CHECK_FIELDS+=,$IDENTITY_FIELDS,isDraft,isCrossRepository,autoMergeRequest
fi
if [[ -n "$WATCHDOG_MODE" ]]; then
  [[ "$PR_NUMBER" =~ ^[1-9][0-9]*$ && "$REPO" =~ ^[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+$ ]] || unknown '需要明确仓库和 PR'
  [[ "$WATCHDOG_MODE" =~ ^(drive|check|threads-only)$ && "$WATCHDOG_PHASE" =~ ^(babysit|terminal)$ ]] || unknown '观察模式或阶段未知'
  if [[ "$WATCHDOG_MODE" == drive || -n "$EXPECTED_HEAD" ]]; then
    [[ "$EXPECTED_HEAD" =~ ^[a-f0-9]{40}$ ]] || unknown '需要原候选完整 HEAD'
  fi
  [[ "$WATCHDOG_MODE/$WATCHDOG_PHASE" != threads-only/terminal ]] || unknown '终态阶段需要 drive 或 check 模式'
  CHECK_FIELDS=$IDENTITY_FIELDS,mergeCommit
  case "$WATCHDOG_MODE/$WATCHDOG_PHASE" in
    drive/babysit|check/babysit)
      CHECK_FIELDS+=,mergeStateStatus,statusCheckRollup,mergeable,reviewDecision,isDraft,isCrossRepository,autoMergeRequest ;;
  esac
fi

read_scope() {
  python3 -c '
import json, re, sys

try:
    pr, repo, head = sys.argv[1:]
    data = json.load(sys.stdin)
    if (type(data["number"]) is not int or data["number"] != int(pr)
            or data["url"] != f"https://github.com/{repo}/pull/{pr}"
            or data["state"] not in ("OPEN", "MERGED", "CLOSED")
            or not all(re.fullmatch(r"[a-f0-9]{40}", data[k]) for k in ("headRefOid", "baseRefOid"))
            or not all(isinstance(data[k], str) and data[k].strip() for k in ("headRefName", "baseRefName"))
            or (head and data["headRefOid"] != head)):
        raise ValueError("PR 或原候选 SHA 不匹配")
    commit = data["mergeCommit"]
    if data["state"] == "MERGED":
        if not isinstance(commit, dict) or not re.fullmatch(r"[a-f0-9]{40}", commit.get("oid", "")):
            raise ValueError("合并提交缺失或无效")
    elif commit is not None:
        raise ValueError("开放或关闭状态与合并提交矛盾")
    print(data["state"])
except (ValueError, KeyError, TypeError):
    sys.exit(12)
' "$PR_NUMBER" "$REPO" "$EXPECTED_HEAD"
}

observe_review_threads() {
  gh api graphql --paginate --slurp \
    -f query='query($owner:String!,$name:String!,$pr:Int!,$endCursor:String){repository(owner:$owner,name:$name){pullRequest(number:$pr){headRefOid reviewThreads(first:100,after:$endCursor){nodes{id isResolved} pageInfo{hasNextPage endCursor}}}}}' \
    -f owner="${REPO%/*}" -f name="${REPO#*/}" -F pr="$PR_NUMBER" | python3 -c '
import json, sys

try:
    head = sys.argv[1]
    pages = json.load(sys.stdin)
    unresolved = []
    seen = set()
    if not isinstance(pages, list) or not pages:
        raise ValueError()
    for index, page in enumerate(pages):
        if page.get("errors"):
            raise ValueError()
        pr = page["data"]["repository"]["pullRequest"]
        threads = pr["reviewThreads"]
        if (pr["headRefOid"] != head or not isinstance(threads["nodes"], list)
                or threads["pageInfo"]["hasNextPage"] is not (index < len(pages) - 1)):
            raise ValueError()
        for thread in threads["nodes"]:
            thread_id = thread["id"]
            if not isinstance(thread_id, str) or not thread_id or thread_id in seen:
                raise ValueError()
            seen.add(thread_id)
            if type(thread["isResolved"]) is not bool:
                raise ValueError()
            if not thread["isResolved"]:
                unresolved.append(thread_id)
    print(json.dumps(unresolved))
except (AttributeError, KeyError, TypeError, ValueError):
    sys.exit(12)
' "$1"
}

report_watchdog() {
  printf '%s' "$SNAPSHOT" | python3 -c '
import json, sys
data = json.load(sys.stdin)
repo, outcome, threads = sys.argv[1:]
record = {"status": outcome, "repo": repo, "pr": data["number"], "url": data["url"],
          "branch": data["headRefName"], "head_sha": data["headRefOid"],
          "base_branch": data["baseRefName"], "base_sha": data["baseRefOid"],
          "unresolved_threads": json.loads(threads)}
if outcome in ("BEHIND", "CONFLICT"):
    record["next"] = "由原候选 owner 核对授权、基线漂移和受影响的调用方，再按需更新自己的分支"
if outcome == "MERGED":
    record["merge_sha"] = data["mergeCommit"]["oid"]
print(json.dumps(record, ensure_ascii=False))
' "$REPO" "$1" "${THREADS:-[]}"
  exit "$2"
}

# 领取回执只随正在运行的 owner 传入，无租约的历史调用沿用原观察方式。
keep_owner_lease() {
  [[ "$WATCHDOG_MODE" == drive && -n "${WATCHDOG_CLAIM_RECEIPT:-}" ]] || return 0
  local branch lease
  branch=$(python3 -c 'import json,sys; print(json.load(sys.stdin)["headRefName"])' <<< "$SNAPSHOT")
  lease=$(python3 "$(dirname "${BASH_SOURCE[0]}")/../engine-pr-watchdog/scripts/heartbeat.py" \
      "$WATCHDOG_CLAIM_RECEIPT" "$DEV_MODE_FILE" "$REPO" "$PR_NUMBER" "$EXPECTED_HEAD" \
      "$branch" "$lease_rounds" "$1" "${BRAIN_API_URL:-${BRAIN_URL:-http://localhost:5221}}") || unknown '原任务续约无法确认'
  case "$lease" in
    LEGACY) return 0 ;;
    LOST) report_watchdog LEASE_LOST 14 ;;
    YIELD) report_watchdog "$1" 14 ;;
  esac
  poll_seconds=$lease
  lease_rounds=$((lease_rounds + 1))
}

check_workspace_signature() {
  python3 -c '
import json, re, subprocess, sys
from pathlib import Path
from urllib.parse import urlencode

UUID = r"[a-f0-9]{8}(?:-[a-f0-9]{4}){3}-[a-f0-9]{12}"
SHA = r"[a-f0-9]{40}"
SIGNED = "poteto/independent-e2e-v1"

def read_brain(url):
    response = subprocess.run(
        ["curl", "--silent", "--show-error", "--max-time", "10", "--write-out", "\n%{http_code}", url],
        capture_output=True, text=True, check=True, timeout=12,
    )
    body, _, status = response.stdout.rpartition("\n")
    return status, json.loads(body)

def verify(pr, repo, marker, brain, ci_state, managed_flag, snapshot):
    managed = managed_flag == "1"
    if ci_state != "GREEN" and isinstance(snapshot, dict) and snapshot.get("autoMergeRequest") is None:
        return "LEGACY"
    task_ids = re.findall(r"^task_id:[ \t]*([^ \t\r\n]*)[ \t]*$", Path(marker).read_text(), re.M)
    if not task_ids or task_ids == [""]:
        return "UNKNOWN" if managed else "LEGACY"
    if len(task_ids) != 1 or not re.fullmatch(UUID, task_ids[0]):
        return "UNKNOWN"
    task_id = task_ids[0]
    task_url = brain.rstrip("/") + "/api/brain/tasks/" + task_id
    status, task = read_brain(task_url)
    if status != "200" or task.get("id") != task_id:
        return "UNKNOWN"
    result = task.get("result") or {}
    if (not managed and task.get("task_type") != "codex_dev" and result.get("coding_pathway_selection") is None
            and result.get("ship_candidate") is None):
        return "LEGACY"
    head, base = snapshot.get("headRefOid"), snapshot.get("baseRefOid")
    if not re.fullmatch(SHA, head or "") or not re.fullmatch(SHA, base or "") or head == base:
        return "UNKNOWN"
    url = f"https://github.com/{repo}/pull/{pr}"
    if (snapshot.get("number") != pr or snapshot.get("url") != url or snapshot.get("state") != "OPEN"
            or snapshot.get("baseRefName") != "main" or snapshot.get("isCrossRepository") is not False):
        return "UNKNOWN"
    candidate = result.get("ship_candidate") or {}
    expected = {"task_id": task_id, "repo": repo, "pr_number": pr, "pr_url": url,
                "head_sha": head, "pr_state": "OPEN", "merged": False}
    if (task.get("status") != "in_progress" or (task.get("payload") or {}).get("branch") != snapshot.get("headRefName")
            or not task.get("claimed_by") or candidate.get("actor") != task["claimed_by"]
            or any(candidate.get(key) != value for key, value in expected.items())):
        return "UNKNOWN"
    if "autoMergeRequest" not in snapshot:
        return "UNKNOWN"
    if snapshot["autoMergeRequest"] is not None:
        return "RESERVED"
    if snapshot.get("isDraft") is not False or snapshot.get("mergeStateStatus") != "CLEAN":
        return "WAIT"
    contexts = [item for item in snapshot["statusCheckRollup"] if item.get("context") == SIGNED]
    if not contexts:
        return "WAIT"
    if len(contexts) != 1 or contexts[0].get("__typename") != "StatusContext" or contexts[0].get("state") != "SUCCESS":
        return "UNKNOWN"
    query = urlencode({"pr": pr, "head": head, "base": base})
    status, proof = read_brain(task_url + "/coding-merge-receipt?" + query)
    if status == "409":
        return "WAIT"
    expected_proof = {"task_id": task_id, "repo": repo, "pr": pr, "head": head, "base": base}
    if (status != "200" or any(proof.get(key) != value for key, value in expected_proof.items())
            or proof.get("verdict") not in {"PASS", "PASS+NOTES"} or not re.fullmatch(UUID, proof.get("qa_run_id") or "")):
        return "UNKNOWN"
    return head

try:
    print(verify(int(sys.argv[1]), *sys.argv[2:], json.load(sys.stdin)))
except (OSError, ValueError, TypeError, AttributeError, KeyError, subprocess.SubprocessError):
    print("UNKNOWN")
' "$PR_NUMBER" "$REPO" "$DEV_MODE_FILE" "${BRAIN_API_URL:-${BRAIN_URL:-http://localhost:5221}}" "$STATE" "$MANAGED_WORKSPACE"
}

while true; do
  # 同一次 PR 查询取得当前 head 的检查和合并状态；API 失败不能当空检查。
  if ! SNAPSHOT=$(gh pr view "$PR_NUMBER" --repo "$REPO" \
    --json "$CHECK_FIELDS" 2>/dev/null); then
    if [[ -z "$WATCHDOG_MODE" || "$WATCHDOG_PHASE" != babysit || ! -f "$DEV_MODE_FILE" ||
          "$REPO" == "$TOONFLOW_REPO" || "$REPO" == perfectuser21/zenithjoy-workspace ]]; then
      unknown '无法读取 PR 检查状态'
    fi
    helper="$(cd "$(dirname "${BASH_SOURCE[0]}")/../engine-pr-watchdog" && pwd)"
    SNAPSHOT=$(python3 "$helper/scripts/record-terminal.py" --observe-registered-actions \
      --loaded-skill "$helper/SKILL.md" --repo "$REPO" --pr "$PR_NUMBER" --expected-head "$EXPECTED_HEAD" \
      --worktree "$(dirname "$DEV_MODE_FILE")" --dev-mode "$DEV_MODE_FILE" \
      --brain-url "${BRAIN_API_URL:-${BRAIN_URL:-http://localhost:5221}}") || unknown '无法核实登记仓原生检查状态'
  fi
  if [[ -n "$WATCHDOG_MODE" ]]; then
    PR_STATE=$(printf '%s' "$SNAPSHOT" | read_scope) || unknown 'PR 状态或原候选身份不匹配'
    if [[ "$PR_STATE" != OPEN ]]; then
      report_watchdog "$PR_STATE" 0
    fi
    if [[ "$WATCHDOG_PHASE" == terminal ]]; then
      if [[ "$WATCHDOG_MODE" == check ]]; then report_watchdog OPEN 14; fi
      keep_owner_lease OPEN
      sleep "$poll_seconds"
      continue
    fi
    if [[ "$WATCHDOG_MODE" != threads-only ]]; then
      MERGE_STATE=$(printf '%s' "$SNAPSHOT" | python3 -c '
import json, sys
d = json.load(sys.stdin)
m, s = d.get("mergeable"), d.get("mergeStateStatus")
if m == "CONFLICTING" or s == "DIRTY":
    print("CONFLICT")
elif m != "MERGEABLE" or s not in {"BEHIND", "BLOCKED", "CLEAN", "DRAFT", "HAS_HOOKS", "UNSTABLE"}:
    sys.exit(12)
else:
    print(s)
') || unknown '合并风险未知'
      case "$MERGE_STATE" in
        CONFLICT|BEHIND) report_watchdog "$MERGE_STATE" 11 ;;
      esac
    fi
    HEAD=$(printf '%s' "$SNAPSHOT" | python3 -c 'import json, sys; print(json.load(sys.stdin)["headRefOid"])')
    THREADS=$(observe_review_threads "$HEAD") || unknown '审查线程或其候选 HEAD 无法读回'
    if [[ "$WATCHDOG_MODE" == threads-only ]]; then
      report_watchdog REVIEW_THREADS 14
    fi
    if [[ "$THREADS" != '[]' ]]; then
      report_watchdog REVIEW_REQUIRED 14
    fi
    GATE=$(printf '%s' "$SNAPSHOT" | python3 -c '
import json, sys
d = json.load(sys.stdin)
if (type(d.get("isDraft")) is not bool or type(d.get("isCrossRepository")) is not bool
        or "autoMergeRequest" not in d or "reviewDecision" not in d
        or d["reviewDecision"] not in ("", None, "APPROVED", "CHANGES_REQUESTED", "REVIEW_REQUIRED")):
    sys.exit(12)
if d["autoMergeRequest"] is not None:
    print("RESERVED")
elif d["isDraft"] or d["isCrossRepository"] or d["reviewDecision"] in ("CHANGES_REQUESTED", "REVIEW_REQUIRED"):
    print("OWNER_APPROVAL")
else:
    print("CHECKS")
') || unknown '草稿、审查或自动合并预约无法确认'
    case "$GATE" in
      RESERVED) unknown '原候选已有 GitHub 自动合并预约，需由授权 owner 核对' ;;
      OWNER_APPROVAL) report_watchdog OWNER_APPROVAL 14 ;;
    esac
  fi
  PRODUCT=other
  if [[ "$REPO" == "$TOONFLOW_REPO" && -n "$WATCHDOG_MODE" ]]; then PRODUCT=toonflow; fi
  if [[ "$PRODUCT" == other && -n "$WATCHDOG_MODE" && "$WORKSPACE_SIGNATURE" == 0 && -f "$DEV_MODE_FILE" ]]; then PRODUCT=registered_probe; fi
  if ! STATE=$(printf '%s' "$SNAPSHOT" | python3 -c '
import json, sys

def classify(data):
    if not isinstance(data, dict):
        return "UNKNOWN"
    merge = data.get("mergeStateStatus")
    if merge not in {"CLEAN", "UNSTABLE", "HAS_HOOKS", "BLOCKED", "DRAFT", "BEHIND"}:
        return "UNKNOWN"
    if sys.argv[1] == "registered_probe" and data.get("_registered_checks_restricted") is True:
        return "GREEN" if data.get("_registered_actions_verified") is True else "PENDING"
    checks = data.get("statusCheckRollup")
    if checks == [] and sys.argv[1] == "registered_probe":
        return "EMPTY"
    if not isinstance(checks, list) or not checks:
        return "UNKNOWN"
    if (sys.argv[1] == "registered_probe" and len(checks)==1 and isinstance(checks[0],dict)
            and checks[0].get("__typename")=="StatusContext" and checks[0].get("context")=="poteto/independent-e2e-v1"
            and checks[0].get("state")=="SUCCESS"):
        return "SIGNATURE_ONLY"
    if sys.argv[1] == "toonflow":
        # GitHub 独立验签状态由受保护交付阶段发布。
        checks = [item for item in checks if not isinstance(item, dict)
                  or item.get("context") != "poteto/independent-e2e-v1"]
        native = [item for item in checks if isinstance(item, dict)
                  and item.get("__typename") == "CheckRun"
                  and item.get("name") == "Toonflow PR regression"
                  and item.get("workflowName") == "Server build"]
        if len(native) != 1 or data.get("baseRefName") != "master":
            return "UNKNOWN"
        if native[0].get("conclusion") in {"NEUTRAL", "SKIPPED"}:
            return "UNKNOWN"
    states = []
    for item in checks:
        if not isinstance(item, dict):
            return "UNKNOWN"
        kind = item.get("__typename")
        if kind == "CheckRun":
            status, conclusion = item.get("status"), item.get("conclusion")
            if status in {"QUEUED", "IN_PROGRESS", "WAITING", "PENDING", "REQUESTED"} and conclusion in (None, ""):
                states.append("PENDING")
            elif status == "COMPLETED":
                if conclusion == "SUCCESS":
                    states.append("SUCCESS")
                elif conclusion in {"NEUTRAL", "SKIPPED"}:
                    states.append("SKIPPED")
                elif conclusion in {"FAILURE", "CANCELLED", "TIMED_OUT", "ACTION_REQUIRED", "STARTUP_FAILURE", "STALE"}:
                    states.append("FAILED")
                else:
                    return "UNKNOWN"
            else:
                return "UNKNOWN"
        elif kind == "StatusContext":
            state = item.get("state")
            if state == "SUCCESS":
                states.append("SUCCESS")
            elif state in {"PENDING", "EXPECTED"}:
                states.append("PENDING")
            elif state in {"FAILURE", "ERROR"}:
                states.append("FAILED")
            else:
                return "UNKNOWN"
        else:
            return "UNKNOWN"
    if "FAILED" in states:
        return "FAILED"
    if merge == "BEHIND":
        return "BEHIND"
    if "PENDING" in states:
        return "PENDING"
    # 全部跳过没有成功证据，不能宣称全绿。
    return "GREEN" if "SUCCESS" in states else "UNKNOWN"

try:
    print(classify(json.load(sys.stdin)))
except (ValueError, TypeError):
    print("UNKNOWN")
' "$PRODUCT"); then
    unknown '检查状态解析失败'
  fi

  if [[ "$STATE" == EMPTY || "$STATE" == SIGNATURE_ONLY ]]; then
    helper="$(dirname "${BASH_SOURCE[0]}")/../engine-pr-watchdog"
    if ! empty=$(python3 "$helper/scripts/record-terminal.py" --observe-registered-empty \
        --loaded-skill "$helper/SKILL.md" --repo "$REPO" --pr "$PR_NUMBER" --expected-head "$EXPECTED_HEAD" \
        --worktree "$(dirname "$DEV_MODE_FILE")" --dev-mode "$DEV_MODE_FILE" \
        --brain-url "${BRAIN_API_URL:-${BRAIN_URL:-http://localhost:5221}}"); then
      unknown '无法核实登记仓原单及空检查的保护规则'
    fi
    case "$empty/$STATE" in
      LEGACY/SIGNATURE_ONLY) STATE=GREEN ;;
      READY/*) STATE=GREEN ;;
      WAIT/*) STATE=PENDING ;;
      *) STATE=UNKNOWN ;;
    esac
  fi

  if [[ "$WORKSPACE_SIGNATURE" == 1 ]]; then
    if ! SIGNATURE=$(printf '%s' "$SNAPSHOT" | check_workspace_signature); then
      unknown '无法读取 Workspace 独立签名'
    fi
    case "$SIGNATURE" in
      LEGACY) ;;
      WAIT) STATE=WORKSPACE_PENDING ;;
      RESERVED) unknown 'Workspace 原候选已有 GitHub 自动合并预约，无法保证先验签再合并' ;;
      *) if [[ "$SIGNATURE" =~ ^[a-f0-9]{40}$ ]]; then
           if [[ -z "$WATCHDOG_MODE" ]]; then printf '%s\n' "$SIGNATURE"; fi
         else unknown 'Workspace 独立签名回执或原任务身份不匹配'; fi ;;
    esac
  fi

  if [[ -n "$WATCHDOG_MODE" ]]; then
    case "$STATE" in
      FAILED) report_watchdog CI_FAILED 10 ;;
      BEHIND) report_watchdog BEHIND 11 ;;
      GREEN)
        if [[ "$MERGE_STATE" == CLEAN || "$PRODUCT/$MERGE_STATE" == toonflow/BLOCKED ]]; then
          keep_owner_lease MERGE_READY
          report_watchdog MERGE_READY 13
        fi
        report_watchdog OWNER_APPROVAL 14 ;;
      PENDING|WORKSPACE_PENDING)
        if [[ "$WATCHDOG_MODE" == check ]]; then report_watchdog "$STATE" 14; fi
        keep_owner_lease "$STATE" ;;
    esac
  fi
  case "$STATE" in
    FAILED) echo 'CI_FAILED: 存在明确失败的 check' >&2; exit 10 ;;
    BEHIND) echo 'BEHIND: 分支落后 main' >&2; exit 11 ;;
    GREEN) echo 'CI_GREEN' >&2; exit 0 ;;
    PENDING) echo "$(TZ=Asia/Shanghai date '+%H:%M:%S') CI polling | pending" >&2 ;;
    WORKSPACE_PENDING) echo "$(TZ=Asia/Shanghai date '+%H:%M:%S') Workspace 候选等待独立签名或合并准入" >&2 ;;
    *) unknown '检查缺失、格式异常或状态不可判定' ;;
  esac
  sleep "$poll_seconds"
done
