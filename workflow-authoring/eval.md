# 四项管理技能的本地评测

## 001–004 的基线与顺序

编号按 [--self-all](audit.md) 的四项职责索引。登记和调用仍用实际 workflow_id、activity_id、skill_id 和版本。004 是已有活动的简称，不建第四条流程，也不把 106 纳入本组。

| 编号与中央源 | 对照前先读什么 | 交付结果 |
|---|---|---|
| [001 工作流](SKILL.md) | 读原流程 UUID、定义、阶段和实际入口。[自更新用例](scripts/self-update.mjs)只覆盖 1.0.0 到 1.1.0 | 冻结请求、投入和整链验收，组装活动并读回终点 |
| [002 活动](../activity-authoring/SKILL.md) | 读原活动 key、合同、实现和使用方。共享时固定活动及版本 UUID 和摘要，版本随 spec | 交单项定义、样例、调用及独立读回，变更回到 001 复验连线 |
| [003 改进](../workflow-improvement/SKILL.md) | 读事件原件与出错时的 target、base。变更前 4.3.0 要求已有双版 | 首次纠正或同类重复先交研发，修订后独立盲评，按原单授权接续 |
| [004 核验](../workflow-verification/SKILL.md) | 读宿主和 verification 活动的实际绑定，[本地定义](../workflow-verification/scripts/local.mjs)为 2.6.1 | 对本次动作或交件给 PASS、FAIL 或 UNKNOWN |

本轮修改前的中央源为 `a580c3ee41c7b448e1c6b1e533a012580ecd38fa`。每轮另记当时主线、候选完整提交、发行、实际加载入口及版本。源码版本、登记版本、在用版本分列，未读到的保留未知。新建无旧版时用无技能对照。冻结同一请求、脱敏输入、工作量、环境、权限、模型计价和质量判据，在干净目录分别执行。先跑历史反例，再看正常与未见整单。

按[共享活动引用](cycle.md#共享活动引用)评估实例和定义。核对每个实例的输入映射、独立读回、依赖阻断和重复检查，按实际业务风险判断覆盖，不按核验次数打分。

运行时 001 按需调用 002 提供的活动，在关键动作前与终点用 004 核验。纠正从 003 开始，沿原反馈交给 001 或 002，回到 001 复验。研发 Evaluation 引用同一批有效原件对比两版、质量和整单费用，运行 Verification 只判本次结果。分别留结论，缺证只补缺项。盲评通过后沿原授权推进，更新后须从目标端读回原 ID、候选版本、入口和实际调用结果，关联原反馈复核，才能称已生效。

## 隔离验证

在固定提交的技能中心仓根目录执行。用 Node.js 22+，逐条检查测试名与断言，跳过项不算通过。001 使用内存中的 Brain 响应，002 的文本转换和 003 的脱敏历史样例在本机运行。都不提供生产运行、正式登记或人审证明。

整组验收按[管理技能自检](audit.md)运行 --self-all 并附两份独立原件。三项 --self 不能证明核验活动在场。用 `node --test --test-name-pattern="自检" workflow-authoring/tests/authoring.test.mjs` 复查兼容、缺件、错误标签和触发类型。

- 001 运行 `node --test workflow-authoring/tests/self-update.test.mjs`
- 002 运行 `node --test --test-name-pattern='002 |独立活动|禁止自签|已知错误|语义判断|共享活动|升级活动' workflow-authoring/tests/authoring.test.mjs`
- 通用核验自身及 002 读回运行 `node --test workflow-verification/tests/local.test.mjs`。固定时钟核对完整原件为 PASS，串单、异常和重复副作用为 FAIL，过期、自验、缺件为 UNKNOWN。语义复核必须绑定原件，真实 CLI 不得接受过期样例。002 和 003 均须拒绝只换陌生署名、缺原件、同文件和正文变更，恢复原件后分别为 PASS 和 verified。
- 003 运行 `node --test workflow-improvement/tests/improvement.test.mjs`

同版安装时，在中心仓根目录对 workflow-authoring、activity-authoring、workflow-improvement、workflow-verification 四个同级目录逐一执行 `git diff --exit-code HEAD -- "$name" && diff -qr "$name" "$INSTALL_ROOT/$name"`，确认固定提交、源码和安装内容一致。001 的组装依赖 002 和通用核验，002 有副作用的验收依赖通用核验，003 取原件依赖通用核验，通用核验的定义依赖 002。缺件或混版先恢复整组，禁止用只读草拟成功代替验收。

在固定提交运行 `python3 -m unittest discover -s skill-creator/scripts/tests -p test_management.py`，隔离安装后依次移除、恢复依赖。002 的单装与恢复另见 authoring.test.mjs 的“单装活动入口”。完整回归执行 `node --test workflow-authoring/tests/*.test.mjs workflow-verification/tests/*.test.mjs workflow-improvement/tests/*.test.mjs`。下表按行为定位断言，具体变体见各测试中的输入和期望。

| 情形 | 001 管理客户端 | 002 活动与执行清单 | 003 历史复盘与盲评 |
|---|---|---|---|
| 正常 | 按顺序提交六阶段，核对固定提交、形态、入口、输入映射、输出、写入数及交接 | 真实文本处理后验收，核对正常、错误、缺证三种结论和禁止启用 | 核对事件、回放原件、脱敏字段和旧错复现 |
| 错误 | 改版、换入口、换顺序、伪造目录或增加动作均不提交 | 交件或独立读回错误判 FAIL，验收拒绝 | 同指针换内容、评分错侧、同答异分均不通过 |
| 缺证 | 缺活动、证据或独立任务不得登记 | 缺读回判 UNKNOWN，缺共享脚本活动回执报缺口 | 缺历史原件不出盲包，漏评无效 |
| 边界 | 拒绝隔离标记、外部作用、自签及跨阶段登记 | 共享须匹配冻结合同，视觉和 AI 可无脚本，禁止触发未声明脚本 | 一次用户反馈可提案，单次普通事件不足，评审须独立 |
| 异常 | 登记后断线先查旧回执，错序读回不结单 | 运行异常或错误状态阻断 | 交件摘要变更、旧评分套用新包均拒绝 |
| 恢复 | 重交同一输出仅返回回执，核实有序活动后才结单 | 恢复正确原件后重验，清单消除缺口 | 补原件、新盲包重评通过后按原授权继续，缺权即停 |
