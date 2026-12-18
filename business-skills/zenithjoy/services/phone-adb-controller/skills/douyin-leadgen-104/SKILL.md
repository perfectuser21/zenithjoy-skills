---
name: douyin-leadgen-104
description: Workflow 104的活动组织与交接目录；实际执行由各Activity自己的Skill完成，不作为单Activity操作方法。
metadata:
  change_summary: "0.14.0 按企业工作台绑定区分 PostgreSQL 事实和 Notion、飞书交付"
  version: 0.14.0
  validation: awaiting-real-run
  support_files:
    - services/phone-adb-controller/skills/douyin-leadgen-104/references/activity-methods.json

  document_role: workflow-index

---

# Workflow 104 · 线索触达与写回

`douyin_lead_outreach` 是 Workflow，独立消费本公司资格合格且未发送（飞书另须外部配送已确认）的原订单队列；沿订单读取已提交的103评分来源，无需启动或等待整批103。发送仍以本次任务已有明确授权为前提。

按冻结的 tenant_id、company_id 唯一读取 enabled 的 tenant_company_profiles.runtime_config.workspace.platform。仅认 notion 或 feishu。仅未配置平台且同租户公司有明确旧飞书绑定时沿用飞书。Notion 核 customer_workspaces 同租户、公司、平台、父页 workspace.parent_id 和 structure_ready，核父页下 workspace.data_sources.leads、workspace.data_sources.outreach 数据源 UUID。配置冲突或身份不明停止业务操作，不跨平台补缺。

订单和发送事实以 PG 为准。按同公司、业务线核 leadgen_bridge_outbox.id、lead_id、comment_id 与 payload.qualification 的 tenant_id、company_id。Notion 线索记录标识为 lead_id，触达记录标识和订单标识均为 outbox.id。仅在合同允许时，Notion 的 lead_record_id 和 record_id 取 PG outbox.id。旧 exact 若只接收飞书原单则停止，不伪造 ID。投影不能证明授权或未发送。只读筛选时缺 Notion 投影单列缺口，不影响同批 PG 核验和选单。双侧回执要求在 Notion 路径核 PG 订单、关联线索及尝试账。

## 通用底座 1.0

<!-- shared-capabilities -->
```json
{"shared_capabilities":["android.ui-tree","records.dedup"]}
```

只交接受信宿主提供的只读能力。同一原件、参数与版本只解析一次，交接摘要和原件引用，主 Agent 独立核证时按需取字段，不重复展开整树。以本单授权、冻结工作流与当前活动声明的交集为限。核对每次调用的版本、原件与结果，异常交原活动 Agent 接管。修复须独立验收再复用，不能据此扩大权限或重放写入。

按活动 ID 使用本单绑定的 agent_type。补证优先续接原子线程，确需接替时沿用同一步的角色、证据和剩余预算。先区分首次发送、补写回执和只读验收。账号标识不可见时换原生入口核对，仍缺证据则保留未知，不能推定匹配或不匹配。已发送只补授权范围内缺失的原单回执。可能已发送时先查原会话和登记，禁止再点发送。只读验收分别报告历史事实和本轮验证结果，不把历史气泡算作本次实发。

主 Agent 只读本单冻结的 Workflow Skill、活动索引、合同与运行输入，按索引逐项委派。子 Agent 只读自己的 Activity Skill、本单输入及前序真实交件，现场观察后逐步执行。双方不调用自写业务脚本、业务代理或预置执行器。只传已授权的原生工具、只读能力、数据源和凭据引用，不传密钥。主 Agent 等交件事件，按最早租约和截止预留续期与收尾时间。正常执行不轮询子线程或复读现场文件。异常、续期或接近截止时主动介入。交件按原件引用从同租户正本和本轮原件独立核验，缺项只补相关证据，再交接。

主 Agent 读取 Worker 提供的 `workflow-run-input.json`，沿用本次 Task/run、冻结输入、截止和 `resources`。按活动表逐项启动子 Agent，显式指定 `fork_turns=none`，交对应 Skill 绝对路径、冻结输入路径、业务与清理截止、当前目标和前序真实交件。预检或发送受阻也要进入清理，只归还本轮可确认的资源。

设备租约由预检从 Brain 取得，连同本机锁的原回执交接，后续沿用。按本单授权用 PostgreSQL 客户端和所选平台官方 API 读写记录，由发送子 Agent 在共享账中原子登记一次尝试，保存原始设备证据并独立读回。工具及其实际调用方式来自本次启动的授权资源。未提供时报告具体缺少的读写、持久化或证据能力。订单、策略、额度、收件人与发送判定都按子 Agent 自己的 Activity Skill 处理。

手机 Activity 从冻结的 `managed-device-assignment/v1` 读取本轮 `adb_port` 和 `adb_serial`，沿用预检取得的本人锁。每步由子 Agent 通过 `adb -P <adb_port> -s <adb_serial>` 读当前 `uiautomator dump` 控件树，缺本步信息时用 `screencap -p` 看当前截图。手机操作由子 Agent 根据原件直接通过 ADB 执行，随后看新页面。最后一次发送点击同样由发送子 Agent 直接执行。写回只读写原订单与关联线索。

由 write_back 子 Agent 读回原订单和已经确认的发送事实；已发未写回只补原单，发送结果未知交 `needs_review`。主 Agent 在必要 Activity 和收尾完成后提交 `workflow-result.json`，字段为原输入中的 `task_id`、`run_id`，以及 `status`、`summary`、`evidence`、`deliveries`。状态取 `completed`、`failed` 或 `needs_review`，已完成须引用独立读回的业务产物。

主 Agent 核验下列边界，业务写入只由获授权的子 Agent 执行。仅在获授权的原生客户端进程内读取本轮凭据引用。命令行、终端、日志和交件都不得输出连接串、密钥或原生异常。出错仅报脱敏错误类别、操作和未决范围。无法保证时停止。不调用业务服务、业务脚本或预制代理。涉及数据库时，按冻结授权直连 PostgreSQL，用参数化查询限定租户、公司、line 和目标范围。以原生读写和提交后独立读回的原件验收，不拼造旧协议回执。

每个已完成的 Activity 在 `deliveries` 中交一项。`deliveries[].activity_key` 逐字取冻结合同 `activities[].key` 的短名，不带工作流前缀，不得用 `activity_ref`。`outputs` 为该 Activity Skill 实际交回、主 Agent 已核实的非空对象。只有交件覆盖本次合同的全部 Activity，且业务和收尾验收通过，才写 `completed`。失败或待核时只保留已核实的交件，在 `summary` 写明缺项；没有已核实的交件时写空数组。提交前核 `summary` 为 1–2000 字，`evidence` 最多 24 条，每项仅含非空 `ref`，每个引用最多 500 字。

## 合同、执行提案与独立验收

按本单冻结的 Activity 合同、公司政策和交件要求执行。子 Agent 直接读回关键业务结果，把原始回执与未确认项交给主 Agent。主 Agent 据此判断后续步骤，最终交付可从业务系统独立读回的记录。

预算只引用冻结Activity Contract的 `budget` 与本run原绝对截止：业务受 `run.deadline_ms` 约束，收尾受 `run.cleanup_deadline_ms` 约束，本版各业务步骤共用整单剩余时间，收尾共用清理窗口。主 Agent 在将受阻结果提交为终态之前，须独立复核原件并尝试可行的替代方法。换Activity、恢复或新工具调用不重置剩余时间；不得挪用收尾窗口新增业务。

恢复时沿用原 Task、run、动作身份和已完成成果。在本单授权和原截止内处理可恢复问题。写入、控制或发送结果未知时，先读回原动作和目标状态；未确认的动作不得重发。

主 Agent 对本单目标负责。子 Agent 报错时，先核对目标差距、最后一次成功的原件、实际副作用、剩余时间与额度。能恢复就要求原子 Agent 换一种可验证的办法，从首个未完成处继续，核实结果再交接。原执行已停且合同允许时才可接替。不要并发争用资源、盲目重复或另开任务重置预算。

发送前故障先核动作登记与会话现场。只要可能已发就停止发送动作，核实消息与原单。确认已发只补授权回写，无法判清交待核，不再次点击发送。

未达目标时，主 Agent 必须核实硬性阻碍的证据。仅在授权、租约、额度或截止不允许继续，或核实必要条件确实无法满足且安全替代方法已用尽时，才结束受影响的动作。继续其余获准且独立的工作，按合同收尾。正常业务判定按原标准交付，不为达标放宽证据或改变结论。

每次故障在本轮工作目录留脱敏记录，恢复成功也要记录。写明 Activity、现象、证据引用、尝试与结果、有效办法或剩余阻碍，以及应改进的 Workflow 或 Activity。主 Agent 在 `summary` 汇总，按既有 `evidence` 格式引用记录，避免暴露个人信息和凭据。不得修改本轮冻结的 Skill。

## 活动组织

`preflight → send_dm → write_back → cleanup`

| Activity | 唯一操作Skill | 方法版本 |
|---|---|---|
| `preflight` | [douyin-leadgen-activity-104-preflight](../douyin-leadgen-activity-104-preflight/SKILL.md) | `1.9.0` |
| `send_dm` | [douyin-leadgen-activity-104-send-dm](../douyin-leadgen-activity-104-send-dm/SKILL.md) | `1.9.0` |
| `write_back` | [douyin-leadgen-activity-104-write-back](../douyin-leadgen-activity-104-write-back/SKILL.md) | `1.5.0` |
| `cleanup` | [douyin-leadgen-activity-104-cleanup](../douyin-leadgen-activity-104-cleanup/SKILL.md) | `0.10.0` |

机器引用真身为[Activity方法清单](references/activity-methods.json)。每个Activity使用自己的完整方法；只消费前驱持久结果，不要求回读本目录或旧手册。

**接续未决与停止条件**

每次获授权开启下一轮时，取新单前先核本次范围内的未决订单、尝试、额度和双侧回执。认领后悬空达 40 分钟是核查信号，不自动释放、不重新发送。只有明确尚未准备、未尝试、归本人并符合释放条件的认领可交收尾。已准备、已发送或状态未知时保留保护，先核原动作。已发只补获准的缺失回执，不能证明是否发出时留待复核。

本入口的 `company_queue` 是只读选单任务。下文实发所需的写权限、双锁和额度占位不适用于只读选单。选单结果单列在 `summary`，未执行的活动不造交件。若合同要求全部实发活动，则如实报告选单结果和整单验收缺口。只交预检子 Agent 核对，返回候选或未选原因后收尾，不启动发送和业务写回。不得把候选当实发授权。

只读选单时，主 Agent 先核预检交回的有序 PG 主键、检查上限和已检查清单，飞书再按原批次核对两端 ID 和精确匹配证据。缺少飞书关联的原单仍占检查名额。恢复只补同批缺证，拒收批外候选，不在另一端另取一批。逐单分列已排除、未决、未查及入选，达到上限仍无匹配就报告本批未选原因，不能推断全公司无单。

指定单不换人。只读任务仅核历史事实，分别报告核实项和未知项，不进发送或业务写回，按实际持锁情况清理。历史核验不计本次发送。仅当任务与合同均允许只读结单时按核验结果结单，否则报告验收范围不符。仅公司队列模式可在预检阶段顺序筛选；报告筛过的数量、排除原因和唯一入选订单。全部已发和存在未决分别报告，未决不算空队列。

主 Agent 交接同一原单的授权来源、认领依据、两个版本及尝试回执。预检遇到旧机器名或空设置时，让负责预检的子 Agent 核实换机登记和本单决定。未核实不得发送。订单已认领时先查归属，已登记尝试时只核对原会话与回执。运行报告分列认领、实际点击、发件气泡、双侧回写和资源释放，区分本轮动作与历史事实。

本单只处理冻结范围。不得因为还有额度而新增订单、换号或增加发送次数。区分暂时故障、平台限制和客户主动暂停。记录原因、最后动作和最早复核时间，下一轮再看当前授权与实际状态，不自动恢复客户暂停。没有后续调度时只交接，不承诺自动重跑。

## 输入与交接

- 调用者提供真实Task/run、公司/租户/line、公司政策与批准话术、实际发送账号/profile/serial、目标范围、数量、截止及各Activity已授权工具。按冻结在本单且仍有效的授权执行。只读核验或隔离验证不得实发或修改真实订单，历史会话的许可不自动沿用。
- 104异步消费合格订单，按原订单核验历史 provider 或受权 Agent 的评分存档。本次触达另核正文、权限与额度。来源、资格、配送、发送分别记账；空队列记skipped，未决不记成功。
- send_dm 核对同一原订单的认领、准备及一次性额度。子 Agent 将原订单、公司、账号、目标、批准正文摘要和动作绑定到同一持久记录。只有本次进程收到首次成功的原子尝试登记回执，且实际画面与设备锁仍匹配，才直接点击一次。结果未知只读回原动作；已发未写回只补 write_back。
- 每个Activity交出原订单身份、真实结果、证据与持久读回。cleanup保留prepared/已发/unknown保护，不能把归位完成当发送完成。

## 实现与状态

实发需要本轮实际获得的通用原订单和线索读写能力、共享设备锁、一次性原子登记能力与可独立读回的原始证据。一次性登记须能按当前账号和授权额度同时作持久占位，不依赖 Agent 本地文件或自报。缺任一能力时提交原件、具体缺口和 `blocked/tool_unavailable`。本 Skill 不作为这些能力已经部署或已通过实体发送验收的凭据。

## 宿主恢复能力声明

恢复次数、授权范围和截止以本单为准。已确认成功的动作不重复执行。

<!-- agent-recovery-policy -->
```json
{"agent_recovery":{"max_additional_turns":1}}
```
