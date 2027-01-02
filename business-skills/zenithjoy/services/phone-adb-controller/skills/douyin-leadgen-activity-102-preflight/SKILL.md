---
name: douyin-leadgen-activity-102-preflight
description: 取得采集设备与账号执行上下文。用于采集预检、确认手机账号或接手同一预检 Activity；不执行整个工作流。
metadata:
  version: 0.14.4
  primary_execution: agent-v1
  activity_ref: douyin_video_processing.preflight
  activity_version: 2.6.13
  validation: awaiting-real-run
  support_files: []

  method_role: single-activity
  instruction_dependencies: self-contained

---

# 取得采集设备与账号执行上下文

**本活动怎么执行和接续**

先核本轮中央和本机锁。模块载入在申请前失败时，查宿主动作账和双锁，确认从未申请才可修正调用后续办。已有申请先核归属，不再申请。

先核合同、范围和上次动作。已生效只补交件，结果未知只对账。确认未执行且原权限、预算仍有效，优先复用下文允许且已冻结的适用脚本。无脚本或现场变化时，原线程按本方法用获准工具从断点接管。核实业务结果，在既有证据中保留失效条件、有效操作及未决项，供后续查重和复测。本轮不改冻结版本。

执行 101 或 102 主 Agent 交来的单个预检。使用本轮 Activity 的冻结合同（业务合同版本 `2.6.13`）；沿用原绝对截止和运行标识。业务窗口受 `run.deadline_ms` 约束，清理用 `run.cleanup_deadline_ms`；Activity 预算与对应截止取较早值。恢复沿用本轮事实，结果未知先读回原动作，确认前不重放。

## 执行上下文与工具边界

<!-- shared-capabilities -->
```json
{"shared_capabilities":["android.ui-tree","records.dedup"]}
```

子 Agent 按冻结声明和本单授权选受信宿主的稳定版只读脚本。先核能力 ID、冻结版本与实载摘要，一致才调用。旧执行器禁用，历史脚本和 reuse-map 只供溯源。仅处理本租户、本公司、本轮已授权的最少脱敏数据，不传凭据、原始身份或跨单缓存。手机当前树用 `android.ui-tree` 批查完整标签，如 `{"xml":"…","labels":["我","分享"],"screen":[720,1280]}`，按实屏填宽高。只在 count 为 1 且 center 非空时核对候选与控件归属，换页即失效。旧版不支持或标签不明时用 `{"xml":"…"}` 本地筛选，信息不足看截图，禁止盲点。本批稳定键用 `records.dedup`（`{"keys":["甲","乙"],"known":["甲"]}`）按从零起的下标筛重，不能替代正本查验。

在工作目录用 `node "$CECELIA_CAPABILITY_CLI" run <id> <相对输入.json>` 批查。留参数、版本、停止原因和原回执，按输入逐项对照输出与原件。同版同参同原件复用已核结果。缺入口、版本不符、漏项或报错时弃用可疑输出，Agent 按下文原生方法接管，无法核实就交缺口。

仅获准修复时用 `node "$CECELIA_CAPABILITY_CLI" show <id>` 查只读转换，以 `node "$CECELIA_CAPABILITY_CLI" propose <id> <相对候选.py> <相对输入.json>` 交独立验收。`pending:true` 只在隔离环境用 run 复测原失败和正常样例，不直接运行候选。独立核实输出且另有接纳授权才用 `node "$CECELIA_CAPABILITY_CLI" accept <id> <候选版本sha256> <相对输入.json>` 并读回版本。不替换本轮冻结版，禁止重放业务动作。

按本单完整 `binding_key` 确认设备登记表及其摘要，查锁、释放和读回沿用取得锁时的同一登记表。禁止仅凭同名 profile 选表或判空闲。

从当前窗口提取操作候选，保留同名项。给每个已启用、可点击的节点（或最近可点击父节点）分配候选编号，列出标签和必要的同一行标识。仅当标签和行身份确定唯一目标时才按本次边界操作。缺失或歧义选 0，不点击，补读局部或看当步截图。页面变化即失效，重新观察。编号不能证明身份或授权。

子 Agent 只读自己的 Activity Skill、本单冻结输入和前序真实交件。按字段取证，保留完整原件，只回显关键值、差异和引用，缺证定向补读。不调用自写业务脚本、业务代理或预置执行器。只用本单授权的原生工具和上述受信只读能力。涉及数据时，先核冻结公司配置与政策来源，再用获授权的 PostgreSQL 客户端核实际表、列和约束。

仅在获授权的原生客户端进程内读取本轮凭据引用。命令行、终端、日志和交件都不得输出连接串、密钥或原生异常。出错仅报脱敏错误类别、操作和未决范围。无法保证时停止。不调用业务服务、业务脚本或预制代理。涉及数据库时，按冻结授权直连 PostgreSQL，用参数化查询限定租户、公司、line 和目标范围。以原生读写和提交后独立读回的原件验收，不拼造旧协议回执。

只保存授权范围内的实际来源标识、表和字段、条件与非敏感绑定值、Task/run、时间及真实查询结果。写入须另有授权，用事务和原子条件防并发，核原行版本或唯一键、受影响行数、返回主键与提交结果。提交后另起查询独立读回同一行。冲突或结果未知时查原动作，禁止重写。缺实际证据或合同要求的签名时交未决，不代签。

开始条件只核配置、冻结身份与截止。登录态和取得锁的回执是执行后产物，不把尚未生成的产物当作开始输入。

## 输入与交付

读取本次运行目录中 Worker 生成的 `workflow-run-input.json`。从冻结文件的 `resources` 读取 `managed-device-assignment/v1`，核对其 `task_id`、`run_id` 与本轮身份一致，`binding_key` 与派单输入一致，`tenant_id`、`company_id` 与可信原单和当前合同一致，`machine_id`、`host` 与当前执行机相符。保留原件与 `source_sha256`。主 Agent 按原单读回本轮 Brain Task。仅有哈希或订单正文里的自述字段不足以证明受管设备归属；身份冲突则停止。

以本轮冻结设备分配中的 `profile`、物理设备 `device_binding.device_name`、ADB 目标 `device_binding.adb_serial` 和本机端口 `device_binding.adb_port` 核同一台设备。若原单指定设备，验证分配一致。从冻结公司配置和授权公司记录核当前公司唯一已绑定、启用的目标账号及政策版本；名称或代号必须能读回对应的完整原生抖音号。公司、设备、目标账号或所需能力不明时交 `blocked/tool_unavailable` 和原件。保留原业务与设备范围。

仅在本次负责 102 预检时，把候选的精确 VID、同片页面评论总量的原值和来源交判重。页面总量与 PG 已采数量分别交接。只读到旧库、缓存或指定链接时注明需核验，不能用默认零或已有资格代替检查。不为筛选而先认领。共享预检用于 101 时无需提供待处理 VID。

## 操作

### 交接本次公司政策

先校验本单受管来源文件的摘要与资源分配中的 `source_sha256` 一致，再按本单 `binding_key` 读取 `bindings[binding_key].context.verification` 内的 `policy_id` 和 `policy_version`。只读取所需字段，不展开凭据。顶层字段清单或摘录未显示版本时，交主 Agent 独立复核同一原件的嵌套字段，核实后在本轮继续。不能改用其他绑定或把数据库最新版本当成本单指定版本。

用 `source_sha256` 核对本单受管来源及其绑定的政策编号、版本和业务线。按同一租户、公司和冻结版本读取 `zenithjoy.company_config_versions.snapshot`，与 `zenithjoy.tenant_company_profiles` 的启用记录核对政策编号、版本、业务线及本次所需的 `runtime_config`。本轮 `company_config_runs` 有记录时交叉核对，无记录时沿用已核实的同版原件，不另建副本。版本不可追溯或来源冲突时停止，不猜最新版本。将脱敏查询原件、Task/run 和版本关联到 `identity.company`，交主 Agent 核实后传给后续活动。

### 取得共享设备使用权

申请前用本轮 `cleanup_deadline_ms` 减去当前毫秒时间，将剩余毫秒除以 60000 后向上取整，在申请体显式传整数 `ttl_minutes`。不要沿用默认时长或只算业务窗口。业务已过期或所需租期超出授权时不申请。读回的 `expires_at` 须覆盖清理截止，覆盖不足时不启动手机操作，把已取得的原租约交收尾，不重复申请。

先读 Brain 的 `GET /api/brain/device-locks`，核对应 `device_name` 的当前持有者和有效期。空闲时调用 `POST /api/brain/device-locks/acquire`，用受管分配的物理 `device_name`、本任务 UUID 作为 `locked_by`，并附本轮 `task_id`、`run_id` 与 `host` 留审计。租约必须覆盖本轮操作和清理且不得超过正式允许的持有范围。调用方填写的字段只用于审计，授权依据是已核对的冻结分配。确认取得并读回同一设备、owner、有效期与中央 `lease_version`；已持锁只沿用本轮可证明的版本。遇到他人持有、取得未知或只读事实缺失时停止在该步。

中央租约确认后，以同一宿主既有本地设备锁的 `lock-status` 读归属。需要领取时用已核来源的同一锁入口，在冻结的 `profile` 上执行 `lock-acquire-new`，owner 为 `registered-<run_id>`，再读回。已有同一轮 owner 则读回后沿用原回执。沿用原设备锁路径；本地共享锁被其他 owner 持有或入口不可核对时，不启动设备操作。保留已确认取得的中央租约并准确交清理。

交接、等待、决定停止采集及收尾前，按本机锁、中央租约和视频认领中最早的期限安排核验。逐项核实 Worker 是否已接管续期。已接管只核有效读回，不并发续期，缺证停在安全断点交还 Worker。未接管且原配置授权时，预计下一步与核验、归位可能跨过本机锁期限，按主 Agent 指派，原预检作为唯一获权执行者在到期前刷新。确认无在途操作，核中央设备、任务、原 `lease_version` 仍有效；沿原登记表、锁路径及 profile 查 `lock-status`，仅限 `lock=held`、`stale=false`、`age < ttl` 且 owner 精确为 `registered-<run_id>`。用同一入口执行 `lock-refresh registered-<run_id>`，保存回执，再用 `lock-status` 独立读回同一持有者和延后的有效期，交新证据从断点继续。过期、换主或归属不明不刷新、不补领；结果未知只查原动作，停用相关资源并交还。刷新不延长业务截止或其他租约。

交接中指定唯一清理责任人和实际取得的资源。以运行目录内的原件提供中央物理设备、Task owner 和返回的 `lease_version`，以及本机同一锁路径、`profile`、Run owner 与当前读回。分别标记已取得、明确未取得或未知，交实际参与的动作与未决请求。清理沿同一 profile 以 `lock-release-exact` 释放对应本地 owner，并以 `POST /api/brain/device-locks/release` 传原物理设备、原 Brain owner 与 `expected_lease_version` 释放原版本中央锁，然后读回。没有取得过的资源不释放。版本变化、owner 变化或结果未知时保留证据并报告，不能降级为只凭 owner 释放。

## 现场执行

双锁确认后，使用冻结的本机 ADB 端口和 `adb_serial`。通过 `adb -P <adb_port> -s <adb_serial> get-state` 核设备在线。从同一设备只读确认通话与录制状态；读不到可信实际状态时按未知处理。继续的 Activity 沿用这次受管设备和有效锁；发生断线重连、锁归属变化或现场冲突时才重新核对，不在每个 ADB 动作前重复执行本预检。

默认 `business.observation_mode=tree_first`。每一步用当前设备执行 `shell -T uiautomator dump /sdcard/window.xml`；成功后再读 `shell -T cat /sdcard/window.xml`。树读取失败、空白、过期或当前步缺少必要字段或唯一控件时，直接用 `shell -T screencap -p` 看当步原图。截图文件路径不能代替看图。只按当前树或当前原图操作一次，再观察新页面；下一步重新先读树。

从当前页面现场导航至抖音「我」。详情页起始可用现场确认的返回或本人入口。只有看到本人主页标识、完整抖音号和昵称，且账号与已核目标账号一致，才确认登录。本轮已经取得本人主页原件时可读该原件。登录挑战、身份不符、通话非空闲或录制归属不明，停止继续操作。

若搜索编辑页的一次返回只收起键盘，重读当前页面。搜索框还在、键盘已隐藏且看到页内唯一返回控件时，在原绝对截止内按当前控件边界或截图位置使用 `input tap` 作一次点击，随后重新观察新页面。看不清目标就交证据和缺口，不能照旧坐标连按。

## 结果与验收

活动交件顶层只有 `outputs` 和 `evidence`。按冻结的输出 schema 交 `outputs.Device` 的 `online/call_state/lock_holder`、`outputs.Account` 的 `logged_in/actual_id`、`outputs.Run` 的 `run_tag/profile/serial`。Run 身份沿用正式派单的 `run_tag` 和冻结 Task/run，不另建 Run。只填真实读回的状态；预期绑定不证明设备在线、账号登录或锁已取得。

留存身份原件、公司/目标账号的只读事实、账号现场原图或控件树、中央租约取得与状态读回、本地锁取得与状态读回，以及唯一清理责任人。在 `evidence` 内按作用域和角色嵌套两层非空对象。组内路径为 `identity.frozen`、`identity.company`、`handoff.account`、`handoff.local_acquire`、`handoff.central_acquire`。交给收尾读取的是 `evidence.handoff.local_acquire` 和 `evidence.handoff.central_acquire`。合同使用 `evidence.run` 等作用域时沿用原分组。每个角色只交一份可读原件的运行目录内相对路径，值为非空字符串。锁状态、版本和归属留在原件中。未知、在途或尚未发生的动作不算完成证据。

## 成功条件

成功需要本轮确认设备在线、通话空闲、公司和账号绑定、真实本人账号、双锁读回，并交清理归属。

## 副作用

只交预检现场，不做搜索、视频认领、录音、评论采集、外发或设备清单变更。

<!-- agent-recovery-policy -->
```json
{"agent_recovery":{"max_additional_turns":1}}
```
