# 派发判重、资格及接收交件时核对证据

主 Agent 复核同片评论总量、来源与判重分流依据。零评论不得进入资格判定。来源缺失或冲突先交判重补证，未核清不新领，已有本人认领的交收尾。

派发判重时原样传本单冻结的原生 HTTPS HEAD 权限、域名、跳数和已验 101 来源引用。共享脚本清单不授予或撤销原生权限。只凭旧链接不得认领。

本版受管 scope.video_ids 只接单 VID，空或多项在派发前退回。仅对独立授权且合同支持多 VID 的批次，核实历史排除与本轮认领判定互斥、并集等于冻结全集。任何遗漏、争用、重复或未决均停交。A 有证历史排除、B 本轮明确 rejected 时，核实未采集后交 Comment=[]，Video 只列 B 的真实拒绝记录，evidence.run 在 scope、qualification、readback 外用 exclusions 单列 A 的原件。不采集、不写入、不送 103。存在 matched 时仅采已验收的合格项。

历史全部排除与本轮拒绝分开。冻结 VID 非空且全部已独立证实历史终态或同片自有作者，无有效或争议认领时，dedup、qualification、collection 各自只读核实排除依据和实际无适用对象，按 done 交接。逐项核 Video=[] 和 Run.metrics 的 excluded_count 等于冻结数量、eligible_count=0，collection 还须交 Comment=[]。每项核 evidence.run 的 scope、exclusions、readback 真实原件。不造 rejected，不新领、不录音、不采集、不写入、不送 103。空范围、缺证或争用一律待核。

资格验收逐 VID 核原生 1.5 倍速纯音频、从片头连续覆盖的证据（不足 180 秒完整一轮，长片默认严格前 180 秒。仅冻结输入整数 `prefix_seconds=180` 且 `padding_policy` 含连续原文“长片原生连续覆盖下限175秒、上限180秒”时，按资格方法核实 175 至 180 秒，优先约 177 秒）、单轮边界、百炼转写原文、同版政策与持久判定。缓存按原政策核原判断证据，不重复评分。只有持久行和本轮资格原回执均证实 matched 才交采集。缺本轮交件的历史结果只保留来源，不改原判断。逐 VID 独立读回持久判定，全部真实 rejected 仍委派 collection 只读复核，unknown、空批或缺证不得按全拒绝处理。核实未采集，验收空 Comment 和覆盖整批的 Video（逐条 video_id、judgment_status=rejected），不送 103，随后收尾。混合批只交已处理的合格视频，拒绝项另附证据。存在 matched 时，`outputs.Video` 每项必交非空 `video_id` 和 `judgment_status=matched`。每条评论只能绑定当批 `outputs.Video` 中已核实 matched 的 VID。

单个视频未决先在原预算内换方法补证。确认没有在途设备动作和不明写入、仅此视频受影响且允许独立处理时，保留失败原因和断点，转向授权清单内下一个独立候选。单片任务不换片。不得用其他视频的成绩填补本片目标。

内嵌 Python 只从实载方法按唯一块名提取，核对冻结版本与摘要，同轮复用，不重写。临时改稿只供隔离回归，不替代冻结入口或独立核验。
