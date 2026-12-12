---
name: douyin-leadgen-102
description: Workflow 102的活动组织与交接目录；实际执行由各Activity自己的Skill完成，不作为单Activity操作方法。
metadata:
  change_summary: "0.13.82: 由资格子 Agent 根据现场选择录制方法并核对转写来源"
  version: 0.13.82
  validation: awaiting-real-run
  support_files:
    - services/phone-adb-controller/skills/douyin-leadgen-102/references/activity-methods.json
    - services/phone-adb-controller/skills/douyin-leadgen-102/references/foundation-managed-resources.md

  document_role: workflow-index

---

# Workflow 102 · 视频处理与评论采集

`douyin_video_processing` 是 Workflow；下表各 Activity 的 Skill 才是具体操作方法。消费可验证101来源，原子领取、按原政策判资格，合格才采评论。

## 通用底座 1.0

主 Agent 读取[通用受管资源说明](references/foundation-managed-resources.md)，核对本轮可用资源，并把说明的冻结绝对路径和当前 Activity 所需的资源描述交给子 Agent。

由启动指令交来 `workflow-run-input.json` 时，主 Agent 从中取得本次任务、运行编号、输入和截止。按下表逐个启动子 Agent，每次明确指定 `fork_turns=none`。启动指令须交代当前 Activity 名称与目标、实际冻结的 Activity Skill 绝对路径、`workflow-run-input.json` 绝对路径、`run.deadline_ms` 与 `run.cleanup_deadline_ms`，以及当前 Activity 所需的前序真实交件原件引用。子 Agent 据此读取自己的方法、冻结输入和实际前序交件，在本轮截止和资源范围内现场执行。主 Agent 核对真实返回后再启动下一项。

子 Agent 使用 Codex 当前可用的工具，按 Activity Skill 现场选择操作。业务读写沿用本单的账号、设备、租户和目标范围。同一个动作结果未知时，先读回原动作的状态。

沿冻结输入的任务授权和本轮发现的通用能力执行。用 `company_snapshot` 核公司、租户、line、政策版本和目标账号，用 `record_read` 读取 Video 与 Comment 真身，用 `record_update` 比较并更新原行，用 `record_insert` 保存本轮核实的评论，由资格子 Agent 自选原生工具、等待和恢复方式取得同片影音，录前确认本单转写入口接受该来源及写入凭据，禁止回退预置录制器。在本单证据目录保存当前原件和实际回执；写后从正本重新读取。必须具备原状态条件更新和同租户证据读回。能力未声明、无法执行所需原子条件或不能读回时，交已有证据与 `blocked/tool_unavailable`。

正式派单时，从冻结输入的 `resources` 读取受管设备和账号分配，并由预检子 Agent 核对和取得本轮租约。预检返回实际持锁与本人账号证据后，再交给有相应需要的后续子 Agent。换 Activity 时交接同一租约，清理时只归还本单拥有的资源。设备、账号或租约未确认时，保留已有证据并报告受阻。

用标准 `adb -P <adb_port> -s <adb_serial>` 指向本单冻结的 `device_binding.adb_port` 和 `device_binding.adb_serial`。每遇新页面先用 `shell -T uiautomator dump /sdcard/window.xml`，成功后用 `shell -T cat /sdcard/window.xml` 读取当前 XML。树失败、空白或缺当前步骤所需信息时，用 `shell -T screencap -p` 保存并查看当前原图。子 Agent 看结果决定一个动作，操作后重新观察。每条命令沿用本单连接，禁止另开 TCP 连接。

读回本次视频逐项判定、合格视频的评论结果和实际入库记录；部分采集须标明范围和仍欠的证据。业务结果由主 Agent 在全部必要 Activity 和收尾完成后提交。在当前可写工作目录创建 `workflow-result.json`，字段为原输入文件中的 `task_id`、`run_id`，以及 `status`、`summary`、`evidence`、`deliveries`。状态取 `completed`、`failed` 或 `needs_review`。已完成须有读回的业务产物引用，写入 `evidence` 里的 `{"ref":"原业务记录引用"}` 对象。取不到证据时按实际状态提交；Activity 返回文字和进程退出都不能当业务产物。

每个已完成的 Activity 在 `deliveries` 中交一项。每项的 `activity_key` 取本次冻结合同中的活动键，`outputs` 为该 Activity Skill 实际交回、主 Agent 已核实的非空对象。只有交件覆盖本次合同的全部 Activity，且业务和收尾验收通过，才写 `completed`。失败或待核时只保留已核实的交件，在 `summary` 写明缺项；没有已核实的交件时写空数组。

供下游 Workflow 使用的共享交件来自 `collection`，按其 Activity Skill 交 `Comment`。保留后续比对所需的真实业务字段、记录 ID 和证据摘要。下游仍从本公司业务库读回相同记录并核原运行，缺失或不一致时保持受阻。不要把截图原件、大段原始页面或凭据放入交件。

## 合同、执行提案与独立验收

按本单冻结的 Activity 合同、公司政策和交件要求执行。子 Agent 直接读回关键业务结果，把原始回执与未确认项交给主 Agent。主 Agent 据此判断后续步骤，最终交付可从业务系统独立读回的记录。

预算只引用冻结Activity Contract的 `budget` 与本run原绝对截止：业务受 `run.deadline_ms` 约束，收尾受 `run.cleanup_deadline_ms` 约束，实际可用时间取适用Activity预算和相应绝对截止的更早者。换Activity、恢复或新工具调用不重置剩余时间；不得挪用收尾窗口新增业务。

恢复时沿用原 Task、run、动作身份和已完成成果。在本单授权和原截止内处理可恢复问题。写入、控制或发送结果未知时，先读回原动作和目标状态；未确认的动作不得重发。

## 活动组织

`preflight → dedup → qualification → collection → cleanup`

资格已逐项验收、所有目标真实 rejected 时，保留结果并从 qualification 进 cleanup。只有合格视频才进入 collection。采集账号取自本轮受管分配和预检实际原生读回。子 Agent 先核同片视听证据，再依据当前公司冻结政策判断并记录原文依据。

| Activity | 唯一操作Skill | 方法版本 |
|---|---|---|
| `preflight` | [douyin-leadgen-activity-102-preflight](../douyin-leadgen-activity-102-preflight/SKILL.md) | `0.12.16` |
| `dedup` | [douyin-leadgen-activity-102-dedup](../douyin-leadgen-activity-102-dedup/SKILL.md) | `0.8.33` |
| `qualification` | [douyin-leadgen-activity-102-qualification](../douyin-leadgen-activity-102-qualification/SKILL.md) | `0.9.29` |
| `collection` | [douyin-leadgen-activity-102-collection](../douyin-leadgen-activity-102-collection/SKILL.md) | `0.10.29` |
| `cleanup` | [douyin-leadgen-activity-102-cleanup](../douyin-leadgen-activity-102-cleanup/SKILL.md) | `0.11.23` |

机器引用真身为[Activity方法清单](references/activity-methods.json)，版本必须与上述方法文件一致。101/102共用同一份preflight与cleanup，不复制。

## 输入与交接

- 由调用者提供真实Task/run、公司/租户/line、冻结公司配置与原政策、处理范围/数量/截止及各Activity获授权工具和资源。Workflow负责组织与交接，不替Activity猜账号、扩大范围或自创工具权限。
- 每个Activity只读本次明确输入和自己的方法，不回读本目录作操作前提，不再加载旧业务Skill。后继Activity消费前驱真实持久回执；未知或失败不能用文字补pass。cleanup仍按原责任处理，不能把业务失败洗成完成。
- 正式有界采样的 `collection` 完成交件可进入本轮最终 `deliveries`。核本次采样达到冻结配额，以及同批评论、原件、真实 PG 独立读回和 `outputs.Comment`、`outputs.Video` 一致；视频仍留真实未穷尽状态，不进入 103 默认队列。只用确切 Task/run、原批次和明确范围向下游交接。
- 103普通队列不绑定某次102；正式采样必须明确来源并核交接，不得意外继承或自行补造SOURCE_RUN。资格、采集、评分、标记、配送分别报告；104发送仍需独立授权。

## 工作流之间的异步交接

101持久化视频，102消费已验证视频并采评论；103独立消费本公司合格的已提交评论，104独立消费配送已确认的合格订单。各Workflow内部按Activity顺序执行，Workflow之间通过持久队列解耦，不强制同一run或等整批上游完成。

普通103默认队列仍要求评论所属视频已核资格且状态为“评论已采”。部分写入只证明已逐条提交且读回的评论，视频按原进度和本轮租约收尾；此结果不会自动进入默认评分队列。

普通API活动可由调用者显式交接 `committed_partial_ids` 精确评论ID清单（1～50条，`source_run=null`）：仅接纳原生身份与视频配对证据完整verified、同102来源批次、账号绑定和102/103冻结公司/租户/line/版本/政策及评分规则一致的已提交评论。视频保留“待判定”或原102处理租约；unknown凭证不能评分，具体补证据和操作分别见collection、scoring、mark_leads各自方法。此模式不扩大默认队列。

正式102采样仍须明确指定其102 `source_run`，并核对该run合格的reconciliation、完整spans及qualification/collection精确交接；普通API显式交接不能替代这些正式凭证。未完成或失败来源不能靠改状态放行，任务显式限批时保留原来源范围。

“可独立消费”说明队列关系，不代表已有常驻消费者或自动唤醒；每次由已配置的调度或本次任务实际启动，启动方式与运行证据分别核实。同一手机的101/102/104仍遵守设备锁，103评分和标记不占手机。

## 实现与状态

每个 Activity 使用自己的 Skill。子 Agent 逐步选择要做的操作，按本轮可用的通用工具执行并核结果。工具名称描述冻结输入应交付的能力，真实部署和本轮提供情况以运行输入为准。

方法与分发版本、通用工具就绪、真实实机和持久读回分别验收。从本单冻结合同核资格、评论写入和正式采样的证据要求。

## 宿主恢复能力声明

恢复次数、授权范围和截止以本单为准。已确认成功的动作不重复执行。

<!-- agent-recovery-policy -->
```json
{"agent_recovery":{"max_additional_turns":1}}
```
