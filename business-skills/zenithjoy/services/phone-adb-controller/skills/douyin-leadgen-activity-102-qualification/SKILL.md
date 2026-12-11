---
name: douyin-leadgen-activity-102-qualification
description: 交出有证据的视频资格结论。用于核对目标视频、录音转写并按公司政策判断资格或接手同一 Activity；不执行整个工作流。
metadata:
  version: 0.9.27
  primary_execution: agent-v1
  activity_ref: douyin_video_processing.qualification
  activity_version: 3.6.10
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

按冻结任务身份、公司/租户、对象范围和截止执行，保存本轮原始业务响应。未知的副作用先读回原动作。缺少所需能力时交已有证据、具体缺口和 `blocked/tool_unavailable`。

## 通用底座 1.0 直连设备

正式派单时核主 Agent 交来的本次任务身份、受管分配和已认领租约。用同一设备的 `adb -P <adb_port> -s <adb_serial>` 现场操作。树用 `shell -T uiautomator dump /sdcard/window.xml`，成功后再用 `shell -T cat /sdcard/window.xml`；当前树读不到需要的信息时用 `shell -T screencap -p` 看原图。每次页面变化都重新观察，再决定一步。

先在同一视频上核对标题、时长与画面。录音、转写和资格读回按本次声明的接口做，不能拿另一条视频或文字猜测补齐。

用冻结声明的 `record_read` 读取 `zenithjoy.leadgen_videos` 同 VID 的归属、租约及原资格记录，并用 `company_snapshot` 核本轮政策。历史判定用于本轮时，须核原判定运行、政策、原件、实际 verdict 和当前采集写入的前置条件。只接受本轮资格回执的采集合同，历史 `matched` 保留原判断活动与 `judgment_config.run_id`，本轮交历史来源和受阻原因，不将其作为可采交件。当前正本允许本轮新判定时，在本单声明的证据目录取得实际同片录像、原生视频身份、画面覆盖和音轨。

从本轮通用资源发现结果选一项同时提供 `capture_audio_original` 和 `asr` 的同一资源。Agent 用当前控件树或截图核同一 VID、真实播放器时长、当前播放位置和音轨，再决定何时开始。记录该 VID 的录前原画和 ADB 读回。录制秒数由本单覆盖范围决定，取业务剩余预算、资源声明的 `max_seconds` 和冻结捕获上限允许的整数，预留媒体封包及复查时间。缺少能覆盖同片的时间，交未决和已有原件。

通过 Workflow 已声明的通用受管资源接口启动一次捕获。示例资源名与秒数以本轮发现及实际覆盖替换。

```json
{"operation":"capture_audio_original","input":{"audio_resource":"qualification_audio","seconds":90}}
```

捕获请求保留在本轮当前会话直至返回。若确需从已核实的播放入口开始，保持同一请求在途，Agent 根据当下树或原图操作同一详情的一次播放，再重新观察。自然播放已可覆盖全片时保持页面及顺序。无头环境下通用工具持有录制进程和硬时限，保留画面和音轨，返回 `recording_path`、`audio_path`、两份 SHA256 和 `duration_seconds`。保存原响应并只读核对这两份原件。连接或请求结果未知时先观察原任务的实际结果，报告在途或受阻，保留同一请求身份。恢复额度和原截止仍按本 Activity 合同。

录前录后身份原件各自保存。每组用冻结 ADB 连接观察 `dumpsys activity top`、`dumpsys window`、`dumpsys audio`、`getprop ro.build.version.sdk`、`getprop ro.serialno`；从抖音包实际 UID 读取 `cmd package list packages -U --uid <实际 UID>`。核 FeedParam 的 aid 等于目标 VID、物理 serial 相同、唯一未静音的音轨来自目标包。保留当下树或原图。用已返回的原录像与同源 WAV 核对画面、音轨和播放末点的真实解码时间。身份、覆盖或媒体不齐时保留现有原件并交 unknown。

把本轮受管录制回执、原 Task/run、精确 VID、租约、媒体和两份原始摘要关联到 Activity 证据清单；录前录后身份与实际覆盖分别保留。媒体来源以本轮受管回执标识。交五帧、索引及实际读回。证据目录保存本轮真实读取或只读提取的工件。

五帧、帧图及索引放同一受管目录的 `receipts/`。覆盖索引保存 `recording.sha256`、`sheet_sha256`、五个 `panels`，每帧交 `label`、实际 `pts_seconds`、`frame` 和文件 `sha256`。根据实际看过的帧交 `visual_observations`，至少一项、最多三项不同 `label` 与该帧简洁所见 `text`。素材、字幕、时间和回执只从本轮实际原件产生。

从同一轮原生详情核总时长和 VID。用同一录像的 A 帧真实 `0:00` 与结束画面核全片；播放器未显示归零数字时，用同一原录像内相邻两次自然循环核全片。每次循环都保留进度线从近末端回到起点的前后原帧及实际 PTS，核同一开头场景回到画面，确认两次边界之间的实际时长与同片原生总时长一致，并从开头、中段到末尾检查连续画面和音轨。两次边界之间不得有人为拖动、暂停或切片。用真实边界帧作为 A 帧及结束证据，注明原图未显示数字，不填造出的 `0:00`。保留两组边界帧、同片总时长原件和媒体摘要。只有一次自然循环、进度线不清、两次间隔不能核齐，或任一媒体轨断尾时，保留 unknown。

对同一资源调用已声明的 `asr`，由通用工具读回同一任务和运行的已签录音原件。

```json
{"operation":"asr","input":{"audio_resource":"qualification_audio"}}
```

核转写回执的 `task_id`、`run_id`、`audio_sha256` 与捕获返回完全相符，保留实际文本、时长、批准服务、证据及可用于记录更新的回执引用。Agent 对照本轮原图、转写和原政策逐字引用并给出 verdict、reason、quote、policy_quote。

提交资格前，按冻结记录声明精确构造 `record_update`。当前资格接口的 `key` 只含 `video_id`，`expected` 逐值复制本轮最新读回的 `video_url`、`discovery_metrics`、`process_status`、`harvest_batch`、`judgment_status`、`judgment_config`、`transcript`。原行的 null 原样保留。更新时间由接口维护，不放入 `expected`。未来合同若调整，按该次冻结的字段集合执行。

在当前声明中，Agent 填 `changes.judgment_status`、`changes.judgment_reason` 和观察得到的 `changes.judgment_config` 内容，另以 `receipts:{asr,company}` 指向本轮实际回执。通用工具从 ASR 回执填 `transcript`，从回执和冻结任务填政策、运行、摘要和证据字段。自己不填这些保留字段。用 `record_read` 独立读回原行、同版政策、决策运行、真实状态与引用。接口明确返回未写入且原因是请求字段时，先读回并确认仍由本轮持有同一待判定行，再用原转写及公司回执纠正字段、提交一次。结果未知或租约变化时只读回，观察不全时保留 unknown；不把缺证写为 rejected。

公开链接无法直接交给抖音打开时，按当前控件树或原图找到可见的原生入口。打开详情后，从当前视频的分享面板只选择「复制链接」，保存复制成功的原件。已确认当前设备通道允许且支持粘贴时，可从未提交且焦点已核实的搜索输入框读回本轮剪贴板结果。用当前受管连接的前后详情原件核对同一 VID。跳转目标为 `www.douyin.com/video/<VID>` 或 `www.iesdouyin.com/share/video/<VID>/` 时，核数字 VID 与交接值一致。派单链接、由 VID 拼出的深链、相同作者或画面都不能单独证明身份。缺少同一视频的读回时保留未知，达到合同取证条件后才进入录音。

## 现场执行

默认按 `tree_first` 一步一看：先对当前设备读控件树，出现过期、空树或缺项时用当下截图。截图须实际查看。操作后观察新页面。

沿本轮设备分配及预检锁，现场发起单次原生 ADB 观察并依据该结果决定一个动作。页面变化后先读当前控件树，树不足时看当前截图，再对操作后的实际界面取证。断线重连、归属变化或现场冲突时重新核对本轮设备与锁。

## 输入与交付

输入本人已领取VID/规范链接、来源、公司冻结资格政策及版本、设备与实际账号上下文、录制/ASR/判断/保存工具、本次明确覆盖范围和截止。覆盖是全片还是获授权的前N秒，以本次合同为准；不从旧手册自动套“前5分钟=全文”或默认3倍速。

输出每VID `matched/rejected/unknown`、真实理由/政策、cached或fresh、原判断run、当前原生身份与音频/转写证据、持久判定读回。只有有效资格结果能交采集。

开工时核冻结政策、覆盖和捕获配置、设备锁及已认领 VID。当前原生视频身份、实际录制路径及媒体原件均在本活动执行时取得，并由后置验收核对。命中旧 matched 时，先核原判断证据与本轮原生身份；原件不可读则保留历史结论并交付未决，不凭旧转写通过，不重写原判断来补缓存证据。

## 操作

1. 复用本轮预检账号、认领租约、精确 VID 和原生取链原件。确认当前视频、公司政策和授权覆盖。缓存仅限同 VID、公司/租户/政策、原判断证据均独立可核；保持原 judgment_config.run_id，交本轮原生身份与缓存来源。采集前置须能读取本次真实可用的资格；只认本轮资格的合同按受阻交接。
2. 新判断按合同核实际 SDK、冻结设备与 ADB 连接、本轮可用的受管录制/ASR/记录资源和录制预算，保留本轮同片身份及播放状态。技术前提不足时保留 unknown。
3. 从当前树或原图定位唯一播放入口，由 Agent 判断开始时机，按上节发起一次受管捕获并保存原录像及 WAV 回执。核录前录后是同一原片且实际覆盖充分。
4. 只把已核同片音频交实际获准的转写能力。核文件摘要、真实时长、服务限制、原文及服务回执；无语音按公司冻结分支，超长、捕获无效、401/429 和网络失败保持未决。不得用标题或旧稿填补。
5. 本 Activity Agent 对照原公司政策、转写原文及同片画面作唯一判定，给出 matched/rejected/unknown、逐字引文、帧标签及依据。缺必要材料不提交可消费结论。使用该活动已授予的持久提交和独立读取能力，保存同 VID、公司、政策、原始证据与真实结果。未知写入只核原动作；没有受控提交能力时留下证据并报告阻塞。

全片任务先核同一 VID 的音轨和播放位置。当前画面能证实起点时让受管捕获覆盖完整播放；已经自然播放且捕获预算能容纳相邻两次循环时，保持同一详情，并以原录像的实际帧和时标核两次边界。覆盖仍无法证实时保留原件和未决结论。

全片覆盖应能从本轮同一原视频复核归零、开头、中间、末尾、循环边界或明确播放结束。发生跳转、暂停、换片或只见重复单帧时，交 unknown。保留真实解码 PTS、源录像摘要、五帧图及索引；用画面可辨的文字或场景逐项标帧，不能用标题、封面或单帧证明完整播放。已录范围内可以重取原帧，不用再录一遍。保留文件名及工具实际返回的摘要、ASR 和判定回执；媒体与结果交按合同同 VID 的可读回原件。

提交时引用本轮原生视频链接、音频、转写和画面的实际原件。缺少本次已获授权的证据或通用记录写入能力时保留 unknown。截图、输入文件名及 Agent 自述不能代替实际音源和转写。

动态 101 交接可只冻结 VID、全片许可、捕获和 ASR 上限及各一次额度。原生总时长与本轮完整覆盖、WAV 时长和 ASR 回执相互核对。历史任务可在 `scope.qualification_input.coverage.source_duration_display_seconds` 或顶层 `qualification_coverage_seconds` 冻结来源时长。两处同时给出须相等。`capture_max_seconds` 是捕获上限。原生总时长无法核实、同片身份或完整覆盖未获证实、超捕获或 ASR 额度时，保留 unknown。

## 成功条件

本次所有目标VID都有可验证的真实资格结果。保留逐VID的真实判断、持久读回和原始证据。如果所有已认领目标均由原政策真实判为 rejected，提交完整执行提案并注明「无合格视频」，由主 Agent 按原始证据判为 empty，流程进 cleanup。只为独立验收通过的 matched 视频提供采集资格。存在捕获、ASR、身份或工具未知则相应VID为unknown并交partial/blocked，不能按无合格视频收尾。不打开评论采集、不评分、不替后续活动报完成。

## 副作用

副作用限于当前详情导航、Agent 决定的同片播放、该任务受管录制、媒体/转写工件和原资格判定写入。按冻结声明调用已批准的转写服务，保留实际服务/模型。判定由当前 Activity Agent 完成。不采评论、发送、切号或改政策。

## 结果与验收

业务交付的一级键为`outputs.Video`（数组）。逐项按合同字段交值，证据另放 handoff。

按冻结合同交付结构化 `outputs`、`handoff` 和证据。引用本轮工具实际返回、可独立读取的原件位置和摘要，保留同一对象的动作与前后读回。未知或缺项逐条列出。最终读回核验签名、原件和持久结果。

## 宿主恢复能力声明

恢复次数、授权范围和截止以本单为准。已确认成功的动作不重复执行。

<!-- agent-recovery-policy -->
```json
{"agent_recovery":{"max_additional_turns":1}}
```
