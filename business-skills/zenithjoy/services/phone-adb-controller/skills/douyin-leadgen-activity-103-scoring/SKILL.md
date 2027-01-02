---
name: douyin-leadgen-activity-103-scoring
description: 交出按公司原政策持久化的评论评分。用于独立消费已提交评论评分或接手同一评分 Activity；不执行整个工作流。
metadata:
  version: 0.23.6
  primary_execution: agent-v1
  activity_ref: douyin_comment_scoring.scoring
  activity_version: 2.10.10
  validation: awaiting-real-run
  decision_ref: 8331c673-1113-4a04-a5dd-54ec76a916fe
  method_role: single-activity
  instruction_dependencies: self-contained

---

# 交出按公司原政策持久化的评论评分

**本活动怎么执行和接续**

先比对冻结模型与本单角色配置，错配交主 Agent 查绑定，不自行换模型。按评论 ID 回查已提交评分，只处理未评分且符合范围的条目。

先核合同、范围和上次动作。已生效只补交件，结果未知只对账。确认未执行且原权限、预算仍有效，优先复用下文允许且已冻结的适用脚本。无脚本或现场变化时，原线程按本方法用获准工具从断点接管。核实业务结果，在既有证据中保留失效条件、有效操作及未决项，供后续查重和复测。本轮不改冻结版本。

仅执行 `douyin_comment_scoring.scoring`，使用业务合同版本 `2.10.10`。方法版本变化不修改Activity身份或公司业务政策。本版按主理人决定 `8331c673-1113-4a04-a5dd-54ec76a916fe` 取消额外模型评分复核；新合同按本决定使用单次评分，不要求额外模型复核。本版以 Activity Agent 作为唯一评分者。离线校验不等于实机验收。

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

由当前 Agent 读取一条评论和关联的原始材料，判断该条评分，提交后读回，再决定下一条。冻结公司配置和 PG 原生读写提供事实及持久化回执，评分决定由当前 Agent 交付。

本活动只消费已提交的业务数据和冻结公司政策，不申请手机、设备预检或设备锁。

从冻结输入取得当前 Task、run、公司和样本范围。从同租户数据库查评论与视频，对照冻结公司原件，保存每次实际读取或条件更新的原始回执。

按同公司、原采集 Task/run、批次和评论 ID，从 `recipient_evidence` 追溯原件。核对四份原件（评论面板、原生主页、重新打开的同一主页、返回同一 VID 同一评论）的摘要、完整抖音号、昵称与正文。评论行没有内嵌点击细节时，沿原采集交件的授权引用只读回查同次动作回执、设备记录及原图。比对点击前的行位置、头像边界、实际点击坐标、执行时间和设备，确认点在该行头像内，且进入、重开和返回的记录连续。保留核实所用原件引用给主 Agent，不补写历史行。

所有输入均须核对重开动作。重开动作回执本身须同时载明执行时间、完整 HTTPS 链接、设备标识和成功结果。仅把原页面切回前台不算重开。缺项不得用文件时间、截图或另一轮动作补证，不得新增评分。已有评分只保留历史原值，缺证不得作为合格评论交接。

只在同次原件补齐且符合合同后继续。查完仍缺动作或时间断档，记为历史缺证，列出查过的来源及待补项。若原件摘要不符、点到别行或身份矛盾，记为证据冲突，列出冲突双方。均不得评分、排除或晋级。禁止用事后复述、其他批次或新拍截图替代。若共用来源可靠且合同允许逐条处理，继续同批其余获授权的评论。

## 输入与交付

同批已提交评论键一次交 records.dedup，按原下标核重复项与 PG 来源，冲突单列。来源未决不算空批。队列查询确证符合条件的记录为零时才按合同交 skipped，历史积压另列，不报评分成功。

输入真实Task/run、公司/租户/line、当前冻结政策、处理数量/截止、已提交评论与关联视频原文、稳定身份、资格/采样来源证明和本轮评分与数据授权。`source_run`、评论ID清单或sources映射只有调用方明确给出才限批；不从前一个102、环境残留或本地文件名自动继承。

默认独立消费本公司的合法待评分PG队列；默认队列仍要求视频“评论已采”。不操作手机、不取手机锁，不等整轮102结束。102本批无评论不等于103公司队列为空；只按本任务的真实查询范围报告empty。任务显式限批则严格保持，不能为凑样本换历史bench。

受管 `committed_partial_ids` 只核本单指定的单个评论及对应来源，缺证不换人。受管精确模式不接受批量 ID。仅 `company_queue` 读取本单 `check_limit`，限 1–50 的整数，不设默认。缺失、越界或混用模式在派发前退回。每个已检查的唯一评论占一名额，排除和未决也计入，不补位。分报检查上限、实际检查、评分、排除、未决、未查和停止原因。评分数以独立读回为准。执行前复核，发现错派立即退回。

本单核算示例，数值仅用于演示。

| check_limit | 已检查 | 排除或未决 | 已评分 | 停止原因 |
|---|---|---|---|---|
| 5 | 5 | 2 | 3 | 检查到限 |
| 10 | 7 | 1 | 6 | 队列不足 |
| 20 | 20 | 3 | 17 | 检查到限 |

`company_queue` 仅按受管 `binding_key` 核定的公司、租户和业务线读取普通队列。按 `oldest_first` 取入池时间最早的待分拣评论，同时间按 ID 升序，最多 `check_limit` 条（1–50）。冻结本轮 ID 和原来源，逐条核同公司 102 的真实采集记录。单条缺来源只隔离该条，不猜填。无法冻结整批范围或确认共享绑定时停止受影响批次并报告缺口。队列参数不授予写入或配送权限。

公司队列的可评分数与上游待处理数分列。仅在授权内统计上游，未查记未知。成功查询且合法队列为零时交 `skipped`，附本次查询时间、绑定、资格筛选条件、顺序、上限、零行原件引用和空 ID 清单，供标记核验。即使仍有视频未完成采集，也不扩大来源、不调用评分、不写库。恢复时复用本批查询凭据和清单。查询失败、来源不明或入选后全部未决不能判空。

按评论 ID 去重，在本轮授权顺序、数量与截止内逐条核实。显式清单只看清单，正式采样只看指定来源，普通队列不得扩到池外。单条画像不明、缺原件或排除依据不足时，先按本单规则补证；仍无法判定时，未决行保留待分拣，记录 ID、缺口和证据，不写等级，不占用成功数，继续下一条。处理上限按检查过的唯一 ID 计，目标不足不得超限。共享政策、租户或来源冲突时停止受影响范围。返回已核结果与未决、未处理清单，未决不交标记。

输出逐评论ID、原来源、实际等级/理由/原文引用、政策版本、本次执行 Agent 运行身份、scored/excluded/blocked及实际模型调用、PG独立读回；本活动不创建Lead/outbox或发送。

评分前读取合同要求的视频标题和转写原文，保留各自来源；工具缺失已承诺的转写输入时如实报告缺口，不以标题冒充转写，也不因工具遗漏删除合同要求。

**首次提交前复核疑难评论**

结合原评论、视频文案和当期公司目标人群判断。按本单规则，主动询价、报名、求资料或明确求助可支持高意向，相关讨论但无明确行动可支持中意向，已匹配画像的弱互动可支持低意向。不得靠表情推定画像。广告、同行引流和跑题需有原文和适用排除规则。

已有真实置信度低于 0.6、主判缺字段或对依据拿不准时，保留疑点和原件交主 Agent。只在本单许可时按同一政策复核原文、场景与匹配理由，复核意见作为本次唯一正式评分的依据。无置信度值不编数。缺权限、依据不足或结论仍冲突时保持待分拣，不默认判 C，不补造不相关。不启动未授权的第二次模型评分。

## 操作

用 `SELECT` 读取同一 `id` 的原评论和关联视频原文，保存 `material` 原始回执。从冻结公司原件核对本单公司的冻结政策及 `company` 原始回执。核对评论、原作者、视频和来源运行的同一性，通过上述原件核验后才按原文逐条给出一次评分。

**精确评论的独立核验**

仅对 `committed_partial_ids` 内已提交的评论，若原生证据为 `observed`，先查本单指定的来源 Task、run 和 collection 交件。不改写采集记录。按授权引用读取四份原件，逐份计算 SHA-256，与交件和 PG 读回比对。仅有摘要不够。

1. 将原评论、视频链接、标题、转写及 matched 资格绑定到同一 VID。核对采集批次、账号、公司、租户、line、政策版本和评分规则。确认原文及其摘要一致。
2. 读 panel 中的原评论行和头像位置，核对从该行进入 profile 的现场证据。由分享名片获取的链接须与持久化链接一致，reopened 中的稳定抖音号须与主页和原行身份相符。核对 returned 回到同一视频的同一条评论。控件树信息不足时读取同次截图，不能用昵称相同代替身份核实。
3. 逐项记录来源、原件引用、实测摘要、比对事实与结论，保存到本轮工作区，作为独立核验回执交主 Agent。仅在全部成立时记录本次配对核验通过，再执行一次评分。任何一项缺失或冲突、来源未知、或冻结合同要求的持久化凭证缺失，均不得评分，交明确缺口。不得把未核验评论判为不相关。

**结合客户产品判断评论**

先从同一客户的冻结资料读产品用途、服务对象、画像与评分规则。结合本条原文、同视频标题和转写，判断评论在比较什么、解决什么问题。引用本单可核实的竞品说明或同场景替代证据，说明与哪项产品的哪种用途有关。不能凭品牌词、其他客户资料或模型印象认定竞品。

分开说明话题相关性、人群匹配与购买意向。比如在办公工具对比中说「还是另一款好用」，确认是在表达竞品偏好时，属于相关讨论。普通用户评价竞品不等于同行推广，也不能据此推定岗位、企业规模或购买需求。对照画像原文，若使用场景或痛点本身已满足该画像要求，就引用对应依据，无须补猜身份。意向等级按评论中的实际行动信号和本单规则判断，画像编号不代表意向等级。

若仅能确认话题相关，既无法匹配画像也没有排除依据，逐条保留评论 ID、相关证据和缺口，交主 Agent 复核，不写评分或排除。共用来源和政策已核实且合同允许独立处理时，继续处理本批其余评论，不扩大样本。共享证据失效时停止受影响范围的写入。

**提交与读回**

对 `committed_partial_ids` 的原采集交件，按 `comment_ids` 和原 `sources` 找到同一评论。有 `source_tasks` 时核对应采集任务，未给映射时沿原单独立查证。逐项核对 `line_key、harvest_batch、dedup_key、profile_url、douyin_id`，交件 `body` 须与行上 `comment_body` 逐字相同。对照交件和原行的 `recipient_evidence.scope` 中 `tenant_id、company_id、policy_version` 与原单冻结值，复核原采集任务、运行、视频及 `recipient_evidence.original_sha256` 对应的同组原件。缺件沿原采集任务查证，不重采或把未决当作空批。

本轮新评按评分合同把 `company_id、tenant_id、version、policy_id、run_id、scoring_mode、scoring_decision_id` 放在 `judgment_config`，使用实际评分运行与冻结政策。核对 `judgment_config.model_audit.agent_identity` 内原评分动作的 `task_id、run_id、activity_key=scoring、action_id、tool_action`。由本轮 Codex 评分且按冻结字段引用时，同一 `model_audit` 的 `provider=codex、policy_reference_mode=frozen-fields-v1`。不能照抄采集身份或伪造缺失的执行身份。按合同从查询回执、评分依据、转写和政策原件核 `model_audit.input_sha256、model_audit.answer_sha256、transcript_sha256、policy_snapshot_sha256`，再核 `score_sha256`。读回命中仍要核原件。已提交但查不到先按原主键查原动作，禁止重评。

**新评分只读核对**。仅在受管单评论新评时，按以下表达式检查独立查询读回的原行。标准输入为这一个 JSON 对象，只输出归属是否一致。核对失败先查原动作。布尔值不代替原件核验，也不适用于历史分恢复、空批和队列。

```sh
jq -se --slurpfile order ../frozen/workflow-run-input.json '
  if length != 1 or ($order | length) != 1 then false else .[0] |
  $order[0] as $o | $o.input.business.scope as $s
  | .recipient_evidence.scope as $origin | .judgment_config as $j
  | $j.model_audit as $m | $m.agent_identity as $a
  | def present: type == "string" and test("\\S");
    ([$o.task_id,$o.run_id,$o.resources.tenant_id,$o.resources.company_id,.id,
      $a.action_id,$a.tool_action] | all(present))
    and $s.input_mode == "committed_partial_ids" and $s.comment_ids == [.id]
    and ($s.sources[.id] | present) and .harvest_batch == $s.sources[.id]
    and $origin.run == .harvest_batch and ($origin.task_id | present)
    and (($s | has("source_tasks") | not) or $origin.task_id == $s.source_tasks[.id])
    and $origin.tenant_id == $o.resources.tenant_id and $j.tenant_id == $origin.tenant_id
    and $origin.company_id == $o.resources.company_id and $j.company_id == $origin.company_id
    and $a.task_id == $o.task_id and $a.run_id == $o.run_id and $j.run_id == $o.run_id
    and $a.activity_key == "scoring" and $m.provider == "codex"
    and $m.policy_reference_mode == "frozen-fields-v1"
    and ($j.score_sha256 | type == "string" and test("^[0-9a-f]{64}\\z")) end'
```

先在同租户、公司和业务线内核对逐条上游提交回执、独立读回的评论行、视频资格与原生身份。只对待分拣且未评分的同一个 `id` 条件 `UPDATE`。比较实际原行的合同字段与未评分状态，只更新 `relevance`、`intent_grade`、`judgment_reason`、`judgment_config` 并刷新 `updated_at`。恰好一行才提交，零行核竞争，多行回滚。把 `audience_id`、`matched_rule`、`comment_signal`、`video_signal`、`exclusion_rule` 和 `reason` 交到 `judgment_config.model_audit.policy_evidence`，连同合同要求的 `material` 与 `company` 实际回执。身份、时戳、摘要依合同附加。更新后另用 `SELECT`，读回原行、公司、政策和本次评分归属。比较条件失败或请求结果未知只按原 ID 对账，不重评、不重写。没有本轮提交原件和独立读回不得计新增。

评分由当前 Agent 依据本单冻结材料作出。提交前核对证据来源：

- A/B/C 都须从本单 `policy.references.audiences` 选择实际匹配的人群。`audience_id` 取该项的 `id`，`matched_rule` 引同一项 `business_fields` 的逐字片段，`exclusion_rule` 填 JSON `null`。缺实际匹配证据时保留未决，不猜人群。
- `comment_signal` 引 `comment_body` 的逐字片段。`video_signal` 如填写，只引 `video_title` 的逐字片段，A 必填，B/C 可以用 JSON `null`。两项引文各最多 100 字，转写仅为判断上下文。`reason` 用自己的话说明判由，不复制整条评论。
- 判为「不相关」时，用冻结的 `unrelated_criterion` 或实际适用的 `exclusion_signals` 逐字支持 `exclusion_rule`，并给评论原文。没有对应人群时，`audience_id`、`matched_rule` 同填 JSON `null`；若引用特定人群，ID 和规则须来自同一冻结项，排除项须来自该人群或全局准则。证据不足时保留未决。

指定单按 Task 冻结的精确评论 ID 和 102 来源运行处理。公司队列按本轮选取后冻结的 ID 与逐条核实的 102 原来源处理，不能自行改动指定单。核该评论已提交且原生作者、同 VID、正文、账号及资格／公司政策与本轮一致。从冻结政策、实际读回的评论正文和同视频上下文选择一次等级与事实依据，身份未知不得评分或判不相关。已有本轮本人评分只核原行及回执，不再评分。公司政策、题意证据和排除理由分别保留。

交给主 Agent 的 `Comment` 按评论 ID 保留等级、判断依据、原评分及采集 Task/run、政策版本、模型信息与 `score_sha256`。完整审计仍按合同保存和读回。交件不内嵌 `model_audit.company`、`model_audit.material` 或整行原始响应，提供同次审计记录主键和可核实的原件引用。复用旧评分时也遵守这一规则。

## 成功条件

本次实际评分或正式排除均有同公司政策、一次真实评分及原文依据、精确PG终态和持久化读回；无越权来源/重复消费。空批明确skipped；工具仍强制额外模型复核或不满足采样来源合同为blocked，不能标评分通过。

## 副作用

当前子 Agent 依据原评论、视频原文和公司政策独立评分一次，写PG评分、审计、合法排除与本次消费记录。保留宿主给出的执行身份、原始输入摘要、提交回执及可核实的模型信息；不外发手机截图/音频、不占手机、不建Lead/outbox、不执行发送。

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
