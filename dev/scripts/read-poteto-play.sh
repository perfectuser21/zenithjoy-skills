#!/usr/bin/env bash
set -euo pipefail

lock="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd -P)/pstack.lock.json"
revision=$(python3 -I -S - "$lock" <<'PYTHON'
import json, re, sys
with open(sys.argv[1]) as source:
    manifest = json.load(source)
if manifest.get("repository") != "cursor/plugins" or not re.fullmatch("[0-9a-f]{40}", manifest.get("revision", "")):
    sys.exit("Invalid P-Stack lock")
print(manifest["revision"])
PYTHON
)
root="https://raw.githubusercontent.com/cursor/plugins/$revision/pstack/skills"
slug='^[a-z][a-z0-9-]{0,63}$'
script_path='^([a-z0-9][a-z0-9.-]*/)*[a-z0-9][a-z0-9.-]*$'

invalid() {
    printf '无效的 Poteto %s\n' "${1:-读取参数}" >&2
    exit 2
}

case "${1:-}" in
    --revision)
        [[ $# -eq 1 ]] || invalid
        echo "$revision"
        exit 0
        ;;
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
