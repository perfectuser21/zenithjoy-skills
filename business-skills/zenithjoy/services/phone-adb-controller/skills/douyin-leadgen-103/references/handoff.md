# 选取输入前核对上游消费条件

普通103默认队列仍要求评论所属视频已核资格且状态为“评论已采”。`collect_partial`只表示部分评论已提交，不证明身份完整或视频已采尽，也不会自动进入默认评分队列。

受管合同 `business.scope.input_mode=committed_partial_ids` 仅接冻结的单个评论 ID 及对应来源。上游已有多条核实结果也不扩大指定范围。原文或身份待核的 ID 不得混入。

普通 API 显式交接 `committed_partial_ids` 精确评论 ID 清单（1～50 条，`source_run=null`）时，逐项核原 102 来源、同视频配对、账号、冻结身份与政策版本。只收已提交且已核实的评论，不要求整批完成，不改视频状态或租约。

对上述精确 ID，采集时的 `observed` 仅表示原件已留存。由 scoring 子 Agent 在评分前依据原件出具独立核验回执，主 Agent 对照原件及冻结范围复核后才接受交件。保留采集原值，禁止仅凭状态、文件名或摘要认定身份。若冻结合同明确要求持久化的 verified 字段，则本轮回执不可替代。

正式102采样仍须明确指定其102 `source_run`，并核对该run合格的reconciliation、完整spans及qualification/collection精确交接；普通API显式交接不能替代这些正式凭证。未完成或失败来源不能靠改状态放行，任务显式限批时保留原来源范围。
