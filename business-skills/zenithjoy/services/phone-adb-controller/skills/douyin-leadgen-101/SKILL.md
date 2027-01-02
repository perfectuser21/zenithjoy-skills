---
name: douyin-leadgen-101
description: Workflow 101的活动组织与交接目录；实际执行由各Activity自己的Skill完成，不作为单Activity操作方法。
metadata:
  change_summary: "0.16.3 交接规范作品地址，补证后独立重验"
  version: 0.16.4
  validation: awaiting-real-run
  support_files:
    - services/phone-adb-controller/skills/douyin-leadgen-101/references/activity-methods.json
    - services/phone-adb-controller/skills/douyin-leadgen-101/references/authorization.md
    - services/phone-adb-controller/skills/douyin-leadgen-101/references/exceptions.md
    - services/phone-adb-controller/skills/douyin-leadgen-101/references/cleanup.md
    - services/phone-adb-controller/skills/douyin-leadgen-101/references/verification.md

  document_role: workflow-index

---

# Workflow 101 · 视频发现

主 Agent 只接本单 `douyin_video_discovery`，不加载 00 管理技能，不串跑其他工作流。按预检、视频采集、收尾执行。只把本次核实入库的视频交回，不启动 102。

按冻结公司关键词和筛选发现有评论的视频，核真实入库及归还。数量是上限。资格判断、录音、评论采集和评分不在本单范围。

## 通用底座 1.0

从 `workflow-run-input.json` 核 Task、run、业务输入、`deadline_ms`、`cleanup_deadline_ms` 和 `managed-device-assignment/v1`。读本单冻结合同和[活动索引](references/activity-methods.json)，按键核对方法身份、版本、实载摘要及 `delivery.schema`。缺失、冲突即停相关链，保留收尾窗口，交接和补证不重置预算。

主 Agent 按本单绑定的 agent_type 和 `fork_turns=none` 逐项启动子 Agent，传该活动的 Skill 绝对路径、冻结输入路径、两条截止、权限、前序真实交件与原件引用。仅委派相应活动的附加输入，不让执行者加载整套流程。等交件事件或异常，在最早租约到期或截止前介入。只有无依赖的只读核对可并行。

子 Agent 只读自己的 Activity Skill、本步冻结输入及前序真实交件，附加输入缺失或版本不符即停相关动作。限本单授权、冻结声明和宿主能力交集。优先使用已验证且适用的版本化工具，缺失或页面变化由原线程依 Skill 读现场接管。不调用自写业务脚本、业务代理或预置执行器。只传已授权的原生工具、只读能力、原件引用和必要摘要。仅授权子线程在租户、公司、业务线和目标范围内参数化读写，不调用业务服务。凭据限原生客户端进程内使用，不暴露连接串、密钥和原生异常。冻结版本本轮不改。

<!-- shared-capabilities -->
```json
{"shared_capabilities":["android.ui-tree","records.dedup"]}
```

## 活动组织

`preflight → collect_videos → cleanup`

| Activity | 唯一操作Skill | 方法版本 |
|---|---|---|
| `preflight` | [douyin-leadgen-activity-102-preflight](../douyin-leadgen-activity-102-preflight/SKILL.md) | `0.14.4` |
| `collect_videos` | [douyin-leadgen-activity-101-collect-videos](../douyin-leadgen-activity-101-collect-videos/SKILL.md) | `0.16.27` |
| `cleanup` | [douyin-leadgen-activity-102-cleanup](../douyin-leadgen-activity-102-cleanup/SKILL.md) | `0.13.4` |

## 输入与交接

按租户、公司、业务线、政策及授权词序分工。仅合同支持自动批次才允许采集活动选词，否则交运营分单，续跑跳过已完成的词。单词补池核 `business.search_filters.pool` 的 `target_new`、`max_screens` 及独立的 `max_attempts`，须为范围内正整数，目标不得超过尝试上限。三项不设默认，缺失或冲突在派发前退回。

`preflight` 委派及领锁前，主 Agent 必须按[取链授权](references/authorization.md)只读核本单授权范围、后续更正及宿主能力。无可行路径不派发、不领锁、不触机，报 `needs_review`。获准后传原件引用，预检领锁前复核。核同一设备账号、中央租约和本地锁。Worker 已接管续期只核读回，否则原预检在授权内续本机锁。归属不明停用。

`collect_videos` 仅在政策、授权及双锁有效时交原词、筛选、配额、断点与[采集异常交接](references/exceptions.md)冻结路径。子线程在执行前读取，按场景核实并报异常，主 Agent 仅在需复核时查对应段及原件。写前核同片、正评论、去重、授权和幂等状态。按公司、业务线及 VID 去重，重叠槽位不重复扣尝试。逐条核对有评论的证据，零条合格不能算目标达成。补池只读重复命中须核未发起写入并计次，按授权刷新另计。仅对实际写入核提交前后原件。配额用尽不追加候选。只计本轮提交且独立读回的新增，零新增不报达标。未达目标且条件允许则原线程续查，触及边界交实际结果。误选或送达未知时立刻停采并保留证据，仅按原授权收尾。

`cleanup` 在成功、受阻或失败时均核收尾责任。将本人本轮锁、动作账、未决项及[收尾交接](references/cleanup.md)冻结路径交收尾线程，执行前由其读取。不得恢复采集、重领或重放。无领用依据不虚报归还，未决保留保护。主 Agent 核归位和双锁释放原件与独立读回。

## 合同、执行提案与独立验收

每步按原件核交件再推进。模型流中断先核原线程、最后回执、已提交 VID、首个待核槽位和剩余预算。已成功只补证，结果未知只对账，确认未执行才在原授权内续接。从首个未完成处继续，未确认的动作不得重发。只有原线程已停且合同允许才接替，沿用原身份、已耗屏数、尝试及截止。

`verify_final` 在 `cleanup` 后按索引及[独立核验交接](references/verification.md)核实三份定稿，把本版核验标准和报告规则交独立读回线程。交件变动立即作废旧结论，重验全范围。未登记或版本不符即阻断。核验不授予执行权，不增加交件。

- `FAIL` 按差异核原件，交件错误退回责任活动更正，业务失败不改成成功。
- `UNKNOWN` 只向缺证来源补证。
- `verifier_error` 查核验环境，不重跑业务。
- 只有阶段提示时保留未决，按该阶段查原件，不推断责任。任何未通过均停依赖动作。

## 工作流之间的异步交接

按既有协议交回 Brain。仅把已提交且核实的 Video 和来源引用随本单回执交宿主入 Brain，由持久队列衔接。下游须另核授权及正本，ordinary 的 committed_partial_ids 不能代替 formal 采样。主线程不另启工作流。

## 实现与状态

在工作目录写 `workflow-result.json`，用原 `task_id`、`run_id` 及 `status`、`summary`、`evidence`、`deliveries`。只有全部活动交件、业务和收尾均通过且宿主对本版返回 PASS 才报 `completed`。实测要求落库须有持久产物，真实空态按冻结合同验收。已确认失败报 `failed`，未决报 `needs_review`。

`deliveries[].activity_key` 逐字取 `activities[].key` 短名，不得用 `activity_ref`。每项只交已核实的真实输出。空 `outputs` 不进入 `deliveries`，归还等凭据另存引用。摘要 1–2000 字，列出上限、尝试、屏数、`actual_new`、停止原因及缺口。证据最多 24 条，每项仅含非空 `ref`，至多 500 字。每次故障保留脱敏现象、尝试、结果、有效办法或硬性阻碍的证据，恢复成功也要记录。交宿主后核同单读回。用户纠正或同类错误两次独立发生，交主管按 003 复盘整单，去重、回归再复用，按含失败重试的主子总费用核每次成功成本。缺费用或零成功不报降本。

无可交活动输出时的示例，实际标识和引用须来自本轮。

```jsonl
{"task_id":"T","run_id":"R","status":"needs_review","summary":"取链授权未核实，已停采，收尾核对结果见证据。","evidence":[{"ref":"cleanup.json"}],"deliveries":[]}
```

## 宿主恢复能力声明

恢复次数、授权范围和截止以本单为准。已确认成功的动作不重复执行。

<!-- agent-recovery-policy -->
```json
{"agent_recovery":{"max_additional_turns":1}}
```
