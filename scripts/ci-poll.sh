#!/usr/bin/env bash
# ci-poll.sh — CI 状态轮询真身，供 engine-pr-watchdog 复用。
# 用法：scripts/ci-poll.sh <PR_NUMBER> <owner/repo> [DEV_MODE_FILE]
# 退出码：0=已取得完整成功状态；10=明确失败；11=BEHIND；12=未知/不可判定。
# 依赖 gh、python3；只报状态，不执行 merge/rebase/fix。
set -euo pipefail

PR_NUMBER="${1:?需要 PR 号}"
REPO="${2:?需要 repo（格式：owner/repo）}"
DEV_MODE_FILE="${3:-}"
MANAGED_WORKSPACE="${POTETO_WORKSPACE_MANAGED:-}"
CHECK_FIELDS=mergeStateStatus,statusCheckRollup
if [[ "$REPO" == perfectuser21/zenithjoy-workspace && ( -f "$DEV_MODE_FILE" || "$MANAGED_WORKSPACE" == 1 ) ]]; then
  CHECK_FIELDS+=,number,url,state,isDraft,isCrossRepository,headRefName,headRefOid,baseRefName,baseRefOid,autoMergeRequest
fi

unknown() { echo "CI_UNKNOWN: $1" >&2; exit 12; }
command -v python3 >/dev/null 2>&1 || unknown '缺少 JSON 解析器 python3'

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
    unknown '无法读取 PR 检查状态'
  fi
  if ! STATE=$(printf '%s' "$SNAPSHOT" | python3 -c '
import json, sys

def classify(data):
    if not isinstance(data, dict):
        return "UNKNOWN"
    merge = data.get("mergeStateStatus")
    if merge not in {"CLEAN", "UNSTABLE", "HAS_HOOKS", "BLOCKED", "DRAFT", "BEHIND"}:
        return "UNKNOWN"
    checks = data.get("statusCheckRollup")
    if not isinstance(checks, list) or not checks:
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
'); then
    unknown '检查状态解析失败'
  fi

  if [[ "$CHECK_FIELDS" != mergeStateStatus,statusCheckRollup ]]; then
    if ! SIGNATURE=$(printf '%s' "$SNAPSHOT" | check_workspace_signature); then
      unknown '无法读取 Workspace 独立签名'
    fi
    case "$SIGNATURE" in
      LEGACY) ;;
      WAIT) STATE=WORKSPACE_PENDING ;;
      RESERVED) unknown 'Workspace 原候选已有 GitHub 自动合并预约，无法保证先验签再合并' ;;
      *) if [[ "$SIGNATURE" =~ ^[a-f0-9]{40}$ ]]; then printf '%s\n' "$SIGNATURE"
         else unknown 'Workspace 独立签名回执或原任务身份不匹配'; fi ;;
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
  sleep 30
done
