---
name: douyin-leadgen-104
description: Workflow 104的活动组织与交接目录；实际执行由各Activity自己的Skill完成，不作为单Activity操作方法。
metadata:
  change_summary: "0.15.2 按活动索引调用共享核验并保留独立读回"
  version: 0.15.2
  validation: awaiting-real-run
  support_files:
    - services/phone-adb-controller/skills/douyin-leadgen-104/references/activity-methods.json

  document_role: workflow-index

---

# Workflow 104 · 线索触达与写回

`douyin_lead_outreach` 是 Workflow，独立消费本公司资格合格且未发送（飞书另须外部配送已确认）的原订单队列；沿订单读取已提交的103评分来源，无需启动或等待整批103。发送仍以本次任务已有明确授权为前提。

模拟仅用隔离脱敏样本，不触机、不认领、不占额、不实发、不写回真实记录，不把模拟结论当业务回执。真实任务按冻结授权区分只读、首次发送和补写回执。

## 通用底座 1.0

只读派单须匹配 douyin-leadgen-104-readonly 与 preflight → cleanup 两项索引。误载本四项索引时在派发前退回，不自行删步骤。

本单 `company_queue` 必须显式给出整数 `check_limit`（1–50）、`read_only=true` 和 `handoff_limit=1`，不设默认。缺失、越界或冲突在派发前退回，不能转实发。按唯一原单计数，排除和未决也占名额。只读检查到首张合格即停，最多交一张候选。不认领、不占发送额度、不触机、不发送、不写回。分报上限、实际检查、未决、未查、候选和停止原因。指定单只核原单，不套用队列额度。

<!-- shared-capabilities -->
```json
{"shared_capabilities":["android.ui-tree","records.dedup"]}
```

只传已授权的原生工具、只读能力、原件引用及必要摘要，不传密钥。同一原件、参数与版本只解析一次。主 Agent 等待交件事件，异常、续期或临近截止时介入，按原件和同租户正本独立核验。

历史事实与本轮结果分列，历史气泡不计本次实发。账号未核实不得发送。

主 Agent 只读本单冻结的 Workflow Skill、活动索引、合同与运行输入，按索引逐项委派。子 Agent 只读自己的 Activity Skill、本单输入及前序真实交件，按现场证据执行。主、子 Agent 不调用自写业务脚本、业务代理或预置执行器。只在本单授权、冻结声明和宿主能力交集内复用版本化工具。历史复用清单不证明本轮可用。

主 Agent 读取 Worker 提供的 `workflow-run-input.json`，沿用本次 Task/run、冻结输入、截止和 `resources`。按活动表逐项启动子 Agent，显式指定 `fork_turns=none`，交对应 Skill 绝对路径、冻结输入路径、业务与清理截止、当前目标和前序真实交件。预检或发送受阻也要进入清理，只归还本轮可确认的资源。

按 `managed-device-assignment/v1` 交接同一设备与预检取得的中央租约和本机锁。业务步骤核对原单、授权、账号、额度与证据，缺工具交具体缺口。

发送未知只对账，不重发，未能确认交 `needs_review`。确认已发只补获授权的原单缺失回执。主 Agent 在必要 Activity 和收尾完成后提交 `workflow-result.json`，字段为原输入中的 `task_id`、`run_id`，以及 `status`、`summary`、`evidence`、`deliveries`。状态取 `completed`、`failed` 或 `needs_review`，已完成须引用独立读回的业务产物。

由获授权的子 Agent 执行业务写入。凭据仅限获授权的原生客户端进程内使用，不暴露连接串、密钥或原生异常。不调用业务服务。核验参数化读写范围绑定租户、公司、业务线及目标，要求提交回执与独立读回。

每个已完成的 Activity 在 `deliveries` 中交一项。`deliveries[].activity_key` 逐字取冻结合同 `activities[].key` 的短名，不带工作流前缀，不得用 `activity_ref`。`outputs` 为该 Activity Skill 实际交回、主 Agent 已核实的对象。合同允许的空对象也须有当轮证据，若最终接口要求非空则保留证据报待核，不伪造。按受信宿主的冻结范围逐项独立复核，禁止自行删减。活动 evidence 按对象和字段嵌套非空原件引用，终态只留 evidence[].ref。缺证或与宿主全量要求冲突时交 needs_review。交齐冻结合同的全部活动，且业务和收尾验收通过，才写 `completed`。失败或待核时只保留已核实的交件，在 `summary` 写明缺项；没有已核实的交件时写空数组。提交前核 `summary` 为 1–2000 字，`evidence` 最多 24 条，每项仅含非空 `ref`，每个引用最多 500 字。

## 合同、执行提案与独立验收

以冻结 Activity Contract 的 budget、`run.deadline_ms` 和 `run.cleanup_deadline_ms` 为限。交接、补证与恢复不重置预算，收尾窗口不新增业务。核实硬性阻碍和可行替代后，仅停止受影响项。

按活动 ID 使用本单绑定的 agent_type。恢复先核原线程、最后回执、实际副作用及剩余预算。优先续接原子线程，原执行已停且合同允许才可接替，沿用原 Task、run、角色和动作身份。已成功只补缺证，结果未知只对账，不重发。确认未执行才在原授权内换可验证的方法继续。

从首个未完成处继续，未确认的动作不得重发。无法恢复时交硬性阻碍的证据。每次故障在本轮工作目录留脱敏记录，恢复成功也要记录。写明 Activity、现象、证据引用、尝试与结果、有效办法或剩余阻碍，以及应改进的 Workflow 或 Activity。主 Agent 在 `summary` 汇总，按既有 `evidence` 格式引用记录，避免暴露个人信息和凭据。不得修改本轮冻结的 Skill。

**主 Agent 核验与交接**

主 Agent 从本单冻结输入取参数。按原订单、检查范围和批准话术交触达事实。只读预检不授权发送，尝试未知只对账。派发前按索引逐项核对活动身份、路径、方法版本与实载摘要，缺失或不符停对应链。

仅并行无依赖的只读核对，按前序交件推进，设备动作和写入串行。普通步骤核字段和原件指针。

派发前按 `references/activity-methods.json` 的 `verification.instances` 与合同冻结编排顺序 `preflight → verify_stage → send_dm → write_back → cleanup → verify_final`。阶段通过仍须在点击前核一次性登记与双锁。无可发订单或未决时不发送，不虚构写回，按实际占用收尾。只读请求不得启动四项合同。计费、写入、发送前仍由原活动逐次核对象、授权、额度与幂等状态。条件未命中不执行、不计成功。按实际结束分支核交件、未执行依据和副作用，不补造缺项。

受信宿主从本单授权目录绑定共享活动 004 `verification`，逐次比对实载 activity_id、version_id、skill_id、version、revision、合同 contract_sha256、入口 `workflow-verification/scripts/local.mjs#runActivity` 及文件 sha256。共享版本独立核对。未登记、不可用、版本不符或缺证即停受影响链，不得报成功，仍按原授权安全收尾。核验不授予实发权，不增加业务活动或 deliveries。

主 Agent 按实例的 scope、criteria 和 evidence 组织核验。`input_mapping` 中的 `$input` 指主 Agent 的核验上下文，不新增客户输入。受信宿主按映射将 order、delivery、readback、review 原件指针和只读取证函数交给 `runActivity`。涉及语义时由未参与执行者按 run-verify 复核同批原件，原件变化重验，无需复核时 review 传空串。

独立核验者按 `instance_key` 分存实际输入、实载版本、交件、独立读回和完整回执。每个实例从获准来源重新读回，核 Task/run、对象、版本、时效、预期字段与按序保留重复的副作用。读回不得早于所核动作，最终核验重新核对原单与实际交付，不跨实例复用读回或旧回执。仅 verdict=PASS 放行依赖，FAIL 查差异，UNKNOWN 只补证。非 PASS 停止依赖业务，不得报成功，仍按原授权安全收尾，不重放副作用。

可并查原订单与批准话术、拒收记录、时窗及额度账。只读选单终点核本批清单与排除依据。预检未完成或缺任一必需对象时，部分事实只作证据，不把空对象、候选或残缺 preflight 写进 deliveries，不进入发送。按实际占用收尾。

实发分支在认领、占额和点击前分别按阶段核原授权、收件人、账号、拒收、话术版本、时窗及当前幂等状态。点击前还须核双锁、本次唯一尝试与额度凭据。发送终点查原会话、尝试及预留账，未知不重发。写回前核同单事实与权限，终点独立读回原订单和获准的目标端，收尾核额度与双锁归属。

结构检查不能放行。缺证或结果未知只查原件，保留成果和断点，停受影响链，安全收尾。

每条退出路径把脱敏结果、未决项、核验与收尾证据引用作为 Run Report 随既有回执交宿主入 Brain，核同单读回，未确认只查原回执，不增字段。收到明确用户纠正，或去重后同类错误至少发生两次独立事件时，交主管按 003 workflow-improvement 复盘整单。对照原件查各步实际入口、版本、重复调用和未复用原因。隔离演练故障，费用另列。同负载、角色和费率下旧新盲评，修订后正常复跑至少两次，另验未见整单。每次成功成本按含失败和重试的主子总费用除以独立验收成功数。缺费用或零成功不报降本，质量不降且成本严格下降才提请人工审核推广。

## 活动组织

`preflight → send_dm → write_back → cleanup`

| Activity | 唯一操作Skill | 方法版本 |
|---|---|---|
| `preflight` | [douyin-leadgen-activity-104-preflight](../douyin-leadgen-activity-104-preflight/SKILL.md) | `1.10.1` |
| `send_dm` | [douyin-leadgen-activity-104-send-dm](../douyin-leadgen-activity-104-send-dm/SKILL.md) | `1.9.2` |
| `write_back` | [douyin-leadgen-activity-104-write-back](../douyin-leadgen-activity-104-write-back/SKILL.md) | `1.5.2` |
| `cleanup` | [douyin-leadgen-activity-104-cleanup](../douyin-leadgen-activity-104-cleanup/SKILL.md) | `0.11.0` |

机器引用真身为[Activity方法清单](references/activity-methods.json)。每个Activity使用自己的完整方法；只消费前驱持久结果，不要求回读本目录或旧手册。

**接续未决与停止条件**

每次获授权开启下一轮时，先交预检核本次范围内的未决订单、尝试、额度和双侧回执。只有明确尚未准备、未尝试、归本人并符合释放条件的认领可交收尾。

仅 company_queue 且 read_only=true 可用以下两项只读范围。指定单保留原约束，不进入两项合同。只读选单仅用受信宿主另行冻结的 douyin-leadgen-104-readonly 和两项合同 `preflight → cleanup`。只读不启动 send_dm 或 write_back。四项合同收到只读请求不得改合同或触达，保留证据并报 needs_review。下文实发所需的写权限、双锁和额度占位不适用于只读选单。选单结果单列在 `summary`，未执行的活动不造交件。若合同要求全部实发活动，则如实报告选单结果和整单验收缺口。由预检子 Agent 核对，返回候选或未选原因后委派只读收尾，不启动发送和业务写回。不得把候选当实发授权。

只读选单时，主 Agent 先核预检交回的有序 PG 主键、检查上限和已检查清单，飞书再按原批次核对两端 ID 和精确匹配证据。缺少飞书关联的原单仍占检查名额。恢复只补同批缺证，拒收批外候选，不在另一端另取一批。逐单分列已排除、未决、未查及入选，达到上限仍无匹配就报告本批未选原因，不能推断全公司无单。

指定单不换人。只读任务仅核历史事实，分别报告核实项和未知项，不进发送或业务写回，按实际持锁情况清理。历史核验不计本次发送。仅当任务与合同均允许只读结单时按核验结果结单，否则报告验收范围不符。仅公司队列模式可在预检阶段顺序筛选；报告筛过的数量、排除原因和唯一入选订单。全部已发和存在未决分别报告，未决不算空队列。

主 Agent 交接同一原单的授权来源、认领依据、两个版本及尝试回执。分列认领、实际点击、发件气泡、双侧回写和资源释放。首次发送须核实本进程首次成功的原子尝试登记与一次性额度。已登记不重复，结果未知保留保护。

本单只处理冻结范围。不得因为还有额度而新增订单、换号或增加发送次数。区分暂时故障、平台限制和客户主动暂停。记录原因、最后动作和最早复核时间，下一轮再看当前授权与实际状态，不自动恢复客户暂停。没有后续调度时只交接，不承诺自动重跑。

## 输入与交接

按 `tenant_id`、`company_id` 与冻结的 `workspace.platform` 核对交件。仅接收本公司的 notion 或 feishu 路由。未配置时仅沿用本公司已明确绑定的旧飞书单，缺证或冲突不跨平台补写。

- 调用者提供真实Task/run、公司/租户/line、公司政策与批准话术、实际发送账号/profile/serial、目标范围、数量、截止及各Activity已授权工具。按冻结在本单且仍有效的授权执行。只读核验或隔离验证不得实发或修改真实订单，历史会话的许可不自动沿用。
- 只接同租户公司的原订单，核已提交的 103 评分与资格。PG 为订单和发送事实来源，Notion 与飞书按冻结绑定隔离，不串单、不双写。飞书另核已确认配送及原表回执。投影不证明发送授权或未发。空队列记 skipped，未决不记成功。
- 每个Activity交出原订单身份、真实结果、证据与持久读回。cleanup保留prepared/已发/unknown保护，不能把归位完成当发送完成。

## 实现与状态

实发需要本轮实际获得的通用原订单和线索读写能力、共享设备锁、一次性原子登记能力与可独立读回的原始证据。一次性登记须能按当前账号和授权额度同时作持久占位，不依赖 Agent 本地文件或自报。缺任一能力时提交原件、具体缺口和 `blocked/tool_unavailable`。本 Skill 不作为这些能力已经部署或已通过实体发送验收的凭据。

## 宿主恢复能力声明

恢复次数、授权范围和截止以本单为准。已确认成功的动作不重复执行。

<!-- agent-recovery-policy -->
```json
{"agent_recovery":{"max_additional_turns":1}}
```
