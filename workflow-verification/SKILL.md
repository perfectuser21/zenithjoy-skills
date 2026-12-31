---
name: workflow-verification
metadata:
  version: "2.6.1"
  changelog:
    - "2.6.1 终点交件须在对应动作之后。"
    - "2.6.0 共用核验位置推导和实跑回执复核。"
    - "2.5.0 核对整段调用证据和漏跑动作。"
    - "2.4.0 共享时效检查，明确同次核验回执的复用范围。"
    - "2.3.0 区分语义缺证和已证实的差异。"
    - "2.2.0 对齐活动定义版本，先核硬条件再审语义。"
    - "2.1.0 增加研发期整单成本独立核验。"
description: 创建工作流时引用通用 verification 活动，或按原单独立核对关键动作和终点的实际交件、读回、时效与副作用。单次运行的语义复核沿用 run-verify。
---

仅核验一次交件时直接按原单核验，不启动研发。只有请求研发或改进能力本身时才按[研发场景](../workflow-authoring/cycle.md#研发场景)选路，已有计划沿用原单。

# 通用核验活动

研发复评从[原单冻结与恢复](../workflow-authoring/cycle.md#原单冻结与恢复)取独立步骤和绑定，不能只核对回执内部一致性。

通用核验是宿主流程的只读活动（mixed / package）。高成本或写入前、交付终点由主 Agent 安排。先查共享目录，引用同版活动的冻结 ID 和摘要。缺登记或执行支持只交草稿和缺口。不重发、不补做，不另造业务 Checker。

先查授权、对象、交件、副作用和独立原件，再按需审语义。脚本返回成功但目标对象错误判 FAIL，只有执行者截图且无独立读回判 UNKNOWN。语义好评不能抵消差异或补齐缺证。修复后另取新鲜原件，按原单重验。

原单要求整段复用时，核对 Agent 发起记录、同次调用覆盖的有序动作和终点原件。仅有控件树无法证明已筛完一屏。已证实漏跑判 FAIL，缺证判 UNKNOWN，交 Agent 查证修复后复验。整单降幅另交研发评估。

按[共享活动引用](../workflow-authoring/cycle.md#共享活动引用)接收本实例的原件指针。由宿主按实例记录输入、交件和读回。即使输入相同，也不能用另一实例的独立读回替代本次证据。004 只判断传入范围，不自行扩大范围或安排后续活动。

按动作时间核对终点交件，再核对独立读回。核验位置及研发时的实跑回执按[统一规则](../workflow-authoring/cycle.md#核验位置与实跑证据)核对。

本活动只判本次交件。[研发评估](../skill-evaluator/SKILL.md)另核整单成本和复用，运行时不加载评测流程。

## 回执复用

004 是[四项基线](../workflow-authoring/eval.md)中的核验活动，单次核验不选 factory 场景。纠正复验沿原反馈引用保留本次独立读回。恢复当次交件后仍须由研发评估按[改写后的新单](../workflow-authoring/audit.md#改写后的新单)另核新版复用。

先按原单决定验收范围。只改文案且不改变行为、权限、交件或登记时，只核受影响的自然请求、对照结果和反例，不启动无关整链或成本评测。改变流程行为须核受影响的连线和整单终点。正式登记、成本优化或投产评估（含可脚本化流程）须按[执行清单](../workflow-authoring/audit.md)核对整单复跑、异常演练与成本，缺证、未降本或质量退步均停验。

同一轮独立读回已包含逐项判据、交件者和评分引用时，[研发评估](../workflow-authoring/cycle.md#独立交件)直接核对这些原件。缺项、过期或版本变化须补验。

001 冻结请求、样例、判据和适用项，统一组织整链。002 交单项原件，Creator 补受影响的对照，Evaluator 汇总独立评分，003 复用同轮结果。未见样例参与调参后须换新。复用单项不免除连线、整单终点和独立验收。

交件涉及整链时，逐步比对冻结活动、实际 Agent 和调用原件。样例、隔离复跑、生产读回分别下结论，禁止跨环境沿用。

从受信上游读回独立核验回执与原件。逐次将调用原件的实际输入摘要和实际实现版本与冻结计划比对，核对实载内容摘要、执行入口及原始交件。仅看目录 show 结果或声明版本不足以证明调用。缺调用原件报 UNKNOWN，错版或错输入判 FAIL。仅当原单、批次、对象、阶段、合同和实现版本、授权范围及全部证据（含复核）一致，身份独立且读回仍有效时，引用原结论和指针。摘要只校验内容，不能证明签发人。拒绝包内自报的结果。FAIL 用于定位差错，UNKNOWN 只补证，均不可放行。换版、换阶段或原件变动须按当前范围重新核验，禁止重做业务动作。

## 取证

发布后按[从研发到交付](../workflow-authoring/cycle.md#从研发到交付)逐端核对授权原单、实际交件和独立读回。业务发布核对本批 publish/end 的完整 pin 和副作用。确认本次发布晚于复评及独立新例的读回，运行编号和原件引用不得沿用评估材料。管理技能同步由独立核验者在目标端按[合并后同步](../skill-creator/SKILL.md#管理入口合并后同步)追加 `--observe`，核对冻结的版本、六处入口和原判据复跑结果。禁止用合并记录或预发结果代验。将结论和原件指针交原主补证、退修复评或结单，004 不执行发布。

1. 从业务方原单取验收标准、授权对象和副作用清单。核对运行身份、固定版本和阶段。动作前核对拟执行参数及实际前置状态，此时副作用应为空。终点检查实际结果。由独立验证者从获准的只读来源查原件，检查错对象、重复和额外动作。禁止跟随交件中的任意链接或把执行者自报、同源镜像当作读回。
2. 使用[原单](examples/order.json)、[交件](examples/delivery.json)、[读回](examples/readback.json)三份 JSON。id、run_id、object_id、phase 分别是单号、执行批次、对象和活动阶段。actor、source、ref 使用核实后的规范身份、真实上游和原件指针，各自互异。via 是原单指定的独立读回来源。at 是各原件发生时刻的 Unix 毫秒值，max_age_ms 是业务允许的读回最大年龄。异常标 anomaly=true。
3. expected 和 output 是同口径、非空的可观察字段，逐字段精确相等。side_effects 是按发生顺序排列的动作和对象标识，保留重复，无则显式给空数组。使用可无损表达的 JSON，长编号和精确金额用字符串。程序无法认证来源、身份、授权、清单完整性或语义。未核实就撤下可疑证据，按缺证处理。
4. 合同或权威原单要求判断内容、意图等语义时，原单设 semantic=true，禁止降级。两者都明确只比可观察事实时设 false，省去 review。先运行 verify 获取 evidence_sha256。由独立人员用 [run-verify](../run-verify/SKILL.md) 查原件，逐条核对原单和技能成功标准。保留原始 JSON，另在副本顶层附其签发的 actor、source、ref 和该摘要作为 review。任何原件变化都重新判断。没有结构化目标时沿用原语义复核，不得伪造字段取得 PASS。

由受信核验者从原单指定的只读上游另行导出完整读回 JSON，保存在受控目录。核实实际身份后由核验者指定 `$TRUSTED_READBACK`，禁止从待验包取路径、复制待验件或共用文件。程序比对解析后的全部字段，拒绝同文件及其软硬链接。文件不同不能证明来源独立，若提交者能控制两份输入，停止验收。

只在需要语义判断时取一次绑定的复核。二值 fail 中，只有缺证的 unknown（可并存 pass）记 UNKNOWN，按 missing 和 basis 补证。实错、越权、断言冲突、总评与断言或声明一致性字段矛盾均判 FAIL。旧件未区分证据冲突时由核验人查原件，禁止把冲突当缺证。

## 调用

从同一发行中心仓根目录用 Node.js 22+ 运行。definition 参数依次为真实技能 UUID、固定源提交、设计人和目录快照指针。交由[活动入口](../activity-authoring/SKILL.md)独立验收定义，再由[工作流入口](../workflow-authoring/SKILL.md)组装试跑。

```bash
node workflow-verification/scripts/local.mjs definition "$SKILL_ID" "$REVISION" "$AUTHOR" "$CATALOG_REF" > spec.json
node activity-authoring/scripts/activity.mjs draft spec.json
node workflow-verification/scripts/local.mjs verify order.json delivery.json readback.json --original "$TRUSTED_READBACK"
node workflow-verification/scripts/local.mjs verify order.json delivery.json readback.json review.json --original "$TRUSTED_READBACK"
node --test workflow-verification/tests/local.test.mjs
```

[入口模块](scripts/local.mjs)的 runActivity(input, fetchOriginal) 接收四个字符串指针 order、delivery、readback、review。无需复核时 review 传空串。由受信调用方按角色和指针实现只读 fetchOriginal(role, ref)，不接受外部任意路径。直接调用 verify(packet, now, original) 时第三参传独立取得的完整读回。缺件或全文不一致记入 missing，已有业务差异仍判 FAIL。[输出样例](examples/result.json)对应历史样例在 1700000003000 毫秒的回放，今天直接跑会过期。

只在 verdict=PASS 时继续。FAIL 停止并核对 differences，UNKNOWN 按 missing 补证，均退出非零。保留 refs 和摘要，命令或文件无效时先纠正输入。模拟不代表上线。反复误判或收到纠正时交主管按[持续改进](../workflow-improvement/SKILL.md)复盘。

仅研发或改版时用 `$zj-skill-creator` 做[同版依赖与本地评测](../workflow-authoring/eval.md)。业务运行不加载创建技能。
