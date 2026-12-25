# 三个管理技能的本地 Eval

在固定提交的技能中心仓根目录执行。用 Node.js 22+，逐条检查测试名与断言，跳过项不算通过。001 使用内存中的 Brain 响应，002 的文本转换和 003 的脱敏历史样例在本机运行。都不提供生产运行、正式登记或人审证明。

- 001 运行 `node --test workflow-authoring/tests/self-update.test.mjs`
- 002 运行 `node --test --test-name-pattern='002 |独立活动|禁止自签|已知错误|语义判断|共享活动|升级活动' workflow-authoring/tests/authoring.test.mjs`
- 002 读回另跑 `node --test workflow-verification/tests/local.test.mjs`。002 和 003 均须拒绝只换陌生署名、缺原件、同文件和正文变更，恢复原件后分别为 PASS 和 pending_human_review。
- 003 运行 `node --test workflow-improvement/tests/improvement.test.mjs`

完整回归执行 `node --test workflow-authoring/tests/*.test.mjs workflow-verification/tests/*.test.mjs workflow-improvement/tests/*.test.mjs`。下表按行为定位断言，具体变体见各测试中的输入和期望。

| 情形 | 001 管理客户端 | 002 活动与执行清单 | 003 历史复盘与盲评 |
|---|---|---|---|
| 正常 | 按顺序提交六阶段，核对固定提交、形态、入口、输入映射、输出、写入数及交接 | 真实文本处理后验收，核对正常、错误、缺证三种结论和禁止启用 | 核对事件、回放原件、脱敏字段和旧错复现 |
| 错误 | 改版、换入口、换顺序、伪造目录或增加动作均不提交 | 交件或独立读回错误判 FAIL，验收拒绝 | 同指针换内容、评分错侧、同答异分均不通过 |
| 缺证 | 缺活动、证据或独立任务不得登记 | 缺读回判 UNKNOWN，缺共享脚本活动回执报缺口 | 缺历史原件不出盲包，漏评无效 |
| 边界 | 拒绝隔离标记、外部作用、自签及跨阶段登记 | 共享须匹配冻结合同，视觉和 AI 可无脚本，禁止触发未声明脚本 | 一次用户反馈可提案，单次普通事件不足，评审须独立 |
| 异常 | 登记后断线先查旧回执，错序读回不结单 | 运行异常或错误状态阻断 | 交件摘要变更、旧评分套用新包均拒绝 |
| 恢复 | 重交同一输出仅返回回执，核实有序活动后才结单 | 恢复正确原件后重验，清单消除缺口 | 补原件、新盲包重评通过仍待人工，禁止自动应用 |
