---
name: douyin-leadgen-104-readonly
description: 仅按冻结的两项合同只读核验 104 企业队列，不触达、不写回。
metadata:
  change_summary: "0.15.2 按活动索引调用共享核验并保留独立读回"
  version: 0.15.2
  validation: awaiting-real-run
  document_role: workflow-index
  support_files:
    - services/phone-adb-controller/skills/douyin-leadgen-104-readonly/references/activity-methods.json
---

# 104 只读核验

仅当独立授权和受信宿主冻结的 douyin_lead_outreach 合同均为只读，且活动仅为 `preflight → cleanup` 时运行。对照 workflow-run-input.json 核对 Task/run、租户、公司、业务线、查询范围、检查上限和截止时间。按 references/activity-methods.json 逐项核实方法路径、版本与实载摘要。冲突停交，不裁剪四项合同，不启动 send_dm 或 write_back，不触机、不领锁、不写回。

1. 仅接受冻结 scope 中 input_mode=company_queue、read_only=true、company_scope=binding_key、order=oldest_first、check_limit 为 1–50 整数且 handoff_limit=1 的输入。缺失、混用或指定单均退回，不切换实发。委派 preflight 按受管只读来源核实同批有序清单、排除依据、未决和未查项。只交真实计数和停止原因，候选不授予发送权限。
2. 核同批唯一订单数等于 checked 加 unchecked，checked = excluded + unresolved + candidate_count。区分实际读到 unknown 与未查，未决不得交可发送结论。
3. 即使预检中断也委派 cleanup 查本轮实际占用和副作用。独立核验者从授权上游核实原单、两项原件、范围和收尾结果。缺证、未决或非 PASS 不得报成功。

派发前按 `references/activity-methods.json` 的 `verification.steps` 与业务合同冻结本路径。受信宿主从本单授权目录绑定共享活动 004 `verification`，逐次比对实载 activity_id、version_id、skill_id、version、revision、合同 contract_sha256、入口 `workflow-verification/scripts/local.mjs#runActivity` 及文件 sha256。共享版本独立核对。未登记、不可用、版本不符或缺证即停受影响链，不得报成功，仍按原授权安全收尾。核验不授予实发权，不增加业务活动或 deliveries。

每个只读终点（end=true）均调用 004，核实际交件与副作用，读回不得早于动作。

独立核验者在整单评分侧证 `verification_trace` 留存 binding、按执行顺序的 steps（key、action、end、动作毫秒时间 at）及逐位置 calls（key、stage、完成时间 at、实载 binding、原件 packet、完整 result）。预期和读回均核 workflow_id、pin、key、stage、action、fingerprint 和业务字段 value。fingerprint 取冻结路径 steps（不含时间）与 binding 的规范摘要。

受信宿主实际调用 `runActivity`，传 order、delivery、readback、review 原件指针及只读取证函数，无语义复核时 review 传空串。仅 verdict=PASS 放行，FAIL 查差异，UNKNOWN 只查原件补证。

收尾后写 workflow-result.json，原样带 task_id、run_id。deliveries 按顺序仅收已核实的 activity_key 短名和原样 outputs。活动嵌套证据另存，evidence 最多 24 项，每项仅含非空 ref，最长 500 字符。summary 用 1–2000 字符交脱敏结论与缺口。两项齐全且业务和收尾通过才用 status=completed，确证失败用 failed，其余 needs_review。读回本轮文件与宿主回执，结果未知只查原件。
