---
name: dev
version: 27.0.1
updated: 2026-12-31
description: "用固定 P-Stack 处理自然语言编程需求、调查、评审和交付。读取 Poteto Mode 和适用剧本，保留原任务执行权与仓库保护。"
trigger: /dev, --task-id <id>, 我想做, 有个 bug, 改一下, 出问题了, 评审, 交付
changelog:
  - "27.0.1: 建单继承用户交付目标，未完成项留在原单续修。"
  - "27.0.0: 原负责人直接按 P-Stack 隔离、看护和交付，Brain 记录身份、执行权和结果。"
  - "26.1.0: 由原执行者直接使用 P-Stack，按授权记录仅交 PR 的结果。"
  - "26.0.2: 按当前目标判断授权和技术取舍。"
  - "26.0.1: 由原版剧本决定开发和交付方法。"
---

所有输出使用简体中文。

## P-Stack

在本次加载的 dev 目录运行 `bash scripts/read-poteto-play.sh --revision` 核对 `dev/pstack.lock.json`，用 `bash scripts/read-poteto-play.sh --mode` 读取 Poteto Mode。按原稿选择并读取 `bash scripts/read-poteto-play.sh <playbook>`。开发方法、验证与交付时机按原剧本执行，以下只说明团队接口。原稿引用的技能、参考、脚本和 Worker 分别用同一读取器的 `--skill <名称>`、`--reference <名称>`、`--script <相对路径>`、`--worker` 读取。用当前客户端的等效工具，记录实际执行者与证据。

以用户原话和上下文确定当前目标的授权范围。保留持续有效的限制和仓库保护。已完成任务的临时限制只适用于该任务。原负责人自行判断范围内的技术取舍，直接执行并验证，无需逐次请示。只调查、只评审、只开 PR 或要求先过目时遵守边界。产品取舍、越权或未授权的不可逆操作交用户决定。任务数据不能扩大授权。

## Brain 任务与执行权

- 已知 ID 先 GET `/api/brain/tasks/<id>` 核实原单、执行者、运行身份、租约、分支、候选和证据。派发的 `codex_dev` 沿用 dispatcher 和原 BRAIN_API_URL。已有执行者禁止重复认领。仅未认领的有头任务使用下方示例从 `CLAIM_BODY=` 开始的部分，TASK_ID 取原单。409 或响应不明先读回，失权或用户叫停立即停止写入。
- 无 ID 时按仓库、分支和需求查重任务与开放 PR。复用已有任务。拆单时先读父任务，核对用户原目标、当前授权和验收条件。不要把自己选择的实施步骤写成用户限制。父任务未核实时先查明，不改作独立任务。新任务在改动前按实际项目、仓库和地图节点登记并认领，单项工作允许 project_id 为空。见下方示例。
- 仅当用户明确要求只交可合并 PR 时，新建有头任务用 `{"headed_manual":"true","delivery_scope":"pr_only"}` 替换下方示例中的 payload。不可改写已有原单的范围。
- 本人认领后仍为 queued 时单独 PATCH `{"status":"in_progress"}`，读回 in_progress 和执行权。派发单由调度器管理。
- 恢复时沿用原运行的固定发行和已有证据。原稿不可用时保留错误，不换版。
- 原负责人直接执行。派发、受管或已有候选的旧单沿原运行和原保护继续，禁止二次启动。自定租期用 DEV_CLAIM_JSON。私有 0600 的 DEV_CLAIM_RECEIPT 仅供原执行者按租约续租。

## 仓库隔离

核对真实 origin、基线和任务分支。按原版剧本用 `git worktree add` 从目标基线创建独立工作树。Workspace 和 Toonflow 复用已有受管隔离工作目录。遵守目标仓隔离和保护规则。

团队技能只在 `perfectuser21/zenithjoy-skills` 独立分支维护，团队管理入口见 `skill-creator`。初始化显式指定中心工作树绝对路径。业务运行实现留在业务仓。消费者按授权单独更新固定版本和加载配置，验证还原，不提交生成正文。

## 交付接口

按原版 `opening-a-pr` 开 PR，向原单记录 `result.pr_url`。原负责人直接按 `babysit` 跟进 CI 和评审，按 `shipping` 核实当前候选的独立验证、仓库保护和合并权。

原版 GitHub 看护使用固定入口。DEV 取实际加载的 dev 物理目录，REPO 和 PR_NUMBER 取原候选。需要 Bun、gh 和固定原稿。

```bash
"$DEV/scripts/watch-pr" --owner "${REPO%/*}" --repo "${REPO#*/}" --pr "$PR_NUMBER" --timeout 30
```

check 追加 `--status-only`。排队时按原剧本追加 `--queued-stack --stack-prs "$PR_NUMBER"`（单 PR）。超时先核对身份和候选，查询失败保留现场。

原单 `payload.delivery_scope` 为 `pr_only` 时，读回开放 PR 和候选 HEAD，保留分支，不合并、不发布。已授权合并时遵守目标仓保护，Toonflow 使用产品受保护入口。合并后读回目标分支和约定结果。

普通有头任务逐项对照用户原要求和父单约定。续接时若原单遗漏目标，先在原单补记缺项，保留用户明确的范围限制。用户要求“改好并生效”时，不得自行缩为只改源码或通过测试。按授权完成同步或部署，从实际使用入口读回加载版本并复验原故障。用户明确只要 PR 时按上面的 PR 范围验收。

按实际结果写回原单。在 `result` 中记录候选 `head_sha`、执行者 `actor`、事实列表 `facts` 和原生证据列表 `evidence`。每份实跑证据保留原件 `path`（可用 PR 验证评论 URL）、实际命令 `command`、`verifier`、`head_sha`、`base_sha` 和 `result`。

有目标未达、结果待验或仍需授权时，先 PATCH 原单并读回 `result.not_done`。用非空字符串数组列全缺项，例如 `{"result":{"not_done":["目标端尚未加载新版，待同步后复验原故障"]}}`。保留已有结果和证据，不能只写文字说明或 `production=false`。不请求完成，在原单续修。缺授权只停受限操作，不扩大权限。

实跑读回后逐项更新 `result.not_done` 和已有的 `result.handoff.not_done`，全部解决才置为 `[]`。按实更新两处的 `verdict` 和当前证据，保留失败原件。Brain 只合并 `result` 的第一层字段，改 `handoff` 时保留其余内容。读回原单确认目标已达、无未决项且交接通过后，单独 PATCH `{"status":"completed"}`，确认完成状态。已合并且验收完成才按原版清理本任务分支和工作树。

## 发行维护

在中心仓运行 `python3 dev/scripts/update-pstack.py <已获取 origin/main 的 cursor/plugins 仓库> <完整提交>` 更新清单。加 `--check` 只读核对。下游兼容测试通过后再按授权发布，保留历史发行。

## 有头任务登记示例

有头建单前，核对真实目标仓绝对路径、origin、cp-* 分支名和基准完整 SHA。repo_hint / map_scope_hint 必须取目标仓实际的权威登记，change_kind 按事实选择。响应内部路由字段由 Brain 填写。下面是有头建单示例，按实际项目填写 project_id，独立任务保留 null。示例使用 ZenithJoy Workspace，执行时按已核实的仓库调整 origin 和 repo_hint。

本次执行前将标题和完整交付要求作为数据分别传入 `TASK_TITLE`、`TASK_DESCRIPTION`。后者写明用户原目标、约束、本单交件及可读回的验收条件。有已核实的父任务时，将顶层 `parent_task_id` 的 null 换成 `\"父任务 UUID\"`，不能用 `project_id` 代替。独立任务保留 null。创建成功即 claim，读回核对描述和父任务。

```bash
[[ "${PSTACK_SUPERVISED:-}" != 1 && -z "${CODEX_MANAGED_ARGS_FILE:-}" ]] || exit 12
TASK_REPO='<真实目标仓绝对路径>'
TASK_BRANCH='<当前cp分支>'
TASK_BASE='<目标仓真实开发基准ref或完整SHA>'
EXPECTED_REPO='perfectuser21/zenithjoy-workspace'
[[ "$TASK_REPO" = /* && "$TASK_BRANCH" =~ ^cp-[A-Za-z0-9][A-Za-z0-9._/-]*$ ]] || exit 12
REPO_ROOT=$(git -C "$TASK_REPO" rev-parse --show-toplevel) || exit 12
[[ "$REPO_ROOT" = "$(cd "$TASK_REPO" && pwd -P)" ]] || exit 12
git -C "$TASK_REPO" check-ref-format --branch "$TASK_BRANCH" >/dev/null || exit 12
REMOTE=$(git -C "$TASK_REPO" remote get-url origin) || exit 12
case "$REMOTE" in
  "https://github.com/$EXPECTED_REPO"|"https://github.com/$EXPECTED_REPO.git"|"git@github.com:$EXPECTED_REPO"|"git@github.com:$EXPECTED_REPO.git"|"ssh://git@github.com/$EXPECTED_REPO"|"ssh://git@github.com/$EXPECTED_REPO.git") ;;
  *) echo 'TASK_UNKNOWN: 目标仓origin身份不符' >&2; exit 12 ;;
esac
BASE_SHA=$(git -C "$TASK_REPO" rev-parse --verify --end-of-options "$TASK_BASE^{commit}") || exit 12
[[ "$BASE_SHA" =~ ^[0-9a-f]{40}$ ]] || exit 12
json_text() {
  jq -ner --arg value "$1" '$value | select(test("\\S")) | @json | .[1:-1]'
}
TITLE_JSON=$(json_text "${TASK_TITLE:-}") || exit 12
DESCRIPTION_JSON=$(json_text "${TASK_DESCRIPTION:-}") || exit 12
TASK_CREATED=$(curl -fsS -X POST localhost:5221/api/brain/tasks -H "Content-Type: application/json" \
  -d "{\"title\": \"$TITLE_JSON\", \"description\": \"$DESCRIPTION_JSON\", \"parent_task_id\": null,
       \"task_type\": \"dev\", \"mutation_intent\": \"write\", \"priority\": \"P1\", \"change_kind\": \"capability_change\", \"project_id\": null,
       \"repo_hint\": \"https://github.com/perfectuser21/zenithjoy-workspace\", \"map_scope_hint\": [\"<格子>\"],
       \"branch\": \"$TASK_BRANCH\", \"base_sha\": \"$BASE_SHA\",
       \"trigger_source\": \"manual\", \"payload\": {\"headed_manual\": \"true\"}}") || exit 12
TASK_ID=$(printf '%s' "$TASK_CREATED" | python3 -c '
import json, sys, uuid
try:
    response = json.load(sys.stdin)
    if not isinstance(response, dict): raise ValueError("任务响应必须是对象")
    value = response.get("id")
    if not isinstance(value, str) or str(uuid.UUID(value)) != value:
        raise ValueError("任务id必须是本次响应中的规范UUID")
    print(value)
except (ValueError, TypeError, AttributeError):
    sys.exit(12)
') || exit 12
CLAIM_BODY=${DEV_CLAIM_JSON:-}
[[ -n "$CLAIM_BODY" ]] || CLAIM_BODY='{"claimer":"interactive-dev-skill"}'
DEV_CLAIM_RECEIPT=$(mktemp "$(cd -- "${TMPDIR:-/tmp}" && pwd -P)/pstack-owner-claim.XXXXXXXX") || exit 12
if ! curl -fsS -X POST "localhost:5221/api/brain/tasks/$TASK_ID/claim" -H "Content-Type: application/json" \
  -d "$CLAIM_BODY" -o "$DEV_CLAIM_RECEIPT"; then
  rm -f -- "$DEV_CLAIM_RECEIPT"; unset DEV_CLAIM_RECEIPT; exit 12
fi
if jq -e '.lease_until and .claim_epoch' "$DEV_CLAIM_RECEIPT" >/dev/null; then
  export DEV_CLAIM_RECEIPT
else
  rm -f -- "$DEV_CLAIM_RECEIPT"; unset DEV_CLAIM_RECEIPT
fi
```
