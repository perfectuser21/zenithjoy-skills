#!/bin/bash
set -u
HOOK="$(cd "$(dirname "$0")/.." && pwd)/post-pr-create.sh"
FAILS=0
REAL_GIT=$(command -v git 2>/dev/null)

# run_case <name> <gh_branch> <gh_view_exit> <expect_exit> <expect_merge> [git_branch] [git_exit] [repo] [stderr_pattern] [harness_node]
run_case() {
  local name="$1" stub_branch="$2" view_exit="$3" expect_exit="$4" expect_merge="$5"
  local git_branch="${6:-}" git_exit="${7:-0}"
  local repo="${8:-perfectuser21/zenithjoy-skills}" stderr_pattern="${9:-}" harness_node="${10:-}"
  local tmp; tmp=$(mktemp -d)
  cat > "$tmp/gh" <<STUB
#!/bin/bash
echo "\$@" >> "$tmp/calls.log"
if [ "\$1" = "pr" ] && [ "\$2" = "view" ]; then
  if [ "$view_exit" != "0" ]; then exit $view_exit; fi
  echo "$stub_branch"
fi
exit 0
STUB
  chmod +x "$tmp/gh"
  cat > "$tmp/git" <<GITSTUB
#!/bin/bash
if [[ "\$*" == *"branch --show-current" ]]; then
  if [ $git_exit -ne 0 ]; then exit $git_exit; fi
  echo "$git_branch"
  exit 0
fi
$REAL_GIT "\$@"
GITSTUB
  chmod +x "$tmp/git"
  local input
  input=$(jq -cn --arg repo "$repo" '{tool_input:{command:"gh pr create --title x"},tool_response:{stdout:("https://github.com/" + $repo + "/pull/999")}}')
  PATH="$tmp:$PATH" HARNESS_NODE="$harness_node" bash "$HOOK" <<< "$input" >/dev/null 2>"$tmp/stderr.log"
  local rc=$?
  local merged=no
  grep -q "pr merge" "$tmp/calls.log" 2>/dev/null && merged=yes
  if [ "$rc" -eq "$expect_exit" ] && [ "$merged" = "$expect_merge" ] &&
    { [ -z "$stderr_pattern" ] || tr '\n' ' ' < "$tmp/stderr.log" | grep -qE "$stderr_pattern"; }; then
    echo "OK $name (exit=$rc merge=$merged)"
  else
    echo "FAIL $name: 期望 exit=$expect_exit merge=$expect_merge, 实际 exit=$rc merge=$merged"
    cat "$tmp/stderr.log"
    FAILS=$((FAILS+1))
  fi
  rm -rf "$tmp"
}

# 正常路径：gh 成功
run_case "rewrite/* 跳过 auto-merge（停人工 review）" "rewrite/harness-controller-v2" 0 0 no
run_case "cp-* 守卫不变（auto-merge + exit 2）" "cp-07110000-foo" 0 2 yes

# gh 失败场景（regression，skills#129 残留修复）：
# gh 偶发失败 + git 兜底 rewrite/* → 必须跳过，不得 fail-open
run_case "gh失败+git兜底rewrite/*→跳过auto-merge" "" 1 0 no "rewrite/harness-v3" 0
# gh 失败 + git 兜底普通分支 → 信息充足，正常 auto-merge
run_case "gh失败+git兜底cp-*→正常auto-merge" "" 1 2 yes "cp-07120000-foo" 0
# gh 失败 + git 也失败 → fail-closed：保守跳过，不能静默放行
run_case "gh失败+git也失败→fail-closed跳过" "" 1 0 no "" 1

WORKSPACE=perfectuser21/zenithjoy-workspace
run_case "Workspace 受管分支登记候选后由原负责人核对独立验证" "cp-workspace-fix" 0 2 no "" 0 "$WORKSPACE" 'ensure-coding-skills-source\.sh.*\.skills-source\.json.*CODING_SKILLS_SOURCE_DIR.*\.claude/skills/engine-ship/SKILL\.md.*\.claude/skills/engine-pr-watchdog/SKILL\.md.*DEV_MODE_FILE.*POTETO_WORKSPACE_MANAGED=1.*独立验证.*完整 HEAD'
run_case "Workspace 远端分支读取失败时保留合并门" "" 1 2 no "feature/unrelated" 0 "$WORKSPACE" '核对.*分支'
run_case "Workspace 非受管开发保留原路径" "feature/unmanaged" 0 2 yes "" 0 "$WORKSPACE"
run_case "Workspace 人工重写不进入候选交接" "rewrite/workspace" 0 0 no "" 0 "$WORKSPACE"
run_case "Workspace Harness 保留独立执行入口" "cp-harness" 0 0 no "" 0 "$WORKSPACE" 'Brain harness' generator

TOONFLOW=perfectuser21/zenithjoy-toonflow
run_case "Toonflow 开发分支交给原任务守卫" "cp-toonflow-fix" 0 2 no "" 0 "$TOONFLOW" 'ensureCodingSkillsSource.*engine-ship.*engine-pr-watchdog'
run_case "Toonflow 远端分支未知时保留合并门" "" 1 2 no "feature/unrelated" 0 "$TOONFLOW" '核对.*分支'
run_case "Toonflow 非开发分支保留原路径" "feature/unmanaged" 0 2 yes "" 0 "$TOONFLOW"
run_case "Toonflow 人工重写仍停审" "rewrite/toonflow" 0 0 no "" 0 "$TOONFLOW"


run_pstack_case() (
  local kind="$1" expected="$2"
  local tmp
  tmp=$(mktemp -d)
  trap 'rm -rf "$tmp"' EXIT
  local main="$tmp/main repo" worktree="$tmp/development worktree"
  local branch=cp-pstack-selected repo=perfectuser21/cecelia
  case "$kind" in
    workspace) repo=perfectuser21/zenithjoy-workspace ;;
    toonflow) repo=perfectuser21/zenithjoy-toonflow ;;
  esac
  local task=15931ded-fb89-4954-a841-699503755420 actor=headed:fixture
  "$REAL_GIT" init -q -b main "$main"
  "$REAL_GIT" -C "$main" -c user.name=Fixture -c user.email=fixture@example.com -c core.hooksPath=/dev/null \
    -c commit.gpgsign=false commit --allow-empty -qm fixture
  local origin="$repo"
  [[ "$kind" != wrong-origin ]] || origin=other/cecelia
  "$REAL_GIT" -C "$main" remote add origin "https://github.com/$origin.git"
  "$REAL_GIT" -C "$main" -c core.hooksPath=/dev/null worktree add -q -b "$branch" "$worktree"
  printf 'branch: %s
task_id: %s
' "$branch" "$task" > "$worktree/.dev-mode.$branch"
  case "$kind" in
    duplicate-markers) cp "$worktree/.dev-mode.$branch" "$worktree/.dev-mode" ;;
    duplicate) printf 'task_id: %s
' "$task" >> "$worktree/.dev-mode.$branch" ;;
    no-marker) rm "$worktree/.dev-mode.$branch" ;;
    remote-error) touch "$tmp/remote-error" ;;
  esac
  jq -cn --arg task "$task" --arg repo "$repo" --arg short "${repo##*/}" --arg branch "$branch" --arg actor "$actor" --arg kind "$kind" '
    {id:$task,status:"in_progress",claimed_by:$actor,payload:{repo:$short,base_repo:$repo,branch:$branch},
     result:{coding_pathway_selection:{playbook:"bug-fix",source_revision:("a"*40),intent:"fix",
                                     acceptance:["check"],actor:$actor}}}
    | if $kind=="wrong-task" then .id="another-task"
      elif $kind=="wrong-branch" then .payload.branch="cp-unrelated"
      elif $kind=="wrong-repo" then .payload.base_repo="other/cecelia"
      elif $kind=="wrong-actor" then .result.coding_pathway_selection.actor="wrong:owner"
      elif $kind=="no-selection" then .result={}
      elif $kind=="legacy-fields" then .result.coding_pathway_selection |=
        (.executor={actor:.actor} | del(.actor))
      elif $kind=="original-executor" then .result.coding_pathway_selection |=
        (.original_executor=.actor | del(.actor))
      else . end' > "$tmp/task.json"
  cat > "$tmp/gh" <<'STUB'
#!/bin/bash
echo "$*" >> "$FIXTURE/calls.log"
if [ "$1 $2" = 'pr view' ]; then
  if [ -f "$FIXTURE/remote-error" ]; then exit 1; fi
  printf '%s
' "$FIXTURE_BRANCH"
fi
STUB
  cat > "$tmp/curl" <<'STUB'
#!/bin/bash
echo "$*" >> "$FIXTURE/calls.log"
[ "$FIXTURE_KIND" != unavailable ] || exit 22
[ "${!#}" = "http://localhost:5221/api/brain/tasks/$FIXTURE_TASK" ] || exit 90
cat "$FIXTURE/task.json"
STUB
  chmod +x "$tmp/gh" "$tmp/curl"
  local input
  input=$(jq -cn --arg pwd "$main" --arg repo "$repo"     '{cwd:$pwd,tool_input:{command:"git push && gh pr create"},tool_response:{stdout:("https://github.com/" + $repo + "/pull/47")}}')
  case "$kind" in
    remote-error) input=$(jq -c --arg cwd "$worktree" '.cwd=$cwd' <<< "$input") ;;
    outside-git) input=$(jq -c --arg cwd "$tmp" '.cwd=$cwd' <<< "$input") ;;
  esac
  PATH="$tmp:$PATH" FIXTURE="$tmp" FIXTURE_KIND="$kind" FIXTURE_BRANCH="$branch" FIXTURE_TASK="$task" HARNESS_NODE=     bash "$HOOK" <<< "$input" > /dev/null 2> "$tmp/stderr.log"
  local rc=$?
  case "$expected" in
    ship) [ "$rc" -eq 2 ] && ! grep -q 'pr merge' "$tmp/calls.log" &&
      grep -q "$task" "$tmp/stderr.log" && grep -q 'engine-ship' "$tmp/stderr.log" ;;
    workspace) [ "$rc" -eq 2 ] && ! grep -q 'pr merge' "$tmp/calls.log" &&
      grep -q "$task" "$tmp/stderr.log" && grep -q 'POTETO_WORKSPACE_MANAGED=1' "$tmp/stderr.log" ;;
    toonflow) [ "$rc" -eq 2 ] && ! grep -q 'pr merge' "$tmp/calls.log" &&
      grep -q "$task" "$tmp/stderr.log" && grep -q '原生 CI 和合并终态' "$tmp/stderr.log" ;;
    hold) [ "$rc" -eq 2 ] && ! grep -q 'pr merge' "$tmp/calls.log" &&
      grep -q '原任务' "$tmp/stderr.log" ;;
    legacy) [ "$rc" -eq 2 ] && grep -q 'pr merge' "$tmp/calls.log" ;;
  esac
  local result=$?
  if [ "$result" -eq 0 ]; then
    printf 'OK %s 的原任务交接
' "$kind"
  else
    printf 'FAIL %s 的原任务交接
' "$kind"
    cat "$tmp/calls.log" "$tmp/stderr.log"
  fi
  exit "$result"
)

for scenario in selected legacy-fields original-executor workspace:workspace toonflow:toonflow \
    remote-error:hold wrong-task:hold wrong-branch:hold wrong-repo:hold wrong-origin:hold \
    wrong-actor:hold duplicate:hold duplicate-markers:hold unavailable:hold no-selection:hold no-marker:legacy outside-git:legacy; do
  expected=ship
  [[ "$scenario" != *:* ]] || expected=${scenario#*:}
  run_pstack_case "${scenario%%:*}" "$expected" || FAILS=$((FAILS+1))
done

if [ "$FAILS" -gt 0 ]; then exit 1; fi
echo "all cases passed"
