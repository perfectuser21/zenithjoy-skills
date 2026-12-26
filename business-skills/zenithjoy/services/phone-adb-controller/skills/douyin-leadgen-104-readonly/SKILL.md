---
name: douyin-leadgen-104-readonly
description: 仅按冻结的两项合同只读核验 104 企业队列，不触达、不写回。
metadata:
  version: 0.15.1
  validation: awaiting-real-run
  document_role: workflow-index
  support_files:
    - services/phone-adb-controller/skills/douyin-leadgen-104-readonly/references/activity-methods.json
---

# 104 只读核验

仅当独立授权和受信宿主冻结的 douyin_lead_outreach 合同均为只读，且活动仅为 `preflight → cleanup` 时运行。对照 workflow-run-input.json 核对 Task/run、租户、公司、业务线、查询范围、检查上限和截止时间。按 references/activity-methods.json 逐项核实方法路径、版本与实载摘要。冲突停交，不裁剪四项合同，不启动 send_dm 或 write_back，不触机、不领锁、不写回。

1. 仅接受冻结 scope 中 input_mode=company_queue、read_only=true、company_scope=binding_key、order=oldest_first、check_limit 为 1–50 整数且 handoff_limit=1 的输入。缺失、混用或指定单均退回，不切换实发。委派 preflight 按受管只读来源核实同批有序清单、排除依据、未决和未查项。只交真实计数和停止原因，候选不授予发送权限。
2. 核同批唯一订单数等于 checked 加 unchecked，checked = excluded + unresolved + candidate_count。区分实际读到 unknown 与未查，未决不得交可发送结论。
3. 即使预检中断也委派 cleanup 查本轮实际占用和副作用。独立核验者从授权上游核实原单、两项原件、范围和收尾结果。按冻结合同调用 workflow-verification 或获准的等效独立核验。缺证、未决或非 PASS 不得报成功。

收尾后写 workflow-result.json，原样带 task_id、run_id。deliveries 按顺序仅收已核实的 activity_key 短名和原样 outputs。活动嵌套证据另存，evidence 最多 24 项，每项仅含非空 ref，最长 500 字符。summary 用 1–2000 字符交脱敏结论与缺口。两项齐全且业务和收尾通过才用 status=completed，确证失败用 failed，其余 needs_review。读回本轮文件与宿主回执，结果未知只查原件。
