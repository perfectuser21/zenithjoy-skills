---
name: douyin-leadgen-activity-103-mark-leads
description: 交出原生身份核实的线索与配送状态。用于按评分保留线索、独立资格核对并配送或接手同一标记 Activity；不执行整个工作流。
metadata:
  version: 0.19.20
  primary_execution: agent-v1
  activity_ref: douyin_comment_scoring.mark_leads
  activity_version: 3.10.9
  validation: awaiting-real-run
  decision_ref: 8331c673-1113-4a04-a5dd-54ec76a916fe
  method_role: single-activity
  instruction_dependencies: self-contained

---

# 交出原生身份核实的线索与配送状态

仅执行 `douyin_comment_scoring.mark_leads`，使用业务合同版本 `3.10.9`。方法版本变化不修改Activity身份或公司业务政策。本版按主理人决定 `8331c673-1113-4a04-a5dd-54ec76a916fe` 取消额外模型评分复核；新合同按本决定使用单次评分，不要求额外模型复核。依原评分回执核对单次评分身份与本单业务范围。

## 合同、执行提案与独立验收

按本单冻结的 Activity 合同、公司政策和交件要求执行。子 Agent 直接读回关键业务结果，把原始回执与未确认项交给主 Agent。主 Agent 据此判断后续步骤，最终交付可从业务系统独立读回的记录。

预算只引用冻结Activity Contract的 `budget` 与本run原绝对截止：业务受 `run.deadline_ms` 约束，收尾受 `run.cleanup_deadline_ms` 约束，实际可用时间取适用Activity预算和相应绝对截止的更早者。换Activity、恢复或新工具调用不重置剩余时间；不得挪用收尾窗口新增业务。

恢复时沿用原 Task、run、动作身份和已完成成果。在本单授权和原截止内处理可恢复问题。写入、控制或发送结果未知时，先读回原动作和目标状态；未确认的动作不得重发。

## 执行上下文与工具边界

按整单剩余业务时间推进。方法失败时依据现场反馈调整，仍受阻就交回可复核原件和已试方法，供主 Agent 在本轮恢复。

子 Agent 只读自己的 Activity Skill、本单冻结输入和前序真实交件，现场逐步操作，不调用自写业务脚本、业务代理或预置执行器。只用本单授权的原生工具。涉及数据时，先核冻结公司配置与政策来源，再用获授权的 PostgreSQL 客户端核实际表、列和约束。

仅在获授权的原生客户端进程内读取本轮凭据引用。命令行、终端、日志和交件都不得输出连接串、密钥或原生异常。出错仅报脱敏错误类别、操作和未决范围。无法保证时停止。不调用业务服务、业务脚本或预制代理。涉及数据库时，按冻结授权直连 PostgreSQL，用参数化查询限定租户、公司、line 和目标范围。以原生读写和提交后独立读回的原件验收，不拼造旧协议回执。

只保存授权范围内的实际来源标识、表和字段、条件与非敏感绑定值、Task/run、时间及真实查询结果。写入须另有授权，用事务和原子条件防并发，核原行版本或唯一键、受影响行数、返回主键与提交结果。提交后另起查询独立读回同一行。冲突或结果未知时查原动作，禁止重写。缺实际证据或合同要求的签名时交未决，不代签。

按冻结任务身份、公司/租户、对象范围和截止执行，保存本轮原始业务响应。未知的副作用先读回原动作。缺少所需能力时交已有证据、具体缺口和 `blocked/tool_unavailable`。

## 现场执行

由当前 Agent 从已经评分的一条原评论决定是否保留和配送。关联、保存、配送及读回均按本条实际回执推进；通过飞书官方 API 只提交经本 Activity 核实的一张单。

本活动只消费已提交的业务数据和冻结公司政策，不申请手机、设备预检或设备锁。

从冻结输入取得当前 Task、run、公司和评论范围。使用本公司授权数据库及飞书官方 API，保存每次真实响应及相对路径。

按同公司、原采集 Task/run、批次和评论 ID，从 `recipient_evidence` 和评分交件独立核对四份原件及摘要（评论面板、原生主页、重开同一主页、返回同一 VID 同一评论）。核点击前的行位置、头像边界、实际点击坐标和动作回执，核正文、昵称、完整抖音号与分享名片复制的完整 HTTPS 链接。链接须与持久原值一致。沿同次采集归档核实各步同一设备和原生时间。重开动作回执本身须同时载明执行时间、完整 HTTPS 链接、设备标识和成功结果。逐项核对实际打开的链接及其后新加载的主页。只有操作前记录或仅把原页面切回前台不成立。

仅可回查同次授权原件。缺时间、设备、完整链接或执行回执，禁止用文件时间、截图或事后描述补证。历史缺证列明缺项，冲突保留双方引用。该条资格为 `unknown`，保留原评分，不晋级、不建配送意图、不配送。合同允许时继续其余独立记录。

## 输入与交付

输入本公司已评分、待分拣的精确评论与原来源、原评分run/冻结政策/评分结果与原文依据、原生身份与视频资格证明、线索、outbox 与飞书授权、处理量和截止。可独立消费已有评分，不要求必须由同一个103 run刚刚评分；当前native Workflow宿主仍只授予本轮scoring→mark交接ID，不能据此自行扩大到历史全队列。实际范围取本次合法工具与授权，每行原评分身份须可回验。

输出comment→lead关联、created/repeats、等级和证据，`RecipientQualification`的passed/excluded/unknown、公司版本/原生主页摘要/理由，以及outbox动作身份、payload/fields摘要、真实feishu_record_id和confirmed/held/unknown。PG创建不等于外部配送确认。

## 操作

用 `SELECT` 读取 `comment` 存储中的原评分及稳定身份。子 Agent 依据原评分、身份原件和冻结政策判断资格。对照原评论的评论 ID、来源视频、公司及原评分回执确定本轮可处理行。

沿用原评分，旧行不得重评或改级。不相关的原行按原值条件更新为已分拣，交 `not_applicable`。不相关和资格排除均不建线索或配送意图。相关且资格通过的 A、B、C 级，在同一事务内按业务线和完整抖音号新建或复用线索，按业务线和评论 ID 唯一关联 `zenithjoy.leadgen_bridge_outbox`。同一评论恢复时不重复计数。事务失败整体回滚，提交后独立核对原评论、线索、配送行主键、来源、资格和 `payload_sha256`。

**核对原表与冻结字段**

先核本单授权。恢复单从 `scope.prior_scoring_task_id` 核原任务和同一评论的持久评分，通过 Brain `GET /api/brain/strategic-decisions?limit=50` 在成功响应的 `data` 中按完整 `scope.delivery_decision_id` 唯一匹配。核主理人、决定原文、有效状态、公司、评论、原表、次数与既往消耗。编号本身不授权。未授权或无法核实的配送不写外部原表，交 `held` 和缺口。配送授权不含发送私信。

按冻结 `delivery` 核飞书原表、列名和类型。未展开映射时仅查同业务线已确认配送行，按 `payload.qualification` 内的 `tenant_id`、`company_id` 限定同租户同公司，核版本、政策、字段摘要和记录 ID。用飞书官方 API 独立读回原表同一记录核对映射。历史行不提供本单收件人值或授权。无法确定时不猜列、不换表。

- 从该行 `payload` 取昵称填“抖音获客-线索表”和“抖音昵称”。抖音号、主页链接、原始评论、评论作品视频链接依次取 `target_douyin_id`、`profile_url`、`comment_body`、`source_video_url`。
- 状态填“待触达”，发送状态填“未发送”，搜索账号填“池转入(自动判定)”。合规核验状态严格填 `[103 bridge:<outbox_id>:<payload_sha256>]`，两处占位分别替换为该行 `id` 和完整载荷摘要。
- 业务线、关键词层级、搜索意图、目标人群取冻结路由。IP属地、留言时间、采集时间、来源视频取原采集值，采集时间按原列类型转换，来源视频取前 80 字。AI判断理由沿用原等级和原理由。只写本单批准的原字段。

**配送与读回**

订单锁 `outreach-order:<line_key>` 与手机设备锁独立。由 Agent 在授权宿主现场使用原生文件操作，禁调预写业务工具。在 `~/.config/zenithjoy/outreach-order-locks` 仅以已核实的字母数字、下划线或连字符组成的业务线名定位锁。拒绝符号链接。对 `<line_key>.guard`（0600）取得非阻塞排他 `flock`，原子新建 `<line_key>.lock` 目录（0700）和独占的 `owner.json`（0600）。写入 version 为 1、line、host、当前持锁进程 pid 和本次随机 UUID token，刷盘并复核。锁忙、目录已有或归属不明即停，不按时间抢占或删除旧锁。

持锁后保持同一文件描述符贯穿查重、提交和核销。飞书原表按每页 100 条含自动字段查全表，依 `has_more` 和 `page_token` 翻页至末页，最多 30 页。分页不全、游标异常或超界交 `unknown`。先查唯一标记，再按完整抖音号、昵称排查重复。昵称相同单独不能认定同人。标记重复或身份有疑不写，已发或受保护原单不改，核实同人和保护状态才交 `protected`，不算新增。

仅在确认无原单、无重复、无在途尝试时，按原行主键、业务线、原运行和载荷摘要核对原字段及状态，原子地将 `pending` 且 `attempted_at` 为空的唯一行改为 `attempted`，同时保存 `attempted_at`、完整 `fields` 及 `fields_sha256`。载荷和字段摘要均按对象键递归排序、保留数组顺序的紧凑 JSON 计算 SHA-256。仅本次成功占有一行且提交后独立读回一致，才按持久字段提交一次 POST。

保留原请求标识、响应和审计记录。已有标记、已尝试或结果未知时只查原动作和原单，查不到也不重发。持锁按上述分页重查原表标记，再按记录 ID 独立 GET，唯一标记、完整抖音号和持久字段逐项吻合才确认。按原值条件写回原配送行的状态和真实 `feishu_record_id` 并复读。仅在 `confirmed` 或已核实的 `protected` 后推进该条相关评论为已分拣。缺证保留待分拣并交未决。

所有退出路径均在仍持有 guard 时复核目录仅含本人原始 `owner.json` 且全部字段一致，才删除本人文件和空目录。异常或 owner 变化保留现场报告释放未决。最后关闭 guard 描述符释放内核锁，保留 guard 文件，不重发。

交给主 Agent 的四类结果按评论 ID 关联。保留合同必需字段、线索和原订单 ID、资格与配送状态、已有的 `payload_sha256` 和 `fields_sha256`，附同次原件引用。交件不内嵌完整评分审计、原表分页或配送载荷。原件和独立读回仍须完整保留，未确认的配送如实标记。

## 成功条件

本次消费范围、原评分/政策版本与原生身份核对、PG事务及外部状态均可独立读回。明确区分created/repeated/recipient-excluded/held/unknown。真正空输入记skipped；外部unknown保留原动作，不能以PG已有Lead宣称配送成功。

## 副作用

不调用额外评分或受众资格模型；核验已保存评分与原生身份，写 PG Lead、评论关联及 outbox，通过本单声明的幂等外部交付操作写该公司的飞书记录。逐项保留实际动作身份和确认状态；不向用户发消息、不执行104、不写无授权外部系统。

## 结果与验收

业务交付的一级键为`outputs.Comment`（数组）、`outputs.Lead`（数组）、`outputs.RecipientQualification`（数组）、`outputs.OutreachBridgeIntent`（数组）。逐项按合同字段交真实业务值。

先核同一评论原评分的 `judgment_config.run_id`、`score_sha256`、`model_audit` 与原 `relevance`、`intent_grade`。晋级须从匹配原 comment_id 的 outbox 行读出 `lead_id`，对照同 ID 的 Lead，并核该原评论 `process_status`。未提交、排除、有关联、已晋级及已配送须各按实际回执区分。comments 没有 promoted 列，Lead 没有 intent_grade 列。等级从关联的原评论及原审批/订单证据核，Lead 以真实 ID、状态、send_status、script_version 与实际时间核。沿用原评分，仅对可核的持久结果交接。

`evidence` 使用合同的作用域和角色分组，每个叶值只交一份本 Activity 已取得的可归档相对文件路径。状态文字、哈希、数据库键及 JSON 指针本身不能当作文件。

## 宿主恢复能力声明

恢复次数、授权范围和截止以本单为准。已确认成功的动作不重复执行。

<!-- agent-recovery-policy -->
```json
{"agent_recovery":{"max_additional_turns":1}}
```
