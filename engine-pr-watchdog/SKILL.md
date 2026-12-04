---
name: engine-pr-watchdog
version: 3.7.1
updated: 2026-12-04
description: PR 合并守卫。任何 PR 开完后立刻调用，监控所有 repo 的 open PR，阻塞轮询 CI + 合并状态，CI 失败自动修复，直到全部 PR 合并才退出。不使用 ScheduleWakeup，不提前 exit。
trigger: 任何 PR 开完之后（gh pr create 之后），立刻调用本 skill。engine-ship 完成后也调用。
changelog:
  - "3.7.1: Workspace 与 Toonflow 受管独立仓在合并结单后回收精确本地开发分支，保留验收副本。"
  - "3.7.0: Toonflow 受管原候选观察独立验签和产品可信合并，核对原任务终态。"
  - "3.6.0: Workspace 受管候选须读回原任务的独立签名与当前基线，再按完整提交 SHA 合并。"
  - "3.5.8: 同 release 支持原冻结 original_executor，并验证终态释放 claim 后的同候选回读。"
  - "3.5.7: 同 release 结单读取历史 Feature，拒绝冲突和错绑，保留原冻结记录。"
  - "3.5.6: 核对历史冻结字段与完整验收，写后保留原记录并验证字段未变。"
  - "3.5.5: 冻结 executor.actor 只读兼容；顶层/嵌套、claim、候选及凭证身份必须一致，不改冻结选择。"
  - "3.5.4: 精确读回候选与 GitHub 终态，合并后仍有待验的 DoD 时保留任务和工作树。"
---

> **CRITICAL LANGUAGE RULE**: 所有输出简体中文。

## 职责

监控所有 repo 的 open PR，**全程阻塞不退出**：
- CI 失败 → 自动诊断修复 → 继续轮询
- CI 通过且 PR 仍开放 → Workspace 受管候选核对独立签名与当前基线，再按完整提交 SHA 合并。Toonflow 普通受管候选等待可信产品工作流合并。其他 PR 确认 auto-merge 已启用。随后继续轮询终态。
- 分支 BEHIND → rebase → 继续轮询
- PR 有终态 → 核对原 Task 与候选 HEAD，完整验收后写 PASS，关闭未合并写 FAIL，合并后待验收则保留任务
- 全部合并 → 退出
- **禁止使用 ScheduleWakeup。禁止提前 exit。**

---

## Step 1: 确定监控目标

优先从调用上下文拿 PR 号和 REPO。没有的话，直接查所有 repo 的 open PR：

```bash
WATCH_REPOS="perfectuser21/cecelia perfectuser21/zenithjoy-workspace perfectuser21/zenithjoy-skills"
TARGETS=""
for REPO in $WATCH_REPOS; do
  if ! OPEN_PRS=$(gh pr list --repo "$REPO" --state open --json number,headRefName,title); then
    echo "CI_UNKNOWN: 无法读取待监控 PR" >&2
    exit 12
  fi
  if ! REPO_TARGETS=$(printf '%s' "$OPEN_PRS" | python3 -c '
import json, re, sys
try:
    rows = json.load(sys.stdin)
    if not isinstance(rows, list):
        raise ValueError("PR 列表不是数组")
    for row in rows:
        if (not isinstance(row, dict) or type(row.get("number")) is not int
                or row["number"] <= 0 or not isinstance(row.get("title"), str)
                or not isinstance(row.get("headRefName"), str)
                or not re.fullmatch(r"[^\s]+", row["headRefName"])):
            raise ValueError("PR 条目格式无效")
    for row in rows:
        print(str(row["number"]) + " " + row["headRefName"])
except (ValueError, TypeError):
    sys.exit(12)
'); then
    echo "CI_UNKNOWN: 待监控 PR 列表缺失或格式异常" >&2
    exit 12
  fi
  while read -r num branch; do
    [ -n "$num" ] || continue
    TARGETS="${TARGETS}REPO=$REPO PR=$num BRANCH=$branch"$'\n'
  done <<< "$REPO_TARGETS"
done
# 所有仓库均取得合法响应后才交付目标，避免部分读取失败时误继续。
if [ -n "$TARGETS" ]; then
  printf '%s' "$TARGETS"
else
  echo "无待监控 open PR；未核验指定 PR 终态，不执行清理或任务完成回写"
fi
```

对每个找到的 PR 执行 Step 2。只有所有查询成功且均为合法 JSON `[]` 才表示无待监控 PR；这不是已合并证据，不执行 Step 5 清理、任务完成回写或会话关闭。任何 API 失败、空白或坏 JSON 均返回未知 `12`。

---

## Step 2: 阻塞轮询主循环

> **工具限制**：Bash 工具 timeout 硬上限为 600000ms（10 分钟）。这不是轮询时长，只是单次调用上限。
>
> **核心规则**：每次 Bash 调用结束后（无论是超时、CI 失败还是 BEHIND），Claude 必须立刻检查退出码并决定下一步。**只要 PR 未合并/关闭，就必须立刻发起下一次 Bash 调用，不得输出文字给用户，不得结束 turn。** Stop Hook 只在 turn 结束时触发——只要 Claude 一直在发 tool call，session 就不会中断。
>
> **禁止 run_in_background**：本 skill 的所有 Bash 调用（包括 git push、git rebase）必须**同步执行**，绝不使用 `run_in_background: true`。后台执行会导致 turn 结束，Stop Hook 触发，轮询循环断裂。

**退出码：**
- `0` = 已读到 PR 合并或关闭 → Step 5 再次验真；按原 Task 的完整验收决定是否结单
- `10` = CI 失败 → 执行 Step 3 修复，修完后**立刻重新进入 Step 2**
- `11` = 分支 BEHIND → 执行 Step 4 rebase，完成后**立刻重新进入 Step 2**
- `12` = 状态未知（API 错误、检查缺失或格式异常）→ 保持任务未完成，恢复状态读取后重新核验；不得当作已合并、CI 测试失败或继续合并的依据
- 超时（Bash call 到 10 分钟）→ **立刻重新发起 Step 2 的 Bash 调用，不输出任何文字**

执行下列命令前，从**本次实际 Skill 加载上下文**取得本文件的绝对路径并填写 `LOADED_SKILL_MD`。路径未提供时保持未知状态，不执行命令。不要用当前目录、固定安装位置或 Claude 专属变量猜测该路径。安装引用可通过符号链接定位完整中央 release；脚本必须属于解析后的同一物理 release。

Workspace 受管任务传入当前 worktree 的 `DEV_MODE_FILE`。同版本脚本从该文件取原 Task ID，只读核对 GitHub 候选与 Brain 独立验签投影，成功后输出唯一允许合并的完整提交 SHA。原任务缺少候选或签名验真异常时，保持任务开放并重新核验。原候选已有 GitHub 自动合并预约时返回清晰的未知状态，要求核对该预约才能确认验签顺序。

Toonflow 普通受管任务保留原任务标记和工作树，轮询真实回归、Brain 验签回执与 GitHub 独立状态。
即使签名已确认也继续等待 master 的可信工作流。原候选基线变化或身份无法验真时保持未知。

```bash
LOADED_SKILL_MD='<本次实际加载的SKILL.md绝对路径>'
if ! CI_POLL_SCRIPT=$(python3 - "$LOADED_SKILL_MD" <<'PYTHON'
from pathlib import Path
import re
import sys

try:
    loaded = Path(sys.argv[1])
    if not loaded.is_absolute():
        raise ValueError("实际加载 Skill 路径必须为绝对路径")
    skill = loaded.resolve(strict=True)
    if not skill.is_file() or skill.name != "SKILL.md" or skill.parent.name != "engine-pr-watchdog":
        raise ValueError("实际路径不是 watchdog 技能正文")
    frontmatter = skill.read_text(encoding="utf-8").split("---", 2)
    if len(frontmatter) != 3 or frontmatter[0].strip():
        raise ValueError("Skill 头部格式无效")
    header = frontmatter[1]
    if (re.findall(r"^name:\s*(.+?)\s*$", header, re.M) != ["engine-pr-watchdog"]
            or re.findall(r"^version:\s*(.+?)\s*$", header, re.M) != ["3.7.1"]):
        raise ValueError("实际加载 Skill 名称或版本不符")
    release = skill.parent.parent
    script = release / "scripts" / "ci-poll.sh"
    if not script.is_file() or script.resolve(strict=True) != script:
        raise ValueError("同版本脚本缺失或物理路径越界")
    print(script)
except (OSError, ValueError) as error:
    sys.exit(str(error))
PYTHON
); then
  echo "CI_UNKNOWN: 无法确认本次加载 Skill 的同版本脚本" >&2
  exit 12
fi
printf 'watchdog 固定脚本: %s\n' "$CI_POLL_SCRIPT" >&2
PR_NUMBER=<PR号>
REPO=<owner/repo>          # 如 perfectuser21/cecelia
WORKTREE_PATH=<worktree路径>
DEV_MODE_FILE=<.dev-mode文件路径>
MAX_FIXES=3
# FIX_COUNT 持久化到文件，防止 Bash 重新调用时计数归零
FIX_COUNT_FILE="/tmp/watchdog-fix-count-${PR_NUMBER}"
FIX_COUNT=$(cat "$FIX_COUNT_FILE" 2>/dev/null || echo 0)

record_ci_failure() {
  if [ "$FIX_COUNT" -ge "$MAX_FIXES" ]; then
    echo "🚨 连续修复 $MAX_FIXES 次仍失败，需要人工介入"
    rm -f "$FIX_COUNT_FILE"
    exit 10
  fi
  FIX_COUNT=$((FIX_COUNT+1))
  echo "$FIX_COUNT" > "$FIX_COUNT_FILE"
  echo "❌ CI 有失败（第 $FIX_COUNT 次）"
  exit 10
}

echo "🔍 开始监控 PR #$PR_NUMBER ($REPO)"

while true; do
  if [[ "$REPO" == perfectuser21/zenithjoy-toonflow ]]; then
    TOONFLOW_OBSERVATION=$(python3 "${CI_POLL_SCRIPT%/scripts/ci-poll.sh}/engine-pr-watchdog/scripts/record-terminal.py" \
      --loaded-skill "$LOADED_SKILL_MD" --repo "$REPO" --pr "$PR_NUMBER" \
      --worktree "$WORKTREE_PATH" --dev-mode "$DEV_MODE_FILE" \
      --brain-url "${BRAIN_API_URL:-${BRAIN_URL:-http://localhost:5221}}" --observe-toonflow) || {
      OBSERVE_EXIT=$?
      if [ "$OBSERVE_EXIT" -eq 10 ]; then
        record_ci_failure
      fi
      exit "$OBSERVE_EXIT"
    }
    case "$TOONFLOW_OBSERVATION" in
      LEGACY) ;;
      TOONFLOW_TERMINAL) break ;;
      TOONFLOW_WAITING_CI|TOONFLOW_WAITING_SIGNATURE|TOONFLOW_WAITING_MERGE)
        printf '%s\n' "$TOONFLOW_OBSERVATION" >&2
        sleep 30 || exit "$?"
        continue
        ;;
      *) echo 'CI_UNKNOWN: 无法确认 Toonflow 原任务候选状态' >&2; exit 12 ;;
    esac
  fi
  # ── 检查是否已合并 ──────────────────────────────
  if ! STATE=$(gh pr view "$PR_NUMBER" --repo "$REPO" --json state --jq '.state' 2>/dev/null); then
    echo "CI_UNKNOWN: 无法读取 PR 状态，不能判定已合并" >&2
    exit 12
  fi
  case "$STATE" in
    OPEN|MERGED|CLOSED) ;;
    *) echo "CI_UNKNOWN: PR 状态缺失或未知" >&2; exit 12 ;;
  esac
  if [ "$STATE" = "MERGED" ]; then
    echo "✅ PR #$PR_NUMBER 已合并，退出轮询"
    rm -f "$FIX_COUNT_FILE"
    break
  fi
  if [ "$STATE" = "CLOSED" ]; then
    echo "ℹ️ PR #$PR_NUMBER 已关闭（用户手动），退出轮询"
    break
  fi

  # ── CI 轮询（共享脚本，sleep 30 在脚本内）───────
  POLL_EXIT=0
  MERGE_HEAD=$(bash "$CI_POLL_SCRIPT" "$PR_NUMBER" "$REPO" "$DEV_MODE_FILE") || POLL_EXIT=$?

  if [ "$POLL_EXIT" -eq 10 ]; then
    record_ci_failure
  fi

  if [ "$POLL_EXIT" -eq 11 ]; then
    echo "📦 分支落后 main，需要 rebase"
    exit 11
  fi

  if [ "$POLL_EXIT" -ne 0 ]; then
    echo "CI_UNKNOWN: 无法确认检查通过（exit=${POLL_EXIT}），不进入合并" >&2
    exit "$POLL_EXIT"
  fi

  if [ -n "$MERGE_HEAD" ]; then
    if [[ "$REPO" != perfectuser21/zenithjoy-workspace || ! "$MERGE_HEAD" =~ ^[a-f0-9]{40}$ ]]; then
      echo "CI_UNKNOWN: 合并回执的仓库或提交 SHA 无效" >&2
      exit 12
    fi
    if ! gh pr merge "$PR_NUMBER" --repo "$REPO" --match-head-commit "$MERGE_HEAD" --squash; then
      echo "CI_UNKNOWN: 指定提交的合并未获 GitHub 确认，需重新核验" >&2
      exit 12
    fi
  else
    AUTO_MERGE=$(gh pr view "$PR_NUMBER" --repo "$REPO" --json autoMergeRequest --jq '.autoMergeRequest' 2>/dev/null)
    if [ "$AUTO_MERGE" = "null" ] || [ -z "$AUTO_MERGE" ]; then
      gh pr merge "$PR_NUMBER" --repo "$REPO" --auto --squash 2>/dev/null && echo "✅ auto-merge 已启用"
    fi
  fi

  sleep 30
done
```

---

## Step 3: CI 失败自动修复（退出码 10 时执行）

### 3a. 读取失败日志

```bash
# gh pr checks 的 JSON 字段是 bucket/link，而非 conclusion/databaseId。
# 明确失败检查会让 gh 返回1；保留退出状态并校验JSON，不能吞真实API错误。
CHECKS_EXIT=0
CHECKS=$(gh pr checks "$PR_NUMBER" --repo "$REPO" --json bucket,link) || CHECKS_EXIT=$?
case "$CHECKS_EXIT" in
  0|1) ;;
  *) echo "CI_UNKNOWN: 失败检查读取异常" >&2; exit 12 ;;
esac
if ! RUN_ID=$(printf '%s' "$CHECKS" | python3 -c '
import json, re, sys
try:
    rows = json.load(sys.stdin)
    if not isinstance(rows, list):
        raise ValueError("检查不是数组")
    runs = []
    for row in rows:
        if not isinstance(row, dict):
            raise ValueError("检查格式无效")
        if row.get("bucket") != "fail":
            continue
        link = row.get("link")
        pattern = r"https://github\.com/" + re.escape(sys.argv[1]) + r"/actions/runs/([1-9][0-9]*)(?:/job/[1-9][0-9]*)?/?"
        match = re.fullmatch(pattern, link) if isinstance(link, str) else None
        if not match:
            raise ValueError("失败检查不是本仓 Actions run")
        runs.append(int(match.group(1)))
    if not runs:
        raise ValueError("没有可确认的失败run")
    print(max(runs))
except (ValueError, TypeError):
    sys.exit(12)
' "$REPO"); then
  echo "CI_UNKNOWN: 无法确认失败检查所属的本仓 Actions run" >&2
  exit 12
fi
if ! FAILURE_LOG=$(gh run view "$RUN_ID" --repo "$REPO" --log-failed); then
  echo "CI_UNKNOWN: 无法读取已确认失败run的日志" >&2
  exit 12
fi
printf '%s\n' "$FAILURE_LOG" | tail -200
```

### 3b. 在 worktree 里修复

```bash
cd "$WORKTREE_PATH"
# 分析日志 → 定位根因 → 修改文件
git add -A
git commit -m "fix(ci): <原因简述>

Co-Authored-By: Claude Sonnet 4.6 <noreply@anthropic.com>"
git push origin HEAD
```

推送后用 engine-ship 读回新候选 HEAD 及对应证据，再进入 Step 2 主循环。

若 fix_count ≥ 3：
```
Skill({"skill":"superpowers:systematic-debugging"})
```
然后停止。

---

## Step 4: 分支 BEHIND 处理（退出码 11 时执行）

> 本 Step 所有命令同步执行。推送后须登记 rebase 后的候选 HEAD，再继续验收。

```bash
cd "$WORKTREE_PATH"
git fetch origin main
git rebase origin/main
git push origin HEAD --force-with-lease
echo "rebase+push 完成"
```

push 同步返回后，用 engine-ship 读回 rebase 后的候选 HEAD 及对应证据，再进入 Step 2。

---

## Step 5: 核对 PR 终态与任务验收

从与 engine-ship 同一中心 release 加载本 Skill。用原候选的 `PR_NUMBER`、`REPO`、
`WORKTREE_PATH`、`DEV_MODE_FILE` 和本次实际加载的
`LOADED_SKILL_MD`。helper 核对 GitHub PR 编号、仓库 URL、终态、完整 head 和合并提交，
交叉验证工作树 HEAD、原 Task、执行者及已登记的 `ship_candidate`。Toonflow 普通受管合并还核对
同一原任务、基线、运行和完整 HEAD 的 Brain 验签回执与 GitHub 独立状态。缺少原候选或核对失败返回 12，
保留工作树。无任务关联的监控目标仅汇报 GitHub 终态。

```bash
if ! TERMINAL_HELPER=$(python3 - "$LOADED_SKILL_MD" <<'PYTHON'
from pathlib import Path
import sys

try:
    loaded = Path(sys.argv[1])
    if not loaded.is_absolute():
        raise ValueError()
    skill = loaded.resolve(strict=True)
    helper = skill.parent / 'scripts/record-terminal.py'
    if (skill.name != 'SKILL.md' or skill.parent.name != 'engine-pr-watchdog'
            or not helper.is_file() or helper.resolve(strict=True) != helper):
        raise ValueError()
    print(helper)
except (OSError, ValueError):
    sys.exit(12)
PYTHON
); then
  echo 'CI_UNKNOWN: 本次加载的 watchdog 同 release helper 无法确认' >&2
  exit 12
fi

TERMINAL_ARGS=(
  --loaded-skill "$LOADED_SKILL_MD" --repo "$REPO" --pr "$PR_NUMBER"
  --worktree "$WORKTREE_PATH" --dev-mode "$DEV_MODE_FILE"
  --brain-url "${BRAIN_URL:-http://localhost:5221}"
)
if [ -n "${WATCHDOG_FACTS_FILE:-}" ]; then
  TERMINAL_ARGS+=(--facts-file "$WATCHDOG_FACTS_FILE")
fi
if ! TERMINAL_OUTCOME=$(python3 "$TERMINAL_HELPER" "${TERMINAL_ARGS[@]}"); then
  exit 12
fi
case "$TERMINAL_OUTCOME" in
  MERGED_PENDING)
    echo "PR #${PR_NUMBER} 已合并，仍有待验收项目，保留任务和工作树"
    ;;
  MERGED_COMPLETED|CLOSED_FAILED)
    if [ ! -d "$WORKTREE_PATH/.git" ]; then
      git -C "$WORKTREE_PATH" worktree remove "$WORKTREE_PATH" 2>/dev/null \
        && echo "worktree 已清理" || echo "worktree 清理未完成"
    fi
    echo "PR #${PR_NUMBER} 终态已读回 ($TERMINAL_OUTCOME)"
    ;;
  *)
    echo 'CI_UNKNOWN: 无法确认终态回执' >&2
    exit 12
    ;;
esac
```

- `MERGED_PENDING` 写入并读回 `result.ship_terminal`，保留 GitHub 合并事实及未完成 DoD，
  Task 继续 `in_progress`。停止此 PR 的合并轮询，到待验项目各自的现场取证。跳过 Step 5.5 和 5.6。
- Toonflow 普通受管任务按 Brain 已保存的完整凭证结单。已合并但仍缺 DoD 证据时保留任务。
- 其他任务的后置 DoD 验收完成后，可设置 `WATCHDOG_FACTS_FILE` 为新证据 JSON 的绝对路径并直接再跑 Step 5。
  JSON 沿用 engine-ship 的 `facts`、`evidence`、`dod_evidence` 合同，提交每项后置 DoD 的
  本地验收产物。helper 用新产物和原候选阶段已核验的绑定覆盖全部原 DoD，先追加产物并写入
  `result.coding_pathway_verification`，读回后再单独写终态。候选事实与候选阶段快照保留。
- 编码任务须有 GitHub `MERGED` 与同候选的完整验收凭证，才能写 `completed` 和 `PASS`。
  原 Task 明确为历史兼容的非编码类型时，验真同候选的合并后结单。GitHub `CLOSED` 且未合并时
  写 `failed` 和 `FAIL`。两种终态读回后才清理。
- Workspace 与 Toonflow 受管独立仓仅在合并结单、GitHub 合并树与候选树一致且本地干净时回收精确开发分支，保留验收副本。
- GitHub 回调已先完成同一 Task 时，补记缺失的终态回执，保留已有且匹配的 PASS handoff。

### Step 5.5: 补充 handoff 交接单

Step 5 把终态 handoff 写入 `tasks.result.handoff`。有具体交接内容时保留已读回的 verdict，
填写实际产物、完成项、遗留项和接续说明。任何接续由授权范围决定。每条 `next_steps` 都填明确
`kind`，有头续接用 `resume_headed`，可独立派发用 `dispatch_headless`，待拍板用
`decision`，只留痕用 `note`。无下一步写 `{"kind":"note","title":"完成，无下一步"}`。
交付已要求交接镜像时，沿用 `handoff.js` 的 Markdown 格式。

### Step 5.6: 自杀式 tmux 关窗（全部 PR 都收尾完之后，真正最后一步）

> **背景**：有头派发的 tmux 会话跑完任务（handoff 写好 + Brain task status=completed）后不会自己关掉所在的 tmux 窗口，全靠控制会话手动 `send-keys /exit` + `tmux kill-session` 才能收尾。2026-07-08/09 派发的 T2/T3/T4 三个任务就因为控制会话没盯到底，空转了两天没人关。
>
> 只在**所有关联 Task 都已读回 completed 或 failed**之后执行一次，绝不能在轮询循环中途触发——杀早了会把还没收尾完的会话一起带走。

```bash
if [ -n "$TMUX" ]; then
  SESSION_NAME=$(tmux display-message -p '#S' 2>/dev/null)
  if [ -n "$SESSION_NAME" ]; then
    (sleep 2 && tmux kill-session -t "$SESSION_NAME") >/dev/null 2>&1 &
    disown
    echo "✅ 已安排 2 秒后自杀 tmux 会话: $SESSION_NAME（收尾完成，自动关窗）"
  else
    echo "⚠️ tmux 环境检测到但无法读取会话名，跳过自动关窗（非阻塞）"
  fi
else
  echo "ℹ️ 非 tmux 会话，跳过自动关窗步骤"
fi
```

延迟 2 秒 + 后台 + `disown` 是为了让上面这句 echo 先正常输出完，不被 kill-session 截断；tmux 不存在或读不到会话名一律降级为提示，不阻塞本 skill 的收尾判定。

---

## 防护规则

1. **禁止 ScheduleWakeup**：任何情况下不得调用 ScheduleWakeup，用 bash sleep loop 代替
2. **禁止提前 exit 0**：只有合并/关闭/fix_count≥3 才能退出
3. **Bash timeout 设 600000**：单次轮询最长 10 分钟，超时后立即再发起一次
4. **无 worktree 也能轮询**：找不到 worktree 时跳过修复步骤，仍持续轮询合并状态
5. **发现列表不等于终态**：`gh pr list` 只有成功返回合法 JSON `[]` 才表示无待监控 PR；API 失败、空白或格式异常均为未知 `12`。不得据此宣称已合并、清理、完成任务或关闭会话；指定 PR 必须经 Step 2/5 精确终态验真。

---

## 完成标志

所有关联 Task 的 PR 终态和 handoff 已读回，完成或失败的候选工作树已清理。仍有发布验收项目的 Task 保留进行中和工作树，完成验收后直接回到 Step 5。
