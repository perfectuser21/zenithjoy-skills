#!/usr/bin/env bash
set -euo pipefail
script="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)/worktree-manage.sh"
sandbox=$(mktemp -d)
trap 'rm -rf "$sandbox"' EXIT
export WORKTREE_BASE="$sandbox/trees" CLAUDE_SESSION_ID=test-owner
unset GP_ANCHOR GIT_DIR GIT_WORK_TREE GIT_INDEX_FILE GIT_COMMON_DIR
export GIT_CONFIG_GLOBAL=/dev/null
git init -q -b main "$sandbox/repo"
cd "$sandbox/repo"
git -c user.name=test -c user.email=test@example.org commit -qm init --allow-empty
git remote add origin "$sandbox/repo"

for task in plain anchored; do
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
    grep -Fxq "gp_anchor: ${GP_ANCHOR:-}" "$tree/.dev-mode.$branch"
    if [[ "$output" == *补锚* || "$output" == *branch-protect* ]]; then
        echo "$output"
        exit 1
    fi
    (cd "$tree" && CLAUDE_SESSION_ID=other bash "$script" init-or-check)
    grep -Fxq 'owner_session: test-owner' "$lock"
done

rm "$lock"
(cd "$tree" && bash "$script" init-or-check)
grep -Fxq 'owner_session: test-owner' "$lock"

git -C "$tree" switch -qc invalid
if output=$(cd "$tree" && bash "$script" init-or-check 2>&1); then
    exit 1
fi
[[ "$output" == *'分支名不符合 cp-'* ]]
