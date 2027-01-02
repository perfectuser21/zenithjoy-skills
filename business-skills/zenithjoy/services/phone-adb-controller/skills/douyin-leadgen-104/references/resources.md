# 委派前核对设备资源、写入和交件边界

主 Agent 读取 Worker 提供的 `workflow-run-input.json`，沿用本次 Task/run、冻结输入、截止和 `resources`。按活动表逐项启动子 Agent，显式指定 `fork_turns=none`，交对应 Skill 绝对路径、冻结输入路径、业务与清理截止、当前目标和前序真实交件。预检或发送受阻也要进入清理，只归还本轮可确认的资源。

按 `managed-device-assignment/v1` 交接同一设备与预检取得的中央租约和本机锁。业务步骤核对原单、授权、账号、额度与证据，缺工具交具体缺口。

发送未知只对账，不重发，未能确认交 `needs_review`。确认已发只补获授权的原单缺失回执。主 Agent 在必要 Activity 和收尾完成后提交 `workflow-result.json`，字段为原输入中的 `task_id`、`run_id`，以及 `status`、`summary`、`evidence`、`deliveries`。状态取 `completed`、`failed` 或 `needs_review`，已完成须引用独立读回的业务产物。

由获授权的子 Agent 执行业务写入。凭据仅限获授权的原生客户端进程内使用，不暴露连接串、密钥或原生异常。不调用业务服务。核验参数化读写范围绑定租户、公司、业务线及目标，要求提交回执与独立读回。

每个已完成的 Activity 在 `deliveries` 中交一项。`deliveries[].activity_key` 逐字取冻结合同 `activities[].key` 的短名，不带工作流前缀，不得用 `activity_ref`。`outputs` 为该 Activity Skill 实际交回、主 Agent 已核实的对象。合同允许的空对象也须有当轮证据，若最终接口要求非空则保留证据报待核，不伪造。按受信宿主的冻结范围逐项独立复核，禁止自行删减。活动 evidence 按对象和字段嵌套非空原件引用，终态只留 evidence[].ref。缺证或与宿主全量要求冲突时交 needs_review。交齐冻结合同的全部活动，且业务和收尾验收通过，才写 `completed`。失败或待核时只保留已核实的交件，在 `summary` 写明缺项；没有已核实的交件时写空数组。提交前核 `summary` 为 1–2000 字，`evidence` 最多 24 条，每项仅含非空 `ref`，每个引用最多 500 字。
