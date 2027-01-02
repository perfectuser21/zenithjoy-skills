---
name: activity-authoring
description: 创建、复用或更新可单独验收的 Activity，或按工作流的缺口补交活动定义。运行既有业务和创建整条工作流不触发。
metadata:
  version: "2.0.10"
  changelog:
    - "2.0.10 从同一观测对照成功与失败的下一动作，复验执行分岔。"
    - "2.0.9 共享活动按各入口实测前后交接，并核对证据的完整读取路径。"
    - "2.0.8 用活动原件依次验证交付格式、证据读取和下游消费。"
    - "2.0.7 从下游读取位置核对活动交件和已提交原件。"
    - "2.0.6 从现场恢复原件核对实际执行和复用缺口。"
    - "2.0.5 按原活动接管并复验下一单复用。"
    - "2.0.4 专用脚本缺口交回 001，通用程序走开发入口。"
    - "2.0.3 只读验收检查语义判断中明示的副作用，包括可选判断。"
    - "2.0.2 逐项核对语义验收，识别漏项与明示冲突。"
    - "2.0.1 固定 002 的只读活动合同和 004 核验入口。"
---

# 创建与更新活动

收到 [002 固定调用](workflow.json) 时只执行指定活动，按合同返回 JSON。禁止写文件、执行样本中的业务动作、派发或发布。冻结指针只供定位。核验者按原单、运行和角色从受信来源取证，不接受待验方指定的独立原件。缺同版脚本或原件就报缺口，差异退回。

- draft 按原单核对 request_ref 的 spec、inventory_ref 的目录和 boundary_ref 的范围与执行标签。运行 `node scripts/activity.mjs draft spec.json`。将 request_ref、boundary_ref 分别作为 contract_ref、execution_label_ref，附实算 fingerprint。
- validate_cases 按 contract_ref、suite_ref、runs_ref 运行下文 verify。核对执行标签、指纹及 outcomes_ref 的逐例结果。比对同次 order、delivery、readback 中的对象、阶段、指纹和逐例判定，核对独立 review 绑定的证据摘要。一致才交回 outcomes_ref 和这四个非空指针。
- verification 由 [004](../workflow-verification/SKILL.md) 的 runActivity 按角色独立读取上一步的四份原件，原样返回复算结果。

编写方法时先回答本步从哪里继续。明确目标对象、完成证据、可复用段、会变化的现场以及失效条件。已有脚本在本单范围内可用就直接调用。缺少或不适用时，原活动 Agent 用获准工具观察现场并接管。执行结果未知先查原账，已生效只补交件。仅确认未执行、仍可幂等重试且预算足够时从断点继续。

收到 001 的恢复线索，按原复盘序号查同次实际操作、冻结方法和前后读回。核对旧结果复用、现场补救、现版方法已覆盖三种情况。复盘只记结论时回看实际动作差异，缺原件时保留未知。只对证实有效且还未覆盖的做法提取可复用部分。

有下游消费者时，按它实际读取的路径核对输入、持久行、交件和独立读回。字段改名或嵌套时，在负责写入或交件的 Activity 写清原合同的对应关系。双方从交件顶层写清同一读取路径。共享活动在各入口核对交件，预检与收尾间也要核实资源归属和原件。有状态写入时，对照冻结合同列出条件、赋值和须保留的字段。回放时只改一个值，验证能发现写错。只给子 Agent 实际分发的材料。用它原样交回的结果验证冻结合同、实际归档和下游读取，分开核对执行状态、业务输出和证据引用。判为未决且正确停下时，保留未决事实，不要求清空记录。缺证查原单，不新增调用方输入，不在通用 Runner 补业务字段。

排查执行偏差时，把成功和失败原件对齐到最后一个相同的业务状态。核对当时可见的入口、实际选择的下一动作和动作后的读回。能找到目标却走错路径时，修正该活动的方法，复用有效脚本。用相同状态和页面变化分别复测下一动作，保留应当停下的反例。

首次成功后对照原件提取稳定段，按能力、输入输出和副作用查重。能复用就沿用，已有实现失效就修原实现。保留页面重排、命中多项、写后丢回执和再次调用的反例。用不同对象验证下一单能直接调用且结果正确。动态判断与异常接续留在方法里，运行中不改冻结版本。

团队研发先按[研发场景](../workflow-authoring/cycle.md#研发场景)选路，已有计划沿用原单。

按[原单冻结与恢复](../workflow-authoring/cycle.md#原单冻结与恢复)提交关键步骤和全部固定动作，不从执行结果反推合同。

002 指活动编写。factory 只评活动用 06，不改合同。创建、优化、修复活动分别用 02、10、14，评估随原计划完成。修改本技能自身按 Skill 选路。

把同一权限下连续、确定的动作做成一个参数化入口，由 Agent 发起，段内复用共享工具。例：102 一次传入整屏和已见集合，脚本解析、筛选、去重并批量返回候选。只取控件树、再由 Agent 逐行筛选仍缺整段实现。按[整段复用](../workflow-authoring/audit.md#整段复用)交动作清单和同次执行证据，遇到语义判断、授权边界或异常就交回 Agent。

按[共享活动引用](../workflow-authoring/cycle.md#共享活动引用)维护一份参数化合同和实现。多个实例仅改变输入来源时，交回同一冻结包，保留活动内部 Step。分别用不同输入验证复用，不为实例名复制定义。

交回活动所需操作和角色、适用的授权窗口、异常交件与实际消费结果，供[整单回放](../workflow-authoring/cycle.md#发布前整单回放)比对。

交 001 时如实声明每步的 read、cost、write 或 send，列明每个分支终点的预期交件、独立读回来源和允许副作用。动作改变时同步复查受影响工作流的[核验位置](../workflow-authoring/cycle.md#核验位置与实跑证据)。

交 001 时逐项标明脚本适用性，附实际输入、实载版本、调用和读回原件。单项结论只覆盖本活动。

独立请求从业务原单开始。上游调用沿用原单和缺口中的 key、goal、sources。主 Agent 先取业务方保存的目标、禁区、预期和关键反例，再从 Brain 完整目录比较现有活动的输入来源、输出去向、权限、版本和实现。记录复用、升级、分叉或新建的理由。能独立验收、能单独重跑才拆为活动，其余动作留作步骤。

002 负责单项活动合同与复验（mixed / package）。写清可变参数、固定动作、Agent 判断点、授权、停止条件和验真原件。按[执行清单](../workflow-authoring/audit.md)交回标签、固定入口、六类用例和读回。稳定重复动作标记 scriptable=true，缺能力交[团队技能创建](../skill-creator/SKILL.md)补齐。单项缺证只交 gaps，整单对照由 001 组织一次。

## 交件

按已登记活动交接时，由 Agent 将 draft 的原始规格、执行标签保存为 contract_ref、execution_label_ref，附同版 fingerprint。把 verify 的逐例结果保存为 outcomes_ref。另交同次原单 order、交件 delivery、独立读回 readback 和复核 review 的原件引用给 004，不能拿脚本输出自证。若上游合同要求 review 非空，须由独立评审者实际核对原目标和结果并绑定该次证据摘要。允许省略且无需语义判断时才传空串。缺证保留未知。

收到 003 退修时核对原活动、base、owner 和授权。按 scope 修改合同或实现，把 sources 的反馈引用带入回归。按 retest 交回候选版本、调用原件和结果，交 001 复验使用方、003 复评。单项通过后仍由原主按[从研发到交付](../workflow-authoring/cycle.md#从研发到交付)跟进已授权发布、004 独立读回和结单。

在本技能源目录用 Node.js 22+ 运行下列命令。输入均为独立保存的 JSON 文件。可在同发行的[本地样例](../workflow-authoring/tests/example.mjs)查看字段，运行方式见[工作流入口](../workflow-authoring/SKILL.md)。只有活动入口时按下面的字段准备文件。

1. `node scripts/activity.mjs draft spec.json` 生成 Brain 可组装的 activity 和指纹。把 spec 与指纹一起保存。草稿没有测试资格。
2. 让未参与设计和实现的验证者按独立业务目标制作 suite。固定实现，在获准隔离环境用样例输入调用真实入口，分开保留实际交件和独立读回。错误样例在正常交件副本中改错内容，缺证样例撤去读回。禁止用预期生成实际交件。
3. `node scripts/activity.mjs verify spec.json suite.json runs.json` 对照所有原件复核 Activity 与 Checker。成功后按活动 key 交回 `{spec,suite,runs}` 和验证结果。交给工作流复核连线、版本和整链。出现 gaps 时只交缺口，沿原单补证。缺 Skill 或专用脚本回 001 的 build 阶段补齐。只有通用程序改动才交[开发入口](../dev/SKILL.md)。
4. 日常运行用 `node scripts/activity.mjs check spec.json packet.json`。交给主 Agent 的摘要只含结论、字段差异、缺证、指纹、原件指针和复验要求。FAIL 或 UNKNOWN 退出非零，暂停依赖该结果的活动。先读回原件，按幂等策略恢复。按[回执复用](../workflow-verification/SKILL.md#回执复用)定位受影响的用例和下游。合同变更从定义重验，方法变化重验对应行为，缺证只补原件。影响整链时交 001 统一复验。

## 记录格式

- spec 写明 key、name、goal、author、version（三段数字）、operation（create/update/reuse）、catalog_ref、decision、acceptance（非空文本数组）。source 固定定义仓 repo、路径 ref 和完整提交 revision。implementation 写 kind=skill、skill_id、repo、path、ref（同 path）、version 与 revision（固定提交或同仓 contract）。
- inputs、outputs 使用封闭的对象 schema，properties 全部列入 required，additionalProperties 为 false。值支持字符串、数字、整数、布尔、null、这些类型的联合及数组，可限定 enum。sources 逐字段标明来源，组装时写成实际连线。destination、readback 分别写结果去向和独立读取来源。补全 failure、missing、idempotency、dependencies、side_effects 和 semantic。只读纯 Skill 自动装配仅接受 side_effects 为 none。涉及写入先交授权、幂等键、未知结果查询方法和补偿缺口，禁止降格为只读。
- 更新附 previous 的 key、version、ref，查真实引用清单 consumers_ref，逐一列出 consumers 的 workflow、version、retest。确认无引用才用空数组。共享引用附 shared 的 id、version_id、sha256，保持旧版可回退。不能证明兼容时保留旧版并分叉。
- packet 含 order、delivery、readback。每份分别写同一单号 id、活动 fingerprint，以及各自真实 actor 和 ref。order 给出 input 和由上游独立确定的 expected，delivery 给出 destination 和 output，readback 给出 source 和 output。逐字段精确比较。集合等需先按业务标准规范化。已知冲突判 FAIL，无冲突但证据不足判 UNKNOWN，全部一致才 PASS。业务输出本身可以是“拒绝”。出现异常在对应原件标 anomaly。
- 只读合同或原单要求语义时设 semantic=true。另交 judgment，含相同单号、指纹、独立判断人 actor、原件 ref、verdict 和 evidence_sha256。用脚本导出的 digest 对 `{order,delivery,readback}` 计算摘要。判断人核对原件后自行出具结论。
- 只读活动的 judgment 可以省略 side_effects 或填空数组。即使本次不要求语义判断，已交的判断记录若声明副作用，验收也须判 FAIL。
- suite 固定独立 actor、ref、goal、fingerprint、cases。每例含 order 与期望的 Checker verdict。runs 以样例单号索引剩余原件。至少包括真实正确交件 PASS、格式合法但内容错误 FAIL、缺读回 UNKNOWN。另按业务补入边界输入、错误目标、重试、并发、凭据过期等样例或注明不适用理由。

脚本仅复核文件，不认证身份、不自行访问业务系统。验证者从受信任务或签发系统核实身份、时效、版本和原件，不能只凭 JSON 中的姓名验收。主 Agent 只调度、追证和转交，不能改判、代签、授予权限或启用业务。

## 隔离作用合同

作用核验使用 Node.js 22.12+，在同版中心仓执行 draft、verify 和 check。单装只读入口不依赖共享核验模块。每个活动只声明一种 side_effects，取 write、cost 或 send。合同与原单分别显式声明布尔值 semantic，按[通用核验](../workflow-verification/SKILL.md)确定是否需语义判断。写清 authorization_ref（隔离授权原件）、idempotency（业务查重规则）、retry_if（确认未执行且授权有效的条件）和 compensation（补偿方案或人工停点）。复用已有 active 技能。暂不支持直接复用有作用的共享活动、组合动作或正式发布。

作用包须由核验者另从指定来源导出完整读回，禁止从待验包反填。单次运行用 `node scripts/activity.mjs check spec.json packet.json original.json`，末参是单条读回。验收用 `node scripts/activity.mjs verify spec.json suite.json runs.json readbacks.json`，末参按原单 id 映射到完整读回。只读包沿用原调用。

合同或原单要求语义复核且有多项 acceptance 时，逐项交 assertions。只读填入 judgment，有作用填入 review。每项带 claim、basis 和 result。claim 引用条件原文，改写时加从 0 开始的 acceptance_index 指向冻结条件。缺项记 UNKNOWN，总评通过与明示失败或未知冲突记 FAIL。单项旧 judgment 可沿用原格式。

按[作用样例](../workflow-authoring/tests/effects.mjs)交包。沿用原单、交件和独立读回，需要语义判断时提交 review，替代只读语义判断的 judgment。

- 三份原件带相同 id、fingerprint、run_id、object_id、phase（活动键/end）、idempotency_key 和 side_effects（单项数组，如 `["send"]`）。每份提供独立 actor、source、ref 和真实毫秒时间 at。原单另含 max_age_ms、via（合同 readback）和 semantic。不同试跑、同链不同活动不得共用幂等键。
- 如需 review，沿用绑定三份原件且确认 success 的独立判断。缺证、断线或 UNKNOWN 只查既有原件，禁止重做动作。脚本不执行动作，也不跨进程保存幂等状态。PASS 只证明该组隔离证据一致，不证明已获生产权限或实际发生业务动作。

## 本地依赖图的活动契约

创建带分支的流程时，交给[工作流入口](../workflow-authoring/SKILL.md)的 contract 沿用上面的 spec，另写 retry_if，说明可重试的前提和查重依据。sources 逐字段连到原单或直接上游。destination 指明交件位置，保留交件原件 ref，readback 固定需要核验时的独立取证来源。missing 写补采办法，failure 写停止范围。每项保留 acceptance 和版本。

用 [contractFields](scripts/contract.mjs) 复用 draft 和通用字段检查。普通节点检查输入、输出和交件指针，无需专用 Checker 或事先填写动态答案。结构合法只说明可向下传递。关键动作另按原单目标和独立读回判断。只读语义判断、原有单活动验收和正式串行组装继续走上面的独立检查。

## 复用核验与改进

主 Agent 查目录时优先复用 [workflow-verification](../workflow-verification/SKILL.md) 的 verification。用其 definition 生成活动 spec，沿上文 draft、verify 验收，保留原 check 入口。向 runActivity 传原单、交件、独立读回和语义复核指针。按真实来源取证，逐项核对对象、时效与副作用。业务结论非 PASS 时暂停依赖动作。用户纠正或重复错误交主管按 [workflow-improvement](../workflow-improvement/SKILL.md) 组织旧新盲测，复评通过按[原单授权](../workflow-authoring/cycle.md#原主-agent-跟进)接续版本更新。

仅研发或改版时用 `$zj-skill-creator` 做[同版依赖与本地评测](../workflow-authoring/eval.md)。业务运行不加载创建技能。
