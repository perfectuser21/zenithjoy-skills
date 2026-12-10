---
name: douyin-leadgen-activity-102-cleanup
description: 归位采集现场并释放本人资源。用于采集流程收尾、失败后清理或接手同一收尾 Activity；不执行整个工作流。
metadata:
  version: 0.11.20
  primary_execution: agent-v1
  activity_ref: douyin_video_processing.cleanup
  activity_version: 2.6.11
  validation: awaiting-real-run
  support_files: []

  method_role: single-activity
  instruction_dependencies: self-contained

---

# 归位采集现场并释放本人资源

仅执行 `douyin_video_processing.cleanup`，使用业务合同版本 `2.6.11`。方法版本变化不修改Activity身份或公司业务政策。本版为说明重写，离线校验不等于实机验收。

## 合同、执行提案与独立验收

按本单冻结的 Activity 合同、公司政策和交件要求执行。子 Agent 直接读回关键业务结果，把原始回执与未确认项交给主 Agent。主 Agent 据此判断后续步骤，最终交付可从业务系统独立读回的记录。

预算只引用冻结Activity Contract的 `budget` 与本run原绝对截止：业务受 `run.deadline_ms` 约束，收尾受 `run.cleanup_deadline_ms` 约束，实际可用时间取适用Activity预算和相应绝对截止的更早者。换Activity、恢复或新工具调用不重置剩余时间；不得挪用收尾窗口新增业务。

恢复时沿用原 Task、run、动作身份和已完成成果。在本单授权和原截止内处理可恢复问题。写入、控制或发送结果未知时，先读回原动作和目标状态；未确认的动作不得重发。

## 执行上下文与工具边界

主 Agent 从本轮冻结派单模式选择分支。无头 Codex 的原生 Workflow 走下文原生收尾，输入缺字段时交未决，不能转入旧版。明确冻结为已注册旧版的原任务沿用后文的旧版入口。两种模式均按本单原截止收尾。

## 原生收尾

**对齐本轮身份。** 读取 Worker 生成的 `workflow-run-input.json`，核对原 Task/run、机器、公司、租户、`binding_key` 和 `source_sha256`。有 `managed-device-assignment/v1` 时，使用同物理设备、`profile`、ADB 端口和 serial。打开预检交件引用的 `handoff.local_acquire`、`handoff.central_acquire`，读取真实取得或恢复的原回执，核本地 owner 为 `registered-<run_id>`、Brain owner 为本任务 UUID，记录中央原 `lease_version`。冻结分配只证明该设备属于本单上下文，实际是否取得锁须读原件和锁当前状态。

**先只读核对。** 核对本轮动作日志、录制、输入法变更、视频认领及其它业务写入的真实终态。读取本机原保护锁的 `lock-status` 和 Brain `GET /api/brain/device-locks`。若动作与锁账本确证本轮未曾占用设备或业务资源，交无资源证据，不操作 ADB，不关闭应用，不调用释放。只有中央先取成功且能独立证明本机锁从未取得、未运行设备动作时，可只释放已确认属于本轮的中央租约。缺回执或锁当前空闲不能单独证明无资源。任一 owner 或版本不符时保留原证据，不能补领、回收或抢占。仍有在途或结果未知时保留相关保护，交具体动作及进程。原状态不明时不关闭、不重做业务动作。

**归位实际使用的设备。** 本人双锁已核对、相关动作已有终态时才操作手机。若本轮已确认录制或切换输入法，按原动作记录核对本轮进程或原先输入法，恢复后独立读回。不能确认恢复或进程已停时保留保护。按合同归位安全桌面，通过冻结的 ADB 端口和 serial 先读当前控件树，缺当前字段时看当前截图。一次只做一个有当前证据支持的动作，再重读实际前台，按合同和系统实际默认 launcher 核实。若仅取得过锁且确定没接触手机，不做归位动作。

**释放本人资源。** 本轮实际认领的视频须用同一公司、原 VID 和原批次的受信业务读写按原租约条件释放，再读回，留 `video_release` 与 `video_readback`。102 的受管业务服务可用时，从本轮实际认领回执确定 VID，用 `inspect_videos` 核原行归属、用 `release_video` 提交该 VID，并保存实际 `released=true` 回执，再用 `inspect_videos` 读终态。三个操作中的单次输入均只含 `video_id`。没有认领且已有独立证明时保持原行；实际认领而缺正式原子释放入口时交未决，不能拿设备锁完成代替业务释放。设备和业务的结局分别记录。

达到运行合同的释放条件后，先通过来源可核的本机原锁入口为同一 `profile` 用 `lock-release-exact` 传原 owner，只释放确认取得的本地锁，保存真实释放回执和 `lock-status` 读回。无法确认本地是否释放时，保留中央锁，交未决。释放结果不明时先从原入口查实，不能重发。确认本地锁已释放或从未持有后，以 `POST /api/brain/device-locks/release` 提交原物理 `device_name`、原 `locked_by` 和 `expected_lease_version`，记录原始释放回执，再读回中央当前状态。遇到版本不匹配（409）时保存拒绝和后续只读事实，不降级为只凭 owner 释放，也不追着新版本发送释放。

**交件。** 交本轮确认归位、实际本人锁的释放和读回、真实业务结果、剩余资源及清理责任。若释放回执已确证终态而读回时新 owner 已取得该资源，只证明本轮资源已释放，保留新 owner 的读回，不修改新锁。不把收尾成功当成采集成功。原生证据引用运行目录内实际原件的相对路径；无资源分支也须交当轮证据。原生分支到此结束。

## 已注册旧版

读取当前 Activity 的冻结合同、方法绑定及已授予的工具。沿用 Task/run、公司/租户/line、政策版本、对象范围、动作身份和绝对截止。已注册旧版的工具入口按本任务冻结的工具清单调用，参数取该版本的实际 schema。恢复只沿用本轮原动作和原件。需要的能力未提供时交取得的原件及缺口，标记 `blocked/tool_unavailable`。

## 现场执行

在调用设备释放前，用 `phone_input_ime []` 查同一任务的输入会话账本，这一步不操作设备。收到 `restore_required` 或 `restore_attempted` 时，先用 `phone_input_ime [input_session]` 独立读回当前输入法。若已确认 `restored`，保留这次读回即可。需要恢复且原会话从未尝试恢复时，才调用一次 `phone_input_restore [input_session]`，之后再独立读回。恢复已尝试且无法核清时保留原回执。交同一任务和输入会话的初始输入法及独立匹配的归还读回原件。设备拒绝恢复、输入动作仍在途或读回无法确认时，保留设备锁和未决回执。收尾不重新输入。

判断下一步手机操作时，按冻结的 `business.observation_mode` 执行。默认 `tree_first`，每次页面变化后先调用 `phone_tree`，用当前树的节点文本、状态和边界确定目标。树读取失败、为空、已过期，或缺少本步所需的字段或唯一目标时，立即用 `phone_screenshot` 取当前页面的原图，由 Agent 看图决定本步；截图路径和摘要不能代替实际画面。下一步重新按同样顺序取证。`vision_only` 直接看每一步的当前原图。两种路径都要求目标清楚，动作后核对新页面。

记录本步实际使用的观测方式和原件。截图可以支持其可见事实；提交身份、数值或发送证据时，还需满足冻结合同。工具若只接受树证据，保留截图并把该项标为证据不足；不得将截图当作树或推断缺失字段。沿用预检的设备绑定和有效租约，出现重新连接、owner 变化或现场冲突才重新核对。

## 输入与交付

本 Activity 只交本轮收尾阶段状态，以及本run动作、锁和业务租约的可核验证据；`Run.status` 在此表示收尾阶段的交付状态，不是整条 Workflow 已结束。Workflow 真正终态只能在收尾通过后由宿主生成，不要求先读到尚未生成的 Workflow 终态才允许通过本 Activity。已无本轮动作时须引用可核验账本和锁/租约原件，不能只凭自述；未知仍保留本人资源、未决状态及原发送依据，不强清、不重放。

101、102共用本 Activity。输入本run最后已确认状态、成果/异常、实际资源清单及owner、在途原生请求/录制PID、本人视频租约、清理责任分工与截止。输出逐项停止/归位/释放/读回结果、未决资源、当前已知业务结果和恢复条件。

若本 Activity 获授 `record_read` 和 `record_update`，先以一个 JSON 字符串调用 `record_read`，仅包含 `{"video_id":"本轮已认领的 VID"}`，填入实际 VID。释放后用同一参数读回。仅当 process_status 为本 run 的「处理中」且 harvest_batch 等于本 run 时，使用 `record_update` 提交 `key`（仅 video_id）、`expected`（原读回的 video_url、discovery_metrics、process_status、harvest_batch、judgment_status）和空 `changes`。工具按本轮释放规则重置状态；随后同键再读回。更新返回未执行时记录真实归属；第三方或已终结的业务状态不能再次变更。交本轮原更新与读回回执。按合同的角色将实际回执分别归为 `video_release` 与 `video_readback`。读回明确本轮从未认领时，交原行读回和前序进度，保持原状态。

从本轮宿主调用及同业务行读回确定认领义务。101 仅发现和只读时，若未发出认领且业务行无本轮租约，按业务认领不适用记录，仍核对设备锁；102 实际认领则逐项处理并读回本轮资源。认领义务未知时保留相应资源，不猜测。

收尾开始只需本run冻结身份、原截止和可读取的执行/资源事实入口；不能以尚未生成的锁回执阻止开始收尾核对。若尚未开工，且通过运行账本、动作记录及资源当前读回独立证明本run没有动作、在途请求、锁或租约，则交付无本run资源的证据，不操作手机、不关闭应用、不领取或释放资源，也不触碰其他 owner。缺回执不等于没有动作；不能证明上述事实或存在未知时，未知保留，不重放、不强清。以下停止、归位和释放步骤仅适用于已确认的本人资源。

## 操作

1. 先核本 run 动作账本、真实成功/失败业务、设备双锁和视频租约。Agent 如获授 `run_read_fact`，每次 args 只能是一个事实名的字符串数组。用 `["run.progress"]` 读前序状态、`["phone_lease"]` 读双锁、`["brain.device_lock"]` 读中央锁，按需用 `["run.identity"]` 或 `["brain.task"]`。原生操作回执从本单运行记录读回。不要把 宿主的 `host.receipts`、`pg.rows` 等工具名交给 Agent 的 `run_read_fact`。独立证明确实未开工且无本人资源时交无操作回执。缺回执不能证明无资源。
2. 确认本人已开始的原生操作、录制和业务写入的实际终态。已验前序进度、实际本人双锁及新鲜前台足以厘清本轮现场且没有在途或未知动作时，直接进入已授权的归位与释放。归属不明或在途未知时保留并交接，不重复业务动作。
3. 按合同要求退回安全桌面。当前获授这两个工具且已核实本人资源时，先调用无参数的 `phone_close_app` 并保存终态 `close_control`。每次 `phone_return_safe_desktop` 只发送一次 Home。Agent 读实际前台与默认 launcher，按当前状态决定是否再按一次，本轮最多三次。保留最终成功回执为 `desktop_control`；再调用 `phone_foreground` 独立读回实际前台包为 `foreground_readback`，与默认 launcher 比对。初始前台只能作为操作前状态。没有明确的读回或包名不一致时保留未决。仅获授其他归位工具时按冻结合同使用已有工具和原件。按本轮归属和原租约版本释放本人的视频租约、设备双锁，并分别读回；生成了释放请求不能当成锁已释放。获授 `phone_release` 时先交这次工具的终态，再用相应锁事实读回实际已空闲；旧回执不充当释放后读回。归位或释放缺工具时保留实际状态和责任人。101 纯发现没有视频认领须有账本及原行依据。
4. 本 Activity 只交收尾结果及未决责任，不因清场成功改写前置业务失败。

## 成功条件

未开工且已独立证明无本run动作、在途请求、锁或租约时，以该无资源证明交付收尾结果，不要求产生手机归位或释放回执；其余分支按实际本人资源核验如下条件。

所有应由本活动处置的本人进程、应用、租约均有真实终态/读回；明确交宿主的资源另标 `handed_to_owner`，直到宿主free证据才算全资源释放。未决项不隐去、不报全清。

## 副作用

会停止本人的已确认进程、关闭本次应用、回HOME及精确释放本人租约/锁，保存终态工件。不能操作其他owner进程、重启共享服务、清除未知动作或改业务资格/评分。

本 Activity 已获只读事实能力时，通过本轮注册工具调用 `run_read_fact`，action_name 填本次唯一名。args 每次只含一个已授权的事实名，如 `["run.identity"]`。沿宿主的本轮绑定读取，不传 Task ID、设备号、过滤条件或文件路径。先核回执的 `/response/output/result` 中 status、source 和实际 facts；unavailable 就保留返回的 reason 并报告证据缺口。同一份有效回执可在本 Activity 重用。

先用 `run.identity` 与 `brain.task` 核对原任务和收尾截止。用 `run.progress` 读当前尝试与既有观察，再读 `phone_lease` 的 local_ownership、central_ownership；own/free/foreign/unknown 是各自观察的状态。free 只证明该次读回时这把锁空闲，不能单凭它推断本轮没有在途动作。foreign/unknown 不释放，只有归属和操作结局均可证实才按合同收尾。

## 结果与验收

已取得现场结果时，同时交 `outputs.Device` 和 `outputs.Run`。合同也允许 `outputs={}`；此分支仍需提交当轮可读证据，由主 Agent 核对无资源、归还成功或仍未决的具体分支。引用已终止的本人资源操作及有效读回；一条前台回执只证明前台状态。缺少锁或在途动作的独立证据时不能宣称无资源或清理成功。

`evidence` 的两层键分别是合同的作用域与证据角色，每个叶值只填一份允许范围内、可归档原件的相对路径。运行级可用 `evidence.run.resource_identity` 引用输入中的 `resource_identity_ref`，它仅证明派定身份。已确认的终态宿主回执可放在 `evidence.run` 下对应角色，路径取本 Activity 的 `host_receipt_dir` 加斜杠、真实动作名和 `.json`。主 Agent 交接时打开此文件后在 `/response/output/result` 读业务结果；JSON 指针不拼入文件路径。未知、在途回执及下一步尚未发生的操作不能作为完成证据。失败原因、状态、动作名和哈希都不是文件路径。协议若使用 `handoff` 别名，它也是同一份路径映射；只交一个映射。

## 宿主恢复能力声明

恢复次数、授权范围和截止以本单为准。已确认成功的动作不重复执行。

<!-- agent-recovery-policy -->
```json
{"agent_recovery":{"max_additional_turns":1}}
```
