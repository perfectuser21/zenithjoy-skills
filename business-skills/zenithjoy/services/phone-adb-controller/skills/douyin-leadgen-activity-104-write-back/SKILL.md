---
name: douyin-leadgen-activity-104-write-back
description: 交出原订单状态的独立读回。用于写回真实发送结果或接手已发未回写 Activity；不执行整个工作流。
metadata:
  primary_execution: agent-v1
  version: 1.5.3
  activity_ref: douyin_lead_outreach.write_back
  activity_version: 4.2.1
  validation: awaiting-real-run
  support_files: []
  method_role: single-activity
  instruction_dependencies: self-contained
---

# 交出原订单状态的独立读回

**本活动怎么执行和接续**

以同一订单和已核发送证据查原写入。已生效只补交件，未知只查账，永不退回发送步骤。

先核合同、范围和上次动作。已生效只补交件，结果未知只对账。确认未执行且原权限、预算仍有效，优先复用下文允许且已冻结的适用脚本。无脚本或现场变化时，原线程按本方法用获准工具从断点接管。核实业务结果，在既有证据中保留失效条件、有效操作及未决项，供后续查重和复测。本轮不改冻结版本。

仅执行 `douyin_lead_outreach.write_back`，业务合同版本 `4.2.1`。本方法自包含，普通任务不以旧Skill、Workflow母说明或Commander会话作为操作前置。

## 合同、执行提案与独立验收

按本单冻结的 Activity 合同、公司政策和交件要求执行。子 Agent 直接读回关键业务结果，把原始回执与未确认项交给主 Agent。主 Agent 据此判断后续步骤，最终交付可从业务系统独立读回的记录。

预算只引用冻结Activity Contract的 `budget` 与本run原绝对截止：业务受 `run.deadline_ms` 约束，收尾受 `run.cleanup_deadline_ms` 约束，实际可用时间取适用Activity预算和相应绝对截止的更早者。换Activity、恢复或新工具调用不重置剩余时间；不得挪用收尾窗口新增业务。

恢复时沿用原 Task、run、动作身份和已完成成果。在本单授权和原截止内处理可恢复问题。写入、控制或发送结果未知时，先读回原动作和目标状态；未确认的动作不得重发。

## 执行上下文与工具边界

<!-- shared-capabilities -->
```json
{"shared_capabilities":["records.dedup"]}
```

子 Agent 按冻结声明和本单授权选受信宿主的稳定版只读脚本。先核能力 ID、冻结版本与实载摘要，一致才调用。旧执行器禁用，历史脚本和 reuse-map 只供溯源。仅处理本租户、本公司、本轮已授权的最少脱敏数据，不传凭据、原始身份或跨单缓存。本批稳定键用 `records.dedup`（`{"keys":["甲","乙"],"known":["甲"]}`）按从零起的下标筛重，不能替代正本查验。

在工作目录用 `node "$CECELIA_CAPABILITY_CLI" run <id> <相对输入.json>` 批查。留参数、版本、停止原因和原回执，按输入逐项对照输出与原件。同版同参同原件复用已核结果。缺入口、版本不符、漏项或报错时弃用可疑输出，Agent 按下文原生方法接管，无法核实就交缺口。

仅获准修复时用 `node "$CECELIA_CAPABILITY_CLI" show <id>` 查只读转换，以 `node "$CECELIA_CAPABILITY_CLI" propose <id> <相对候选.py> <相对输入.json>` 交独立验收。`pending:true` 只在隔离环境用 run 复测原失败和正常样例，不直接运行候选。独立核实输出且另有接纳授权才用 `node "$CECELIA_CAPABILITY_CLI" accept <id> <候选版本sha256> <相对输入.json>` 并读回版本。不替换本轮冻结版，禁止重放业务动作。

子 Agent 只读自己的 Activity Skill、本单冻结输入和前序真实交件。按字段取证，保留完整原件，只回显关键值、差异和引用，缺证定向补读。不调用自写业务脚本、业务代理或预置执行器。只用本单授权的原生工具和上述受信只读能力。涉及数据时，先核冻结公司配置与政策来源，再用获授权的 PostgreSQL 客户端核实际表、列和约束。

仅在获授权的原生客户端进程内读取本轮凭据引用。命令行、终端、日志和交件都不得输出连接串、密钥或原生异常。出错仅报脱敏错误类别、操作和未决范围。无法保证时停止。不调用业务服务、业务脚本或预制代理。涉及数据库时，按冻结授权直连 PostgreSQL，用参数化查询限定租户、公司、line 和目标范围。以原生读写和提交后独立读回的原件验收，不拼造旧协议回执。

只保存授权范围内的实际来源标识、表和字段、条件与非敏感绑定值、Task/run、时间及真实查询结果。写入须另有授权，用事务和原子条件防并发，核原行版本或唯一键、受影响行数、返回主键与提交结果。提交后另起查询独立读回同一行。冲突或结果未知时查原动作，禁止重写。缺实际证据或合同要求的签名时交未决，不代签。

按冻结任务身份、公司/租户、对象范围和截止执行，保存本轮原始业务响应。未知的副作用先读回原动作。缺少所需能力时交已有证据、具体缺口和 `blocked/tool_unavailable`。

## 现场执行

模拟只在隔离样本上核验本步决策与回执，禁连真机、真实业务库及工作台，禁止认领、占额、实发或写回真实记录。以下现场操作仅限另有明确授权的真实任务。

由写回子 Agent 沿本轮已确认的实际业务回执和原订单，完成写回和独立读回。

按冻结的 tenant_id、company_id 唯一读取 enabled 的 tenant_company_profiles.runtime_config.workspace.platform。仅认 notion 或 feishu。仅未配置平台且同租户公司有明确旧飞书绑定时沿用飞书。Notion 核 customer_workspaces 同租户、公司、平台、父页 workspace.parent_id 和 structure_ready，核父页下 workspace.data_sources.leads、workspace.data_sources.outreach 数据源 UUID。配置冲突或身份不明停止业务操作，不跨平台补缺。

订单和发送事实以 PG 为准。按同公司、业务线核 leadgen_bridge_outbox.id、lead_id、comment_id 与 payload.qualification 的 tenant_id、company_id。Notion 线索记录标识为 lead_id，触达记录标识和订单标识均为 outbox.id。仅在合同允许时，Notion 的 lead_record_id 和 record_id 取 PG outbox.id。旧 exact 若只接收飞书原单则停止，不伪造 ID。投影不能证明授权或未发送。只读任务不得执行本步。

## 输入与交付

- 输入 `Lead`：`douyin_id`、`profile_url`、`intent_grade`、`repeat_hits`、`status`。
- 输入 `Account`：`profile`、`sender_id`、`dm_paused`、`daily_cap`。
- 输入 `Device`：`serial`、`lock_holder`。
- 输入 `OutreachOrder`：`lead_record_id`、`result`。
- 更新 `OutreachOrder`：`lead_record_id`、`douyin_id`、`sender_id`、`script_id`、`message`、`result`。
- 输出 `Lead`：`status`、`send_status`、`script_version`、飞书路径的 `feishu_record_id`、`reached_at`。`sender_id/script_id` 保留为原OutreachOrder事实，不伪造PG Lead同名列；`script_version` 对应本次原单批准话术版本。

公司、task/run、截止、源码及执行权从本次已授权任务上下文读取；正式宿主同时核对原冻结绑定。缺字段保持缺失并报告，不从示例或其他租户补。

**回写失败先查再补一次。** 分别核同一原单和关联线索的版本、回执及在途请求。只有确认原写入未生效、动作已结束、原版本和写入授权仍有效时，才能在剩余时间内等待 3 秒并复核后补缺失侧一次。再失败或结果不明，保留同一动作和缺口，交下一次获准核查。不得回队重新发送。只记录已核实的发出事实，已发不等于送达、已读或已回复。

## 操作

**原生执行**

原单若由业务库认领，用原尝试回执关联本人准备行、PG 原单和正文摘要。仅发件气泡已核实且无失败提示时才写成功。飞书路径在原行回填实际发件号、批准话术及版本、真实触达时间、已发送和已触达。无送达证据时“成功触达”填“待确认”，不覆盖已确认的结果。业务库按本人准备版本、动作、线索和原单条件更新 send_status、status、script_version 和 reached_at，须恰好一行。分别重新读取比对同一时间、版本与结果。一侧成功另一侧失败时保留成功侧回执及尝试登记，只补缺失侧，禁止再发。

从本次冻结输入与发送 Activity 的真实交件核原 Task/run、公司、租户、同一 PG 原单和 PG 关联 Lead。本 Activity 只使用本轮已授权、来源可核实的所选平台官方 API、PostgreSQL 客户端和本次原始证据，独立读同一尝试的持久占位、命令回执和发送前后原件。仅当原订单、原动作、实际账号、目标、准确正文摘要与发后结果一致时，按当前状态及记录版本条件写回；动作未决时保留原单保护，继续只读并报告 `unknown`。ADB 成功退出、子 Agent 自报或前一轮历史结果都不能作为写回依据。

以同一尝试的发送前后原件核对新增的本人发件气泡和批准正文。仅确认已发时按原合同写入真实触达时间，保留原身份、话术版本、结果和原动作证据引用。`restricted` 或 `rate_limited` 只按合同记录实际限制，不写成功或触达时间。独立读回 PG 原单、关联 Lead 和发送事实。飞书另核原飞书订单。Notion 在 PG 确认后按上述标识精确查询两个数据源，仅向唯一匹配且核实归属的原页条件同步已核实字段，读回页面 ID、标识和结果。缺页、多匹配或不可核验时报告投影缺口，保留 PG 事实，不新建、不重发。已写成功的一侧只读回，缺项仅在版本核对通过后补同一条记录。结果不明时先读原记录，不能重复触机或新建订单。保存受控原件的运行目录内相对路径，交 `outputs.OutreachOrder` 和 `outputs.Lead`。Lead 的 `script_version` 对应原单批准版本，等级如需核对只读同来源 `comment.intent_grade`。

若本轮无可用的通用条件写入或独立读回能力，交未完成的具体一侧、当前版本与已有原件，保持同一尝试的状态与保护。

## 成功条件

原动作身份、订单、账号、目标及批准正文摘要一致，发送事实、PG 原单、所选平台回执及 PG 关联 Lead字段均可独立读回。未知发送不写成功，写回回复丢失只读回，不重发。

## 副作用

只经授权的所选平台官方 API 和 PostgreSQL 客户端更新并读回同一原订单、发送状态和关联线索；不再取单或操作手机发送。

## 结果与验收

业务交付的一级键为`outputs.OutreachOrder`（对象）、`outputs.Lead`（对象）。逐项按合同字段交真实业务值。

用同一原订单的 outbox.id（飞书另核 record_id）、原动作标识、正文哈希及受管发送的实际结果核写回；用关联 Lead 的真实 id、状态、send_status、script_version 和触达时间读回。Lead 行没有 intent_grade 列；如合同须核资格，等级应从原 comment.intent_grade 与同一原审批/订单原件核对。写回不发消息，不补评分。仍无可确认发送原件时保持原订单保护和未决状态，不以空时间、旧等级或已有 Lead 推断已发、送达或已读。

`evidence` 按冻结合同的作用域和角色分组。每个叶值只引用本轮实际归档的原件相对路径；哈希和状态文字只用于核对原件。

## 宿主恢复能力声明

恢复次数、授权范围和截止以本单为准。已确认成功的动作不重复执行。

<!-- agent-recovery-policy -->
```json
{"agent_recovery":{"max_additional_turns":1}}
```
