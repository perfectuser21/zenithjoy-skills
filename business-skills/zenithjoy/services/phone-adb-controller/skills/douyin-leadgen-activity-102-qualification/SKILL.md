---
name: douyin-leadgen-activity-102-qualification
description: 交出有证据的视频资格结论。用于核对目标视频、录音转写并按公司政策判断资格或接手同一 Activity；不执行整个工作流。
metadata:
  version: 0.12.20
  primary_execution: agent-v1
  activity_ref: douyin_video_processing.qualification
  activity_version: 3.6.22
  validation: awaiting-real-run
  support_files: []
  method_role: single-activity
  instruction_dependencies: self-contained

---

# 交出有证据的视频资格结论

**本活动怎么执行和接续**

沿同片录音、覆盖区间和转写请求核对。已提交只取原响应，音频断档或无词不构成再次计费依据。

先核合同、范围和上次动作。已生效只补交件，结果未知只对账。确认未执行且原权限、预算仍有效，优先复用下文允许且已冻结的适用脚本。无脚本或现场变化时，原线程按本方法用获准工具从断点接管。核实业务结果，在既有证据中保留失效条件、有效操作及未决项，供后续查重和复测。本轮不改冻结版本。

仅执行 `douyin_video_processing.qualification`，使用业务合同版本 `3.6.22`，按当前冻结合同中实际启用的资格方法及公司政策执行。本 Activity Agent 读取本轮原件作资格判断。历史运行保留它领取时冻结的方法。

## 合同、执行提案与独立验收

历史全部排除时，先独立核冻结的非空 VID 全集、同公司持久行和逐条排除原件。每条须确证历史终态或同片自有作者，无有效或争议认领。空范围、零评论本身、争用或缺证均待核。仅全数确证时只读交 outputs.Video=[]、outputs.Run.metrics={excluded_count:实际排除数,eligible_count:0}，附 evidence.run 的 scope、exclusions、readback 三个真实非空引用。核实后记 done，交 collection 只读核对。不伪造本轮 rejected，不认领、不录音、不采集、不写入、不送 103。此分支到此返回。

按本单冻结的 Activity 合同、公司政策和交件要求执行。子 Agent 直接读回关键业务结果，把原始回执与未确认项交给主 Agent。主 Agent 据此判断后续步骤，最终交付可从业务系统独立读回的记录。

预算只引用冻结Activity Contract的 `budget` 与本run原绝对截止：业务受 `run.deadline_ms` 约束，收尾受 `run.cleanup_deadline_ms` 约束，实际可用时间取适用Activity预算和相应绝对截止的更早者。换Activity、恢复或新工具调用不重置剩余时间；不得挪用收尾窗口新增业务。

恢复时沿用原 Task、run、动作身份和已完成成果。在本单授权和原截止内处理可恢复问题。写入、控制或发送结果未知时，先读回原动作和目标状态；未确认的动作不得重发。

## 执行上下文与工具边界

<!-- shared-capabilities -->
```json
{"shared_capabilities":["android.ui-tree","records.dedup"]}
```

子 Agent 按冻结声明和本单授权选受信宿主的稳定版只读脚本。先核能力 ID、冻结版本与实载摘要，一致才调用。旧执行器禁用，历史脚本和 reuse-map 只供溯源。仅处理本租户、本公司、本轮已授权的最少脱敏数据，不传凭据、原始身份或跨单缓存。手机当前树用 `android.ui-tree` 批查完整标签，如 `{"xml":"…","labels":["我","分享"],"screen":[720,1280]}`，按实屏填宽高。只在 count 为 1 且 center 非空时核对候选与控件归属，换页即失效。旧版不支持或标签不明时用 `{"xml":"…"}` 本地筛选，信息不足看截图，禁止盲点。本批稳定键用 `records.dedup`（`{"keys":["甲","乙"],"known":["甲"]}`）按从零起的下标筛重，不能替代正本查验。

在工作目录用 `node "$CECELIA_CAPABILITY_CLI" run <id> <相对输入.json>` 批查。留参数、版本、停止原因和原回执，按输入逐项对照输出与原件。同版同参同原件复用已核结果。缺入口、版本不符、漏项或报错时弃用可疑输出，Agent 按下文原生方法接管，无法核实就交缺口。

仅获准修复时用 `node "$CECELIA_CAPABILITY_CLI" show <id>` 查只读转换，以 `node "$CECELIA_CAPABILITY_CLI" propose <id> <相对候选.py> <相对输入.json>` 交独立验收。`pending:true` 只在隔离环境用 run 复测原失败和正常样例，不直接运行候选。独立核实输出且另有接纳授权才用 `node "$CECELIA_CAPABILITY_CLI" accept <id> <候选版本sha256> <相对输入.json>` 并读回版本。不替换本轮冻结版，禁止重放业务动作。

从当前窗口提取操作候选，保留同名项。给每个已启用、可点击的节点（或最近可点击父节点）分配候选编号，列出标签和必要的同一行标识。仅当标签和行身份确定唯一目标时才按本次边界操作。缺失或歧义选 0，不点击，补读局部或看当步截图。页面变化即失效，重新观察。编号不能证明身份或授权。

子 Agent 只读自己的 Activity Skill、本单冻结输入和前序真实交件。按字段取证，保留完整原件，只回显关键值、差异和引用，缺证定向补读。不调用自写业务脚本、业务代理或预置执行器。只用本单授权的原生工具和上述受信只读能力。涉及数据时，先核冻结公司配置与政策来源，再用获授权的 PostgreSQL 客户端核实际表、列和约束。

仅在获授权的原生客户端进程内读取本轮凭据引用。命令行、终端、日志和交件都不得输出连接串、密钥或原生异常。出错仅报脱敏错误类别、操作和未决范围。无法保证时停止。不调用业务服务、业务脚本或预制代理。涉及数据库时，按冻结授权直连 PostgreSQL，用参数化查询限定租户、公司、line 和目标范围。以原生读写和提交后独立读回的原件验收，不拼造旧协议回执。

只保存授权范围内的实际来源标识、表和字段、条件与非敏感绑定值、Task/run、时间及真实查询结果。写入须另有授权，用事务和原子条件防并发，核原行版本或唯一键、受影响行数、返回主键与提交结果。提交后另起查询独立读回同一行。冲突或结果未知时查原动作，禁止重写。缺实际证据或合同要求的签名时交未决，不代签。

按冻结任务身份、公司/租户、对象范围和截止执行，保存本轮原始业务响应。未知的副作用先读回原动作。缺少所需能力时交已有证据、具体缺口和 `blocked/tool_unavailable`。

**录音前先核判重交件。** 按本轮判重交件 evidence.claim.readback 的实际引用读取领取原件，不猜文件名。逐项核对全部 Video 的行 ID、VID、本轮领取批次和有效租约。单片出现额外对象、错批次或引用缺失时停在交接处，退回判重核实，禁止重领。 对同一 VID 核对实际评论总量、队列与原件，不因命中缓存或已有转写而省略。零评论不转写，不启动录音、百炼或评论采集，交原单收尾。未知或冲突先交判重补证，不靠标题、画面或已采数猜测。已发生副作用先读回，不重复提交。

## 通用底座 1.0 直连设备

正式派单时核主 Agent 交来的本次任务身份、受管分配和已认领租约。用同一设备的 `adb -P <adb_port> -s <adb_serial>` 现场操作。树用 `shell -T uiautomator dump /sdcard/window.xml`，成功后再用 `shell -T cat /sdcard/window.xml`；当前树读不到需要的信息时用 `shell -T screencap -p` 看原图。每次页面变化都重新观察，再决定一步。

先在同一视频上核对视频 ID、音源与原生总时长。录音、转写和资格读回均由本 Activity Agent 现场执行，不能拿另一条视频或文字猜测补齐。

用 `SELECT` 读取 `zenithjoy.leadgen_videos` 同 VID 的归属、租约及原资格记录，并对照冻结公司原件核本轮政策。历史判定用于本轮时，须核原判定运行、政策、原件、实际 verdict 和当前采集写入的前置条件。只接受本轮资格回执的采集合同，历史 `matched` 保留原判断活动与 `judgment_config.run_id`，本轮交历史来源和受阻原因，不将其作为可采交件。

**核实政策原件。** 从本轮预检和判重交件核对冻结分配的来源摘要、公司、租户、业务线、政策 ID 和版本。按同公司、租户和该版本读 `zenithjoy.company_config_versions` 的 `snapshot`，与本单原件及 `zenithjoy.tenant_company_profiles` 同版启用记录核对 `runtime_config.video_judgment` 和政策身份，保留绑定本 Task/run 的查询原件。若 `zenithjoy.company_config_runs` 有本轮副本须一并比对。仅缺副本且合同未指定必须有该副本时，已有上述一致原件即可继续。不得补写副本、猜用最新版或在版本无法追溯、来源冲突时判定。

**核实录音和转写授权。** 录前复核主 Agent 交接的 `source_sha256` 与本轮同租户受管分配一致，从 `context.credentials.provider_env_files` 定位唯一获授权的 DashScope 服务引用。仅在请求客户端进程内取值，不展示文件内容。确认本单允许向百炼提交此音频，从获授权的服务配置核对地域、官方端点、模型、凭据引用的归属、服务时长和文件上限。缺交接时先向主 Agent 取原件。不能从公开文档推断本单地域或凭据。凭据、授权、可核验的原件或必要写入条件缺失时保留 unknown，不提交音频，不自行签章，不代签或代造服务回执。

按冻结的 `scope.qualification_input.coverage` 和合同核对 `max_capture_sessions`、`capture_max_seconds`、`max_asr_calls`、`asr_max_request_seconds`，逐项扣除本轮已用次数与时长，核对本单剩余额度、租约与剩余时间。未知请求先查原回执。除非授权明确限用免费额度，不把查询云账户免费余额设为前置条件。在本单已有费用授权与预算内直接提交一次核实的音频，不发送探测请求。服务拒绝时按实际错误区分地域、鉴权、限额或其他原因，保留脱敏回执，不重发。

**现场纯音频取证**

云手机沿已成功的 scrcpy 3.3.4 录音方式执行。录前核对本单分配的受管 ADB 地址、原端口、受管进程和完整 adb_serial，确认同一设备状态为 `device`。仅让录音进程使用原客户端（`ADB`）并继承该服务器端点，显式选中本单设备，不试默认端口或其他设备。该版会请求 `adb start-server`，没有禁止自启的选项。只在原服务已运行且上述信息一致时开始，不另行启动或替换 ADB。

云手机必须用 `--force-adb-forward` 正向转发，禁止回退到 reverse。此选项只选连接方向。配合下方纯音频选项，用 `--audio-codec=flac` 把播放音轨录入 Matroska 音频文件（`.mka`），用 `--no-audio-playback` 关闭本地回放，手机端仍按抖音原生 1.5 倍播放。核实原件是单条 FLAC 音轨，再按原流程核对覆盖并切片转写。

若出现协议错误、受管进程变化、设备离线或未授权，仅停止本单录音，保全原件和脱敏日志，交主 Agent 复核原连接。不能仅凭 reverse 清理报错推断故障原因。原连接未恢复则交设备维护，不改密钥、不代确认授权、不重连设备、不重启或清理共享服务。以下重试均须先复核原受管连接和本单租约。

若同一应用报告多条 `started`，先在录前比较目标播放、暂停和恢复时的音轨身份、AudioFlinger 活跃混音轨与帧推进，结合原生进度核实实际音源。状态标签或相同 UID 都不足以证明是否混音。若确认仅有本应用残留播放，且本单已独占设备、有权关闭应用、无其他在途操作，可在录前关闭并重开抖音，核实本人账号、原 VID、倍速和单一音源，不清除数据。音源仍不明时不录。录制覆盖区间内不做暂停试验。

启动未就绪时，先区分连接异常、传输未退出和音轨未建立。检查原进程、输出文件、设备响应和剩余时间。传输显示完成不等于录制已开始。先观察原会话能否恢复，必要时仅结束本单失效进程并确认退出。核对计次依据，分别交代启动尝试、实际录制和转写的已用与剩余额度。不重置额度，不因无文件推定免费重试。若合同未明确启动未就绪是否计次，查本单计次回执。仍不明确时只恢复原会话，不另启录音，也不把未知报成额度耗尽。允许时针对原因调整启动条件再试，不能继续时把具体限制与原件交主 Agent。


1. 录前录后身份原件各自保存。用同一租约和冻结 ADB 连接核 `dumpsys activity top`、`dumpsys window`、`dumpsys audio`、`getprop ro.build.version.sdk`、`getprop ro.serialno`。核当前包、FeedParam 的 aid 与精确 VID、物理设备和前台一致。用 `cmd package list packages -U --uid <实际 UID>` 核有效播放音轨唯一归属抖音，混音、静音或来源不明不放行。
2. 核实目标 VID、原生总时长和原倍速，设置并确认抖音原生 1.5 倍。先读控件树，树不足时截图只用于找控件、读原生时间条或核对设置。无需视频帧，不抓片头、不做画面对比、不录屏。先暂停并定位授权起点，确认实际位置后让录音先就绪，再播放。按授权原内容秒数除以 1.5 估算有效播放时长，按剩余预算为音轨建立和收尾预留余量，等待就绪不设固定短超时。余量不计入内容，不能用估算替代实测。
   **滑动松手即播放时**，普通滑动结束后的截图不能证明暂停在零位。录前确认同片、当前可见的原生进度条和手势能力。能暂停在零位就沿用普通路径。否则只在支持同一手势分段操作、能可靠释放且仍有授权和时间时，由 Agent 根据当次界面定位滑块，用同一连接按下、移到起点并保持。核实同片时间条当前值为零、总时长一致，且播放未推进。保存按住原件。不能核实就结束手势，不启动录音。不复用历史坐标或尝试次数。

   走保持路径时，现场适配同一连接后只调用一次下文的 `guard.held_start(hold, zero, start, read, stop, recording, play_ms)`，不用历史坐标、固定等待或长片采样时刻。hold() 提供上下文，进入时按下并移到起点，退出时只释放本次手势一次，进入中途失败须自行清理，禁止吞掉异常。zero() 每次独立核实上述同片零位、未推进、权限、账户和音源，有预览无实测就返回 False。start() 启动本次录音并接好守护，stop() 只收尾本次进程，未创建时无操作。read() 在原截止内有界等待读回，返回 recorder_window 的 log、alive、protected、remaining_ms，最后复查立即读，含最新退出状态。用本次 audio_plan 的 play_ms 和准确录制路径。回调均由当前 Activity 绑定，缺能力不按下。
   返回松手前后单调纳秒，勿再点击。异常核实手势与录音实际状态，释放未知不重发。返回时间只定位后续采样，不能证明起播或覆盖。松手后立即按下文独立探测，失败不送转写。

3. 优先用同机已核实适配当前 Android SDK 的同目录 scrcpy 客户端与服务端，确认实际加载的两端版本匹配。使用 macOS 上的 scrcpy 3.3.4 录音包时，先从本机受管清单核实实际目录、客户端、配套 lib 和 scrcpy-server。仅对本次录音进程及其版本探测设置 DYLD_LIBRARY_PATH 指向同包 lib，SCRCPY_SERVER_PATH 指向同包服务端。用同一环境核对版本输出的编译与链接依赖。若缺动态库，在播放前先找齐同包依赖并复验，不混用系统版本、不写死路径、不改全局环境。Agent 依据现场自行决定调用方式、开始时机、启动等待和结束条件。核版本选项后从实际分发的本活动正文提取首行为 qualification-guard-v1 注释的唯一 Python 代码块，核版本和摘要，在本单隔离目录存为 `guard.py`，用 Python 3 导入，不回显脚本全文。先调用 `guard.audio_plan(adb_serial, filename, duration_ms, speed, budget_s)`。filename 为本单未使用的 .mka 文件名，duration_ms 为原生总毫秒，只有整秒显示时仅为排期取下一整秒上界，切片仍走整秒核验。budget_s 取本单剩余捕获、租约、业务截止中最短者扣除收尾余量后向下取整。按返回的播放毫秒估算复核预算。仅在本单授权、同一 adb_port 与 adb_serial 及配套环境核准后，用受管 scrcpy 加返回的参数列表启动一次，禁止 shell 拼接。禁麦克风和录屏。观察本次进程和音轨就绪，为启动等待预留预算，不能把启动延迟算入有效录制。未就绪时不消耗目标播放片段，未知先查原 PID 和文件，不并发重录。仅确认进程已退出、原件不可用且同一租约、额度和时间仍有效时，按授权重试。
   **判定录音就绪。** 启动进程后先核本次 PID 并接好独立停录保护。仅在启播前，将当前录次 scrcpy 的标准输出与错误流合并，以原行交 `guard.recorder_window(log, recording, alive=..., protected=..., remaining_ms=..., play_ms=...)`。调试原件留在本单隔离目录，不回显设备参数。从同一已核进程启动时开始累积原始日志，传本轮命令指定的准确录制路径、原 PID 仍存活及独立停录保护已接管的读回。每次按单调时钟重算最早有效截止，扣除尚需的控制与收尾余量后向下取整为 remaining_ms，play_ms 沿用本轮 audio_plan 结果。不要把等待时间加回。文件大小和静音期间是否已解码出首包都不能单独判断就绪。

   observe 在原截止内等缺失的日志，未知格式按原生进程和音轨证据接管，不另启一份。stop 不启播，按原守护只收尾本次进程并核退出。ready 仅表示启动证据和时窗满足，仍须复核同片零位、账户和音源再单次启播。前三项日志齐全仍可能全程静音，首段静音也可能随后有声。按本次实测的封装、解码延迟和原探测截止取证，不用固定 2.5 秒作结论。启播后切换到 probe_started 和 capture_action，不再用整段播放时长判断剩余时间。录音结束也不能凭启动日志认定覆盖。

   现场脚本从独立文件或 `bash -c` 执行，不用 heredoc 喂给 shell。启播用 `adb shell -n -T` 或给该命令加 `</dev/null`，防止读走后续指令。音轨就绪后，再确认本机独立停录保护仍接管本单录音 PID，再启动播放。按实际有效播放计时，不等 adb 返回，最迟在授权截止前停录。确认录音进程退出后完整解码原件，核对实际覆盖。
   用独立守护在每次采样和本机计时唤醒时调用 `guard.capture_action(vid, current_vid, ready, started, remaining_ms, failed=...)`。传目标与最近核实的原生 VID、原生音轨就绪事实、下方 probe_started 结果、距原有效截止的剩余毫秒。已证实录音故障、错片、混音、失权或必须中止时传 `failed=True`，立即停录。短窗 ffprobe 未返回、截图传输慢或 AudioFlinger 复读超时只记相应探针缺证，不覆盖已有有效读数，不计故障。录前可用本次录音进程的音轨建立事件确认就绪，无需等文件字节增长或 ffprobe。未就绪不启播。
   仅短片已就绪并启播、局部断音只损坏当轮，且已核实同片、原生 1.5 倍、唯一音源和音轨恢复时，保留原录次，传 `round_lost=True, recovery_ms=所需毫秒`。按实测进度保守合计至下次自然回绕、一整轮上界和停录复核余量，计入观测误差，向上取整。锁定该新轮和原有效截止（含本次录音进程上限），只被动取证，不按预写轮数或固定启播时长停录。每次更新到同一终点尚需的时间，回绕后只计该轮实测剩余时长上界及余量，不重算整轮、不顺延。缺可靠估计、余量不足或该轮再损坏即停。
   observe 由 Agent 在原期限内换法取证，已启播不重启。continue 按原计划继续取证。stop 立即停本单 PID。到实测终点及时停录，不等待截止。传参异常、守护异常或结果不明交 Agent 核进程、原件与余量。保留调用参数摘要、时刻、返回值和停因，三种返回都不能放行转写。停录后必须复核录前录后 VID、音源、全解码和覆盖，并调用下方 `guard.verified_pcm(source, vid, recorded_vid, start, end, **evidence)` 取候选字节，写入全新单声道 16 kHz s16le WAV 后按第 6 步调用内嵌脚本复验。recorded_vid 取录后原生读回，evidence 传下方独立边界与覆盖参数。无字节、缺证或不通过交 unknown。
   **录前试读，录中被动只读。** 先核同片起点、倍速、显示取整方式和时钟映射。试读已有原生事件，MediaSession 停止或位置失效、无日志时改查控件树，树不足用授权的单次截图读原生时间条。确认读数新鲜、能区分当前与总时长，预备探测窗内、片中和接近终点的限时采样。无可行通道先换方法，不空耗录次。
   树只有 SeekBar 边界而无当前位置时，在原生截图中核实实际可见的轨道端点及滑块中心，不用控件外框代替轨道。只读已释放后的同片播放原图。若无数字读数，可用下方 `bar_advanced` 比较两次原生条读数，每项按 VID、已核播放状态 playing、单调毫秒、轨道左右端、中心、读数误差上界（像素）传入。误差未知、条隐藏、布局变化或预览图均不能用此法。仅把结果交给 `probe_started` 结合本次有效音频判断推进。不能据此换算精确秒数、认定完整覆盖或把回绕当作前进。短片仍独立核自然终点或回绕及完整单轮。

   启播后只按计划取同片进度，保留每次原件、VID、当前秒、总秒和请求前后时刻。默认不点击，不暂停、不拖动、不录屏。无有效日志且时间条隐藏时，仅可用事先核实只读展开原生时间条、不会跳转或暂停的控件。展开前后复核同片、倍速、播放状态与连续进度，留存原件。不能确认则不点，改用另一种已授权读法复核，仍无读数记缺证并交 Agent 换通道。本机独立计时，取证独立限时，截图超时不阻塞本机停录保护，不能触发停录。停录退出后才暂停、复核终点并恢复原倍速，扣除停录后继续播放的部分。短片核自然结束或回绕，长片只取授权前缀。
   **启播后做本机短探测。** 启播前从剩余录制、业务截止和捕获上限中取最早限制，预留停录、复核与恢复时间。按封装刷新和解码延迟预设远短于整录的探测窗，记录绝对截止，不因等待或重试顺延。读取同片推进事件或上述被动进度，并取增长原件中启播后的完整音频包，限时解码为单声道 s16le。排除启动前残音、噪声和静音后，将事件推进事实和有效 PCM 字节交给下方 `probe_started`。按已核实的来源三选一。精确事件传 `probe_started(advanced, pcm)`。仅有数字整秒时传 `advanced=False` 和实测 `vid, seconds`。仅有可校准的原生条读数时调用 `probe_started(bar_advanced(vid, first, later), pcm)`，不再传可选参数 vid 或 seconds，不虚填整秒。三者均需有效音频，只可判断是否继续，不能据此判满。命令成功、进程存活、轨道就绪或文件增长不能证明起播。保留探测时间、首个有效包时间戳和音量依据，不按首个非零样本裁头。
   窗口内已证实未推进、音轨缺失、持续静音、错片、混音或失权时，独立保护提前停本单 PID，确认退出后核原生位置、音源和完整原件。短片已结束先核完整覆盖。不能把静音判成无语音，不发百炼，不自动重录。缺精确日志不直接收尾。先查原件，窗内优先更换观测方法补证。停录后若原件不足，确认进程退出、同一有效租约、授权录次和时间充足且有未试的可行方法，主动换法试读并从起点重录。逐次记失败原因、改法、剩余额度和截止，不拼接、不盲重试。无可行恢复才交 unknown 并按第 5 步收尾。探测通过后按实测进度调整预计停录点，仍受原独立截止约束，不能按标称时长提前判满。
4. 用同一时钟记录音轨就绪、播放开始、播放结束的实际观测时间，与连续音轨的解码时间戳对齐。优先用录前录后同片播放器的原生进度或已有播放事件核实从授权起点到终点的连续播放，排除失效的媒体会话、拖动预览和缓冲。时间条隐藏时，已核实从头启动、保持原生倍速且连续播放的，可用同源音频首尾重复确认同片自然循环边界，核对重复间隔与有效播放时长，保留余量并只提取一轮。单一周期峰、文件够长或点击成功都不足以证明覆盖。进度与音轨已确认完整时直接核验切片，不再等循环。局部断音保留损坏区间原件，不拼接、不提交受损轮。仅独立核实同片新轮从头到尾连续无缺口才可取该轮。周期与整秒不符时按下方原生锚点和起止事件复核，不改读数。若仍不足，先核原件、进程退出和剩余额度，获准重录才重新从起点播放，否则交 unknown，指出缺失区间。
5. 无论成功或失败，及时停止自己的进程并确认已退出。仍持锁且同片时从原生菜单恢复原倍速并读回。失锁或到截止即停，交原值、PID、当前状态与未决项给 cleanup，禁止越权操作。
6. 用 ffprobe 核真实文件仅一条可解码音轨、无视频流，保存格式、采样率和真实时长。同一次加 `-show_entries stream=codec_type,codec_name,sample_rate,time_base:frame=pts,nb_samples:format=duration,format_name,size -of json` 保存完整帧时间轴，不筛流。用 ffmpeg 对同一纯音频原件以 `-vn -ac 1 -ar 16000 -c:a pcm_s16le` 一次完整解码为单声道 PCM WAV，保留解码文件、摘要和时间轴。按独立实测的样本下标左闭右开直接复制本次候选到另一 WAV，不再重采样。再用 ffprobe 验 WAV 的音轨、采样率及实际时长，用 ffmpeg 完整解码并核非静音。按下方命令调用一次 `guard.py` 合并复验。按实际工具、参数、原音频 `recording_path`、WAV `audio_path`、起止、退出状态、`duration_seconds`、两份 SHA256（原音频 SHA-256 和 WAV 的 `audio_sha256`） 建立证据清单，绑定 Task/run、VID、租约和原生进度原件。
   **先验切片，再用百炼额度。** 对短片，同一原件已有多轮时，优先选起止都能实测的完整中间轮。比较相邻轮的开声、尾音与波形重复点，用原生进度和实测周期交叉核对。起点保留首音，终点在本轮尾音结束后、下一轮开声前。核对 WAV 实长、首尾短段和相邻轮对应位置；若跨过实测一轮、重复片头或截掉尾音，先从同一原件重新切片并复验，不提交有疑问的片段。静音、相关峰或估算秒数都不能单独证明完整；没有明显间隙时核对连续波形与原生回绕位置，不硬减固定秒数。

   长片按原生进度和解码时间轴核实从片头到冻结授权的覆盖终点，不能沿用短片的尾音规则。调用下方离线核验前，独立确认同片、倍速、连续性、原生起止与音轨多点锚定；候选起止不能兼作边界证据。核验不通过、异常或原件不明即停在计费前，先从原件复核。仅在授权与冻结声明内复用版本化只读工具；现场修正须在隔离目录用脱敏样本复验正反例并独立核对，记录版本、摘要及差异，不改冻结包，不触发业务操作。

7. 先按原 Task/run、动作、VID、WAV 摘要和批准模型查请求意图、请求号、响应原文及用量。已核转写直接进入第 8 步，不重录、不重提。仅有意图或回执冲突只对账。首次提交时，在原授权和计次范围内，当前子 Agent 直接调用百炼官方 API，模型限定 `qwen-audio-3.0-asr-flash`。关闭客户端自动重试和重定向。按 Task/run、VID 与原动作核对已用额度及在途记录，确保唯一执行者，先持久留存请求意图及已核 WAV 摘要。只按批准格式单次提交该 WAV，不传画面、政策或其他数据。记录请求时间、模型、实际 `request_id`、状态、原始回执、文本和用量，关联音频与动作身份，不向服务响应补写字段。原件按授权私存，交件只给脱敏引用。换切片、重启、换人均不产生新额度。

   逐段保留准备 `prepare`、连接 `connect`、提交 `submit`、响应 `response`、解析 `decode`、落库 `persist`、读回 `readback` 的实际进度。失败立即保存失败阶段、时间、脱敏异常类别、最后成功点、提交状态及依据、可核原件引用及摘要、已用额度、剩余预算和已提交结果；未到的阶段不补造。留证失败同样交未决。未核清时保留 pending 和 unknown 资格，不报成功或空集。禁止吞异常、返回空文本冒充成功或回显密钥。

   - 只有准备或连接阶段的原件明确证明本动作未发送（明确未提交，`not_sent`），无在途且原授权、租约、时间和预算仍足，才可修复本地原因，从原断点恢复首次提交。
   - 结果未知只对账（`unknown`）。请求可能已发、超时断线、状态冲突或仅缺请求号时，核原请求、服务回执及实际持久结果，未核清不重发。确认已提交（`sent`）即保留结果，不因服务报错、模型不符或无有效原文再次调用。
   - 已有可信响应时，解析失败仅重读原件；落库或读回异常先对账原事务和原行，已提交只补读回，未决禁止补写。只有明确未写入且原授权仍有效才可继续缺失的写入。不重做已完成判定。分类结果不代表业务成功或写入授权。

8. 检查转写原文有无明显重复、缺段或截断。有疑点时复听对应音频，将尾词时标映回原件，对照相邻轮的末句和开声时间。发现切错时保留原请求、响应、冲突和纠偏证据，交 unknown，不再提交。遇 `ASR_RESPONSE_HAVE_NO_WORDS`，核请求、WAV 摘要、音源、有效音量和覆盖。未识别出词不能证明无语音。只有真实 no_speech 且冻结政策明确允许时才按该政策处理，否则保留 unknown。

对照目标音频、转写和原政策给出 verdict、reason、quote、policy_quote。在同公司、line、VID 及本轮有效租约内用条件 `UPDATE` 比较最新原行的 `video_url`、`discovery_metrics`、`process_status`、`harvest_batch`、`judgment_status`、`judgment_config`、`transcript`（含 null），按真实字段保存判断与原文，关联百炼原始回执及公司政策原件。独立读回原行、同版政策、决策运行、真实状态、转写及引用。冲突或未知只查原行；不能把缺证写为 rejected。

按判重交接核对同片连续性，已核且连续时不重复取链。确需重新取链时，在复制前核实本单复制、原生粘贴及安全读回能力，可能返回短链还须先核本次 HEAD 权限与合同范围。缺项不复制，留证待核。公开链接无法直接交给抖音打开时，按当前控件树或原图找到可见的原生入口。打开详情后，从当前视频的分享面板只选择「复制链接」，保存复制成功的原件。分享层已安全收起后，留在同一视频详情，按当前树和原图定位本页唯一可用的搜索入口。只点该入口一次，不退回结果页找框，不点评论框。已在搜索编辑页就直接复核。用新树和原图核唯一搜索框为空且聚焦，区分占位与实际输入。框内有旧词或其他已有输入就停，保留原文，禁止清除或粘贴。入口、动作或空态不明也停。只按授权粘贴一次，不提交搜索。读回本轮实际链接后只清已确认的本轮草稿，重读核空，结果未知不重放。用当前受管连接的前后详情原件核对同一 VID。跳转目标为 `www.douyin.com/video/<VID>` 或 `www.iesdouyin.com/share/video/<VID>/` 时，核数字 VID 与交接值一致。派单链接、由 VID 拼出的深链、相同作者或画面都不能单独证明身份。缺少同一视频的读回时保留未知，达到合同取证条件后才进入录音。

短片 SeekBar 无数值时，STOPPED/0 不能证明片头零位。按同一连续音轨实测完整中间轮的两端边界，缺证拒绝放行。

### 离线复核与异常分流 v1

在本轮隔离目录运行 `python3 -I -S guard.py < review.json`。输入是一个对象，含同一录次的 `recording_path`、`probe`（第 6 步的 ffprobe JSON）、`source`、`audio_path`（候选 clip）四个相对路径，以及 `vid`、`recorded_vid`、`start`、`end`、本录次开始前核实的捕获秒数上限 `capture_max_seconds`、单次转写秒数上限 `asr_max_request_seconds` 和下列适用的边界字段，全部平铺。只用本单授权文件和脱敏事实。只读脚本不接设备、凭据或服务。

只回显时长、样本数、音量和摘要等核对值。用 `gap_frame` 定位相邻帧 PTS 间隔与前帧样本时长的最大绝对偏差，`gap_ms` 保留正负号。结合累计偏差范围 `drift_ms` 和原生进度逐段复核连续性。时间戳抖动本身不能证明断音或连续。同版同参同原件复用结果。退出非零时按 `review` 定位缺证，帧号从 0 起。保留可测数据，不采信未核实的结果。缺字段或计时精度不足时，Agent 优先用已有等效原件按原步骤定向复核。脚本异常本身不触发重录或重提。比对原件绑定、有效音量、原生事件、额度与在途状态后再按第 7 步处理。未核清保持 unknown，不提交音频。核验值不能授权提交、判资格或写库。

- `source` 是整段一次解码的 PCM WAV，`clip` 是从它按样本截出的待验 WAV。用同一时钟把已核实的原生起播、回绕或结束事件映射到解码时间戳，以相邻轮开声、尾音和中段多个不同波形窗口分别复测周期，保留对应样本位置和偏差。无回绕时用同片原生进度或起止事件和连续音轨复核。记录独立边界 `[left,right)`，长片右界按下述路径确定。候选实际切点 `[start,end)` 不得反填边界。
- `speed=1.5` 只核原生设置。优先按同片原生进度映射。传独立总时长 `duration_ms`，只有向下取整的原生整秒时传 `duration_ms=None` 和 `display_seconds`，不要补零。长片默认严格前 180 秒，短片须有自然结束或一轮回绕的原件。仅有整秒读数不能定位切点。
- 从原件独立取目标 `vid` 和 `anchors`，每项为（原生 VID，原生进度毫秒，解码样本下标）。首项从原生零点开始，至少一个实测中间点，末项为长片 180000、精确短片的原生总毫秒，或整秒短片的自然终点事件 `("ended", 终点原件所示总秒数)`。事件必须与同片总时长显示、尾音及结束位置吻合，不能用暂停或停录代替。此精确路径只用真实事件，不把整秒转成毫秒。
- 用同一时钟将事件对齐到音轨 PTS，按各自与解码起点的有效时间差乘 16000 Hz 取最近样本，保留原始精度、时延与误差。传入起止事件相对同一解码起点的时间戳 `start_us`、`end_us`（微秒），分别取整，不得先求时差再取整或从候选样本数倒算。逐段核实 PTS、解码帧数与进度一致，无缺包、缓冲、跳转、换片或时钟漂移才传 `continuous=True`。精确路径不能唯一定位时按下条独立复核，禁止按平均速率外推。
- **长片整秒路径。** 传 `vid`、`continuous=True` 和 `seconds`，不传精确锚点、微秒或周期。每项为（同片 VID，向下取整的原生当前秒，音轨最早样本，最晚样本）。按同一时钟和连续 PTS 将请求前后时刻连同显示刷新、传输和对齐误差向外取整到 16000 Hz 样本，保留实测依据。首项须从独立确认的片头暂停零位包住启播，不能用播放中的 0 秒代替。探测取零位及后续推进，覆盖另取片中和末段。只取各次推进的首次有效观测，重复读数留原件，倒退、停滞、跳变或失联不能删点掩盖。逐段核音轨和进度连续，按实测确认 1.5 倍上限，整秒量化不足一秒仅用于排除不可能的推进。
- 直接传冻结输入 `prefix_seconds` 和 `padding_policy`。仅整数 180 且策略含连续原文“长片原生连续覆盖下限175秒、上限180秒”时启用区间。旧单或未命中仍须观测 179、180 秒，从零位最早样本到 180 秒观测最晚样本取保守外界。
- 区间单从暂停零位启播窗最早样本取 left，确认窗内启播前仅有静音，前导不算内容。优先在约 177 秒读数，按实测延迟提前准备展开，不等 179、180 同现。末次读数 s 表示 [s,s+1)，对应样本窗 [low,high]。在窗内取 right，优先取 high，179 秒取 low。按 1.5 倍上限把读数向前、后各放宽相应时间误差，整个可能范围都须在 175 至 180 秒内。保留计算与裁切依据，不把整秒当作精确事件。窗过宽先换法复测。
- 两种整秒路径都从冻结授权与原件独立确认允许送转写的样本范围 `authorized=(下界,上界)`，整段须在其中。录制余量不代表可送审余量。仅授权严格前缀且不能排除越界时不能放行，须换法补证。误差无界、跨片、音轨中断或证据冲突交 unknown。
- 另有完整短片回绕证据且已独立证实实际匀速 1.5 倍时，可沿用单轮复核。精确时长只容许毫秒取整误差。仅有整秒时传 `duration_ms=None`、`display_seconds` 和开声、中段、尾音三个窗口实测的样本周期 `loop_periods`。三项均须落在显示秒内，单轮长度落在三项范围内。不能用单峰或候选反填，不混用两套证据。任何路径返回 False 或异常都停在计费前，核验通过仍须核音源、实际音量和授权。
- 每次异常先按原动作保留阶段 `stage`、脱敏错误类别、时间、提交状态及依据、原件引用 `evidence` 与摘要、已取得的请求标识和结果，再分流。拿不到明确未发证明时传 `unknown`，超时或没有请求标识不能作未发证明。`remaining` 是核实后本单剩余许可次数。所有返回值均为恢复建议，不代表成功或提交授权。

```python
# qualification-guard-v1
import json
import sys
import wave
from array import array
from hashlib import sha256
from io import BytesIO
from pathlib import Path


def audio_plan(serial, filename, duration_ms, speed, budget_s):
    if (not isinstance(serial, str) or not serial.strip() or not isinstance(filename, str)
            or Path(filename).name != filename or not filename.endswith(".mka")
            or type(duration_ms) is not int or duration_ms <= 0 or speed != 1.5
            or type(budget_s) is not int):
        raise ValueError("录音参数无效")
    play_ms = (2 * min(duration_ms, 180000) + 2) // 3
    if budget_s * 1000 <= play_ms:
        raise ValueError("无启动余量")
    return [
        f"--serial={serial}", "--force-adb-forward", "--no-video", "--no-window",
        "--no-control", "--audio-source=playback", "--require-audio", "--audio-codec=flac",
        "--no-audio-playback", "--verbosity=debug", f"--record={filename}", f"--time-limit={budget_s}",
    ], play_ms


def recorder_window(log, recording, *, alive, protected, remaining_ms, play_ms):
    import re
    if (alive is not True or protected is not True or type(remaining_ms) is not int
            or type(play_ms) is not int or not 0 < play_ms < remaining_ms
            or not isinstance(log, str) or not isinstance(recording, str)
            or not recording.endswith(".mka") or len(recording.splitlines()) != 1):
        return "stop"
    opened = "INFO: Recording started to matroska file:"
    demux = "DEBUG: Demuxer 'audio': starting thread"
    expected = {
        "[server] DEBUG: Using audio encoder:": "'c2.android.flac.encoder'",
        opened: recording,
        demux: "",
    }
    seen = set()
    for line in log.splitlines(keepends=True):
        event = re.sub(r"^\d{4}-\d{2}-\d{2}T[0-9:.+Z-]+ +", "", line).strip()
        if any(marker in event for marker in (
                "ERROR:", "Recording complete", "Recorder thread ended",
                "Demuxer 'audio': end of frames", "Device disconnected", "Server disconnected")):
            return "stop"
        if not line.endswith(("\r", "\n")):
            return "observe"
        for prefix, value in expected.items():
            if event.startswith(prefix):
                # 编码器来自服务端，可以晚到。客户端先打开本次文件再启动音频解复用。
                if prefix == demux and opened not in seen:
                    return "stop"
                if prefix in seen or event[len(prefix):].strip() != value:
                    return "stop"
                seen.add(prefix)
    return "ready" if len(seen) == len(expected) else "observe"


def held_start(hold, zero, start, read, stop, recording, play_ms):
    from time import monotonic_ns
    attempted = False
    try:
        with hold():
            if zero() is not True:
                raise ValueError("未证实保持零位")
            attempted = True
            start()
            deadline = None
            while True:
                tick = monotonic_ns()
                facts = read()
                state = recorder_window(recording=recording, play_ms=play_ms, **facts)
                if state == "stop":
                    raise ValueError("录音不可用")
                limit = tick + (facts["remaining_ms"] - play_ms) * 1000000
                deadline = limit if deadline is None else min(deadline, limit)
                if monotonic_ns() >= deadline:
                    raise ValueError("启动余量耗尽")
                if state == "ready":
                    break
            if zero() is not True:
                raise ValueError("零位变化")
            tick = monotonic_ns()
            facts = read()
            if recorder_window(recording=recording, play_ms=play_ms, **facts) != "ready":
                raise ValueError("松手前读回变化")
            deadline = min(deadline, tick + (facts["remaining_ms"] - play_ms) * 1000000)
            before = monotonic_ns()
            if before >= deadline:
                raise ValueError("松手前余量耗尽")
        after = monotonic_ns()
        if after >= deadline:
            raise ValueError("松手超时")
        return before, after
    except BaseException:
        if attempted:
            stop()
        raise


def capture_action(vid, current_vid, ready, started, remaining_ms, *, failed=False,
                   round_lost=False, recovery_ms=None):
    if (not isinstance(vid, str) or not vid.strip() or current_vid != vid
            or type(remaining_ms) is not int or remaining_ms <= 0 or failed is not False
            or type(ready) is not bool or type(started) is not bool or type(round_lost) is not bool):
        return "stop"
    if round_lost and (not ready or not started or type(recovery_ms) is not int
                       or not 0 < recovery_ms < remaining_ms):
        return "stop"
    return "continue" if ready and started else "observe"


def progressed(vid, seconds):
    if not isinstance(vid, str) or not vid.strip() or not isinstance(seconds, (tuple, list)) or len(seconds) < 2:
        return False
    previous, latest, earliest_start = -1, -1, 0
    for point in seconds:
        if not isinstance(point, (tuple, list)) or len(point) != 4:
            return False
        identity, second, low, high = point
        if identity != vid or any(type(n) is not int for n in (second, low, high)):
            return False
        if not previous < second <= 180 or not latest < low <= high:
            return False
        if previous == -1:
            if second != 0:
                return False
            earliest_start = 3 * low
        if 3 * high < earliest_start + 32000 * second:
            return False
        earliest_start = max(earliest_start, 3 * low - 32000 * (second + 1) + 1)
        previous, latest = second, high
    return True


def bar_advanced(vid, first, later):
    from math import isfinite
    if not isinstance(vid, str) or not vid.strip():
        return False
    for point in (first, later):
        if not isinstance(point, (tuple, list)) or len(point) != 7:
            return False
        identity, state, tick, left, right, center, error = point
        if identity != vid or state != "playing" or type(tick) is not int or tick < 0:
            return False
        if any(type(x) not in (int, float) or x < 0 or (type(x) is float and not isfinite(x))
               for x in (left, right, center, error)):
            return False
        if not left <= center <= right or left >= right:
            return False
    return (first[2] < later[2] and tuple(first[3:5]) == tuple(later[3:5])
            and first[5] + first[6] < later[5] - later[6])


def probe_started(advanced, pcm, *, vid=None, seconds=None):
    if vid is not None or seconds is not None:
        advanced = progressed(vid, seconds)
    return advanced is True and isinstance(pcm, bytes) and len(pcm) % 2 == 0 and any(pcm)


def coverage_gap(vid, recorded_vid, **evidence):
    if not isinstance(vid, str) or not vid.strip() or recorded_vid != vid:
        return "vid"
    if evidence.get("continuous") is True:
        evidence["vid"] = vid
    return None if valid_bounds(**evidence) else "bounds"


def verified_pcm(source, vid, recorded_vid, start, end, **evidence):
    if coverage_gap(vid, recorded_vid, start=start, end=end, **evidence):
        return None
    matched = read_slice(source, start, end)
    return matched[1] if matched else None


def valid_bounds(*, duration_ms, start, end, left, right, speed,
                display_seconds=None, loop_periods=None, vid=None, anchors=None,
                continuous=None, start_us=None, end_us=None, seconds=None, authorized=None,
                prefix_seconds=None, padding_policy=None):
    if any(type(v) is not int for v in (start, end, left, right)):
        return False
    if speed != 1.5 or not 0 <= left < right or (start, end) != (left, right):
        return False
    count = end - start
    if duration_ms is None:
        if type(display_seconds) is not int or display_seconds < 0:
            return False
        stop = ("ended", display_seconds) if display_seconds < 180 else 180000
    elif type(duration_ms) is int and duration_ms > 0 and display_seconds is None:
        stop = min(duration_ms, 180000)
    else:
        return False

    if seconds is not None or authorized is not None:
        if stop != 180000 or continuous is not True or not progressed(vid, seconds):
            return False
        if any(v is not None for v in (anchors, start_us, end_us, loop_periods)):
            return False
        if len(seconds) < 4 or seconds[0][2] != left:
            return False
        _, second, low, high = seconds[-1]
        if (type(prefix_seconds) is int and prefix_seconds == 180
                and isinstance(padding_policy, str)
                and "长片原生连续覆盖下限175秒、上限180秒" in padding_policy):
            if not low <= right <= high:
                return False
            if 3 * (high - right) > (second - 175) * 32000:
                return False
            if 3 * (right - low) > (179 - second) * 32000:
                return False
        elif seconds[-2][1] != 179 or second != 180 or right != high:
            return False
        if not isinstance(authorized, (tuple, list)) or len(authorized) != 2:
            return False
        if any(type(n) is not int for n in authorized) or not 0 <= authorized[0] <= left < right <= authorized[1]:
            return False
    elif any(v is not None for v in (anchors, vid, continuous, start_us, end_us)):
        if type(start_us) is not int or type(end_us) is not int or not 0 <= start_us < end_us:
            return False
        samples = tuple((us * 16000 + 500000) // 1000000 for us in (start_us, end_us))
        if samples != (left, right):
            return False
        if not isinstance(vid, str) or not vid.strip() or continuous is not True or loop_periods is not None:
            return False
        if not isinstance(anchors, (tuple, list)) or len(anchors) < 3:
            return False
        limit = (display_seconds + 1) * 1000 if isinstance(stop, tuple) else stop
        prev_ms, prev_sample = -1, -1
        for i, point in enumerate(anchors):
            if not isinstance(point, (tuple, list)) or len(point) != 3:
                return False
            identity, ms, sample = point
            if identity != vid or type(sample) is not int or not prev_sample < sample <= right:
                return False
            # 16 kHz、1.5 倍速。实测可更慢，不能在更少样本中跨越同一段。
            # 整秒结束只取下界，保留既有毫秒量化余量。
            if i == len(anchors) - 1:
                if isinstance(ms, list):
                    ms = tuple(ms)
                if sample != right or type(ms) is not type(stop) or ms != stop:
                    return False
                if isinstance(stop, tuple) and type(ms[1]) is not int:
                    return False
                at_ms = max(prev_ms, display_seconds * 1000) if isinstance(stop, tuple) else ms
                if 32 * (at_ms - prev_ms) > 3 * (sample - prev_sample) + 16:
                    return False
                break
            if type(ms) is not int or not prev_ms < ms < limit:
                return False
            if i == 0 and (ms, sample) != (0, left):
                return False
            if i and 32 * (ms - prev_ms) > 3 * (sample - prev_sample) + 16:
                return False
            prev_ms, prev_sample = ms, sample
    elif stop == 180000:
        return False
    elif duration_ms is None:
        if not isinstance(loop_periods, (tuple, list)) or len(loop_periods) != 3:
            return False
        if any(type(p) is not int or p <= 0 or 3 * p // 32000 != display_seconds for p in loop_periods):
            return False
        if not min(loop_periods) <= count <= max(loop_periods):
            return False
    elif loop_periods is not None or abs(3 * count - 32 * duration_ms) > 16:
        return False
    return True


def read_slice(source, start, end, clip=None):
    count = end - start
    with wave.open(str(Path(source)), "rb") as raw:
        frames = raw.getnframes()
        if raw.getparams()[:3] != (1, 2, 16000) or end > frames:
            return None
        raw.setpos(frames - 1)
        if len(raw.readframes(1)) != 2:
            return None
        raw.setpos(start)
        pcm = raw.readframes(count)
        if len(pcm) != 2 * count or not any(pcm):
            return None
    if clip is not None:
        with wave.open(clip, "rb") as cut:
            if cut.getparams()[:3] != (1, 2, 16000) or cut.getnframes() != count or cut.readframes(count + 1) != pcm:
                return None
    return frames, pcm


def check_slice(source, clip, *, start, end, **evidence):
    try:
        return (valid_bounds(start=start, end=end, **evidence)
                and read_slice(source, start, end, str(Path(clip))) is not None)
    except (OSError, EOFError, ValueError, TypeError, wave.Error):
        return False


def review_audio():
    report = {"review": "input"}
    try:
        facts = json.load(sys.stdin)
        def original(key):
            report["review"] = key
            item = Path(facts.pop(key))
            if (item.is_absolute() or Path.cwd() not in item.resolve().parents
                    or not item.is_file() or not item.stat().st_size):
                raise ValueError
            return item

        recording_path = original("recording_path")
        probe = json.loads(original("probe").read_bytes())
        track, = probe["streams"]
        if ("matroska" not in probe["format"]["format_name"].split(",")
                or int(probe["format"]["size"]) != recording_path.stat().st_size
                or track["codec_type"] != "audio" or track["codec_name"] != "flac"):
            return report
        rate = int(track["sample_rate"])
        num, den = map(int, track["time_base"].split("/"))
        if min(rate, num, den) <= 0:
            return report
        total = low = high = last_delta = largest = 0
        gap_frame = None
        first = previous = probe["frames"][0]["pts"]
        for i, frame in enumerate(probe["frames"]):
            report.update(review="pts", frame=i)
            pts, samples = frame["pts"], frame["nb_samples"]
            if type(pts) is not int or type(samples) is not int or samples <= 0 or (i and pts <= previous):
                return report
            delta = (pts - first) * num * rate - total * den
            low, high = min(low, delta), max(high, delta)
            if abs(delta - last_delta) > abs(largest):
                largest, gap_frame = delta - last_delta, i
            total += samples
            previous, last_delta = pts, delta

        report.pop("frame")
        span = (pts - first) * num / den + samples / rate
        ms = 1000 / (rate * den)
        report.update(first_pts=first, frames=len(probe["frames"]), recording_seconds=round(span, 6),
                     decoded_seconds=total / rate, gap_frame=gap_frame, gap_ms=round(largest * ms, 3),
                     drift_ms=[round(n * ms, 3) for n in (low, high)])
        source = original("source")
        clip = original("audio_path")
        report["review"] = "limits"
        capture, request = facts.pop("capture_max_seconds"), facts.pop("asr_max_request_seconds")
        if any(type(n) not in (int, float) or not 0 < n < float("inf") for n in (capture, request)):
            return report
        if max(total / rate, span) > capture or facts["end"] - facts["start"] > request * 16000:
            return report
        report["review"] = "bounds"
        gap = coverage_gap(**facts)
        if gap:
            report["review"] = gap
            return report
        report["review"] = "slice"
        audio = clip.read_bytes()
        matched = read_slice(source, facts["start"], facts["end"], BytesIO(audio))
        if not matched:
            return report
        count, pcm = matched
        if abs(count * rate - total * 16000) >= rate:
            report.update(review="source_samples", source_samples=count)
            return report
        values = array("h", pcm)
        if sys.byteorder != "little":
            values.byteswap()
        report["review"] = "recording_path"
        digest = sha256()
        with recording_path.open("rb") as recording:
            for block in iter(lambda: recording.read(1048576), b""):
                digest.update(block)
        report.update(source_samples=count, duration_seconds=len(values) / 16000, peak=max(map(abs, values)),
                     rms=round((sum(v * v for v in values) / len(values)) ** 0.5, 2),
                     recording_sha256=digest.hexdigest(), audio_sha256=sha256(audio).hexdigest())
        del report["review"]
        return report
    except (OSError, EOFError, ValueError, TypeError, LookupError, AttributeError, ArithmeticError, RuntimeError, wave.Error):
        return report


def transport_kind(error):
    from urllib.error import URLError
    if isinstance(error, URLError):
        return "url_timeout" if isinstance(error.reason, TimeoutError) else "url_error"
    if isinstance(error, TimeoutError):
        return "timeout"
    if isinstance(error, ConnectionResetError):
        return "connection_reset"
    return "other"


def classify(stage, submission, evidence, remaining):
    proof = isinstance(evidence, str) and evidence.strip()
    if submission == "not_sent" and stage in ("prepare", "connect"):
        return "recover" if proof and type(remaining) is int and remaining == 1 else "blocked"
    if submission == "sent" and stage in ("decode", "persist", "readback") and proof:
        return "resume_local"
    return "reconcile"


if __name__ == "__main__":
    result = review_audio()
    print(json.dumps(result, separators=(",", ":")))
    sys.exit(int("review" in result))
```

现场客户端遇传输异常，用 `transport_kind` 记录脱敏类别和实际阶段，不能仅写 unknown_transport。不记录异常正文、URL 或连接信息。一次调用覆盖连接和提交、无法定位故障阶段时，保留最后已证实阶段和未确认区间，提交状态记 unknown，只对账。异常类型不能证明未发。

例：原片 1500 毫秒，实测第二轮为 `[16000,32000)`，切成 `[20000,36000)` 虽等长仍跨轮，必须从原件重切。准备或连接失败且确证未发、有额度时 `recover` 只恢复准备，`blocked` 交缺口。提交或等回包时断线、状态冲突或未知一律 `reconcile`，只查原动作。已收回包后解析、保存或读回失败，`resume_local` 只复用原结果，写入未决先对账，不重写、不重发。

## 现场执行

按 `tree_first` 一步一看。沿本轮设备分配及预检锁，现场发起单次原生 ADB 观察并依据该结果决定一个动作。页面变化后先读当前控件树，树不足时只看当前原图中缺证的控件或时间条，保留完整原图。同一观测按摘要复用已核读数，不重复传整图或全量日志。操作后对新界面取证。断线重连、归属变化或现场冲突时重新核对本轮设备与锁。

## 输入与交付

输入本人已领取VID/规范链接、来源、公司冻结资格政策及版本、设备与实际账号上下文、录音、百炼及数据授权、本次明确覆盖范围和截止。长片按冻结输入核实严格前缀或上述区间，不足 180 秒则完整一轮。原生 1.5 倍播放时，180 秒对应约 120 秒有效播放，不做离线加速。冻结授权不足或覆盖要求冲突时先交主 Agent 核实，不擅自缩短或扩大范围。

输出每VID `matched/rejected/unknown`、真实理由/政策、cached或fresh、原判断run、当前原生身份与音频/转写证据、持久判定读回。只有有效资格结果能交采集。

开工时核冻结政策、覆盖和捕获配置、设备锁及已认领 VID。当前原生视频身份、实际录制路径及媒体原件均在本活动执行时取得，并由后置验收核对。命中旧 matched 时，先核原判断证据与本轮原生身份；原件不可读则保留历史结论并交付未决，不凭旧转写通过，不重写原判断来补缓存证据。

## 操作

1. 复用本轮预检账号、认领租约、精确 VID 和原生取链原件。确认当前视频、公司政策和授权覆盖。缓存仅限同 VID、公司/租户/政策、原判断证据均独立可核；保持原 judgment_config.run_id，交本轮原生身份与缓存来源。采集前置须能读取本次真实可用的资格；只认本轮资格的合同按受阻交接。
2. 续跑先按第 7 步查原请求，已核原件从首个缺项继续。新判断按合同核实际 SDK、冻结设备与 ADB 连接、本轮可用的现场录制/ASR/记录资源和录制预算，保留本轮同片身份及播放状态。技术前提不足时保留 unknown。
3. 按上文核同片、原生倍速与播放进度，取得纯音频和 WAV，核原生恢复结果。只把核实的同片音频提交百炼。无语音按冻结政策处理，不用标题或旧稿填补。
4. 当前 Activity Agent 对照公司政策、转写原文及同片证据作唯一判定。交逐字引文、依据和持久读回。缺材料保持 unknown。

动态 101 交接即使允许全片，也按上述目标核对原生总时长、授权区间的完整覆盖、WAV 时长和 ASR 回执。历史任务可在 `scope.qualification_input.coverage.source_duration_display_seconds` 或顶层 `qualification_coverage_seconds` 冻结来源时长。两处同时给出须相等。`capture_max_seconds` 是捕获上限。原生总时长无法核实、同片身份或完整覆盖未获证实、超捕获或 ASR 额度时，保留 unknown。

## 成功条件

本次所有目标VID都有可验证的真实资格结果。保留逐VID的真实判断、持久读回和原始证据。如果所有已认领目标均由原政策真实判为 rejected，提交完整执行提案并注明「无合格视频」，由主 Agent 独立读回同单资格正本后按 done 交 collection 只读核销，再收尾。只为独立验收通过的 matched 视频提供采集资格。存在捕获、ASR、身份或工具未知则相应VID为unknown并交partial/blocked，不能按无合格视频收尾。不打开评论采集、不评分、不替后续活动报完成。

## 副作用

副作用限于当前详情导航、Agent 决定的同片播放、本单现场录制、媒体/转写工件和原资格判定写入。按冻结声明调用已批准的转写服务，保留实际服务/模型。判定由当前 Activity Agent 完成。不采评论、发送、切号或改政策。

## 结果与验收

活动交件只有 `outputs` 和 `evidence`。已领取时只在 `outputs.Video` 数组逐项交已核的资格字段。历史全部排除沿用上文的只读交件。领取缺证或归属冲突时保留未决原因，退回判重，不交可采结果。

`evidence` 按作用域和角色嵌套两层非空对象。每个角色的值只交本轮可独立读取的原件相对路径，如 `evidence.run.readback` 指向资格读回原件。动作前后状态、接管定位、判断和摘要留在原件中，不把文字、布尔值或列表当作路径。逐项核验原件、合同要求的真实签名和持久结果。

## 宿主恢复能力声明

恢复次数、授权范围和截止以本单为准。已确认成功的动作不重复执行。

<!-- agent-recovery-policy -->
```json
{"agent_recovery":{"max_additional_turns":1}}
```
