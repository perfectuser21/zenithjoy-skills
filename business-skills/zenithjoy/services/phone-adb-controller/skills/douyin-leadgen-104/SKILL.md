---
name: douyin-leadgen-104
description: Workflow 104的活动组织与交接目录；实际执行由各Activity自己的Skill完成，不作为单Activity操作方法。
metadata:
  change_summary: "0.9.26: 按原生 Agent 执行上下文接续冻结业务证据"
  version: 0.9.26
  validation: awaiting-real-run
  support_files:
    - services/phone-adb-controller/skills/douyin-leadgen-104/references/activity-methods.json

  document_role: workflow-index

---

# Workflow 104 · 线索触达与写回

`douyin_lead_outreach` 是 Workflow，独立消费本公司资格合格、外部配送已确认且未发送的原订单队列；沿订单读取已提交的103评分来源，无需启动或等待整批103。发送仍以本次任务已有明确授权为前提。

## 通用底座 1.0

原生业务请求经本机 `$FOUNDATION_BUSINESS_SOCKET` 向 `POST /business` 发送 JSON 对象 `{"operation":"动作名","input":{}}`，Content-Type 为 `application/json`。宿主识别当前主、子 Agent 的 Task/run 和公司；请求不自行填写这些身份字段，不携带登录凭据。该 socket 未随本轮启动提供时，如实交设备或业务证据及 `blocked/tool_unavailable`。主 Agent 把本轮 socket 的使用方式和前序真实回执交给相应子 Agent。子 Agent 按自己的 Skill 发送实际请求，手机页面仍由 Agent 现场判断。

主 Agent 读取 Worker 提供的 `workflow-run-input.json`，沿用本次 Task/run、冻结输入、截止和 `resources`。按下表每个 Activity 启动子 Agent，显式指定 `fork_turns=none`，交该 Activity 的 Skill 绝对路径、冻结输入文件路径、业务与清理截止、当前目标和前序真实交件，包括必要的上一步回执。每次只在真实回执支持时推进。预检或发送受阻时保留证据，由清理 Activity 核对并只归还本轮实际取得的资源。

手机 Activity 只接受 Worker 冻结的 `managed-device-assignment/v1`，从本次 `resources.device_binding` 取得 `adb_port` 与 `adb_serial`。双锁由预检核实，后续沿用同一台设备和原 owner。子 Agent 使用 `adb -P <adb_port> -s <adb_serial>` 现场决定操作，每次先用 `uiautomator dump` 取当前树，缺本步所需信息时用 `screencap -p` 看当前原图，一次动作后重新观察。写回 Activity 只读写业务记录。只有当前已授权的正式业务服务能够绑定同一原订单、当前账号、批准正文与一次性动作，并消费同一份受控发送额度时，才可进入发送；缺能力就交原件和缺口。

由 write_back 子 Agent 读回原订单和真实发送回执；已发未回写只补原单，发送结果未知则提交 needs_review。业务结果由主 Agent 在全部必要 Activity 和收尾完成后提交。在当前可写工作目录创建 `workflow-result.json`，字段为原输入文件中的 `task_id`、`run_id`，以及 `status`、`summary`、`evidence`。状态取 `completed`、`failed` 或 `needs_review`。已完成须有读回的业务产物引用，写入 `evidence` 里的 `{"ref":"原业务记录引用"}` 对象。取不到证据时按实际状态提交；Activity 返回文字和进程退出都不能当业务产物。

## 合同、执行提案与独立验收

按本单冻结的 Activity 合同、公司政策和交件要求执行。子 Agent 直接读回关键业务结果，把原始回执与未确认项交给主 Agent。主 Agent 据此判断后续步骤，最终交付可从业务系统独立读回的记录。

预算只引用冻结Activity Contract的 `budget` 与本run原绝对截止：业务受 `run.deadline_ms` 约束，收尾受 `run.cleanup_deadline_ms` 约束，实际可用时间取适用Activity预算和相应绝对截止的更早者。换Activity、恢复或新工具调用不重置剩余时间；不得挪用收尾窗口新增业务。

恢复时沿用原 Task、run、动作身份和已完成成果。在本单授权和原截止内处理可恢复问题。写入、控制或发送结果未知时，先读回原动作和目标状态；未确认的动作不得重发。

## 活动组织

`preflight → send_dm → write_back → cleanup`

| Activity | 唯一操作Skill | 方法版本 |
|---|---|---|
| `preflight` | [douyin-leadgen-activity-104-preflight](../douyin-leadgen-activity-104-preflight/SKILL.md) | `1.4.14` |
| `send_dm` | [douyin-leadgen-activity-104-send-dm](../douyin-leadgen-activity-104-send-dm/SKILL.md) | `1.6.2` |
| `write_back` | [douyin-leadgen-activity-104-write-back](../douyin-leadgen-activity-104-write-back/SKILL.md) | `1.2.6` |
| `cleanup` | [douyin-leadgen-activity-104-cleanup](../douyin-leadgen-activity-104-cleanup/SKILL.md) | `0.7.11` |

机器引用真身为[Activity方法清单](references/activity-methods.json)。每个Activity使用自己的完整方法；只消费前驱持久结果，不要求回读本目录或旧手册。

## 输入与交接

- 调用者提供真实Task/run、公司/租户/line、公司政策与批准话术、实际发送账号/profile/serial、目标范围、数量、截止及各Activity已授权工具。沿用会话已有授权，不自行扩大目标、内容或次数。
- 104异步消费合格订单，按原订单核验历史 provider 或受权 Agent 的评分存档。本次触达另核正文、权限与额度。来源、资格、配送、发送分别记账；空队列记skipped，未决不记成功。
- send_dm保持原canonical claim→prepared→一次发送协议；同一目标、账号和批准正文绑定同一持久动作。由子 Agent 现场核对象和正文，选择实际唯一发送位置，单次服务只核验并执行这一击、记账和防重。未知结果只读回，不换run/ID重复发送；已发未写回只补write_back。
- 每个Activity交出原订单身份、真实结果、证据与持久读回。cleanup保留prepared/已发/unknown保护，不能把归位完成当发送完成。

## 实现与状态

Workflow Skill只组织活动。实际执行使用各Activity方法和本次明确授予的已部署工具；没有安全领单/prepare/发送/写回接口时报告具体缺口，不凭手册构造工具或绕防重复状态机。

正式冻结宿主使用其原合同、绑定、工具和资源权限；普通API任务使用当前任务明确的工具。旧宿主兼容资料不作为新任务执行依赖。本次整理方法与分发，不表示已安装后台调度或完成实体手机发送验收。

## 宿主恢复能力声明

恢复次数、授权范围和截止以本单为准。已确认成功的动作不重复执行。

<!-- agent-recovery-policy -->
```json
{"agent_recovery":{"max_additional_turns":1}}
```
