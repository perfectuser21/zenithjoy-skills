# 创建、评估与优化

主 Agent 先选操作，再选对象。点名业务活动时也先明确研发入口，例如「用 $workflow-authoring 操作 003 优化 102 评论采集 Activity」。只评现状就用「用 $workflow-authoring 操作 002 评估 102 评论采集 Activity」。不要启动采集。

操作号只用于本页和 [cycle.mjs](scripts/cycle.mjs)。保留[内部编号](eval.md)、原 ID 和历史路由。内部 002 仍编写活动，004 仍核验单次原件。

| 对象 kind | 操作 001 创建与 003 改版的负责人 | 操作 002 直接评估的原件 |
|---|---|---|
| Workflow | [工作流编写](SKILL.md)组装隔离草案 | 冻结阶段、连线、活动与 Agent 绑定、整单终点 |
| Activity | [活动编写](../activity-authoring/SKILL.md)起草合同 | key、合同、实现、独立样例和所有使用方 |
| Skill | [团队创建](../skill-creator/SKILL.md)修改中央源副本 | 触发、依赖、实际分发和独立对照 |
| Script | [开发](../dev/SKILL.md)在归属仓按原授权修改 | 参数、实载摘要、异常恢复、调用回执与宿主活动 |

## 按操作执行

在同版 workflow-authoring 目录用 Node.js 22+。主 Agent 冻结原单和受影响范围，取只读证据，按[回执复用](../workflow-verification/SKILL.md#回执复用)补缺。沿用[研发评估](../skill-evaluator/SKILL.md)的独立评分、四率和成本口径。无需安装独立 evaluator。只分发四个管理目录时按下方合同调用同版 004 和 audit，编写依赖缺失且无法取得时报告阻碍。禁止改原件、联网派单或自行发布。

- 001 先由表中负责人交隔离草案。拿到 change 和评估原件后运行创建命令。裸草案不能交审核。
- 002 从单个对象直接进入，只读汇总，不调用作者。没有使用方的独立对象也能评估。
- 003 先跑改前命令。已有同计划、同版本、未过期的 002 回执可直接引用。查 findings，获准试改后才交作者在隔离副本修订。保留旧包和回执，换新版本、提交与运行原件，复验每个受影响流程，再跑改后命令。未知结果先查原单，不重做业务动作。

## 独立交件

原主 Agent 选未参与编写的核验者，直接交给它冻结的任务、判据和版本。核验者在隔离环境实跑，按同一判据对照基线与候选，逐项核对交件、评分流水和独立读回。核不清就退回缺项。不要把作者提供的文件当作评分来源。

核验者直接向原主交回以下两项，沿用当前会话的独立 Agent 回执，保留身份和原单关联。

- 评分包 `--original`。JSON 的 `assessment` 是独立还原的完整评估，包括适用的基线和修订。`grades` 从核验者实测流水单独汇出。每个对象和受影响流程的每次运行各一条，包含 `run_id`、`actor`（实际交件评分者）、`grade_ref` 和完整 `results`。改后连同旧版逐项提供。引用只作标识，禁止按待验包提供的地址取文件。
- 同一评分包原始字节的 SHA-256。原主从核验者的直接消息取摘要并仅传给本次命令。不得从待验材料取摘要、现场重算替代，或把样例用于验收。摘要只能核实内容未换，来源身份由原主核对。两者无法独立确认时补证，禁止交审。

```bash
CECELIA_VERIFIER_SHA256="$CREATED_SHA" node scripts/cycle.mjs 001 created.json --original "$TRUSTED_CREATED"
CECELIA_VERIFIER_SHA256="$CURRENT_SHA" node scripts/cycle.mjs 002 current.json --original "$TRUSTED_CURRENT"
CECELIA_VERIFIER_SHA256="$CURRENT_SHA" node scripts/cycle.mjs 003 current.json --original "$TRUSTED_CURRENT" > before.json
CECELIA_VERIFIER_SHA256="$REVISED_SHA" node scripts/cycle.mjs 003 revised.json --original "$TRUSTED_REVISED"
```

## 原主 Agent 跟进

原主 Agent 每次读取 status 和 owner_action，退出码 1 也要读取。CLI 仅给出下一步，原主负责执行，不能等调用者催促或把复评交给作者。

| owner_action | 原主当轮动作 |
|---|---|
| report | 002 只报现状、缺陷或缺证，至此结束，不试改。 |
| revise_and_retest | 003 改前 ready_for_revision 或 001、003 的 findings，按原授权和缺口交作者隔离修订，接着独立复评。复跑均价未下降（reuse_cost）或质量退步（reuse_quality）必须退修。 |
| repair_evidence_and_recheck | 001、003 的 invalid 先查原因，证据有缺口就补独立证据、复跑同一阶段。核实为真实不达标时转退修，保留失败记录。结果未知只查原单与流水，禁止重放业务动作、修改评分或用补证掩盖真实失败。 |
| submit_for_review | pending_human_review 才交人工。behavior 只证明行为对照，不能宣称已上岗或已降本。 |

每次修订完成，原主立即召唤独立核验者，从原单与实际候选原件盲测对象及全部受影响整单，另行提供独立 --original。原主拿到新包就复跑同单 001 创建命令或 003 改后命令。仍有 findings 就再修再测，每轮换新候选版本、提交、运行和评分原件，不用失败候选替换最初基线，不复用前轮证据。同计划、同判据、同负载与计价口径不变。旧版 002 或改前 003 回执没有 owner_action 仍可复核。历史裸包须由独立核验者从留存原件重新取证，缺失或过期就重测。

只有确实缺授权、独立核验者或可信原件等无法继续的硬阻碍才中止未通过的 001、003。报告原单、当前版本、失败项、已查证据、阻碍和恢复位置，保留原基线。已有授权范围内能继续的步骤由原主直接完成。

## 证据包

[隔离样例](tests/assessment.mjs)给出 JSON 形状。[整轮演练](tests/cycle.test.mjs)可用 `node --test tests/cycle.test.mjs` 复跑。样例中的评分和时间仅用于测试。实际验收按[独立交件](#独立交件)取得评分包。样例不含可信身份。

1. current 含 plan、pin、packets。plan 冻结 id、batch、kind、target、owner、scope、contract、input_sha256、environment=isolated、max_age_ms 和 workflows。workflows 按使用方目录列全受影响流程 ID，流程自身也列入。pin 取实际 entry、不可变 version 和完整提交 revision。
2. packets 先放对象，再按 workflows 顺序各放一份整单评估的 [004](../workflow-verification/SKILL.md) 核验包。核对的是评分记录。id、object_id、phase 分别取原单、目标、版本。每次独立 run_id。output 包含 plan、pin、workflow_id（对象填 null）、独立评分原件 grade_ref 和 results。按冻结判据逐项填正常 normal、反例 wrong、缺证 missing、未见 unseen 是否达标。业务失败如实记 false，不能改写读回。评分记录本身无副作用。
3. plan.purpose 仅行为对照用 behavior。正式登记、降本、投产评估分别用 registration、cost、release，附 [inventory 整单清单](audit.md)，含 costs、execution。每个流程一份成本对照，workload、quality 对应 batch、contract，附 kind、target、candidate_pin，改后另附 baseline_pin。核对脚本机会与实载调用。改后逐流程同价同负载比较旧新版正常复跑均价，均价须下降、质量不退步，禁止沿用旧流水。模拟不得证明生产收益。
4. created 加 change，含修订原件 ref、pin、完成时间 at（Unix 毫秒）。revised 加 change 和 baseline。baseline 为旧 current 加 receipt 字段，值为原评估输出全文。旧读回、回执、修订、新评估按时间依次核对。过期先补独立原件，禁止回填时间。
5. 有[纠正交接](../workflow-improvement/SKILL.md)时，plan.handoff 保留原输出，旧新版 version 用交接 base 和盲评 revision。原 route、sources、request_key、scope、retest 不变。改后在 change.review 放同一交接的 review 完整结果，change.bundle 和 change.grades 放原私有盲包与评分，受控保存。历史无结构交接仍走原回放，不能替代本轮证据。

evaluated 返回现状，ready_for_revision 只允许进入提案准备。findings 退修，invalid 补证，两者退出码 1。只有 pending_human_review 可交人工。所有输出均不应用、不批准。正式变更仍须另获授权，走原登记、发布和终点读回。
