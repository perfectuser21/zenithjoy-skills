---
name: douyin-leadgen-activity-103-scoring
description: 交出按公司原政策持久化的评论评分。用于独立消费已提交评论评分或接手同一评分 Activity；不执行整个工作流。
metadata:
  version: 0.19.6
  primary_execution: agent-v1
    - codex-cli
  activity_ref: douyin_comment_scoring.scoring
  activity_version: 2.10.5
  validation: awaiting-real-run
  support_files:
    - services/phone-adb-controller/skills/douyin-leadgen-activity-103-scoring/references/maintenance-scopes.md

  decision_ref: 8331c673-1113-4a04-a5dd-54ec76a916fe
  method_role: single-activity
  instruction_dependencies: self-contained

---

# 交出按公司原政策持久化的评论评分

仅执行 `douyin_comment_scoring.scoring`，使用业务合同版本 `2.10.5`。方法版本变化不修改Activity身份或公司业务政策。本版按主理人决定 `8331c673-1113-4a04-a5dd-54ec76a916fe` 取消额外模型评分复核；新合同按本决定使用单次评分，不要求额外模型复核。本版以 Activity Agent 作为唯一评分者。若 `record_read` 或 `record_update` 不可用，报告该宿主尚未接入。离线校验不等于实机验收。

## 合同、执行提案与独立验收

读取本run冻结的完整当前Activity Contract，核对来源、Activity身份、版本与摘要；输入输出、前后条件、DoD及已选公司政策以该合同为准，不从旧specific检查列表另立标准。执行者交付的是执行提案和原始证据，不是验收结论；独立通用Checker读取同一合同并用只读工具核实事实。模型自述、工具verified摘要或退出0不能代替原件，也不能替下一Activity判通过。

预算只引用冻结Activity Contract的 `budget` 与本run原绝对截止：业务受 `run.deadline_ms` 约束，收尾受 `run.cleanup_deadline_ms` 约束，实际可用时间取适用Activity预算和相应绝对截止的更早者。换Activity、恢复或新工具调用不重置剩余时间；不得挪用收尾窗口新增业务。

`agent_recovery` 仅声明方法可选能力，不是本次重试额度。只有本run实际冻结的 `runtime.checker_repair` 明确授权、剩余额度与原截止仍有效时，才按失败原因和证据进行允许的返工；没有该设置不自行增回合。保留原Task/run、动作身份和已成功成果；未知副作用先读回，未知不重做，不能换nonce或generation重放。返工不增加本次批次、评分、录制或发送授权，不重复已成功业务动作。Checker不执行业务写入，也不授予发送权。

## 执行上下文与工具边界

读取当前 Activity 的冻结合同、方法绑定及已授予的工具。沿用 Task/run、公司/租户/line、政策版本、对象范围、动作身份和绝对截止。现场只调用本 Activity 工具清单中的能力，参数取实际 schema。需要的能力未提供时交付已取得的原件及缺口，标记 `blocked/tool_unavailable`。不调用旧脚本、整段 Activity 处理器、裸 ADB 或 SQL。未知副作用按原动作读回，不换动作重试。

## 现场执行

由当前 Agent 读取一条评论和关联的原始材料，判断该条评分，提交后读回，再决定下一条。公司快照、查询和更新工具提供事实及持久化回执，评分决定由当前 Agent 交付。

本活动只消费已提交的业务数据和冻结公司政策，不申请手机、设备预检或设备锁。

## 输入与交付

输入真实Task/run、公司/租户/line、当前冻结政策、处理数量/截止、已提交评论与关联视频原文、稳定身份、资格/采样来源证明和当前授权评分/提交/读回工具。`source_run`、评论ID清单或sources映射只有调用方明确给出才限批；不从前一个102、环境残留或本地文件名自动继承。

默认独立消费本公司的合法待评分PG队列；默认队列仍要求视频“评论已采”。不操作手机、不取手机锁，不等整轮102结束。102本批无评论不等于103公司队列为空；只按本任务的真实查询范围报告empty。任务显式限批则严格保持，不能为凑样本换历史bench。

输出逐评论ID、原来源、实际等级/理由/原文引用、政策版本、本次执行 Agent 运行身份、scored/excluded/blocked及实际模型调用、PG独立读回；本活动不创建Lead/outbox或发送。

评分前读取合同要求的视频标题和转写原文，保留各自来源；工具缺失已承诺的转写输入时如实报告缺口，不以标题冒充转写，也不因工具遗漏删除合同要求。

## 操作

1. 从冻结公司快照核政策与处理量；默认只消费公司合法待评分且其视频“评论已采”的队列。调用方提供 committed_partial_ids 时只读 1～50 条、source_run=null 及精确 ID→原 102 批次映射。用已提交的原生用户身份、同 VID 和正文原件、102 账号及双方政策匹配核准入。仅正式采样分支核 102 原 run、同源码、逐 VID 资格与采集通过及配额回执。维护任务明示时才读[历史接纳范围](references/maintenance-scopes.md)。
2. 通过 record_read 取得已确认的评论行和同一视频的标题、原转写；公司政策跟随本次 company_snapshot 的原回执。每条评分只由本 Activity Agent 做一次，按该公司冻结规则使用原文；不相关和技术失败分别处理。保留真实 grade、audience_id、matched_rule、comment_signal、video_signal、exclusion_rule 与 reason；引用须能回到原文。材料不足记 blocked。
3. 用 record_update 保存一次真实评分和 policy_evidence；通用工具按本次原件绑定输入、公司政策和执行身份。独立读回同一评论、政策、原视频、原输入和已存评分。“不相关”保留 relevance、intent_grade=null 和实际理由，不自动造已排除行。回执未知先读原分数，不再次评分或重提。已存在有效评分不为补样重算。
4. 按 scored/excluded/blocked、实际模型调用、处理来源和实际提交数交付。无合法评论须有真实查询原件。不创建 Lead 或触达订单，不等待整轮 102 完成。

任务的 `scope.source_tasks` 按评论 ID 给出已验收的 102 任务，`scope.sources` 给出同一评论的原运行 ID。用 `record_read` 的一个 JSON 参数 `{"id":"真实评论ID"}` 读取结果。row 是持久评论，related 是同一视频的已持久标题与转写。材料为空、转写缺失或上游身份不匹配时保持未决；已有评分只读回。

用 `record_update` 提交 `key`（仅 id）、`expected` 和 `changes`、`receipts`。expected 从同一 row 原样抄 harvest_batch、dedup_key、profile_url、douyin_id、comment_body、source_video、source_video_url、recipient_evidence、process_status、relevance、intent_grade、judgment_reason、judgment_config。changes 填 relevance、intent_grade、judgment_reason、judgment_config，对相关仅用 A/B/C，对不相关的 intent_grade 填 null。judgment_config 只提交 model_audit.policy_evidence，包括 audience_id、matched_rule、comment_signal、video_signal、exclusion_rule、reason。receipts.material 用本次成功读取的动作名，receipts.company 用本次公司快照动作名。独立 Checker 按原评论、原视频转写与冻结规则核引文和判断；保留更新及读回原件。

## 成功条件

本次实际评分或正式排除均有同公司政策、一次真实评分及原文依据、精确PG终态和持久化读回；无越权来源/重复消费。空批明确skipped；工具仍强制额外模型复核或不满足采样来源合同为blocked，不能标评分通过。

## 副作用

原评论/视频原文和公司政策送当前批准的单次评分服务，写PG评分、审计、合法排除与本次消费记录。保留宿主给出的执行身份、原始输入摘要、提交回执及可核实的模型信息；不外发手机截图/音频、不占手机、不建Lead/outbox、不执行发送。

## 结果与验收

业务交付的一级键为`outputs.Comment`（数组）。逐项按合同字段交真实业务值。

评分以已核实的同公司原评论为对象。Checker 从评论行的 `relevance`、`intent_grade` 及 `judgment_config` 中的 `run_id`、`score_sha256`、`model_audit` 核实际评分来源。逐项核所属 run，不把已有历史评分算成本轮新增。历史分已存在时按原合同只读恢复/排除，不再调用评分写入。comments 表没有 promoted 列；评分 Activity 不建立 Lead，也不把评分结果当成晋级或配送证明。

`evidence` 使用合同的作用域和角色分组，每个叶值只交一份本 Activity 已取得的可归档相对文件路径。引用终态宿主回执时，以 `host_receipt_dir`、斜杠、实际动作名和 `.json` 拼出路径，实际结果从原文件的 `/response/output/result` 读取。状态文字、哈希、数据库键及 JSON 指针本身不能当作文件。

## 宿主恢复能力声明

以下 `agent_recovery` 只描述可选能力，不能被解释为本次已选额度。实际是否允许返工及其次数只读本run冻结的 `runtime.checker_repair`；原授权、动作累计次数、未知不重做和绝对截止仍约束所有回合。

<!-- agent-recovery-policy -->
```json
{"agent_recovery":{"max_additional_turns":1}}
```
