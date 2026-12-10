---
name: douyin-leadgen-activity-104-cleanup
description: 归位触达现场并保留未决发送。用于触达收尾、失败后保护订单或接手同一收尾 Activity；不执行整个工作流。
metadata:
  primary_execution: agent-v1
  version: 0.7.11
  activity_ref: douyin_lead_outreach.cleanup
  activity_version: 3.5.6
  validation: awaiting-real-run
  support_files: []
  method_role: single-activity
  instruction_dependencies: self-contained
---

# 归位触达现场并保留未决发送

仅执行 `douyin_lead_outreach.cleanup`，业务合同版本 `3.5.6`。本方法自包含，普通任务不以旧Skill、Workflow母说明或Commander会话作为操作前置。

## 合同、执行提案与独立验收

按本单冻结的 Activity 合同、公司政策和交件要求执行。子 Agent 直接读回关键业务结果，把原始回执与未确认项交给主 Agent。主 Agent 据此判断后续步骤，最终交付可从业务系统独立读回的记录。

预算只引用冻结Activity Contract的 `budget` 与本run原绝对截止：业务受 `run.deadline_ms` 约束，收尾受 `run.cleanup_deadline_ms` 约束，实际可用时间取适用Activity预算和相应绝对截止的更早者。换Activity、恢复或新工具调用不重置剩余时间；不得挪用收尾窗口新增业务。

恢复时沿用原 Task、run、动作身份和已完成成果。在本单授权和原截止内处理可恢复问题。写入、控制或发送结果未知时，先读回原动作和目标状态；未确认的动作不得重发。

## 执行上下文与工具边界

按冻结任务身份、公司/租户、对象范围和截止执行，保存本轮原始业务响应。未知的副作用先读回原动作。缺少所需能力时交已有证据、具体缺口和 `blocked/tool_unavailable`。

## 通用底座 1.0 直连设备

沿操作段中本轮设备分配、真实双锁与现场 ADB 路径执行。

## 现场执行

按冻结的 `business.observation_mode` 现场操作。默认 `tree_first`：先对当前设备读控件树，出现过期、空树或缺项时用当下截图。冻结任务明确选择 `vision_only` 时，直接看每一步的当前原图。截图须实际查看。操作后观察新页面。

沿本轮设备分配及预检锁，现场发起单次原生 ADB 观察并依据该结果决定一个动作。页面变化后先读当前控件树，树不足时看当前截图，再对操作后的实际界面取证。断线重连、归属变化或现场冲突时重新核对本轮设备与锁。

## 输入与交付

本 Activity 只交本轮收尾阶段状态，以及本run动作、锁和业务租约的可核验证据；`Run.status` 在此表示收尾阶段的交付状态，不是整条 Workflow 已结束。Workflow 真正终态只能在收尾通过后由宿主生成，不要求先读到尚未生成的 Workflow 终态才允许通过本 Activity。已无本轮动作时须引用可核验账本和锁/租约原件，不能只凭自述；原生在途或资源归属未知时，保留对应本人资源，不强清、不重放；发送结果未知时，保留原发送依据及必要的订单保护，不补发。已独立证明原生停稳且归属明确的设备锁仍按原合同安全归还，不因仅发送结果未知而保留全部设备资源。

收尾开始只需本run冻结身份、原截止和可读取的执行/资源事实入口；不能以尚未生成的锁回执阻止开始收尾核对。若尚未开工，且通过运行账本、动作记录及资源当前读回独立证明本run没有动作、在途请求、锁或租约，则交付无本run资源的证据，不操作手机、不关闭应用、不领取或释放资源，也不触碰其他 owner。缺回执不等于没有动作；不能证明上述事实或存在未知时，未知保留，不重放、不强清。以下停止、归位和释放步骤仅适用于已确认的本人资源。

- 输入 `Device`：冻结 `serial`及资源读回入口；`lock_holder`按实际存在情况读取，不要求未开工run先有持锁回执。
- 输入 `Run`：`run_tag`。
- 输出 `Device`：`lock_holder`。
- 输出 `Run`：本 Activity 收尾阶段的 `status`。

公司、task/run、截止、源码及执行权从本次已授权任务上下文读取；正式宿主同时核对原冻结绑定。缺字段保持缺失并报告，不从示例或其他租户补。

## 操作

**原生执行**

用本轮 `POST /business` 的 `inspect_outreach_order {}` 核同一订单；相关动作已停且确认属本人并可释放时，调用 `release_outreach_order {}` 后读回。prepared、已发送与未知状态依据原保护处理；本步不会重新发送。

读取 Worker 生成的 `workflow-run-input.json`。核对原 Task/run、机器、公司、租户、`binding_key`、`source_sha256`，只接受 `resources` 中实际冻结的 `managed-device-assignment/v1`。用当前受管配置核对 `profile`、物理设备 `device_binding.device_name`、ADB 目标 `device_binding.adb_serial`、本机端口 `device_binding.adb_port` 和账号属于同一派单。设备或身份缺失、不一致时，交 `blocked/tool_unavailable` 和本轮原件。

先读本轮原订单、动作账本和预检交件。核本轮是否拥有原订单认领、本地共享锁和中央租约，分别使用本机 `lock-status` 与 Brain `GET /api/brain/device-locks` 读回。只有独立确认尚未开工且没有本轮在途动作、锁或业务租约时，才交无本人资源证据。缺回执或某把锁当前空闲不能单独证明本轮无动作。有人接管、归属不明或相关动作仍在途时保留原证据和对应保护。

通过实际授权的订单服务读回同一原订单和同一 action。只释放本轮真实持有、尚未 prepared 且原状态机允许安全回队列的订单认领，释放后独立读回。`prepared`、`sent`、`unknown` 的保护和证据均保留，无权威终态不补发、不重领。订单状态未决与手机是否已停稳分别核对。

使用同一 `adb -P <adb_port> -s <adb_serial>` 现场操作。默认 `tree_first`，先执行 `shell -T uiautomator dump /sdcard/window.xml`，成功后读取 `shell -T cat /sdcard/window.xml`。树失败、过期、为空或缺所需字段/唯一控件时，直接用 `shell -T screencap -p` 查看当前原图。冻结输入明确选 `vision_only` 时，每一步直接看当前原图。每次只做一个当前画面支持的动作，随后重新观察；后续步骤沿用本轮已验证连接和锁，遇到连接、归属或现场冲突才重新核对。

只有本人双锁已确认且有关动作已停稳时才操作曾使用的手机。若本轮实际改变输入法，按原会话记录和当前系统实际状态恢复一次并独立读回。无相关记录或原状态未知时保留缺口，不强清。按当前画面归位到合同规定的安全位置，读回实际前台；未操作手机的本轮不做归位动作。仅发送结果未知但设备已独立核实停稳时，可以归还本人设备锁，继续保留原订单保护。

确认符合释放条件时，按原顺序用本机同一锁入口对原 `profile` 执行 `lock-release-exact`，只传原 `registered-<run_id>` owner，保存终态并再次读回。本机结果未知时先查原结果，保留中央租约。确认本机已释放或独立证明本轮从未取得本地锁且无设备动作后，沿正式 Brain 释放入口提交原物理 `device_name`、原任务 owner 与 `expected_lease_version`，独立读回。版本或 owner 有冲突就保留证据，不仅凭 owner 释放，不接管新锁。

按冻结合同交实际 `outputs.Device` 与本次收尾的 `outputs.Run`；没有可交对象或本人资源时可交 `outputs={}`，仍须交当轮证据。按实际合同角色引用原订单、设备和本人租约的原件相对路径，业务结果与收尾状态分开报告。

## 成功条件

未开工且已独立证明无本run动作、在途请求、锁或租约时，以该无资源证明交付收尾结果，不要求产生手机归位或释放回执；其余分支按实际本人资源核验如下条件。

只清理本任务现场，未prepared的本人claim按原状态机释放，prepared/已发/unknown保护保留；设备和租约归位读回，业务未决独立列出。

## 副作用

可能关闭本次应用、回安全桌面、释放本人安全可释放的claim/设备锁/中央租约；不解除未决发送保护，不碰其他owner。

从 `workflow-run-input.json` 核原任务、租户、业务与收尾截止。读本机冻结 profile 的当前保护锁和 Brain 对应物理设备的中央租约，保存各自响应。锁当前空闲仅证明该次读回状态，仍须交本轮无在途动作及无本人占用的原件；归属不明保留保护。

## 结果与验收

按本轮合同 `evidence.run` 及对象角色引用原件。

正常收尾同时交 `outputs.Device` 和 `outputs.Run`。若没有可交付这两个对象的业务结果，合同允许 `outputs={}`，仍须保留当轮可读证据。引用原单状态和受保护动作的读回、设备前台和本人租约等独立原件。确实未开工且无在途和本人资源须分别有据；一条订单回执或一条前台回执不能证明全部清理完毕。保持 prepared、已发、未知动作的原保护。

`evidence` 按冻结合同的作用域和角色分组。每个叶值只引用本轮实际归档的原件相对路径；哈希和状态文字只用于核对原件。

## 宿主恢复能力声明

恢复次数、授权范围和截止以本单为准。已确认成功的动作不重复执行。

<!-- agent-recovery-policy -->
```json
{"agent_recovery":{"max_additional_turns":1}}
```
