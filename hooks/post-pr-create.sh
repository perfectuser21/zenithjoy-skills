#!/bin/bash
# post-pr-create.sh — PostToolUse hook
# Source: ~/perfect21/zenithjoy-skills/hooks/post-pr-create.sh

INPUT=$(cat)
HOOK_CWD=$(printf '%s' "$INPUT" | jq -r '.cwd // empty' 2>/dev/null)
HOOK_CWD="${HOOK_CWD:-$PWD}"
COMMAND=$(echo "$INPUT" | jq -r '.tool_input.command // ""' 2>/dev/null)

if ! echo "$COMMAND" | grep -qE 'gh pr create'; then
  exit 0
fi

STDOUT=$(echo "$INPUT" | jq -r '.tool_response.stdout // ""' 2>/dev/null)
PR_URL=$(echo "$STDOUT" | grep -oE 'https://github\.com/[^/]+/[^/]+/pull/[0-9]+' | head -1)
PR_NUMBER=$(echo "$PR_URL" | grep -oE '[0-9]+$')
REPO=$(echo "$PR_URL" | grep -oE 'github\.com/[^/]+/[^/]+' | sed 's|github.com/||')

if [ -z "$PR_NUMBER" ]; then
  exit 0
fi

# Harness 容器（generator/evaluator/planner）不启用 auto-merge
# Brain 的 evaluator pre-merge gate 负责验证后才 merge（HARNESS_NODE 由 harness-task.graph.js 注入）
if [[ -n "${HARNESS_NODE:-}" ]]; then
  echo "[post-pr-create] HARNESS_NODE=${HARNESS_NODE}: 跳过 auto-merge，evaluator PASS 后 Brain 执行 merge" >&2
  echo "PR #${PR_NUMBER} (${REPO}) 已创建，等待 Brain harness 处理。" >&2
  exit 0
fi

# rewrite/* 重写 PR 停人工 review（decision e6c57e2f，skills#127 教训）：
# 不启用 auto-merge、不强制 watchdog，等主理人批准。
# skills#129 残留修：gh 偶发失败时以 git branch --show-current 作兜底：
#   - gh 成功 → 用 gh 结果判断分支
#   - gh 失败 + git 成功 → 以本地分支名作兜底继续判断
#   - gh 失败 + git 也失败 → fail-closed：保守跳过 auto-merge，不因网络抖动静默放行
REMOTE_HEAD_VERIFIED=true
if ! HEAD_BRANCH=$(gh pr view "$PR_NUMBER" --repo "$REPO" --json headRefName -q .headRefName 2>/dev/null) || [[ -z "$HEAD_BRANCH" ]]; then
  if [[ "$REPO" == perfectuser21/zenithjoy-workspace ]]; then
    printf '%s %s\n' \
      "PR #${PR_NUMBER} (${REPO}) 已创建。请使用 gh pr view 核对远端分支。" \
      "cp-* 分支由 engine-ship 登记原任务候选后交给同一 Workspace 固定版本的 engine-pr-watchdog。" >&2
    exit 2
  fi
  if [[ "$REPO" == perfectuser21/zenithjoy-toonflow ]]; then
    echo "PR #${PR_NUMBER} (${REPO}) 已创建。请使用 gh pr view 核对远端分支后继续交接。" >&2
    exit 2
  fi
  REMOTE_HEAD_VERIFIED=false
  LOCAL_BRANCH=$(git -C "$HOOK_CWD" branch --show-current 2>/dev/null)
  if [[ -z "$LOCAL_BRANCH" ]]; then
    echo "[post-pr-create] gh pr view 失败且 git branch 失败，fail-closed: 跳过 auto-merge。" >&2
    exit 0
  fi
  echo "[post-pr-create] gh pr view 失败，使用本地分支 ${LOCAL_BRANCH} 作兜底。" >&2
  HEAD_BRANCH="$LOCAL_BRANCH"
fi
if [[ "$HEAD_BRANCH" == rewrite/* ]]; then
  echo "[post-pr-create] rewrite/* 分支（${HEAD_BRANCH}）：跳过 auto-merge，重写 PR 停人工 review，等主理人批准。" >&2
  exit 0
fi

# 交付判断只认 Git 工作树标记绑定的原 Brain 任务。无标记时保留旧入口。
read_pstack_owner() {
  local origin listing path line matched marker task_json
  if ! listing=$(git -C "$HOOK_CWD" worktree list --porcelain 2>/dev/null); then
    [[ -e "$HOOK_CWD/.dev-mode.$HEAD_BRANCH" || -e "$HOOK_CWD/.dev-mode" ]] && return 2
    return 1
  fi
  path=
  matched=
  while IFS= read -r line; do
    case "$line" in
      'worktree '*) path=${line#worktree } ;;
      "branch refs/heads/$HEAD_BRANCH")
        [[ -n "$path" && -z "$matched" ]] || return 2
        matched=$path
        ;;
    esac
  done <<< "$listing"
  [[ -n "$matched" ]] || return 1
  marker="$matched/.dev-mode.$HEAD_BRANCH"
  if [[ -e "$marker" || -L "$marker" ]]; then
    [[ ! -e "$matched/.dev-mode" && ! -L "$matched/.dev-mode" ]] || return 2
  else
    marker="$matched/.dev-mode"
    [[ -e "$marker" || -L "$marker" ]] || return 1
  fi
  origin=$(git -C "$HOOK_CWD" remote get-url origin 2>/dev/null) || return 2
  case "$origin" in
    "https://github.com/$REPO"|"https://github.com/$REPO.git"|\
    "git@github.com:$REPO"|"git@github.com:$REPO.git"|\
    "ssh://git@github.com/$REPO"|"ssh://git@github.com/$REPO.git") ;;
    *) return 2 ;;
  esac
  [[ "$REMOTE_HEAD_VERIFIED" == true && -f "$marker" && ! -L "$marker" ]] || return 2
  PSTACK_TASK_ID=$(awk '$1 == "task_id:" { if (NF != 2) exit 1; print $2 }' "$marker") || return 2
  [[ "$PSTACK_TASK_ID" =~ ^[a-f0-9]{8}(-[a-f0-9]{4}){3}-[a-f0-9]{12}$ ]] || return 2
  task_json=$(curl -fsS --max-time 4 "http://localhost:5221/api/brain/tasks/$PSTACK_TASK_ID" 2>/dev/null) || return 2
  jq -e --arg task "$PSTACK_TASK_ID" --arg repo "$REPO" --arg short "${REPO##*/}" --arg branch "$HEAD_BRANCH" '
    .claimed_by as $actor | .result.coding_pathway_selection as $choice
    | .id == $task and .status == "in_progress" and .payload.branch == $branch
    and (.payload.repo == $repo or .payload.repo == $short)
    and (.payload.base_repo == null or .payload.base_repo == $repo or .payload.base_repo == $short
         or .payload.base_repo == ("https://github.com/" + $repo))
    and ($actor | type == "string" and length > 0)
    and ($choice | type == "object")
    and ([$choice.actor, $choice.executor.actor, $choice.original_executor] | map(select(. != null)) | unique == [$actor])
    and (($choice.playbook // $choice.play) | type == "string" and length > 0)
    and (($choice.source_revision // $choice.upstream_sha) | type == "string" and test("^[a-f0-9]{40}$"))
    and (($choice.acceptance // $choice.DoD // $choice.dod) | type == "array" and length > 0)
  ' <<< "$task_json" >/dev/null 2>&1 || return 2
  PSTACK_WORKTREE=$matched
}

PSTACK_WORKTREE=
pstack_status=0
read_pstack_owner || pstack_status=$?
case "$pstack_status" in
  0)
    printf '%s\n' \
      "PR #${PR_NUMBER} (${REPO}) 已创建，属于 P-Stack 原任务 ${PSTACK_TASK_ID}。" \
      "在原工作树 ${PSTACK_WORKTREE} 继续已登记的交付流程。" >&2
    case "$REPO" in
      perfectuser21/zenithjoy-workspace|perfectuser21/zenithjoy-toonflow) ;;
      *)
        printf '%s\n' \
          '使用 /dev 已固定的同一中央版本的 engine-ship 核对并登记完整 HEAD。' \
          '读回候选后由原负责人按 Babysit 和 Shipping 核对原生 CI 和独立验证。' >&2
        exit 2
        ;;
    esac
    ;;
  2)
    echo "PR #${PR_NUMBER} (${REPO}) 已创建。原任务、冻结选择或远端分支无法核实，恢复原任务交付前保留合并门。" >&2
    exit 2
    ;;
esac

if [[ "$REPO" == perfectuser21/zenithjoy-workspace && ( "$HEAD_BRANCH" == cp-* || -n "$PSTACK_WORKTREE" ) ]]; then
  printf '%s\n' \
    "PR #${PR_NUMBER} (${REPO}) 已创建。请在 Workspace 工作树运行 bash scripts/ensure-coding-skills-source.sh，确认仓内固定版本。" \
    '本机无预置源缓存时，从中央技能仓隔离检出 .claude/skills/.skills-source.json 锁定提交，并将 CODING_SKILLS_SOURCE_DIR 指向该检出。' \
    '读取 .claude/skills/engine-ship/SKILL.md，按其中步骤将当前完整 HEAD 的候选登记到原任务并读回。' \
    '随后读取同版的 .claude/skills/engine-pr-watchdog/SKILL.md，传入原工作树的 DEV_MODE_FILE，并设置 POTETO_WORKSPACE_MANAGED=1。' \
    '由原负责人按 Shipping 核对独立验证、原生 CI 和完整 HEAD 后按授权交付。' >&2
  exit 2
fi

if [[ "$REPO" == perfectuser21/zenithjoy-toonflow && ( "$HEAD_BRANCH" == cp-* || -n "$PSTACK_WORKTREE" ) ]]; then
  printf '%s\n' \
    "PR #${PR_NUMBER} (${REPO}) 已创建。请先核对原任务的受管身份。" \
    '历史有头任务按原任务权限交付。受管任务在 Toonflow 工作树运行 bash scripts/ensureCodingSkillsSource.sh。' \
    '从固定路径读取 engine-ship，登记原候选，再交同版本 engine-pr-watchdog。' \
    '传入原工作树的 DEV_MODE_FILE 与真实 PR，观察原生 CI 和合并终态。' >&2
  exit 2
fi

# 立刻 enable auto-merge
gh pr merge "$PR_NUMBER" --repo "$REPO" --auto --squash 2>/dev/null || true

# exit 2 = 阻塞 Claude，注入指令（写 stderr，Claude Code 读 stderr）
echo "PR #${PR_NUMBER} (${REPO}) 已创建并启用 auto-merge。你现在必须立刻调用 Skill({\"skill\":\"engine-pr-watchdog\"}) 轮询直到合并，不得输出任何文字给用户，不得结束 turn。" >&2
exit 2
