---
name: engine-pr-watchdog
version: 6.0.0
updated: 2026-12-23
description: 核实原任务租约、受管仓保护和合并终态，写回验收与交接。
trigger: /dev 原任务核实原任务租约、受管仓保护和合并终态，写回验收与交接。
changelog:
  - "6.0.0: 核实原任务租约、受管仓保护和合并终态，写回验收与交接。"
  - "5.0.0: 看护原生 CI 和审查，合并后从同一候选核对独立验证及业务验收。"
  - "4.0.6: 沿用同发行固定剧本及有租约的监督接续。"
  - "4.0.5: 登记仓合并后核对分支保护、共享 PR 和原 HEAD，按 Git 租约回收远端分支并读回。"
  - "4.0.4: 登记仓受限时用同候选的 GitHub 原生汇总、Actions 作业和提交状态核对完整准入。"
  - "4.0.3: 登记仓无原生检查时读取生效保护规则、审查和同候选独立验收，再决定就绪及收尾。"
  - "4.0.2: 原负责人在有界前台跟进中按原认领回执续租。"
  - "4.0.1: 登记产品仓读回同一运行与候选的独立 QA、CI 和审查，合并结单后按 GitHub 真实默认分支回收精确开发分支。"
  - "4.0.0: 指定单 PR 与观察模式，按候选提交交还阻塞和就绪状态；受保护交付在 owner 的独立阶段执行。"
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

从与 engine-ship 同一中心 release 加载本 Skill。用原候选的 `PR_NUMBER`、`REPO`、
`WORKTREE_PATH`、`DEV_MODE_FILE` 和本次实际加载的
`LOADED_SKILL_MD`。helper 核对 GitHub PR 编号、仓库 URL、终态、完整 head 和合并提交，
交叉验证工作树 HEAD、原 Task、执行者及已登记的 `ship_candidate`。Toonflow 普通受管合并还核对
同一原任务、基线、运行和完整 HEAD 的原生回归结果。缺少原候选或核对失败返回 12，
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
  Task 继续 `in_progress`。停止此 PR 的合并轮询，到待验项目各自的现场取证。跳过 Step 5.5。
- 受管 Toonflow 的后置业务验收沿用 Brain 受保护入口，读回同一候选后再跑 Step 5。
- 其他任务的后置 DoD 验收完成后，设置 `WATCHDOG_FACTS_FILE` 为新证据 JSON 的绝对路径，重跑 Step 5。
  沿用 engine-ship 的 `facts`、`evidence`、`dod_evidence`，追加到同一候选并读回。
- 编码任务须确认 GitHub `MERGED`、目标分支上的合并结果、同候选 CI、独立验证和全部 DoD，
  才能写 `completed` 和 `PASS`。

  原 Task 明确为历史兼容的非编码类型时，验真同候选的合并后结单。GitHub `CLOSED` 且未合并时
  写 `failed` 和 `FAIL`。两种终态读回后才清理。
- Workspace、Toonflow 与登记产品受管独立仓仅在合并结单、GitHub 合并树与候选树一致且本地干净时回收精确本地开发分支，保留验收副本。登记仓还须读回同一任务、运行、仓库、PR、基线和候选，以及本仓成功 CI 与批准审查；GitHub 真实默认分支不匹配时保留现场。登记仓结单前还要核实原合并提交已进入默认分支，候选分支无保护规则且未被其他开放 PR 用作源或目标，再以原 HEAD 为期望值删除远端任务分支并读回缺席。远端状态未确认时将待回收项写入原单，保持进行中并保留本地现场。核对后重跑本步骤。
- GitHub 回调已先完成同一 Task 时，补记缺失的终态回执，保留已有且匹配的 PASS handoff。

### Step 5.5: 补充 handoff 交接单

Step 5 把终态 handoff 写入 `tasks.result.handoff`。有具体交接内容时保留已读回的 verdict，
填写实际产物、完成项、遗留项和接续说明。任何接续由授权范围决定。每条 `next_steps` 都填明确
`kind`，有头续接用 `resume_headed`，可独立派发用 `dispatch_headless`，待拍板用
`decision`，只留痕用 `note`。无下一步写 `{"kind":"note","title":"完成，无下一步"}`。
交付已要求交接镜像时，沿用 `handoff.js` 的 Markdown 格式。
