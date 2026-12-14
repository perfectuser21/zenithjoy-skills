---
name: douyin-leadgen-activity-104-preflight
description: 取得已授权触达上下文。用于触达前核对发送账号、批准政策与资源或接手同一预检 Activity；不执行整个工作流。
metadata:
  primary_execution: agent-v1
  version: 1.4.20
  activity_ref: douyin_lead_outreach.preflight
  activity_version: 5.3.9
  validation: awaiting-real-run
  support_files: []
  method_role: single-activity
  instruction_dependencies: self-contained
---

# 取得已授权触达上下文

仅执行 `douyin_lead_outreach.preflight`，业务合同版本 `5.3.9`。本方法自包含，普通任务不以旧Skill、Workflow母说明或Commander会话作为操作前置。

## 合同、执行提案与独立验收

按本单冻结的 Activity 合同、公司政策和交件要求执行。子 Agent 直接读回关键业务结果，把原始回执与未确认项交给主 Agent。主 Agent 据此判断后续步骤，最终交付可从业务系统独立读回的记录。

预算只引用冻结Activity Contract的 `budget` 与本run原绝对截止：业务受 `run.deadline_ms` 约束，收尾受 `run.cleanup_deadline_ms` 约束，实际可用时间取适用Activity预算和相应绝对截止的更早者。换Activity、恢复或新工具调用不重置剩余时间；不得挪用收尾窗口新增业务。

恢复时沿用原 Task、run、动作身份和已完成成果。在本单授权和原截止内处理可恢复问题。写入、控制或发送结果未知时，先读回原动作和目标状态；未确认的动作不得重发。

## 执行上下文与工具边界

按整单剩余业务时间推进。方法失败时依据现场反馈调整，仍受阻就交回可复核原件和已试方法，供主 Agent 在本轮恢复。

子 Agent 只读自己的 Activity Skill、本单冻结输入和前序真实交件，现场逐步操作，不调用自写业务脚本、业务代理或预置执行器。只用本单授权的原生工具。涉及数据时，先核冻结公司配置与政策来源，再用获授权的 PostgreSQL 客户端核实际表、列和约束。

仅在获授权的原生客户端进程内读取本轮凭据引用。命令行、终端、日志和交件都不得输出连接串、密钥或原生异常。出错仅报脱敏错误类别、操作和未决范围。无法保证时停止。不调用业务服务、业务脚本或预制代理。涉及数据库时，按冻结授权直连 PostgreSQL，用参数化查询限定租户、公司、line 和目标范围。以原生读写和提交后独立读回的原件验收，不拼造旧协议回执。

只保存授权范围内的实际来源标识、表和字段、条件与非敏感绑定值、Task/run、时间及真实查询结果。写入须另有授权，用事务和原子条件防并发，核原行版本或唯一键、受影响行数、返回主键与提交结果。提交后另起查询独立读回同一行。冲突或结果未知时查原动作，禁止重写。缺实际证据或合同要求的签名时交未决，不代签。

按冻结任务身份、公司/租户、对象范围和截止执行，保存本轮原始业务响应。未知的副作用先读回原动作。缺少所需能力时交已有证据、具体缺口和 `blocked/tool_unavailable`。

## 通用底座 1.0 直连设备

沿操作段中本轮设备分配、真实双锁与现场 ADB 路径执行。

## 现场执行

每一步先直读当前设备控件树，出现过期、空树或缺项时用当前截图。根据实际所见决定一次操作，随后观察新页面。

沿本轮设备分配及预检锁，现场发起单次原生 ADB 观察并依据该结果决定一个动作。页面变化后先读当前控件树，树不足时看当前截图，再对操作后的实际界面取证。断线重连、归属变化或现场冲突时重新核对本轮设备与锁。

## 输入与交付

本预检只交宿主已正式分配并持久化的同一 Run 的 `run_tag/profile/serial`。正式派单与 Run 依据宿主冻结身份及独立 Brain 只读核对，不另创建运行账本；同一 run_tag 读回不是重复创建，不因它已存在而拒绝。核对 Task/run、公司、设备、账号和 owner 的完整绑定，身份冲突则停止，不借其他 Run 或换身份补齐。已持锁时只读回同一身份的既有锁，保留实际 acquire receipt，不重复发起领取或释放副作用；尚未取得资源仍按原授权与原精确协议执行，不以本说明新增权限。

开始条件只核配置、冻结身份与截止：确认本任务的公司/租户、设备与目标账号绑定、工具授权、资源 owner 计划和原绝对截止。登录态和取得锁的回执是执行后产物，不把尚未生成的产物当作开始输入；已有资源则核其真实归属，不接管其他 owner。实际登录、设备状态与本人锁/租约仍须在执行中核实，并以本轮原件交主 Agent 归档并读回。

- 输入 `Device`：`serial`、`host`及冻结的资源授权/owner 计划；已有 `lock_holder` 时提供真实归属，未取得锁不伪造持锁回执。
- 输入 `Account`：`platform`、`profile`、`sender_id`、`dm_paused`、`daily_cap`。
- 输出 `Device`：`online`、`call_state`、`lock_holder`。
- 输出 `Account`：`logged_in`。
- 输出 `Run`：`run_tag`、`profile`、`serial`。

公司、task/run、截止、源码及执行权从本次已授权任务上下文读取；正式宿主同时核对原冻结绑定。缺字段保持缺失并报告，不从示例或其他租户补。

## 操作

**原生执行**

读取 Worker 生成的 `workflow-run-input.json`。核对原 Task/run、机器、公司、租户、`binding_key`、`source_sha256`，只接受 `resources` 中实际冻结的 `managed-device-assignment/v1`。用当前受管配置核对 `profile`、物理设备 `device_binding.device_name`、ADB 目标 `device_binding.adb_serial`、本机端口 `device_binding.adb_port` 和账号属于同一派单。设备或身份缺失、不一致时，交 `blocked/tool_unavailable` 和本轮原件。

用获授权的飞书官方 API 与 PostgreSQL 客户端读回原飞书订单、PG 关联 Lead 及同一 102/103 来源。核公司、租户、完整收件号、实际发件号、待触达且未发送、批准正文精确原文和版本、一次授权的有效期、暂停、实际发送窗口、冷却及账号和公司当日剩余额度。冻结唯一订单时只读该单；冻结为公司队列时按该公司本轮已授权的范围与排序读取并只交同一原单。此步只读业务，缺任一事实、记录版本或授权时交具体缺口。

通过 Brain 的 `GET /api/brain/device-locks` 读同一物理设备。已有本轮租约只读回并沿用原回执。空闲且仍在业务窗口时，按本单绝对 `cleanup_deadline_ms` 减去申请时的当前毫秒时间，将剩余时长除以 60000 向上取整，显式传 `ttl_minutes`。仅在该时长为正且不超授权上限时，使用 `POST /api/brain/device-locks/acquire`，传物理 `device_name` 和本任务 UUID 作 `locked_by`。核对读回的 owner、`lease_version` 与原回执一致且 `expires_at` 覆盖收尾截止，不能为补时重复领取。将设备名、owner、原版本和到期时间随取得与读回原件交给清理，即使后续未能取得本机锁。中央确认后，通过来源已核的本机同一共享锁入口对冻结 `profile` 执行 `lock-status`，空闲时用 `lock-acquire-new` 取得本地锁，owner 为 `registered-<run_id>`，再读回。别人持有、调用结果未知、剩余期限不足或任一归属不可核时停在这里，把已经取得的资源和未决动作交给清理。

使用同一 `adb -P <adb_port> -s <adb_serial>` 现场操作。先执行 `shell -T uiautomator dump /sdcard/window.xml`，成功后读取 `shell -T cat /sdcard/window.xml`。树失败、过期、为空或缺所需字段/唯一控件时，直接用 `exec-out screencap -p` 查看当前原图。每次只做一个当前画面支持的动作，随后重新观察；后续步骤沿用本轮已验证连接和锁，遇到连接、归属或现场冲突才重新核对。

同时在本轮已授予工具的说明与实读回执中确认后续可按原始版本读取及条件更新同一记录、原子持久占用一次授权和额度、独立读回动作并归档可复核原件。这些通用能力缺失就交具体缺口，不以预检创建领单、准备或发送记录。双锁确认后，用同一设备实际核在线和通话空闲。根据当页树或截图找到唯一的「我」并打开，或者在已是本人主页时直接取证。读出本人主页标识和完整抖音号，与本轮权威发件号逐字核对，保留当前本人主页原件交下一步。挑战、PIN、登录不明或不符时停止。

交 `outputs.Device` 的 `online/call_state/lock_holder`、`outputs.Account` 的 `logged_in`、`outputs.Run` 的 `run_tag/profile/serial`。沿冻结合同的证据角色，通过运行目录内原件相对路径交实际订单与批准设置、账号原件、中央取得与读回、本地取得与读回，并指定唯一清理责任人。未发生、在途或未知操作保留其状态。

## 成功条件

公司104已启用、发送授权有效、实际账号/profile/serial一致、设备与通话空闲、本人租约和锁及暂停/额度均可读回；只交授权上下文，不领单、不发送。

## 副作用

读取公司政策、账号、设备与订单历史；取得本任务设备锁和中央租约。不领单、不准备发送、不发消息。

从 `workflow-run-input.json` 核原任务、租户、业务与收尾截止。读本机冻结 profile 的当前保护锁和 Brain 对应物理设备的中央租约，保存各自响应。锁当前空闲仅证明该次读回状态，仍须交本轮无在途动作及无本人占用的原件；归属不明保留保护。

## 结果与验收

按本轮合同 `evidence.run` 及对象角色引用原件。

从派单的 `resource_identity_ref` 与已授予的只读回执核对 Task/run、租户和公司、执行机器、设备/profile 及实际发送账号。预检开始时逐项核对冻结的原单、目标、联系规则、暂停开关、每日额度和批准话术的准确正文及来源。模板库存在一条文案、原单标为待触达或曾按原流程入队，都不能单独证明本次授权。若无绑定当前原单的批准正文、发送授权或目标账号，保留具体缺口且不领单，不替换对象或撰写话术。

已执行的结果分别交 `outputs.Device`、`outputs.Account`、`outputs.Run`，只填实际取得的字段。派定的机器和账号只证明预期绑定，在线、当前登录与取得锁须留本轮执行原件；预检尚未获准时不能宣称设备已核验。

`evidence` 按冻结合同的作用域和角色分组。每个叶值只引用本轮实际归档的原件相对路径；哈希和状态文字只用于核对原件。

## 宿主恢复能力声明

恢复次数、授权范围和截止以本单为准。已确认成功的动作不重复执行。

<!-- agent-recovery-policy -->
```json
{"agent_recovery":{"max_additional_turns":1}}
```
