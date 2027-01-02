---
name: douyin-leadgen-104
description: Workflow 104的活动组织与交接目录；实际执行由各Activity自己的Skill完成，不作为单Activity操作方法。
metadata:
  change_summary: "0.15.5 同步共享预检的两项只读合同范围"
  version: 0.15.5
  validation: awaiting-real-run
  support_files:
    - services/phone-adb-controller/skills/douyin-leadgen-104/references/activity-methods.json
    - services/phone-adb-controller/skills/douyin-leadgen-104/references/evidence.md
    - services/phone-adb-controller/skills/douyin-leadgen-104/references/resources.md
    - services/phone-adb-controller/skills/douyin-leadgen-104/references/verification.md
    - services/phone-adb-controller/skills/douyin-leadgen-104/references/handoff.md

  document_role: workflow-index

---

# Workflow 104 · 线索触达与写回

主 Agent 只接本单 `douyin_lead_outreach`，不加载 00 管理技能，不串跑其他工作流。先核订单与当前授权。预检后按 verify_stage 决定是否进入发送，只有本单明确允许并符合条件才执行。发送结果未知只对账，不能靠重发补写回。最后收尾并核 verify_final，不启动 105。

普通交接按合同核对执行回执。关键点只认本次独立核验。FAIL 按差异退回原活动，已生效只修交件。UNKNOWN 定向补证，verifier_error 查核验环境。停住依赖，确认未执行且仍获准才从断点接管。更正后重新核验，仍未决就安全收尾。按既有协议交回 Brain。

`douyin_lead_outreach` 是 Workflow，独立消费本公司资格合格且未发送（飞书另须外部配送已确认）的原订单队列；沿订单读取已提交的103评分来源，无需启动或等待整批103。发送仍以本次任务已有明确授权为前提。

模拟仅用隔离脱敏样本，不触机、不认领、不占额、不实发、不写回真实记录，不把模拟结论当业务回执。真实任务按冻结授权区分只读、首次发送和补写回执。

## 通用底座 1.0

只读派单须匹配 douyin-leadgen-104-readonly 与 preflight → cleanup 两项索引。误载本四项索引时在派发前退回，不自行删步骤。

两项只读合同的 `company_queue` 必须显式给出整数 `check_limit=3`、`read_only=true` 和 `handoff_limit=1`，不设默认。缺失、越界或冲突在派发前退回，不能转实发。按唯一原单计数，排除和未决也占名额。只读检查到首张合格即停，最多交一张候选。不认领、不占发送额度、不触机、不发送、不写回。分报上限、实际检查、未决、未查、候选和停止原因。指定单只核原单，不套用队列额度。

<!-- shared-capabilities -->
```json
{"shared_capabilities":["android.ui-tree","records.dedup"]}
```

[预检时核订单身份与历史事实](references/evidence.md)。

主 Agent 只读本单冻结的 Workflow Skill、活动索引、合同与运行输入，按索引逐项委派。子 Agent 只读自己的 Activity Skill、本单输入及前序真实交件，按现场证据执行。主、子 Agent 不调用自写业务脚本、业务代理或预置执行器。只在本单授权、冻结声明和宿主能力交集内复用版本化工具。历史复用清单不证明本轮可用。

[委派前核对设备资源、写入和交件边界](references/resources.md)。

## 合同、执行提案与独立验收

以冻结 Activity Contract 的 budget、`run.deadline_ms` 和 `run.cleanup_deadline_ms` 为限。交接、补证与恢复不重置预算，收尾窗口不新增业务。核实硬性阻碍和可行替代后，仅停止受影响项。

按活动 ID 使用本单绑定的 agent_type。恢复先核原线程、最后回执、实际副作用及剩余预算。优先续接原子线程，原执行已停且合同允许才可接替，沿用原 Task、run、角色和动作身份。已成功只补缺证，结果未知只对账，不重发。确认未执行才在原授权内换可验证的方法继续。

从首个未完成处继续，未确认的动作不得重发。无法恢复时交硬性阻碍的证据。每次故障在本轮工作目录留脱敏记录，恢复成功也要记录。写明 Activity、现象、证据引用、尝试与结果、有效办法或剩余阻碍，以及应改进的 Workflow 或 Activity。主 Agent 在 `summary` 汇总，按既有 `evidence` 格式引用记录，避免暴露个人信息和凭据。不得修改本轮冻结的 Skill。

**主 Agent 核验与交接**

主 Agent 从本单冻结输入取参数。按原订单、检查范围和批准话术交触达事实。只读预检不授权发送，尝试未知只对账。派发前按索引逐项核对活动身份、路径、方法版本与实载摘要，缺失或不符停对应链。

仅并行无依赖的只读核对，按前序交件推进，设备动作和写入串行。普通步骤核字段和原件指针。

派发前按 `references/activity-methods.json` 的 `verification.instances` 与合同冻结业务顺序，在 `preflight` 后插入 `verify_stage`，在 `cleanup` 后插入 `verify_final`。阶段通过仍须在点击前核一次性登记与双锁。无可发订单或未决时不发送，不虚构写回，按实际占用收尾。只读请求不得启动四项合同。计费、写入、发送前仍由原活动逐次核对象、授权、额度与幂等状态。条件未命中不执行、不计成功。按实际结束分支核交件、未执行依据和副作用，不补造缺项。

[派发前核实独立核验绑定，每次核验按此交接](references/verification.md)。

可并查原订单与批准话术、拒收记录、时窗及额度账。只读选单终点核本批清单与排除依据。预检未完成或缺任一必需对象时，部分事实只作证据，不把空对象、候选或残缺 preflight 写进 deliveries，不进入发送。按实际占用收尾。

实发分支在认领、占额和点击前分别按阶段核原授权、收件人、账号、拒收、话术版本、时窗及当前幂等状态。点击前还须核双锁、本次唯一尝试与额度凭据。发送终点查原会话、尝试及预留账，未知不重发。写回前核同单事实与权限，终点独立读回原订单和获准的目标端，收尾核额度与双锁归属。

结构检查不能放行。缺证或结果未知只查原件，保留成果和断点，停受影响链，安全收尾。

每条退出路径把脱敏结果、未决项、核验与收尾证据引用作为 Run Report 随既有回执交宿主入 Brain，核同单读回，未确认只查原回执，不增字段。收到明确用户纠正，或去重后同类错误至少发生两次独立事件时，交主管按 003 workflow-improvement 复盘整单。对照原件查各步实际入口、版本、重复调用和未复用原因。隔离演练故障，费用另列。同负载、角色和费率下旧新盲评，修订后正常复跑至少两次，另验未见整单。每次成功成本按含失败和重试的主子总费用除以独立验收成功数。缺费用或零成功不报降本，质量不降且成本严格下降才提请人工审核推广。

## 活动组织

`preflight → send_dm → write_back → cleanup`

| Activity | 唯一操作Skill | 方法版本 |
|---|---|---|
| `preflight` | [douyin-leadgen-activity-104-preflight](../douyin-leadgen-activity-104-preflight/SKILL.md) | `1.10.4` |
| `send_dm` | [douyin-leadgen-activity-104-send-dm](../douyin-leadgen-activity-104-send-dm/SKILL.md) | `1.9.3` |
| `write_back` | [douyin-leadgen-activity-104-write-back](../douyin-leadgen-activity-104-write-back/SKILL.md) | `1.5.3` |
| `cleanup` | [douyin-leadgen-activity-104-cleanup](../douyin-leadgen-activity-104-cleanup/SKILL.md) | `0.11.1` |

机器引用真身为[Activity方法清单](references/activity-methods.json)。每个Activity使用自己的完整方法；只消费前驱持久结果，不要求回读本目录或旧手册。

**接续未决与停止条件**

[进入预检及核对未决订单时按原单接续](references/handoff.md)。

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
