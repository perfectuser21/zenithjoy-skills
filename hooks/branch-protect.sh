#!/usr/bin/env bash
set -euo pipefail

# ===== jq 检查 =====
if ! command -v jq &>/dev/null; then
    echo "" >&2
    echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━" >&2
    echo "  [ERROR] jq 未安装，分支保护无法工作" >&2
    echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━" >&2
    echo "" >&2
    echo "请安装 jq:" >&2
    echo "  Ubuntu/Debian: sudo apt install jq" >&2
    echo "  macOS: brew install jq" >&2
    echo "" >&2
    exit 2
fi

# ===== JSON 输入处理 =====
INPUT=$(cat)

# JSON 预验证，防止格式错误或注入
if ! echo "$INPUT" | jq empty >/dev/null 2>&1; then
    echo "[ERROR] 无效的 JSON 输入" >&2
    exit 2
fi

# 提取 tool_name（安全提取）
TOOL_NAME=$(echo "$INPUT" | jq -r '.tool_name // .operation // ""' 2>/dev/null || echo "")

# 只检查 Write/Edit 操作
if [[ "$TOOL_NAME" != "Write" && "$TOOL_NAME" != "Edit" ]]; then
    exit 0
fi

# 提取 file_path（安全提取）
FILE_PATH=$(echo "$INPUT" | jq -r '.tool_input.file_path // .file_path // ""' 2>/dev/null || echo "")

if [[ -z "$FILE_PATH" ]]; then
    exit 0
fi

# ===== 全局配置目录保护 =====
# v18: hooks 全部保护，skills 只保护 Engine 相关的 (dev, qa, audit, semver)
HOME_DIR="${HOME:-/home/$(whoami)}"
REAL_FILE_PATH="$FILE_PATH"

# 检查路径是否包含危险模式
if [[ "$FILE_PATH" == *".."* ]]; then
    echo "[ERROR] 路径包含 '..' 不允许" >&2
    exit 2
fi

# L2 修复: realpath 兼容性处理（macOS 可能没有 -s 选项）
if command -v realpath &>/dev/null; then
    # 尝试 -s 选项，失败则回退到不带选项
    REAL_FILE_PATH=$(realpath -s "$FILE_PATH" 2>/dev/null) || \
    REAL_FILE_PATH=$(realpath "$FILE_PATH" 2>/dev/null) || \
    REAL_FILE_PATH="$FILE_PATH"
fi

# hooks 目录：全部保护
if [[ "$REAL_FILE_PATH" == "$HOME_DIR/.claude/hooks/"* ]] || \
   [[ "$FILE_PATH" == "$HOME_DIR/.claude/hooks/"* ]]; then
    echo "" >&2
    echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━" >&2
    echo "  [ERROR] 禁止直接修改全局 hooks 目录" >&2
    echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━" >&2
    echo "" >&2
    echo "文件: $FILE_PATH" >&2
    echo "" >&2
    exit 2
fi

is_protected_engine_skill() {
    local path="$1"
    # 锚点匹配：.claude/skills/(dev|qa|audit|semver) 后面必须是 / 或结尾
    echo "$path" | grep -Eq "/.claude/skills/(dev|qa|audit|semver)(/|$)"
}

if is_protected_engine_skill "$REAL_FILE_PATH" || is_protected_engine_skill "$FILE_PATH"; then
    echo "" >&2
    echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━" >&2
    echo "  [ERROR] 禁止直接修改 Engine 核心 skills" >&2
    echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━" >&2
    echo "" >&2
    echo "文件: $FILE_PATH" >&2
    echo "受保护的 skills: dev, qa, audit, semver" >&2
    echo "" >&2
    exit 2
fi
# 其他 skills (如 script-manager, credentials 等) 不受保护，可从任何 repo 部署
# v18: 非 Engine 的全局 skills 直接放行
if [[ "$REAL_FILE_PATH" == "$HOME_DIR/.claude/skills/"* ]] || \
   [[ "$FILE_PATH" == "$HOME_DIR/.claude/skills/"* ]]; then
    # 已经检查过 Engine skills 并阻止了，到这里说明是非 Engine skill，放行
    exit 0
fi

# ===== 判断是否需要保护 =====
NEEDS_PROTECTION=false

# 1. 重要目录
if [[ "$FILE_PATH" == *"/skills/"* ]] || \
   [[ "$FILE_PATH" == *"/hooks/"* ]] || \
   [[ "$FILE_PATH" == *"/.github/"* ]]; then
    NEEDS_PROTECTION=true
fi

# 2. 代码文件
EXT="${FILE_PATH##*.}"
case "$EXT" in
    ts|tsx|js|jsx|py|go|rs|java|c|cpp|h|hpp|rb|php|swift|kt|sh)
        NEEDS_PROTECTION=true
        ;;
esac

if [[ "$NEEDS_PROTECTION" == "false" ]]; then
    exit 0
fi

# ===== 以下是需要保护的文件 =====

# 从文件路径找到所属的 git 仓库
FILE_DIR=$(dirname "$FILE_PATH")
if [[ ! -d "$FILE_DIR" ]]; then
    FILE_DIR=$(dirname "$FILE_DIR")
fi

# 切换到文件所在目录，获取该仓库的信息
if ! cd "$FILE_DIR" 2>/dev/null; then
    echo "[ERROR] 无法进入目录: $FILE_DIR" >&2
    exit 2
fi

PROJECT_ROOT=$(git rev-parse --show-toplevel 2>/dev/null || echo "")
if [[ -z "$PROJECT_ROOT" ]]; then
    # L1 修复: 不在 git 仓库中必须阻止，防止绕过保护
    echo "[ERROR] 不在 git 仓库中，无法验证分支" >&2
    exit 2
fi

CURRENT_BRANCH=$(git rev-parse --abbrev-ref HEAD 2>/dev/null || echo "")
if [[ -z "$CURRENT_BRANCH" ]]; then
    # L1 修复: 无法获取分支必须阻止，防止绕过保护
    echo "[ERROR] 无法获取当前分支名" >&2
    exit 2
fi

if [[ ! "$CURRENT_BRANCH" =~ ^cp-[0-9]{8}-[a-z0-9][a-z0-9_-]*$ ]]; then
    echo "[ERROR] 请使用原任务的 cp-* 分支，当前分支是 $CURRENT_BRANCH" >&2
    exit 2
fi
GIT_DIR_PATH=$(git rev-parse --absolute-git-dir)
if [[ ! -f "$GIT_DIR_PATH/gitdir" ]]; then
    echo "[ERROR] 请使用原任务的独立工作树" >&2
    exit 2
fi
