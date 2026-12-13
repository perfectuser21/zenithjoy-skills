---
name: douyin-leadgen-activity-104-send-dm
description: 交出一次可核验的批准私信发送结果。用于执行已授权单次私信或接手同一触达 Activity；不执行整个工作流。
metadata:
  primary_execution: agent-v1
  version: 1.6.5
  activity_ref: douyin_lead_outreach.send_dm
  activity_version: 6.2.2
  validation: awaiting-real-run
  support_files: []
  method_role: single-activity
  instruction_dependencies: self-contained
---

# 交出一次可核验的批准私信发送结果

仅执行 `douyin_lead_outreach.send_dm`，业务合同版本 `6.2.2`。本方法自包含，普通任务不以旧Skill、Workflow母说明或Commander会话作为操作前置。

## 合同、执行提案与独立验收

按本单冻结的 Activity 合同、公司政策和交件要求执行。子 Agent 直接读回关键业务结果，把原始回执与未确认项交给主 Agent。主 Agent 据此判断后续步骤，最终交付可从业务系统独立读回的记录。

预算只引用冻结Activity Contract的 `budget` 与本run原绝对截止：业务受 `run.deadline_ms` 约束，收尾受 `run.cleanup_deadline_ms` 约束，实际可用时间取适用Activity预算和相应绝对截止的更早者。换Activity、恢复或新工具调用不重置剩余时间；不得挪用收尾窗口新增业务。

恢复时沿用原 Task、run、动作身份和已完成成果。在本单授权和原截止内处理可恢复问题。写入、控制或发送结果未知时，先读回原动作和目标状态；未确认的动作不得重发。

## 执行上下文与工具边界

子 Agent 只读自己的 Activity Skill、本单冻结输入和前序真实交件，现场逐步操作，不调用自写业务脚本、业务代理或预置执行器。只用本单授权的原生工具。涉及数据时，先核冻结公司配置与政策来源，再用获授权的 PostgreSQL 客户端核实际表、列和约束。查询与写入均限本租户、公司、line 和目标主键，使用绑定参数、最小字段及原行条件，提交后另查正本。凭据只用本轮已授权的安全引用，禁止写进交件或日志。缺权限、合同要求的签名或原件时如实交缺口，不代签。

按冻结任务身份、公司/租户、对象范围和截止执行，保存本轮原始业务响应。未知的副作用先读回原动作。缺少所需能力时交已有证据、具体缺口和 `blocked/tool_unavailable`。

## 现场执行

每一步先直读当前设备控件树，出现过期、空树或缺项时用当前截图。根据实际所见决定一次操作，随后观察新页面。

沿本轮设备分配及预检锁，现场发起单次原生 ADB 观察并依据该结果决定一个动作。页面变化后先读当前控件树，树不足时看当前截图，再对操作后的实际界面取证。断线重连、归属变化或现场冲突时重新核对本轮设备与锁。

## 输入与交付

- 输入 `Lead`：`douyin_id`、`profile_url`、`intent_grade`、`repeat_hits`、`status`。
- 输入 `Account`：`profile`、`sender_id`、`dm_paused`、`daily_cap`。
- 输入 `Device`：`serial`、`lock_holder`。
- 输入 `OutreachOrder`：原canonical合格未发送订单、批准话术快照及原资格证据。有界测试另输入 `OutreachScope`：本run冻结的唯一飞书 record_id、原comment_id、公司及来源身份。
- 输入 `RecipientQualification`：原订单关联的公司资格、103 评分存档与原生身份快照。
- 更新 `OutreachOrder`：`lead_record_id`、`douyin_id`、`sender_id`、`script_id`、`message`、`result`。

公司、task/run、截止、源码及执行权从本次已授权任务上下文读取；正式宿主同时核对原冻结绑定。缺字段保持缺失并报告，不从示例或其他租户补。

## 操作

**原生执行**

1. 读取 Worker 提供的 `workflow-run-input.json` 和预检原件。核对本轮 Task/run、公司、租户、机器、绑定与截止，沿冻结的 `managed-device-assignment/v1` 使用同一 ADB 连接和本人双锁。用获授权的飞书官方 API 与 PostgreSQL 客户端重新读原飞书订单、PG 关联 Lead 和同一 102/103 来源。核完整发件号、收件号、批准的准确正文、版本和摘要，核本次发送授权、窗口、暂停和额度。保留订单版本、原动作标识、权威读回。已有已发或已消费未决动作时只查该动作，禁止点击或另找订单。
2. 核实原订单具备本轮所需的原子版本条件更新能力，缺失则停止，禁止用先读后覆盖替代。按已核版本，沿原单状态机将同一待发送原单认领后置为 `prepared`，每次更新后独立读回同一单。认领和准备不占用发送授权。已有 prepared 但无法证明是本轮本人、且未执行或登记过尝试时，保留原单保护。无法对该公司、原单版本和同一动作做原子条件更新时，交 `blocked/tool_unavailable`。
3. 现场逐步操作手机。每次用同一 `adb -P <adb_port> -s <adb_serial>` 执行 `shell -T uiautomator dump /sdcard/window.xml`、读回当前 XML；树不够时用 `exec-out screencap -p` 直接查看当前原图。一次操作后重新观察。本人主页保留能核完整发件号的 `sender`。进入同一会话，留空草稿和已有气泡的 `baseline`。通过本轮获准的通用输入操作录入准确正文，读回内容，但此时不发送。保留准确草稿的 `draft`。从同一会话打开对方头像，读出完整抖音号并保存 `recipient`。返回同一会话，核准确草稿及唯一发送按钮，保存 `returned`。图片或树需实际查看；任何一项无法核实即停在当前状态。
4. 发送前核设备锁、前台、返回页面证据、唯一按钮及批准正文。用本轮获授权的 PostgreSQL 事务在共享账中原子登记一次尝试，在同一个原子操作内，按原单当前版本核公司、账号、收件人、正文摘要及授权，核授权和发送窗口未过期，并在该公司和账号实际共用的额度账上预留同一次尝试。登记须独立读回，并明确本进程首次占有唯一尝试；本地文件、历史占位回执、未知回复或任一不一致均不能授权点击。读回登记后马上核同一设备与屏幕，无页面漂移时，子 Agent 从当前唯一发送按钮的边界选择实际点，直接执行一次 `adb -P <adb_port> -s <adb_serial> shell -T input tap <x> <y>`。不使用循环、不补第二次；已登记后发现页面、账号、锁或截止变化，保留原授权保护并报告未决。
5. 记录原始命令执行回执，读取同一会话的发后原件及平台提示。对照 `baseline`，只有新出现且能绑定同一账户、同一会话及准确正文的发件气泡才能提出 `sent`；明确平台限制可提出 `restricted` 或 `rate_limited`。ADB 退出成功本身不能证明发送。失联、缺原件或不能确定时标 `unknown`，以后只独立读回同一动作和同一会话，禁止再次点击。保留尝试登记与读回、发送前后和平台原件，交写回 Activity。发送事实不代表送达或已读。

若可用工具只有读取原单、缺少可独立读回的通用原子尝试登记、额度占用或原始取证能力，保留原件和具体缺口，交 `blocked/tool_unavailable`。未获本轮授权的真实收件人不得作为验收目标。

## 成功条件

原订单、公司与来源、批准正文、当前发送账号和原生目标身份一致；prepare明确确认后最多执行一次发送。依据同一会话的新气泡增量及原件区分sent/restricted/rate_limited/unknown；只有满足当前合同成功条件才可提出success，受限不推定已发，unknown不能报发送成功。发出不等于送达或已读。

## 副作用

按原状态机领取原订单、记录prepared及尝试额度；只向本任务已授权的原生目标发送批准正文一次，并保存原始证据。模型/工具回执未知不重复发送。

## 结果与验收

按本轮合同 `evidence.run` 及对象角色引用原件。

已核实的订单结果放入 `outputs.OutreachOrder`。缺少可交付订单结果时，合同允许 `outputs={}`，仍须保留本轮可读证据。引用同一订单的读取、prepared、消费及发前发后原件中实际存在的部分。原订单待触达且未发送，仅能证明读取时的状态。发件号、批准正文或发送额度必须来自本次获准的权威输入；证据不足时保留原单和已有保护。未知时只读原动作，不能提交 sent、换订单或重复触发。

`evidence` 按冻结合同的作用域和角色分组。每个叶值只引用本轮实际归档的原件相对路径；哈希和状态文字只用于核对原件。

## 宿主恢复能力声明

恢复次数、授权范围和截止以本单为准。已确认成功的动作不重复执行。

<!-- agent-recovery-policy -->
```json
{"agent_recovery":{"max_additional_turns":1}}
```
