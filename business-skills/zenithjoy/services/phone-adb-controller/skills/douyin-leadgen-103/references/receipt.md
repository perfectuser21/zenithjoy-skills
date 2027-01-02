# 交回前核对完整交件与容量

每个已完成且有非空输出的 Activity 在 `deliveries` 中交一项。`deliveries[].activity_key` 逐字取冻结合同 `activities[].key` 的短名，不带工作流前缀，不得用 `activity_ref`。`outputs` 为该 Activity Skill 实际交回、主 Agent 已核实的对象。按 scoring 和 mark_leads 的合同逐项核对数组字段，已核实的合法空数组与空输出对象分开处理。缺证只引用真实原件，不补造字段。只有交件覆盖本次合同的全部 Activity，且业务和收尾验收通过，才写 `completed`。空 `outputs` 不进入 `deliveries`，缺项不得报成功。失败或待核时只保留已核实的非空交件，每项仅含 `activity_key` 和 `outputs`，活动证据另存并引用。没有可交项则交 `deliveries: []`。在 `summary` 写明缺项。提交前核 `summary` 为 1–2000 字，`evidence` 最多 24 条，每项仅含非空 `ref`，每个引用最多 500 字。

提交前核对整份 `workflow-result.json` 最终 UTF-8 字节数，含所有活动和证据，最多 32768 字节。使用精简交件，按评论 ID 关联原评分、线索和配送状态。完整公司档案、原始材料与外部响应留在业务库和本轮受控原件中，通过记录主键、摘要和原件引用复核。即使只有一个评论也不要直接复制整行。

超限时只重排交件，合并重复引用和共享政策信息，重新核对字节数、逐条身份与结果。不得重跑业务、截断 JSON 或丢弃必要证据。如果合同必需字段仍放不下，保留完整交件原件，提交限内的 `needs_review`，注明缺项和原件引用，不把不完整的活动算作完成。

供下游 Workflow 使用的共享交件来自 `mark_leads`，按其 Activity Skill 交 `Comment、Lead、RecipientQualification、OutreachBridgeIntent`。保留后续比对所需的真实业务字段、记录 ID 和证据摘要。下游仍从本公司业务库读回相同记录并核原运行，缺失或不一致时保持受阻。不要把截图原件、大段原始页面或凭据放入交件。
