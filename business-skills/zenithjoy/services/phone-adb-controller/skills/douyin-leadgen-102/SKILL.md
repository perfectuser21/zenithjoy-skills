---
name: douyin-leadgen-102
description: Workflow 102的活动组织与交接目录；实际执行由各Activity自己的Skill完成，不作为单Activity操作方法。
metadata:
  change_summary: "0.18.25 预检与收尾按同一证据位置核对双锁"
  version: 0.18.25
  validation: awaiting-real-run
  support_files:
    - services/phone-adb-controller/skills/douyin-leadgen-102/references/activity-methods.json
    - services/phone-adb-controller/skills/douyin-leadgen-102/references/inputs.md
    - services/phone-adb-controller/skills/douyin-leadgen-102/references/leases.md
    - services/phone-adb-controller/skills/douyin-leadgen-102/references/verification.md
    - services/phone-adb-controller/skills/douyin-leadgen-102/references/qualification.md
    - services/phone-adb-controller/skills/douyin-leadgen-102/references/handoff.md
    - services/phone-adb-controller/skills/douyin-leadgen-102/references/receipt.md

  document_role: workflow-index

---

# Workflow 102 · 视频处理与评论采集

主 Agent 只接本单 `douyin_video_processing`，不加载 00 管理技能，不串跑其他工作流。按单 VID 核 scope.video_ids，依次预检、判重、核资格。资格经 verify_stage 通过才交采集。只收已核评论，保留抽样范围，完成路径收尾后核 verify_final。受阻提前收尾时按宿主实际节点交回已核事项、未执行项和缺证，不把归还设备当作终验通过。不启动 103。

普通交接按合同核对执行回执。关键点只认本次独立核验。FAIL 按差异退回原活动，已生效只修交件。UNKNOWN 定向补证，verifier_error 查核验环境。停住依赖，确认未执行且仍获准才从断点接管。更正后重新核验，仍未决就安全收尾。按既有协议交回 Brain。

`douyin_video_processing` 是 Workflow；下表各 Activity 的 Skill 才是具体操作方法。消费已核 101 交件或本企业同片库存，原子领取、按原政策判资格，合格才采评论。

## 通用底座 1.0

[分工时读取参数摘要](references/inputs.md)。本版活动要求树优先。若本单明确要求纯视觉，派发前报告观察模式不兼容，不触机，不擅改模式。判重前交接来源模式、本单取链范围与原单依据，不能沿用 101 的一次性权限。

从本单冻结输入读取 `comment_limit`，不设默认。显式采样的 `task_sample.target` 必须与它同源、同值，均为合同允许的正整数。按模式核必填项，缺失、越界、不同源或不相等均在首次派发前退回，不取较小值消解冲突，不触机、不认领、不计费。合同只给上限时不补造采样目标。核对通过后才按授权、分档和剩余额度取最小可采量。大视频分档不得提高小任务上限。已提交待核也占额度，写入未知先对账，不补采凑数。按原目标分报已提交、已核、未决和停止原因。未达标保留已核 ID 和断点，不能报采样完成。

<!-- shared-capabilities -->
```json
{"shared_capabilities":["android.ui-tree","records.dedup","douyin.comment-rows"]}
```

主 Agent 只读本单冻结的 Workflow Skill、活动索引、合同与运行输入。按活动 ID 使用本单绑定的 agent_type，逐项委派，每次指定 `fork_turns=none`。交接目标、冻结 Activity Skill 绝对路径、`workflow-run-input.json` 绝对路径、`run.deadline_ms`、`run.cleanup_deadline_ms` 及本步所需的前序真实交件引用。子 Agent 只读自己的方法、本单输入和前序交件，现场决定操作，不回读本目录或旧方法。

主、子 Agent 不调用自写业务脚本、业务代理或预置执行器。只在本单授权、冻结声明和宿主能力交集内复用版本化工具。历史复用清单不证明本轮可用。同一原件、参数及版本只解析一次，按需核字段、摘要与引用。

只传已授权的原生工具、只读能力、原件引用和必要摘要。主 Agent 独立核验权限与交件。业务读写只交获授权的子 Agent，不调用业务服务。凭据只交引用，仅限授权原生客户端进程内取值。不得输出连接串、密钥或原生异常。按冻结租户、公司、line 和目标核参数化读写范围、条件提交回执与同租户正本的独立读回。缺同租户访问、原子条件或读回能力时交 `blocked/tool_unavailable`。

预检核 `resources` 内的受管分配 `managed-device-assignment/v1`、`source_sha256`、本人账号和双锁。后续按需交接同一租约、`device_binding.adb_port`、`device_binding.adb_serial` 与实际原件。交资格时附同版政策、判重结果、录音及百炼授权和剩余预算依据。缺项从原分配补证，禁止猜测或替换资源。

## 合同、执行提案与独立验收

[预检前和每次交接核资源、续期与恢复](references/leases.md)。

从首个未完成处继续，未确认的动作不得重发。无法恢复时交硬性阻碍的证据。每次故障在本轮工作目录留脱敏记录，恢复成功也要记录。写明 Activity、现象、证据引用、尝试与结果、有效办法或剩余阻碍，以及应改进的 Workflow 或 Activity。主 Agent 在 `summary` 汇总，按既有 `evidence` 格式引用记录，避免暴露个人信息和凭据。不得修改本轮冻结的 Skill。

**主 Agent 核验与交接**

主 Agent 从本单冻结输入取参数。按冻结 VID 范围、采样模式与额度交已核评论。续跑先核原转写与判定，缺证不重复计费。派发前按索引逐项核对活动身份、路径、方法版本与实载摘要，缺失或不符停对应链。

仅并行无依赖的只读核对，按前序交件推进，设备动作和写入串行。预检按合同把中央锁和本机锁的原件引用保留在 evidence，Device 只收已声明的字段。按冻结 delivery.schema 核 outputs 和 evidence。逐组按角色打开原件，核对本单与对象。判重已认领时，确认资格能从 evidence.claim.readback 读取同批领取原件，再交下一步。状态沿用执行回执。把完整交件引用交给下游，摘要保留全部候选及未决项。缺件先回原线程补交，未知副作用不得重放。

派发前按 `references/activity-methods.json` 的 `verification.instances` 与合同冻结业务顺序，在 `qualification` 后插入 `verify_stage`，在 `cleanup` 后插入 `verify_final`。阶段通过后只采 matched 项。已核的拒绝也是资格判定结果。逐项判定及交件完整时按 delivered 上报完成，不因 matched 数为零报 empty。全拒绝时按合同委派 collection 只读复核空集，未决不作拒绝。计费、写入、发送前仍由原活动逐次核对象、授权、额度与幂等状态。条件未命中不执行、不计成功。按实际结束分支核交件、未执行依据和副作用，不补造缺项。

[派发前核实独立核验绑定，每次核验按此交接](references/verification.md)。

可并查冻结视频与分享链、同租户认领记录及转写额度。串行核设备和当前视频，认领前确认去重与可领状态。录音、付费转写和写入前分别核同片身份、授权、余量和已有回执。按下文覆盖规则复核标题、文案、音频与资格依据。错片不采，转写未知只查原请求。资格终点查转写回执与视频判定，采集终点按 VID、批次和评论 ID 查归属及提交集合，收尾核认领和双锁账。

结构检查不能放行。缺证或结果未知只查原件，保留成果和断点，停受影响链，安全收尾。

每条退出路径把脱敏结果、未决项、核验与收尾证据引用作为 Run Report 随既有回执交宿主入 Brain，核同单读回，未确认只查原回执，不增字段。收到明确用户纠正，或去重后同类错误至少发生两次独立事件时，交主管按 003 workflow-improvement 复盘整单。对照原件查各步实际入口、版本、重复调用和未复用原因。隔离演练故障，费用另列。同负载、角色和费率下旧新盲评，修订后正常复跑至少两次，另验未见整单。每次成功成本按含失败和重试的主子总费用除以独立验收成功数。缺费用或零成功不报降本，质量不降且成本严格下降才提请人工审核推广。

## 活动组织

`preflight → dedup → qualification → collection → cleanup`

| Activity | 唯一操作Skill | 方法版本 |
|---|---|---|
| `preflight` | [douyin-leadgen-activity-102-preflight](../douyin-leadgen-activity-102-preflight/SKILL.md) | `0.14.4` |
| `dedup` | [douyin-leadgen-activity-102-dedup](../douyin-leadgen-activity-102-dedup/SKILL.md) | `0.11.6` |
| `qualification` | [douyin-leadgen-activity-102-qualification](../douyin-leadgen-activity-102-qualification/SKILL.md) | `0.12.19` |
| `collection` | [douyin-leadgen-activity-102-collection](../douyin-leadgen-activity-102-collection/SKILL.md) | `0.14.3` |
| `cleanup` | [douyin-leadgen-activity-102-cleanup](../douyin-leadgen-activity-102-cleanup/SKILL.md) | `0.13.5` |

机器引用真身为[Activity方法清单](references/activity-methods.json)，版本必须与上述方法文件一致。101/102共用同一份preflight与cleanup，不复制。

[派发判重、资格及接收交件时核对证据](references/qualification.md)。

主 Agent 在采集前和每次续采前核对目标差额及复核和收尾余量，按活动与运行最早业务截止、收尾截止、租约和本轮耗时证据安排提前介入。只有采集交回正余量且仍获授权才可继续。缺证先复核，余量不足立即停止新增，优先交回已核集合与未决断点，按时转收尾。正式采样按真实已核数量验收，未达目标不报足额，不以收尾成功替代上游终态。

同片同批不得扩大配额。采集 Activity 只传差量、累计数及逐条原件引用。只计已读回且通过验收的评论，未决不占成果名额，尝试和耗时照计。单人缺证、余量为正且没有在途动作或不明写入时，让原采集子 Agent 继续核下一位。指定评论或指定人不替换，不扩大配额。未达标保留已核 ID、批次及断点。

收尾只归还本单实际取得的资源。分列前序异常、已核成果和收尾结果。未决不得报成功，局部成果不能代表整批完成。

## 输入与交接

- 由调用者提供真实Task/run、公司/租户/line、冻结公司配置与原政策、处理范围/数量/截止及各Activity获授权工具和资源。Workflow负责组织与交接，不替Activity猜账号、扩大范围或自创工具权限。
- 正式有界采样的 `collection` 完成交件可进入本轮最终 `deliveries`。核本次采样达到冻结配额，以及同批评论、原件、真实 PG 独立读回和 `outputs.Comment`、`outputs.Video` 一致；视频仍留真实未穷尽状态，不进入 103 默认队列。只用确切 Task/run、原批次和明确范围向下游交接。
- 103普通队列不绑定某次102；正式采样必须明确来源并核交接，不得意外继承或自行补造SOURCE_RUN。资格、采集、评分、标记、配送分别报告；104 模拟不授权发送，实际发送须另核授权。

## 工作流之间的异步交接

101持久化视频，102消费已验证视频并采评论；103独立消费本公司合格的已提交评论，104 按冻结路由核合格 PG 订单，仅飞书路径另核配送确认，Notion 路径不以投影代替授权。各Workflow内部按Activity顺序执行，Workflow之间通过持久队列解耦，不强制同一run或等整批上游完成。

普通103默认队列仍要求评论所属视频已核资格且状态为“评论已采”。部分写入只证明已逐条提交且读回的评论，视频按原进度和本轮租约收尾；此结果不会自动进入默认评分队列。

[交回时核对逐条来源与可消费范围](references/handoff.md)。

## 实现与状态

读回本次视频逐项判定、合格视频的评论结果和实际入库记录；部分采集须标明范围和仍欠的证据。业务结果由主 Agent 在全部必要 Activity 和收尾完成后提交。在当前可写工作目录创建 `workflow-result.json`，字段为原输入文件中的 `task_id`、`run_id`，以及 `status`、`summary`、`evidence`、`deliveries`。状态取 `completed`、`failed` 或 `needs_review`。已完成须有读回的业务产物引用，写入 `evidence` 里的 `{"ref":"原业务记录引用"}` 对象。取不到证据时按实际状态提交；Activity 返回文字和进程退出都不能当业务产物。

每个已完成且有非空输出的 Activity 在 `deliveries` 中交一项。`deliveries[].activity_key` 逐字取冻结合同 `activities[].key` 的短名，不带工作流前缀，不得用 `activity_ref`。`outputs` 为该 Activity Skill 实际交回、主 Agent 已核实的对象。收尾合同允许的空对象仅留在活动原件，独立核实后引用归还或未决证据，禁止填造。按受信宿主的冻结范围逐项独立复核，禁止自行删减。活动 evidence 按对象和字段嵌套非空原件引用，终态只留 evidence[].ref。缺证或与宿主全量要求冲突时交 needs_review。交齐冻结合同的全部活动，且业务和收尾验收通过，才写 `completed`。空 `outputs` 不进入 `deliveries`，缺项不得报成功。失败或待核时只保留已核实的非空交件，每项仅含 `activity_key` 和 `outputs`，活动证据另存并引用。没有可交项则交 `deliveries: []`。在 `summary` 写明缺项。预检和收尾分别填 `preflight`、`cleanup`。提交前核 `summary` 为 1–2000 字，`evidence` 最多 24 条，每项仅含非空 `ref`，每个引用最多 500 字。

[五项验收与两次核验均通过，才用冻结的 workflow-receipt 组装成功回执](references/receipt.md)。

## 宿主恢复能力声明

恢复次数、授权范围和截止以本单为准。已确认成功的动作不重复执行。

<!-- agent-recovery-policy -->
```json
{"agent_recovery":{"max_additional_turns":1}}
```
