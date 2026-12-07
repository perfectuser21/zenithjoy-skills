---
name: douyin-leadgen-activity-102-cleanup
description: 归位采集现场并释放本人资源。用于采集流程收尾、失败后清理或接手同一收尾 Activity；不执行整个工作流。
metadata:
  version: 0.11.9
  primary_execution: agent-v1
  activity_ref: douyin_video_processing.cleanup
  activity_version: 2.6.7
  validation: awaiting-real-run
  support_files: []

  method_role: single-activity
  instruction_dependencies: self-contained

---

# 归位采集现场并释放本人资源

仅执行 `douyin_video_processing.cleanup`，使用业务合同版本 `2.6.7`。方法版本变化不修改Activity身份或公司业务政策。本版为说明重写，离线校验不等于实机验收。

## 合同、执行提案与独立验收

读取本run冻结的完整当前Activity Contract，核对来源、Activity身份、版本与摘要；输入输出、前后条件、DoD及已选公司政策以该合同为准，不从旧specific检查列表另立标准。执行者交付的是执行提案和原始证据，不是验收结论；独立通用Checker读取同一合同并用只读工具核实事实。模型自述、工具verified摘要或退出0不能代替原件，也不能替下一Activity判通过。

预算只引用冻结Activity Contract的 `budget` 与本run原绝对截止：业务受 `run.deadline_ms` 约束，收尾受 `run.cleanup_deadline_ms` 约束，实际可用时间取适用Activity预算和相应绝对截止的更早者。换Activity、恢复或新工具调用不重置剩余时间；不得挪用收尾窗口新增业务。

`agent_recovery` 仅声明方法可选能力，不是本次重试额度。只有本run实际冻结的 `runtime.checker_repair` 明确授权、剩余额度与原截止仍有效时，才按失败原因和证据进行允许的返工；没有该设置不自行增回合。保留原Task/run、动作身份和已成功成果；未知副作用先读回，未知不重做，不能换nonce或generation重放。返工不增加本次批次、评分、录制或发送授权，不重复已成功业务动作。Checker不执行业务写入，也不授予发送权。

## 执行上下文与工具边界

读取当前 Activity 的冻结合同、方法绑定及已授予的工具。沿用 Task/run、公司/租户/line、政策版本、对象范围、动作身份和绝对截止。现场只调用本 Activity 工具清单中的能力，参数取实际 schema。需要的能力未提供时交付已取得的原件及缺口，标记 `blocked/tool_unavailable`。不调用旧脚本、整段 Activity 处理器、裸 ADB 或 SQL。未知副作用按原动作读回，不换动作重试。

## 现场执行

判断下一步手机操作时，按冻结的 `business.observation_mode` 执行。默认 `tree_first`，每次页面变化后先调用 `phone_tree`，用当前树的节点文本、状态和边界确定目标。树读取失败、为空、已过期，或缺少本步所需的字段或唯一目标时，立即用 `phone_screenshot` 取当前页面的原图，由 Agent 看图决定本步；截图路径和摘要不能代替实际画面。下一步重新按同样顺序取证。`vision_only` 直接看每一步的当前原图。两种路径都要求目标清楚，动作后核对新页面。

经 `functions.exec` 调用截图时逐项处理 MCP `content`，图像块用 `image(block)`，文字只留简短回执。核对本 Activity 当前动作、同一 Task/Run 和绑定设备；没有实际收到图像时保留观测缺口。

记录本步实际使用的观测方式和原件。截图可以支持其可见事实；提交身份、数值或发送证据时，还需满足冻结合同。工具若只接受树证据，保留截图并把该项标为证据不足；不得将截图当作树或推断缺失字段。沿用预检的设备绑定和有效租约，出现重新连接、owner 变化或现场冲突才重新核对。

## 输入与交付

本 Activity 只交本轮收尾阶段状态，以及本run动作、锁和业务租约的可核验证据；`Run.status` 在此表示收尾阶段的交付状态，不是整条 Workflow 已结束。Workflow 真正终态只能在收尾通过后由宿主生成，不要求先读到尚未生成的 Workflow 终态才允许通过本 Activity。已无本轮动作时须引用可核验账本和锁/租约原件，不能只凭自述；未知仍保留本人资源、未决状态及原发送依据，不强清、不重放。

101、102共用本 Activity。输入本run最后已确认状态、成果/异常、实际资源清单及owner、在途原生请求/录制PID、本人视频租约、清理责任分工与截止。输出逐项停止/归位/释放/读回结果、未决资源、当前已知业务结果和恢复条件。

若本 Activity 获授 `record_read`，只取冻结输入或本轮已核实交接中的当前任务已知 VID。调用用 `args: [JSON.stringify({video_id: vid})]`，其中 `vid` 是该 VID。这个单一 JSON 字符串只含 `video_id`，不用裸 VID、另加 `key` 或自设查询条件。以终态回执读出原业务行和真实持有状态。仅在同时获授 `record_update`、有证据证明是本 Run 认领且 process_status 为本 run 的「处理中」、harvest_batch 等于本 run 时，使用 `record_update` 提交 `key`（仅 video_id）、`expected`（原读回的 video_url、discovery_metrics、process_status、harvest_batch、judgment_status）和空 `changes`。工具按本轮释放规则重置状态；随后同键再读回。更新返回未执行时记录真实归属；第三方或已终结的业务状态不能再次变更。交本轮原更新与读回回执。

从本轮已获授权、可读取的前驱交接或宿主终态回执，以及同业务行读回确定认领义务。前驱证据明确没有发起认领、对应业务行也没有本轮租约时，记录「已验证未认领」，仍核对设备双锁。101 仅发现和只读时按合同记录认领不适用。102 实际认领则逐项处理并读回本人资源。没有可读取的前驱终态回执或业务行未证时保留未知，不把当前未持有、没有 VID 或没有回执写成未曾认领，也不清理前任或其它 Run 的工作。

收尾开始只需本run冻结身份、原截止和可读取的执行/资源事实入口；不能以尚未生成的锁回执阻止开始收尾核对。若尚未开工，且通过运行账本、动作记录及资源当前读回独立证明本run没有动作、在途请求、锁或租约，则交付无本run资源的证据，不操作手机、不关闭应用、不领取或释放资源，也不触碰其他 owner。缺回执不等于没有动作；不能证明上述事实或存在未知时，未知保留，不重放、不强清。以下停止、归位和释放步骤仅适用于已确认的本人资源。

## 操作

1. 先核本 run 动作账本、真实成功/失败业务、设备双锁和视频租约。独立证明确实未开工且无本人资源时交无操作回执。缺回执不能证明无资源。
2. 确认本人已开始的原生操作、录制和业务写入的实际终态，只对本轮归属明确且获授权的对象收尾。归属不明或在途未知时保留并交接，不重复业务动作。
3. 按合同要求，用授予的设备工具退回安全桌面；核新鲜窗口与原件，不能用名称猜 launcher。按本轮归属和原租约版本释放本人的视频租约、设备双锁，并分别读回；生成了释放请求不能当成锁已释放。归位或释放缺工具时保留实际状态和责任人。101 纯发现没有视频认领须有账本及原行依据。
4. 本 Activity 只交收尾结果及未决责任，不因清场成功改写前置业务失败。

## 成功条件

未开工且已独立证明无本run动作、在途请求、锁或租约时，以该无资源证明交付收尾结果，不要求产生手机归位或释放回执；其余分支按实际本人资源核验如下条件。

所有应由本活动处置的本人进程、应用、租约均有真实终态/读回；明确交宿主的资源另标 `handed_to_owner`，直到宿主free证据才算全资源释放。未决项不隐去、不报全清。

## 副作用

会停止本人的已确认进程、关闭本次应用、回HOME及精确释放本人租约/锁，保存终态工件。不能操作其他owner进程、重启共享服务、清除未知动作或改业务资格/评分。

本 Activity 已获只读事实能力时，通过本轮注册工具调用 `run_read_fact`，action_name 填本次唯一名。args 每次只含一个已授权的事实名，如 `["run.identity"]`。沿宿主的本轮绑定读取，不传 Task ID、设备号、过滤条件或文件路径。先核回执的 `/response/output/result` 中 status、source 和实际 facts；unavailable 就保留返回的 reason 并报告证据缺口。同一份有效回执可在本 Activity 重用。

Actor 仅调用本 Activity 实际授予的五种事实。用 `run.identity` 与 `brain.task` 核对原 Task/Run、设备绑定和收尾截止；用 `run.progress` 核当前尝试与既有观察；用 `phone_lease` 读 local_ownership、central_ownership，并用 `brain.device_lock` 对照同一硬件的中央 owner、租约版本和有效期。own/free/foreign/unknown 分别记录，free 只证明当次状态。`run.progress` 不是动作账本，不能据它证明前驱每一次宿主动作的终态；`host.receipts` 和 `pg.rows` 只供独立 Checker，Actor 不请求它们。Actor 用已经交付、自己有权读且同 Task/Run 的终态回执；不能查清前驱动作、认领或在途状态时保留未知。foreign/unknown 不释放，只有原资源归属和动作结局均可核实才按合同收尾。

## 结果与验收

已取得现场结果时，同时交 `outputs.Device` 和 `outputs.Run`。合同也允许 `outputs={}`；此分支仍需提交当轮可读证据，由 Checker 核对无资源、归还成功或仍未决的具体分支。引用已终止的本人资源操作及有效读回；一条前台回执只证明前台状态。缺少锁或在途动作的独立证据时不能宣称无资源或清理成功。

`evidence` 的两层键分别是合同的作用域与证据角色，每个叶值只填一份允许范围内、可归档原件的相对路径。运行级可用 `evidence.run.resource_identity` 引用输入中的 `resource_identity_ref`，它仅证明派定身份。已确认的终态宿主回执可放在 `evidence.run` 下对应角色，路径取本 Activity 的 `host_receipt_dir` 加斜杠、真实动作名和 `.json`。Checker 打开此文件后在 `/response/output/result` 读业务结果；JSON 指针不拼入文件路径。未知、在途回执及下一步尚未发生的操作不能作为完成证据。失败原因、状态、动作名和哈希都不是文件路径。协议若使用 `handoff` 别名，它也是同一份路径映射；只交一个映射。

## 宿主恢复能力声明

以下 `agent_recovery` 只描述可选能力，不能被解释为本次已选额度。实际是否允许返工及其次数只读本run冻结的 `runtime.checker_repair`；原授权、动作累计次数、未知不重做和绝对截止仍约束所有回合。

<!-- agent-recovery-policy -->
```json
{"agent_recovery":{"max_additional_turns":1}}
```
