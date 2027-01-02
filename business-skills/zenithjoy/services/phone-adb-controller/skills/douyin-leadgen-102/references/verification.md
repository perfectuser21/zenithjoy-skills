# 派发前核实独立核验绑定，每次核验按此交接

受信宿主从本单授权目录绑定共享活动 004 `verification`，逐次比对实载 activity_id、version_id、skill_id、version、revision、合同 contract_sha256、入口 `workflow-verification/scripts/local.mjs#runActivity` 及文件 sha256。共享版本独立核对。未登记、不可用、版本不符或缺证即停受影响链，不得报成功，仍按原授权安全收尾。核验不授予实发权，不增加业务活动或 deliveries。

主 Agent 按实例的 scope、criteria 和 evidence 组织核验。`input_mapping` 中的 `$input` 指主 Agent 的核验上下文，不新增客户输入。受信宿主按映射将 order、delivery、readback、review 原件指针和只读取证函数交给 `runActivity`。涉及语义时由未参与执行者按 run-verify 复核同批原件，原件变化重验，无需复核时 review 传空串。

独立核验者按 `instance_key` 分存实际输入、实载版本、交件、独立读回和完整回执。每个实例从获准来源重新读回，核 Task/run、对象、版本、时效、预期字段与按序保留重复的副作用。读回不得早于所核动作，最终核验重新核对原单与实际交付，不跨实例复用读回或旧回执。仅 verdict=PASS 放行依赖，FAIL 查差异，UNKNOWN 只补证。非 PASS 停止依赖业务，不得报成功，仍按原授权安全收尾，不重放副作用。

## 102 资格与评论读回

先从冻结范围和独立原件确定目标。新判断沿用本次任务与运行。只有合同允许缓存且本轮资格回执明确复用时，才按原任务独立取得原运行、音频、转写、政策及其回执，核对同租户、公司、业务线、VID 和政策版本。保留原 judgment_config，禁止为通过读回改写原判断。当前查询无行时不能据此推定缓存命中。

缓存分支在已授权的只读 PostgreSQL 客户端使用下列定位查询。只适用已绑定的对应库表。参数依次来自冻结 VID、业务线、本轮运行、已核原任务与原运行、冻结租户、公司、政策 ID 和版本、独立原件的音频、转写、政策回执摘要。最后一项仅终验使用，取本轮已核提交回执中的评论 ID。禁止直接用待验交件提供查询范围或预期值。

```sql
-- 102-cache-stage
SELECT v.id, v.video_id, v.judgment_status, v.harvest_batch
FROM zj_yuesheng_acq.leadgen_videos v
WHERE v.video_id=$1 AND v.line_key=$2 AND CAST(v.harvest_batch AS text)=$3
  AND v.judgment_status='matched'
  AND v.judgment_config->>'task_id'=$4 AND v.judgment_config->>'run_id'=$5
  AND v.judgment_config->>'tenant_id'=$6 AND v.judgment_config->>'company_id'=$7
  AND v.judgment_config->>'policy_id'=$8 AND v.judgment_config->>'policy_version'=$9
  AND v.judgment_config->>'audio_sha256'=$10
  AND v.judgment_config->>'asr_response_sha256'=$11
  AND v.judgment_config->>'policy_receipt_sha256'=$12
LIMIT 2
```

阶段核对有效租约和本轮领取原件。收尾释放后重新读回，逐条匹配本轮提交与原判断。没有评论提交时按原合同核实对应分支，不能借用旧评论。

```sql
-- 102-cache-final
SELECT v.id, v.video_id, c.id AS comment_id, c.harvest_batch
FROM zj_yuesheng_acq.leadgen_videos v
JOIN zj_yuesheng_acq.leadgen_comments c ON c.line_key=v.line_key AND c.source_video_url=v.video_url
WHERE v.video_id=$1 AND v.line_key=$2 AND v.harvest_batch IS NULL
  AND CAST(c.harvest_batch AS text)=$3 AND CAST(c.id AS text)=$13
  AND v.judgment_status='matched'
  AND v.judgment_config->>'task_id'=$4 AND v.judgment_config->>'run_id'=$5
  AND v.judgment_config->>'tenant_id'=$6 AND v.judgment_config->>'company_id'=$7
  AND v.judgment_config->>'policy_id'=$8 AND v.judgment_config->>'policy_version'=$9
  AND v.judgment_config->>'audio_sha256'=$10
  AND v.judgment_config->>'asr_response_sha256'=$11
  AND v.judgment_config->>'policy_receipt_sha256'=$12
LIMIT 2
```

每次只接受唯一匹配。零行或多行先定位缺证与差异。定位成功仍须按原合同独立核正文、身份、提交集合、视频认领和双锁收尾。宿主无法提供独立原件时按缺证处理，不得以执行者自查代替 004。
