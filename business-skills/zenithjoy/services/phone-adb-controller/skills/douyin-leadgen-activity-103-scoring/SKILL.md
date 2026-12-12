---
name: douyin-leadgen-activity-103-scoring
description: 交出按公司原政策持久化的评论评分。用于独立消费已提交评论评分或接手同一评分 Activity；不执行整个工作流。
metadata:
  version: 0.19.15
  primary_execution: agent-v1
  activity_ref: douyin_comment_scoring.scoring
  activity_version: 2.10.7
  validation: awaiting-real-run
  decision_ref: 8331c673-1113-4a04-a5dd-54ec76a916fe
  method_role: single-activity
  instruction_dependencies: self-contained

---

# 交出按公司原政策持久化的评论评分

仅执行 `douyin_comment_scoring.scoring`，使用业务合同版本 `2.10.7`。方法版本变化不修改Activity身份或公司业务政策。本版按主理人决定 `8331c673-1113-4a04-a5dd-54ec76a916fe` 取消额外模型评分复核；新合同按本决定使用单次评分，不要求额外模型复核。本版以 Activity Agent 作为唯一评分者。离线校验不等于实机验收。

## 合同、执行提案与独立验收

按本单冻结的 Activity 合同、公司政策和交件要求执行。子 Agent 直接读回关键业务结果，把原始回执与未确认项交给主 Agent。主 Agent 据此判断后续步骤，最终交付可从业务系统独立读回的记录。

预算只引用冻结Activity Contract的 `budget` 与本run原绝对截止：业务受 `run.deadline_ms` 约束，收尾受 `run.cleanup_deadline_ms` 约束，实际可用时间取适用Activity预算和相应绝对截止的更早者。换Activity、恢复或新工具调用不重置剩余时间；不得挪用收尾窗口新增业务。

恢复时沿用原 Task、run、动作身份和已完成成果。在本单授权和原截止内处理可恢复问题。写入、控制或发送结果未知时，先读回原动作和目标状态；未确认的动作不得重发。

## 执行上下文与工具边界

按冻结任务身份、公司/租户、对象范围和截止执行，保存本轮原始业务响应。未知的副作用先读回原动作。缺少所需能力时交已有证据、具体缺口和 `blocked/tool_unavailable`。

## 现场执行

由当前 Agent 读取一条评论和关联的原始材料，判断该条评分，提交后读回，再决定下一条。公司快照、查询和更新工具提供事实及持久化回执，评分决定由当前 Agent 交付。

本活动只消费已提交的业务数据和冻结公司政策，不申请手机、设备预检或设备锁。

从冻结输入取得当前 Task、run、公司和样本范围。使用合同 `scoring` 的记录资源及公司快照，保存每次实际读取或条件更新的原始回执。

## 输入与交付

输入真实Task/run、公司/租户/line、当前冻结政策、处理数量/截止、已提交评论与关联视频原文、稳定身份、资格/采样来源证明和当前授权评分/提交/读回工具。`source_run`、评论ID清单或sources映射只有调用方明确给出才限批；不从前一个102、环境残留或本地文件名自动继承。

默认独立消费本公司的合法待评分PG队列；默认队列仍要求视频“评论已采”。不操作手机、不取手机锁，不等整轮102结束。102本批无评论不等于103公司队列为空；只按本任务的真实查询范围报告empty。任务显式限批则严格保持，不能为凑样本换历史bench。

输出逐评论ID、原来源、实际等级/理由/原文引用、政策版本、本次执行 Agent 运行身份、scored/excluded/blocked及实际模型调用、PG独立读回；本活动不创建Lead/outbox或发送。

评分前读取合同要求的视频标题和转写原文，保留各自来源；工具缺失已承诺的转写输入时如实报告缺口，不以标题冒充转写，也不因工具遗漏删除合同要求。

## 操作

用 `record_read` 读取同一 `id` 的原评论和关联视频原文，保存 `material` 原始回执。用 `company_snapshot` 取得本单公司的冻结政策及 `company` 原始回执。核对评论、原作者、视频和来源运行的同一性，按原文逐条给出一次评分。

**精确评论的独立核验**

仅对 `committed_partial_ids` 内已提交的评论，若原生证据为 `observed`，先查本单指定的来源 Task、run 和 collection 交件。不改写采集记录。按授权引用读取四份原件，逐份计算 SHA-256，与交件和 PG 读回比对。仅有摘要不够。

1. 将原评论、视频链接、标题、转写及 matched 资格绑定到同一 VID。核对采集批次、账号、公司、租户、line、政策版本和评分规则。确认原文及其摘要一致。
2. 读 panel 中的原评论行和头像位置，核对从该行进入 profile 的现场证据。由分享名片获取的链接须与持久化链接一致，reopened 中的稳定抖音号须与主页和原行身份相符。核对 returned 回到同一视频的同一条评论。控件树信息不足时读取同次截图，不能用昵称相同代替身份核实。
3. 逐项记录来源、原件引用、实测摘要、比对事实与结论，保存到本轮工作区，作为独立核验回执交主 Agent。仅在全部成立时记录本次配对核验通过，再执行一次评分。任何一项缺失或冲突、来源未知、或冻结合同要求的持久化凭证缺失，均不得评分，交明确缺口。不得把未核验评论判为不相关。

**提交与读回**

用 `record_update` 对同一个 `id` 条件更新。`expected` 从实际原行取合同声明的原值，`changes` 只交 `relevance`、`intent_grade`、`judgment_reason`、`judgment_config`。把 `audience_id`、`matched_rule`、`comment_signal`、`video_signal`、`exclusion_rule` 和 `reason` 交到 `judgment_config.model_audit.policy_evidence`，连同合同要求的 `material` 与 `company` 实际回执。身份、时戳、摘要依合同附加。更新后再次 `record_read`，读回原行、公司、政策和本次评分归属。遇比较条件失败或请求结果未知，先按原 ID 查实际状态。

评分由当前 Agent 依据本单冻结材料作出。提交前核对证据来源：

- A/B/C 都须从本单 `policy.references.audiences` 选择实际匹配的人群。`audience_id` 取该项的 `id`，`matched_rule` 引同一项 `business_fields` 的逐字片段，`exclusion_rule` 填 JSON `null`。缺实际匹配证据时保留未决，不猜人群。
- `comment_signal` 引 `comment_body` 的逐字片段。`video_signal` 如填写，只引 `video_title` 的逐字片段，A 必填，B/C 可以用 JSON `null`。两项引文各最多 100 字，转写仅为判断上下文。`reason` 用自己的话说明判由，不复制整条评论。
- 判为「不相关」时，用冻结的 `unrelated_criterion` 或实际适用的 `exclusion_signals` 逐字支持 `exclusion_rule`，并给评论原文。没有对应人群时，`audience_id`、`matched_rule` 同填 JSON `null`；若引用特定人群，ID 和规则须来自同一冻结项，排除项须来自该人群或全局准则。证据不足时保留未决。

按 Task 冻结的精确评论 ID 和 102 来源运行处理。核该评论已提交且原生作者、同 VID、正文、账号及资格／公司政策与本轮一致。从冻结政策、实际读回的评论正文和同视频上下文选择一次等级与事实依据，未知身份或不相关按适用规则处理。已有本轮本人评分只核原行及回执，不再评分。公司政策、题意证据和排除理由分别保留。

## 成功条件

本次实际评分或正式排除均有同公司政策、一次真实评分及原文依据、精确PG终态和持久化读回；无越权来源/重复消费。空批明确skipped；工具仍强制额外模型复核或不满足采样来源合同为blocked，不能标评分通过。

## 副作用

原评论/视频原文和公司政策送当前批准的单次评分服务，写PG评分、审计、合法排除与本次消费记录。保留宿主给出的执行身份、原始输入摘要、提交回执及可核实的模型信息；不外发手机截图/音频、不占手机、不建Lead/outbox、不执行发送。

## 结果与验收

业务交付的一级键为`outputs.Comment`（数组）。逐项按合同字段交真实业务值。

评分以已核实的同公司原评论为对象。主 Agent 从评论行的 `relevance`、`intent_grade` 及 `judgment_config` 中的 `run_id`、`score_sha256`、`model_audit` 核实际评分来源。逐项核所属 run，不把已有历史评分算成本轮新增。历史分已存在时按原合同只读恢复/排除，不再调用评分写入。comments 表没有 promoted 列；评分 Activity 不建立 Lead，也不把评分结果当成晋级或配送证明。

`evidence` 使用合同的作用域和角色分组，每个叶值只交一份本 Activity 已取得的可归档相对文件路径。状态文字、哈希、数据库键及 JSON 指针本身不能当作文件。

## 宿主恢复能力声明

恢复次数、授权范围和截止以本单为准。已确认成功的动作不重复执行。

<!-- agent-recovery-policy -->
```json
{"agent_recovery":{"max_additional_turns":1}}
```
