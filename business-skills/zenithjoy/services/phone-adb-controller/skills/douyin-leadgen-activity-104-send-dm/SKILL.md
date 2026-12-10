---
name: douyin-leadgen-activity-104-send-dm
description: 交出一次可核验的批准私信发送结果。用于执行已授权单次私信或接手同一触达 Activity；不执行整个工作流。
metadata:
  primary_execution: agent-v1
  version: 1.6.2
  activity_ref: douyin_lead_outreach.send_dm
  activity_version: 6.2.1
  validation: awaiting-real-run
  support_files: []
  method_role: single-activity
  instruction_dependencies: self-contained
---

# 交出一次可核验的批准私信发送结果

仅执行 `douyin_lead_outreach.send_dm`，业务合同版本 `6.2.1`。本方法自包含，普通任务不以旧Skill、Workflow母说明或Commander会话作为操作前置。

## 合同、执行提案与独立验收

按本单冻结的 Activity 合同、公司政策和交件要求执行。子 Agent 直接读回关键业务结果，把原始回执与未确认项交给主 Agent。主 Agent 据此判断后续步骤，最终交付可从业务系统独立读回的记录。

预算只引用冻结Activity Contract的 `budget` 与本run原绝对截止：业务受 `run.deadline_ms` 约束，收尾受 `run.cleanup_deadline_ms` 约束，实际可用时间取适用Activity预算和相应绝对截止的更早者。换Activity、恢复或新工具调用不重置剩余时间；不得挪用收尾窗口新增业务。

恢复时沿用原 Task、run、动作身份和已完成成果。在本单授权和原截止内处理可恢复问题。写入、控制或发送结果未知时，先读回原动作和目标状态；未确认的动作不得重发。

## 执行上下文与工具边界

按冻结任务身份、公司/租户、对象范围和截止执行，保存本轮原始业务响应。未知的副作用先读回原动作。缺少所需能力时交已有证据、具体缺口和 `blocked/tool_unavailable`。

## 现场执行

按冻结的 `business.observation_mode` 现场操作。默认 `tree_first`：先对当前设备读控件树，出现过期、空树或缺项时用当下截图。冻结任务明确选择 `vision_only` 时，直接看每一步的当前原图。截图须实际查看。操作后观察新页面。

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

先以 `inspect_outreach_preflight {}` 读取原订单 `ready` 与 `native_action_available`，实际两项均通过后才认领。当前全程只看图时，缺可核的五项 XML 继续交原件和未决，不认领、不准备、不发。开始认领、准备或输入草稿前，确认实际部署并授予本轮的原订单服务能够接受同一 `sender`、`baseline`、`draft`、`recipient`、`returned` 五类实际证据，原子绑定原订单、公司、发件号、目标号、正文摘要及唯一持久 action，消费同一 prepared 额度，并提供原动作独立读回。只支持旧入参或无法校验任一证据时，交 `blocked/tool_unavailable` 和已取得原件，零认领、零准备、零发送。不得把路径、动作名或模型文字当成服务已接受的证据。

开始现场观察前，用本轮 `POST /business` 依次调用 `claim_outreach_order {}` 与 `prepare_outreach_order {}`，核原单、目标及批准正文摘要。需要留存一份可验证的现场原件时，由 Agent 在当前界面选择调用公共 `capture_adb_original {format:"xml"}` 或 `capture_adb_original {format:"png"}`。每次仅执行一次本机冻结设备的原始 ADB 读取并返回 `{reference,format,sha256,path,captured_at_ms}`。用返回的 `path` 查看这同一份原件，Agent 据此选择下一次观察或手机动作。

按 `sender,baseline,draft,recipient,returned` 顺序取证。对照现场原件后调用 `observe_outreach_evidence {role,original}`，其中 `original` 是刚读取的该角色 XML 的 reference；`returned` 还要提供同一页面一份 PNG 的 `screenshot` reference。业务服务仅校验已采原件并返回 `{role,reference}`，手机当前导航和下一步始终由 Agent 决定。控件树缺信息时可以看当前截图再继续找入口，未取得可验证的五项原件则保持原单，不提交发送。

从最后一次现场观察取唯一发送按钮的 `send_bounds`（`"[x1,y1][x2,y2]"`），只提交一次 `submit_outreach_action {evidence:{sender,baseline,draft,recipient,returned},send_bounds}`，其中五个值是刚取得的角色引用。结果不明时只读 `inspect_outreach_order {}`，保留原动作保护。

读取 Worker 生成的 `workflow-run-input.json`。核对原 Task/run、机器、公司、租户、`binding_key`、`source_sha256`，只接受 `resources` 中实际冻结的 `managed-device-assignment/v1`。用当前受管配置核对 `profile`、物理设备 `device_binding.device_name`、ADB 目标 `device_binding.adb_serial`、本机端口 `device_binding.adb_port` 和账号属于同一派单。设备或身份缺失、不一致时，交 `blocked/tool_unavailable` 和本轮原件。

核预检交来的原订单、当前登录发件号和本轮两把锁的真实回执。显式限定订单时，按冻结的唯一飞书 `record_id` 和原 `comment_id` 读回；公司队列依本公司排序只消费一单。核原订单的目标抖音号、同一来源和 103 资格及评分原件、批准话术版本及准确正文、暂停状态、发送窗口、当前余量。已发则交写回 Activity，`prepared`、在途、未知或回执丢失时只读原动作，不重领或创建新动作。

使用同一 `adb -P <adb_port> -s <adb_serial>` 现场操作。默认 `tree_first`，先执行 `shell -T uiautomator dump /sdcard/window.xml`，成功后读取 `shell -T cat /sdcard/window.xml`。树失败、过期、为空或缺所需字段/唯一控件时，直接用 `shell -T screencap -p` 查看当前原图。冻结输入明确选 `vision_only` 时，每一步直接看当前原图。每次只做一个当前画面支持的动作，随后重新观察；后续步骤沿用本轮已验证连接和锁，遇到连接、归属或现场冲突才重新核对。

手机直连仅用于现场观察、核对、导航和不提交的草稿输入。先核本人主页和完整发件号，保留 `sender`。根据原订单的原生目标和当前画面定位会话，保留确认同一会话、空编辑框和已有气泡的 `baseline`。用本轮获准且能独立读回的公共输入能力录入批准正文，保证可核查原输入法状态；核准确草稿与同一会话，保留 `draft`。再从同一会话当前画面打开唯一对方头像，保存显示稳定抖音号的 `recipient`，返回核同一会话、准确草稿和唯一发送键，留 `returned`。归属不明或页面变化后，从当前事实重新确认对应画面；无法确定时停止。

通过受控订单服务对原单核实认领与 `prepared` 的持久事实，使用符合当前冻结合同的公共一次性发送服务消费同一订单的额度。子 Agent 从最新的 `returned` 原件现场确定同一对象、准确正文及唯一 `send_bounds`，把这一处位置和五类原件随同一原动作提交给单次服务。服务只核验当前画面和原单、消费一次额度、执行 Agent 已选的这一击并留痕；页面导航、对象判定和下一步仍由 Agent 决定。原单未授权、画面发生变化、提交结果未知时，不用普通控件动作代替该次提交。保存同一会话发前发后原件，按新气泡、准确正文、发件号和真实平台提示区分 `sent`、`restricted`、`rate_limited`、`unknown`；发出、送达和已读分别记。结果未知只读回原订单与原 action，保留原保护和额度，不再发送。

按原合同交 `outputs.OutreachOrder` 的实际读回结果；缺持久结果可交 `outputs={}`，附本轮归档相对路径。沿用合同中的证据作用域和角色，不把缺失证据填作成功。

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
