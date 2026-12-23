#!/usr/bin/env bash
set -euo pipefail
script="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)/worktree-manage.sh"
sandbox=$(mktemp -d)
trap 'rm -rf "$sandbox"' EXIT
export WORKTREE_BASE="$sandbox/trees" CLAUDE_SESSION_ID=test-owner
unset TASK_ID GP_ANCHOR GIT_DIR GIT_WORK_TREE GIT_INDEX_FILE GIT_COMMON_DIR
export GIT_CONFIG_GLOBAL=/dev/null
git init -q -b main "$sandbox/repo"
cd "$sandbox/repo"
git -c user.name=test -c user.email=test@example.org commit -qm init --allow-empty
git remote add origin "$sandbox/repo"

if TASK_ID=invalid bash "$script" init-or-check bad-task; then exit 1; fi
if GP_ANCHOR=$'a\nstep_4_ship: pending' bash "$script" init-or-check bad-anchor; then exit 1; fi
[[ ! -d "$WORKTREE_BASE" ]]

for task in plain bound anchored; do
    if [[ "$task" == bound ]]; then
        export TASK_ID=11111111-1111-4111-8111-111111111111 GP_ANCHOR='  '
    fi
    if [[ "$task" == anchored ]]; then
        export GP_ANCHOR='line/path keep-green'
    fi
    output=$(bash "$script" init-or-check "$task" 2>&1) || { echo "$output"; exit 1; }
    tree="$WORKTREE_BASE/repo/$task"
    branch=$(git -C "$tree" branch --show-current)
    [[ "$branch" == cp-* && "$output" == *"$tree"* ]]
    lock="$tree/.dev-lock.$branch"
    grep -Fxq 'owner_session: test-owner' "$lock"
    grep -q '^session_id: .' "$lock"
    marker="$tree/.dev-mode.$branch"
    grep -Fxq "branch: $branch" "$marker"
    if grep -q '^step_' "$marker"; then exit 1; fi
    if [[ "$task" == anchored ]]; then
        grep -Fxq "gp_anchor: $GP_ANCHOR" "$marker"
    elif grep -q '^gp_anchor:' "$marker"; then exit 1; fi
    if [[ -n "${TASK_ID:-}" ]]; then
        grep -Fxq "task_id: $TASK_ID" "$marker"
    elif grep -q '^task_id:' "$marker"; then exit 1; fi
    cp "$marker" "$sandbox/original"
    if [[ "$output" == *补锚* || "$output" == *branch-protect* ]]; then
        echo "$output"
        exit 1
    fi
    (cd "$tree" && CLAUDE_SESSION_ID=other bash "$script" init-or-check)
    grep -Fxq 'owner_session: test-owner' "$lock"
    cmp "$marker" "$sandbox/original"
done

rm "$lock"
(cd "$tree" && bash "$script" init-or-check)
grep -Fxq 'owner_session: test-owner' "$lock"
cmp "$marker" "$sandbox/original"

git -C "$tree" switch -qc invalid
if output=$(cd "$tree" && bash "$script" init-or-check 2>&1); then
    exit 1
fi
[[ "$output" == *'分支名不符合 cp-'* ]]
