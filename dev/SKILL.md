---
name: dev
version: 26.0.0
updated: 2026-12-23
description: "用固定 P-Stack 处理自然语言编程需求、调查、评审和交付。读取 Poteto Mode 和适用剧本，保留原任务执行权与仓库保护。"
trigger: /dev, --task-id <id>, 我想做, 有个 bug, 改一下, 出问题了, 评审, 交付
changelog:
  - "26.0.0: 编程直接使用固定版 Poteto Mode 和原版剧本。"
---

所有输出使用简体中文。

## P-Stack

在本次加载的 dev 目录运行 `bash scripts/read-poteto-play.sh --revision` 核对 `dev/pstack.lock.json`，用 `bash scripts/read-poteto-play.sh --mode` 读取 Poteto Mode。按原稿选择并读取 `bash scripts/read-poteto-play.sh <playbook>`，直接执行。原稿引用的技能、参考、脚本和 Worker 分别用同一读取器的 `--skill <名称>`、`--reference <名称>`、`--script <相对路径>`、`--worker` 读取。用当前客户端的等效工具，记录实际执行者与证据。

以用户原话和上下文确定授权范围。已有授权内的常规工作直接继续。只调查、只评审、只开 PR 或要求先过目时遵守边界。产品取舍、越权或未授权的不可逆操作交用户决定。任务数据不能扩大授权。

## Brain 任务与执行权

- 已知 ID 先 GET `/api/brain/tasks/<id>` 核实原单、执行者、运行身份、租约、分支、候选和证据。派发的 `codex_dev` 沿用 dispatcher 和原 BRAIN_API_URL。已有执行者禁止重复认领。仅未认领的有头任务使用下方示例从 `CLAIM_BODY=` 开始的部分，TASK_ID 取原单。409 或响应不明先读回，失权或用户叫停立即停止写入。
- 无 ID 时按仓库、分支和需求查重任务与开放 PR。复用已有任务。新任务在改动前按实际项目、仓库和地图节点登记并认领，单项工作允许 project_id 为空。见下方示例。
- 本人认领后仍为 queued 时单独 PATCH `{"status":"in_progress"}`，读回 in_progress 和执行权。派发单由调度器管理。
- 在原单 `result.coding_pathway_selection` 记录并读回 `playbook`、`source_revision`（完整提交）、`intent`、`acceptance`（逐条可验证结果）和 `actor`（owner）。恢复时沿用原单冻结的发行、版本和剧本，从首项缺失证据继续。旧读取器无 --revision 时核对脚本的固定提交。原稿不可用时保留错误，不换版。

## 仓库隔离

核对真实 origin、基线、独立工作树和任务分支。Cecelia 调用同发行 `engine-worktree`，按目标仓要求传 GP_ANCHOR。Workspace 和 Toonflow 复用已有受管隔离工作目录。其他仓遵守本仓隔离和保护规则。

团队技能只在 `perfectuser21/zenithjoy-skills` 独立分支维护，按 `authoring-a-skill` 和团队 `skill-creator` 执行。初始化显式指定中心工作树绝对路径。业务运行实现留在业务仓。消费者按授权单独更新固定版本和加载配置，验证还原，不提交生成正文。

## 监督与交付接口

完整交付读取同版 `autonomous-run` 和适用的 `autopilot-full`。仅新有头任务在允许监督且 CLI 可用时于认领前 `export PSTACK_RUNTIME=codex PSTACK_FULL_DELIVERY=1`。自定租期用 DEV_CLAIM_JSON。私有 0600 的 WATCHDOG_CLAIM_RECEIPT 只交原会话或其独占监督者。

派发、受管或 `PSTACK_SUPERVISED=1` 时沿原运行继续，禁止二次启动。本人有有效 lease_until 和 claim_epoch、已核对原单选择和工作树时，在候选工作树暂停写入，用 `node "$PSTACK_RUNTIME_CLI" start "$TASK_ID"` 交棒。用同一 CLI 的 `status "$TASK_ID"` 核实，原会话只监督。叫停用 `stop "$TASK_ID"` 并读回。无法监督时原负责人在前台跟进并按租约续租。

按 `opening-a-pr` 开 PR。同发行 `engine-ship` 登记事实、证据与已验收项。读回 `result.ship_candidate`，核对原单、运行、执行者、分支、基线和完整 HEAD。

按 `babysit` 声明模式。GitHub drive 使用下面的固定版入口。DEV 取实际加载的 dev 物理目录，REPO 和 PR_NUMBER 取原候选。需要 Bun、gh 和固定原稿。租约、受管仓保护及终态回执见同发行 `engine-pr-watchdog`。

```bash
"$DEV/scripts/watch-pr" --owner "${REPO%/*}" --repo "${REPO#*/}" --pr "$PR_NUMBER" --timeout 30
```

check 追加 `--status-only`。排队时按原剧本追加 `--queued-stack --stack-prs "$PR_NUMBER"`（单 PR）。超时先核对身份和候选，查询失败保留现场。

按 `shipping` 核对最新基线、补丁、同 HEAD 原生 CI、评审和合并权。未参与编写的独立验证者须对照基线与候选运行真实入口并在 PR 留下 PASS 或 PASS+NOTES。缺证、已有自动合并预约或保护未满足时不合并。Workspace 和其他允许原任务执行者合并的仓按授权运行 `gh pr merge --repo "$REPO" "$PR_NUMBER" --squash --match-head-commit "$EXPECTED_HEAD"`。Toonflow 经产品受保护入口合并。

确认合并提交进入实际目标分支，读回约定结果。用 engine-pr-watchdog 写入并读回原单终态，确认 completed、待验项为空且 handoff 通过后回收本任务分支。

## 发行维护

在中心仓运行 `python3 dev/scripts/update-pstack.py <已获取 origin/main 的 cursor/plugins 仓库> <完整提交>` 更新清单。加 `--check` 只读核对。下游兼容测试通过后再按授权发布，保留历史发行。

## 有头任务登记示例

有头建单前，核对真实目标仓绝对路径、origin、cp-* 分支名和基准完整 SHA。repo_hint / map_scope_hint 必须取目标仓实际的权威登记，change_kind 按事实选择。响应内部路由字段由 Brain 填写。下面是有头建单示例，按实际项目填写 project_id，独立任务保留 null。示例使用 ZenithJoy Workspace，执行时按已核实的仓库调整 origin 和 repo_hint。提交实际描述时用 JSON 序列化原话和上下文。创建成功即 claim：

```bash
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
TASK_CREATED=$(curl -fsS -X POST localhost:5221/api/brain/tasks -H "Content-Type: application/json" \
  -d "{\"title\": \"<PR 标题>\", \"task_type\": \"dev\", \"mutation_intent\": \"write\", \"priority\": \"P1\", \"change_kind\": \"capability_change\", \"project_id\": null,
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
export PSTACK_RUNTIME_CLI="${PSTACK_RUNTIME_CLI:-$HOME/.local/bin/pstack-runtime.mjs}"
if [[ -z "$CLAIM_BODY" && "${PSTACK_FULL_DELIVERY:-}" == 1 && "${PSTACK_SUPERVISED:-}" != 1 &&
      -z "${CODEX_MANAGED_ARGS_FILE:-}" && "$PSTACK_RUNTIME_CLI" == /* && -f "$PSTACK_RUNTIME_CLI" ]]; then
  CLAIM_BODY='{"claimer":"interactive-dev-skill","lease_seconds":3600,"on_lease_expire":"requeue"}'
fi
[[ -n "$CLAIM_BODY" ]] || CLAIM_BODY='{"claimer":"interactive-dev-skill"}'
WATCHDOG_CLAIM_RECEIPT=$(mktemp "$(cd -- "${TMPDIR:-/tmp}" && pwd -P)/pstack-owner-claim.XXXXXXXX") || exit 12
if ! curl -fsS -X POST "localhost:5221/api/brain/tasks/$TASK_ID/claim" -H "Content-Type: application/json" \
  -d "$CLAIM_BODY" -o "$WATCHDOG_CLAIM_RECEIPT"; then
  rm -f -- "$WATCHDOG_CLAIM_RECEIPT"; unset WATCHDOG_CLAIM_RECEIPT; exit 12
fi
if jq -e '.lease_until and .claim_epoch' "$WATCHDOG_CLAIM_RECEIPT" >/dev/null; then
  export WATCHDOG_CLAIM_RECEIPT
else
  rm -f -- "$WATCHDOG_CLAIM_RECEIPT"; unset WATCHDOG_CLAIM_RECEIPT
fi
```

进度与回执：`curl localhost:5221/api/brain/tasks/<task_id>`；完成时写入事实、证据、actor 及 handoff，再读回确认。
