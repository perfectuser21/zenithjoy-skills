# 交回前核对只读结果和回执样例

主 Agent 在每条退出路径收尾后都要在本轮工作目录写 `workflow-result.json`，包括受阻、未委派和归还未决。先将业务明细、实际覆盖与缺口、双锁归还凭据或未决原因另存为脱敏证据。受阻时写明保留的水位、待查窗口和下一步核验动作。`run-review` 单独交付。

按冻结的 `skill-deliveries-v1` 交一个六字段对象。主 Agent 对照原件重算活动 `evidence.review` 摘要，按 review 方法核实八项布尔值及其关联。回读落盘对象，逐项对照本轮身份、交件、状态和证据引用，再核宿主同单回执。五字段成功例即使通过格式检查也不能结单。独立核验者须将八项指标、授权对象与窗口、实际副作用和双锁归还逐一对照原件。草稿不算外发，sent=true 即使格式合法也不放行。涉及语义按上文独立复核，缺证不得报成功。

- `deliveries` 只收真实且核实完整的 `{"activity_key":"review","outputs":…}`，原样保留活动的 `outputs.Run.metrics`。活动证据另存，终态只用 `evidence[].ref` 引用。未委派、无完整交件或指标未知时交空数组，不能成功。归还未决仍保留已核交件。缺少或重复 review、空输出、额外顶层字段均退回核查。
- `task_id` 和 `run_id` 原样取自本轮冻结输入。
- `status` 按事实填写。唯一交件已核实、coverage_complete 为 true、目标达成且归还已核实才用 `completed`。已确认失败用 `failed`。覆盖、结果或归还仍有疑点用 `needs_review`，修正格式不改变业务状态。
- `summary` 为非空脱敏摘要，最多 2000 字符。
- `evidence` 最多 24 项，每项只能含 `ref`，值为非空的真实证据引用，最多 500 字符。禁止字符串数组。无证据填 `[]`，不得报成功。标识或证据缺失时报告缺口，禁止编造。

以下四行分别示范已归因回复且仅拟答、读取失败、同样已拟答但归还未决和断档致指标未知。只写符合本轮事实的一份，替换示意标识 T、R 和引用。

```jsonl
{"task_id":"T","run_id":"R","status":"completed","summary":"本人回复已归因，仅拟答。已覆盖授权窗口，双锁归还已核实。","evidence":[{"ref":"coverage.json"},{"ref":"review.json"}],"deliveries":[{"activity_key":"review","outputs":{"Run":{"metrics":{"replied":true,"consented_lead":false,"refused":false,"drafted":true,"attributed":true,"coverage_complete":true,"watermark_advanced":false,"sent":false}}}}]}
{"task_id":"T","run_id":"R","status":"failed","summary":"读取失败，双锁归还已核实。","evidence":[{"ref":"failure.json"}],"deliveries":[]}
{"task_id":"T","run_id":"R","status":"needs_review","summary":"本人回复已归因，仅拟答。本机锁归还未确认，保留中央租约，核查原动作。","evidence":[{"ref":"cleanup.json"},{"ref":"review.json"}],"deliveries":[{"activity_key":"review","outputs":{"Run":{"metrics":{"replied":true,"consented_lead":false,"refused":false,"drafted":true,"attributed":true,"coverage_complete":true,"watermark_advanced":false,"sent":false}}}}]}
{"task_id":"T","run_id":"R","status":"needs_review","summary":"覆盖断档，保留原水位，待补读缺页。","evidence":[{"ref":"gaps.json"}],"deliveries":[]}
```
