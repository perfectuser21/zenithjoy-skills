---
name: douyin-leadgen-105
description: 组织抖音私信回访，核对触达后回复、拒收与有效留资。
metadata:
  change_summary: "0.4.4 只读回访定向核实窗口与缺口"
  version: 0.4.4
  validation: awaiting-real-run
  document_role: workflow-index
  support_files:
    - services/phone-adb-controller/skills/douyin-leadgen-105/references/activity-methods.json
---

# 105 抖音私信回访

部门负责人每半小时发起一次。主 Agent 核对本单企业、账号、设备、授权会话范围与上次确认水位。任务缺失来源时报告未接入，不报零。禁止主动发信、加好友或修改客户状态。

**主 Agent 核验与交接**

主 Agent 在工作目录取一次本单参数摘要。按本单、本版和输入摘要复用。缺项、冲突或命令报错时按原合同定向补读，不补默认值。窗口字段齐全也须核对授权原件、会话绑定与起止水位。只补读范围内缺口，不推进正式水位。

```sh
jq -ce '.input.business.scope | {read_only, draft_only,
  has_window: ([.confirmed_watermark,.sample_until] | all(type=="string" and length>0))}
| map_values(if type=="number" or type=="boolean" then . else null end)' ../frozen/workflow-run-input.json
```

摘要只用于分工。授权、租约、变化的现场与独立核验仍读原件。委派后等交件事件或异常通知，最迟在下次续期或收尾前介入，不按固定周期轮询。

主 Agent 从本单冻结输入取参数。按原订单、账号、授权窗口与起始水位交只读回访结果和覆盖缺口。业务活动仅委派 review。派发前按索引逐项核对活动身份、路径、方法版本与实载摘要，缺失或不符停对应链。

仅并行无依赖的只读核对，按前序交件推进，设备动作和写入串行。普通步骤核字段和原件指针。

派发前按 `references/activity-methods.json` 的 `verification.instances` 与合同冻结业务顺序，在 `review` 后插入 `verify_final`。仅只读回访。review 后先由主 Agent 按下文安全收尾，再核最终状态。未获授权不得接触设备或补读，未委派不造交件。条件未命中不执行、不计成功。按实际结束分支核交件、未执行依据和副作用，不补造缺项。

受信宿主从本单授权目录绑定共享活动 004 `verification`，逐次比对实载 activity_id、version_id、skill_id、version、revision、合同 contract_sha256、入口 `workflow-verification/scripts/local.mjs#runActivity` 及文件 sha256。共享版本独立核对。未登记、不可用、版本不符或缺证即停受影响链，不得报成功，仍按原授权安全收尾。核验不授予实发权，不增加业务活动或 deliveries。

主 Agent 按实例的 scope、criteria 和 evidence 组织核验。`input_mapping` 中的 `$input` 指主 Agent 的核验上下文，不新增客户输入。受信宿主按映射将 order、delivery、readback、review 原件指针和只读取证函数交给 `runActivity`。涉及语义时由未参与执行者按 run-verify 复核同批原件，原件变化重验，无需复核时 review 传空串。

独立核验者按 `instance_key` 分存实际输入、实载版本、交件、独立读回和完整回执。每个实例从获准来源重新读回，核 Task/run、对象、版本、时效、预期字段与按序保留重复的副作用。读回不得早于所核动作，最终核验重新核对原单与实际交付，不跨实例复用读回或旧回执。仅 verdict=PASS 放行依赖，FAIL 查差异，UNKNOWN 只补证。非 PASS 停止依赖业务，不得报成功，仍按原授权安全收尾，不重放副作用。

可并查原发送凭据与授权窗口、上次水位。凭据通过后才按下文顺序领锁。每次操作锁前核本轮归属条件，接触设备前核双锁与范围。模糊目标不可点击。只读终点核原会话连续覆盖、本人来信、拒收、留资与版本归因，排除自动消息，核无发送、收藏或客户写入。缺页不报零，即使覆盖完整也不推进正式水位。收尾终点查双锁账。

结构检查不能放行。缺证或结果未知只查原件，保留成果和断点，停受影响链，安全收尾。

每条退出路径把脱敏结果、未决项、核验与收尾证据引用作为 Run Report 随既有回执交宿主入 Brain，核同单读回，未确认只查原回执，不增字段。收到明确用户纠正，或去重后同类错误至少发生两次独立事件时，交主管按 003 workflow-improvement 复盘整单。对照原件查各步实际入口、版本、重复调用和未复用原因。隔离演练故障，费用另列。同负载、角色和费率下旧新盲评，修订后正常复跑至少两次，另验未见整单。每次成功成本按含失败和重试的主子总费用除以独立验收成功数。缺费用或零成功不报降本，质量不降且成本严格下降才提请人工审核推广。

## 领锁前核验发送凭据

主 Agent 先读 Worker 冻结的 `workflow-run-input.json` 和独立授权。逐单用业务订单号 `source_order_id` 从受管只读来源核对杭州已发送原单。禁止用它查 Brain 任务。任务自述、附件、查询返回 404 或授权本身都不能证明发送成功。

也可采用本机受管的独立核验回执。悦升只认系统登记的执行用户主目录下 `运营监察/悦升获客/105授权范围.json`。从可信主目录逐级核实真实路径，拒绝软链、路径替换和非普通文件。按受管配置核对目录和文件属主、权限，排除非授权方可写或文件可被他人读取。只读打开并确认读到同一文件。不得采用任务指定的路径或自行补写回执。

先从受管来源核实 105 单次授权。独立决定直接核本单原件，仅在引用批次时核对批次决定原件。确认决定 ID 一致且明确覆盖 105 只读回访。用授权原件或受信宿主的一次分配记录核实该授权绑定本轮 `task_id`、`run_id`，逐项对照冻结设备、账号和会话范围。即使决定 ID 相同，也不得反推批次只覆盖 101，或借用 101 等其他任务的授权。窗口和有效期匹配不能补足本轮绑定。原件缺失、绑定缺失或冲突、任务或运行不符时不申请锁，保留水位交 `needs_review`，仅报本单脱敏缺口。

领锁前对照冻结的 `input.business.scope`，从独立授权原件核实起始水位 `confirmed_watermark` 和采样上界 `sample_until`。两端须逐项一致且窗口顺序有效。另核独立授权有效期，确认当前操作在有效期内，补读前重核。采样上界、发送时间和任务截止均不能代替授权有效期。独立回执缺窗口或有效期依据时不得用任务输入补齐，无法独立核实时不申请锁，保留原水位交 `needs_review`，仅报脱敏缺项。

核对回执的独立核验方、可追溯至杭州原单的核验依据、核验时间和授权决定。核验不得早于发送或晚于当前，授权须明确允许本轮只读回访且仍有效。将原单记录或回执的 `scope` 与冻结范围逐项核对，企业、发送方账号、收件人稳定标识、订单号、发送状态为成功、发送时间和发送时锁定的话术版本必须全部一致。缺项、冲突、过期或无法核实即停，不申请锁、不委派、不操作手机。保留水位，按收尾要求交 `needs_review`，无锁无动作时仅用受管账本查证，不探测设备。

## 委派前核对设备

主 Agent 从 Worker 冻结的 `workflow-run-input.json` 核对本单 Task、run、宿主、租户与受管分配的物理设备、profile、ADB 端口和 serial。核实 `lease_management` 为 `local=worker`、`central=caller` 时，主 Agent 就是中央租约调用方。主 Agent 通过 Worker 受管入口申请和归还本地锁，由 Worker 续期。身份、分工或授权期限缺失或不符时停止，不操作手机。

领锁前只查宿主受管配置，核实本轮分配可用的受管导航入口及只读动作范围，不探测设备。只用宿主已授权的原生操作机制。入口缺失、权限不明或设备不符时不申请锁、不委派、不操作手机，保留水位交 `needs_review`。

先用 `GET /api/brain/device-locks` 查该设备。确认空闲且本轮无未决申请时，用冻结的 `cleanup_deadline_ms` 减当前毫秒时间，除以 60000 向上取整，作为整数 `ttl_minutes`。业务已截止、剩余时间非正或租期超出授权时不申请。

主 Agent 调用 `POST /api/brain/device-locks/acquire`，显式传 `ttl_minutes`、冻结的物理 `device_name`、本任务 UUID 作为 `locked_by`，附 `task_id`、`run_id`、`host` 供审计。保存取得回执，独立读回设备、owner、原 `lease_version` 和有效期，核实 `expires_at` 不早于清理截止，覆盖操作和收尾。已有锁只凭本轮原回执与当前状态一致沿用。他人持有时合并待查窗口，不抢占。结果未知只查原请求，不补领。缺证、版本变化或期限不足时不委派，已取得的锁仍进入收尾。

中央租约确认后，主 Agent 核实同一宿主的受管入口、原锁路径和冻结的 `profile`，用 `lock-status` 查本机锁。确认空闲且本轮未申请过时，在同一 `profile` 执行 `lock-acquire-new`，owner 为 `registered-<run_id>`，保存取得回执。已有本轮锁只凭原回执沿用。申请结果未知只查原请求，不补领。入口不明、他人占用、过期或缺证时不委派，转收尾。

再用 `lock-status` 独立读回同一路径、profile 和本轮 owner，确认 `lock=held`、`stale=false`、`age < ttl`。委派和补读前重新核验发送凭据与授权，核实 Worker 续期、双锁归属和有效期，中央版本仍与原回执一致，业务未截止，任一不符即停。

主 Agent 按 references/activity-methods.json 召唤子 Agent，交受管导航上下文（宿主入口、设备绑定和只读动作范围）、冻结范围、本单授权及绑定依据、发送凭据的受控引用、冻结身份、双锁取得回执及双锁读回引用和截止时间，现场执行一次只读 review，只拟答、不发送。不调用自写业务脚本。误触或动作未决直接收尾。遇到缺页，先复核双锁和剩余时间，再带原水位和缺页范围让子 Agent 补读，不重复统计。

## 收尾

领锁前受阻且账本确认本轮从未申请锁、无设备动作时，直接交回执。其余情况无论成功、中止或未委派，均由主 Agent 查动作终态、原回执、同一入口的 `lock-status` 和中央当前状态。有在途动作、结果未知、换主、换版或归属不明时，保留保护并报告未决，不操作锁。

确认动作已结束且可安全归还后，只对本轮确实取得且当前 owner 仍匹配、未过期的本机锁，在原锁路径和原 `profile` 用 `lock-release-exact` 传原 owner `registered-<run_id>`。保存释放回执，再独立用 `lock-status` 确认原锁已解除。归还未确认时保留中央租约，只查原动作，不重发。仅凭当前空闲或缺回执不能认定从未取得。

本机归还已核实，或动作和锁账本独立证明本轮从未取得本机锁且未执行设备动作时，只对本轮确实取得且当前设备、owner 和版本仍匹配的中央锁，由主 Agent 调用 `POST /api/brain/device-locks/release`，传原 `device_name`、原 `locked_by` 和原版本 `expected_lease_version`。保留释放回执，再独立读回中央状态核实原租约已解除。换主、换版、409 或结果未知只查证并报告，不追新版本、不按 owner 单独释放、不重发。

主 Agent 核对设备归还、实际覆盖、按原单版本去重的回复和留资、拒收与未归因。拒收优先通知负责人暂停相关触达，未收到停联回执不得宣称已生效。未接入、断档、未核销均不得标为完整统计。仅交脱敏摘要，原文及联系方式不得进入任务回执。

## 交付回执

主 Agent 在每条退出路径收尾后都要在本轮工作目录写 `workflow-result.json`，包括受阻、未委派和归还未决。先将业务明细、实际覆盖与缺口、双锁归还凭据或未决原因另存为脱敏证据。受阻时写明保留的水位、待查窗口和下一步核验动作。`run-review` 单独交付。

按冻结的 `skill-deliveries-v1` 交一个六字段对象。主 Agent 对照原件重算活动 `evidence.review` 摘要，按 review 方法核实八项布尔值及其关联。回读落盘对象，逐项对照本轮身份、交件、状态和证据引用，再核宿主同单回执。五字段成功例即使通过格式检查也不能结单。独立核验者须将八项指标、授权对象与窗口、实际副作用和双锁归还逐一对照原件。草稿不算外发，sent=true 即使格式合法也不放行。涉及语义按上文独立复核，缺证不得报成功。

- `deliveries` 只收真实且核实完整的 `{"activity_key":"review","outputs":…}`，原样保留活动的 `outputs.Run.metrics`。活动证据另存，终态只用 `evidence[].ref` 引用。未委派、无完整交件或指标未知时交空数组，不能成功。归还未决仍保留已核交件。缺少或重复 review、空输出、额外顶层字段均退回核查。
- `task_id` 和 `run_id` 原样取自本轮冻结输入。
- `status` 按事实填写。唯一交件已核实、coverage_complete 为 true、目标达成且归还已核实才用 `completed`。已确认失败用 `failed`。覆盖、结果或归还仍有疑点用 `needs_review`，修正格式不改变业务状态。
- `summary` 为非空脱敏摘要，最多 2000 字符。
- `evidence` 最多 24 项，每项只能含 `ref`，值为非空的真实证据引用，最多 500 字符。禁止字符串数组。无证据填 `[]`，不得报成功。标识或证据缺失时报告缺口，禁止编造。

以下四行分别示范已归因回复且仅拟答、读取失败、同样已拟答但归还未决和断档致指标未知。只写符合本轮事实的一份，替换示意标识 T、R 和引用。

```jsonl
{"task_id":"T","run_id":"R","status":"completed","summary":"本人回复已归因，仅拟答。已覆盖授权窗口，双锁归还已核实。","evidence":[{"ref":"coverage.json"},{"ref":"review.json"}],"deliveries":[{"activity_key":"review","outputs":{"Run":{"metrics":{"replied":true,"consented_lead":false,"refused":false,"drafted":true,"attributed":true,"coverage_complete":true,"watermark_advanced":false,"sent":false}}}}]}
{"task_id":"T","run_id":"R","status":"failed","summary":"读取失败，双锁归还已核实。","evidence":[{"ref":"failure.json"}],"deliveries":[]}
{"task_id":"T","run_id":"R","status":"needs_review","summary":"本人回复已归因，仅拟答。本机锁归还未确认，保留中央租约，核查原动作。","evidence":[{"ref":"cleanup.json"},{"ref":"review.json"}],"deliveries":[{"activity_key":"review","outputs":{"Run":{"metrics":{"replied":true,"consented_lead":false,"refused":false,"drafted":true,"attributed":true,"coverage_complete":true,"watermark_advanced":false,"sent":false}}}}]}
{"task_id":"T","run_id":"R","status":"needs_review","summary":"覆盖断档，保留原水位，待补读缺页。","evidence":[{"ref":"gaps.json"}],"deliveries":[]}
```
