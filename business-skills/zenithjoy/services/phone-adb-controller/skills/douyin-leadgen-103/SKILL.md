---
name: douyin-leadgen-103
description: Workflow 103的活动组织与交接目录；实际执行由各Activity自己的Skill完成，不作为单Activity操作方法。
metadata:
  change_summary: "0.22.28: 按整单剩余窗口恢复，更新方法索引"
  version: 0.22.28
  validation: awaiting-real-run
  support_files:
    - services/phone-adb-controller/skills/douyin-leadgen-103/references/activity-methods.json

  document_role: workflow-index

---

# Workflow 103 · 评论评分与线索标记

`douyin_comment_scoring` 是 Workflow；下表各 Activity 的 Skill 才是具体操作方法。消费本公司可验证待评/已评队列，不占手机；普通队列可不限定批次，正式采样批次须显式指定来源并通过交接。

## 通用底座 1.0

评分已提交但配送未决时，交接同公司原评分和原采集回执，只核证据，不重复评分。向标记子 Agent 交接本单外部配送授权范围及原表依据。公司档案的通用 CRM 路由不能单独证明配送目标。核实本单受管业务线分配、同公司已确认配送原单与飞书表标识，三者一致且无政策冲突时才沿用原表。

主 Agent 只读本单冻结的 Workflow Skill、活动索引、合同与运行输入，按索引逐项委派。子 Agent 只读自己的 Activity Skill、本单输入及前序真实交件，现场观察后逐步执行。双方不调用自写业务脚本、业务代理或预置执行器。只传已授权的原生工具、数据源和凭据引用，不传密钥。主 Agent 从同租户正本和本轮原件独立核验后再交接。

以本单冻结的业务来源和数据目标执行，使用记录查询、插入、条件更新和外部交付这些通用操作。让当前子 Agent 决定每条评论和线索怎么处理。发起调用时沿用本单任务身份，交接原始读取和写入回执。无法通过本单工具读写真身时，交当前证据及具体缺口。

由启动指令交来的 `workflow-run-input.json` 读取原 Task、run、业务入参和截止。主 Agent 按下表为每个 Activity 启动子 Agent，明确 `fork_turns=none`，传该 Activity 的 Skill 绝对路径、冻结输入文件路径、两条绝对截止、上一步回执和实际需要的其他前序真实交件。主 Agent 核实际返回和原件再启动下一项。

评分和标记不占手机。主、子 Agent 通过冻结公司政策、获授权的 PostgreSQL 客户端及飞书官方 API逐条读回。评分由对应子 Agent 在原文和冻结政策下作出，标记只消费已有评分及真实来源。服务缺失或未知时保留原件与具体状态。

将本单同一公司的产品、画像、竞品资料及评分规则的实际来源交给评分子 Agent。按评论 ID 交接原采集 Task/run、批次、评论与视频记录和获授权的原件引用。原行未附点击细节时，先由评分子 Agent 追溯同次采集归档，主 Agent 独立读回。

逐条区分已核实的评分、历史缺证、证据冲突与画像依据不足。合同允许逐条处理时继续其余独立评论。共用来源冲突时暂停受影响范围。未决项不进入标记，不算空批或已评分。仅把合同允许交接且评分已读回的 ID 和原件引用交给标记子 Agent。交件不全时保留已核实结果，报告 `needs_review`。

读回本次评论评分、线索资格和配送结果；按任务范围分别报告已完成和受阻项。业务结果由主 Agent 在全部必要 Activity 和收尾完成后提交。在当前可写工作目录创建 `workflow-result.json`，字段为原输入文件中的 `task_id`、`run_id`，以及 `status`、`summary`、`evidence`、`deliveries`。状态取 `completed`、`failed` 或 `needs_review`。已完成须有读回的业务产物引用，写入 `evidence` 里的 `{"ref":"原业务记录引用"}` 对象。取不到证据时按实际状态提交；Activity 返回文字和进程退出都不能当业务产物。

主 Agent 核验下列边界，业务写入只由获授权的子 Agent 执行。仅在获授权的原生客户端进程内读取本轮凭据引用。命令行、终端、日志和交件都不得输出连接串、密钥或原生异常。出错仅报脱敏错误类别、操作和未决范围。无法保证时停止。不调用业务服务、业务脚本或预制代理。涉及数据库时，按冻结授权直连 PostgreSQL，用参数化查询限定租户、公司、line 和目标范围。以原生读写和提交后独立读回的原件验收，不拼造旧协议回执。

每个已完成的 Activity 在 `deliveries` 中交一项。`deliveries[].activity_key` 逐字取冻结合同 `activities[].key` 的短名，不带工作流前缀，不得用 `activity_ref`。`outputs` 为该 Activity Skill 实际交回、主 Agent 已核实的非空对象。只有交件覆盖本次合同的全部 Activity，且业务和收尾验收通过，才写 `completed`。失败或待核时只保留已核实的交件，在 `summary` 写明缺项；没有已核实的交件时写空数组。提交前核 `summary` 为 1–2000 字，`evidence` 最多 24 条，每项仅含非空 `ref`，每个引用最多 500 字。

供下游 Workflow 使用的共享交件来自 `mark_leads`，按其 Activity Skill 交 `Comment、Lead、RecipientQualification、OutreachBridgeIntent`。保留后续比对所需的真实业务字段、记录 ID 和证据摘要。下游仍从本公司业务库读回相同记录并核原运行，缺失或不一致时保持受阻。不要把截图原件、大段原始页面或凭据放入交件。

## 合同、执行提案与独立验收

按本单冻结的 Activity 合同、公司政策和交件要求执行。子 Agent 直接读回关键业务结果，把原始回执与未确认项交给主 Agent。主 Agent 据此判断后续步骤，最终交付可从业务系统独立读回的记录。

预算只引用冻结Activity Contract的 `budget` 与本run原绝对截止：业务受 `run.deadline_ms` 约束，收尾受 `run.cleanup_deadline_ms` 约束，本版各业务步骤共用整单剩余时间，收尾共用清理窗口。主 Agent 在将受阻结果提交为终态之前，须独立复核原件并尝试可行的替代方法。换Activity、恢复或新工具调用不重置剩余时间；不得挪用收尾窗口新增业务。

恢复时沿用原 Task、run、动作身份和已完成成果。在本单授权和原截止内处理可恢复问题。写入、控制或发送结果未知时，先读回原动作和目标状态；未确认的动作不得重发。

主 Agent 对本单目标负责。子 Agent 报错时，先核对目标差距、最后一次成功的原件、实际副作用、剩余时间与额度。能恢复就要求原子 Agent 换一种可验证的办法，从首个未完成处继续，核实结果再交接。原执行已停且合同允许时才可接替。不要并发争用资源、盲目重复或另开任务重置预算。

已有评分但配送回执不明时，先在原订单锁内核实归属、配送登记和飞书原表。原表已有唯一匹配就只补核对和回写。身份缺证的评论不得评分或配送，按合同继续其他合格项。

未达目标时，主 Agent 必须核实硬性阻碍的证据。仅在授权、租约、额度或截止不允许继续，或核实必要条件确实无法满足且安全替代方法已用尽时，才结束受影响的动作。继续其余获准且独立的工作，按合同收尾。正常业务判定按原标准交付，不为达标放宽证据或改变结论。

每次故障在本轮工作目录留脱敏记录，恢复成功也要记录。写明 Activity、现象、证据引用、尝试与结果、有效办法或剩余阻碍，以及应改进的 Workflow 或 Activity。主 Agent 在 `summary` 汇总，按既有 `evidence` 格式引用记录，避免暴露个人信息和凭据。不得修改本轮冻结的 Skill。

## 活动组织

`scoring → mark_leads`

| Activity | 唯一操作Skill | 方法版本 |
|---|---|---|
| `scoring` | [douyin-leadgen-activity-103-scoring](../douyin-leadgen-activity-103-scoring/SKILL.md) | `0.19.21` |
| `mark_leads` | [douyin-leadgen-activity-103-mark-leads](../douyin-leadgen-activity-103-mark-leads/SKILL.md) | `0.19.19` |

机器引用真身为[Activity方法清单](references/activity-methods.json)，版本必须与上述方法文件一致。101/102共用同一份preflight与cleanup，不复制。

## 输入与交接

- 由调用者提供真实Task/run、公司/租户/line、冻结公司配置与原政策、处理范围/数量/截止及各Activity获授权工具和资源。Workflow负责组织与交接，不替Activity猜账号、扩大范围或自创工具权限。
- 每个Activity只读本次明确输入和自己的方法，不回读本目录作操作前提，不再加载旧业务Skill。后继Activity消费前驱真实持久回执；未知或失败不能用文字补pass。cleanup仍按原责任处理，不能把业务失败洗成完成。
- 实际评分/排除、原文证据与公司政策版本、Lead及outbox/外部读回。真正空队列记skipped，不宣称评分成功。
- 103普通队列独立于某次102是否产出；不要意外继承SOURCE_RUN。任务限定批次时照守；正式采样必须明确给出该来源，未限定时只查普通合法队列。资格、采集、评分、标记、配送分别报告；104发送仍需独立授权。

## 工作流之间的异步交接

101持久化视频，102消费已验证视频并采评论；103独立消费本公司合格的已提交评论，104独立消费配送已确认的合格订单。各Workflow内部按Activity顺序执行，Workflow之间通过持久队列解耦，不强制同一run或等整批上游完成。

普通103默认队列仍要求评论所属视频已核资格且状态为“评论已采”。`collect_partial`只表示部分评论已提交，不证明身份完整或视频已采尽，也不会自动进入默认评分队列。

普通API活动可由调用者显式交接 `committed_partial_ids` 精确评论ID清单（1～50条，`source_run=null`）：仅接纳原生身份与视频配对证据完整verified、同102来源批次、账号绑定和102/103冻结公司/租户/line/版本/政策及评分规则一致的已提交评论。视频保留“待判定”或原102处理租约；unknown凭证不能评分，具体补证据和操作分别见collection、scoring、mark_leads各自方法。此模式不扩大默认队列。

对上述精确 ID，采集时的 `observed` 仅表示原件已留存。由 scoring 子 Agent 在评分前依据原件出具独立核验回执，主 Agent 对照原件及冻结范围复核后才接受交件。保留采集原值，禁止仅凭状态、文件名或摘要认定身份。若冻结合同明确要求持久化的 verified 字段，则本轮回执不可替代。

正式102采样仍须明确指定其102 `source_run`，并核对该run合格的reconciliation、完整spans及qualification/collection精确交接；普通API显式交接不能替代这些正式凭证。未完成或失败来源不能靠改状态放行，任务显式限批时保留原来源范围。

“可独立消费”说明队列关系，不代表已有常驻消费者或自动唤醒；每次由已配置的调度或本次任务实际启动，启动方式与运行证据分别核实。同一手机的101/102/104仍遵守设备锁，103评分和标记不占手机。

标记只消费已有评分；当前native Workflow宿主仍按scoring→mark运行并约束本次输入ID，不等于任意单Activity启动器已经接好。

## 实现与状态

本版每个 Activity 绑定独立 Skill。Agent 读取方法和已授予的工具，按现场观测决定下一步。按本轮冻结合同读取业务来源、数据目标和交件。工具能力缺项时记录该项受阻，保留已核实的结果。

本文件说明Workflow组织；具体实现和发布状态按该次Task及固定源码核实。方法自包含/离线评审与真实实机、工具能力验收分别记录；缺原始评分材料或正式采样回执时如实报告，不宣称整版通过。

## 宿主恢复能力声明

恢复次数、授权范围和截止以本单为准。已确认成功的动作不重复执行。

<!-- agent-recovery-policy -->
```json
{"agent_recovery":{"max_additional_turns":1}}
```

主理人决定 `8331c673-1113-4a04-a5dd-54ec76a916fe`：每条评论按公司规则评估一次即保存，不增加模型复核；线索标记消费已有评分，不重新判分。实际任务保留发布的 Skill 版本、一次评分身份和证据。
