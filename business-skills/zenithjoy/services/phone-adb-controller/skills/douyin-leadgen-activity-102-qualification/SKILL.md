---
name: douyin-leadgen-activity-102-qualification
description: 交出有证据的视频资格结论。用于核对目标视频、录音转写并按公司政策判断资格或接手同一 Activity；不执行整个工作流。
metadata:
  version: 0.9.22
  primary_execution: agent-v1
  activity_ref: douyin_video_processing.qualification
  activity_version: 3.6.10
  validation: awaiting-real-run
  support_files:
    - services/phone-adb-controller/skills/douyin-leadgen-activity-102-qualification/references/sdk31-capture.md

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

读取当前 Activity 的冻结合同、方法绑定及已授予的工具。沿用 Task/run、公司/租户/line、政策版本、对象范围、动作身份和绝对截止。受管工具入口按本 Activity 工具清单调用，参数取实际 schema。需要的能力未提供时交付已取得的原件及缺口，标记 `blocked/tool_unavailable`。受管工具入口不直接使用 ADB；两种入口均禁止旧脚本、整段 Activity 处理器或未授权 SQL。未知副作用按原动作读回，不换动作重试。

## 通用底座 1.0 直连设备

正式派单时核主 Agent 交来的本次任务身份、受管分配和已认领租约。用同一设备的 `adb -P <adb_port> -s <adb_serial>` 现场操作。树用 `shell -T uiautomator dump /sdcard/window.xml`，成功后再用 `shell -T cat /sdcard/window.xml`；当前树读不到需要的信息时用 `shell -T screencap -p` 看原图。每次页面变化都重新观察，再决定一步。

先在同一视频上核对标题、时长与画面。录音、转写和资格读回按本次声明的接口做，不能拿另一条视频或文字猜测补齐。

使用本轮业务服务时，先以 `{"video_id":"实际 VID"}` 调 `qualification_readback`。只有业务端验证通过并返回同 VID、原判定运行和明确 verdict，才按本轮视频新鲜身份证据复用历史结果。返回 `archive_verification_required` 时保持该历史判定并交未决。返回 `originals_required` 时，在业务端本轮实际给出的原件目录提交该 VID 的真实录像、原生视频身份、画面覆盖和音轨材料，按下文原始证据和播放覆盖规则取证。

业务端返回 `capture.schema=native-scrcpy/v1` 后，本 Activity 的 Agent 直接操作已绑定的连接。沿用预检交接和本单锁，从新鲜控件树选择实际目标，树不够时看截图。核对 `capture.command` 文件摘要与 `capture.sha256`。把 `capture.env` 叠加到子进程环境，将 `capture.args` 原样作为参数数组传给该命令，追加 `--record=<本单原件目录>/<EID>.mkv`。需要录制时限时追加 `--time-limit=<本单已批准秒数>`。命令直接启动固定 scrcpy。由 Agent 选择开始时机，保存实际子进程句柄，看到同片完整播放后向自己的录制进程发 SIGINT，并等待正常退出和媒体写完。不要选择其他 ADB 端口、设备或旧录制器。

开始和停止前分别按这条连接读取手机原始输出，存入本次独立文件。每组观测的 `activity` 为 `dumpsys activity top`，`window` 为 `dumpsys window`，`audio` 为 `dumpsys audio`，`sdk` 与 `serial` 分别来自 `getprop ro.build.version.sdk`、`getprop ro.serialno`。先取抖音包 UID，再以该 UID 查 `cmd package list packages -U --uid <实际 UID>`，保存完整输出为 `uid`。核对当前详情页 FeedParam 的 aid 为目标 VID，并且只有该包正在发出未静音的媒体音轨。两组原件分开存。`serial` 观测文件内是物理串号；传给 scrcpy 的 -s 使用已验证的 ADB 连接地址。用 FFmpeg 从实际 MKV 提取 16 kHz、单声道、PCM S16LE 的 WAV。

导入清单写入 `originals_directory` 下的 `native/qualification-proof.json`。顶层填写 `schema=activity-evidence/v1`、本单 `identity`（workflow 字符串 102、task_id、run_id、run_tag）及按实际 VID 索引的 `qualification_evidence`。该 VID 的记录填写 `capture_schema=native-scrcpy/v1`、`video_id`、`expected_run`、以本轮 run 开头的 `evidence_id`、`serial`（连接地址）、`local_owner`、`required_seconds`、从受管回执取得的 `client_sha256`（capture.sha256）、`server_sha256`。用绝对文件路径 path 与实算 sha256 引用 `recording`、`wav`、`coverage_json`、`coverage_image`；`observations.before` 与 `observations.after` 分别以以上六个键引用各自真实文件。保留实际运行日志与退出状态。

五帧、帧图及索引放同一受管目录的 `receipts/`。覆盖索引保存 `recording.sha256`、`sheet_sha256`、五个 `panels`，每帧交 `label`、实际 `pts_seconds`、`frame` 和文件 `sha256`。根据实际看过的帧交 `visual_observations`，至少一项、最多三项不同 `label` 与该帧简洁所见 `text`。素材、字幕、时间和回执只从本轮实际原件产生。

后续原帧没有数字时码而进度条仍清楚时，可提交同一来源的 `duration_anchor`。A 帧必须真实显示从 `0:00` 开始和该视频总时长。锚点填写 `video_id`、当前原录像的 `recording_sha256`、A 原帧的 `frame_sha256`，以及 A 帧中真实进度线的 `rail`（图像像素 `x`、`y`、`w`）。服务用该段原录像重验连续播放轨迹、五帧和完整播放边界。进度条也不可见、时长无法确认或连续性不成立时，保留未知。

原件齐全后，以同一 VID 调 `qualification_prepare`，保留当前实际政策、宿主转写、覆盖与 `original_sha256`。Agent 根据本轮原图和转写、逐字引述原文及原政策作判断。用 `qualification_submit` 交 `video_id`、准备回执的 `original_sha256`，以及 `proposal` 的 `verdict`、`reason`、`quote`、`policy_quote`。提交后以 `qualification_readback` 独立核同 VID、结果和决策 run。准备、提交和读回按各自真实回执记录。缺音轨、覆盖、来源或受信转写时保留 unknown。

公开链接无法直接交给抖音打开时，按当前控件树或原图找到可见的原生入口。打开详情后，从当前视频的分享面板只选择「复制链接」，保存复制成功的原件。已确认当前设备通道允许且支持粘贴时，可从未提交且焦点已核实的搜索输入框读回本轮剪贴板结果。旧注册运行从该份实际复制的短链出发，以其授权的 `link_resolve` 核读跳转。原生运行用当前受管连接的前后详情原件核对同一 VID。跳转目标为 `www.douyin.com/video/<VID>` 或 `www.iesdouyin.com/share/video/<VID>/` 时，核数字 VID 与交接值一致。派单链接、由 VID 拼出的深链、相同作者或画面都不能单独证明身份。缺少同一视频的读回时保留未知，达到合同取证条件后才进入录音。

## 现场执行

采用上述原生录音契约时，资格子 Agent 按上节完成取证、政策判断及提交，随后交接给主 Agent。本节的注册工具名称仅供冻结的历史方法。

定位视频、选择播放和调整页面状态都由 Agent 现场判断。设备工具分别读播放状态、启动录制、停止录制和提取音频；每次收到回执后再决定下一步，录制工具的结果不能替代 Agent 对资格的判断。

判断下一步手机操作时，按冻结的 `business.observation_mode` 执行。默认 `tree_first`，每次页面变化后先调用 `phone_tree`，用当前树的节点文本、状态和边界确定目标。树读取失败、为空、已过期，或缺少本步所需的字段或唯一目标时，立即用 `phone_screenshot` 取当前页面的原图，由 Agent 看图决定本步；截图路径和摘要不能代替实际画面。下一步重新按同样顺序取证。`vision_only` 直接看每一步的当前原图。两种路径都要求目标清楚，动作后核对新页面。

记录本步实际使用的观测方式和原件。截图可以支持其可见事实；提交身份、数值或发送证据时，还需满足冻结合同。工具若只接受树证据，保留截图并把该项标为证据不足；不得将截图当作树或推断缺失字段。沿用预检的设备绑定和有效租约，出现重新连接、owner 变化或现场冲突才重新核对。

## 输入与交付

输入本人已领取VID/规范链接、来源、公司冻结资格政策及版本、设备与实际账号上下文、录制/ASR/判断/保存工具、本次明确覆盖范围和截止。覆盖是全片还是获授权的前N秒，以本次合同为准；不从旧手册自动套“前5分钟=全文”或默认3倍速。

输出每VID `matched/rejected/unknown`、真实理由/政策、cached或fresh、原判断run、当前原生身份与音频/转写证据、持久判定读回。只有有效资格结果能交采集。

开工时核冻结政策、覆盖和捕获配置、设备锁及已认领 VID。当前原生视频身份、实际录制路径及媒体原件均在本活动执行时取得，并由后置验收核对。命中旧 matched 时，先核原判断证据与本轮原生身份；原件不可读则保留历史结论并交付未决，不凭旧转写通过，不重写原判断来补缓存证据。

## 操作

1. 复用本轮预检账号、认领租约、精确 VID 和原生取链原件。确认当前视频、公司政策和授权覆盖。缓存仅限同 VID、公司/租户/政策、原判断证据均独立可核；保持原 judgment_config.run_id，交本轮原生身份与缓存来源。
2. 新判断按合同核实际 SDK、已批准捕获策略和可用的捕获/音频/转写/持久工具。SDK31 仅在本次输入选中时按[限定捕获策略](references/sdk31-capture.md)核验。技术前提不足时保留 unknown，不安装软件或启动旧程序。同轮只停止本人的录制，不碰外 owner 或未知在途录制。
3. 从当前树或原图定位唯一播放入口。Agent 逐步选择动作并读回。用空参数的 `phone_record_status` 只读播放与音轨；确认同 VID 且 `output.result.observation` 含 `capture_ready=true` 后，才请求一次 `phone_record_start`。未就绪时重新观察本轮实屏并选择单步操作，避免用录音请求试探。开录音工具只核当前播放原件并启动录音；播放或音量状态不明时，先核同 VID、同包的原生现场，不凭工具重试来恢复。核同包唯一可归属的原生音轨、非静音、实际播放速度及真实覆盖。按剩余额度保存首末 SDK、音轨、录制及音频文件的真实摘要和时长；多轨、静音、来源不明不判内容拒绝。全片任务按下列五帧标准验覆盖，授权部分范围须如实注明。
4. 只把已核同片音频交实际获准的转写能力。核文件摘要、真实时长、服务限制、原文及服务回执；无语音按公司冻结分支，超长、捕获无效、401/429 和网络失败保持未决。不得用标题或旧稿填补。
5. 本 Activity Agent 对照原公司政策、转写原文及同片画面作唯一判定，给出 matched/rejected/unknown、逐字引文、帧标签及依据。缺必要材料不提交可消费结论。使用该活动已授予的持久提交和独立读取能力，保存同 VID、公司、政策、原始证据与真实结果。未知写入只核原动作；没有受控提交能力时留下证据并报告阻塞。

全片任务在开始录制前先观察能否从本轮详情明确回到播放起点。先确认同 VID 的音轨可录，启动本次获准的录制并读回已在录制，再由 Agent 选择同一详情中可证实的回到起点或重播入口。看到归零及开头后连贯录到末尾，并保留结束或首次回到开头的画面。若界面没有可信的复播入口、已错过起点或剩余录制预算不足，保留已得原件与未决结论。禁止猜时间或重发录制请求。

全片覆盖应能从本轮同一原视频复核归零、开头、中间、末尾、循环回开头或明确播放结束。保留真实解码 PTS、源录像摘要、五帧图及索引；用画面可辨的文字或场景逐项标帧，不能用标题、封面或单帧证明完整播放。已录范围内可以重取原帧，不用再录一遍。保留文件名及工具实际返回的摘要、ASR 和判定回执；媒体与结果交按合同同 VID 的可读回原件。

提交时引用本轮原生视频链接、音频、转写和画面的成功动作名。缺少本次已获授权的证据或通用记录写入能力时保留 unknown。截图、输入文件名及 Agent 自述不能代替实际音源和转写。

语音转写 `asr_transcribe` 的单个 JSON 参数只含 `audio_action`，引用本次成功的 phone_record_audio 动作。
提交前用 `record_read` 按交接的 VID 读回原行。资格交付的标题用该行持久 `title` 原值，页面显示的标题只作为现场观察。仅当当前运行仍持有原认领、资格尚待判定、没有本轮已持久结果时继续。用 `record_update` 提交一个 JSON 字符串。外层包含 `key`（video_id）、`expected`（原行的 video_url、discovery_metrics、process_status、harvest_batch、judgment_status、judgment_config、transcript）、`changes` 和 `receipts`。changes 仅填判断状态、理由与 judgment_config；判断状态限 matched/rejected，技术失败另报 unknown。receipts 提供 `asr` 和 `company` 两个原成功动作名，分别为本轮转写和公司政策回执；工具直接读取它们保存转写、摘要和来源身份。Agent 不能提交自己改写的 transcript。判断的 quote 和 policy_quote 须逐字对应转写及冻结政策。

在 changes.judgment_config 的 registered_proof 放实际录制起止、画面、录制前后链接与 coverage 原件的动作引用；字段为 record_start_action、record_stop_action、frame_action、video_before、video_after、coverage；播放器正常播放隐藏数字时码时同时提供 duration_anchor。时间点、帧与媒体关联以本次原件核对。保存原写入回执后用 record_read 再读同一行；遇状态冲突保留本次结果未持久化的事实。

纯视觉需要持久化可见事实时，先从本 Activity 的 phone_screenshot 取得原始 PNG，再调用 `visual_observe`，args 含一个 JSON 字符串，对象只含 `image_action` 与 `fields`。前者取该截图的实际动作名，后者只列本次需要的可见字段。读取返回的 raw_object_fields，并核 task/run、activity、profile、serial、image_action、image_sha256 与独立 verifier 回执。一张图缺字段时保留 null；屏上明确的 0 保留原文。

纯视觉取链时，每个链接证明对象在原八个动作外增加第九个键 `observations`，值是「本轮手机截图动作名 → 针对该图的 visual_observe 动作名」的映射。对首次粘贴留下的 before 图、复制后确认空输入框的 field 图、最终粘贴的 result 图分别取 search_value；空框须明确为 EMPTY_FIELD。detail 图取 share_bounds，panel 图取 copy_bounds。若需点安全搜索框，用动作前的新截图取 search_bounds。只使用各自原图的像素边界，份数、顺序或前后剪贴板结果不足以证明本次复制时交未决。 录制前后各取独立的 video_before、video_after 链接证明，分别内含各自 observations，不在提交顶层混放。frame_action 引用两次取链之间、本轮实际录制期间该视频的画面。

本次判断的 registered_proof 同时交现场 frame_action 与 `coverage`。frame_action 引用录制期间的现场原截图；coverage 为 A、B、C、D、E 五个对象，每项用 `label, frame_action, observation_action` 关联原帧。读取实际录像帧数和时间索引，用 `phone_record_frame` 取同一连续原件中的帧。由独立观察逐张认出播放状态和画面，B～D 中 1～3 张保留可核实的画面要点。数字时码出现时按原文读回，缺失的时码保留 null。录像原件、帧的实际 PTS 和画面均须可读回。SDK31 无录像画面时仍按本轮支持的可信同步原件验收，缺原件保持 unknown。

正常播放隐藏数字时码时，在 `registered_proof.duration_anchor` 保存 `image_action`、`observation_action`，分别引用本轮核实为同一视频、显示原生总时长的现场原图和它的独立判读。可以从同一详情的进度浮层取时长。随后用同一连续原件中的五个有序原帧和邻近画面，核实开头、末尾和循环边界或明确播放结束。若录制从播放中段开始，选随后被完整覆盖的一轮。逐帧 PTS 用于核对录像内的先后和连续性。发生跳转、暂停、换片，或仅有重复单帧、片长、音频总时长时，交 unknown。不得给隐藏的播放时码补值，也不得用录像 PTS 充当屏幕数字。

动态 101 交接可只冻结 VID、全片许可、捕获和 ASR 上限及各一次额度。原生总时长与本轮完整覆盖、WAV 时长和 ASR 回执相互核对。历史任务可在 `scope.qualification_input.coverage.source_duration_display_seconds` 或顶层 `qualification_coverage_seconds` 冻结来源时长。两处同时给出须相等。`capture_max_seconds` 是捕获上限。原生总时长无法核实、同片身份或完整覆盖未获证实、超捕获或 ASR 额度时，保留 unknown。

## 成功条件

本次所有目标VID都有可验证的真实资格结果。保留逐VID的真实判断、持久读回和原始证据。如果所有已认领目标均由原政策真实判为 rejected，提交完整执行提案并注明「无合格视频」，由主 Agent 按原始证据判为 empty，流程进 cleanup。只为独立验收通过的 matched 视频提供采集资格。存在捕获、ASR、身份或工具未知则相应VID为unknown并交partial/blocked，不能按无合格视频收尾。不打开评论采集、不评分、不替后续活动报完成。

## 副作用

获授权的详情导航、由 Agent 现场决定的播放、本人的录制进程与音视频/转写工件，以及原资格判定持久化是本活动副作用。实际音频送当前批准ASR（现役为DashScope），候选在当前 Activity Agent 内读取原材料，历史方法按当前冻结的授权使用判断服务；记录实际服务/模型，不新增数据接收方。不采评论、发送、切号或改政策。

## 结果与验收

业务交付的一级键为`outputs.Video`（数组）。逐项按合同字段交值，证据另放 handoff。

按冻结合同交付结构化 `outputs`、`handoff` 和证据。引用本轮工具实际返回、可独立读取的原件位置和摘要，保留同一对象的动作与前后读回。未知或缺项逐条列出。最终读回核验签名、原件和持久结果。

## 宿主恢复能力声明

恢复次数、授权范围和截止以本单为准。已确认成功的动作不重复执行。

<!-- agent-recovery-policy -->
```json
{"agent_recovery":{"max_additional_turns":1}}
```
