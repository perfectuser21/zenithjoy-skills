#!/usr/bin/env bash
set -euo pipefail

revision=2f87c854fe3e2fcda44ca86b46ede35aad3c46b7
root="https://raw.githubusercontent.com/cursor/plugins/$revision/pstack/skills/poteto-mode"
play="${1:-}"

if [[ "$play" == --mode ]]; then
    target=SKILL.md
elif [[ "$play" =~ ^[a-z][a-z0-9-]{0,63}$ ]]; then
    target="playbooks/$play.md"
else
    echo '无效的 Poteto PLAY' >&2
    exit 2
fi

if ! curl --fail --silent --show-error --proto '=https' --connect-timeout 5 --max-time 15 "$root/$target"; then
    printf 'Poteto 固定版本读取失败：%s %s\n' "$revision" "$target" >&2
    exit 3
fi
