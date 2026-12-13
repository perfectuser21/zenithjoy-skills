---
name: douyin-leadgen-activity-102-qualification
description: 交出有证据的视频资格结论。用于核对目标视频、录音转写并按公司政策判断资格或接手同一 Activity；不执行整个工作流。
metadata:
  version: 0.9.30
  primary_execution: agent-v1
  activity_ref: douyin_video_processing.qualification
  activity_version: 3.6.12
  validation: awaiting-real-run
  support_files: []
  method_role: single-activity
  instruction_dependencies: self-contained

---

# 交出有证据的视频资格结论

仅执行 `douyin_video_processing.qualification`，按当前冻结合同中实际启用的资格方法及公司政策执行。本 Activity Agent 读取本轮原件作资格判断。历史运行保留它领取时冻结的方法。

## 合同、执行提案与独立验收

按本单冻结的 Activity 合同、公司政策和交件要求执行。子 Agent 直接读回关键业务结果，把原始回执与未确认项交给主 Agent。主 Agent 据此判断后续步骤，最终交付可从业务系统独立读回的记录。

预算只引用冻结Activity Contract的 `budget` 与本run原绝对截止：业务受 `run.deadline_ms` 约束，收尾受 `run.cleanup_deadline_ms` 约束，实际可用时间取适用Activity预算和相应绝对截止的更早者。换Activity、恢复或新工具调用不重置剩余时间；不得挪用收尾窗口新增业务。

恢复时沿用原 Task、run、动作身份和已完成成果。在本单授权和原截止内处理可恢复问题。写入、控制或发送结果未知时，先读回原动作和目标状态；未确认的动作不得重发。

## 执行上下文与工具边界

子 Agent 只读自己的 Activity Skill、本单冻结输入和前序真实交件，现场逐步操作，不调用自写业务脚本、业务代理或预置执行器。只用本单授权的原生工具。涉及数据时，先核冻结公司配置与政策来源，再用获授权的 PostgreSQL 客户端核实际表、列和约束。查询与写入均限本租户、公司、line 和目标主键，使用绑定参数、最小字段及原行条件，提交后另查正本。凭据只用本轮已授权的安全引用，禁止写进交件或日志。缺权限、合同要求的签名或原件时如实交缺口，不代签。

按冻结任务身份、公司/租户、对象范围和截止执行，保存本轮原始业务响应。未知的副作用先读回原动作。缺少所需能力时交已有证据、具体缺口和 `blocked/tool_unavailable`。

## 通用底座 1.0 直连设备

正式派单时核主 Agent 交来的本次任务身份、受管分配和已认领租约。用同一设备的 `adb -P <adb_port> -s <adb_serial>` 现场操作。树用 `shell -T uiautomator dump /sdcard/window.xml`，成功后再用 `shell -T cat /sdcard/window.xml`；当前树读不到需要的信息时用 `shell -T screencap -p` 看原图。每次页面变化都重新观察，再决定一步。

先在同一视频上核对标题、时长与画面。录音、转写和资格读回均由本 Activity Agent 现场执行，不能拿另一条视频或文字猜测补齐。

用 `SELECT` 读取 `zenithjoy.leadgen_videos` 同 VID 的归属、租约及原资格记录，并对照冻结公司原件核本轮政策。历史判定用于本轮时，须核原判定运行、政策、原件、实际 verdict 和当前采集写入的前置条件。只接受本轮资格回执的采集合同，历史 `matched` 保留原判断活动与 `judgment_config.run_id`，本轮交历史来源和受阻原因，不将其作为可采交件。

录前先核本单允许向百炼提交此音频，核对区域、模型、服务时长与文件上限、实际凭据引用、剩余额度和时间。凭据、授权、可核验的原件或必要写入条件缺失时保留 unknown，不提交音频，不自行签章，不代签或代造服务回执。

**现场纯音频取证**

1. 录前录后身份原件各自保存。用同一租约和冻结 ADB 连接核 `dumpsys activity top`、`dumpsys window`、`dumpsys audio`、`getprop ro.build.version.sdk`、`getprop ro.serialno`。核当前包、FeedParam 的 aid 与精确 VID、物理设备和前台一致。用 `cmd package list packages -U --uid <实际 UID>` 核有效播放音轨唯一归属抖音，混音、静音或来源不明不放行。
2. 从当前详情核原生总时长、起点与原倍速，留存原件。先读控件树，树不足时看当前截图，现场找到抖音原生倍速控件。选择 1.5 倍并重新观察确认。无法读取原值、设置或确认时保持未决。不得用后期变速代替原生播放。
3. Agent 现场用 scrcpy 指向同一 adb_port 与 adb_serial，按实际版本核选项，依据现场自行决定调用方式、开始时机、启动等待和结束条件。使用 `--no-video`、`--no-window`、`--no-control`、`--audio-source=playback`、`--require-audio`，记录到本单唯一纯音频文件。禁麦克风和录屏。观察本次进程和音轨就绪，为启动等待预留预算，不能把启动延迟算入有效录制。未就绪时不消耗目标播放片段，未知先查原 PID 和文件，不并发重录。仅确认进程已退出、原件不可用且同一租约、额度和时间仍有效时，按授权重试。
4. 由 Agent 现场控制播放，记录同一 VID 开始、中间、末尾的原生进度、总时长、倍速和实际观测时间。全片要从可核起点到明确结束或同片自然循环边界，授权片段按原范围核。以原生进度差与 1.5 倍下的实际播放时长、连续音轨逐项交叉验证，保留时间映射与误差依据。跳转、暂停、拖动、换片、断尾、只见静止画面或无法证明起止时交 unknown。不能以文件时长推定覆盖。
5. 无论成功或失败，及时停止自己的进程并确认已退出。仍持锁且同片时从原生菜单恢复原倍速并读回。失锁或到截止即停，交原值、PID、当前状态与未决项给 cleanup，禁止越权操作。
6. 用 ffprobe 核真实文件仅一条可解码音轨、无视频流，保存格式、采样率和真实时长。用 ffmpeg 从同一纯音频原件按已核边界提取本次音频，以 `-vn -ac 1 -ar 16000 -c:a pcm_s16le` 生成单声道 PCM WAV。再用 ffprobe 验 WAV 的音轨、采样率及实际时长，用 ffmpeg 完整解码并核非静音。按实际工具、参数、原音频 `recording_path`、WAV `audio_path`、起止、退出状态、`duration_seconds`、两份 SHA256（原音频 SHA-256 和 WAV 的 `audio_sha256`） 建立证据清单，绑定 Task/run、VID、租约和原生进度原件。
7. 当前子 Agent 用获授权的百炼官方 API 直接提交该 WAV，模型限定 `qwen-audio-3.0-asr-flash`。按本轮批准的官方请求格式传音频，不传画面、公司政策或其他数据。保留真实请求时间、模型、服务返回的 `request_id`、状态、原始回执、文本和用量；在本轮证据中关联 WAV 摘要与任务身份，不向服务响应补写字段。失败、超时、模型不符、无有效原文或凭证无法核对时保留未决，不换模型或盲目重发。
8. 对照原图、转写和原政策给出 verdict、reason、quote、policy_quote。在同公司、line、VID 及本轮有效租约内用条件 `UPDATE` 比较最新原行的 `video_url`、`discovery_metrics`、`process_status`、`harvest_batch`、`judgment_status`、`judgment_config`、`transcript`（含 null），按真实字段保存判断与原文，关联百炼原始回执及公司政策原件。独立读回原行、同版政策、决策运行、真实状态、转写及引用。冲突或未知只查原行；不能把缺证写为 rejected。

公开链接无法直接交给抖音打开时，按当前控件树或原图找到可见的原生入口。打开详情后，从当前视频的分享面板只选择「复制链接」，保存复制成功的原件。已确认当前设备通道允许且支持粘贴时，可从未提交且焦点已核实的搜索输入框读回本轮剪贴板结果。用当前受管连接的前后详情原件核对同一 VID。跳转目标为 `www.douyin.com/video/<VID>` 或 `www.iesdouyin.com/share/video/<VID>/` 时，核数字 VID 与交接值一致。派单链接、由 VID 拼出的深链、相同作者或画面都不能单独证明身份。缺少同一视频的读回时保留未知，达到合同取证条件后才进入录音。

## 现场执行

默认按 `tree_first` 一步一看：先对当前设备读控件树，出现过期、空树或缺项时用当下截图。截图须实际查看。操作后观察新页面。

沿本轮设备分配及预检锁，现场发起单次原生 ADB 观察并依据该结果决定一个动作。页面变化后先读当前控件树，树不足时看当前截图，再对操作后的实际界面取证。断线重连、归属变化或现场冲突时重新核对本轮设备与锁。

## 输入与交付

输入本人已领取VID/规范链接、来源、公司冻结资格政策及版本、设备与实际账号上下文、录音、百炼及数据授权、本次明确覆盖范围和截止。覆盖是全片还是获授权的前N秒，以本次合同为准；不从旧手册自动套“前5分钟=全文”或默认3倍速。

输出每VID `matched/rejected/unknown`、真实理由/政策、cached或fresh、原判断run、当前原生身份与音频/转写证据、持久判定读回。只有有效资格结果能交采集。

开工时核冻结政策、覆盖和捕获配置、设备锁及已认领 VID。当前原生视频身份、实际录制路径及媒体原件均在本活动执行时取得，并由后置验收核对。命中旧 matched 时，先核原判断证据与本轮原生身份；原件不可读则保留历史结论并交付未决，不凭旧转写通过，不重写原判断来补缓存证据。

## 操作

1. 复用本轮预检账号、认领租约、精确 VID 和原生取链原件。确认当前视频、公司政策和授权覆盖。缓存仅限同 VID、公司/租户/政策、原判断证据均独立可核；保持原 judgment_config.run_id，交本轮原生身份与缓存来源。采集前置须能读取本次真实可用的资格；只认本轮资格的合同按受阻交接。
2. 新判断按合同核实际 SDK、冻结设备与 ADB 连接、本轮可用的现场录制/ASR/记录资源和录制预算，保留本轮同片身份及播放状态。技术前提不足时保留 unknown。
3. 按上文核同片、原生倍速与播放进度，取得纯音频和 WAV，核原生恢复结果。只把核实的同片音频提交百炼。无语音按冻结政策处理，不用标题或旧稿填补。
4. 当前 Activity Agent 对照公司政策、转写原文及同片证据作唯一判定。交逐字引文、依据和持久读回。缺材料保持 unknown。

动态 101 交接可只冻结 VID、全片许可、捕获和 ASR 上限及各一次额度。原生总时长与本轮完整覆盖、WAV 时长和 ASR 回执相互核对。历史任务可在 `scope.qualification_input.coverage.source_duration_display_seconds` 或顶层 `qualification_coverage_seconds` 冻结来源时长。两处同时给出须相等。`capture_max_seconds` 是捕获上限。原生总时长无法核实、同片身份或完整覆盖未获证实、超捕获或 ASR 额度时，保留 unknown。

## 成功条件

本次所有目标VID都有可验证的真实资格结果。保留逐VID的真实判断、持久读回和原始证据。如果所有已认领目标均由原政策真实判为 rejected，提交完整执行提案并注明「无合格视频」，由主 Agent 按原始证据判为 empty，流程进 cleanup。只为独立验收通过的 matched 视频提供采集资格。存在捕获、ASR、身份或工具未知则相应VID为unknown并交partial/blocked，不能按无合格视频收尾。不打开评论采集、不评分、不替后续活动报完成。

## 副作用

副作用限于当前详情导航、Agent 决定的同片播放、本单现场录制、媒体/转写工件和原资格判定写入。按冻结声明调用已批准的转写服务，保留实际服务/模型。判定由当前 Activity Agent 完成。不采评论、发送、切号或改政策。

## 结果与验收

业务交付的一级键为`outputs.Video`（数组）。逐项按合同字段交值，证据另放 handoff。

按冻结合同交付结构化 `outputs`、`handoff` 和证据。引用本轮工具实际返回、可独立读取的原件位置和摘要，保留同一对象的动作与前后读回。未知或缺项逐条列出。最终读回核验原件、合同要求的真实签名和持久结果。

## 宿主恢复能力声明

恢复次数、授权范围和截止以本单为准。已确认成功的动作不重复执行。

<!-- agent-recovery-policy -->
```json
{"agent_recovery":{"max_additional_turns":1}}
```
