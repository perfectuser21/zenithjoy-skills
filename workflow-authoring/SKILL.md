---
name: workflow-authoring
metadata:
  version: "1.1.17"
description: 创建、评估或优化某个活动（Activity）、工作流（Workflow）、技能（Skill）或 Skill 专用脚本（Script）本身时先用此入口，即使点名具体业务活动。支持只读评估、改前改后对比、创建后必评，以及创建、注册或更新工作流和固化已跑通的做法。也处理研发版本发布和回退核对、退役影响、质量巡检、案例沉淀与复用成本分析。仅执行业务、核验一次交件或概念问答不触发。
---

# 创建与更新工作流

业务主 Agent 每次只接一个 Workflow。主文先列目标、活动顺序、每步交件和关键核验，再说明失败分支、收尾及交回 Brain 的方式。子 Agent 只取当前 Activity 的方法和所需输入，不在业务线程加载管理技能。调度、唤醒和下一张单由既有宿主负责。

改版时将现场恢复的原件交 002 核对方法是否已沉淀，按[历史覆盖矩阵](cycle.md#历史覆盖矩阵)查缺失交件和动作状态。先修最早偏离处。跨活动或跨工作流时，用同一对象从下游实际查询倒查上游交件、持久行和子 Agent 能读到的方法。按原合同核字段名称、层级、来源和版本。隔离回放时，两个子 Agent 各看自己实际收到的材料。题目不提示字段、路径或答案。让上游自行交件，下游原样接收，换一个原件名再跑。只改一项归属或移走引用，区分没结果、读不到和已写入缺回执。已生效的动作只读回。拆分附件时，用消费端实际入口读取分发包。只读主文的解析器须能从主文直接取得原有章节，不能用拼接附件的测试替它验证。再按需读取附件，核对实际方法、交接和核验位置。

001–004 是[管理职责](eval.md)，factory 用两位[研发场景](cycle.md#研发场景)，旧 cycle.mjs 的位置参数只用于旧调用。原主 Agent 按交付对象选路一次，已有计划沿用原单。故障修复时先保留[原例和预期](cycle.md#故障回放)，再取独立新例。001 先[冻结](cycle.md#原单冻结与恢复)步骤、核验绑定和可复用动作。只评估只报告。创建或改版按[回执动作](cycle.md#原主-agent-跟进)补证或退修，由原主组织独立盲测并复跑原计划。

复评通过按[从研发到交付](cycle.md#从研发到交付)核对验收范围。改这四个管理技能本身时，按原授权合并和同步，逐端取得 004 独立读回并复跑原判据，回写原单并确认 completed、无待验项。仅明确要求且已授权正式登记时才走下列六阶段。

这是一个六骨干活动的管理 workflow。你是当前对话的执行者，按服务器返回的阶段连续执行；Skill 及其专用脚本由 00 系列直接研发，仅通用程序改动交团队 `/dev` 按原版 P-Stack 执行，完成后回原计划。Brain 保存任务、阶段和证据，禁止另建 Notion／飞书任务账或直接修改数据库。不要仅创建六个任务就宣称流程可运行。

跨运行复盘先按[历史覆盖矩阵](cycle.md#历史覆盖矩阵)冻结本次纳入范围，逐条对照执行回执和 Brain 结算。同时查原生动作账，结算不一致或有未决认领时交原主逐项核证，排除出成功样本。按最早偏离追查活动和所有使用方，保留完成对照、待复核和缺证样本。涉及恢复时先[核对原单余量](cycle.md#原单恢复核查)，不得从评估结果自行派发。把已证实反例交 003，复验前后使用同一批原件。

001 在组装和分支回放时列出[核验位置](cycle.md#核验位置与实跑证据)，从实际发布包逐项读回 004 绑定，隔离执行后核对每个位置的独立原件。只生成计划或整链回放 PASS 均不能代替研发验收。

同一共享 Activity 可以在一个 Workflow 内出现多次。每处有独立实例名、输入映射、交件和核验回执。Step 只指 Activity 内部步骤。按[共享活动引用](cycle.md#共享活动引用)设计关键决策和最终交付的核验范围，区分普通检查和独立 Activity。

创建时冻结实际入口和收尾要求。发布前按[整单回放](cycle.md#发布前整单回放)复核目标端配置与消费者读回。

001 负责整单组装（orchestration / package）。先从最终交件倒推验收。把每单可变的参数、来源和允许范围与固定约束分开，沿依赖顺序标明谁提供输入、交给谁、哪里读回、失败时停哪些下游。比如清理短码，原文从 `$input.text` 传给 trim，upper 只取 `$activity.trim.text`，交回大写短码。换原文沿用流程，要求保留首尾空格就须重审 trim 和验收。

研发固定重复任务时，先按[整段复用](audit.md#整段复用)冻结每段从输入到交件的连续动作、判断边界和原单整单 Token 降幅目标（通常 95%–99%）。由 Agent 选用并发起整段脚本，正常路径只收结果和原件指针。遇异常交 Agent 查证、修复、复验。

按[回执复用](../workflow-verification/SKILL.md#回执复用)确定验收范围。以下是正式登记流程。

在 reuse 盘点触发，研发前按[执行清单](audit.md)冻结完整步骤、脚本机会、已有版本及整单对照口径。交[002](../activity-authoring/SKILL.md)确认活动合同，缺实现回 build。自动推进前须在提交 compose 前取得隔离对照。

按本次冻结定义核对执行端实际 Agent 绑定与整单活动。相同 workflow_key 的不同版本分别核对，禁止合并活动集合。

001 只组织一次整单对照。单项交件沿用[同次核验回执](../workflow-verification/SKILL.md#回执复用)。独立运行 compose 或 replay 都重新查验全套样例。一次 replay 内只复用本轮组装已通过且原件一致的样例，仍检查连线、整链原件和终点。

verify 提交前由[独立研发评估](../skill-evaluator/SKILL.md)核对整单复跑、演练和成本。register 后用新登记快照复查清单，沿用同版同口径的有效原件，不重做业务动作。缺证、重复默认、无人管理、版本偏差或未满足上述验收范围的成本要求均停验，差错交[003](../workflow-improvement/SKILL.md)复盘。登记结果未知只查原回执。

## 调用入口

正式登记时使用此入口。复用本会话已有请求身份；后续补充、重试和恢复沿用同一 task_id。只追问实际缺少的目标或验收条件，已有授权持续有效。

在本机终端直接用 Node.js 22+ 运行本技能的 `scripts/client.mjs`。`CECELIA_API_BASE_URL` 默认指向 `http://localhost:5221/api/brain`。调用敏感 API 时按组织凭据规则从 1Password 将 `CECELIA_INTERNAL_TOKEN` 注入环境，绝不把凭据写入 JSON、输出或命令参数。执行前检查本机脚本和请求文件可读、Brain API 可达。若失败，先核对执行主机、文件路径和 API 地址。

将请求保存为 JSON，再调用：

```text
node <本skill绝对路径>/scripts/client.mjs start --request <请求JSON绝对路径>
node <本skill绝对路径>/scripts/client.mjs status --task-id <返回的task_id>
node <本skill绝对路径>/scripts/client.mjs submit --task-id <task_id> --stage <当前阶段> --output <阶段输出JSON绝对路径>
```

请求字段：`request_key`（当前入站消息稳定ID，仅字母数字及`_.:-`）、`operation`（create/update）、`goal`、`actor`（当前实际执行者）。更新还须 `workflow_id`、`expected_version`（当前工作流版本，如`1.0.0`）。新建任务时脚本写入 `payload.source=workflow-authoring`，保留稳定的 `source_id=workflow-authoring:<request_key>`。只有取得真实 task_id 才继续。

恢复旧单时先用 `status` 查看阶段。若已有任务但初始化中断，用原请求执行 `start --request <原请求JSON绝对路径> --task-id <原task_id>`。沿用原任务身份和历史来源，不重建任务或改写来源。

## 六个骨干活动

活动交接时按合同把对应步骤的真实产物保存为引用。定义摘要取自该次组装结果，登记后另读回核对。下表末列只用于提交给服务器，勿把提交参数当成产物。

| 阶段 | 执行工作 | 提交的输出 |
|---|---|---|
| <a id="intake"></a>intake · 理解需求 | 明确目标、输入输出、验收、所属现有能力。已有成功任务可作证据；更新时读取现状 | `goal`、`inputs`字符串数组、`outputs`字符串数组、`acceptance`非空字符串数组、`capability_id`；更新加`workflow_id` |
| <a id="reuse"></a>reuse · 查目录复用 | 阅读服务器在 intake 后保存的完整`state.catalog`。比较输入输出、环境、权限、合同和版本；名字相似只算候选 | `search_terms`非空字符串数组；`candidates:[{kind:skill/activity/workflow,id,decision:reuse/adapt/reject,reason}]`；无候选时加`no_match_reason` |
| <a id="compose"></a>compose · 确定组装方案 | 形成有序活动、具体实现、调用入口和每活动验收。采用skill可复用实现；共享activity用原UUID及合同摘要 | `definition`，格式见下一节 |
| <a id="build"></a>build · 补齐能力 | 纯复用则核对实际入口。缺 Skill 或专用脚本由 00 系列补齐，缺共享底座能力才交 `/dev`。按仓库要求走 PR、CI 与实际验收；禁止直接改生产或绕过门禁 | `implementation_task_ids`数组、`reuse_only`布尔值、`evidence_refs`非空数组；实施任务必须真实completed |
| <a id="verify"></a>verify · 整链验证 | 调用实际入口验证组合和全部活动，保存真实产出。独立验证任务写结构化回执；不得以目录active、脚本exit 0或自己说成功代替 | `validation_task_id`（已完成且与管理任务不同） |
| <a id="register"></a>register · 正式登记 | 提交空对象，由服务器检查证据、版本、引用，事务登记并回读 | `{}`；使用服务器返回的真实workflow_id和activity_ids |

每次提交成功后，读取`state.stage`，直接执行下一活动。阶段失败不推进；修复缺失证据后重交同阶段。登记网络中断先查状态再重试，不重做前五阶段。修订已冻结定义时新建管理请求，引用上一任务；原验证回执不能用于变更后的定义。

同一原因连续失败三次时保留阶段、证据和具体缺口，停止自动重试并报告；没有新证据不循环提交。收到用户补充或依赖完成后，用原task_id恢复。实施子任务通过 `parent_task_id` 关联原单。

## 隔离更新与回放

- 目录中只有两段的旧版本（如 `1.0`）必须按原字符串、流程 UUID 和 key 唯一匹配。只在比较时补零，新候选须为更高的三段版本。保留 definition.baseline，按含基线的定义计算回放指纹。Brain 要求三段原始版本时停在隔离候选，禁止改写 expected_version、重建身份或提交登记。
- 共享活动须为 active。另取可信的冻结版本原件放入本地 catalog.activity_versions，核对 id、activity_id、payload.activity_id、payload.contract 与 contract_sha256。普通目录缺版本时报告缺口。禁止从待验包反填原件或自动启用 planned。
- 写入、计费、发送由[活动入口](../activity-authoring/SKILL.md)草拟并逐项验证。作用试跑由核验者另在本地 state.catalog.readbacks 按活动键、样例单号两级索引提供完整读回，禁止从 packages 复制。串行 replay 另核对 originals.json 中的步骤读回，作用步骤可写与合同一致的 action。含作用或两段基线的结果标记 formal_release=false，只能在同版中心仓隔离回放。禁止剥离标记、提交 Brain 或用模拟 PASS 作正式验收。正式执行、查重存储、授权与补偿仍由业务系统负责。

## 创建时先画依赖，按动作验证

空集或提前结束涉及核验时，按[分支回放](cycle.md#分支回放)核对实载路线。

在 compose 前逐项列出依赖、分支条件、产生费用或写入的位置和每个业务终点。需要并行、条件或部分完成时，先按[可运行样例](tests/local.mjs)在同发行中心仓根目录执行 `node workflow-authoring/tests/local.mjs`。用 `node --test workflow-authoring/tests/authoring.test.mjs` 复核拦截和兼容性。

调用 [simulate](scripts/local.mjs) 时传 plan、order、run、observe，含作用节点时另传 readbacks，只用可信的本地模拟函数。函数在当前进程运行，没有权限隔离，禁止连接真实写入、付费或发送入口。

- plan.steps 的每项含[活动契约](../activity-authoring/SKILL.md) contract、执行者 actor、操作数据源 origin、直接依赖键数组 needs、动作 action。空依赖并行，全部依赖成功后才执行下游。可选 when 用 path 读取原单或直接上游布尔字段，与 equals 比较，不符则连同依赖它的步骤跳过。plan.ends 列出所有业务终点，至少覆盖全部末端。可选分支需单独设终点，避免跳过必需交件。
- order 固定单号 id、输入 input、输入来源 source 和独立业务方事前保存的 goals。普通 read 只查字段。cost、write、send 在读取作用交件前核对输入，每个终点在动作后核对输出。按 `活动键/cost`、`活动键/write`、`活动键/send` 或 `活动键/end` 提供目标，写 actor、source、ref、关键字段约束 target 和取证来源 via。target 只列业务要求的字段。逐字段精确比较，集合先规范化。
- action 必须与 contract.side_effects 对应。none 只配 read。原来用 none 模拟 cost 或 write 的计划须补齐作用合同和证据。按[隔离样例](tests/effects.mjs)在 order.packets 下按活动键保存作用原件包，输入须与直接上游一致。核验者向 simulate 另传 readbacks，按活动键提供从指定上游独立取得的完整读回，禁止从 packets 复制。作用节点只核对包，不调用 run。缺证或结果未知只查证，不重发。
- 仅 read 使用 run(key,input)，返回 actor、output 和唯一原件 ref。observe(tag,id) 从独立来源返回 tag、id、actor、source、ref 和完整 value。取证人、目标提供者须彼此独立，且均独立于设计者和执行者。来源按真实上游统一标识，别名、同源副本和执行者自报均不能作独立证据。先核实身份、来源、版本与时效，脚本只比对声明。
- 主 Agent 只收状态、下一步和原件指针。PASS 保留交件，SKIP 记录跳过，PARTIAL 保留已核实终点并暂停异常链，STOP 停止。UNKNOWN 先查原件补证，FAIL 查差异。按契约确认未执行、仍授权且可幂等重试后才另行重试，禁止因缺证重发或重跑整单。

本地模拟始终 formal_release=false。Brain 六阶段和原只读串行接口照旧。若正式执行器未证明支持所需依赖、条件、并行或部分完成，在 compose 报告能力缺口，保留本地计划，禁止静默串行化、提交模拟结果代替正式验收或声称已上线。

## 由目标组装只读活动

更新或创建时只把本单目标、活动顺序、交件、关键核验、异常分支和收尾放进主编排。现场操作与脚本探针归对应活动，按需资料随包冻结。用 `node workflow-authoring/scripts/workflow-index.mjs 主技能路径` 对照改前、改后字数和越界行。逐项核实移出的规则能由执行者加载，不能靠删掉验收要求缩短正文。

主 Agent 从业务目标、触发条件、输入、独立预期、禁区和失败停点拆出可独立重跑的活动。目录比较覆盖已有流程、共享活动、Skill 的职责、来源、权限与版本。升级前查使用方并保留旧版本。默认仍按上表提交。以下命令从同一发行的中心仓根目录运行，旧消费者缺少脚本时报告版本缺口。

1. intake 和 reuse 后将 status 返回的完整状态保存为 state.json。plan.json 包含 workflow（下节定义去掉 activities，补 source.repo、runtime.transport、input_schema 和 output_schema）、有序 steps（逐项写 key、goal 和 input_mapping，共享实例另写 activity_key）及 output_mapping。连线只取 `$input.字段` 或 `$activity.上游key.字段`，最终输出只能取活动结果。
2. 初次用空对象作为 packages.json。运行 `node workflow-authoring/scripts/compose.mjs compose state.json plan.json packages.json`。逐项按 gaps 调用[创建与更新活动](../activity-authoring/SKILL.md)，优先交回已验证的复用包。候选编号仅用于查找，核实共享版本和合同再引用。共享包以 `activity_key` 为索引，多处引用只提供一份 `{spec,suite,runs}`。未指定时沿用 key。缺失文件或无权限时停在原单。补齐后重跑同一命令。仅正常三段基线或新建的只读流程，确认组装成功、无 gaps 且允许登记后，仅把结果中的 `{definition}` 作为 compose 的 --output 文件。另存 `verification_plan` 用于核对发布包，不改变 Brain 登记协议。保留独立验收包和原件，Brain 冻结来源文件要与定义去掉 source 后的内容一致。
3. 用隔离试跑的真实逐步原件运行 `node workflow-authoring/scripts/compose.mjs replay state.json plan.json packages.json trial.json originals.json`。trial.order 含 id、actor、ref、fingerprint（定义的 digest）、input、expected、source。steps 按 key 保存各活动同单 packet，readback 提供独立最终 output、来源、单号、指纹、执行者及指针。由独立核验人按[通用核验](../workflow-verification/SKILL.md)从获准来源另行导出 originals.json，按 order、delivery、readback、review 分组，每组为完整原件数组。包含整链原单和最终读回、各步骤原单、交件、读回及所需语义复核（judgment 或 review 均归 review）。禁止从 trial 复制或按包内指针取文件。程序按角色、ref 与全文比对，来源身份由核验人确认。历史包缺独立原件时不能取得 PASS。对正常、错交件、缺证和重跑分别核对预期。任一步错接、异常或整链不符时停止采信，查原件和影响范围后复验。主 Agent 默认只取结论、差异与证据指针，不改结论或授权。

### 显式测试资格

只在获准试跑、实现已就绪时，启动请求同时带上 `registration_protocol:"definition-freeze-v1"`、`assembly_mode:true`、`execution_protocol:"workflow-authoring-execution-v1"` 与 `validation_input` 对象。此模式提交 compose 会自动推进。先看 automatic，再查 status。服务端代管 build、verify 和 register，不手工重复提交。

- `node workflow-authoring/scripts/client.mjs plan --task-id <原单>` 只读检查装配计划和缺口。
- `node workflow-authoring/scripts/client.mjs advance --task-id <原单>` 请求服务器按现有状态推进。awaiting_execution 跟进返回的任务，取得新证据后再推进。result_pending 或网络中断只查原单和原任务，blocked 时报告 gaps。不要重复派发。
- completed 要读回 outputs.register.test_qualification 的 status、definition_sha256、proof_sha256 和 formal_release=false。保留原件并核对独立整链验收。这里仅有测试资格，禁止调用正式 finish。正式发布和启用另走原有授权。

### 本地复跑

以下命令仅用虚构目录和本地文本转换，不调用 Brain。样例文件只用于演示，不能提交为真实业务证据。

```bash
sample=$(mktemp -d)
node workflow-authoring/tests/example.mjs "$sample"
node activity-authoring/scripts/activity.mjs draft "$sample/spec.json"
node activity-authoring/scripts/activity.mjs verify "$sample/spec.json" "$sample/suite.json" "$sample/runs.json"
node activity-authoring/scripts/activity.mjs check "$sample/spec.json" "$sample/packet.json"
node workflow-authoring/scripts/compose.mjs compose "$sample/state.json" "$sample/plan.json" "$sample/packages.json"
node workflow-authoring/scripts/compose.mjs replay "$sample/state.json" "$sample/plan.json" "$sample/packages.json" "$sample/trial.json" "$sample/originals.json"
```

## 组装定义

涉及 RPA 时，在各活动的方法里写清本步读取范围、原件引用、候选编号的失效条件和补证办法。模型交给角色配置。主 Agent 按交件事件推进，按最早租约和截止预留恢复时间。验证时比较同条件下的成功数、耗时与每次成功成本。用实际读回判定完成，禁止为省上下文截断必要证据。 合并只读检查时仍须保留逐动作回执；总退出码不能证明每个动作成功。

`definition`必须包含：

- `key`：稳定英文标识；`name`：中文名称；`capability_id`：有父价值流的既有能力UUID。
- `channel`、`form`、`version`：渠道、执行形态和三段数字版本（例如`1.0.0`）。更新必须升版；回退到旧内容也发布新版本并重新验证。
- `source:{ref,revision}`：定义的仓库路径及固定commit/SHA256。禁止使用`main`或`latest`充当固定版本。
- `runtime:{skill_id,entrypoint}`：已登记的工作流技能及实际调用入口。逐项核实入口当前可用，旧登记不能证明执行器仍在运行。
- `activities:[{key,name,executor_kind,implementation,acceptance}]`：有序骨干活动。`executor_kind`为agent/code/human；`implementation:{kind,ref,version,skill_id?}`；kind为skill时必须引用真实skill_id；acceptance为非空字符串数组。
- 共享活动另带`reuse_activity_id`和`reuse_contract_sha256`，不得复制共享活动真身。共享引用底座未就绪时如实记录缺口。

compose返回`definition_sha256`。所有后续产出必须针对这个精确指纹。候选skill可以先按`planned`登记，发布前必须实际存在并转为active；引用需要变动时重新形成定义和验证。

本管理流程的 `scripts/self-definition.mjs` 仅用于复现已冻结的兼容定义。保留已登记的身份和版本，不把旧入口当作当前执行器。变更执行入口须按更新流程升版，针对新定义完成独立整链验收后才能重新登记。

### 001 原生登记升级

冻结升版时，在原生更新请求上加 `registration_protocol:"definition-freeze-v1"`，不启用自动装配或试跑协议。客户端从固定提交读取[六阶段定义](workflow.json)，核对原流程、六项活动及当前执行文件。授权和验收沿用本次管理任务及独立回执。已冻结的版本继续用同一协议，登记后核对冻结版本 ID 和目录来源。原有未冻结请求仍按原合同恢复。

内建 001 首次从 1.0.0 升至 1.1.0，后续按目录中的 1.1.x 递增补丁号，不覆盖旧版。先查原请求、权限和使用方。沿用原单、原能力、渠道和历史形态，更新入口为 Codex。reuse 选原工作流及六项活动 adapt、原技能 reuse。在与实际安装一致的固定中心仓 Git 根目录执行[四项本地评测](eval.md)。保持该提交直到收尾。

```bash
node workflow-authoring/scripts/client.mjs self-update --task-id "$TASK_ID" > new-definition.json
```

只在 compose 阶段向新文件输出定义。恢复时使用原单冻结提交，不能拿新提交续写旧定义。finish 从当前目录比对六项身份、顺序、版本和完整合同，漂移时核查最新登记，不重复发布。客户端从 Brain 读取管理任务和状态，逐项比对旧合同、来源、执行权及本机入口。禁止使用或修改隔离草案。核实原授权后按日常 submit 提交新文件。唯一写入声明是 register 的 Brain 原生事务，不授予业务写权限。build 仍需真实实施证据。verify 与 register 须读回独立任务和同指纹全链证据，另行核实验证者真实身份及证据来源。登记仍只交空对象。断线先查原单，有回执不重发，结果未明只查证。缺证、来源或版本不符即停。

## 验证回执

使用中央仓固定定义冻结登记时，独立验证者须在 `workflow_validation.authoring_task_id` 记录本次管理任务 UUID。相同提交的不同任务各自核对授权和回执。

独立验证任务沿用现有任务 API，填写 `result.workflow_validation`。下例适用于中央仓冻结登记。

```json
{
  "verdict": "PASS",
  "authoring_task_id": "本次登记的管理任务 UUID",
  "definition_sha256": "compose返回的精确指纹",
  "actor": "实际验证者",
  "activity_keys": ["所有实际验证过的活动key"],
  "evidence_refs": ["可回读的真实产出、运行或测试证据"]
}
```

失败写FAIL并保留证据。没有实际运行不得填PASS；输出质量需要人工判断时记录具体待判断项，不能由名称匹配推导成功。测试夹具证明机制，不证明客户业务已成功。

## 收尾和恢复

仅正式登记在服务器返回`state.stage=completed`且`outputs.register.readback_verified=true`后调用以下命令。finish 只收尾登记，原单另有发布目标时仍须核验实际生效。

```text
node <本skill绝对路径>/scripts/client.mjs finish --task-id <task_id>
```

回读任务确为completed后输出短表：名称、版本、workflow_id、活动数、入口、验证证据。Notion投影状态未经回读不得声称已同步。发生阶段冲突、版本冲突、登记失败时输出具体阶段和服务器原因，保留同一任务及证据；不直接PATCH管理状态越过门禁、不编造ID或receipt。

## 复用核验与改进

收到 003 的 pending_development 时沿原单核对 sources、target、base、owner、scope 和 retest。按 [001–004 基线](eval.md)冻结失败反例与正常回归。流程修订由 001 负责，活动变更交 002，复验时把原反馈引用、实际候选和回放原件交回 003。

主 Agent 在 reuse 查找共享活动 verification，在 compose 按[通用核验](../workflow-verification/SKILL.md)绑定原单、交件、独立读回和可选语义复核的原件指针。关键动作前和终点调用 runActivity，逐项核实对象、时效与副作用。显式检查输出 verdict，只有 PASS 可推进。若执行器只能验证结构，停止并报告缺口。保留原活动验收与整链验证。主管收到用户纠正或发现重复错误时按[持续改进](../workflow-improvement/SKILL.md)组织提案和旧新盲测，通过后按原单授权继续更新。两项能力均需核实同版安装与正式登记。

仅研发或改版时用 `$zj-skill-creator` 做[同版依赖与本地评测](eval.md)。业务运行不加载创建技能。
