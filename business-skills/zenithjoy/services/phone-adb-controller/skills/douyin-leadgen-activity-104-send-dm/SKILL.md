---
name: douyin-leadgen-activity-104-send-dm
description: 交出一次可核验的批准私信发送结果。用于执行已授权单次私信或接手同一触达 Activity；不执行整个工作流。
metadata:
  primary_execution: agent-v1
  version: 1.5.0
  activity_ref: douyin_lead_outreach.send_dm
  activity_version: 6.1.8
  validation: awaiting-real-run
  support_files: []
  method_role: single-activity
  instruction_dependencies: self-contained
---

# 交出一次可核验的批准私信发送结果

仅执行 `douyin_lead_outreach.send_dm`，业务合同版本 `6.1.8`。本方法自包含，普通任务不以旧Skill、Workflow母说明或Commander会话作为操作前置。

## 合同、执行提案与独立验收

读取本run冻结的完整当前Activity Contract，核对来源、Activity身份、版本与摘要；输入输出、前后条件、DoD及已选公司政策以该合同为准，不从旧specific检查列表另立标准。执行者交付的是执行提案和原始证据，不是验收结论；独立通用Checker读取同一合同并用只读工具核实事实。模型自述、工具verified摘要或退出0不能代替原件，也不能替下一Activity判通过。

预算只引用冻结Activity Contract的 `budget` 与本run原绝对截止：业务受 `run.deadline_ms` 约束，收尾受 `run.cleanup_deadline_ms` 约束，实际可用时间取适用Activity预算和相应绝对截止的更早者。换Activity、恢复或新工具调用不重置剩余时间；不得挪用收尾窗口新增业务。

`agent_recovery` 仅声明方法可选能力，不是本次重试额度。只有本run实际冻结的 `runtime.checker_repair` 明确授权、剩余额度与原截止仍有效时，才按失败原因和证据进行允许的返工；没有该设置不自行增回合。保留原Task/run、动作身份和已成功成果；未知副作用先读回，未知不重做，不能换nonce或generation重放。返工不增加本次批次、评分、录制或发送授权，不重复已成功业务动作。Checker不执行业务写入，也不授予发送权。

## 执行上下文与工具边界

读取当前 Activity 的冻结合同、方法绑定及已授予的工具。沿用 Task/run、公司/租户/line、政策版本、对象范围、动作身份和绝对截止。现场只调用本 Activity 工具清单中的能力，参数取实际 schema。需要的能力未提供时交付已取得的原件及缺口，标记 `blocked/tool_unavailable`。不调用旧脚本、整段 Activity 处理器、裸 ADB 或 SQL。未知副作用按原动作读回，不换动作重试。

## 现场执行

判断下一步手机操作时，按冻结的 `business.observation_mode` 执行。默认 `tree_first`，每次页面变化后先调用 `phone_tree`，用当前树的节点文本、状态和边界确定目标。树读取失败、为空、已过期，或缺少本步所需的字段或唯一目标时，立即用 `phone_screenshot` 取当前页面的原图，由 Agent 看图决定本步；截图路径和摘要不能代替实际画面。下一步重新按同样顺序取证。`vision_only` 直接看每一步的当前原图。两种路径都要求目标清楚，动作后核对新页面。

记录本步实际使用的观测方式和原件。截图可以支持其可见事实；提交身份、数值或发送证据时，还需满足冻结合同。工具若只接受树证据，保留截图并把该项标为证据不足；不得将截图当作树或推断缺失字段。实际发送按本 Activity 的单次发送协议执行。

## 输入与交付

- 输入 `Lead`：`douyin_id`、`profile_url`、`intent_grade`、`repeat_hits`、`status`。
- 输入 `Account`：`profile`、`sender_id`、`dm_paused`、`daily_cap`。
- 输入 `Device`：`serial`、`lock_holder`。
- 输入 `OutreachOrder`：原canonical合格未发送订单、批准话术快照及原资格证据。有界测试另输入 `OutreachScope`：本run冻结的唯一飞书 record_id、原comment_id、公司及来源身份。
- 输入 `RecipientQualification`：原订单关联的公司资格、103 评分存档与原生身份快照。
- 更新 `OutreachOrder`：`lead_record_id`、`douyin_id`、`sender_id`、`script_id`、`message`、`result`。

公司、task/run、截止、源码及执行权从本次已授权任务上下文读取；正式宿主同时核对原冻结绑定。缺字段保持缺失并报告，不从示例或其他租户补。

## 操作

1. 沿预检绑定读取同一公司原 canonical 订单、原 comment_id、稳定目标身份、来源、103 资格与原评分、批准话术版本和准确正文。exact 只接受冻结的唯一原飞书 record_id 与原 comment_id；company_queue 遵守本公司原排序、每次最多一单。不得临时选人、按昵称猜人或用另一订单填数。
2. 先核原订单、发送账号、暂停/额度及发送授权。历史 provider 评分须有原响应标识；Agent 评分须能核 scoring 身份、输入与答案摘要。读原持久动作及同会话证据；已发转写回，prepared/结果未知只核原件，不再发。
3. 从订单提供的身份和导航原件确认原生目标。发送前必须由受控持久状态机原子确认同订单、同账号、同正文摘要与唯一 action 的 prepared、独占执行权和唯一发送额度。必须由能消费该持久 action 的受控发送能力执行一次；通用坐标点击或文本输入不能承担发送动作。任一必需能力缺失时报告具体缺口，零发送。
4. 保存同一目标会话发送前后原件。核准确正文、新气泡增量、发送账号和平台提示；区分 sent、restricted、rate_limited、unknown。退出、超时或写回缺失时按原订单和会话读回，不换 action、不重复点击。发出、送达、已读分别按原件交付。

按冻结签名，用 order_read 核原订单及动作，order_claim 与 order_prepare 只能处理原订单。未匹配则拒发，不领取旁单。只有 dm_commit_once 接受并消耗相同原单的 prepared 额度时，才允许一次最终点击。工具回执未知保留原订单保护。

先用 order_read 核原单。正常树路径的 order_claim 用空参数。本人页的树无法确认发送账号时，读取当前原图并用 visual_observe 核 `dm_page` 与 `douyin_id`；必须显示 self 且完整账号相符，再传 `{"sender_observation":"该次独立读图动作名"}` 认领。无法核对时保持原单待处理。order_prepare 使用原单并保留其批准额度。

先读当前树或原图，由本 Activity 的 Agent 决定下一项操作。每个请求给一个新的动作名和一份 JSON 参数。

- 用 `dm_phone_step`，参数 `{"op":"open_target"}` 打开 prepared 绑定的目标链接。现场出现网页中转才选 `open_native`，有直接私信入口可选 `enter_chat`，入口藏在菜单才选 `open_menu`。这三个操作均传本次观测的唯一控件 `bounds`。每次只调用一步，回读新页面。
- 经已核对账号的主页或菜单进入私聊，可直接选择空编辑框。目标链接如果直接打开现有会话，先选 `check_recipient` 加头像 `bounds` 打开主页，读完整抖音号。与原订单一致后单独请求 `return_to_chat` 返回。选 `focus_editor` 加实际编辑框 `bounds` 聚焦，再以 `{"op":"type_message"}` 一次填入原订单批准正文。正文由宿主从 prepared 取。
- 草稿出现后重新读树或截图，核对正文，再选头像 `check_recipient`，读到准确账号后单独 `return_to_chat`。回到同一聊天，确认准确草稿与发送控件，调用 `dm_commit_once`，仅传 `{"send_bounds":"本次发送键边界"}`。宿主复核原单和风控，永久消费一次发送机会，执行一次最终点击。
- 使用视觉回退的步骤另传 `evidence_mode:"vision_only"`。树路径填稿后可凭留存的空编辑框截图切到视觉核对头像、身份和发送键。要求的身份或控件读不清时停在当前页面，留存原件。遇到动作结果未知，保留同一订单的占位，从已有证据读回。

## 成功条件

原订单、公司与来源、批准正文、当前发送账号和原生目标身份一致；prepare明确确认后最多执行一次发送。依据同一会话的新气泡增量及原件区分sent/restricted/rate_limited/unknown；只有满足当前合同成功条件才可提出success，受限不推定已发，unknown不能报发送成功。发出不等于送达或已读。

## 副作用

按原状态机领取原订单、记录prepared及尝试额度；只向本任务已授权的原生目标发送批准正文一次，并保存原始证据。模型/工具回执未知不重复发送。

## 结果与验收

已核实的订单结果放入 `outputs.OutreachOrder`。缺少可交付订单结果时，合同允许 `outputs={}`，仍须保留本轮可读证据。引用同一订单的读取、prepared、消费及发前发后原件中实际存在的部分。原订单待触达且未发送，仅能证明读取时的状态。发件号、批准正文或发送额度必须来自本次获准的权威输入；证据不足时保留原单和已有保护。未知时只读原动作，不能提交 sent、换订单或重复触发。

`evidence` 的两层键分别是合同的作用域与证据角色，每个叶值只填一份允许范围内、可归档原件的相对路径。运行级可用 `evidence.run.resource_identity` 引用输入中的 `resource_identity_ref`，它仅证明派定身份。已确认的终态宿主回执可放在 `evidence.run` 下对应角色，路径取本 Activity 的 `host_receipt_dir` 加斜杠、真实动作名和 `.json`。Checker 打开此文件后在 `/response/output/result` 读业务结果；JSON 指针不拼入文件路径。未知、在途回执及下一步尚未发生的操作不能作为完成证据。失败原因、状态、动作名和哈希都不是文件路径。协议若使用 `handoff` 别名，它也是同一份路径映射；只交一个映射。

## 宿主恢复能力声明

以下 `agent_recovery` 只描述可选能力，不能被解释为本次已选额度。实际是否允许返工及其次数只读本run冻结的 `runtime.checker_repair`；原授权、动作累计次数、未知不重做和绝对截止仍约束所有回合。

<!-- agent-recovery-policy -->
```json
{"agent_recovery":{"max_additional_turns":1}}
```
