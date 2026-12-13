---
name: douyin-leadgen-activity-103-mark-leads
description: 交出原生身份核实的线索与配送状态。用于按评分保留线索、独立资格核对并配送或接手同一标记 Activity；不执行整个工作流。
metadata:
  version: 0.19.15
  primary_execution: agent-v1
  activity_ref: douyin_comment_scoring.mark_leads
  activity_version: 3.10.8
  validation: awaiting-real-run
  decision_ref: 8331c673-1113-4a04-a5dd-54ec76a916fe
  method_role: single-activity
  instruction_dependencies: self-contained

---

# 交出原生身份核实的线索与配送状态

仅执行 `douyin_comment_scoring.mark_leads`，使用业务合同版本 `3.10.8`。方法版本变化不修改Activity身份或公司业务政策。本版按主理人决定 `8331c673-1113-4a04-a5dd-54ec76a916fe` 取消额外模型评分复核；新合同按本决定使用单次评分，不要求额外模型复核。依原评分回执核对单次评分身份与本单业务范围。

## 合同、执行提案与独立验收

按本单冻结的 Activity 合同、公司政策和交件要求执行。子 Agent 直接读回关键业务结果，把原始回执与未确认项交给主 Agent。主 Agent 据此判断后续步骤，最终交付可从业务系统独立读回的记录。

预算只引用冻结Activity Contract的 `budget` 与本run原绝对截止：业务受 `run.deadline_ms` 约束，收尾受 `run.cleanup_deadline_ms` 约束，实际可用时间取适用Activity预算和相应绝对截止的更早者。换Activity、恢复或新工具调用不重置剩余时间；不得挪用收尾窗口新增业务。

恢复时沿用原 Task、run、动作身份和已完成成果。在本单授权和原截止内处理可恢复问题。写入、控制或发送结果未知时，先读回原动作和目标状态；未确认的动作不得重发。

## 执行上下文与工具边界

子 Agent 只读自己的 Activity Skill、本单冻结输入和前序真实交件，现场逐步操作，不调用自写业务脚本、业务代理或预置执行器。只用本单授权的原生工具。涉及数据时，先核冻结公司配置与政策来源，再用获授权的 PostgreSQL 客户端核实际表、列和约束。

仅在获授权的原生客户端进程内读取本轮凭据引用。命令行、终端、日志和交件都不得输出连接串、密钥或原生异常。出错仅报脱敏错误类别、操作和未决范围。无法保证时停止。不调用业务服务、业务脚本或预制代理。涉及数据库时，按冻结授权直连 PostgreSQL，用参数化查询限定租户、公司、line 和目标范围。以原生读写和提交后独立读回的原件验收，不拼造旧协议回执。

只保存授权范围内的实际来源标识、表和字段、条件与非敏感绑定值、Task/run、时间及真实查询结果。写入须另有授权，用事务和原子条件防并发，核原行版本或唯一键、受影响行数、返回主键与提交结果。提交后另起查询独立读回同一行。冲突或结果未知时查原动作，禁止重写。缺实际证据或合同要求的签名时交未决，不代签。

按冻结任务身份、公司/租户、对象范围和截止执行，保存本轮原始业务响应。未知的副作用先读回原动作。缺少所需能力时交已有证据、具体缺口和 `blocked/tool_unavailable`。

## 现场执行

由当前 Agent 从已经评分的一条原评论决定是否保留和配送。关联、保存、配送及读回均按本条实际回执推进；通过飞书官方 API 只提交经本 Activity 核实的一张单。

本活动只消费已提交的业务数据和冻结公司政策，不申请手机、设备预检或设备锁。

从冻结输入取得当前 Task、run、公司和评论范围。使用本公司授权数据库及飞书官方 API，保存每次真实响应及相对路径。

按同公司、原采集 Task/run、批次和评论 ID，从 `recipient_evidence` 和评分交件中的授权引用独立读回原采集记录。逐项核点击前的行位置、头像边界与点击坐标、设备、动作回执及时间，核对四份原件（评论面板、原生主页、重新打开的同一主页、返回同一 VID 同一评论）的摘要、完整抖音号、昵称与正文。仅当记录能证明从该行进入主页再返回时继续。原行未附点击细节时回查同次采集的原始动作回执，不单凭评分结论认定身份。

历史缺证或时间断档时列出缺失项，证据冲突时保留双方引用。该条资格记为 `unknown`，保持原评分，不晋级、不建配送意图、不配送。只在合同允许且其余记录不受影响时，继续核对本轮交接内其他已评分评论。

## 输入与交付

输入本公司已评分、待分拣的精确评论与原来源、原评分run/冻结政策/评分结果与原文依据、原生身份与视频资格证明、线索、outbox 与飞书授权、处理量和截止。可独立消费已有评分，不要求必须由同一个103 run刚刚评分；当前native Workflow宿主仍只授予本轮scoring→mark交接ID，不能据此自行扩大到历史全队列。实际范围取本次合法工具与授权，每行原评分身份须可回验。

输出comment→lead关联、created/repeats、等级和证据，`RecipientQualification`的passed/excluded/unknown、公司版本/原生主页摘要/理由，以及outbox动作身份、payload/fields摘要、真实feishu_record_id和confirmed/held/unknown。PG创建不等于外部配送确认。

## 操作

用 `SELECT` 读取 `comment` 存储中的原评分及稳定身份。子 Agent 依据原评分、身份原件和冻结政策判断资格。对照原评论的评论 ID、来源视频、公司及原评分回执确定本轮可处理行。

确认不相关的原行，按原值条件更新评论为已分拣，交 `not_applicable`。通过者用 PG 事务按公司、原评论及正式幂等键建立或复用 Lead、关联与 outbox。复用前核同一公司及完整 `douyin_id`，昵称相同不足为据。提交后另查原行核 `outbox_id`、`payload_sha256`、资格、目标与字段。冲突交 unknown。

仅在本单明确授权外部配送时，由子 Agent 直接用飞书官方 API 核本公司表、实际列与原幂等键。先查已有原单，只有确认未送、无在途尝试且原子占有本次唯一配送权后，才按原 outbox 目标与批准字段提交一次。保存原始响应，按返回的记录 ID 独立查飞书正本，核同一动作、公司、收件人和内容。条件写回原 outbox 并复读。仅在 confirmed 或受保护的原单 protected 已核实后按合同收尾该评论，protected 不算新增配送。结果未知只查原意图和原单，禁止重复提交。

核对同一原视频、同一原评论、已评分政策、完整原生抖音号、主页和返回评论的现场原件。依据现有评分及公司冻结规则判断资格，结果为 passed、excluded 或 unknown。未确认的资格不进入配送；不由新模型再评、升降等级或猜身份。合法 lead、评论关系和 outbox 沿同一原评论及声明的幂等键；回读原订单确认状态，protected 报原记录，未知按原对象读回。保留真实评论、lead、outbox、外部原单和最终持久结果。

## 成功条件

本次消费范围、原评分/政策版本与原生身份核对、PG事务及外部状态均可独立读回。明确区分created/repeated/recipient-excluded/held/unknown。真正空输入记skipped；外部unknown保留原动作，不能以PG已有Lead宣称配送成功。

## 副作用

不调用额外评分或受众资格模型；核验已保存评分与原生身份，写 PG Lead、评论关联及 outbox，通过本单声明的幂等外部交付操作写该公司的飞书记录。逐项保留实际动作身份和确认状态；不向用户发消息、不执行104、不写无授权外部系统。

## 结果与验收

业务交付的一级键为`outputs.Comment`（数组）、`outputs.Lead`（数组）、`outputs.RecipientQualification`（数组）、`outputs.OutreachBridgeIntent`（数组）。逐项按合同字段交真实业务值。

先核同一评论原评分的 `judgment_config.run_id`、`score_sha256`、`model_audit` 与原 `relevance`、`intent_grade`。晋级须从匹配原 comment_id 的 outbox 行读出 `lead_id`，对照同 ID 的 Lead，并核该原评论 `process_status`。未提交、排除、有关联、已晋级及已配送须各按实际回执区分。comments 没有 promoted 列，Lead 没有 intent_grade 列。等级从关联的原评论及原审批/订单证据核，Lead 以真实 ID、状态、send_status、script_version 与实际时间核。沿用原评分，仅对可核的持久结果交接。

`evidence` 使用合同的作用域和角色分组，每个叶值只交一份本 Activity 已取得的可归档相对文件路径。状态文字、哈希、数据库键及 JSON 指针本身不能当作文件。

## 宿主恢复能力声明

恢复次数、授权范围和截止以本单为准。已确认成功的动作不重复执行。

<!-- agent-recovery-policy -->
```json
{"agent_recovery":{"max_additional_turns":1}}
```
