---
name: douyin-leadgen-activity-102-preflight
description: 取得采集设备与账号执行上下文。用于采集预检、确认手机账号或接手同一预检 Activity；不执行整个工作流。
metadata:
  version: 0.12.9
  primary_execution: agent-v1
  activity_ref: douyin_video_processing.preflight
  activity_version: 2.6.8
  validation: awaiting-real-run
  support_files: []

  method_role: single-activity
  instruction_dependencies: self-contained

---

# 取得采集设备与账号执行上下文

仅执行调用方指定的 101 或 102 预检 Activity，使用本轮冻结的业务合同。

## 合同、执行提案与独立验收

读取本run冻结的完整当前Activity Contract，核对来源、Activity身份、版本与摘要；输入输出、前后条件、DoD及已选公司政策以该合同为准，不从旧specific检查列表另立标准。执行者交付的是执行提案和原始证据，不是验收结论；独立通用Checker读取同一合同并用只读工具核实事实。模型自述、工具verified摘要或退出0不能代替原件，也不能替下一Activity判通过。

预算只引用冻结Activity Contract的 `budget` 与本run原绝对截止：业务受 `run.deadline_ms` 约束，收尾受 `run.cleanup_deadline_ms` 约束，实际可用时间取适用Activity预算和相应绝对截止的更早者。换Activity、恢复或新工具调用不重置剩余时间；不得挪用收尾窗口新增业务。

`agent_recovery` 仅声明方法可选能力，不是本次重试额度。只有本run实际冻结的 `runtime.checker_repair` 明确授权、剩余额度与原截止仍有效时，才按失败原因和证据进行允许的返工；没有该设置不自行增回合。保留原Task/run、动作身份和已成功成果；未知副作用先读回，未知不重做，不能换nonce或generation重放。返工不增加本次批次、评分、录制或发送授权，不重复已成功业务动作。Checker不执行业务写入，也不授予发送权。

## 执行上下文与工具边界

读取当前 Activity 的冻结合同、方法绑定及已授予的工具。沿用 Task/run、公司/租户/line、政策版本、对象范围、动作身份和绝对截止。受管工具入口按本 Activity 工具清单调用，参数取实际 schema。需要的能力未提供时交付已取得的原件及缺口，标记 `blocked/tool_unavailable`。受管工具入口不直接使用 ADB；两种入口均禁止旧脚本、整段 Activity 处理器或未授权 SQL。未知副作用按原动作读回，不换动作重试。

## 通用底座 1.0 直连设备

正式派单使用主 Agent 交来的本次任务身份及 `resources.registered_activity`。沿用 Workflow Skill 交接的资源操作和自己的 `activity_key`。拿到本 Activity 的 `adb_server_socket` 与 `serial` 时，设 `ADB_SERVER_SOCKET` 并用 `adb -s <serial>` 现场操作。树用 `shell -T uiautomator dump /sdcard/window.xml`，成功后再用 `shell -T cat /sdcard/window.xml`；当前树读不到需要的信息时用 `shell -T screencap -p` 看原图。每次页面变化都重新观察，再决定一步。只执行本 Activity 已获授权的动作。公司、业务记录、转写或发送接口仍须有本单的实际授权。 先以本 Activity 的键申请 `lease_acquire`，确认获锁后按本步权限使用 `open_adb`。

从主 Agent 的原任务确认本次公司和预期账号。先确认同一设备的中央租约、本机归属和在线状态，再读取当前页面核账号。已持同一运行的锁时只读回一次；仅占到部分资源时交给本轮清场。

## 现场执行

判断下一步手机操作时，按冻结的 `business.observation_mode` 执行。默认 `tree_first`，每次页面变化后先调用 `phone_tree`，用当前树的节点文本、状态和边界确定目标。树读取失败、为空、已过期，或缺少本步所需的字段或唯一目标时，立即用 `phone_screenshot` 取当前页面的原图，由 Agent 看图决定本步；截图路径和摘要不能代替实际画面。下一步重新按同样顺序取证。`vision_only` 直接看每一步的当前原图。两种路径都要求目标清楚，动作后核对新页面。

记录本步实际使用的观测方式和原件。截图可以支持其可见事实；提交身份、数值或发送证据时，还需满足冻结合同。工具若只接受树证据，保留截图并把该项标为证据不足；不得将截图当作树或推断缺失字段。沿用预检的设备绑定和有效租约，出现重新连接、owner 变化或现场冲突才重新核对。

## 输入与交付

本预检只交宿主已正式分配并持久化的同一 Run 的 `run_tag/profile/serial`。正式派单和 Run 身份由宿主核对，Checker 独立读回本轮 Brain Task，不另创建运行账本；同一 run_tag 读回不是重复创建，不因它已存在而拒绝。核对 Task/run、公司、设备、账号和 owner 的完整绑定，身份冲突则停止，不借其他 Run 或换身份补齐。已持锁时只读回同一身份的既有锁，保留实际 acquire receipt，不重复发起领取或释放副作用；尚未取得资源仍按原授权与原精确协议执行，不以本说明新增权限。

开始条件只核配置、冻结身份与截止：确认本任务的公司/租户、设备与目标账号绑定、工具授权、资源 owner 计划和原绝对截止。登录态和取得锁的回执是执行后产物，不把尚未生成的产物当作开始输入；已有资源则核其真实归属，不接管其他 owner。实际登录、设备状态与本人锁/租约仍须在执行中核实，并以本轮原件交独立通用Checker验收。

输入调用者指定的设备类型（实体/云）、`host/profile/serial`、平台、目标原生账号、已启用公司配置及唯一 verified/enabled 账号绑定；还要有设备租约、本地锁和清理责任的实际工具与 owner 信息。101、102共享本方法，不为101复制一份预检。

交付 `Device.online/call_state/lock_holder`、`Account.logged_in/actual_id`、`Run.run_tag/profile/serial`，以及公司绑定、原生账号证据、锁读回、后续工具范围和唯一清理责任人。每个 true 都须有本轮原件。

## 操作

1. 用本轮公司配置核租户、line、设备类型、宿主、profile、serial 和唯一启用的目标账号。调用已授予的设备预检。核对真实硬件、在线与通话状态、中央租约及本地 owner。已有同一轮有效锁时沿用；他人持有、设备不符或部分取得时把已获资源准确交给清场。
2. 观察当前前台。已有本轮本人主页账号原件时读取原件，否则从当前画面逐步进入抖音「我」。用带本人主页标识的原件核对完整抖音号和昵称。纯视觉时须实际看清标签及完整值。详情页起始可按现场已授权的返回、桌面及应用入口导航；已有在途请求、录制归属不明、登录挑战或账号不符时停止。

   若当前是搜索编辑页，已确认成功的 `phone_back` 可能只收起键盘。按本步观察方式重新读取同一设备的页面。搜索框仍在、键盘已隐藏且原件能明确页内唯一返回控件时，在原绝对截止和授权内，按该控件当前边界或截图位置，用已授予的 `phone_tap` 以新的动作名作一次点击。随即观察新页面，按现场可见入口继续到「我」，取得本人主页后再核对完整抖音号。每次只选择当前原件支持的动作；看不清目标或已到截止时，交回已取得的证据和缺口。动作结果未知时先读回原动作，不重放、连按或沿用旧坐标。
3. 交付账号原件、设备状态、双层锁的实际取得或读回凭据、租约版本和唯一清场责任人。交给后的 Activity 继续用同一会话，不在每个 ADB 动作前重复执行本预检。

使用 phone_preflight 前核冻结 serial 和本轮 owner，不把手机网关原路径拼为本地附件。资源取得遵守先中央租约、后本地锁、再受管原生检查。保存本地与中央取得回执、中央租约版本和独立状态读回。按当前 delivery.report 交 `identity.frozen`、`identity.company`、`handoff.account`、`handoff.local_acquire`、`handoff.central_acquire` 的原件。

若有 `resource_identity_ref`，据其核对本任务冻结的公司、账号、设备和 owner 作用域。它只给出预期绑定；当前账号、设备状态和锁须用本轮独立原件读回。

纯视觉需要持久化可见事实时，先从本 Activity 的 phone_screenshot 取得原始 PNG，再调用 `visual_observe`，args 含一个 JSON 字符串，对象只含 `image_action` 与 `fields`。前者取该截图的实际动作名，后者只列本次需要的可见字段。读取返回的 raw_object_fields，并核 task/run、activity、profile、serial、image_action、image_sha256 与独立 verifier 回执。一张图缺字段时保留 null；屏上明确的 0 保留原文。 本人原生主页须能辨认账号标签，按冻结合同观察完整 douyin_id、nickname。沿本人入口导航和相同设备的前后台原件证明归属；静态冻结账号不能证明本机登录。

## 成功条件

设备实际在线、通话空闲、公司绑定唯一有效、实际原生账号匹配、本人资源授权读回成立、后续操作与清理责任明确。这里只交预检上下文，不搜索、不领视频、不录音、不采评论、不改设备台账镜像状态。

## 副作用

实际副作用限于获授权的设备/账号页面导航、运行取证工件，以及本次明确由本活动领取的设备租约/本地锁。不开搜索、不改账号、不发布；如定位工具需视觉外发，只有当前任务已批准的既有服务可接收必要画面，不新增接收方。

本 Activity 已获只读事实能力时，通过本轮注册工具调用 `run_read_fact`，action_name 填本次唯一名。args 每次只含一个已授权的事实名，如 `["run.identity"]`。沿宿主的本轮绑定读取，不传 Task ID、设备号、过滤条件或文件路径。先核回执的 `/response/output/result` 中 status、source 和实际 facts；unavailable 就保留返回的 reason 并报告证据缺口。同一份有效回执可在本 Activity 重用。

按开工条件读 `brain.task` 核原派单及租户、`run.identity` 核 task/run、截止与清理截止。需要当前步骤或本轮尝试时读 `run.progress`。需要确认资源时读 `phone_lease` 核 local_ownership、central_ownership；own/free/foreign/unknown 是观察状态。标为 own 时还要对照本任务 owner 和实际设备，foreign 或 unknown 时不能抢占。取得锁与只读核对分别留原件。

## 结果与验收

预检交 `outputs.Device`、`outputs.Account`、`outputs.Run`，只填写已核实的合同字段。预期绑定不能证明手机在线、已登录或已取得锁。用 `company_snapshot` 空 args 读本轮公司、租户、冻结版本和已绑定账号。只有当前预检还需某项政策时，才按已授予的工具说明读取对应字段的页；核对同一版本与该字段完整性。若宿主返回 `host_tool_response_limit` 或未确认结果，保留宿主错误，缺少的设备和账号事实保持未知。

`evidence` 的两层键分别是合同的作用域与证据角色，每个叶值只填一份允许范围内、可归档原件的相对路径。运行级可用 `evidence.run.resource_identity` 引用输入中的 `resource_identity_ref`，它仅证明派定身份。已确认的终态宿主回执可放在 `evidence.run` 下对应角色，路径取本 Activity 的 `host_receipt_dir` 加斜杠、真实动作名和 `.json`。Checker 打开此文件后在 `/response/output/result` 读业务结果；JSON 指针不拼入文件路径。未知、在途回执及下一步尚未发生的操作不能作为完成证据。失败原因、状态、动作名和哈希都不是文件路径。协议若使用 `handoff` 别名，它也是同一份路径映射；只交一个映射。

## 宿主恢复能力声明

以下 `agent_recovery` 只描述可选能力，不能被解释为本次已选额度。实际是否允许返工及其次数只读本run冻结的 `runtime.checker_repair`；原授权、动作累计次数、未知不重做和绝对截止仍约束所有回合。

<!-- agent-recovery-policy -->
```json
{"agent_recovery":{"max_additional_turns":1}}
```
