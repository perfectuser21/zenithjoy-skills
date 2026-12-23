---
name: dev
version: 25.0.0
updated: 2026-12-23
description: "用固定 P-Stack 处理自然语言编程需求、调查、评审和交付。读取 Poteto Mode 和适用剧本，保留原任务执行权与仓库保护。"
trigger: /dev, --task-id <id>, 我想做, 有个 bug, 改一下, 出问题了, 评审, 交付
changelog:
  - "25.0.0: 原生 watch-pr 负责看护，按 Shipping 交付，团队脚本只核验执行权、仓库保护与回执。"
  - "24.0.0: 原负责人按固定 Shipping 核对独立验证和原生 CI，沿用原单候选交付。"
  - "23.1.0: 统一 P-Stack 版本清单，为授权交付接入原单监督与接续。"
  - "23.0.0: 由固定 P-Stack 剧本统一决定开发步骤，团队入口提供执行权限、记录和验证。"
---
所有输出使用简体中文。

维护发行时，在中心仓运行 `python3 dev/scripts/update-pstack.py <已获取 origin/main 的 cursor/plugins 仓库> <完整提交>`，加 `--check` 可只读核对清单。连同下游兼容测试通过后再发布，保留历史发行供旧单继续。

## 技能任务先路由中心仓

确定本次工作涉及创建或修改团队 skill（`SKILL.md`、步骤、技能参考资料）后，写入前将该部分工作路由到 `perfectuser21/zenithjoy-skills` 的独立 worktree 和 feature branch，再按团队 `skill-creator` 流程执行。不要因为当前 cwd 在 Cecelia 或 ZenithJoy 就把技能实体写进业务仓，也不要把 Codex 系统 initializer 的安装默认目录当作团队维护源。初始化时显式指定中心 worktree 绝对路径。

应用服务、发布器、控制器和其他业务运行实现仍在对应业务仓开发；技能引用其接口或业务路径。跨仓改动分别提交：中心维护正文，消费者只更新 `.skills-source.json` 固定版本和必要加载配置，使用 `ensure-skills-source.sh` 还原验证；生成正文不得重新提交业务仓。

## 第零步 Phase 0：已知任务先核对执行权

已知 task ID 时先处理所有权，再开始新一轮调查。Brain 派发由原 dispatcher 持有运行身份，使用启动参数的同一 task ID 和 `BRAIN_API_URL` 读回任务及当前运行标识。有头会话尚未认领时立即 claim。已授权完整交付、客户端可用且无需受管隔离时，在领取前设置 `export PSTACK_FULL_DELIVERY=1`。仅限开 PR、评审或已有 dispatcher 时不启用。

```bash
CLAIM_BODY=${DEV_CLAIM_JSON:-}
export PSTACK_RUNTIME_CLI="${PSTACK_RUNTIME_CLI:-$HOME/.local/bin/pstack-runtime.mjs}"
if [[ -z "$CLAIM_BODY" && "${PSTACK_FULL_DELIVERY:-}" == 1 && "${PSTACK_SUPERVISED:-}" != 1 &&
      -z "${CODEX_MANAGED_ARGS_FILE:-}" && "$PSTACK_RUNTIME_CLI" == /* && -f "$PSTACK_RUNTIME_CLI" ]]; then
  CLAIM_BODY='{"claimer":"interactive-dev-skill","lease_seconds":3600,"on_lease_expire":"requeue"}'
fi
[[ -n "$CLAIM_BODY" ]] || CLAIM_BODY='{"claimer":"interactive-dev-skill"}'
WATCHDOG_CLAIM_RECEIPT=$(mktemp "$(cd -- "${TMPDIR:-/tmp}" && pwd -P)/pstack-owner-claim.XXXXXXXX") || exit 12
if ! curl -fsS -X POST "localhost:5221/api/brain/tasks/<task-id>/claim" -H "Content-Type: application/json" \
  -d "$CLAIM_BODY" -o "$WATCHDOG_CLAIM_RECEIPT"; then
  rm -f -- "$WATCHDOG_CLAIM_RECEIPT"; unset WATCHDOG_CLAIM_RECEIPT; exit 12
fi
if jq -e '.lease_until and .claim_epoch' "$WATCHDOG_CLAIM_RECEIPT" >/dev/null; then
  export WATCHDOG_CLAIM_RECEIPT
else
  rm -f -- "$WATCHDOG_CLAIM_RECEIPT"; unset WATCHDOG_CLAIM_RECEIPT
fi
```

有头调用方已指定租期时，把本次真实领取参数放在 `DEV_CLAIM_JSON`。保留当次成功返回的 `WATCHDOG_CLAIM_RECEIPT` 私有绝对路径，仅在原会话或其独占监督者续租时使用。已认领的任务沿用原回执。

- 返回 200，读回任务原文、上下文和已登记的 PLAY，继续 Phase 1。
- 返回 409，读回实际 owner、任务和已有 PR。确认由原会话持有时从证据断点续接。由其他执行体持有时保持单一执行权。
- 没有已知任务 ID 时直接进入 Phase 1。Phase 2.6 查到已有任务或创建成功后立即回到本节认领。

---

## 第零步 Phase 1：统一 Coding Pathway

保留用户原话和相关对话上下文，包括前轮更正、限制、待回答的问题和已给授权。对已知任务同时读取原描述、验收证据及现有进度。用一句话复述用户要达成的结果和最小范围。保留原文供核对，补充后的 Intent（目标、范围与授权）和 DoD（可证伪的验收标准）单独记录。

已知文件、仓库、地图命中、任务类型或自动生成的标题只能帮助定位。即使收到标为 PRD 的描述，也要核对它的来源、现状、用户可观察的结果和可证伪的验收条件。只给了一句话时，从代码、真实行为和上下文补齐缺口。证据不足先做只读调查。目标明确时按原稿直接选择适用剧本，避免重复调查。仅咨询或评审时遵守原请求的读写边界。

1. 用 `bash scripts/read-poteto-play.sh --mode` 读取固定版本的 Poteto Mode（见同发行的 `dev/pstack.lock.json`） 并依其判据选择路线。按本节指引选出适用资源，每次先用同一脚本读取原文再执行。脚本路径相对本 Skill 目录。用 `bash scripts/read-poteto-play.sh --revision` 核实版本。恢复任务时若版本与原单不符，先切回原单固定的技能发行及其读取器，若历史读取器不支持 `--revision`，直接核对其脚本内固定的 revision。禁止用新版替换已登记的 PLAY。
2. 现状、故障或归属不清时用 `investigation` 沿真实入口追查。技能编写或修改按 `authoring-a-skill` 及中心仓的团队 `skill-creator`。提问没有说清方法或验收时用 `--skill sharpen` 保持范围并加深，记录取证材料与客观通过条件。可由实验解决的选择用 `prototype`，在与生产源码隔离的试验目录观察实际结果。跨域、多阶段、无人值守或无合适专门 PLAY 的工作用 `--skill figure-it-out`，先写下可证伪目标、规模、风险和按证据推进的阶段。按本次问题需要选用，范围清楚时直接选实施 PLAY。
3. 纯调查交付带证据的结论或推荐，到此收尾。调查确认有改动需求时，仅在原授权覆盖时切回实施 PLAY。缺陷选 `bug-fix`，新增或改变行为选 `feature`，等行为重整选 `refactoring`。性能等专门任务按固定版本目录匹配。实施前读取选定 PLAY 或 `figure-it-out` 的原文，将原步骤加入本次待办。实验能解决的实施取舍按 P-Stack 证据落定，实验无法决定且影响产品方向、范围或偏好的选择交用户。已有授权覆盖的可逆工作照原 PLAY 推进。
4. 本人成功领取的有头任务若仍为 `queued`，先向 `/api/brain/tasks/<task-id>` 单独 PATCH `{"status":"in_progress"}`，读回 `in_progress` 和本人执行权后再登记剧本。不要把启动与冻结选择合在一次请求里。已在运行的单沿用当前状态，派发单由原调度器管理。
5. 恢复时沿用同一任务登记的 PLAY 与版本，从首个缺少证据的步骤接上。没有既有登记时，待范围、授权和 DoD 明确且任务认领后，向 `result.coding_pathway_selection` 写入 `playbook`（短名）、`source_revision`（上游完整 SHA）、`intent`（文本）、`acceptance`（逐条 DoD 原文）、`actor`（任务 owner）并读回。在无已知任务的会话里，完成下方归位后再写这份记录。固定版本读取失败时保留具体错误，恢复后用同一来源继续。

PLAY 引用的 P-Stack 原则或支持技能用同一脚本 `--skill <名称>` 读取，引用的参考文档用 `--reference <名称>`。按已选 PLAY 及授权决定是否委派。委派时用 `--worker` 取同版本 Worker 规则，保存后把绝对路径传给子 Agent。PLAY 指向上游脚本时用 `--script <相对路径>` 读取固定版本。Cursor 专属工具按其职责使用当前客户端可用的等效入口，保留实际模型、执行者和验证证据。

## 第零步 Phase 2：按已登记的 PLAY 取证

根据原稿核实当前入口、行为、测试和历史决定。涉及组织与业务层级时按团队 `tree` 查现行实体，按 `db-update` 核实记录方式。执行工具只负责操作与回执。普通 `codex_dev` 任务分派、隔离、建单或候选登记完成后，回到原剧本下一项未完成的工作。

## Phase 2.5：GitHub 查重

```bash
gh pr list --search "<关键词>" --state open --json number,title,url,createdAt,statusCheckRollup
```

发现相似 PR 时核对原单、授权、执行者与实际进度。有执行权时沿原 PR 续跑，其他执行者仍持有时保留其所有权，避免重复实现。

## Phase 2.6：任务归位（范围明确后，写代码前）

已有 Brain task 继续使用原单。没有已知 task ID 时，按 Phase 1 得到的原话、上下文和明确范围查同语义任务与项目，可用 `POST /api/brain/projects/locate` 做只读归属判断。

- 找到同一任务，读回原单并回到 Phase 0 核对认领。
- 找到目标相符的现有项目，将已明确的开发任务挂在该项目下。
- 单项工作无可复用项目时，登记独立任务。即使 locate 返回 `suggestion=create`，也要先根据调查结果判断工作是否确需新项目。需要多阶段接力或长期目标且原授权覆盖时，再用 `POST /api/brain/projects` 建项目并挂首项任务。KR 根据实际目标关联。
- 新有头开发任务沿用下文建单示例的真实仓库、基准、分支、地图节点及认领校验。有项目时提交已验证的 `project_id`。保留可记录的用户原话及上下文、已确认范围和证据出处。新 task ID 返回后立即认领，在写代码前读回 owner、路由及 PLAY 登记。

---

## PrepPRD（三种格式，按原任务授权推进）

**已有授权覆盖且范围和验收标准明确的常规任务，PrepPRD 无需再确认。** 核对前置工作后把 PrepPRD 落到原任务和现有工作记录，直接执行已选 PLAY。

用户明确要求先过目、有实质产品取舍、需要超出授权范围或需要授权执行不可逆操作时，只把尚未落定的具体决定交给用户。仍有前置工作待满足时，先完成授权范围内可以完成的事项。

### 步骤 0：按实际交付内容记录

以下三种格式只用于保存已选剧本的产物，按仓库要求选取适用字段。已有同等记录时复用。用户流程要包含正常路径和异常恢复，工具链按实际调用结果验收。涉及外部依赖先核实权限、测试数据和运行条件。

### 步骤 1：按 P-Stack 补齐规格和判断依据

已选 PLAY 决定调查、设计、试验、评审和分工。PrepPRD 记录已得到的证据、已命中的业务不变量、正确路径、实际失败场景及本次适用的权限、并发、超时、可观测性要求。检查最近的真实调用、测试与历史决策，并按风险选择相应深度。

对系统需要推断的外部真实状态，逐条记录候选、选择、观察依据及误判后果（决策 e035dad8）。用可复验的现象判断能实测的分歧。对静默丢数据、直接面客错误或不可逆动作等严重后果，按原授权与本节的产品拍板规则处理。

```bash
curl -s "localhost:5221/api/brain/decisions?category=invariant&limit=50"
```

**判定点依据齐全后记录在原任务。** 有待用户决定的事项时，继续能独立推进的授权工作。

**有用户实际拍板的判定点时才执行下列命令，每行一条。** 执行者自选的依据记在任务里。

```bash
# ⚠️ 原样复制，category 必须是 judgment，禁止改成 type（type 被 Brain API 忽略）
curl -s -X POST localhost:5221/api/brain/strategic-decisions \
  -H "Content-Type: application/json" \
  -d "{\"topic\":\"判定点: <判定点名>\",\"decision\":\"所选方法: <所选>｜候选: <候选>\",\"reason\":\"依据: <依据>｜误判后果: <后果>｜来源: /dev PrepPRD\",\"made_by\":\"user\",\"author\":\"dev-skill\",\"category\":\"judgment\"}"
```

用户纠正判断时，以用户决定为准。保留原判断依据和纠正记录，后续评审引用同一决定。

### Bug PrepPRD

```markdown
# Bug PrepPRD：[问题描述一句话]

## 症状
[用户看到了什么]

## 根因假设
[基于上下文 + 代码推断]

## 关联上下文
- 相关 Journey/Ability：[如有]
- 相关 Issue：[Issue ID，如有]
- 相关历史决策：[decisions 里有没有相关记录]

## 修法
[具体改哪个文件，改什么逻辑]

## Regression Test 计划
[一个能复现 bug 的 failing test，修完永久留 CI]

> ⚠️ 修完必须配一个 **proven-to-fire 的守卫**（见下方「哨兵（回归守卫）死规矩」节）。Regression test 只是逻辑类守卫；若 bug 碰到的是真实世界接缝（真机/生产 env/真实调用方），必须改用运行时/启动自检守卫，否则换台机器/换个人必复发。

## 验收标准
- [ ] failing test 先 commit（commit-1）
- [ ] 修复代码让 test 变绿（commit-2）
- [ ] 已为本 bug 配 proven-to-fire 守卫（亲眼看它报红过一次）
- [ ] CI 全绿
```

### 小改动 PrepPRD

```markdown
# 小改动 PrepPRD：[改动描述一句话]

## 改什么
[具体改哪个文件/字段/逻辑]

## 为什么改
[业务或技术原因]

## 关联上下文
- 相关 Journey/Ability：[如有]
- 相关历史决策：[decisions 里有没有相关记录]

## 影响范围
[会不会影响其他地方]

## 验收标准
- [ ] [可验证的条件]
- [ ] CI 全绿
```

### 大功能 PrepPRD

对适用的前置条件记录核验结果和实际缺口。

````markdown
# PrepPRD：[Journey 名] — [本次目标一句话]

## 本次对话涵盖的所有事项（防信息丢失）
- [x] 本 PrepPRD 包含：[列出本次做的事]
- [ ] 另立 Sprint（本次不做）：[列出聊过但本次跳过的事]
- [ ] 待讨论：[列出还不确定的事]

## Journey 当前状态
- ✅ [Ability/Feature 名] — [thin/medium/done]
- 🔄 [Ability/Feature 名] — [进行中]
- ⬜ [Ability/Feature 名] — [planned]

## 本次要做的
[用用户语言描述]

## Golden Path（用户操作流程，单线性步骤序列，逐步不跳过）

> 这是唯一决定"做什么"的锚点。合同、E2E 全部从这里派生。
> **主体是单线性步骤序列**（Step 1→2→3→…），每步 = `用户动作 + 系统可观察响应`，与 proposer 的 [BEHAVIOR] 1:1 映射对齐（一步 = 一条 [BEHAVIOR]）。

1. [谁] [做了什么操作] → 系统 [可观察响应] → [下一状态]
2. [谁] [下一步操作] → 系统 [可观察响应] → [下一状态]
3. ...（一直到出口：用户拿到最终可感知的结果）

> **补充场景（可选，不替代主线）**：若功能有明显的"首次使用 / 日常使用 / 出错恢复"差异，可在主线之后补三段式说明，但**主体必须是上面的单线性序列**。出错/掉线场景至少覆盖一条：[用户如何发现问题] → [用户做什么] → 系统 [恢复动作]。

## 客户视角（用户打开产品能感知到什么）
[不写技术细节，只写客户会看到/感受到的变化]

## 完成后用户能
[用户可感知的变化，列举 1-3 条]

## 涉及的 Ability / Feature
- [名称]（新增 / 加厚 thin→medium）

## GP-Anchor 声明（仅当前仓库存在 product-map/generated/product-map.json 时必填）

三种形态之一，与刀2 `lint-gp-anchor.sh` 的 CI 硬闸声明规范一致：

```
GP-Anchor: <line_id>/<gp_id>#stepN      ← 推进某业务步骤
GP-Anchor: <line_id>/<gp_id> keep-green ← 不推进但保持全绿
GP-Anchor: none(infra|docs|config|backlog) ← 显式豁免
```

不存在 `product-map/generated/product-map.json`（第三方仓库）→ 写 `（本仓库无 product-map，N/A）`。

## 不包含
- [本次不做的事]

## 判定点登记表（对模糊现实的判断假设 — decisions e035dad8）

> 凡"系统自行推断外部真实状态"的地方（RPA 状态判定 / API 返回解读 / 真机反馈识别）逐条登记。
> 误判后果严重（静默丢数据/直接面客错误/不可逆动作）的行在判定点名前标 ⚠️——关联本次可复验的证据和实际产品决定。
> 无接缝判定点显式写：`（本任务无接缝判定点，N/A）`

| 判定点 | 候选方法 | 所选方法 | 依据 | 误判后果 |
|--------|----------|----------|------|----------|
| | | | | |

## 前置工作（已逐项确认，无 TBD）

### 账号与登录
- [x] [平台/账号] — [已登录 / 凭据在 ~/.credentials/xxx.env]

### API 与凭据
- [x] [API key 名] — [已在 ~/.credentials/xxx.env / GHA Secret: XXX_KEY]

### E2E 测试账号
- [x] 测试账号邮箱：[email]
- [x] 登录方式：[邮箱密码 / 扫码 / 其他]

### 测试 Fixture
- [x] [素材名] — [路径 / 已在 repo / ffmpeg 合成方法]

### 基础设施
- [x] [服务/端口] — [已就绪 / 启动命令]

## 验收标准（Final E2E）
- [ ] [可验证的条件，如：ffprobe 验证输出视频有视频流+音频流+时长>0]
- [ ] CI 全绿
````

---

## PrepPRD 落地

前置核验完成后，在原任务的独立工作目录落地 PrepPRD。Cecelia 调用 `engine-worktree`，把所需锚点经 `GP_ANCHOR` 带入 `.dev-mode`。Workspace 和 Toonflow 的 Worker 复用该任务已有受管隔离工作目录，核对仓库、分支和原任务绑定。其他仓遵循实际加载的仓库隔离入口。记录确有拍板的决定。

1. 根据功能名生成 `sprint_dir`，格式：`sprints/MMDDHHNN-功能名slug`（MMDDHHNN 取当前上海时间）
2. 创建目录并写入 PrepPRD：
   ```bash
   SPRINT_DIR="sprints/$(TZ=Asia/Shanghai date +%m%d%H%M)-<功能名slug>"
   mkdir -p "$SPRINT_DIR"
   cat > "$SPRINT_DIR/prep-prd.md" << 'EOF'
   <PrepPRD全文>
   EOF
   ```
3. 输出确认：`已保存 PrepPRD 到 $SPRINT_DIR/prep-prd.md`

将 PrepPRD 要点及可验证验收项记录在当前开发任务。上述 sprint_dir 适用于已有该工作记录格式的仓库。原话、意图和验收证据继续随原任务传递。

### 完整交付与中断恢复

授权覆盖完整交付时先读取同版 `autonomous-run` 与 `autopilot-full`，在实施前明确每个 PR 的原负责人、独立验证者及交付权限。原任务执行者持续跟进评审、失败修复、同一候选的 CI 和真实效果。中断后核对原单、当前 HEAD、基线及最近有效证据，从缺失的步骤继续。用户只要评审或明确限定到开 PR 时遵循该边界。

原单已登记 PLAY、PrepPRD 和工作树后，用以下方式选择唯一执行者。

- Brain 派发、已有受管隔离环境或 `PSTACK_SUPERVISED=1` 时在本次运行内执行，禁止二次启动。用户停止或失去执行权时停止写入，不另建任务。
- 已启用完整交付、有可信 CLI、持有本人本次领取的 0600 私有 `WATCHDOG_CLAIM_RECEIPT` 且包含有效 `lease_until` 与 `claim_epoch` 时，在目标 worktree 设置 `PSTACK_RUNTIME=codex` 或 `cursor` 并导出。原会话暂停写入，运行 `node "$PSTACK_RUNTIME_CLI" start "$TASK_ID"` 完成交棒。以 `node "$PSTACK_RUNTIME_CLI" status "$TASK_ID"` 核实运行状态，交棒后只做监督。启动结果不明时读回原单和运行身份，避免双写。收到停止指令立即运行 `node "$PSTACK_RUNTIME_CLI" stop "$TASK_ID"` 并确认。
- 无可用监督时，仍持有执行权的会话在前台执行并如实说明可持续范围。等待 CI、Review、部署和真实验收时按原版剧本选择事件与心跳，保存决策、证据、下一次检查条件。无法后台唤醒时在当前会话继续轮询，租约到期前续租。中断后只由核验通过的执行者从原单接续。

从已选 PLAY 的下一步继续。按固定 `opening-a-pr` 开普通 PR。同发行 `engine-ship` 只登记候选、证据与已验证的 DoD，读回 `result.ship_candidate`。核对原任务、执行者、运行、分支、基线与完整 HEAD。中断接续沿用原任务的技能发行和锁，旧发行仍用其原入口。

读取同版 `babysit`，先声明模式。GitHub 的 drive 在候选工作树直接运行下列命令。`DEV` 是本次实际加载的 dev/SKILL.md 解析后的物理目录，`REPO` 和 `PR_NUMBER` 来自原候选。需要 Bun、gh 和固定原稿（本地对象或 HTTPS）。启动器按 `pstack.lock.json` 校验上游入口、模块、bootstrap 和 Bun 依赖清单，在临时目录执行原版 `watch-pr/watch-pr`。资源缺失、摘要错误或查询失败时保留现场。

```bash
"$DEV/scripts/watch-pr" --owner "${REPO%/*}" --repo "${REPO#*/}" --pr "$PR_NUMBER" --timeout 30
```

check 追加 `--status-only`，退出 0 只表示查询结束，不能据此判定通过。threads-only 只按剧本处理审查线程。有租约时按同版 `engine-pr-watchdog` 的续租说明限制每轮时长。超时先核对身份和候选，再继续原生观察。候选变化按原剧本更新证据。

读取固定 `shipping`。原任务执行者按剧本核对最新基线、补丁、同 HEAD 原生 CI、审查、仓库保护和交付授权。未参与编写的验证者须对照基线和候选运行真实入口，在 PR 留下 `PASS` 或 `PASS+NOTES`。合并前按同版 `engine-pr-watchdog` 核对适用的受管仓约束。原生 READY 本身不授予合并权。缺证、失权、已有自动合并预约、保护规则未满足或仅授权开 PR 时保留原单，不发起合并。

Workspace 的交付及其他允许原任务执行者合并的仓，按授权用 `gh pr merge --repo "$REPO" "$PR_NUMBER" --squash --match-head-commit "$EXPECTED_HEAD"` 请求合并。Toonflow 经仓库授权的受保护入口交付。按 Shipping 读回实际状态，排队时向上述原生入口追加 `--queued-stack --stack-prs "$PR_NUMBER"`，多 PR 沿用剧本冻结的完整顺序。确认合并提交已进入实际目标分支，核对约定的业务结果。用同版 `engine-pr-watchdog` 写入并读回终态，待验项为空且 handoff 通过后回收本任务分支。

---

## 哨兵（回归守卫）死规矩

> **反复出现的病**：bug 修了但没留下"会报警的守卫"，换台机器 / 换个人就再犯。
> **结论**：守卫不能靠人/AI 每次自觉判断，必须像 test 一样有死规矩（谁写 / 啥时候 / 写哪 / 谁卡）。

### 核心：每个 bug/功能 → 配一个【对种类、在对环境跑、且被机器卡】的守卫

守卫 = 让问题没法悄悄复发的东西。**regression test 只是守卫的一种（逻辑类）；环境类要用别的形态。**

### 谁写 / 啥时候 / 写哪 / 谁卡（照 test 的管法）

**谁写**：开发这个功能 / 修这个 bug 的人（AI），跟代码 + test 同一个 PR。**永远不是用户。**

**啥时候**：
1. pre-PRD/Contract 必答「这功能碰真实世界哪几个点」→ 接缝清单（已有规矩，见上方步骤 1/2 + Contract 阶段，引用即可）；
2. 接缝清单**每条配一个守卫，在同一个功能 PR 里写掉**；
3. **标 done 前必须 proven-to-fire**：故意把它弄坏一次（删 key / 制造 NOT-SILENT），亲眼看它**真报红**——没见过它报红的守卫不算守卫（等同于"从不失败的测试证明不了任何东西"）。

**写哪（按守卫种类）**：

| 守卫种类 | 接缝是什么 | 守卫形态 | 放哪 |
|---|---|---|---|
| **逻辑接缝** | 纯函数 / 解析 / 计算 / 数据逻辑 | CI test（regression test） | repo 里 |
| **环境接缝** | 碰真机 / 生产 env / 真实调用方 | **自检代码【打包进那个程序】**：agent 开机自检 / 中台启动自检 / 部署后冒烟 | 主 repo（见下「一份代码两处用」） |

> 环境接缝的自检 **CI 测不到**（CI 是干净假环境）——必须在真环境自检：agent 开机自检（打包进 Agent，装到客户机自跑自报中台）/ 中台开机自检（启动查关键 env，缺了红日志 + `/health` 报坏）/ 部署后冒烟。

**谁卡（机器闸门，最关键）**：
- **靠文档 / 自觉 = 祈祷，不算守卫。** 必须配 CI 闸门：
- **PR 碰了环境接缝（agent 运行时 / 中台启动 / 部署路径 / 新增关键 env 读取）却没带对应自检 → CI 红，合不进。**
- 与现有 `lint-feature-has-smoke` / `lint-tdd-commit-order` 同性质。（闸门实现在 zenithjoy repo，另一 PR 建。）

### 守卫的形态随"失控程度"变重

口诀：**失控程度越高 → 守卫越重。**

| 失控程度 | 例子 | 守卫形态 |
|---|---|---|
| 完全不控、无穷台机器 | Agent 在客户机 | 最重：**运行时自检 + 上报** |
| 你控的一台生产机 | 中台 | 较轻：**启动自检 + 部署后冒烟** |
| 一个部署 | Dashboard | **真 URL 冒烟** |
| 纯逻辑 | 解析 / 计算 | **CI test 就够，别画蛇添足** |

### 一份代码两处用（防误解）

环境自检的**检查代码只写一份、在主 repo**；
① 打包进 Agent → 到每台客户机自跑自报；
② 你的参考机（self-hosted runner）拉同一份、发版前先跑。
**不是每台机一个 repo，更不是各不一样。**

---

## 团队执行约束

用户实际拍板修法、改动方向或功能方向时，按实际内容登记一次决定。需要多棒交付时沿原项目保留 parent_task_id、sequence_no 和 handoff。仅在已验证全部验收项和目标分支结果后写终态。团队要求的回归测试、部署核验和仓库门禁继续生效。

**smoke.sh 强制（feat: 类 PR）：**
- ZenithJoy：必须有 `.github/workflows/scripts/smoke/<feature>-smoke.sh`
- CI smoke job 必须通过才能 merge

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
