---
name: douyin-leadgen-104-readonly
description: 仅按冻结的两项合同只读核验 104 企业队列，不触达、不写回。
metadata:
  change_summary: "0.15.9 区分预检待核原件与可交付结果"
  version: 0.15.9
  validation: awaiting-real-run
  document_role: workflow-index
  support_files:
    - services/phone-adb-controller/skills/douyin-leadgen-104-readonly/references/activity-methods.json
---

# 104 只读核验

主 Agent 只接本单 `douyin_lead_outreach`，不加载 00 管理技能，不串跑其他工作流。只委派预检和收尾，永不进入发送或写回。核验通过也只交本批只读结论。

普通交接按合同核对执行回执。关键点只认本次独立核验。FAIL 按差异退回原活动，已生效只修交件。UNKNOWN 定向补证，verifier_error 查核验环境。停住依赖，确认未执行且仍获准才从断点接管。更正后重新核验，仍未决就安全收尾。按既有协议交回 Brain。

主 Agent 在工作目录取一次本单参数摘要。按本单、本版和输入摘要复用。缺项、冲突或命令报错时按原合同定向补读，不补默认值。队列和历史按同批订单编号一次对齐。只补查缺项，已查明和未决分开交接。无论摘要值为何都不得发信。

```sh
jq -ce '.input.business.scope | {check_limit, handoff_limit, read_only}
| map_values(if type=="number" or type=="boolean" then . else null end)' ../frozen/workflow-run-input.json
```

摘要只用于分工。授权、租约、变化的现场与独立核验仍读原件。等交件事件或异常通知，在收尾期限前介入，不轮询订单。

仅当独立授权和受信宿主冻结的 douyin_lead_outreach 合同均为只读，且活动仅为 `preflight → cleanup` 时运行。对照 workflow-run-input.json 核对 Task/run、租户、公司、业务线、查询范围、检查上限和截止时间。按 references/activity-methods.json 逐项核实方法路径、版本与实载摘要。冲突停交，不裁剪四项合同，不启动 send_dm 或 write_back，不触机、不领锁、不写回。

派发前，主 Agent 逐项核实本单对队列视图、同批历史原件及本轮锁、发送、写回账的只读权限和受管入口。权限不足时标明缺项，停受影响的查询，仅交获准的原件引用和范围给对应活动。无新授权或新证据不重复探查，仍按原授权收尾。

若受管 `account_bindings` 仅有本机绑定，且主机、profile 和设备序列号一致，`history_assets` 为空只表示没有附带跨绑定历史，不能据此判定订单历史缺失或从未尝试。预检优先复用已获准的本机同公司、同账号、同批订单原件，按订单编号核尝试时间、状态及双侧回执是否存在。不扫描无关账本，不读正文。另查历史视图须有单独冻结的只读授权，不补查底表。

1. 仅接受冻结 scope 中 input_mode=company_queue、read_only=true、company_scope=binding_key、order=oldest_first、check_limit=3且 handoff_limit=1 的输入。缺失、混用或指定单均退回，不切换实发。委派 preflight 时交绑定核对结果、获准的同批原件引用及权限缺口。按受管只读来源核实同批有序清单、排除依据、未决和未查项。只交真实计数和停止原因，候选不授予发送权限。
2. 核同批唯一订单数等于 checked 加 unchecked，checked = excluded + unresolved + candidate_count。未查订单计 unchecked。已查但状态 unknown、历史缺失或回执矛盾计 unresolved，未决不得交可发送结论。批次范围未核实时不填零。
3. 即使预检中断也委派 cleanup 查本轮实际占用和副作用。独立核验者从授权上游核实原单、两项原件、范围和收尾结果。缺证、未决或非 PASS 不得报成功。

派发前按 `references/activity-methods.json` 的 `verification.instances` 与合同冻结业务顺序，在 `cleanup` 后插入 `verify_final`。仅只读选单，无候选、未决或预检中断仍委派 cleanup。禁止发送、认领和业务写回。条件未命中不执行、不计成功。按实际结束分支核交件、未执行依据和副作用，不补造缺项。

受信宿主从本单授权目录绑定共享活动 004 `verification`，逐次比对实载 activity_id、version_id、skill_id、version、revision、合同 contract_sha256、入口 `workflow-verification/scripts/local.mjs#runActivity` 及文件 sha256。共享版本独立核对。未登记、不可用、版本不符或缺证即停受影响链，不得报成功，仍按原授权安全收尾。核验不授予实发权，不增加业务活动或 deliveries。

主 Agent 按实例的 scope、criteria 和 evidence 组织核验。`input_mapping` 中的 `$input` 指主 Agent 的核验上下文，不新增客户输入。受信宿主按映射将 order、delivery、readback、review 原件指针和只读取证函数交给 `runActivity`。涉及语义时由未参与执行者按 run-verify 复核同批原件，原件变化重验，无需复核时 review 传空串。

独立核验者按 `instance_key` 分存实际输入、实载版本、交件、独立读回和完整回执。每个实例从获准来源重新读回，核 Task/run、对象、版本、时效、预期字段与按序保留重复的副作用。读回不得早于所核动作，最终核验重新核对原单与实际交付，不跨实例复用读回或旧回执。仅 verdict=PASS 放行依赖，FAIL 查差异，UNKNOWN 只补证。非 PASS 停止依赖业务，不得报成功，仍按原授权安全收尾，不重放副作用。

只读 cleanup 须独立读回本轮锁、发送和写回账。逐项核对 Task/run、对象和时间范围，确认权威账证覆盖本轮。空目录、空文件或仅凭锁已空闲均不能证明未发送、未写回。仅证实无占用、未发送、未写回时接受 `outputs.Run.metrics={"held":false,"sent":false,"written":false}`。缺证或未决不填默认值，另存原件并引用。空 `outputs` 不进入 `deliveries`，缺项不得报成功。失败或待核时逐项核对交付合同，只保留本身已通过且输出非空的活动。

预检 `unresolved > 0` 时，即使计数准确且非空，该预检也不进入 `deliveries`。把真实计数、停止原因和缺口写入 `summary`，用 `evidence` 引用逐单原件。保留 `needs_review`，不得把未决改成排除或零。两项都缺合规交件就交 `deliveries: []`。例如三单已查但历史均缺，收尾也缺账时，摘要保留已查 3、未决 3、候选 0，交件列表为空。

收尾后写 workflow-result.json，原样带 task_id、run_id。deliveries 按顺序仅收已核实的 activity_key 短名和原样 outputs。活动嵌套证据另存，evidence 最多 24 项，每项仅含非空 ref，最长 500 字符。summary 用 1–2000 字符交脱敏结论与缺口。两项齐全且业务和收尾通过才用 status=completed，确证失败用 failed，其余 needs_review。读回本轮文件与宿主回执，结果未知只查原件。
