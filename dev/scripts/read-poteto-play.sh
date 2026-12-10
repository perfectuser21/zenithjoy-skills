#!/usr/bin/env bash
set -euo pipefail

revision=2f87c854fe3e2fcda44ca86b46ede35aad3c46b7
root="https://raw.githubusercontent.com/cursor/plugins/$revision/pstack/skills"
slug='^[a-z][a-z0-9-]{0,63}$'
script_path='^([a-z0-9][a-z0-9.-]*/)*[a-z0-9][a-z0-9.-]*$'

invalid() {
    printf '无效的 Poteto %s\n' "${1:-读取参数}" >&2
    exit 2
}

case "${1:-}" in
    --mode)
        [[ $# -eq 1 ]] || invalid
        target=poteto-mode/SKILL.md
        ;;
    --worker)
        [[ $# -eq 1 ]] || invalid
        target=poteto-mode/worker.md
        ;;
    --script)
        [[ $# -eq 2 && "${2:-}" =~ $script_path ]] || invalid
        target="poteto-mode/scripts/$2"
        ;;
    --reference)
        [[ $# -eq 2 && "${2:-}" =~ $slug ]] || invalid
        target="poteto-mode/references/$2.md"
        ;;
    --skill)
        [[ $# -eq 2 && "${2:-}" =~ $slug ]] || invalid
        target="$2/SKILL.md"
        ;;
    *)
        [[ $# -eq 1 && "$1" =~ $slug ]] || invalid PLAY
        target="poteto-mode/playbooks/$1.md"
        ;;
esac

cache="${HOME:-}/.local/share/pstack-upstream-20261108"
object="$revision:pstack/skills/$target"
if [[ -n "${HOME:-}" && -d "$cache/.git" ]]; then
    # Never hydrate a partial clone over the network or follow local replacement refs.
    read_object() {
        GIT_NO_LAZY_FETCH=1 GIT_ALLOW_PROTOCOL=file GIT_NO_REPLACE_OBJECTS=1 \
            git -C "$cache" cat-file "$1" "$object"
    }
    if [[ "$(read_object -t 2>/dev/null)" == blob ]]; then
        read_object blob
        exit 0
    fi
fi

if ! curl --fail --silent --show-error --proto '=https' --connect-timeout 5 --max-time 15 "$root/$target"; then
    printf 'Poteto 固定版本读取失败：%s %s\n' "$revision" "$target" >&2
    exit 3
fi
