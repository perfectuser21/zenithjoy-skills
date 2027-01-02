# 创建、评估与优化

## 研发场景

无论从哪个团队入口进入，主 Agent 只为每个独立研发目标选路一次。业务执行、单次交件核验和概念咨询不走研发。只评现状不交作者修改。评估后明确要求修改的，沿用原单转优化，复用有效的改前证据。

1. 从安装入口开始时，先解析物理发行目录并将该版本记入原单。本轮各步和恢复均使用该目录，新单才读当前入口。先查原单的目标、对象、版本范围和授权。已有匹配计划的角色直接完成分工，向原主交回证据，不重选、不递归调用入口。重试和恢复也沿用原计划。目标或版本变化时保留旧记录，重新核对受影响的范围。
2. 没有计划时，原主在同版 workflow-authoring 目录用 Node.js 22+ 执行 list 和 plan。按要交付的对象和目的选择，不能根据先加载了哪个技能来定。将计划结果随原单交接，plan 无效时不得进入实施。操作人员无需记编号。
3. 按计划交给对应角色。创建或修订内含的评估、脚本实现和 004 单次核验都复用该计划。按用途分工。Skill 专用脚本的探索、固化、调试和复用留在 00 系列。独立工具、服务和共享 Runner 等通用程序走团队 `/dev` 的原版 P-Stack。混合任务仅交出通用程序部分，完成后回原计划复评。只评估不启动开发。

```bash
node scripts/factory.mjs list
node scripts/factory.mjs plan request.json
node scripts/factory.mjs run request.json
```

先用 list 读取场景清单，按用户要求的结果选一项。plan 只收场景与目标，例如 `{"scene":"06","target":"102.qualification"}`；17–20 另须明确 direction 为 publish 或 rollback。run 在同一请求加 data。缺对象、方向或有多个相斥意图时先查原单，仍有歧义才问，不能默认为发布。场景号是两位字符串，三位编号只称内部职责，见[基线](eval.md)。场景 05 是评估工作流，不新增 005。

| 用户要什么 | 选路 | 交付与接续 |
|---|---|---|
| 新建 | 01–04 create | 先查重，由下表负责人出隔离草案，创建通过后按原授权继续 |
| 只评估 | 05–08 evaluate | 评估返回判据、缺证与失败项，不改对象 |
| 优化或修复 | 09–12、13–16 improve | 改版对照同一基线，故障单保留现场与失败输入 |
| 发布或退回已知版本 | 17–20 deliver | 核对源版、目标、回退点和目标端读回。只读结果不能授予发布权 |
| 退役、合并重复能力、清理闲置 | 21–24、28、31 govern | 查使用方，列迁移与保留建议。有引用或证据不全时保留原件 |
| 质量、成败样本、成本、复用 | 25–27、29–30 monitor | 读指定时间窗的记录，列分母、异常与缺项。沿用已有复盘与巡检，不开新定时 |
| 用户纠正 | 32 improve | 保留反馈原件，按首次偏离位置交修并复评 |
| 跨版回归、共享变更影响 | 33、34 evaluate | 仅报告对照或全部受影响流程的验收；未测使用方单列缺口 |

前六组四连号按 Workflow、Activity、Skill、Script 排列。一个需求含多个独立对象时在同一原单分项留痕。优化已包含改前改后评估，不重复派评估单。例：「评估 102 录音活动」选 06，「改进该活动」选 10，「定位并修复录音中断」选 14。单问某一张录音交件是否完整，直接用[004](../workflow-verification/SKILL.md)。

### 003 整单降本

固定重复任务按原单取目标。决定 42d80d9f 的 95%–99% 取 95% 为达标线，99% 为进一步优化方向。将同一请求保存在 Brain 原单，恢复时读回原请求，只补本轮 data。核验者独立从原单核对目标、计量范围和版本。

```json
{"scene":"09","target":"douyin_video_processing","goal":{"token_reduction_pct":95}}
```

用同一 factory.mjs plan 和 run。单独降本前后评估采用 purpose=cost，修复发布范围内的问题保留 purpose=release 和原整单目标，data.plan.token_reduction_pct、成本清单和独立用量原件均与 goal 一致。正常复跑至少两次，按[整单计量](audit.md#整段复用)含主子 Agent、缓存与重试。行为修复可以单独回归，但 verified_scope=behavior 只核销该缺陷。任何局部回执都不能覆盖原单降本目标。

原主每轮只改一个可验证的原因，同一负载复评，记录假设、版本、前后指标、质量与取舍。无改善或质量退步则撤销该尝试，保留有效修复。连败时换方向，别重复收费动作。未达标先排查可复用脚本、无效调用和重复上下文，直接执行下一项有证据支持的改进。只有 verified_scope=cost、目标匹配且质量和费用均通过，才核销降本项。缺账先补证，确实无可行尝试时保留未达标及恢复条件，不降低门槛、不重复询问已批准事项。

### 分支回放

先从原单找首个缺交件的活动。分清业务结果、执行进度和正式结算。空集可能需要下游核销，也可能只允许收尾。用 `node workflow-authoring/scripts/workflow-index.mjs --branches <原运行的 manifest.json>` 读取实载合同和核验计划，列出报空停止后可能缺件的实例。结果只供选例，不代表现场已走过该分支。

按任务目标先写出各分支应到的活动，再用实际 Runner 隔离回放正常交件、已核空集、查询失败、未决动作和安全收尾。核对主线程收到的下一步、实际委派、下游读取的原件、核验实例和结算。已核空集仍需下游时修编排，缺证不能改报空。检查工具读到的输入类型是否与原单一致。原输入和核验工具之间不得靠手工改值才接通。

### 新增反例

003 改后复评时，独立核验者从真实风险中选一个现有题库没有覆盖的输入。先查历史用例，记录为什么旧题会漏、依据哪条合同确定预期，再用隔离候选实跑。只传脱敏业务输入，版本号、时间戳、随机数不能用来伪装新题。保留原用例，禁止为取证重放生产副作用。新发现的错误用同一题复现、修正并纳入长期回归，下一轮另选一道新题。

在独立核验者的 `--original` 顶层同时提供 `challenge` 和 `challenge_original`，不要放进作者的 data。前者复用 [004 核验包](../workflow-verification/SKILL.md) 的 order、delivery、readback。后者由独立核验者从指定来源另读整份 readback，不能由交件复制。两种评分导出格式都适用。

- 同单、同对象、同版本和有效期。修订后出题，使用独立运行编号、原件引用和不同角色，零副作用。结构化断言用 semantic=false。
- order.expected、delivery.output、readback.output 均为 `{pin,input,observation}`。pin 完整，input 是同一个非空对象。observation 是非空对象，分别写预期值、实测值和独立读回值。语义质量另按原盲评要求核对。
- 原件不全或互相矛盾时补证。交件与读回一致却偏离预期时按 findings 退修。沿同一恢复目录继续，入口拒绝与原输入摘要相同或与历次退修重复的挑战输入。新题是否有意义由独立核验者判断。

### 故障回放

13–16 修故障时在冻结声明顶层加 `incident_expected`，写明非空的预期观测对象。用同一脱敏输入的 `digest(input)` 固定 `plan.input_sha256`。沿用原故障的 `plan.feedback` 和时效。未提供原预期的历史记录可查，须回原单补证，不能照候选输出补写。

独立核验者在改后 `--original` 顶层放 `replay`。其中 `before` 和 `after` 都是零副作用的 004 核验包，各自另取完整读回原件 `before_original`、`after_original`。原单预期、交件和读回用 `{pin,input,observation,feedback}`，依次填各自版本、相同输入、预期或实测观测值、原反馈全文。观测字段逐项对应。

旧版须在改前评估时已重现偏差，修订后用新运行复测原例和独立新例。复发退修，缺证或过期先补证。续评可沿用同一有效旧版原件，候选不得借用前轮运行。见[原例与反例](tests/incident-replay.test.mjs)。

### 原单冻结与恢复

001 取原单和实际流程定义，002 逐项列出合同要求。运行前将 `{plan,entry,workflows}` 交给 `node scripts/factory.mjs freeze declaration.json`。entry 是固定入口，workflows 按 plan.workflows 排列。每项含 id、从定义取得的 steps（仅 key、action、end）、从独立登记读回的 004 binding。计量时另含 actions，按活动顺序列出每项 key 和 fixed_actions，纯判断填空数组。目标端验收前覆盖全部可脚本化动作。禁止根据已执行的步骤反推要求。

把输出 requirements 和 requirements_sha256 连同原计划保存在 Brain 原单。各轮从原单取摘要设置 CECELIA_REQUIREMENTS_SHA256。旧材料缺冻结依据时从原订单和当时版本独立补证，不能按结果重签。变更目标需要另行核实授权。

003 优化、纠正、修复用原单的独占本机目录保存断点，在 Brain 原单记目录、机器、执行版本和阶段。首轮与续评都从受信回执取新原件摘要。只读恢复不需要评分文件。

```bash
export CECELIA_REQUIREMENTS_SHA256="$ORDER_SHA"
CECELIA_VERIFIER_SHA256="$CURRENT_SHA" node scripts/factory.mjs run before.json --state-dir "$STATE" --original "$TRUSTED_CURRENT"
node scripts/factory.mjs resume "$ORDER_ID" --state-dir "$STATE"
CECELIA_VERIFIER_SHA256="$REVISED_SHA" node scripts/factory.mjs resume "$ORDER_ID" --state-dir "$STATE" revised.json --original "$TRUSTED_REVISED"
```

ORDER_ID 对应 plan.id。恢复读回 baseline、retry、last、history。原主按 last.owner_action 继续，核对已用证据与原件位置。续评请求用 retry 加修订 data，基线由入口回填，独立原件须含同一基线。已经 verified 只读结果，不再提交修订。恢复点不重放任何业务动作，也不负责唤醒进程。

### 运行与交接

01–16、32–34 的 data 用下文评估输入，run 同时传入核验者独立交回的原件和摘要。原单、版本、目标与实际调用记录必须对应，不能只凭场景名通过。

```bash
CECELIA_REQUIREMENTS_SHA256="$ORDER_SHA" CECELIA_VERIFIER_SHA256="$CURRENT_SHA" node scripts/factory.mjs run request.json --original "$TRUSTED_CURRENT"
```

32 须先由 003 取得结构化交接并在修订时核对同一反馈盲评。13–16、32 在 plan.feedback 绑定 source（incident 或 user）、source_id、ref、feedback、target 和改前版本 base。缺少对象或版本时沿原交接补证。33 用有基线回执和改后读回的两版包，34 查实际消费者目录并提供 plan.workflows 与每个使用方的整单证据。

17–31 只读分析脱敏快照。原主按授权从真实目录、目标端或运行账取数，按企业、对象、版本和时间窗隔离，不从自由文本推测。ref 引用证据原件。以下输出都是供原主核查的建议。

- 交付填写 from、to、endpoint。独立查询目标后附 observed（target、endpoint、version、ref）。原主先核对同版投产验收、授权与回退版本，已有交付先查回执。实际变更走原有发布通道，另取目标端证据再核对。错版或结果不明先保全原件，未经授权不得回滚或重放。
- 退役填写 dependents 和 ref，查重填写 capabilities（每项 id、contract）和 ref。合同相同只列候选，核对权限、执行效果与使用方后再建议合并。闲置填 as_of、idle_days、items（id、last_used、dependents）和 ref，日期用 YYYY-MM-DD。
- 巡检填 runs，按 id 去重。25–27 用 outcome（success 或 failure），26、27 加脱敏分类 code。29 给 currency、每单 outcome、input_tokens、output_tokens 和实付 cost，整单含重试和主子 Agent。30 每次脚本调用提供独立 id、script、reused。成功样本交回归库前独立复核。
- 26 的 groups 保留按 code 统计的观察频次。要给 003 复核，每条失败另填 target（对象）、base（故障时版本）、source_id（原事件编号）。任一失败带其中一项就须全部补齐。同一来源重复观察只取首次，归属或分类冲突则拒绝。incident_groups 按对象、版本和分类列出从零开始的原行下标，含单例。分组仅供排查，不能据此认定根因或触发业务。逐组比对原件，核对原单和首次偏离后按 [003](../workflow-improvement/SKILL.md) 交接。

原主在关键动作前与最终交件用 004 核对独立原件。记录原单、场景、版本、范围、证据和实际结果。计划、只读建议与核验结论均不等于实际变更。只读任务不自动转写；获准处理时沿原单接续，遇到真实硬阻碍保留恢复位置。

## 原有操作

例：优化 102 评论采集活动选场景 10，只评估选 06。不要启动采集。

仅旧版 [cycle.mjs](scripts/cycle.mjs) 的位置参数 001、002、003 表示创建、评估、改版。新调用统一用 factory 两位场景号，内部 002 始终负责活动编写。

| 对象 kind | 创建与改版的负责人 | 直接评估的原件 |
|---|---|---|
| Workflow | [工作流编写](SKILL.md)组装隔离草案 | 冻结阶段、连线、活动与 Agent 绑定、整单终点 |
| Activity | [活动编写](../activity-authoring/SKILL.md)起草合同 | key、合同、实现、独立样例和所有使用方 |
| Skill | [团队创建](../skill-creator/SKILL.md)修改中央源副本 | 触发、依赖、实际分发和独立对照 |
| Script | [团队创建](../skill-creator/SKILL.md)在归属仓维护 Skill 专用脚本 | 参数、实载摘要、异常恢复、调用回执与宿主活动 |

## 按操作执行

在同版 workflow-authoring 目录用 Node.js 22+。主 Agent 冻结原单和受影响范围，取只读证据，按[回执复用](../workflow-verification/SKILL.md#回执复用)补缺。沿用[研发评估](../skill-evaluator/SKILL.md)的独立评分、四率和成本口径。无需安装独立 evaluator。只分发四个管理目录时按下方合同调用同版 004 和 audit，编写依赖缺失且无法取得时报告阻碍。禁止改原件、联网派单或自行发布。

- 创建先由表中负责人交隔离草案。拿到 change 和评估原件后运行创建命令。裸草案不能作为交付凭据。
- 评估从单个对象直接进入，只读汇总，不调用作者。没有使用方的独立对象也能评估。
- 改版先跑改前命令。已有同计划、同版本、未过期的评估回执可直接引用。查 findings，获准试改后才交作者在隔离副本修订。保留旧包和回执，换新版本、提交与运行原件，复验每个受影响流程，再跑改后命令。未知结果先查原单，不重做业务动作。

## 历史覆盖矩阵

`unverified_activities` 按冻结顺序列出未见非空交件的活动，旧协议为 null。合法空数组保留，收尾空对象另看归还证据。缺件不等于没执行。按 `follow_up` 从优先项查起，处理后仍核其他未决项。

|复盘提示|原主接续|
|---|---|
|reconcile_action|原动作未决，查同次调用、租约和业务读回，不重发|
|reconcile_settlement|核对本地结果与 Brain 结算，逐项对照缺件，不补造完成|
|check_cleanup|仅见收尾交件，查业务断点和资源归还|
|read_originals|对照交件与原件定位已完成范围、失败与缺证|
|review_issue|追查未解除的问题，复验后再选成功对照|
|check_settlement|补查同单结算|
|compare_only|仅作对照，不能据此派发或证明已验收|

历史脚本只读。当前在途活动由原线程根据实时原件与原授权接续。过期、跨单、结果未知时不得依据复盘提示重跑。可独立进行的隔离修订与复验继续。

原主在改版前从获准的运行账核对工作流、时间范围和独立运行总数，冻结顺序。由独立核验者取每次运行的 run_id 及 manifest.json、result.json 原始字节的 SHA-256，分别填写 manifest_sha256 和 result_sha256，保存为非空 JSON 数组。核对清单与账本逐条一致，摘要和范围留在原单。脚本只检查给定清单，无法发现上游未交的运行。旧单不换号重试。

```bash
node scripts/history.mjs "$RUNS_ROOT" "$INDEX" "$SETTLEMENTS"
```

独立核验者通过 Brain 任务接口逐项读取原任务。核对任务 ID、执行绑定和 result.foundation_reconciliation.run_id 均对应本次原件，并确认任务终态与结算一致。按清单原序冻结 SETTLEMENTS 文件，JSON 数组每项只保留 task_id、run_id、status。status 取 result.foundation_reconciliation.status，限 completed、blocked、failed。将文件摘要及读回时间留在原单。不要从执行摘要反填结算。取不到同次结算时只可省略第三个参数做初筛，结算未知的样本不得用于证明成功。

state 保留原执行结论，settlement 单列正式结算。needs_review 对应 blocked。mismatch 为真时优先对照原交件和验收要求，交回原主补证。比如空批按原合同还要求第二步核空输入时，只交评分不能证明全流程完成。不得代填缺件或重跑评分。

在原运行目录只读核对受管脚本动作。action_ledger 按动作目录名排序，绑定工作区实际路径和冻结输入。初筛后由独立核验者对照原动作目录复算摘要，在清单每项加入 action_ledger_sha256，取对应 action_ledger.sha256，未见账本记 null。冻结新版清单及其摘要供原单复验。新旧清单不可混用。冻结后新增、变动或消失的账证都会阻止出报告，先核对变更。无动作目录时为 null，只表示未观察到这类账证。succeeded 只计同一次请求的脚本成功退出回执，仍须独立读回业务结果。

pending_actions 列出存在未决认领的运行序号。004 按 pending 中的 claim_sha256 找到原认领，核对该动作的宿主回执、原始执行记录、实际资源归属、业务与计费记录。诊断只说明退出方式。缺回执、脚本退出非零、锁当前空闲都不能证明未曾执行。缺证时保留未决，不允许补签、改键、重放或恢复额度。即使原任务结算完成，未决认领也要单独查证。

按 rows 的零基 index 回查清单，保留每条 state。缺件或身份冲突先补证，禁止删行凑齐。组内数字表示复核工作量。单条运行可涉及多个活动，跨活动计数不得相加当作失败次数。

| 核对入口 | 取什么证据 | 管理动作 |
|---|---|---|
| control | 完成交件及真实目标读回 | 004 确认效果后才作为 003 正常对照，缺证保留未知 |
| effects | 非收尾交件或未决认领、原动作账与上游独立记录 | 004 逐项核对是否生效。001 查交接顺序，002 查单项合同。未决只对账 |
| cleanup | 仅有收尾记录 | 001 回查停止前的最后一步和资源归还，004 独立核对。不能推断未发生业务动作 |
| trace | 未见活动交件 | 从宿主、首步输入与动作账补证，002 区分入口失约和正确拒绝 |

workflows 按流程列出缺复盘、缺输出、未定位活动和完成仍有问题的序号。management 中 001 复查未完成、未恢复或缺输出项，002 复查已定位到活动的未恢复问题和现场恢复线索，003 覆盖全批，004 按核对入口分列。cross_workflow 仅列出多个流程出现的同名活动同类问题，未定位活动单列。

复盘标签只作线索。003 追查业务首次偏离和此前漏检原因。已证实的同一故障按实际共享对象和故障时版本，从全部使用方取独立来源，交场景 26 逐组核实，再按原单复测。跨版、同名活动、同一错误码不自动合并。正确拦截另留安全对照，保留无法判定项。禁止从报告触发发送、计费、重新领锁或补签。

每行的 `issues` 保留未恢复问题。`recovered_issues` 按原顺序保留已恢复事件，`issue_index` 从零起，对应同一份已核摘要的 result.json 中 agent_process.run_review.issues。按清单行号和复盘序号回查，报告不复制自由文本。未定位到活动的线索由 003 查原件，不猜活动。恢复标志只用于找案例，不更改结算、追偿、重试或业务验收。

对照同活动成功补救与失败现场。先分清是沿用旧结果还是本次真正执行。沿用历史判定不能验证首次执行。核实成功时使用的冻结方法、本次临时动作或脚本、动作前后原件及独立读回。实际有效而当前方法没有覆盖的步骤交 002，保留可变条件，去重后复测原例、反例和另一对象。不把一次操作的坐标、权限、预算或凭据写成默认值。

改版后先对同一清单逐项核对，再以独立新例验证迁移效果。原单逐项记录原例、反例与正常对照的隔离结果、发布版本、目标端独立读回和仍未解决的来源。历史报告不能替代实际业务复验。

## 原单恢复核查

仅对 102 单片 tenant_record 的 task_sample 估算余量。原主先冻结包含动作账摘要的清单和正式结算。任何输出都没有执行权。不得据此重领资源、写回客户、代签或派发。其他流程返回 hold。

103 的 committed_partial_ids 单评论原单还会核对来源映射。仅在原单待核、正式受阻、没有交件时，根据评分活动未解决的流程或数据问题提示 model_binding 或 profile_evidence。前者要比对原单冻结模型与当时合同，后者要核实原评论与画像匹配或排除依据。提示不能证明根因或当前版本仍有故障。调度端须按租户、评论、采集任务、采集批次和视频交叉核对。不得据此重派、改写评分或延长原期限。

```bash
node scripts/history.mjs "$RUNS_ROOT" "$PINNED" "$SETTLEMENTS" --recovery
node scripts/history.mjs "$RUNS_ROOT" "$PINNED" "$SETTLEMENTS" --recovery "$INDEX" "$PACKET" "$ORIGINAL"
```

第一条逐单初筛，第二条只给指定零基序号增加 recovery 评估。PACKET 采用 004 的 order、delivery、readback 和必要的 review。ORIGINAL 是核验者从独立受控来源直接取得的读回原件。来源身份由原主独立核对，文件不同或摘要一致不能证明来源独立。核查本身无副作用，三方 side_effects 均为空数组，id、run_id、object_id、phase 分别为原任务、原运行、单个视频号和 recovery。

三方对照的输出必须绑定原 binding_key、manifest_sha256、result_sha256、action_ledger_sha256 和同范围已提交数 committed、已核实数 verified。已有真实写入或达标时只需上述证据，no_repeat 表示不得重采，不代表整单完成。空交件不能证明零写入。delivered_steps 只列出已有非空输出的步骤，不证明其业务生效。

两数均为零时，还需核实授权截止时间 authorization_valid_until_ms、资格 qualification、原链累计 used 和当前上限 limits。两组额度均使用 max_capture_sessions、capture_max_seconds、max_asr_calls、asr_max_request_seconds、max_judge_primary_calls，limits 另含 comment_limit。保留原采样目标，不缩小目标凑成功。

checks 逐项包含已终止且确认失败 terminated、failed，原资源归还 video_returned、local_returned、central_returned，无在途、未决及后续单 no_inflight、no_pending、no_successor，原链完整 history_complete、首次恢复 first_recovery、授权有效 authority_valid、额度强制执行 limits_enforced、采集未完成 collection_incomplete。每项必须有独立原件依据。
- pending 另查 asr_not_submitted、not_billed、fault_cleared。按原额度扣除已用量，再与当前上限逐项取小。
- matched 另查 transcript_valid、policy_valid、reuse_enforced。只能复用已核验的资格，录制、转写和重判额度均为零。

hold 代表保留断点并按 reasons 补证。review 只供原主复查 remaining，不能转成执行参数。缺少强制执行机制时不能声称已限制费用。原执行窗口到期不会因补证重新开启。

## 发布前整单回放

复盘按工作流和最早偏离环节聚合不同运行，分别列出受阻、缺证和明确失败。25–27 只统计有明确成败结论的样本，另报未纳入的数量。整单结论未知但有明确活动失败时，用 26 单列每单首次失败的活动，回查原件，不计入整单失败率。换运行号后，仍用同一失败条件核对是否复发。

遇到线上失败，先按原单查最早偏离的环节。003 对照业务原件与同例评估记录。先查当时是否测过同一对象、版本与分支，区分未覆盖、已拦截、误放和证据不足。其他用例通过不能证明这一例被漏检。保留脱敏输入、故障配置、实际收件结果和已有副作用。把旧例与修正例交给同一评估入口，旧例应在预期位置被识别，修正例需通过同一标准。不能复现就保留未证实项，不重做真实发送、扣费或入库。

工作流作者从实际合同、目标端配置和上下游入口冻结每条受影响流程的要求。独立评估者在隔离环境装载候选包和目标端配置，调用实际入口和收尾消费者。失败路径也要跑，特别是零产出、部分成功和拒收。004 独立取回各次原件。只测编排、用输入直接替代业务输出、由作者填写通过标志，都不能证明可投产。

隔离回放按发生差异的环节取证，沿用原评估与现有记录。

- **谁在执行**　从宿主实际启动参数和会话核对主角色、默认子角色与活动指定角色。指挥层模型可能不同。默认角色与实载一致就沿用，不要求逐项指定。只补测角色、输入或版本变化影响的环节及交接，其余复用同条件下已核实的原件。
- **实际收到什么**　按线上单次派单范围隔离工作目录和上下文。上下游各看自己的材料，题目不提示字段、路径或答案。让上游自行交件，下游原样接收。若故障涉及同名附件，修订前后都用原来同名、来源不同的两份，逐一核对内容和归属。另做改名并同步引用的对照。改归属、移走引用分别测，区分没结果、读不到和写后缺回执。已生效的动作只读回。
- **谁接收了结果**　从冻结输入沿各角色实收、实交追到最终文件与宿主收件。分开核任务号、运行号、状态、原值和证据。批量答题只说明文本判断。错号时在原授权内核对两边归属。错号与拒收同时出现也不能直接归因，用原消费者对照原件和只改该编号的隔离副本。再按线上方式分单回放，记录首次差异和未复现项。不得改写原件。
- **分发内容有无变化**　拆分附件时，用消费端实际入口读取分发包。只读主文的解析器须能从主文直接取得原有章节，不能用拼接附件的测试替它验证。再按需读取附件，核对实际方法、交接和核验位置。

以下字段只用于研发发布评估，业务单仍按原合同交付。数量为零是有值的结果，不能推成原件缺失或交件为空。

- 在原评估中用 `purpose=release`。按 `plan.release[workflow_id]` 记录目标端 endpoint、必需操作 operations、业务活动到角色的映射 roles、采样窗口 window（不适用填 null）、收尾消费者 consumer 和期望接收状态 terminal。操作依据来自当前授权，回放本身不增加授权。
- 按合同逐项冻结读取能力。002 只比对冻结项与授权原件，笼统的 read 会漏检。业务授权与受管入口可用性分别取证，004 独立核对本次入口结果和业务终态。缺入口不能用授权代替，入口可用也不授予业务权限。
  - 104 示例分别核对记录读取 record_read 与动作预留读取 action_reservation_read。后者仅示范分项读取，不能证明历史已发送、写回成功或全程未执行动作。
  - 105 示例用 capture_adb_original 表示受管原件采证，不增授设备权限。计量样例的两个位置 sample_capture 和 review 仅用于合成回放。实际业务只委派 review，verify_final 由 004 核验。
- 每条整单的独立 `readback.output.installation` 对应本次实装运行。核对运行、版本、输入、目标端和时间。operations 必须与冻结的操作集合完全一致。每项由独立取证人从原授权读回，例如 `{"record_read":{"granted":true,"ref":"broker/record_read"}}`。旧字符串需从原件重取，禁止直接补 true。授权有效期如有填 valid_until，过期或矛盾字段不收。每项独立引用，不复用。
- 从目标端读取实际角色绑定，默认角色只能补缺，已退役活动不得混入。逐项对照活动合同、实际渲染的模型和本次运行记录，模型名不填入 operations。004 核验实例按 verification_trace 单独核对。
- 采样要求只含 start 和 end，窗口回执再含 valid_until。撤销或矛盾声明不通过。收尾 receipt 给出 ref、run_id、status=completed、goal_met=true 和 output。仅此处的 receipt.output 自身为 `{}` 或 `[]` 时附 `reason=empty`。独立 readback 另给 ref、receipt_sha256、status=accepted 和 goal_met=true，收件和达标分开核实。具体字段见[脱敏样例](tests/release.mjs)，样例不作实跑证据。
- 凡有故障、纠正交接或改前版本依据，发布时仍按修订单核对基线与变更。可以只读评估，不能改用普通评估或创建回执结单。
- 场景 17–20 的 publish 在 data.assessment 提供同对象同版的评估输入，用 `--original` 和独立摘要复核。缺证回原单补齐，错版先核目标端。通过后只交 004 核对目标端实际读回。rollback 沿用已有恢复路径。业务可用仍需同版实单证据，不能从隔离回放推定。

## 独立交件

原主 Agent 选未参与编写的核验者，直接交给它冻结的任务、判据和版本。核验者在隔离环境实跑，按同一判据对照基线与候选，逐项核对交件、评分流水和独立读回。核不清就退回缺项。不要把作者提供的文件当作评分来源。

核验者在同一份独立回执保留原单、身份、原件位置和摘要。原主直接引用，后续步骤无需重交。

- 独立原件 `--original` 包含原单冻结的 requirements 和 `verification`。后者为核验者从实测流水还原的完整评估，含适用的基线和修订。直接复用每次 004 读回的 grade_ref 与 results，并核对 run_id 和实际交件者。旧格式 `{assessment, grades}` 仍逐条核对，缺项不得降级为新格式。旧格式同样须提供 requirements。禁止按待验包提供的地址取文件。
- 计量时从计费端独立导出 usage，复评另附 previous_usage。逐流程列出 workflow_id 和 orders，各单含 ref、children、retries、charges 全文。不得从待验包拷贝。
- 原主从核验者的直接回执取原件字节的 SHA-256，绑定到对应命令。不得从待验材料取摘要、现场重算替代，或把样例用于验收。摘要只能核实内容未换，来源身份由原主核对。两者无法独立确认时补证，停止推进。

```bash
export CECELIA_REQUIREMENTS_SHA256="$ORDER_SHA"
CECELIA_VERIFIER_SHA256="$CREATED_SHA" node scripts/cycle.mjs 001 created.json --original "$TRUSTED_CREATED"
CECELIA_VERIFIER_SHA256="$CURRENT_SHA" node scripts/cycle.mjs 002 current.json --original "$TRUSTED_CURRENT"
CECELIA_VERIFIER_SHA256="$CURRENT_SHA" node scripts/cycle.mjs 003 current.json --original "$TRUSTED_CURRENT" > before.json
CECELIA_VERIFIER_SHA256="$REVISED_SHA" node scripts/cycle.mjs 003 revised.json --original "$TRUSTED_REVISED"
```

## 核对原目标

原单已有创建、优化或修复目标时，普通首例和同类复发均按 [003](../workflow-improvement/SKILL.md) 携带 original_goal。收到 resume_original_plan 后，主 Agent 用 task_id 核对执行权和最新进度，保留原场景、目标、预算与检查点，执行 revise_and_retest。仅 13–16 绑定首例 feedback。已有绑定须一致，复发时保持原计划。缺证先补证，不新建任务、不重放未决动作。交接成功不能代替复测结果。

收到 handoff 的 `recorded` 和 `owner_action=check_original_goal`，回到 Brain 原单核对任务目的。旧版 recorded 没有动作字段时同样处理。记录成功只证明核过事件原件。

- 仅巡检或留档时记下来源，不新派研发。只评估时沿原计划交评估报告。
- 原单已有创建、修复或优化目标时，主 Agent 当轮续跑原计划，不等第二次故障，不新开同目标单。只有明确要求修复而尚无计划时，按对象选 13–16，将同一事件原件的 source、source_id、ref、feedback、target 和 base 绑定到 plan.feedback。普通记录不填 plan.handoff，不改严重程度，不凭事件扩大授权。
- 先复用同目标同版的有效改前评估。没有就用独立原件运行上面的 factory run。对照原目标定位最早失败点，修订后复测原反例、正常路径和受影响整单。按下表继续到原目标有独立通过证据。仅有代码检查、可加载或隔离推演时，不得结业务成功。
- 缺证先在原范围内查证。无法补齐时保留原单、未达指标、已查来源、阻碍和恢复步骤，继续其他独立项。恢复先读回原动作，未决操作不重放，已用尽的真机轮次不续发。

## 从研发到交付

主 Agent 从原请求保留目标端、完成条件、可执行操作和回退范围。只评估或仅交 PR 按原范围结束。用户要实际生效时，原单覆盖的合并、发布、同步和复验连续完成。不得在建单时自行收窄成“仅本机”，也不能把历史单的一次授权扩到新任务。改版未达标仍由 003 原单退修。

### 日常改版与正式登记

- 改既有 Skill 用 11，修故障用 15，用户纠正用 32。已有计划沿原场景。只评估才单开 07。改版自带复评，复用同计划、同版本、仍有效的独立证据。按[改动影响](../skill-creator/SKILL.md#验证)复测，改执行行为还要覆盖受影响的整单。保留原目标的成本、权限和独立新例要求。
- 只改说明或合同内实现，沿用原 Workflow、Activity 和 Agent 身份。Git 记录版本，Brain 原单记录交件和实际加载版本。无需重走六阶段，也不因同仓提交变化重登其他对象。
- 首次接入，或变更合同、权限、入口、依赖绑定时，先对照登记快照。固定来源、摘要或版本不匹配时，不得宣称新版已生效。仅在原单要求并授权正式登记时，按 [001](SKILL.md) 处理受影响的定义，已有对象沿原 ID 升版。缺授权只标出未完成的目标端，保留已通过的结果。

### 交付与读回

1. verified 只覆盖 verified_scope。按仓库保护要求合并并核对候选与主线。业务投产须先按原计划完成 release 整单实测，沿 delivery 指定的场景、对象、版本和目标端继续。管理工具按[管理入口合并后同步](../skill-creator/SKILL.md#管理入口合并后同步)取 004 原件，无需业务账单。仅本机交付核实该端即可。原单还要求正式登记时，须另核登记回执和实际绑定，001 用 finish 确认。record_and_close 只针对已核验的交件，全部目标端均有证据才结原单。
2. 同步前在 Brain 原单记录候选、基线、目标端、回退版和原运行编号。查询实际加载版本和历史交件。确认未执行且获授权才调用该端已有发布渠道。当前已是目标版则仅复核，结果未知先查流水。发布中断按同一编号恢复。主线合并、双机预发和目标端生效分别留证。
3. 业务场景 17–20 的 data.assessment 用完整评估包。沿用原冻结摘要和核验方的 --original，保留改前基线、修订、反馈、独立反例和整单成本。003 续评的基线取同一恢复目录读回的 baseline。不得把改后包改作只读评估。缺证先补，退修沿原场景。pending_verification 仍欠独立核验。

```bash
CECELIA_DELIVERY_SHA256="$DELIVERY_SHA" node scripts/factory.mjs run delivery.json --original "$TRUSTED_ASSESSMENT" --delivery "$TRUSTED_DELIVERY"
```

核验者从三个不同来源提取 [004](../workflow-verification/SKILL.md) 的 order、delivery、readback，单独交付文件和原始字节摘要。order 来自授权原单，id、object_id、max_age_ms 对齐评估计划，phase 为 publish/end，semantic=false。使用本次发布的 run_id，在评估后签发。expected 和两份 output 均含 target、endpoint、from、完整 pin 和 direction=publish。按顺序列出实际副作用，读回 ref 等于 observed.ref。不能凭请求里的批准标志或自行计算摘要获得发布权限。

003 已保存单端 release 复评结果时，用同一恢复点直接核验交付。沿用冻结需求和复评原件的独立摘要，发布请求只填 delivery 指定的 scene、target、direction 及 data 的 from、to、endpoint、observed。入口从独立原件恢复 assessment。缺目标端原件时不带 --delivery，只查待验状态。发布批次和交件引用不得借用研发、回放、挑战或计费记录。脚本调用、接管恢复和收尾的原件分别核对。若运行自身仍未达标，外层收尾成功也须退修。

```sh
node scripts/factory.mjs resume "$ORDER_ID" --state-dir "$STATE" publish.json --original "$TRUSTED_REVISED" --delivery "$PROOF"
```

4. 只有实际目标全部核对通过才 record_and_close。delivery_verified 是对已发生交付的核验，命令自身不执行发布。差异先核查，按授权回退并复验，不能以回退成功代替目标达成。将主线、实际版本、交付原件和 004 结论按原单回写 Brain，读回 completed 和无待验项才结束。

## 原主 Agent 跟进

原主 Agent 每次读取 status 和 owner_action，退出码 1 也要读取。CLI 仅给出下一步，原主负责执行，不能等调用者催促或把复评交给作者。

| owner_action | 原主当轮动作 |
|---|---|
| report | 评估只报现状、缺陷或缺证，至此结束，不试改。 |
| revise_and_retest | 收到 ready_for_revision 或 findings 后，原主取 factory 返回的 retry 核对原单，沿用场景、对象和指标，交作者隔离修订。用 retry 加新 data 和新独立原件立即复跑，不重放业务动作。复跑均价未下降（reuse_cost）或质量退步（reuse_quality）必须退修。 |
| repair_evidence_and_recheck | 创建或改版的 invalid 先查原因，证据有缺口就补独立证据、复跑同一阶段。核实为真实不达标时转退修，保留失败记录。结果未知只查原单与流水，禁止重放业务动作、修改评分或用补证掩盖真实失败。 |
| continue_if_authorized | 收到 verified 后，核对可信原单覆盖的对象、版本范围、目标端与操作。已授权就直接接续原交付流程，管理入口变更执行[合并后同步](../skill-creator/SKILL.md#管理入口合并后同步)，验证实际读回，缺权、失权或范围不符即停。behavior 只证明行为对照。 |

每次修订完成，原主立即召唤独立核验者，从原单与实际候选原件盲测对象及全部受影响整单，另行提供独立 --original。原主拿到新包就复跑同单的创建或改后命令。仍有 findings 就再修再测，每轮换新候选版本、提交、运行和评分原件，不用失败候选替换最初基线，不复用前轮证据。同计划、同判据、同负载与计价口径不变。旧版评估或改前回执没有 owner_action 仍可复核。历史裸包须由独立核验者从留存原件重新取证，缺失或过期就重测。

只有确实缺授权、独立核验者或可信原件等无法继续的硬阻碍才中止未通过的创建或改版。报告原单、当前版本、失败项、已查证据、阻碍和恢复位置，保留原基线。已有授权范围内能继续的步骤由原主直接完成。

## 共享活动引用

在现有编排数组 `plan.steps` 中，每项代表一个 Activity 实例，字段名沿用旧接口。实例的 `key` 在流程内唯一，`activity_key` 指向已冻结的共享只读定义，`input_mapping` 单独连线。未声明共享引用时沿用原规则。依赖、条件、输出路径和运行原件都按实例名区分。显式实例的原件用 `instance_key` 标识归属。

例如资格核验 `verify_stage` 和最终交付核验 `verify_final` 均引用 `verification`。前者传入资格目标、判断结果和独立依据，后者传入整单目标、交付及最终状态读回。每次按 order、delivery、readback、review 传原件指针，无语义复核时 review 传空串。结论变化会影响交付时重新读取关键来源，不能只凭旧回执推定仍然有效。仅 PASS 推进依赖，FAIL 修正差异，UNKNOWN 补证后按原单复查。

一份共享定义只交一份包。Workflow 在每处引用上确定要核对的上游交件、预期结果、独立证据来源和放行条件。阶段核验只查影响下一步决策的依据，最终核验对照原单目标和实际交付。两次允许沿用原单，各自必须取得独立读回。具体参数留在 Workflow，不写入共享定义。

例如五个业务 Activity 在资格判定后和清理后各引用一次 004，共七个 Activity 实例，只有一份核验定义。内部 Step 和动作前保护不计入活动数。在中央仓用 `workflow-authoring/tests/graph-instances.test.mjs`核对实际输入和阻断行为。

按业务风险在设计时插入关键决策核验和最终交付核验。一般字段检查、授权、幂等和额度保护仍由原活动完成，不因此逐项新增 Activity。已有终点核验不再重复创建。

## 核验位置与实跑证据

001 在组装或依赖图回放时读 `verification_plan`。普通读取保留原活动校验。计费、写入、发送须在动作前核查对象、授权和幂等状态。各业务终点核对实际交件和副作用。并行分支按活动实例名与位置核对，不按返回顺序配对。条件未命中的分支不执行，另用命中样本覆盖，不能把未执行记为成功。

每份受影响整单的评分输出携带 `verification_trace`。由独立核验者从冻结目录、实载包和隔离执行记录取证。仅有文档、计划、执行者自报或评分全绿，均不能证明调用了 004。

- `steps` 按该路径的执行顺序列出 key、action、end 和动作毫秒时间 at。事前冻结前三项，最后一步必须是终点。核对所有命中步骤和合同，禁止从已有回执反推应验范围。
- `binding` 从目录取 verification 的 activity_id、version_id、skill_id、version、revision、entry、contract_sha256、sha256。entry 为 `workflow-verification/scripts/local.mjs#runActivity`，两个摘要分别对应活动合同与入口文件。每次调用从实际加载位置另取同组字段。独立版本分别核对，无需与业务版本一致。
- `calls` 每个位置一份，含 key、stage（before 或 end）、核验完成时间 at、实载 binding、原件 packet 和完整 result。按[004](../workflow-verification/SKILL.md)核验同单同次同对象同版原件。预期与实际包含 workflow_id、pin、key、stage、action、fingerprint 和实际要核对的业务字段 value。fingerprint 对冻结步骤和 binding 取规范摘要，排除运行时间。先验通过才可执行，终点读回不得早于动作。
- 评估入口按[同一规则](../workflow-verification/scripts/trace.mjs)重算并核对每次结论。缺证时依据 workflow_id 查首次缺口，补真实原件；漏接则退修，结果未知只查账，不重放副作用。核验者负责原件来源，样例和局部回放不证明生产接入。

## 证据包

[隔离样例](tests/assessment.mjs)给出 JSON 形状。[整轮演练](tests/cycle.test.mjs)可用 `node --test tests/cycle.test.mjs` 复跑。样例中的评分和时间仅用于测试。实际验收按[独立交件](#独立交件)取得独立原件。样例不含可信身份。

1. current 含 plan、pin、packets。plan 冻结 id、batch、kind、target、owner、scope、contract、input_sha256、environment=isolated、max_age_ms 和 workflows。workflows 按使用方目录列全受影响流程 ID，流程自身也列入。pin 取实际 entry、不可变 version 和完整提交 revision。
2. packets 先放对象，再按 workflows 顺序各放一份整单评估的 [004](../workflow-verification/SKILL.md) 核验包。核对的是评分记录。id、object_id、phase 分别取原单、目标、版本。每次独立 run_id。output 包含 plan、pin、workflow_id（对象填 null）、独立评分原件 grade_ref 和 results。按冻结判据逐项填正常 normal、反例 wrong、缺证 missing、未见 unseen 是否达标。业务失败如实记 false，不能改写读回。评分记录本身无副作用。
3. plan.purpose 仅行为对照用 behavior。正式登记、降本、投产评估分别用 registration、cost、release，附 [inventory 整单清单](audit.md)，含 costs、execution。每个流程一份成本对照，workload、quality 对应 batch、contract，附 kind、target、candidate_pin，改后另附 baseline_pin。固定重复任务按[整段复用](audit.md#整段复用)在 plan、各流程成本计划和执行原件冻结同一 token_reduction_pct，禁止仅用 behavior 验收降本。核对脚本机会与实载调用。改后逐流程同价同负载比较旧新版正常复跑均价，均价须下降、质量不退步，禁止沿用旧流水。模拟不得证明生产收益。
4. created 加 change，含修订原件 ref、pin、完成时间 at（Unix 毫秒）。revised 加 change 和 baseline。baseline 为旧 current 加 receipt 字段，值为原评估输出全文。旧读回、回执、修订、新评估按时间依次核对。过期先补独立原件，禁止回填时间。
5. 有[纠正交接](../workflow-improvement/SKILL.md)时，plan.handoff 保留原输出，旧新版 version 用交接 base 和盲评 revision。原 route、sources、request_key、scope、retest 不变。改后在 change.review 放同一交接的 review 完整结果。仅在核验者受控原件的 change 内保留 bundle、grades 和 readbacks，分别取原私有盲包、独立评分及 blind 已核对的独立 004 读回数组。旧版两边均带盲包与评分时仍逐项比对。历史无结构交接仍走原回放，不能替代本轮证据。

evaluated 返回现状，ready_for_revision 只允许进入提案准备。findings 退修，invalid 补证，两者退出码 1。本地核验始终 applied=false、formal_release=false。回执、请求字段和旧待审记录均不能授予权限。只读评估与场景 33 到报告为止。
