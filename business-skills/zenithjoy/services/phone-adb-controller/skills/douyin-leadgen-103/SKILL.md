---
name: douyin-leadgen-103
description: Workflow 103的活动组织与交接目录；实际执行由各Activity自己的Skill完成，不作为单Activity操作方法。
metadata:
  change_summary: "0.27.12 从同一原行核对采集、评分和标记归属"
  version: 0.27.12
  validation: awaiting-real-run
  support_files:
    - services/phone-adb-controller/skills/douyin-leadgen-103/references/activity-methods.json
    - services/phone-adb-controller/skills/douyin-leadgen-103/references/inputs.md
    - services/phone-adb-controller/skills/douyin-leadgen-103/references/sources.md
    - services/phone-adb-controller/skills/douyin-leadgen-103/references/receipt.md
    - services/phone-adb-controller/skills/douyin-leadgen-103/references/verification.md
    - services/phone-adb-controller/skills/douyin-leadgen-103/references/handoff.md

  document_role: workflow-index

---

# Workflow 103 · 评论评分与线索标记

主 Agent 只接本单 `douyin_comment_scoring`，不加载 00 管理技能，不串跑其他工作流。先核本单冻结模型与评分角色是否一致。评分交件核实后才委派标记。已核实输入为空也须核 mark_leads 的真实空集交件，不能只交 scoring 就结单。最终按 verify_final 验收，不启动 104。

空批先核实本轮查询成功、范围完整且确实无待评分对象。两项活动各交本步真实输出和原件。进度工具只报告已完成交件的 delivered，已核无对象可报 empty。业务记录里的 skipped 不用作进度状态。标记活动核实空集时不写入、不配送。查询失败、缺来源和未决均不得报空。

普通交接按合同核对执行回执。关键点只认本次独立核验。FAIL 按差异退回原活动，已生效只修交件。UNKNOWN 定向补证，verifier_error 查核验环境。停住依赖，确认未执行且仍获准才从断点接管。更正后重新核验，仍未决就安全收尾。按既有协议交回 Brain。

`douyin_comment_scoring` 是 Workflow；下表各 Activity 的 Skill 才是具体操作方法。消费本公司可验证待评/已评队列，不占手机；普通队列可不限定批次，正式采样批次须显式指定来源并通过交接。

## 通用底座 1.0

[分工时读取参数摘要](references/inputs.md)。

受管 `committed_partial_ids` 只核本单指定的单个评论及对应来源，缺证不换人。受管精确模式不接受批量 ID。仅 `company_queue` 读取本单 `check_limit`，限 1–50 的整数，不设默认。缺失、越界或混用模式在派发前退回。每个已检查的唯一评论占一名额，排除和未决也计入，不补位。分报检查上限、实际检查、评分、排除、未决、未查和停止原因。评分数以独立读回为准。

<!-- shared-capabilities -->
```json
{"shared_capabilities":["records.dedup"]}
```

只传已授权的原生工具、只读能力、原件引用及必要摘要，不传密钥。交件后按原件和同租户正本独立核验。

向标记步骤交接公司、评论、评分版本、原件引用和配送授权范围。表内交付独立核实线索及获准的待配送记录。外部配送须另有授权和对应工作台回执，待配送不能记为已送达。

主 Agent 只读本单冻结的 Workflow Skill、活动索引、合同与运行输入，按索引逐项委派。子 Agent 只读自己的 Activity Skill、本单输入及前序真实交件，按现场证据执行。主、子 Agent 不调用自写业务脚本、业务代理或预置执行器。只在本单授权、冻结声明和宿主能力交集内复用版本化工具。历史复用清单不证明本轮可用。

[评分前按派单模式核来源、模型和政策](references/sources.md)。

标记子 Agent 确认本批无可消费 ID 后，核实其真实 `skipped` 交件和零写入依据。两步均有可核实交件、合同允许空批且收尾通过才报 `completed`，摘要注明无评分、无标记、无配送。空批本身不算阻塞。合同不接受空批或无法完成标记核验时报告具体验收缺口，不得代填标记交件。

单条未决不终止整批。按冻结顺序、上限及截止确认已核实、未决、未处理三组 ID 无遗漏、无重叠。恢复沿用原批次和已核结果，不从队首重评。全批未决不算空队列。

逐条核验同租户、公司及业务线的上游提交、原生身份、视频资格、政策与评分入库证据。单项缺证先补原件，仍未决则隔离并继续其余独立项。共用来源冲突时暂停受影响范围。只把合同允许且评分已独立读回的 ID 和原件引用交给标记。交件不全保留已核结果，报告 `needs_review`。

读回本次评论评分、线索资格和配送结果；按任务范围分别报告已完成和受阻项。业务结果由主 Agent 在全部必要 Activity 和收尾完成后提交。在当前可写工作目录创建 `workflow-result.json`，字段为原输入文件中的 `task_id`、`run_id`，以及 `status`、`summary`、`evidence`、`deliveries`。状态取 `completed`、`failed` 或 `needs_review`。已完成须有读回的业务产物引用，写入 `evidence` 里的 `{"ref":"原业务记录引用"}` 对象。取不到证据时按实际状态提交；Activity 返回文字和进程退出都不能当业务产物。

由获授权的子 Agent 执行业务写入。凭据仅限获授权的原生客户端进程内使用，不暴露连接串、密钥或原生异常。不调用业务服务。核验参数化读写范围绑定租户、公司、业务线及目标，要求提交回执与独立读回。

[交回前核对完整交件与容量](references/receipt.md)。

## 合同、执行提案与独立验收

以冻结 Activity Contract 的 budget、`run.deadline_ms` 和 `run.cleanup_deadline_ms` 为限。交接、补证与恢复不重置预算，收尾窗口不新增业务。核实硬性阻碍和可行替代后，仅停止受影响项。

按活动 ID 使用本单绑定的 agent_type。恢复先核原线程、最后回执、实际副作用及剩余预算。优先续接原子线程，原执行已停且合同允许才可接替，沿用原 Task、run、角色和动作身份。已成功只补缺证，结果未知只对账，不重发。确认未执行才在原授权内换可验证的方法继续。

从首个未完成处继续，未确认的动作不得重发。无法恢复时交硬性阻碍的证据。每次故障在本轮工作目录留脱敏记录，恢复成功也要记录。写明 Activity、现象、证据引用、尝试与结果、有效办法或剩余阻碍，以及应改进的 Workflow 或 Activity。主 Agent 在 `summary` 汇总，按既有 `evidence` 格式引用记录，避免暴露个人信息和凭据。不得修改本轮冻结的 Skill。

**主 Agent 核验与交接**

主 Agent 从本单冻结输入取参数。按冻结来源模式与检查范围交评分和合格线索。身份链不全停在评分前，不换人补位。派发前按索引逐项核对活动身份、路径、方法版本与实载摘要，缺失或不符停对应链。

仅并行无依赖的只读核对，按前序交件推进，设备动作和写入串行。普通步骤核字段和原件指针。

派发前按 `references/activity-methods.json` 的 `verification.instances` 与合同冻结业务顺序，在 `mark_leads` 后插入 `verify_final`。空批仍按合同委派 mark_leads 核空输入。待配送不算送达。计费、写入、发送前仍由原活动逐次核对象、授权、额度与幂等状态。条件未命中不执行、不计成功。按实际结束分支核交件、未执行依据和副作用，不补造缺项。

[派发前核实独立核验绑定，每次核验按此交接](references/verification.md)。

可并查获准的已提交评论原文、冻结政策与同公司跨账号历史。评分前核来源与范围，保存前由独立核验者对照原文和画像规则检查依据，不增加模型复核或二次判分。证据不足不强判、不标记、不外送。评分终点查逐条评分正本或空批依据。标记前核合格 ID、历史去重、路由和写权，终点查线索、资格与待配送记录。只在原单另有外送授权时核准对应动作并查目标端回执，待配送不算送达。

结构检查不能放行。缺证或结果未知只查原件，保留成果和断点，停受影响链，安全收尾。

每条退出路径把脱敏结果、未决项、核验与收尾证据引用作为 Run Report 随既有回执交宿主入 Brain，核同单读回，未确认只查原回执，不增字段。收到明确用户纠正，或去重后同类错误至少发生两次独立事件时，交主管按 003 workflow-improvement 复盘整单。对照原件查各步实际入口、版本、重复调用和未复用原因。隔离演练故障，费用另列。同负载、角色和费率下旧新盲评，修订后正常复跑至少两次，另验未见整单。每次成功成本按含失败和重试的主子总费用除以独立验收成功数。缺费用或零成功不报降本，质量不降且成本严格下降才提请人工审核推广。

## 活动组织

`scoring → mark_leads`

| Activity | 唯一操作Skill | 方法版本 |
|---|---|---|
| `scoring` | [douyin-leadgen-activity-103-scoring](../douyin-leadgen-activity-103-scoring/SKILL.md) | `0.23.6` |
| `mark_leads` | [douyin-leadgen-activity-103-mark-leads](../douyin-leadgen-activity-103-mark-leads/SKILL.md) | `0.22.5` |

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

[选取输入前核对上游消费条件](references/handoff.md)。

## 实现与状态

本文件说明Workflow组织；具体实现和发布状态按该次Task及固定源码核实。方法自包含/离线评审与真实实机、工具能力验收分别记录；缺原始评分材料或正式采样回执时如实报告，不宣称整版通过。

## 宿主恢复能力声明

恢复次数、授权范围和截止以本单为准。已确认成功的动作不重复执行。

<!-- agent-recovery-policy -->
```json
{"agent_recovery":{"max_additional_turns":1}}
```

主理人决定 `8331c673-1113-4a04-a5dd-54ec76a916fe`：每条评论按公司规则评估一次即保存，不增加模型复核；线索标记消费已有评分，不重新判分。实际任务保留发布的 Skill 版本、一次评分身份和证据。
