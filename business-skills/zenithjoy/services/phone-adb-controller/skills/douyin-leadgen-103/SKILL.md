---
name: douyin-leadgen-103
description: Workflow 103的活动组织与交接目录；实际执行由各Activity自己的Skill完成，不作为单Activity操作方法。
metadata:
  change_summary: "0.27.9 批次上限和评论数量按冻结模式分别读取"
  version: 0.27.9
  validation: awaiting-real-run
  support_files:
    - services/phone-adb-controller/skills/douyin-leadgen-103/references/activity-methods.json

  document_role: workflow-index

---

# Workflow 103 · 评论评分与线索标记

`douyin_comment_scoring` 是 Workflow；下表各 Activity 的 Skill 才是具体操作方法。消费本公司可验证待评/已评队列，不占手机；普通队列可不限定批次，正式采样批次须显式指定来源并通过交接。

## 通用底座 1.0

主 Agent 在工作目录取一次本单参数摘要。按本单、本版和输入摘要复用。缺项、冲突或命令报错时按原合同定向补读，不补默认值。精确模式核 ID、来源与原单，队列模式核检查上限。按同一批 ID 对齐评分和标记，只补查缺项，语义评分仍逐条按公司政策判断。

```sh
jq -ce '.input.business.scope | {check_limit, comments: (.comment_ids | if type=="array" then length else null end)}
| map_values(if type=="number" or type=="boolean" then . else null end)' ../frozen/workflow-run-input.json
```

摘要只用于分工。授权、租约、变化的现场与独立核验仍读原件。委派后等交件事件或异常通知，最迟在下次续期或收尾前介入，不按固定周期轮询。

受管 `committed_partial_ids` 只核本单指定的单个评论及对应来源，缺证不换人。受管精确模式不接受批量 ID。仅 `company_queue` 读取本单 `check_limit`，限 1–50 的整数，不设默认。缺失、越界或混用模式在派发前退回。每个已检查的唯一评论占一名额，排除和未决也计入，不补位。分报检查上限、实际检查、评分、排除、未决、未查和停止原因。评分数以独立读回为准。

<!-- shared-capabilities -->
```json
{"shared_capabilities":["records.dedup"]}
```

只传已授权的原生工具、只读能力、原件引用及必要摘要，不传密钥。交件后按原件和同租户正本独立核验。

向标记步骤交接公司、评论、评分版本、原件引用和配送授权范围。表内交付独立核实线索及获准的待配送记录。外部配送须另有授权和对应工作台回执，待配送不能记为已送达。

主 Agent 只读本单冻结的 Workflow Skill、活动索引、合同与运行输入，按索引逐项委派。子 Agent 只读自己的 Activity Skill、本单输入及前序真实交件，按现场证据执行。主、子 Agent 不调用自写业务脚本、业务代理或预置执行器。只在本单授权、冻结声明和宿主能力交集内复用版本化工具。历史复用清单不证明本轮可用。

由启动指令交来的 `workflow-run-input.json` 读取原 Task、run、业务入参和截止。主 Agent 按下表为每个 Activity 启动子 Agent，明确 `fork_turns=none`，传该 Activity 的 Skill 绝对路径、冻结输入文件路径、两条绝对截止、上一步回执和实际需要的其他前序真实交件。主 Agent 核实际返回和原件再启动下一项。

评分和标记不占手机。PG 事实与 Notion 或飞书投影分别验收。核冻结企业绑定与实际目标一致，不跨平台补缺。

将本单同一公司的产品、画像、竞品资料及评分规则的实际来源交给评分子 Agent。按评论 ID 交接原采集 Task/run、批次、评论与视频记录和获授权的原件引用。原行未附点击细节时，先由评分子 Agent 追溯同次采集归档，主 Agent 独立读回。

收到 `business.scope.input_mode=company_queue` 时，向评分 Agent 原样交接绑定、顺序与上限，要求先核公司再选批。不得改写成显式部分采集或采样批次。

限定新评论时只核本轮已提交 ID，未提交不从历史补位。无新输入不报业务成功。

公司队列查得可评分零条时，独立核对同次 PG 查询的范围、资格条件及结果，分列尚未满足条件的上游积压。确认为空就保留 scoring 的 `skipped` 原件，按合同实际委派 `mark_leads` 核验空输入。只传该批空清单、冻结范围和查询证据，不补取历史评论。恢复时已有评分交件就从缺失的标记核验继续，不重选批次。

标记子 Agent 确认本批无可消费 ID 后，核实其真实 `skipped` 交件和零写入依据。两步均有可核实交件、合同允许空批且收尾通过才报 `completed`，摘要注明无评分、无标记、无配送。空批本身不算阻塞。合同不接受空批或无法完成标记核验时报告具体验收缺口，不得代填标记交件。

单条未决不终止整批。按冻结顺序、上限及截止确认已核实、未决、未处理三组 ID 无遗漏、无重叠。恢复沿用原批次和已核结果，不从队首重评。全批未决不算空队列。

逐条核验同租户、公司及业务线的上游提交、原生身份、视频资格、政策与评分入库证据。单项缺证先补原件，仍未决则隔离并继续其余独立项。共用来源冲突时暂停受影响范围。只把合同允许且评分已独立读回的 ID 和原件引用交给标记。交件不全保留已核结果，报告 `needs_review`。

读回本次评论评分、线索资格和配送结果；按任务范围分别报告已完成和受阻项。业务结果由主 Agent 在全部必要 Activity 和收尾完成后提交。在当前可写工作目录创建 `workflow-result.json`，字段为原输入文件中的 `task_id`、`run_id`，以及 `status`、`summary`、`evidence`、`deliveries`。状态取 `completed`、`failed` 或 `needs_review`。已完成须有读回的业务产物引用，写入 `evidence` 里的 `{"ref":"原业务记录引用"}` 对象。取不到证据时按实际状态提交；Activity 返回文字和进程退出都不能当业务产物。

由获授权的子 Agent 执行业务写入。凭据仅限获授权的原生客户端进程内使用，不暴露连接串、密钥或原生异常。不调用业务服务。核验参数化读写范围绑定租户、公司、业务线及目标，要求提交回执与独立读回。

每个已完成且有非空输出的 Activity 在 `deliveries` 中交一项。`deliveries[].activity_key` 逐字取冻结合同 `activities[].key` 的短名，不带工作流前缀，不得用 `activity_ref`。`outputs` 为该 Activity Skill 实际交回、主 Agent 已核实的对象。按 scoring 和 mark_leads 的合同逐项核对数组字段，已核实的合法空数组与空输出对象分开处理。缺证只引用真实原件，不补造字段。只有交件覆盖本次合同的全部 Activity，且业务和收尾验收通过，才写 `completed`。空 `outputs` 不进入 `deliveries`，缺项不得报成功。失败或待核时只保留已核实的非空交件，每项仅含 `activity_key` 和 `outputs`，活动证据另存并引用。没有可交项则交 `deliveries: []`。在 `summary` 写明缺项。提交前核 `summary` 为 1–2000 字，`evidence` 最多 24 条，每项仅含非空 `ref`，每个引用最多 500 字。

提交前核对整份 `workflow-result.json` 最终 UTF-8 字节数，含所有活动和证据，最多 32768 字节。使用精简交件，按评论 ID 关联原评分、线索和配送状态。完整公司档案、原始材料与外部响应留在业务库和本轮受控原件中，通过记录主键、摘要和原件引用复核。即使只有一个评论也不要直接复制整行。

超限时只重排交件，合并重复引用和共享政策信息，重新核对字节数、逐条身份与结果。不得重跑业务、截断 JSON 或丢弃必要证据。如果合同必需字段仍放不下，保留完整交件原件，提交限内的 `needs_review`，注明缺项和原件引用，不把不完整的活动算作完成。

供下游 Workflow 使用的共享交件来自 `mark_leads`，按其 Activity Skill 交 `Comment、Lead、RecipientQualification、OutreachBridgeIntent`。保留后续比对所需的真实业务字段、记录 ID 和证据摘要。下游仍从本公司业务库读回相同记录并核原运行，缺失或不一致时保持受阻。不要把截图原件、大段原始页面或凭据放入交件。

## 合同、执行提案与独立验收

以冻结 Activity Contract 的 budget、`run.deadline_ms` 和 `run.cleanup_deadline_ms` 为限。交接、补证与恢复不重置预算，收尾窗口不新增业务。核实硬性阻碍和可行替代后，仅停止受影响项。

按活动 ID 使用本单绑定的 agent_type。恢复先核原线程、最后回执、实际副作用及剩余预算。优先续接原子线程，原执行已停且合同允许才可接替，沿用原 Task、run、角色和动作身份。已成功只补缺证，结果未知只对账，不重发。确认未执行才在原授权内换可验证的方法继续。

从首个未完成处继续，未确认的动作不得重发。无法恢复时交硬性阻碍的证据。每次故障在本轮工作目录留脱敏记录，恢复成功也要记录。写明 Activity、现象、证据引用、尝试与结果、有效办法或剩余阻碍，以及应改进的 Workflow 或 Activity。主 Agent 在 `summary` 汇总，按既有 `evidence` 格式引用记录，避免暴露个人信息和凭据。不得修改本轮冻结的 Skill。

**主 Agent 核验与交接**

主 Agent 从本单冻结输入取参数。按冻结来源模式与检查范围交评分和合格线索。身份链不全停在评分前，不换人补位。派发前按索引逐项核对活动身份、路径、方法版本与实载摘要，缺失或不符停对应链。

仅并行无依赖的只读核对，按前序交件推进，设备动作和写入串行。普通步骤核字段和原件指针。

派发前按 `references/activity-methods.json` 的 `verification.instances` 与合同冻结业务顺序，在 `mark_leads` 后插入 `verify_final`。空批仍按合同委派 mark_leads 核空输入。待配送不算送达。计费、写入、发送前仍由原活动逐次核对象、授权、额度与幂等状态。条件未命中不执行、不计成功。按实际结束分支核交件、未执行依据和副作用，不补造缺项。

受信宿主从本单授权目录绑定共享活动 004 `verification`，逐次比对实载 activity_id、version_id、skill_id、version、revision、合同 contract_sha256、入口 `workflow-verification/scripts/local.mjs#runActivity` 及文件 sha256。共享版本独立核对。未登记、不可用、版本不符或缺证即停受影响链，不得报成功，仍按原授权安全收尾。核验不授予实发权，不增加业务活动或 deliveries。

主 Agent 按实例的 scope、criteria 和 evidence 组织核验。`input_mapping` 中的 `$input` 指主 Agent 的核验上下文，不新增客户输入。受信宿主按映射将 order、delivery、readback、review 原件指针和只读取证函数交给 `runActivity`。涉及语义时由未参与执行者按 run-verify 复核同批原件，原件变化重验，无需复核时 review 传空串。

独立核验者按 `instance_key` 分存实际输入、实载版本、交件、独立读回和完整回执。每个实例从获准来源重新读回，核 Task/run、对象、版本、时效、预期字段与按序保留重复的副作用。读回不得早于所核动作，最终核验重新核对原单与实际交付，不跨实例复用读回或旧回执。仅 verdict=PASS 放行依赖，FAIL 查差异，UNKNOWN 只补证。非 PASS 停止依赖业务，不得报成功，仍按原授权安全收尾，不重放副作用。

可并查获准的已提交评论原文、冻结政策与同公司跨账号历史。评分前核来源与范围，保存前由独立核验者对照原文和画像规则检查依据，不增加模型复核或二次判分。证据不足不强判、不标记、不外送。评分终点查逐条评分正本或空批依据。标记前核合格 ID、历史去重、路由和写权，终点查线索、资格与待配送记录。只在原单另有外送授权时核准对应动作并查目标端回执，待配送不算送达。

结构检查不能放行。缺证或结果未知只查原件，保留成果和断点，停受影响链，安全收尾。

每条退出路径把脱敏结果、未决项、核验与收尾证据引用作为 Run Report 随既有回执交宿主入 Brain，核同单读回，未确认只查原回执，不增字段。收到明确用户纠正，或去重后同类错误至少发生两次独立事件时，交主管按 003 workflow-improvement 复盘整单。对照原件查各步实际入口、版本、重复调用和未复用原因。隔离演练故障，费用另列。同负载、角色和费率下旧新盲评，修订后正常复跑至少两次，另验未见整单。每次成功成本按含失败和重试的主子总费用除以独立验收成功数。缺费用或零成功不报降本，质量不降且成本严格下降才提请人工审核推广。

## 活动组织

`scoring → mark_leads`

| Activity | 唯一操作Skill | 方法版本 |
|---|---|---|
| `scoring` | [douyin-leadgen-activity-103-scoring](../douyin-leadgen-activity-103-scoring/SKILL.md) | `0.23.4` |
| `mark_leads` | [douyin-leadgen-activity-103-mark-leads](../douyin-leadgen-activity-103-mark-leads/SKILL.md) | `0.22.3` |

机器引用真身为[Activity方法清单](references/activity-methods.json)，版本必须与上述方法文件一致。

**疑难评分和未交付的线索**

标记写入失败时，主 Agent 先核原事务、同人线索和同评论订单的对账原件。要求标记子 Agent 交授权视图、实际写入列和读回列的列级权限证据。仅凭表级 `INSERT=false` 不判无权。核拟写列已省略自动列。已落库时核返回主键与载荷关联一致。已提交只补证，结果未知只对账。仅在确认未提交、写法可修正且原授权、预算和截止允许时，才续接标记子 Agent 修正。缺必要权限就保留缺口，不越权、不代写。

已提交评分只读回，不重复评分。恢复时沿同一评论、线索和配送标记，从首个未确认环节继续。表内任务按实际保留和待配送状态验收，外部配送任务还须核对原表回执。未尝试且仍获授权才可提交，已尝试结果不明只查原单。失败保留待分拣和补证入口，下一轮先查未决，不把待配送计入已送达。

## 输入与交接

按 `tenant_id`、`company_id` 与冻结的 `workspace.platform` 核对交件。仅接收本公司的 notion 或 feishu 路由。未配置时仅沿用本公司已明确绑定的旧飞书单，缺证或冲突不跨平台补写。

- 由调用者提供真实Task/run、公司/租户/line、冻结公司配置与原政策、处理范围/数量/截止及各Activity获授权工具和资源。Workflow负责组织与交接，不替Activity猜账号、扩大范围或自创工具权限。
- 实际评分/排除、原文证据与公司政策版本、Lead及outbox/外部读回。真正空队列记skipped，不宣称评分成功。
- 103普通队列独立于某次102是否产出；不要意外继承SOURCE_RUN。任务限定批次时照守；正式采样必须明确给出该来源，未限定时只查普通合法队列。资格、采集、评分、标记、配送分别报告；104发送仍需独立授权。

## 工作流之间的异步交接

103 独立消费同公司合格且已提交的评论。104 仅消费合格原订单，飞书另须配送已确认。Notion 路径不以飞书记录为前提。

普通103默认队列仍要求评论所属视频已核资格且状态为“评论已采”。`collect_partial`只表示部分评论已提交，不证明身份完整或视频已采尽，也不会自动进入默认评分队列。

受管合同 `business.scope.input_mode=committed_partial_ids` 仅接冻结的单个评论 ID 及对应来源。上游已有多条核实结果也不扩大指定范围。原文或身份待核的 ID 不得混入。

普通 API 显式交接 `committed_partial_ids` 精确评论 ID 清单（1～50 条，`source_run=null`）时，逐项核原 102 来源、同视频配对、账号、冻结身份与政策版本。只收已提交且已核实的评论，不要求整批完成，不改视频状态或租约。

对上述精确 ID，采集时的 `observed` 仅表示原件已留存。由 scoring 子 Agent 在评分前依据原件出具独立核验回执，主 Agent 对照原件及冻结范围复核后才接受交件。保留采集原值，禁止仅凭状态、文件名或摘要认定身份。若冻结合同明确要求持久化的 verified 字段，则本轮回执不可替代。

正式102采样仍须明确指定其102 `source_run`，并核对该run合格的reconciliation、完整spans及qualification/collection精确交接；普通API显式交接不能替代这些正式凭证。未完成或失败来源不能靠改状态放行，任务显式限批时保留原来源范围。

## 实现与状态

本文件说明Workflow组织；具体实现和发布状态按该次Task及固定源码核实。方法自包含/离线评审与真实实机、工具能力验收分别记录；缺原始评分材料或正式采样回执时如实报告，不宣称整版通过。

## 宿主恢复能力声明

恢复次数、授权范围和截止以本单为准。已确认成功的动作不重复执行。

<!-- agent-recovery-policy -->
```json
{"agent_recovery":{"max_additional_turns":1}}
```

主理人决定 `8331c673-1113-4a04-a5dd-54ec76a916fe`：每条评论按公司规则评估一次即保存，不增加模型复核；线索标记消费已有评分，不重新判分。实际任务保留发布的 Skill 版本、一次评分身份和证据。
