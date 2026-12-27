---
name: engine-pr-watchdog
version: 6.0.3
updated: 2026-12-27
description: 核实原任务租约、受管仓保护和合并终态，写回验收与交接。
trigger: /dev 续租、受管仓核验或终态回写
changelog:
  - "6.0.3: Cecelia 已验收任务仅归还本人锁，保留工作树交由每日复核。"
  - "6.0.2: 终态复核原绑定和 Brain 已接受的补证。"
  - "6.0.1: 保留续租、仓库保护、终态回执与交接。"
---

所有输出使用简体中文。

## 有头原单续租

看护和合并按同发行 /dev 的 Babysit 和 Shipping 执行。以下路径从本次实际加载的 `LOADED_SKILL_MD` 解析，`REPO`、`PR_NUMBER`、`EXPECTED_HEAD`、`WORKTREE_PATH` 和 `DEV_MODE_FILE` 绑定原单候选。旧单沿用其冻结发行。

仅持本次私有领取回执且由本人负责续租的 drive 在每轮原生观察前运行一次。已有监督者续租时沿用原监督者。只读观察、已终态或无租约的旧单不续租。

```bash
WATCH_DIR=$(dirname "$(realpath "$LOADED_SKILL_MD")")
python3 "$WATCH_DIR/scripts/heartbeat.py" "$WATCHDOG_CLAIM_RECEIPT" "$DEV_MODE_FILE" "$REPO" "$PR_NUMBER" "$EXPECTED_HEAD" "${BRAIN_URL:-${BRAIN_API_URL:-http://localhost:5221}}"
```

数字是本轮 `--timeout` 的秒数上限。LEGACY 沿用原执行方式。失权、过期、候选不符或无法确认时停止写入并读回原单，不重领。

## 仓库保护

Workspace 受管候选在请求合并前用下列命令的 `--observe-workspace` 核对原运行、分支和复验基线。登记仓按原保护规则，无原生检查用 `--observe-registered-empty`，Checks 受限用 `--observe-registered-actions` 核对同候选的保护规则和实际作业。无检查需 READY，受限需 `_registered_actions_verified` 为真。缺少证据时保留原单。Toonflow 受管任务由产品入口合并，以下命令只核对原候选与专属回归。每次只选对应参数，结果交回原负责人。

```bash
WATCH_DIR=$(dirname "$(realpath "$LOADED_SKILL_MD")")
python3 "$WATCH_DIR/scripts/record-terminal.py" --loaded-skill "$LOADED_SKILL_MD" \
  --repo "$REPO" --pr "$PR_NUMBER" --worktree "$WORKTREE_PATH" --dev-mode "$DEV_MODE_FILE" \
  --expected-head "$EXPECTED_HEAD" --brain-url "${BRAIN_URL:-${BRAIN_API_URL:-http://localhost:5221}}" --observe-toonflow
```

## Step 5: 核对 PR 终态与任务验收

先按 Shipping 核对 PR 的实际目标分支。合并时读回合并提交已进入该分支，并核对约定的业务交付结果。无法确认时保留原单和工作树。

历史报告未填 `base_sha` 时沿用原规则。冻结后只读 Brain 已接受的 `ship_candidate.dod_report_link` 单对象或 `dod_report_links` 数组，两者互斥。逐项核对原判据及摘要、报告摘要、验证者、HEAD 和基线。每项最多补证一次，已直接绑定的报告不能再作补证。禁止客户端生成补证或改写原绑定。

使用与 `engine-ship` 同发行的本技能。脚本核对 PR、合并提交、工作树 HEAD、原单执行者与 `ship_candidate`。无关联任务只汇报 GitHub 终态。返回 12 时保留现场并读回。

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
  --brain-url "${BRAIN_URL:-${BRAIN_API_URL:-http://localhost:5221}}"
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
    if ! CLEANUP_REPO=$(printf '%s' "$REPO" | tr '[:upper:]' '[:lower:]'); then
      echo "仓库身份未确认，保留工作树"
    elif [ "$CLEANUP_REPO" = perfectuser21/cecelia ]; then
      if [ "$TERMINAL_OUTCOME" = MERGED_COMPLETED ] && cd "$HOME"; then
        if ! python3 -I - "$WORKTREE_PATH" "$DEV_MODE_FILE" "${EXPECTED_HEAD:-}" <<'PYTHON'
import os
from pathlib import Path
import re
import subprocess
import sys

root, mode, expected = sys.argv[1:]
tree = Path(root)
entry = 'scripts/dev/worktree/worktree-manage.sh'
path = tree / entry

def git(*args):
    return subprocess.check_output(['git', '-C', root, *args], text=True).strip()

try:
    task = os.environ.get('CECELIA_TASK_ID')
    if (not task or os.environ.get('CECELIA_REPO') != 'cecelia'
            or not all(os.environ.get(key) for key in ('CODEX_THREAD_ID', 'CECELIA_ROUTING_RECEIPT_ID',
                                                        'CECELIA_BASE_SHA', 'WATCHDOG_CLAIM_RECEIPT'))
            or tree.resolve(strict=True) != tree or tree.parent != Path.home() / 'worktrees/cecelia'
            or not tree.name.startswith('cp-') or not (tree / '.git').is_file()
            or Path(mode).resolve(strict=True).parent != tree or Path(mode).is_symlink()
            or re.findall(r'^task_id:[ \t]*(\S+)[ \t]*$', Path(mode).read_text(), re.M) != [task]
            or not re.fullmatch(r'[a-f0-9]{40}', expected) or git('rev-parse', 'HEAD') != expected
            or git('branch', '--show-current') != tree.name
            or not re.fullmatch(r'(https://github\.com/|git@github\.com:)perfectuser21/cecelia(\.git)?',
                                git('remote', 'get-url', 'origin'), re.I)
            or path.resolve(strict=True) != path or not path.is_file()
            or git('rev-parse', expected + ':' + entry) != git('hash-object', '--no-filters', entry)
            or git('status', '--porcelain', '--untracked-files=all')):
        sys.exit(1)
    os.execv('/bin/bash', ['bash', str(path), 'return-owner'])
except (OSError, RuntimeError, UnicodeError, subprocess.SubprocessError):
    sys.exit(1)
PYTHON
        then
          echo "无法确认本人归还结果，保留 Cecelia 工作树"
        fi
      else
        echo "未执行本人归还，保留 Cecelia 工作树"
      fi
    elif [ ! -d "$WORKTREE_PATH/.git" ]; then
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

- Cecelia 从树外运行。归还依赖首次建锁时已导出的原单字段 `CECELIA_TASK_ID`、`CECELIA_REPO=cecelia`、`CECELIA_ROUTING_RECEIPT_ID`、`CECELIA_BASE_SHA`、`CODEX_THREAD_ID` 和私有 `WATCHDOG_CLAIM_RECEIPT`。主仓缺少新版入口时，从已核实的原单基线建立独立工作树，在树内首次执行同发行 engine-worktree 的 init-or-check。旧锁不补冻。`archived` 表示已归还本人锁，`protected` 或异常时保留现场。整树交由每日复核，禁止改用 Git 删除。
- `MERGED_PENDING` 时读回 `result.ship_terminal.pending_criteria`，保留进行中的原单和工作树。补验后将 `WATCHDOG_FACTS_FILE` 指向符合 `engine-ship` 格式的证据 JSON 绝对路径，重跑本步骤。受管 Toonflow 只走 Brain 受保护的后置验收入口。
- 编码任务须核实合并结果、同候选 CI、审查、独立验证及全部验收项。读回 `completed`、空待验列表和 `PASS` 交接后回收任务分支。未合并关闭则读回 `failed` 和 `FAIL`。回调已结单时补齐终态回执，保留匹配的交接。
- Workspace、Toonflow 与登记产品受管独立仓仅在合并结单、GitHub 合并树与候选树一致且本地干净时回收精确本地开发分支，保留验收副本。登记仓还须读回同一任务、运行、仓库、PR、基线和候选，以及本仓成功 CI 与批准审查；GitHub 真实默认分支不匹配时保留现场。登记仓结单前还要核实原合并提交已进入默认分支，候选分支无保护规则且未被其他开放 PR 用作源或目标，再以原 HEAD 为期望值删除远端任务分支并读回缺席。远端状态未确认时将待回收项写入原单，保持进行中并保留本地现场。核对后重跑本步骤。

### Step 5.5: 补充交接

有补充内容时保留 `result.handoff` 的已读回 verdict，填写产物、完成项和遗留项。仅按授权填写 `next_steps`，每项注明 `kind`（`resume_headed`、`dispatch_headless`、`decision` 或 `note`）。无下一步写 `{"kind":"note","title":"完成，无下一步"}`。
