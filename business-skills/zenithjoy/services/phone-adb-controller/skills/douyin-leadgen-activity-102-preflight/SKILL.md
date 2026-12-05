---
name: douyin-leadgen-activity-102-preflight
description: 取得采集设备与账号执行上下文。用于采集预检、确认手机账号或接手同一预检 Activity；不执行整个工作流。
metadata:
  change_summary: "处理受管预检从已证实的抖音视频详情页起步"
  version: 0.12.1
  primary_execution: agent-v1
  primary_hosts:
    - official-child-v1
  execution_transports:
    - raw-model-v1
  activity_ref: douyin_video_processing.preflight
  activity_version: 2.6.6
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

本活动所需的宿主能力以当前合同的 `required_host_tools` 为准，沿用运行器提供的统一工具入口和回执格式。

本文件就是本 Activity 的操作方法；不要求加载 Workflow 母 Skill 或旧业务 Skill。Workflow 决定活动顺序，本方法只完成当前输入指定的活动。

- 输入须明确真实 `task_id`、`run_id/run_tag`、`activity_ref`、公司/租户/业务线、公司配置与政策版本、处理范围、业务及收尾截止、实际工具与授权。已有 Task 只读回，不重复建单；缺身份或范围由调用方补齐，不从示例、最新目录或其他租户借值。
- 正式 Workflow 宿主给出的合同原件、方法/源码摘要、绑定、资源 owner 和工具 schema 都要核对；校验失败停止。普通 API 单 Activity 任务使用本任务明确授予、来源和作用域已核的工具，不伪造 Workflow ACK、actor、broker request 或冻结合同，也不因缺正式绑定而擅自切为手工模式。
- 下文是所需能力和已存在的操作名示例，不是新的工具注册或写入授权。用当前真实 schema/已部署签名确定调用；缺少合法单活动工具就报 `tool_unavailable`，不启动整条 Workflow、原 Activity handler 或任意裸 RPC/SQL顶替。保留原运行权限与公司校验。
- `execution_transport=raw-model-v1` 时不运行 shell、SSH、插件或子会话，只输出宿主 schema 的一个意图：`inspect`、`phone`、`business` 或 `finish`；`phone` 使用 `command,args`，`business` 使用 `operation,input`。不夹带最终 status/result。`finish` 只停止提意图，业务结果由独立通用Checker依据当前合同和宿主原始证据核验。
- 已绑定 child/失败接手只使用该次交接授予的工具和操作。旧 owner/child、连接或原生操作终态不明就保留隔离；不通过新 run、nonce 或 generation 重置次数。`resume` 仅在原宿主明确授予时按原共享额度执行，不能因为读了本 Skill 新增恢复权。返工必须另有本次冻结的 `runtime.checker_repair`，不能由方法声明推断额度。
- 原生调用采用本次工具已验证的执行超时并受当前合同剩余预算约束。工具返回running/session不是失败或已停止，沿同一session等真实返回，不并发重试或换EID；预算不足不启动新动作，未知终态由原owner收尾。
- 副作用保留同一持久动作身份；回执未知先读回，不换 ID 重交。数据与字段写入走已授权业务接口，凭据只经组织凭据工具/1Password取得，放入工具进程，不进正文、参数回显或日志。到业务截止停止新增业务，保留收尾预算。

## 输入与交付

本预检只交宿主已正式分配并持久化的同一 Run 的 `run_tag/profile/serial`。正式派单和 Run 身份由宿主核对，Checker 独立读回本轮 Brain Task，不另创建运行账本；同一 run_tag 读回不是重复创建，不因它已存在而拒绝。核对 Task/run、公司、设备、账号和 owner 的完整绑定，身份冲突则停止，不借其他 Run 或换身份补齐。已持锁时只读回同一身份的既有锁，保留实际 acquire receipt，不重复发起领取或释放副作用；尚未取得资源仍按原授权与原精确协议执行，不以本说明新增权限。

开始条件只核配置、冻结身份与截止：确认本任务的公司/租户、设备与目标账号绑定、工具授权、资源 owner 计划和原绝对截止。登录态和取得锁的回执是执行后产物，不把尚未生成的产物当作开始输入；已有资源则核其真实归属，不接管其他 owner。实际登录、设备状态与本人锁/租约仍须在执行中核实，并以本轮原件交独立通用Checker验收。

输入调用者指定的设备类型（实体/云）、`host/profile/serial`、平台、目标原生账号、已启用公司配置及唯一 verified/enabled 账号绑定；还要有设备租约、本地锁和清理责任的实际工具与 owner 信息。101、102共享本方法，不为101复制一份预检。

交付 `Device.online/call_state/lock_holder`、`Account.logged_in/actual_id`、`Run.run_tag/profile/serial`，以及公司绑定、原生账号证据、锁读回、后续工具范围和唯一清理责任人。每个 true 都须有本轮原件。

## 操作

1. 从宿主冻结输入取得本次 Task、Run 和设备身份，读回公司配置、设备注册和工具来源。执行 Agent 的 Brain 工具用于设备租约。公司、租户、line、profile、serial与目标账号须精确对应；按配置的明确启用/授权字段判断，不靠名字或昵称猜。注册表的在线状态不代替实际设备检查。
2. 用冻结硬件 serial 核中央锁，按本轮 Task 取得或读回既有中央租约，再为本轮本地 owner 执行 `lock-acquire-new` 或读回原锁。只有两把锁都确认归本轮才继续。发现他人占用或设备未注册时停止。保留宿主返回的本地与中央取得回执，记录 owner、中央租约版本和独立状态读回。
   在提供 `brain device-locks/acquire` 的宿主上，参数 `device_name` 取冻结硬件 serial，`locked_by` 取本轮中央 owner。中央 owner 是当前 Brain Task 的 UUID。`task_id` 不能替代 `locked_by`。如填写 `ttl_minutes`，从当前合同和剩余预算取值。中央锁确认后，本地领锁使用冻结的本地 owner。
3. 确认两把锁后，用受管设备通道核验目标硬件 serial、在线、前台和通话状态。按当前签名使用 `preflight`、`status` 或 `window`。设备离线、身份不符或通话未空闲时停止，按本轮清理责任交接已取得的锁。手机网关返回的原始路径只作来源线索，不把它拼接成运行目录下的附件。
4. 准备读取本轮本人账号。已有原生账号成功回执，就按冻结绑定核对实际抖音号并交件。账号、公司或设备不符、登录挑战、PIN/验证码、风控时停止，不自行切号或换设备。
   - 持有效授权准备抖音前台。已经在前台时直接观察，需要打开时按原流程打开。判断起点只用本轮最近的原生前台原件，可用已获授权的 `native-readback` 读取 `preflight.foreground`。`open_app=app_foreground` 只表示抖音已在前台，不能据此判断已离开原页面。正常起点沿用原流程。
   - 详情起点恢复限于首次账号读取之前。只接受同一冻结设备上新鲜原生前台明确为 `com.ss.android.ugc.aweme/.detail.ui.DetailActivity` 或同包的全限定等价写法。双锁须仍归本轮且有效，同轮动作回执须确认无在途或未知动作。`native-readback` 中 `operations.native_process_count` 须为 0、`operations.live_pids` 须为空，并确认本轮未启动录制或已知录制均有停止原件。接手记录不全或发现旧录制未确认结束时停止。仅在当前 schema 已允许相应工具、剩余业务时间能覆盖恢复及原账号核验、未遇到挑战或账号冲突时进入。已开始账号读取或固定视图取证后，不进入恢复分支。
   - 在该分支调用一次 `close-app`。必须有同轮终态成功回执，且实际 `foreground=` 能确认已回设备桌面。仅退出 0、前台缺失或非抖音包不构成桌面证据，不能确认就停止。确认桌面后，按现有签名调用一次 `open-app`。复开必须终态成功且新鲜原生前台确认已经回到可继续本人账号核验的抖音页面。仍在详情、前台未知、挑战或其他账号迹象一律停止，不再关闭或复开。
   - 前台和授权符合原合同后，调用 `account-current` 读取本轮本人账号。恢复不增加账号读取、固定视图或视觉点击次数，也不改变取证标识。
   - 仅在本轮账号调用已结束并明确返回 `visual_required` 时，使用当前工具中可用的截图和取证能力。若超时、终态未知、缺权限，或返回 `own_profile_unverified`，交接实际原因。
   - 用 `snapshot-evidence` 保存 `<本轮本地锁owner>-account-view`，查看这张本轮原图。若需取回文件，用已经绑定的 `fetch-native` 读取同名 PNG。截图不清楚、没有可识别的抖音本人入口、打不开原图或不在抖音前台时停止。
   - 以图中原始像素坐标定位抖音底部明确可见的「我」入口，调用一次 `account-visual-tap X Y SNAPSHOT_ID EVIDENCE_ID`。`SNAPSHOT_ID` 使用刚刚得到的 `<本轮本地锁owner>-account-view`，`EVIDENCE_ID` 使用 `<本轮本地锁owner>-account-tap`。回执部分成功或状态未知时保留现场，不重复点击。
   - 点击确认结束后，使用新本轮 run_tag 前缀的证据 ID 调用 `account-current EID --verify-own-profile`，只读检查本人主页。以原生本人页证据比对冻结抖音号。成功后直接交付本轮原件。截图用于定位本人入口。账号比对以原生本人页的控件树为准。
5. 确定后续资源由谁持有、谁收尾。输出真实中央 owner/lease version、本地 owner、资源截止及清理责任；后续 Activity沿用，不把 Task UUID、manual owner、工具 nonce混为同一身份。

## 成功条件

设备实际在线、通话空闲、公司绑定唯一有效、实际原生账号匹配、本人资源授权读回成立、后续操作与清理责任明确。这里只交预检上下文，不搜索、不领视频、不录音、不采评论、不改设备台账镜像状态。

## 副作用

实际副作用限于获授权的设备/账号页面导航、运行取证工件，以及本次明确由本活动领取的设备租约/本地锁。不开搜索、不改账号、不发布；如定位工具需视觉外发，只有当前任务已批准的既有服务可接收必要画面，不新增接收方。

## 结果与验收

完工报告使用合同声明的角色。冻结身份放在 `identity.frozen`，引用本轮宿主的 `checker-input/identity.json`。公司和政策原件放在 `identity.company`，引用公司配置成功的完整回执。原生账号、取得本地锁和取得中央锁的回执分别放在 `handoff.account`、`handoff.local_acquire` 和 `handoff.central_acquire`。每个角色都用本轮实际工具回执路径，宿主据此生成完工报告。

按当前合同的 `delivery` 交件：业务值写入 `outputs`，把工具实际返回、可独立读回的原件相对路径放入 `handoff`，按本轮或对象标识和证据用途归组。较大的媒体交带原件摘要的回执，由原媒体读回工具复核。旧文中的证据要求由这些实际引用满足。

交付本次 Activity 的实际 `task_id/run_id/activity_ref`、`status`、`stop_reason`、输入对象身份、逐项结果、实际新增/历史/重复/未决计数、持久读回和证据位置、工具/模型实际调用与未知项、资源交接及副作用。工具或模型回执缺失写 unknown，不填 0；明确未调用才填 0。

执行提案中的 `success` 必须有本Activity合同要求的真实产物证据，仍须独立通用Checker验收；已提交部分成果但未达目标记 `partial`；缺授权、来源或工具记 `blocked`；实际调用失败记 `failed`；真实无输入记 `skipped/empty`。业务上的真实拒绝、无语音、捕获失败、空队列分别记录。Agent文字、脚本退出0、收尾成功都不能替代业务验收，不能据此替下一个 Activity 报成功。

## 宿主恢复能力声明

以下 `agent_recovery` 只描述可选能力，不能被解释为本次已选额度。实际是否允许返工及其次数只读本run冻结的 `runtime.checker_repair`；原授权、动作累计次数、未知不重做和绝对截止仍约束所有回合。

<!-- agent-recovery-policy -->
```json
{"agent_recovery":{"max_additional_turns":1}}
```
