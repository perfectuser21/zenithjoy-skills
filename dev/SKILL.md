---
name: dev
version: 22.0.1
updated: 2026-12-10
description: "执行代码开发、Bug 修复或功能改动，按改动范围选择开发路径，完成任务归位、验收与交接。用于 /dev 或明确开发任务；保留 task-id claim、变更隔离与现行部署验收规则。"
trigger: /dev, --task-id <id>, 我想做, 有个 bug, 改一下, 出问题了, walking skeleton, harness, journey, feature
changelog:
  - "22.0.1: 有头认领保留原轮次的私有租约回执，供同一会话跟进 PR。"
  - "22.0.0: 先用固定 P-Stack 调查和界定新请求，再决定是否归项目；保留已知任务的认领与治理；由所选 PLAY 主导 PrepPRD、实施和评审。旧流程条目仅供历史回溯。"
  - "21.18.2: 已授权的常规任务完成 PrepPRD 后直接执行，实质产品取舍和授权缺口保留人工拍板。"
  - "21.18.1: 整合固定 P-Stack 资源读取与阶段合同；候选先登记已验证 DoD，合并后补齐完整验收再结单。"
  - "21.15.0: 退役自主coding编排入口；小改和大功能统一有头/dev隔离开发、PR与真实验收，保留普通codex_dev派发和任务claim。下列旧runner记录仅供历史回溯。"
  - "21.14.2: 六层上下文按tree实查；旧Ability/Feature提案不再作为当前业务树依据。"
  - "21.14.1: 精简发现描述，原触发细节移入按需读取正文；业务步骤与权限不变"
  - "21.14.0: 建单计划显式提供 change_kind/map_scope_hint，curl 对齐 mutation_intent/repo_hint；未启用仓库无头建单会被 Brain 拒绝"
  - "21.13.0: 对齐 Cecelia #6356，路径 C 改建 coding_workflow，保留有头 /dev 账本及 claim；旧 Harness Pipeline 只供历史回溯"
  - "21.12.0: 路径 B 新增「B0 分档」（决策 896fb590 / 0dc6b84f，cecelia #6054~#6075）——cecelia 仓的小改动、能写出命令可验证的验收、不需要真机/外部账号 → Commander 不在会话里写代码，用 new-task.mjs 建开关任务交 MMV 上的 coding workflow runner（七步链 intent→spec→build→verify→chain_check→publish→report，CI 红自动修复，CI 绿自动合并）；大改拆成带 depends_on 的有序批次（挂 project）；不满足的照走原接力链"
  - "21.11.0: 新增 Phase -1「归位」（链 2afa6d69 棒3，任务 8a40825a）——没带 --task-id 时（用户在有头会话里随口说\"去做 X\"）先 POST /api/brain/projects/locate 判断该挂哪个现存 project（attach）还是该新建一个（create），拍板后用 POST /projects/:id/tasks 一步建单拿 task-id，再走 Phase 0 claim；带 --task-id 的（Brain headless 派发，project_id 已接好）跳过本节"
  - "21.10.0: GP锚定闭环刀6b——锚从口头声明变机械传递：worktree-manage.sh 建 .dev-mode 时写入 gp_anchor 行（调用方经 GP_ANCHOR env 传入 PrepPRD 拍板的锚）；branch-protect v31（cecelia#4450）起 .dev-mode 无合法 gp_anchor 会在首次 Write/Edit 被硬拦，headed 会话与 Brain 派发三变体（headless/headed-relay/kernel-v1，刀4 executor 闸）拦截口径对齐"
  - "21.9.0: GP锚定闭环刀3——步骤2核对前置工作表新增「GP 锚点」行（file-existence gated：product-map/generated/product-map.json 存在则查id存在性，不存在则跳过不阻塞第三方仓库如cecelia）；大功能PrepPRD模板加「GP-Anchor声明」段，与刀2 lint-gp-anchor.sh的三形态声明规范一致。让孤儿任务在PrepPRD阶段就死掉，不必烧完整个pipeline才死在CI"
  - "21.8.0: 判定点显性化进 /dev（九要素 T5 — decisions e035dad8）— 步骤 1 综合呈现从两流改三流（新增【判定点】流：逐条登记候选/所选/依据/误判后果，误判后果严重的升拍板点主动请教用户）；大功能 PrepPRD 模板加「判定点登记表」段；用户确认后路径 A/B 立即写 decisions category=judgment（保鲜守卫「判定点活性」指标数据源），路径 C 由 harness reviewer Step 5 从合同统一写库不重复；用户纠正的判定方法按 e035dad8 第④条走 Invariant Gate 升铁律"
  - "21.7.0: 新增 Phase 0「--task-id 立即 claim」（有头模式第一动作，PrepPRD/Phase1 之前）— 起因 2026-07-09 同一 task（f30dace8）被人工 /dev 流程和 Brain tick 自动派发同时抢跑，各自独立产出 PR #3665/#3663；根因是注册任务默认 queued+claimed_by=NULL，tick 每 2 分钟扫一次无主任务，不 claim 必被抢；这不是查重能防的问题（两边都还没开分支/PR，互相查不到），唯一防线是注册后立刻用现成的 POST /tasks/:id/claim 上锁"
  - "21.6.0: 新增 Phase 2.5「GitHub 撞车检查」（三路径共用，PrepPRD 前必做）— 起因 2026-07-09 同一 PRD 被 4 个并发 session 各自实现产出 4 个重复 PR；新增 gh pr list --search 查重步骤，查到接近可合并的同语义 PR 就认领而非重新实现，查到 stale/冲突/CI真失败的就先关旧 PR 再动手"
  - "21.5.0: 路径A/B 终态 handoff 说明（decisions cf998025）— engine-pr-watchdog 3.2.0 起，路径 A/B merge 后自动写 handoff（SSOT: tasks.result.handoff + 镜像 docs/handoffs/），无下一步写明「完成」；engine-ship 说明同步更新；无行为变更，仅文档对齐"
  - "21.4.0: 路径C点火 payload 补 orchestrator=skill-relay 硬性字段 — cecelia #3554（2026-07-05）起 Brain 硬校验 payload.orchestrator==='skill-relay'，缺失/非法直接 terminal failed（missing_orchestrator_flag），LangGraph 图不再隐式兜底"
  - "21.3.0: 新增「哨兵（回归守卫）死规矩」节（谁写/啥时候/写哪/CI闸门卡 + 失控程度越高守卫越重 + 一份代码两处用）；Bug PrepPRD 加 proven-to-fire 守卫指针与验收项"
  - "21.2.0: decision 写入加内联警告注释（禁止把 category 改成 type；type 被 Brain API 忽略）；清理旧 eval 目录混入"
  - "21.1.0: 步骤编号重排 — 步骤 0.5（对抗深挖）重命名为步骤 1，原步骤 1（前置工作核对）升为步骤 2，对齐逻辑顺序"
  - "21.0.0: 步骤 0.5 升级为 GAN 对抗 + 并行补全 — Phase 1 Proposer/Challenger 串行（最多 5 轮收敛），Phase 2 三路并行（Agent B 正确路径/C 错误路径/D NFR）；路径 A/B 快跑版（Phase 1 仅 1 轮 + Phase 2 仅 Agent C）"
  - "20.1.0: 链路审计修复 4 项 — target_environment 枚举补全为 6 种；PrepPRD Golden Path 改为单线性步骤序列；add-feature 脚本 vs Brain API 参数对照表"
---

> **CRITICAL LANGUAGE RULE**: 所有输出简体中文。

---

## 技能任务先路由中心仓

确定本次工作涉及创建或修改团队 skill（`SKILL.md`、步骤、技能参考资料）后，写入前将该部分工作路由到 `perfectuser21/zenithjoy-skills` 的独立 worktree 和 feature branch，再按团队 `skill-creator` 流程执行。不要因为当前 cwd 在 Cecelia 或 ZenithJoy 就把技能实体写进业务仓，也不要把 Codex 系统 initializer 的安装默认目录当作团队维护源。初始化时显式指定中心 worktree 绝对路径。

应用服务、发布器、控制器和其他业务运行实现仍在对应业务仓开发；技能引用其接口或业务路径。跨仓改动分别提交：中心维护正文，消费者只更新 `.skills-source.json` 固定版本和必要加载配置，使用 `ensure-skills-source.sh` 还原验证；生成正文不得重新提交业务仓。

## 第零步 Phase 0：已知任务先核对执行权

已知 task ID 时先处理所有权，再开始新一轮调查。Brain 派发由原 dispatcher 持有运行身份，使用启动参数的同一 task ID 和 `BRAIN_API_URL` 读回任务及当前运行标识。有头会话尚未认领时立即 claim：

```bash
CLAIM_BODY=${DEV_CLAIM_JSON:-}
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

有头调用方已指定租期时，把本次真实领取参数放在 `DEV_CLAIM_JSON`。保留当次成功返回的 `WATCHDOG_CLAIM_RECEIPT` 私有绝对路径，在同一原会话接续 `engine-ship` 和 `engine-pr-watchdog` 时传递。已认领的任务沿用原回执。

- 返回 200，读回任务原文、上下文和已登记的 PLAY，继续 Phase 1。
- 返回 409，读回实际 owner、任务和已有 PR。确认由原会话持有时从证据断点续接。由其他执行体持有时保持单一执行权。
- 没有已知任务 ID 时直接进入 Phase 1。Phase 2.6 查到已有任务或创建成功后立即回到本节认领。

---

## 第零步 Phase 1：统一 Coding Pathway

保留用户原话和相关对话上下文，包括前轮更正、限制、待回答的问题和已给授权。对已知任务同时读取原描述、验收证据及现有进度。用一句话复述用户要达成的结果和最小范围。保留原文供核对，补充后的 Intent（目标、范围与授权）和 DoD（可证伪的验收标准）单独记录。

1. 用 `bash scripts/read-poteto-play.sh --mode` 读取固定版本的 [Poteto Mode](https://github.com/cursor/plugins/tree/2f87c854fe3e2fcda44ca86b46ede35aad3c46b7/pstack/skills/poteto-mode) 并依其判据选择路线。按本节指引选出适用资源，每次先用同一脚本读取原文再执行。脚本路径相对本 Skill 目录。
2. 现状、故障或归属不清时用 `investigation` 沿真实入口追查。技能编写或修改按 `authoring-a-skill` 及中心仓的团队 `skill-creator`。提问没有说清方法或验收时用 `--skill sharpen` 保持范围并加深，记录取证材料与客观通过条件。可由实验解决的选择用 `prototype`，在与生产源码隔离的试验目录观察实际结果。跨域、多阶段、无人值守或无合适专门 PLAY 的工作用 `--skill figure-it-out`，先写下可证伪目标、规模、风险和按证据推进的阶段。按本次问题需要选用，范围清楚时直接选实施 PLAY。
3. 纯调查交付带证据的结论或推荐，到此收尾。调查确认有改动需求时，仅在原授权覆盖时切回实施 PLAY。缺陷选 `bug-fix`，新增或改变行为选 `feature`，等行为重整选 `refactoring`。性能等专门任务按固定版本目录匹配。实施前读取选定 PLAY 或 `figure-it-out` 的原文，将原步骤加入本次待办。实验能解决的实施取舍按 P-Stack 证据落定，实验无法决定且影响产品方向、范围或偏好的选择交用户。已有授权覆盖的可逆工作照原 PLAY 推进。
4. 恢复时沿用同一任务登记的 PLAY 与版本，从首个缺少证据的步骤接上。没有既有登记时，待范围、授权和 DoD 明确且任务认领后，向 `result.coding_pathway_selection` 写入 `playbook`（短名）、`source_revision`（上游完整 SHA）、`intent`（文本）、`acceptance`（逐条 DoD 原文）、`actor`（任务 owner）并读回。在无已知任务的会话里，完成下方归位后再写这份记录。固定版本读取失败时保留具体错误，恢复后用同一来源继续。

PLAY 引用的 P-Stack 原则或支持技能用同一脚本 `--skill <名称>` 读取，引用的参考文档用 `--reference <名称>`。按已选 PLAY 及授权决定是否委派。委派时用 `--worker` 取同版本 Worker 规则，保存后把绝对路径传给子 Agent。PLAY 指向上游脚本时用 `--script <相对路径>` 读取固定版本。Cursor 专属工具按其职责使用当前客户端可用的等效入口，保留实际模型、执行者和验证证据。

## 第零步 Phase 2：按路径按需查上下文

涉及组织与业务层级时，先按 `../tree/SKILL.md` Step 0 核实生产连接、实体表和父子关系。
六层为 areas → value_streams → capabilities → workflows → activities → steps。
journeys 是兼容视图；journey_features 与 golden_paths 的历史/提案记录不作为当前树。
本节以下保留的旧机器字段仅用于核对相应开发任务或提案，不得据其推断业务层级。

### 路径 A（Bug）— 六层真树 + 任务上下文

```bash
# 按 tree Step 0 读取六层真表；接口回退查全分页并按 kind 区分价值流/能力
curl -s "localhost:5221/api/brain/issues?limit=20"
curl -s -X POST "localhost:5221/api/brain/decisions/match" \
  -H "Content-Type: application/json" -d "{\"prd\": \"<用户描述关键词>\"}"
```

### 路径 B（小改动）— 六层真树 + 任务上下文

```bash
# 按 tree Step 0 读取六层真表；接口回退查全分页并按 kind 区分价值流/能力
curl -s -X POST "localhost:5221/api/brain/decisions/match" \
  -H "Content-Type: application/json" -d "{\"prd\": \"<用户描述关键词>\"}"
curl -s "localhost:5221/api/brain/tasks?status=in_progress&limit=20"
```

### 路径 C（大功能）— 按 P-Stack 取证

```bash
# 1: 六层业务树按 tree Step 0；journey_features 仅供历史提案回溯
# 按 tree Step 0 读取六层真表；接口回退查全分页并按 kind 区分价值流/能力
curl -s "localhost:5221/api/brain/journey_features?limit=50"

# 2: 进行中任务
curl -s "localhost:5221/api/brain/tasks?status=in_progress&limit=20"

# 3: 普通编码 Agent 任务
curl -s "localhost:5221/api/brain/tasks?task_type=codex_dev&limit=20"

# 4: 历史决策匹配
curl -s -X POST "localhost:5221/api/brain/decisions/match" \
  -H "Content-Type: application/json" -d "{\"prd\": \"<用户描述关键词>\"}"
```

涉及 API、数据结构、历史问题、测试或产品目标时，按已选 PLAY 查对应的真实入口、现有证据和登记。

---

## Phase 2.5：GitHub 撞车检查（三条路径都必做，PrepPRD 前）

**背景**：Brain 的 tasks/decisions 查询只能看到"这个系统知道的工作"，看不到"另一个并发 session 已经手动开了分支在改"。2026-07-09 曾出现同一个 PRD（补齐 journey_id 写入）被 4 个独立 session 各自实现一遍，产出 4 个内容几乎相同的 PR，其中 3 个还各自和 main 产生冲突——纯靠 Brain 查询查不出这种撞车，必须直接问 GitHub。

**动作**（从用户描述提炼 2-3 个关键词）：

```bash
gh pr list --search "<关键词>" --state open --json number,title,url,createdAt,statusCheckRollup
```

**分支处理**：

- **查到语义相近的 open PR，且它 CI 全绿或接近可合并** → 不要另起一份实现。改为"认领"这个已有 PR：切到它的分支，把它推向合并（解冲突 / 补测试 / 等 CI），完成后正常收尾。这比重新实现快，也不会再制造一份要被人工发现和清理的重复劳动。
- **查到语义相近且停滞的 open PR** → 核实当前 owner、实际失败和可复用产物，优先在有授权的原 PR 上修复。确需另开时记录对现有工作的引用和依据，由有权限的 owner 处理重复 PR。
- **没查到** → 正常往下走。

这一步的价值在动手写代码**之前**兑现——写完才发现撞车，返工成本已经付了；写之前查一遍，几秒钟的事。

---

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

### 步骤 0（大功能涉及用户流程时）：比对已有能力，记录 Golden Path

涉及用户流程的路径 C 在写 PrepPRD 前，基于已选 PLAY 查到的真实入口和业务树完成以下核对。基础设施、工具链或跨域迁移使用实际开发者入口和验收证据。

1. **确定本次坐标**：按 tree Step 0 找到部门 · 价值流 · 能力 · 流程，分别保留实体 ID；不能以混合 journeys 响应替代判层。

2. **核对已有能力**：查 capabilities 及其 workflows 的真实状态和交付证据；journey_features 只作历史提案参考，不代表当前能力全集。

3. **提炼本次改动**：按 tree 判定是在已有能力下加流程、Activity、Step，还是新增能力；再映射开发任务所需的兼容字段。

4. **提炼 Golden Path**，补全用户没说出口的隐含步骤，格式：

   ```
   已有（✅ 不动）：
   - ✅ [Ability/Feature 名] — [当前状态]

   本次新增/推进（➕ 本 sprint 范围）：
   - ➕ [Ability/Feature 名] — [计划厚度/目标]

   建议 Golden Path（用户视角，不写系统组件，单线性步骤序列）：
   Step 1: [谁] [做了什么操作] → 系统 [可观察响应] → [下一状态]
   Step 2: [下一步操作] → 系统 [可观察响应] → [下一状态]
   Step 3: ...（到出口）
   （可选补充：首次/日常差异、出错恢复——出错场景至少一条 [用户如何知道出错] → [用户如何恢复]）
   ```

   提炼规则：
   - 写"用户操作"，不写"系统组件"（❌ "建 check-health.js" ✅ "用户点'抖音登录'"）
   - 必须覆盖异常场景：掉线了 → 用户怎么知道 → 用户怎么恢复

5. 在已选 PLAY 的规格或阶段计划中记录草稿，并沿真实入口补齐边界和异常路径。需要产品选择时呈现可观察的取舍。

---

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

> 用户被 ⚠️ 判定点请教后给出了不同于 AI 所选的方法 → 写库时所选方法用用户的，reason 加 `用户纠正`；被用户明确❌过的判定方法按 e035dad8 第④条走 Invariant Gate 升铁律（另一条 category=invariant，不在此处写）。Brain API 不可用时跳过，不阻塞。路径 A/B/C 均在此处写入已确认的判定点，并把记录 ID 放进 PrepPRD；路径 C 已不调用旧 harness reviewer，不再等待旧 Step 5 回填，后续评审引用记录 ID 避免重复。

> 🔁 **闭环**：生产里新发现的坑（用户吐槽 / 事故）→ 提炼成一条铁律写回登记表（`POST /decisions category=invariant`）→ 下次取证时读取并落实。这是让系统越跑越聪明、同类坑不再踩第二次的机制。

---

### ⚠️ 步骤 2（大功能必做）：核对前置工作

**Golden Path 和 GP 锚点核对后、PrepPRD 写作前，必须完成此步。**

从 Golden Path 推断本次 sprint 需要哪些外部依赖，逐条核对：

| 前置类型 | 检查方式 | 未到位怎么办 |
|---|---|---|
| API Key / 凭据 | `source ~/.credentials/<service>.env` 能读到变量，或确认 GHA Secrets 名称已配 | 停下来问用户要 |
| 用户本地脚本 | 路径存在且文件非空（`ls -la <path>`）| 让用户提供路径或上传到 repo |
| 测试 fixture（视频/图片/数据）| 文件存在且大小合理（`ls -lh <path>`）| 让用户提供，或用 ffmpeg 合成最小合法素材 |
| 外部服务接入 | API 端点、鉴权方式、示例 curl 已知 | 问用户要文档 |
| **GP 锚点**（GP-Anchor Enforcement，仅当前仓库根目录存在 `product-map/generated/product-map.json` 时适用）| `jq --arg line "<line_id>" --arg gp "<gp_id>" '[.golden_paths[] \| select(.line_id==$line and .id==$gp)] \| length' product-map/generated/product-map.json` 结果 ≥1 | 不存在该文件（第三方仓库如 cecelia）→ 跳过本项，PrepPRD 里记一行 `gp-anchor: skipped (product-map.json not found, non-zenithjoy-workspace repo)`；文件存在但推断不出锚点或 id 查无 → 停下来问用户"这个功能该挂哪条 GP，还是走 `none(backlog)`"，不开工 |

**前置工作全部到位后继续写 PrepPRD。** 有未满足项时先在授权范围内补齐，确实依赖用户权限或决定时只交待办事项。

> 唯一例外：用户主动说"只要 thin 骨架、不验真实行为" → 可继续，但 PrepPRD 验收标准里**禁止写** ffprobe / 真实 API 输出 / 真实文件等无法达到的条件，只能写 API schema / 服务启动 / 路由响应。

---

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

### 大功能 PrepPRD（Harness）

> ⛔ 写之前必须完成步骤 2（前置工作核对），禁止在"前置工作"栏保留任何未确认的 `[ ]` 空白项。

```markdown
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
```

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

从已选 PLAY 的下一步继续。在原授权和仓库规则内，按 P-Stack 的 `opening-a-pr`、`babysit` 和 `shipping` 原文完成开 PR、看护与合并。用 `engine-ship` 将合并前已验证的原 DoD 绑定到实际候选，读回 `coding_pathway_stage_verification`，再按同 release 的 `engine-pr-watchdog` 观察指定 PR 与完整候选提交。

看护交回 `MERGE_READY` 后，原任务执行者按 `shipping` 核对同一提交的独立评审、准入与最新基线。Workspace 的交付先核对同一候选的独立签名和当前基线回执，再由原任务执行者调用 `gh pr merge --repo "$REPO" "$PR_NUMBER" --squash --match-head-commit "$EXPECTED_HEAD"` 经现有仓库保护规则发起合并。Toonflow 经受保护合并服务执行，沿用 `engine-ship` 为这一候选登记的交付入口。其余允许原执行者发起合并的仓，在仓库保护规则内通过 `gh pr merge --repo "$REPO" "$PR_NUMBER" --squash --match-head-commit "$EXPECTED_HEAD"` 请求合并。同 release 用 `WATCHDOG_PHASE=terminal` 观察实际终态，验证后再按仓库规则结单和回收本任务分支。
还有合并后验收时保留原任务，按实际受保护验收入口补齐原 DoD，读回 `coding_pathway_verification` 后再结单。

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

## 三条执行路径

### 路径 A：Bug

用户实际拍板修法时，PrepPRD 落地后用下列命令记录决定：

```bash
# ⚠️ 原样复制，禁止把 category 改成 type（type 字段被 Brain API 忽略）
curl -s -X POST localhost:5221/api/brain/strategic-decisions \
  -H "Content-Type: application/json" \
  -d "{\"topic\":\"<bug 根因简述>\",\"decision\":\"[修法摘要]\",\"reason\":\"[根因]\",\"made_by\":\"user\",\"author\":\"user\",\"category\":\"bug-fix\"}"
```

> Brain API 不可用时跳过。

执行已登记 PLAY 的复现、定位、最小修复和原场景复验。按 PrepPRD 所述的本仓入口隔离变更，通过 PR、engine-ship 和 engine-pr-watchdog 完成交付。

> **终态 handoff**（decisions cf998025）：engine-pr-watchdog 按真实 PR 终态和完整验收结果写入
> `tasks.result.handoff`。合并后仍有原 DoD 待验时保留任务进行中。无下一步时写「完成，无下一步」。

---

### 路径 B：小改动

#### B0：当前会话开发

小改动按已登记的 PLAY 执行，通过本仓工作树 → PR → engine-ship → engine-pr-watchdog 接力链。建单只完成任务登记，继续实现、验证和交付，不能以返回 task id 代替完成。

旧 coding workflow runner、new-task.mjs 及其自动编排已退役，不再调用。用户授权将编码任务交给 Agent 时仍可使用普通 `codex_dev` 派发；它不启动旧 runner，也不替代任务归位、claim、验收及交接。

---

用户实际拍板改动方向时，PrepPRD 落地后用下列命令记录决定：

```bash
# ⚠️ 原样复制，禁止把 category 改成 type（type 字段被 Brain API 忽略）
curl -s -X POST localhost:5221/api/brain/strategic-decisions \
  -H "Content-Type: application/json" \
  -d "{\"topic\":\"<改动方向简述>\",\"decision\":\"[改动摘要]\",\"reason\":\"[原因]\",\"made_by\":\"user\",\"author\":\"user\",\"category\":\"small-change\"}"
```

> Brain API 不可用时跳过。

完成隔离后从原 PLAY 的下一步实施和验证。通过现有 engine-ship 与 engine-pr-watchdog 交付。仓库要求的测试策略、回归测试顺序和 CI 门禁继续执行。

> **终态 handoff**：与路径 A 共用 engine-pr-watchdog 的原候选核验和完整验收规则。

**smoke.sh 强制（feat: 类 PR）：**
- ZenithJoy：必须有 `.github/workflows/scripts/smoke/<feature>-smoke.sh`
- CI smoke job 必须通过才能 merge

---

### 路径 C：大功能（有头 /dev）

用户实际拍板功能方向时，PrepPRD 落地后用下列命令记录决定：

```bash
# ⚠️ 原样复制，禁止把 category 改成 type（type 字段被 Brain API 忽略）
curl -s -X POST localhost:5221/api/brain/strategic-decisions \
  -H "Content-Type: application/json" \
  -d "{\"topic\":\"<功能方向简述>\",\"decision\":\"[功能方向摘要]\",\"reason\":\"[为什么做]\",\"made_by\":\"user\",\"author\":\"user\",\"category\":\"feature\"}"
```

> Brain API 不可用时跳过。

业务树先按 `tree` 判层，再按 `db-update` 核实现行实体写入路由；已有实体直接复用。旧 `add-feature.js` / `journey_features` 仅用于明确指定的历史 Ability/Feature 对象维护，不属于路径 C 的建单步骤，也不创建六层 capabilities。

路径 C 的 P-Stack 选择沿用 Phase 1 的判据。由 `feature` 主导边界明确的行为变更，由 `figure-it-out` 组织跨域、多阶段或无人值守的工作。按原流程写出设计、验收和分工依据。需要多棒时按可独立验证交付拆解，挂同一 project，保留 parent_task_id / sequence_no 与 handoff，每棒完成后读回实际产出。已有 task 直接复用。

按 PrepPRD 所述入口隔离工作目录（Cecelia 使用 engine-worktree），按已登记的 PLAY 实现与验收，再走 PR → engine-ship → engine-pr-watchdog；只有 CI 与真实效果确认后才写完成。旧自动开发编排不再点火。普通 `codex_dev` 编码 Agent 派发能力保留，执行者仍须遵循同样的任务、分支、PR和验收规则。

有头建单前，核对真实目标仓绝对路径、origin、cp-* 分支名和基准完整 SHA。repo_hint / map_scope_hint 必须取目标仓实际的权威登记，change_kind 按事实选择。响应内部路由字段由 Brain 填写。三条路径共用下面的有头建单示例，按实际项目填写 project_id，独立任务保留 null。示例使用 ZenithJoy Workspace，执行时按已核实的仓库调整 origin 和 repo_hint。提交实际描述时用 JSON 序列化原话和上下文。创建成功即 claim：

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

---

## Walking Skeleton 概念（历史对象维护参考）

此节保留旧能力轴术语和历史对象命令。当前业务树与开发归属按上方的 `tree` 和 Phase 2.6 核实。

### 层级结构（能力轴 5 层，decision 13013a49）

```
L1 领域 Journey — 端到端价值闭环（journeys 表）
  └── L2 子领域 Ability Group — 客户视角的流程分组（journey_features.group 字段）
        └── L3 Golden Path = Ability = function — 客户价值 workflow（journey_features 表 kind=ability）
              └── L4 step — 这条 Golden Path 的有序 step（golden_path 表 303，owner_task_id/order_no/feature_id）
                    · L5 Feature — 使能件（登录/下载/cookie/保活，journey_features 表 kind=feature，经 step 挂 L4）
```

- **Golden Path = Ability = function** = 客户为之而来的价值 workflow（发抖音视频、被动回复）；判据：独立触发 + 独立交付一个客户可见结果 + 独立可验收，三问全 yes。它就是 L3，不是"Ability+Feature 的横切组合"。
- **step** = 这条 Golden Path 内部的有序阶段（L4，golden_path 表 303）；每个 step 指向一个/多个 Feature。
- **Feature** = 使能件，客户不为它来（登录/下载/cookie/保活），经 step 挂到 L4。
- **thickness / maturity** = 深度轴（thin→mature），与 step 清单（广度轴）分开记。

Ability 判断：能对客户说"我们现在支持 [Ability名] 了"吗？
- "我们支持抖音发布了" ✅ → Ability
- "我们支持视频格式了" ❌ → 太细，是 Feature
- "我们支持发布了" ❌ → 太粗，是 Phase

### Journey Type

| Type | 场景 |
|---|---|
| `user_facing` | 终端客户用的路径 |
| `autonomous` | 系统自己跑、客户无感 |
| `dev_pipeline` | CI/CD/部署等开发者路径 |
| `agent_remote` | 远程 agent 跑的路径 |

### Feature 厚度

thin → medium → thick → mature

**加厚纪律 — 先减肥再增肌（两段式 commit）：**
1. `remove old <thickness> implementation`
2. `implement <new-thickness>`

升级标准：
- thin → medium：真实数据替代 mock + 基本错误处理
- medium → thick：核心场景完整 + UI 可面客户
- thick → mature：边界覆盖 + 监控告警就位

### 5 个管理动作

```bash
# init journey
node ~/.claude/skills/dev/scripts/init-journey.js \
  --name "客户首次成功路径" --area "ZenithJoy" --type "user_facing" \
  --description "..." --e2e-path "..." --steps "注册|画像|发布"

# add ability/feature（默认 thin，执行前语义查重）
node ~/.claude/skills/dev/scripts/add-feature.js \
  --name "<feature_name>" --journey-id "<id>" --thickness "thin" --area "<area>"

# thicken（必填 replaces_old_thin）
node ~/.claude/skills/dev/scripts/thicken.js \
  --feature-id "<id>" --to "medium" --reason "..." \
  --replaces-old-thin "path/to/old/mock.ts"

# status
node ~/.claude/skills/dev/scripts/status.js --area "ZenithJoy"
```

### 6 条铁律

1. 任何"加 ability/feature"必须先回答"挂哪条 Journey"
2. 新 Ability/Feature 默认 thin，不允许跳级
3. Maturity 不允许跳级（skeleton 没到不能升 mvp）
4. Journey 第一刀只贯穿不加厚
5. 加厚要靠真实反馈
6. 加厚必须先减肥再增肌

---

## Harness Pipeline 定义

> **已废弃（2026-10-12）**：下述旧 harness 编排（planner → GAN → generator → evaluator → report，task_type=harness_initiative）已不再无头派发，仅留作历史参考；旧 coding_workflow runner 同样已退役；当前路径 C 按上方有头 /dev 执行。有头 /dev 的记账与收尾链保持有效。

### Run 固定结构

```
点火 → Planner（PRD）→ GAN（合同）→ Generator（1 WS）→ Evaluator（pre-merge 验证）→ Report
```

- 1 Sprint = 1 Generator = 1 PR（无 WS 拆分概念）
- Planner 只写 PRD（What），不拆任务
- GAN 结束后 Proposer 输出 task-plan.json（始终只有 ws1 一个任务）

### 多角色检测

发现"客户端 + 管理端"混合 → 提示拆成两条 Journey。

### 语义查重

用户提到 Ability 名 → 先查 journey_features catalog（`GET /api/brain/journey_features`），语义相近必须复用引用，不直接新建。

### Planner 决策逻辑

```
骨架未通 → 补全 thin Abilities（横向贯穿优先）
骨架已通 → 选优先级最高的 Ability 升厚
需横向扩展 → 新建下一个 Ability 的 thin 骨架
```

PRD 里的 Ability/Feature 必须来自 `journey_features` 表，引用 `feature_id`，禁止凭空创造。

### Run 验收标准

1. Final E2E PASS
2. 该 Sprint 对应的唯一 PR 已 merged
3. Brain `journey_features` 表 thickness 已回写
4. Notion 已同步

---

## Notion DB ID 速查

| 表 | Notion DB ID |
|---|---|
| AI Journey | `358c40c2-ba63-8148-bde7-e313d789931a` |
| AI Steps | `369c40c2-ba63-812c-9f35-e7e43db25014` |
| Journey-Step 连接表 | `369c40c2-ba63-81e2-b95a-e5e3d0592676` |
| AI Feature | `358c40c2-ba63-81e3-96c5-d762b3d34dff` |
| Skill Registry | `353c40c2-ba63-81bf-ae3e-f0e6fa3753d7` |
| API Registry | `365c40c2-ba63-81a3-9060-fcef565e5291` |
| DB Schema Registry | `365c40c2-ba63-8181-9a57-ed760fd68ba3` |
| Tests Registry | `365c40c2-ba63-8164-8037-eb72e713809e` |
| Issues | `a17c40c2-ba63-82fb-9888-8152cefe29ec` |
| AI Notes（Decision）| `185c40c2-ba63-828c-973f-81a9c4582cd6`（Type=Decision）|
| Goals（Objectives）| `29ec40c2-ba63-8301-99c1-8110bfd84d9b` |
| Key Results | `684c40c2-ba63-83a7-b6ba-8161f110a18c` |

凭据：`source ~/.credentials/1password.env && export OP_SERVICE_ACCOUNT_TOKEN && NOTION_KEY=$(op item get "Notion" --vault CS --fields credential --reveal | tr -d '"')`

## 触发范围与原运行约束

已知任务先核对执行权 → 保留原话和上下文 → 固定 P-Stack 取证并选择 PLAY → 查重 → 范围明确后归位登记并认领 → 核实现有门禁与授权 → 落地 PrepPRD 并按原 PLAY 执行、验收和交付。
