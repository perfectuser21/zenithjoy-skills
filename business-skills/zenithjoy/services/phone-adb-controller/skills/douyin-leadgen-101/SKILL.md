---
name: douyin-leadgen-101
description: Workflow 101的活动组织与交接目录；实际执行由各Activity自己的Skill完成，不作为单Activity操作方法。
metadata:
  change_summary: "0.12.67: 只验收同一视频有评论证据的发现结果"
  version: 0.12.67
  validation: awaiting-real-run
  support_files:
    - services/phone-adb-controller/skills/douyin-leadgen-101/references/activity-methods.json

  document_role: workflow-index

---

# Workflow 101 · 视频发现

`douyin_video_discovery` 是 Workflow；下表各 Activity 的 Skill 才是具体操作方法。按公司关键词与真实筛选发现视频；输入数量是上限，不能保证搜到。

## 通用底座 1.0

按活动 ID 使用本单绑定的 agent_type。补证优先续接原子线程，确需接替时沿用同一步的角色、证据和剩余预算。模型流中断时，先核原子线程、最后一次设备回执与目标视频的入库记录。原线程还在恢复时不要并行重开同一视频。已写入就补独立读回，未写入则保留已确认的链接和证据，从首个缺项继续。区分尝试数、重复数与实际新增数。

主 Agent 只读本单冻结的 Workflow Skill、活动索引、合同与运行输入，按索引逐项委派。子 Agent 只读自己的 Activity Skill、本单输入及前序真实交件，现场观察后逐步执行。双方不调用自写业务脚本、业务代理或预置执行器。只传已授权的原生工具、数据源和凭据引用，不传密钥。主 Agent 从同租户正本和本轮原件独立核验后再交接。

从冻结公司配置核公司、租户、line、政策版本与目标账号。使用授权 PostgreSQL 客户端查正本与条件写入，提交后独立读回。保存本轮真实原件和回执。缺同租户访问、原子条件或读回能力时交 `blocked/tool_unavailable`。只写本次发现的视频和指标。

由启动指令交来的 `workflow-run-input.json` 读取原 Task、run、业务入参和截止。主 Agent 按下表为每个 Activity 启动子 Agent，明确 `fork_turns=none`，传该 Activity 的 Skill 绝对路径、冻结输入文件路径、两条绝对截止、上一步回执和实际需要的其他前序真实交件。主 Agent 核实际返回和原件再启动下一项。

手机步骤使用 `resources` 中的 `managed-device-assignment/v1`，核本单 Task/run、公司、机器、账号和设备。沿预检取得并读回的同一中央租约和本地锁交接，仅让收尾归还本轮资源。区分手机物理标识和冻结的 ADB locator，各项使用各自字段。

子 Agent 用 `adb -P <adb_port> -s <adb_serial>` 操作本次设备。每次页面变化先用 `shell -T uiautomator dump /sdcard/window.xml` 及随后 `shell -T cat /sdcard/window.xml` 读取实时树。树读不到所需信息时，调用 `shell -T screencap -p` 保存并看当前原图。按当场结果决定一个动作，操作后重新观察。

读回本次发现的视频记录及来源；实测单须核实至少一条已落库的视频，空结果按任务约定处理。业务结果由主 Agent 在全部必要 Activity 和收尾完成后提交。在当前可写工作目录创建 `workflow-result.json`，字段为原输入文件中的 `task_id`、`run_id`，以及 `status`、`summary`、`evidence`、`deliveries`。状态取 `completed`、`failed` 或 `needs_review`。已完成须有读回的业务产物引用，写入 `evidence` 里的 `{"ref":"原业务记录引用"}` 对象。取不到证据时按实际状态提交；Activity 返回文字和进程退出都不能当业务产物。

主 Agent 核验下列边界，业务写入只由获授权的子 Agent 执行。仅在获授权的原生客户端进程内读取本轮凭据引用。命令行、终端、日志和交件都不得输出连接串、密钥或原生异常。出错仅报脱敏错误类别、操作和未决范围。无法保证时停止。不调用业务服务、业务脚本或预制代理。涉及数据库时，按冻结授权直连 PostgreSQL，用参数化查询限定租户、公司、line 和目标范围。以原生读写和提交后独立读回的原件验收，不拼造旧协议回执。

每个已完成的 Activity 在 `deliveries` 中交一项。`deliveries[].activity_key` 逐字取冻结合同 `activities[].key` 的短名，不带工作流前缀，不得用 `activity_ref`。`outputs` 为该 Activity Skill 实际交回、主 Agent 已核实的非空对象。只有交件覆盖本次合同的全部 Activity，且业务和收尾验收通过，才写 `completed`。失败或待核时只保留已核实的交件，在 `summary` 写明缺项；没有已核实的交件时写空数组。提交前核 `summary` 为 1–2000 字，`evidence` 最多 24 条，每项仅含非空 `ref`，每个引用最多 500 字。

供下游 Workflow 使用的共享交件来自 `collect_videos`，按其 Activity Skill 交 `Video`。保留后续比对所需的真实业务字段、记录 ID 和证据摘要。下游仍从本公司业务库读回相同记录并核原运行，缺失或不一致时保持受阻。不要把截图原件、大段原始页面或凭据放入交件。

## 合同、执行提案与独立验收

按本单冻结的 Activity 合同、公司政策和交件要求执行。子 Agent 直接读回关键业务结果，把原始回执与未确认项交给主 Agent。主 Agent 据此判断后续步骤，最终交付可从业务系统独立读回的记录。

预算只引用冻结Activity Contract的 `budget` 与本run原绝对截止：业务受 `run.deadline_ms` 约束，收尾受 `run.cleanup_deadline_ms` 约束，本版各业务步骤共用整单剩余时间，收尾共用清理窗口。主 Agent 在将受阻结果提交为终态之前，须独立复核原件并尝试可行的替代方法。换Activity、恢复或新工具调用不重置剩余时间；不得挪用收尾窗口新增业务。

恢复时沿用原 Task、run、动作身份和已完成成果。在本单授权和原截止内处理可恢复问题。写入、控制或发送结果未知时，先读回原动作和目标状态；未确认的动作不得重发。

主 Agent 对本单目标负责。子 Agent 报错时，先核对目标差距、最后一次成功的原件、实际副作用、剩余时间与额度。能恢复就要求原子 Agent 换一种可验证的办法，从首个未完成处继续，核实结果再交接。原执行已停且合同允许时才可接替。不要并发争用资源、盲目重复或另开任务重置预算。

搜索页状态丢失时，先核已入库的视频与未处理的候选。回到同一关键词和筛选条件，从未核实的卡片继续，不重复入库。

未达目标时，主 Agent 必须核实硬性阻碍的证据。仅在授权、租约、额度或截止不允许继续，或核实必要条件确实无法满足且安全替代方法已用尽时，才结束受影响的动作。继续其余获准且独立的工作，按合同收尾。正常业务判定按原标准交付，不为达标放宽证据或改变结论。

每次故障在本轮工作目录留脱敏记录，恢复成功也要记录。写明 Activity、现象、证据引用、尝试与结果、有效办法或剩余阻碍，以及应改进的 Workflow 或 Activity。主 Agent 在 `summary` 汇总，按既有 `evidence` 格式引用记录，避免暴露个人信息和凭据。不得修改本轮冻结的 Skill。

## 活动组织

`preflight → collect_videos → cleanup`

| Activity | 唯一操作Skill | 方法版本 |
|---|---|---|
| `preflight` | [douyin-leadgen-activity-102-preflight](../douyin-leadgen-activity-102-preflight/SKILL.md) | `0.12.21` |
| `collect_videos` | [douyin-leadgen-activity-101-collect-videos](../douyin-leadgen-activity-101-collect-videos/SKILL.md) | `0.13.33` |
| `cleanup` | [douyin-leadgen-activity-102-cleanup](../douyin-leadgen-activity-102-cleanup/SKILL.md) | `0.11.27` |

机器引用真身为[Activity方法清单](references/activity-methods.json)，版本必须与上述方法文件一致。101/102共用同一份preflight与cleanup，不复制。

## 输入与交接

- 采集前明确只收有评论的视频。逐条核对有评论的证据，接受同片详情可靠正数，或在总数未知、显示冲突时核实同片面板内真实评论。只显示「评论」不能准入，零条、暂无评论或仍未核实的只记尝试。主 Agent 发现缺证先在原额度内续接取证，不以已写入代替核验。
- 零条合格不能算目标达成。只要目标未达，仍有原首屏已授权槽位且现场可安全继续，就交原采集步骤接着处理。耗尽时交实际数量、排除与未核实原因，区分采样结束与目标达成，照常收尾。
- 将预检读回的政策原件、设备锁归属和到期时间交采集。核对本次实测目标与尝试上限，分别报告新增、已提交的重复发现更新和只读重复命中。要求新增时只有本轮新增满足目标，配额用尽就交真实结果，不追加候选。
- 由调用者提供真实Task/run、公司/租户/line、冻结公司配置与原政策、处理范围/数量/截止及各Activity获授权工具和资源。Workflow负责组织与交接，不替Activity猜账号、扩大范围或自创工具权限。
- 每个Activity只读本次明确输入和自己的方法，不回读本目录作操作前提，不再加载旧业务Skill。后继Activity消费前驱真实持久回执；未知或失败不能用文字补pass。cleanup仍按原责任处理，不能把业务失败洗成完成。
- 视频身份、筛选、同视频指标与来源持久读回。101不做公司业务资格判断、录音或评论采集。
- 103普通队列不绑定某次102；正式采样必须明确来源并核交接，不得意外继承或自行补造SOURCE_RUN。资格、采集、评分、标记、配送分别报告；104发送仍需独立授权。

## 工作流之间的异步交接

101持久化视频，102消费已验证视频并采评论；103独立消费本公司合格的已提交评论，104独立消费配送已确认的合格订单。各Workflow内部按Activity顺序执行，Workflow之间通过持久队列解耦，不强制同一run或等整批上游完成。

103来源按本次冻结合同区分：ordinary常规队列核本公司视频资格与评论状态；ordinary `committed_partial_ids` 可精确消费已经提交且原生身份、视频资格和公司政策均已核实的评论，不以整个102完成为前提，也不把其视频改为完成。formal整run采样交接才要求明确102 source_run及该run合格的reconciliation、完整spans、qualification与collection精确交接；该分支的失败或未完成来源仍隔离。两条路径均不遍历旁批次，不造SOURCE_RUN或修改状态放行；任务显式限批时保留原来源和精确ID范围。

“可独立消费”说明队列关系，不代表已有常驻消费者或自动唤醒；每次由已配置的调度或本次任务实际启动，启动方式与运行证据分别核实。同一手机的101/102/104仍遵守设备锁，103评分和标记不占手机。

## 实现与状态

每个 Activity 使用自己的 Skill。子 Agent 逐步选择要做的操作，按本轮可用的通用工具执行并核结果。原生客户端的实际权限以本单授权为准。

方法与分发版本、通用工具就绪、真实实机和持久读回分别验收。从本单冻结合同确认候选最大数量、为空的正常条件和采样范围。

## 宿主恢复能力声明

恢复次数、授权范围和截止以本单为准。已确认成功的动作不重复执行。

<!-- agent-recovery-policy -->
```json
{"agent_recovery":{"max_additional_turns":1}}
```
