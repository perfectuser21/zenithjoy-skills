# 派发前核实独立核验绑定，每次核验按此交接

受信宿主从本单授权目录绑定共享活动 004 `verification`，逐次比对实载 activity_id、version_id、skill_id、version、revision、合同 contract_sha256、入口 `workflow-verification/scripts/local.mjs#runActivity` 及文件 sha256。共享版本独立核对。未登记、不可用、版本不符或缺证即停受影响链，不得报成功，仍按原授权安全收尾。核验不授予实发权，不增加业务活动或 deliveries。

主 Agent 按实例的 scope、criteria 和 evidence 组织核验。`input_mapping` 中的 `$input` 指主 Agent 的核验上下文，不新增客户输入。受信宿主按映射将 order、delivery、readback、review 原件指针和只读取证函数交给 `runActivity`。涉及语义时由未参与执行者按 run-verify 复核同批原件，原件变化重验，无需复核时 review 传空串。

独立核验者按 `instance_key` 分存实际输入、实载版本、交件、独立读回和完整回执。每个实例从获准来源重新读回，核 Task/run、对象、版本、时效、预期字段与按序保留重复的副作用。读回不得早于所核动作，最终核验重新核对原单与实际交付，不跨实例复用读回或旧回执。仅 verdict=PASS 放行依赖，FAIL 查差异，UNKNOWN 只补证。非 PASS 停止依赖业务，不得报成功，仍按原授权安全收尾，不重放副作用。
