---
name: douyin-leadgen-activity-104-write-back
description: 交出原订单状态的独立读回。用于写回真实发送结果或接手已发未回写 Activity；不执行整个工作流。
metadata:
  primary_execution: agent-v1
  version: 1.2.4
  activity_ref: douyin_lead_outreach.write_back
  activity_version: 4.1.4
  validation: awaiting-real-run
  support_files: []
  method_role: single-activity
  instruction_dependencies: self-contained
---

# 交出原订单状态的独立读回

仅执行 `douyin_lead_outreach.write_back`，业务合同版本 `4.1.4`。本方法自包含，普通任务不以旧Skill、Workflow母说明或Commander会话作为操作前置。

## 合同、执行提案与独立验收

读取本run冻结的完整当前Activity Contract，核对来源、Activity身份、版本与摘要；输入输出、前后条件、DoD及已选公司政策以该合同为准，不从旧specific检查列表另立标准。执行者交付的是执行提案和原始证据，不是验收结论；独立通用Checker读取同一合同并用只读工具核实事实。模型自述、工具verified摘要或退出0不能代替原件，也不能替下一Activity判通过。

预算只引用冻结Activity Contract的 `budget` 与本run原绝对截止：业务受 `run.deadline_ms` 约束，收尾受 `run.cleanup_deadline_ms` 约束，实际可用时间取适用Activity预算和相应绝对截止的更早者。换Activity、恢复或新工具调用不重置剩余时间；不得挪用收尾窗口新增业务。

`agent_recovery` 仅声明方法可选能力，不是本次重试额度。只有本run实际冻结的 `runtime.checker_repair` 明确授权、剩余额度与原截止仍有效时，才按失败原因和证据进行允许的返工；没有该设置不自行增回合。保留原Task/run、动作身份和已成功成果；未知副作用先读回，未知不重做，不能换nonce或generation重放。返工不增加本次批次、评分、录制或发送授权，不重复已成功业务动作。Checker不执行业务写入，也不授予发送权。

## 执行上下文与工具边界

读取当前 Activity 的冻结合同、方法绑定及已授予的工具。沿用 Task/run、公司/租户/line、政策版本、对象范围、动作身份和绝对截止。现场只调用本 Activity 工具清单中的能力，参数取实际 schema。需要的能力未提供时交付已取得的原件及缺口，标记 `blocked/tool_unavailable`。不调用旧脚本、整段 Activity 处理器、裸 ADB 或 SQL。未知副作用按原动作读回，不换动作重试。

## 现场执行

仅使用原订单和持久数据读写，不需要手机、设备预检或设备锁。

## 输入与交付

- 输入 `Lead`：`douyin_id`、`profile_url`、`intent_grade`、`repeat_hits`、`status`。
- 输入 `Account`：`profile`、`sender_id`、`dm_paused`、`daily_cap`。
- 输入 `Device`：`serial`、`lock_holder`。
- 输入 `OutreachOrder`：`lead_record_id`、`result`。
- 更新 `OutreachOrder`：`lead_record_id`、`douyin_id`、`sender_id`、`script_id`、`message`、`result`。
- 输出 `Lead`：`status`、`send_status`、`script_version`、`feishu_record_id`、`reached_at`。`sender_id/script_id` 保留为原OutreachOrder事实，不伪造PG Lead同名列；`script_version` 对应本次原单批准话术版本。

公司、task/run、截止、源码及执行权从本次已授权任务上下文读取；正式宿主同时核对原冻结绑定。缺字段保持缺失并报告，不从示例或其他租户补。

## 操作

1. 读取同一原订单、账号、目标、批准正文摘要、持久 prepared/action 和发送回执。没有同会话的真实发送证据时按实际未知或受限结果处理，不写 sent。
2. 仅通过当前活动授予的原订单更新和关联 Lead 更新能力，按原动作写回飞书及 PG，再分别读回精确原行、字段及来源。两处有一处缺失或未证即保留实际进度；未知先读回，不重复执行已成功部分。无相关受控能力时保留原结果与工具缺口。
3. 交付已核原订单和 Lead 的 ID、结果、真实字段、两处回执与未决状态。本活动只读写原单，无需手机，不重复领单、不重新发送。

order_writeback 须绑定原订单及动作。随后用 order_read 或本轮授权的独立读取能力分别核飞书与 PG，两边结果不一致则保留未决。

## 成功条件

原动作身份、订单、账号、目标及批准正文摘要一致，发送事实、原Feishu订单及PG关联Lead字段均可独立读回。未知发送不写成功，写回回复丢失只读回，不重发。

## 副作用

只经已授权业务接口更新并读回同一原订单、发送状态和关联线索；不再取单或操作手机发送。

## 结果与验收

业务交付的一级键为`outputs.OutreachOrder`（对象）、`outputs.Lead`（对象）。逐项按合同字段交真实业务值。

用同一原订单的 record_id、原动作标识、正文哈希及受管发送的实际结果核写回；用关联 Lead 的真实 id、状态、send_status、script_version 和触达时间读回。Lead 行没有 intent_grade 列；如合同须核资格，等级应从原 comment.intent_grade 与同一原审批/订单原件核对。写回不发消息，不补评分。仍无可确认发送原件时保持原订单保护和未决状态，不以空时间、旧等级或已有 Lead 推断已发、送达或已读。

`evidence` 使用合同的作用域和角色分组，每个叶值只交一份本 Activity 已取得的可归档相对文件路径。引用终态宿主回执时，以 `host_receipt_dir`、斜杠、实际动作名和 `.json` 拼出路径，实际结果从原文件的 `/response/output/result` 读取。状态文字、哈希、数据库键及 JSON 指针本身不能当作文件。

## 宿主恢复能力声明

以下 `agent_recovery` 只描述可选能力，不能被解释为本次已选额度。实际是否允许返工及其次数只读本run冻结的 `runtime.checker_repair`；原授权、动作累计次数、未知不重做和绝对截止仍约束所有回合。

<!-- agent-recovery-policy -->
```json
{"agent_recovery":{"max_additional_turns":1}}
```
