---
name: douyin-leadgen-activity-104-preflight
description: 取得已授权触达上下文。用于触达前核对发送账号、批准政策与资源或接手同一预检 Activity；不执行整个工作流。
metadata:
  primary_execution: agent-v1
  version: 1.4.14
  activity_ref: douyin_lead_outreach.preflight
  activity_version: 5.3.6
  validation: awaiting-real-run
  support_files: []
  method_role: single-activity
  instruction_dependencies: self-contained
---

# 取得已授权触达上下文

仅执行 `douyin_lead_outreach.preflight`，业务合同版本 `5.3.6`。本方法自包含，普通任务不以旧Skill、Workflow母说明或Commander会话作为操作前置。

## 合同、执行提案与独立验收

按本单冻结的 Activity 合同、公司政策和交件要求执行。子 Agent 直接读回关键业务结果，把原始回执与未确认项交给主 Agent。主 Agent 据此判断后续步骤，最终交付可从业务系统独立读回的记录。

预算只引用冻结Activity Contract的 `budget` 与本run原绝对截止：业务受 `run.deadline_ms` 约束，收尾受 `run.cleanup_deadline_ms` 约束，实际可用时间取适用Activity预算和相应绝对截止的更早者。换Activity、恢复或新工具调用不重置剩余时间；不得挪用收尾窗口新增业务。

恢复时沿用原 Task、run、动作身份和已完成成果。在本单授权和原截止内处理可恢复问题。写入、控制或发送结果未知时，先读回原动作和目标状态；未确认的动作不得重发。

## 执行上下文与工具边界

原生任务以操作段的原生执行方法为准。下文具体注册工具和回执格式只适用于已冻结旧版。

读取当前 Activity 的冻结合同、方法绑定及已授予的工具。沿用 Task/run、公司/租户/line、政策版本、对象范围、动作身份和绝对截止。已注册旧版才按本 Activity 的冻结工具清单调用，参数取该旧版 schema。需要的能力未提供时交付已取得的原件及缺口，标记 `blocked/tool_unavailable`。旧注册入口的受管工具不直接使用 ADB。原生入口沿本次设备分配由 Agent 当场操作，不使用旧脚本、整段 Activity 处理器或未授权 SQL。未知副作用按原动作读回，不换动作重试。

## 通用底座 1.0 直连设备

原生任务沿操作段中本轮设备分配、真实双锁与现场 ADB 路径执行。已注册旧版沿原有冻结接口。

## 现场执行

原生任务以操作段的原生执行方法为准。下文具体注册工具和回执格式只适用于已冻结旧版。

判断下一步手机操作时，按冻结的 `business.observation_mode` 执行。默认 `tree_first`，每次页面变化后先调用 `phone_tree`，用当前树的节点文本、状态和边界确定目标。树读取失败、为空、已过期，或缺少本步所需的字段或唯一目标时，立即用 `phone_screenshot` 取当前页面的原图，由 Agent 看图决定本步；截图路径和摘要不能代替实际画面。下一步重新按同样顺序取证。`vision_only` 直接看每一步的当前原图。两种路径都要求目标清楚，动作后核对新页面。

记录本步实际使用的观测方式和原件。截图可以支持其可见事实；提交身份、数值或发送证据时，还需满足冻结合同。工具若只接受树证据，保留截图并把该项标为证据不足；不得将截图当作树或推断缺失字段。沿用预检的设备绑定和有效租约，出现重新连接、owner 变化或现场冲突才重新核对。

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

从本轮 `POST /business` 调用 `inspect_outreach_preflight {}`，核原单、发件人、收件人、原 102/103 来源及 `approval`、`window`、`risk`。仅当实查的原单待处理、允许一次动作、窗口及额度均有效且 `ready` 为真时推进。必要时用 `inspect_outreach_order {}` 只读同一原单状态。

本轮主 Agent 明确交接原生模式时，读取 Worker 生成的 `workflow-run-input.json`。核对原 Task/run、机器、公司、租户、`binding_key`、`source_sha256`，只接受 `resources` 中实际冻结的 `managed-device-assignment/v1`。用当前受管配置核对 `profile`、物理设备 `device_binding.device_name`、ADB 目标 `device_binding.adb_serial`、本机端口 `device_binding.adb_port` 和账号属于同一派单。设备或身份缺失、不一致时，交 `blocked/tool_unavailable` 和本轮原件。只有明确冻结为已注册旧版的任务才读后文旧版分支。

先从本单获准的业务只读入口核同一原订单及来源、公司、发送账号、批准正文原文和版本、发送授权、暂停、实际发送窗口、冷却及每日额度。订单显式限定时沿用冻结的唯一原单。若冻结为公司队列，服务须提供当前范围及排序，后续只取同一原单。本步不领单、不准备、不发送。缺事实或授权时保留证据，直接交主 Agent。

通过 Brain 的 `GET /api/brain/device-locks` 读同一物理设备。中央租约空闲时，沿正式接口用该 `device_name`、本任务 UUID 作 `locked_by` 取得租约，以冻结身份为授权依据。读回同一 owner、到期和返回的 `lease_version`，已有本轮租约只读回并沿用原回执。中央确认后，通过来源已核的本机同一共享锁入口对冻结 `profile` 执行 `lock-status`，空闲时用 `lock-acquire-new` 取得本地锁，owner 为 `registered-<run_id>`，再读回。别人持有、调用结果未知、剩余期限不足或任一归属不可核时停在这里，把已经取得的资源和未决动作交给清理。

使用同一 `adb -P <adb_port> -s <adb_serial>` 现场操作。默认 `tree_first`，先执行 `shell -T uiautomator dump /sdcard/window.xml`，成功后读取 `shell -T cat /sdcard/window.xml`。树失败、过期、为空或缺所需字段/唯一控件时，直接用 `shell -T screencap -p` 查看当前原图。冻结输入明确选 `vision_only` 时，每一步直接看当前原图。每次只做一个当前画面支持的动作，随后重新观察；后续步骤沿用本轮已验证连接和锁，遇到连接、归属或现场冲突才重新核对。

双锁确认后，用同一设备实际核在线和通话空闲。根据当页树或截图找到唯一的「我」并打开，或者在已是本人主页时直接取证。读出本人主页标识和完整抖音号，与本轮权威发件号逐字核对，保留当前本人主页原件交下一步。挑战、PIN、登录不明或不符时停止。

交 `outputs.Device` 的 `online/call_state/lock_holder`、`outputs.Account` 的 `logged_in`、`outputs.Run` 的 `run_tag/profile/serial`。沿冻结合同的证据角色，通过运行目录内原件相对路径交实际订单与批准设置、账号原件、中央取得与读回、本地取得与读回，并指定唯一清理责任人。未发生、在途或未知操作保留其状态。

**已注册旧版**

以下只适用于明确冻结为已注册旧版的任务。

正式派单时使用主 Agent 交来的本次任务身份、设备分配和租约。通过当前环境的通用设备能力读回本单归属，沿用本单已分配的连接。拿到本 Activity 的 `adb_server_socket` 与 `serial` 时，设 `ADB_SERVER_SOCKET` 并用 `adb -s <serial>` 现场操作。树用 `shell -T uiautomator dump /sdcard/window.xml`，成功后再用 `shell -T cat /sdcard/window.xml`；当前树读不到需要的信息时用 `shell -T screencap -p` 看原图。每次页面变化都重新观察，再决定一步。只执行本 Activity 已获授权的动作。公司、业务记录、转写或发送接口仍须有本单的实际授权。 先以本 Activity 的键申请 `lease_acquire`，确认获锁后按本步权限使用 `open_adb`。

只核对原订单、允许的账号、设备与当前登录身份，不领单、不发送。暂停、额度和发送窗口仍从已批准的业务设置取得。

1. 读本轮冻结公司、line、原发送账号、设备/profile/serial、授权范围、批准话术版本、暂停/冷却/额度和真实运行身份。精确订单测试要有唯一原订单及来源。缺值或暂停时原样报告。
2. 使用允许的设备预检，核真实设备在线、通话空闲及本轮双锁。通过当前抖音本人主页原件核实际发送账号，保留同一原件、设备绑定和有效租约交给下一步。不切账号或设备；不同人持锁、身份不符、挑战或 PIN 均停止。
3. 保留公司、账号、授权、现行可用额度、资源状态和清理责任。预检不认领、不准备、不发送订单。

若有 `resource_identity_ref`，据其核对本任务冻结的公司、账号、设备和 owner 作用域。它只给出预期绑定；当前账号、设备状态和锁须用本轮独立原件读回。 核对账号后保留当前本人主页交给发送 Activity。open_target 会从此页只读复核发件号，再打开原单链接。

当需要打开本人主页时，仅调用已授予的 `phone_open_self`。tree_first 由 Agent 从当前树选定唯一底部「我」，传 `args=[刚返回的 phone_tree 动作名,所选节点的原始 bounds 字符串]`。随后用新树核本人页的完整抖音号。控件树读不到唯一本人入口时，以及 vision_only 模式下，先用 `phone_screenshot` 看见唯一底部「我」，以 `visual_observe` 读取 `{image_action,fields:["dm_self_tab_bounds"]}`，再传 `args=[同一截图动作名,同一独立观察动作名]` 给 phone_open_self。宿主在设备锁内核原图及当前画面，归属或位置不明确时不点击。已在本人页时直接取新图，独立观察 `dm_page=self` 与 `douyin_id`，和实际派定号逐字相符后保持此页，交付绑定及原件。

## 成功条件

公司104已启用、发送授权有效、实际账号/profile/serial一致、设备与通话空闲、本人租约和锁及暂停/额度均可读回；只交授权上下文，不领单、不发送。

## 副作用

读取公司政策、账号、设备与订单历史；取得本任务设备锁和中央租约。不领单、不准备发送、不发消息。

本 Activity 已获只读事实能力时，通过本轮注册工具调用 `run_read_fact`，action_name 填本次唯一名。args 每次只含一个已授权的事实名，如 `["run.identity"]`。沿宿主的本轮绑定读取，不传 Task ID、设备号、过滤条件或文件路径。先核回执的 `/response/output/result` 中 status、source 和实际 facts；unavailable 就保留返回的 reason 并报告证据缺口。同一份有效回执可在本 Activity 重用。

按开工条件读 `brain.task` 核原派单及租户、`run.identity` 核 task/run、截止与清理截止。需要当前步骤或本轮尝试时读 `run.progress`。需要确认资源时读 `phone_lease` 核 local_ownership、central_ownership；own/free/foreign/unknown 是观察状态。标为 own 时还要对照本任务 owner 和实际设备，foreign 或 unknown 时不能抢占。取得锁与只读核对分别留原件。

## 结果与验收

从派单的 `resource_identity_ref` 与已授予的只读回执核对 Task/run、租户和公司、执行机器、设备/profile 及实际发送账号。预检开始时逐项核对冻结的原单、目标、联系规则、暂停开关、每日额度和批准话术的准确正文及来源。模板库存在一条文案、原单标为待触达或曾按原流程入队，都不能单独证明本次授权。若无绑定当前原单的批准正文、发送授权或目标账号，保留具体缺口且不领单，不替换对象或撰写话术。

已执行的结果分别交 `outputs.Device`、`outputs.Account`、`outputs.Run`，只填实际取得的字段。派定的机器和账号只证明预期绑定，在线、当前登录与取得锁须留本轮执行原件；预检尚未获准时不能宣称设备已核验。

`evidence` 的两层键分别是合同的作用域与证据角色，每个叶值只填一份允许范围内、可归档原件的相对路径。运行级可用 `evidence.run.resource_identity` 引用输入中的 `resource_identity_ref`，它仅证明派定身份。已确认的终态宿主回执可放在 `evidence.run` 下对应角色，路径取本 Activity 的 `host_receipt_dir` 加斜杠、真实动作名和 `.json`。主 Agent 交接时打开此文件后在 `/response/output/result` 读业务结果；JSON 指针不拼入文件路径。未知、在途回执及下一步尚未发生的操作不能作为完成证据。失败原因、状态、动作名和哈希都不是文件路径。协议若使用 `handoff` 别名，它也是同一份路径映射；只交一个映射。

## 宿主恢复能力声明

恢复次数、授权范围和截止以本单为准。已确认成功的动作不重复执行。

<!-- agent-recovery-policy -->
```json
{"agent_recovery":{"max_additional_turns":1}}
```
