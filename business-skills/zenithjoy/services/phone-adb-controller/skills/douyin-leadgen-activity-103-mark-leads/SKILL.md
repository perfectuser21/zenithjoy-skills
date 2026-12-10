---
name: douyin-leadgen-activity-103-mark-leads
description: 交出原生身份核实的线索与配送状态。用于按评分保留线索、独立资格核对并配送或接手同一标记 Activity；不执行整个工作流。
metadata:
  version: 0.19.9
  primary_execution: agent-v1
  activity_ref: douyin_comment_scoring.mark_leads
  activity_version: 3.10.6
  validation: awaiting-real-run
  support_files:
    - services/phone-adb-controller/skills/douyin-leadgen-activity-103-mark-leads/references/maintenance-scopes.md

  decision_ref: 8331c673-1113-4a04-a5dd-54ec76a916fe
  method_role: single-activity
  instruction_dependencies: self-contained

---

# 交出原生身份核实的线索与配送状态

仅执行 `douyin_comment_scoring.mark_leads`，使用业务合同版本 `3.10.6`。方法版本变化不修改Activity身份或公司业务政策。本版按主理人决定 `8331c673-1113-4a04-a5dd-54ec76a916fe` 取消额外模型评分复核；新合同按本决定使用单次评分，不要求额外模型复核。若现有宿主仍硬性要求旧双审，报告实现尚未适配，不伪造字段绕过。离线校验不等于实机验收。

## 合同、执行提案与独立验收

按本单冻结的 Activity 合同、公司政策和交件要求执行。子 Agent 直接读回关键业务结果，把原始回执与未确认项交给主 Agent。主 Agent 据此判断后续步骤，最终交付可从业务系统独立读回的记录。

预算只引用冻结Activity Contract的 `budget` 与本run原绝对截止：业务受 `run.deadline_ms` 约束，收尾受 `run.cleanup_deadline_ms` 约束，实际可用时间取适用Activity预算和相应绝对截止的更早者。换Activity、恢复或新工具调用不重置剩余时间；不得挪用收尾窗口新增业务。

恢复时沿用原 Task、run、动作身份和已完成成果。在本单授权和原截止内处理可恢复问题。写入、控制或发送结果未知时，先读回原动作和目标状态；未确认的动作不得重发。

## 执行上下文与工具边界

读取当前 Activity 的冻结合同、方法绑定及已授予的工具。沿用 Task/run、公司/租户/line、政策版本、对象范围、动作身份和绝对截止。已注册旧版使用本 Activity 对应的工具清单。原生任务使用本次真实的业务接口，以操作段中的实际调用契约为准。需要的能力未提供时交付已取得的原件及缺口，标记 `blocked/tool_unavailable`。不调用旧脚本、整段 Activity 处理器、裸 ADB 或 SQL。未知副作用按原动作读回，不换动作重试。

## 现场执行

由当前 Agent 从已经评分的一条原评论决定是否保留和配送。关联、保存、配送及读回均按本条实际回执推进；配送工具只提交经本 Activity 核实的一张单。

本活动只消费已提交的业务数据和冻结公司政策，不申请手机、设备预检或设备锁。

正式原生运行使用当前 Task/run 冻结的业务事实与业务服务，保存其原始响应和相对路径。遇到旧版才使用下述注册接口名及宿主回执目录；缺少正式原生业务接口或独立读回时，交现有证据与精确缺口。

## 输入与交付

输入本公司已评分、待分拣的精确评论与原来源、原评分run/冻结政策/评分结果与原文依据、原生身份与视频资格证明、授权线索/outbox/桥接工具、处理量和截止。后端接口可独立消费已有评分，不要求必须由同一个103 run刚刚评分；当前native Workflow宿主仍只授予本轮scoring→mark交接ID，不能据此自行扩大到历史全队列。实际范围取本次合法工具与授权，每行原评分身份须可回验。

输出comment→lead关联、created/repeats、等级和证据，`RecipientQualification`的passed/excluded/unknown、公司版本/原生主页摘要/理由，以及outbox动作身份、payload/fields摘要、真实feishu_record_id和confirmed/held/unknown。PG创建不等于外部配送确认。

## 操作

从本单的业务服务取得有原评分证明和稳定身份的原评论，子 Agent 依据原评分和冻结政策判断资格。合法写入通过现有线索及配送事务，分别读回真实 Lead、持久 outbox 或外部单，不把内部入库当配送确认。按下列资格与交接条件判断；以下具体接口名和 JSON 仅适用于旧注册执行。

同一评论的评分、原生身份和准入条件核对后，通过本轮 `POST /business` 调用 `mark_leads {}`，保留实际标记回执；再用 `bridge_outreach {}` 获取同一来源的原单配送结果。排除项的 `not_applicable` 是零配送终态；配送已确认或已保护须据真实回执及独立原单读回，未知仍按原状态交接。

1. 只读同公司已完成唯一评分、原文证据齐全且状态可分拣的原评论。原状态已排除的行即便有历史 A 分也不入线索。保持同一轮评分输入的普通队列、正式采样或精确 committed_partial_ids 作用域和 ID→批次映射；维护任务才可用[历史接纳范围](references/maintenance-scopes.md)。
2. 对照原视频、原评论、稳定原生抖音号、主页/返回评论证据、原评分所属公司政策及资格依据，取得 passed/excluded/unknown。按冻结公司政策复用评分决定保留或排除，不由新模型再评、升降等级或猜身份。unknown 不向下游放行。
3. 用 `record_read` 读取 `{"store":"comment","id":"本轮评论ID"}`。核同一已验收来源、当前运行的评分与未分拣状态。无关评论只提交 `record_update` 的 comment 存储，将本次处理收尾；资格不明确则保留待确认。
4. 对独立确认合格、相关的同一行，用 `record_insert` 的 lead 存储登记线索。参数为 store=lead、nickname、douyin_id、profile_url、comment_body、source_video、ai_judgment_reason。使用实际返回的 Lead ID；复用既有行须核同公司的完整抖音号，昵称相撞或未知身份就停止。
5. 用 `record_insert` 的 outbox 存储准备本评论唯一配送单。参数为 store=outbox、lead_id、payload；payload 放本次真实 target_douyin_id、nickname、profile_url、comment_body、source_video、source_video_url 及可见的地区/时间。工具由原评论核正文、主页、ID 和原视频，由原线索核抖音号，并写入公司、任务与原单范围。
6. 由本 Activity 根据第 2 步的原评分、公司政策和身份原件决定每行配送资格，保留理由和引用。excluded 或 unknown 停在本活动，只读回已有记录。只有明确 passed 才选本次评论对应的 outbox。核对第 5 步持久回执中 row.comment_id、row.id、row.payload_sha256、row.payload 和 qualification_status；缺原件或与原评论不一致就停。不要用最新一行或其他 run 替代。
   用 `outbox_fields` 读当前获授权的外部列名称和类型。按本行持久 payload 逐项填 fields：抖音获客-线索表、抖音昵称填 nickname，抖音号填 target_douyin_id，主页链接填 profile_url，原始评论填 comment_body，评论作品视频链接填 source_video_url。新单状态填「待触达」，发送状态填「未发送」，搜索账号填「池转入(自动判定)」。其他获准列仅在本行原件有值且符合列类型时填写，例如 IP属地取原评论的真实地区。缺任一必填列、确证值或字段来源时保留受阻。
   将一个 JSON 对象序列化为 `outbox_deliver` 唯一参数。对象含 `key: {comment_id}`、`outbox_id`（row.id）、`payload_sha256`（row.payload_sha256）、`qualification_status: "passed"` 和完整的 `fields`。宿主核对字段与原件并追加持久唯一标记，Agent 不填写「合规核验状态」。确认外部原单后才把评论收尾。protected 原样报告既有记录；unknown 保持已尝试状态，按原对象和原字段只读回，不能换单或再次外发。该活动不操作手机或发私信。
7. 收尾用 `record_update`。无关评论用 store=comment；相关评论用 store=finalize。key 只填 id，changes 是空对象。expected 逐字填原读回的 harvest_batch、dedup_key、douyin_id、profile_url、comment_body、source_video_url、recipient_evidence、relevance、judgment_config、process_status。保留评论、线索、配送意图、外部读回和最终更新的原回执。只有已确认且独立验收的外部原单才交给 104。

## 成功条件

本次消费范围、原评分/政策版本与原生身份核对、PG事务及外部状态均可独立读回。明确区分created/repeated/recipient-excluded/held/unknown。真正空输入记skipped；外部unknown保留原动作，不能以PG已有Lead宣称配送成功。

## 副作用

不调用额外评分或受众资格模型；核验已保存评分与原生身份，事务写PG Lead、评论关联、重复计数及outbox，并由已授权的原桥接写该公司飞书记录。逐项保留实际动作身份和确认状态；不向用户发消息、不执行104、不写无授权外部系统。

## 结果与验收

业务交付的一级键为`outputs.Comment`（数组）、`outputs.Lead`（数组）、`outputs.RecipientQualification`（数组）、`outputs.OutreachBridgeIntent`（数组）。逐项按合同字段交真实业务值。

先核同一评论原评分的 `judgment_config.run_id`、`score_sha256`、`model_audit` 与原 `relevance`、`intent_grade`。晋级须从匹配原 comment_id 的 outbox 行读出 `lead_id`，对照同 ID 的 Lead，并核该原评论 `process_status`。未提交、排除、有关联、已晋级及已配送须各按实际回执区分。comments 没有 promoted 列，Lead 没有 intent_grade 列。等级从关联的原评论及原审批/订单证据核，Lead 以真实 ID、状态、send_status、script_version 与实际时间核。沿用原评分，仅对可核的持久结果交接。

`evidence` 使用合同的作用域和角色分组，每个叶值只交一份本 Activity 已取得的可归档相对文件路径。仅引用已经注册旧版的终态宿主回执时，以 `host_receipt_dir`、斜杠、实际动作名和 `.json` 拼出路径，实际结果从原文件的 `/response/output/result` 读取。状态文字、哈希、数据库键及 JSON 指针本身不能当作文件。

## 宿主恢复能力声明

恢复次数、授权范围和截止以本单为准。已确认成功的动作不重复执行。

<!-- agent-recovery-policy -->
```json
{"agent_recovery":{"max_additional_turns":1}}
```
