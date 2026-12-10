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

原生任务以操作段的原生执行方法为准。下文具体注册工具和回执格式只适用于已冻结旧版。

已注册旧版由主 Agent 交接本单身份、Workflow 的公共工具连接和原订单。通过 `open_adb` 取得本单的 socket 与 serial，页面导航由 Agent 根据刚取得的控件树或截图选择。用 `ADB_SERVER_SOCKET` 和 `adb -s` 读原生控件树、点选或返回。读取树用 `shell -T uiautomator dump /sdcard/window.xml` 和 `shell -T cat /sdcard/window.xml`。遇到缺字段、树为空或控件不唯一，用 `shell -T screencap -p` 读取当前原图。保留每次实际用到的观察回执，下一页重新观察。

## 现场执行

原生任务以操作段的原生执行方法为准。下文具体注册工具和回执格式只适用于已冻结旧版。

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

**原生执行**

开始现场观察前，用本轮 `POST /business` 依次调用 `claim_outreach_order {}` 与 `prepare_outreach_order {}`，核原单、目标及批准正文摘要。需要留存一份可验证的现场原件时，由 Agent 在当前界面选择调用公共 `capture_adb_original {format:"xml"}` 或 `capture_adb_original {format:"png"}`。每次仅执行一次本机冻结设备的原始 ADB 读取并返回 `{reference,format,sha256,path,captured_at_ms}`。用返回的 `path` 查看这同一份原件，Agent 据此选择下一次观察或手机动作。

按 `sender,baseline,draft,recipient,returned` 顺序取证。对照现场原件后调用 `observe_outreach_evidence {role,original}`，其中 `original` 是刚读取的该角色 XML 的 reference；`returned` 还要提供同一页面一份 PNG 的 `screenshot` reference。业务服务仅校验已采原件并返回 `{role,reference}`，手机当前导航和下一步始终由 Agent 决定。控件树缺信息时可以看当前截图再继续找入口，未取得可验证的五项原件则保持原单，不提交发送。

从最后一次现场观察取唯一发送按钮的 `send_bounds`（`"[x1,y1][x2,y2]"`），只提交一次 `submit_outreach_action {evidence:{sender,baseline,draft,recipient,returned},send_bounds}`，其中五个值是刚取得的角色引用。结果不明时只读 `inspect_outreach_order {}`，保留原动作保护。

本轮主 Agent 明确交接原生模式时，读取 Worker 生成的 `workflow-run-input.json`。核对原 Task/run、机器、公司、租户、`binding_key`、`source_sha256`，只接受 `resources` 中实际冻结的 `managed-device-assignment/v1`。用当前受管配置核对 `profile`、物理设备 `device_binding.device_name`、ADB 目标 `device_binding.adb_serial`、本机端口 `device_binding.adb_port` 和账号属于同一派单。设备或身份缺失、不一致时，交 `blocked/tool_unavailable` 和本轮原件。只有明确冻结为已注册旧版的任务才读后文旧版分支。

核预检交来的原订单、当前登录发件号和本轮两把锁的真实回执。显式限定订单时，按冻结的唯一飞书 `record_id` 和原 `comment_id` 读回；公司队列依本公司排序只消费一单。核原订单的目标抖音号、同一来源和 103 资格及评分原件、批准话术版本及准确正文、暂停状态、发送窗口、当前余量。已发则交写回 Activity，`prepared`、在途、未知或回执丢失时只读原动作，不重领或创建新动作。

开始认领、准备或输入草稿前，确认实际部署并授予本轮的原订单服务能够接受同一 `sender`、`baseline`、`draft`、`recipient`、`returned` 五类实际证据，原子绑定原订单、公司、发件号、目标号、正文摘要及唯一持久 action，消费同一 prepared 额度，并提供原动作独立读回。只支持旧入参或无法校验任一证据时，交 `blocked/tool_unavailable` 和已取得原件，零认领、零准备、零发送。不得把路径、动作名或模型文字当成服务已接受的证据。

使用同一 `adb -P <adb_port> -s <adb_serial>` 现场操作。默认 `tree_first`，先执行 `shell -T uiautomator dump /sdcard/window.xml`，成功后读取 `shell -T cat /sdcard/window.xml`。树失败、过期、为空或缺所需字段/唯一控件时，直接用 `shell -T screencap -p` 查看当前原图。冻结输入明确选 `vision_only` 时，每一步直接看当前原图。每次只做一个当前画面支持的动作，随后重新观察；后续步骤沿用本轮已验证连接和锁，遇到连接、归属或现场冲突才重新核对。

手机直连仅用于现场观察、核对、导航和不提交的草稿输入。先核本人主页和完整发件号，保留 `sender`。根据原订单的原生目标和当前画面定位会话，保留确认同一会话、空编辑框和已有气泡的 `baseline`。用本轮获准且能独立读回的公共输入能力录入批准正文，保证可核查原输入法状态；核准确草稿与同一会话，保留 `draft`。再从同一会话当前画面打开唯一对方头像，保存显示稳定抖音号的 `recipient`，返回核同一会话、准确草稿和唯一发送键，留 `returned`。归属不明或页面变化后，从当前事实重新确认对应画面；无法确定时停止。

通过受控订单服务对原单核实认领与 `prepared` 的持久事实，使用符合当前冻结合同的公共一次性发送服务消费同一订单的额度。子 Agent 从最新的 `returned` 原件现场确定同一对象、准确正文及唯一 `send_bounds`，把这一处位置和五类原件随同一原动作提交给单次服务。服务只核验当前画面和原单、消费一次额度、执行 Agent 已选的这一击并留痕；页面导航、对象判定和下一步仍由 Agent 决定。原单未授权、画面发生变化、提交结果未知时，不用普通控件动作代替该次提交。保存同一会话发前发后原件，按新气泡、准确正文、发件号和真实平台提示区分 `sent`、`restricted`、`rate_limited`、`unknown`；发出、送达和已读分别记。结果未知只读回原订单与原 action，保留原保护和额度，不再发送。

按原合同交 `outputs.OutreachOrder` 的实际读回结果；缺持久结果可交 `outputs={}`，附本轮归档相对路径。沿用合同中的证据作用域和角色，不把缺失证据填作成功。

**已注册旧版**

以下只适用于明确冻结为已注册旧版的任务。

1. 沿预检绑定读取同一公司原 canonical 订单、原 comment_id、稳定目标身份、来源、103 资格与原评分、批准话术版本和准确正文。exact 只接受冻结的唯一原飞书 record_id 与原 comment_id；company_queue 遵守本公司原排序、每次最多一单。不得临时选人、按昵称猜人或用另一订单填数。
2. 先核原订单、发送账号、暂停/额度及发送授权。历史 provider 评分须有原响应标识；Agent 评分须能核 scoring 身份、输入与答案摘要。读原持久动作及同会话证据；已发转写回，prepared/结果未知只核原件，不再发。
3. 从订单提供的身份和导航原件确认原生目标。发送前必须由受控持久状态机原子确认同订单、同账号、同正文摘要与唯一 action 的 prepared、独占执行权和唯一发送额度。必须由能消费该持久 action 的受控发送能力执行一次；通用坐标点击或文本输入不能承担发送动作。任一必需能力缺失时报告具体缺口，零发送。
4. 保存同一目标会话发送前后原件。核准确正文、新气泡增量、发送账号和平台提示；区分 sent、restricted、rate_limited、unknown。退出、超时或写回缺失时按原订单和会话读回，不换 action、不重复点击。发出、送达、已读分别按原件交付。

按冻结签名，用 order_read 核原订单及动作，order_claim 与 order_prepare 只能处理原订单。未匹配则拒发，不领取旁单。只有 dm_commit_once 接受并消耗相同原单的 prepared 额度时，才允许一次最终点击。工具回执未知保留原订单保护。

在本人主页核发送账号，保存原始截图，用 `visual_observe` 独立核出 `dm_page=self` 和完整 `douyin_id`，记下该独立读图动作名作为 `sender`。核对批准的原订单，按本单模式完成认领和准备。认领要求独立身份观察时传 `{"sender_observation":"本次 sender 动作名"}`。

1. 通过当前控件树或截图找到订单目标，现场进入私聊。若当前已经在聊天页，先由顶部头像查看对方原生主页，核实完整抖音号，返回该会话。
2. 保留空编辑框的原件作为 `baseline`。核对空草稿、当前会话及历史气泡，使用公共输入工具填写原单批准正文，核对输入法恢复。准确草稿所在的会话原件记作 `draft`。
3. 从 draft 的当前画面找出对方头像，直接用 ADB 点击一次。留存含稳定抖音号的主页原件 `recipient`。以 ADB 返回一次，重新观察同一会话、准确草稿和唯一发送键，保存 `returned`。这段核对若被其他页面动作打断，重新观察本次草稿和对方，保留新的回执。
4. 每个页面可以分别选证。树原件可传本机观察动作名或 `{"tree":"动作名"}`，独立图证传 `{"image":"读图动作名"}`。例如只有收件人主页读不到树，就只对 recipient 提交图证。空编辑框首次核验时同时保留树和截图，草稿和返回帧用到两种模式时，baseline 同时交 tree 和 image。用截图取证时，在相应页面保留原图，让 `visual_observe` 核验。空框与草稿图核会话标题、编辑框值、已发气泡、风险提示、头像及发送按钮边界；主页图核页面种类与完整抖音号。返回帧使用图证时另传 `evidence_mode="vision_only"`。树转截图时可用此前留存的相应原图。
5. 最终发送仅用 `dm_commit_once`，参数为一个 JSON 对象，含 `send_bounds` 和 `observations`。后者包含本单的 `sender`、`baseline`、`draft`、`recipient`、`returned`。最后的确认点击由此调用消费原单额度并留取回执。结果未知时读回同一原单，保留已占用额度。

## 成功条件

原订单、公司与来源、批准正文、当前发送账号和原生目标身份一致；prepare明确确认后最多执行一次发送。依据同一会话的新气泡增量及原件区分sent/restricted/rate_limited/unknown；只有满足当前合同成功条件才可提出success，受限不推定已发，unknown不能报发送成功。发出不等于送达或已读。

## 副作用

按原状态机领取原订单、记录prepared及尝试额度；只向本任务已授权的原生目标发送批准正文一次，并保存原始证据。模型/工具回执未知不重复发送。

## 结果与验收

已核实的订单结果放入 `outputs.OutreachOrder`。缺少可交付订单结果时，合同允许 `outputs={}`，仍须保留本轮可读证据。引用同一订单的读取、prepared、消费及发前发后原件中实际存在的部分。原订单待触达且未发送，仅能证明读取时的状态。发件号、批准正文或发送额度必须来自本次获准的权威输入；证据不足时保留原单和已有保护。未知时只读原动作，不能提交 sent、换订单或重复触发。

`evidence` 的两层键分别是合同的作用域与证据角色，每个叶值只填一份允许范围内、可归档原件的相对路径。运行级可用 `evidence.run.resource_identity` 引用输入中的 `resource_identity_ref`，它仅证明派定身份。已确认的终态宿主回执可放在 `evidence.run` 下对应角色，路径取本 Activity 的 `host_receipt_dir` 加斜杠、真实动作名和 `.json`。主 Agent 交接时打开此文件后在 `/response/output/result` 读业务结果；JSON 指针不拼入文件路径。未知、在途回执及下一步尚未发生的操作不能作为完成证据。失败原因、状态、动作名和哈希都不是文件路径。协议若使用 `handoff` 别名，它也是同一份路径映射；只交一个映射。

## 宿主恢复能力声明

恢复次数、授权范围和截止以本单为准。已确认成功的动作不重复执行。

<!-- agent-recovery-policy -->
```json
{"agent_recovery":{"max_additional_turns":1}}
```
