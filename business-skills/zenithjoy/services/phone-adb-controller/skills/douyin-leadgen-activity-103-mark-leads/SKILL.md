---
name: douyin-leadgen-activity-103-mark-leads
description: 交出原生身份核实的线索与配送状态。用于按评分保留线索、独立资格核对并配送或接手同一标记 Activity；不执行整个工作流。
metadata:
  version: 0.19.10
  primary_execution: agent-v1
  activity_ref: douyin_comment_scoring.mark_leads
  activity_version: 3.10.6
  validation: awaiting-real-run
  support_files:
    - services/phone-adb-controller/skills/douyin-leadgen-activity-103-mark-leads/references/maintenance-scopes.md

  decision_ref: 8331c673-1113-4a04-a5dd-54ec76a916fe
  method_role: single-activity
  instruction_dependencies: self-contained

---

# 交出原生身份核实的线索与配送状态

仅执行 `douyin_comment_scoring.mark_leads`，使用业务合同版本 `3.10.6`。方法版本变化不修改Activity身份或公司业务政策。本版按主理人决定 `8331c673-1113-4a04-a5dd-54ec76a916fe` 取消额外模型评分复核；新合同按本决定使用单次评分，不要求额外模型复核。依原评分回执核对单次评分身份与本单业务范围。

## 合同、执行提案与独立验收

按本单冻结的 Activity 合同、公司政策和交件要求执行。子 Agent 直接读回关键业务结果，把原始回执与未确认项交给主 Agent。主 Agent 据此判断后续步骤，最终交付可从业务系统独立读回的记录。

预算只引用冻结Activity Contract的 `budget` 与本run原绝对截止：业务受 `run.deadline_ms` 约束，收尾受 `run.cleanup_deadline_ms` 约束，实际可用时间取适用Activity预算和相应绝对截止的更早者。换Activity、恢复或新工具调用不重置剩余时间；不得挪用收尾窗口新增业务。

恢复时沿用原 Task、run、动作身份和已完成成果。在本单授权和原截止内处理可恢复问题。写入、控制或发送结果未知时，先读回原动作和目标状态；未确认的动作不得重发。

## 执行上下文与工具边界

按冻结任务身份、公司/租户、对象范围和截止执行，保存本轮原始业务响应。未知的副作用先读回原动作。缺少所需能力时交已有证据、具体缺口和 `blocked/tool_unavailable`。

## 现场执行

由当前 Agent 从已经评分的一条原评论决定是否保留和配送。关联、保存、配送及读回均按本条实际回执推进；配送工具只提交经本 Activity 核实的一张单。

本活动只消费已提交的业务数据和冻结公司政策，不申请手机、设备预检或设备锁。

从冻结输入取得当前 Task、run、公司和评论范围。使用合同 `mark_leads` 的记录资源及通用外部交付工具，保存每次真实响应及相对路径。

## 输入与交付

输入本公司已评分、待分拣的精确评论与原来源、原评分run/冻结政策/评分结果与原文依据、原生身份与视频资格证明、授权线索/outbox/桥接工具、处理量和截止。后端接口可独立消费已有评分，不要求必须由同一个103 run刚刚评分；当前native Workflow宿主仍只授予本轮scoring→mark交接ID，不能据此自行扩大到历史全队列。实际范围取本次合法工具与授权，每行原评分身份须可回验。

输出comment→lead关联、created/repeats、等级和证据，`RecipientQualification`的passed/excluded/unknown、公司版本/原生主页摘要/理由，以及outbox动作身份、payload/fields摘要、真实feishu_record_id和confirmed/held/unknown。PG创建不等于外部配送确认。

## 操作

用 `record_read` 读取 `comment` 存储中的原评分及稳定身份。子 Agent 依据原评分、身份原件和冻结政策判断资格。对照原评论的评论 ID、来源视频、公司及原评分回执确定本轮可处理行。

确认不相关的原行，凭实际原值用 `record_update` 在 `comment` 存储标记已分拣，交 `not_applicable`。确认通过的原行，用 `record_insert` 在 `lead` 存储取得新建或已存在的 Lead。若工具因同昵称返回已存在行，必须核同一 `douyin_id` 与公司后才能复用，冲突交 `unknown`。再用 `record_insert` 在 `outbox` 存储保存同一评论所对应的配送意图。调用 `outbox_fields {}` 核对外部列。`outbox_deliver` 使用原记录返回的 `outbox_id` 和 `payload_sha256`，连同 `key:{comment_id}`、`qualification_status:"passed"` 及 `fields` 提交同一持久意图。收件人等绑定列照实际 outbox 原值，状态等固定列照本次合同，幂等标记由工具生成。按回执给出的原记录 ID 作独立读回，确认处于 `confirmed` 或 `protected` 后，才用 `record_update` 更新 `finalize` 存储的评论状态。请求结果未知时从原意图和原记录读回。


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
