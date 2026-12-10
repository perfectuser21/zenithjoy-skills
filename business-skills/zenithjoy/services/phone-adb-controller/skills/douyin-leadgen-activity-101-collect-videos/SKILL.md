---
name: douyin-leadgen-activity-101-collect-videos
description: 按关键词交出筛选后的视频链接。用于采集关键词搜索结果或接手同一视频发现 Activity；不执行整个工作流。
metadata:
  version: 0.13.25
  primary_execution: agent-v1
  activity_ref: douyin_video_discovery.collect_videos
  activity_version: 5.6.10
  validation: awaiting-real-run
  support_files: []

  method_role: single-activity
  instruction_dependencies: self-contained

---

# 按关键词交出筛选后的视频链接

仅执行 `douyin_video_discovery.collect_videos`，使用业务合同版本 `5.6.10`。方法版本变化不修改Activity身份或公司业务政策。本版明确同一冻结输入在当前和旧入口的配额含义。

## 合同、执行提案与独立验收

按本单冻结的 Activity 合同、公司政策和交件要求执行。子 Agent 直接读回关键业务结果，把原始回执与未确认项交给主 Agent。主 Agent 据此判断后续步骤，最终交付可从业务系统独立读回的记录。

预算只引用冻结Activity Contract的 `budget` 与本run原绝对截止：业务受 `run.deadline_ms` 约束，收尾受 `run.cleanup_deadline_ms` 约束，实际可用时间取适用Activity预算和相应绝对截止的更早者。换Activity、恢复或新工具调用不重置剩余时间；不得挪用收尾窗口新增业务。

恢复时沿用原 Task、run、动作身份和已完成成果。在本单授权和原截止内处理可恢复问题。写入、控制或发送结果未知时，先读回原动作和目标状态；未确认的动作不得重发。

## 执行上下文与工具边界

读取当前 Activity 的冻结合同、方法绑定及已授予的工具。沿用 Task/run、公司/租户/line、政策版本、对象范围、动作身份和绝对截止。已注册旧版才按本 Activity 的冻结工具清单调用，参数取该旧版 schema。需要的能力未提供时交付已取得的原件及缺口，标记 `blocked/tool_unavailable`。旧注册入口的受管工具不直接使用 ADB。原生入口沿本次设备分配由 Agent 当场操作，不使用旧脚本、整段 Activity 处理器或未授权 SQL。未知副作用按原动作读回，不换动作重试。

## 通用底座 1.0 直连设备

手机步骤使用 `resources` 中的 `managed-device-assignment/v1`，核本单 Task/run、公司、机器、账号和设备。沿预检取得并读回的同一中央租约和本地锁交接，仅让收尾归还本轮资源。区分手机物理标识和冻结的 ADB locator，各项使用各自字段。

子 Agent 用 `adb -P <adb_port> -s <adb_serial>` 操作本次设备。每次页面变化先用 `shell -T uiautomator dump /sdcard/window.xml` 及随后 `shell -T cat /sdcard/window.xml` 读取实时树。树读不到所需信息时，调用 `shell -T screencap -p` 保存并看当前原图。按当场结果决定一个动作，操作后重新观察。

原生搜索：从冻结输入读取关键词。确认唯一编辑框、实际焦点和已批准的输入法能力后，由 Agent 用当前连接逐项确认实际输入与原输入法恢复，再决定是否提交。未知、编辑器变化或能力缺失时保留现场。原生自复制：从本轮详情确认分享面板与唯一「复制链接／分享链接」入口，现场点选一次，保存复制成功原件；返回唯一、已证实为空且聚焦的搜索编辑框。只有当前通道已授权且支持原生粘贴时才以同一 `adb` 连接提交 `input keyevent 279`，立即重新观察并核同次唯一作品链接，清理自己的草稿。保留同次真实动作和原件。

规范链接直接核 VID；短链只从本轮实际复制值出发，用已授权的 HTTPS 解析能力，逐跳核冻结允许域、禁止自动跟跳和环路、最多两跳及原截止；保留实际响应和同作品原件。由 Agent 现场选择详情、作者、指标和原槽位的取证。

写入前，通过当前单已授权的业务接口读同一 VID 和公司行状态；用已有原子保存接口提交完整证据关联，再从持久库独立读回同一 VID。原生原件可以来自本次 ADB 实际归档；只有业务服务能按现合同验证这些原件并读回时才计入已保存。若本单未提供可核的写入及读回接口，交已有现场原件与精确缺口，不另调旧执行脚本或改库。

## 现场执行

原生操作沿上节的 ADB 当场观察。以下工具名称对应已固定的注册旧版。判断下一步手机操作时，按冻结的 `business.observation_mode` 执行。默认 `tree_first`，每次页面变化后先调用 `phone_tree`，用当前树的节点文本、状态和边界确定目标。树读取失败、为空、已过期，或缺少本步所需的字段或唯一目标时，立即用 `phone_screenshot` 取当前页面的原图，由 Agent 看图决定本步；截图路径和摘要不能代替实际画面。下一步重新按同样顺序取证。`vision_only` 直接看每一步的当前原图。两种路径都要求目标清楚，动作后核对新页面。

记录本步实际使用的观测方式和原件。截图可以支持其可见事实；提交身份、数值或发送证据时，还需满足冻结合同。工具若只接受树证据，保留截图并把该项标为证据不足；不得将截图当作树或推断缺失字段。沿用预检的设备绑定和有效租约，出现重新连接、owner 变化或现场冲突才重新核对。

## 输入与交付

输入已通过的设备/账号上下文、公司与 line、关键词及其任务/公司启用配置来源、排序/时间/地区/时长/范围筛选、唯一成功视频上限、尝试/屏数上限和截止。数量缺失先从当前任务或运营配置取，仍缺则由调用方补齐；不把某次1条冒烟当默认产能。

输出逐视频真实 `line_key/video_id/video_url/title/author/keyword/comment_count/harvest_batch` 与 `discovery_metrics`：同视频原始点赞/页面评论显示值、解析值或 null、分档、观测时间、身份与证据摘要。业务字段 `comment_count` 保留102“已采评论数量”语义，不存页面评论总数。另报实际成功唯一VID数、尝试数、重复观测、停止原因和 `all_results_scanned`。

## 操作

1. 先用本轮 `POST /business` 调用 `discovery_context {}`，取得保存现场原件的 `original_directory` 并核本单业务范围。沿本轮预检绑定观察当前页面，进入搜索并输入冻结关键词，核对「视频」已选和结果已加载。按真实控件选择本次排序、时间、地区、时长和其他筛选，分别保存面板、选中项及筛选后原首屏。已选项不再点击。
2. 按原首屏顺序记录槽位、标题、作者、时长、广告及未知项。只处理冻结额度允许的槽位，点开前再观察当前原槽位。进入本卡片的视频详情后打开原生分享面板，按当前入口对应的取链方法读取该作品的链接和 VID。图文另列，不按标题猜 VID。
3. 用同一次详情原件关联 VID、原生作者、页面点赞/评论原文、观测时间。精度不足或缺失的数值保留 null，记录原显示值；按冻结业务契约交分档和公司绑定。页面评论数与 PG 已采评论数分别保存。回不到同一首屏和筛选时交部分结果。
4. 在本次 `original_directory` 保存首屏、每个实际槽位的详情及同一作品可见实际复制链接的树或截图。普通复制成功提示需另外保留；若用 XML 作 `share` 原件，该文件必须含本次提交的完整 URL。每份引用为 `{name,sha256}`，`name` 是在该目录下的原件文件名。按样本原序一次提交 `discover {keyword,search_filters,first_screen,titles,attempts}`：`titles` 为首屏原序，`attempts` 每项为 `{title,url,detail,share,likes_raw,comment_total_raw}`。看不清计数填 null，重复仍占原槽，不另补样。通过 `discover_readback {}` 读回 `task_id,run_id,verified,first_screen_sha256,attempt_count,all_results_scanned,videos` 并核对原件与现有视频行。写入未知只读回；无法形成完整可核样本时保留本轮观察和缺项，已有现场发现不等于持久化。每一行 outputs.Video 都交完整业务字段；新增、已存在、重复、未决和实际停止原因分别报告。

先按冻结 Activity Contract 读取本轮派单参数。当前注册入口从 `context.business` 读取配额：`max_candidates` 对应首屏卡片上限，超额零候选动作；`max_attempts` 对应实际尝试上限，首屏卡片多于 N 时仍只尝试前 N 个原槽位，成功的唯一 VID 也不得超过 N。使用旧合同的运行继续从 `Run.discovery_input` 读取原 schema1 或 schema2，保留其配额与独立 `target_count`。本轮冻结输入冲突或混用两种模式时，在打开候选前停止。

两模式互斥、唯一关键词、单首屏，不翻屏、不恢复视口、不用重入重置额度。重复、缺身份、失败均耗尝试；失败或未知按原安全规则停止，不为凑N补槽。`target_count` 是独立成功唯一VID上限。schema2已知无失败且达到尝试N时，可完成有界采样，但必须 `all_results_scanned=false`，不能声称新增N条或搜尽。

真实 `no_cards` 只在同一搜索范围内明确的原生空结果证据符合当前合同的empty条件时交付empty，并停止依赖视频产物的后续业务，不凑造视频。

逐 VID 的 `outputs.Video` 行交同一原行的 line_key、video_id、video_url、title、keyword、comment_count、harvest_batch、discovery_metrics 及同 VID 原生证据支持的 author。discovery_metrics 交原完整层级和值，含点赞及评论的 raw/value、分档、观测身份与时间、政策/公司绑定、evidence 类型和摘要。拿不到原值保持未决。用 handoff 按 VID 交原卡片、分享链接、指标原件、写前状态、写入和写后读回；按 run 交搜索页签、筛选、首屏和真实空态。大 XML 引用实际归档，不把摘要当成原件。

按本轮冻结的 delivery.report 保留 video_page_screenshot、cards_screenshot，要求 XML 时保留实际 video_page_xml、cards_xml。两种观察方式均以同一关键词、已选页签和同一首屏为依据。每行原始指标保留 company_binding、source_commit、evidence_id、comment_tier、observed_at 和 digest。持久 inserted 只用原写入回执；judgment_status 属于资格，与本次新增独立。保留写前后原件和取链/详情动作名，不能事后补写前状态。

**已注册旧版输入、取链与写入接口**

`tree_first` 先从当前树确认唯一搜索编辑框，树看不清就读取原图。`vision_only` 直接读当前原图。由 Agent 点中它，再取一份新观测确认焦点。输入使用以下独立调用，由 Agent 根据每个回执决定是否继续。

1. 用 `phone_input_focus []` 读取当前焦点，取成功回执的 `input_session`。用 `phone_input_ime [input_session]` 单独读取并记录原输入法。
2. 如果首读不是批准的 AdbIME，先用 `phone_input_enable [input_session]` 启用，再用 `phone_input_switch [input_session]` 切换。首读已经是批准的 AdbIME 时直接进入下一步。无论是否切换输入法，都必须在首读或切换回执之后再调用一次 `phone_input_ime [input_session]` 确认批准的 AdbIME，并再调用一次 `phone_input_focus [input_session]` 确认仍是同一编辑器。两条新回执均成功后才能输入。焦点变化时停止输入，按已建立的会话恢复原输入法。
3. 只调用一次 `phone_input_insert [input_session,本轮冻结关键词]`。`tree_first` 另读控件树验证编辑框内准确文字，树缺项时用原图核对。`vision_only` 直接用新的原图核对。结果未知先读现场，不能再次输入，也不能提交搜索。
4. 只在本轮切换过输入法时，用 `phone_input_restore [input_session]` 归还原输入法。另用 `phone_input_ime [input_session]` 核对当前输入法与首读一致；发生过切换时还须确认恢复状态。确认文字完整、输入法已归还后，用新鲜控件树或截图决定下一步。无法恢复时保留会话、原回执和设备锁，交本轮收尾复核。

**原生分享面板取链**

1. 保存这一条详情的原始标题、作者、点赞与评论，打开分享后按冻结模式看本轮当前面板。`tree_first` 先读现场 `phone_tree`，树缺失或不足时用新一次 `phone_screenshot`；`vision_only` 直接取当前图。用 `functions.exec` 接截图时遍历 MCP `content`，对图像块调用 `image(block)`，文字只交简短的同轮动作和归档回执。模型实际看不到本轮图时，不从路径、Base64 或旧坐标推断目标。
2. 面板只允许选择唯一自复制入口，标签可为「复制链接」或「分享链接」。用已授予的 `phone_tap` 点击一次，紧接着取新原生状态。微信、QQ、联系人、发送和其它平台入口均不可点。当前页面是外发界面、存在多个候选控件、来源归属不明、原期限到达或前一动作结果未知时，保留未决。不换动作名重试未知的复制。
3. 读回本轮原生复制确认，例如「链接已复制成功，去粘贴分享：」，并按冻结合同归档复制成功的原始截图；已执行点击或出现分享渠道本身不证明已复制。若确认页同时列出渠道，只从可核实的安全返回路径退出，不点渠道。缺少明确复制确认时保留未决，不读取旧剪贴板值来补证。
4. 依本轮可见入口进入不提交的搜索输入框。框内有既有文字时，先用屏上已确认的清除入口清空并重新观察，保存粘贴前空输入框。仅在本轮确认复制后使用已授予的 `phone_paste` 一次，从同一未提交的聚焦输入框的新 XML 读出同次完整作品链接。既有正文、作者或剪贴板可能另有文字，只使用当次读回中唯一的原生 HTTPS 作品链接；不提交搜索、不发消息。若无法确认同一输入框、链接缺失或含多个候选，保持未决。
5. 对实际读回的短链调用 `link_resolve`，参数是这条 HTTPS 短链的一个字符串。由获准的实际跳转结果确认数字 VID；例如结果为 `www.iesdouyin.com/share/video/<VID>/` 时，从此真实路径读取 VID，规范入库 URL 沿用 `https://www.douyin.com/video/<VID>`。保留实际跳转回执，不将预期 URL 当成回读；原生已取得规范长链时保留其粘贴回读。图文或身份不明单独记账。
6. 为交同一 VID 重新打开的原件，不提交含短链的搜索。沿当前可见入口退出编辑框，复核原关键词、筛选及首屏原槽位，使用获授的 `phone_tap` 重开同一张卡。交实际点击回执和重新进入后的原始详情；仅有标题相同或点击成功不能证明同一 VID。若详情原件不能独立证明 VID，只有在前次动作已确认、原期限与权限允许时，才为本次重开用新的动作名重新取链并比对 VID。找不回原卡或无法证明同一 VID 时列为未决，不写入该条。同轮证据保留详情、打开分享、复制、粘贴前空输入框、粘贴后实际链接和解析回执。

记录同一详情页面指标的原文及等值数值，包括点赞和评论。明确 0 评论时排除，缺失或无法精确换算时保留 null。分档为 zero、1_100、101_500、over_500 或 unknown。

`record_read` 的一个 JSON 字符串参数为 `{"video_id":"本轮已核VID"}`。返回对象是持久行，返回 null 表示该范围内无行。新行用 `record_insert`，参数为 `{"record":{"video_id":"…","video_url":"…","title":"…","discovery_metrics":{…}},"evidence":{"action":"详情原件动作名","format":"xml或png"}}`。discovery_metrics 填同一详情的 version、video_id、video_url、evidence_id、likes、comment_total 和 comment_tier；run、来源、公司、证据摘要由工具从当前执行与原件生成。record_read 回执分别作为写前和写后证据。

重复记录先检查当前 process_status。其他运行正在处理或来源时间较新时保留原状态。允许更新时用 `record_update`，以 `key` 指定同一 VID，`expected` 逐字填写前读回的 discovery_metrics、harvest_batch、process_status、comment_count、judgment_status，`changes` 仅放已核的 video_url 和新的 discovery_metrics，`evidence` 仍引用本次详情原件。updated=false 表示前置条件未满足，读回现状后交未决。保留写前、写入、写后真实回执，禁止在未知结果时重新写。每条写后行交实际字段值，author 单独用同 VID 原件核实。

控件树缺少本步字段时，用当步原图和 `visual_observe` 对指定可见字段独立取证。原图与该次观测分别归档；同一详情原件按格式交 `share_xml` 或 `share_screenshot`。视觉无法看清身份或确认粘贴值时，把该条记为未决。

## 成功条件

本轮真实视频身份、原生筛选、指标与来源均有原件，实际持久行和页面指标独立读回通过，计数/停止原因可回算。只交发现结果；不录音、不判断视频业务资格、不采评论、不调用103，也不释放共享设备资源。

## 副作用

实际副作用包括搜索/筛选/详情导航、工具取链带来的剪贴板变化、截图/XML工件，以及经授权的视频/指标持久化。关键词、卡片/链接可交本次批准的解析/定位工具；不发送评论、点赞、关注、私信或作品，不调ASR/评分。

## 结果与验收

原生运行把实际筛选命令的退出状态、当场动作和筛选后 XML 或截图同时归档，再交合同的 `run.filters_receipt`；只提交可从本轮动作原件核验的路径。仅在已注册旧版，现场完成筛选操作后，在下一次控制操作前读取本次连接返回的 `control_receipt`。确认 `state=terminal`、退出码为零、`action_name` 和操作内容对应刚才的筛选动作，记下这条回执内的相对 `path`。交接 `run.filters_receipt` 时填写这个终态文件的路径。另交筛选后页面的实际观察证据。若这次筛选的终态凭证缺失，保留已有页面证据并说明缺项。

业务交付的一级键为`outputs.Video`（数组）、`outputs.Run`（对象）。逐项按合同字段交真实业务值。

用本轮同一 VID 的原生详情、作者卡片或该原图的独立观察核实作者。将作者原件与该作真实链接及本轮取链动作关联，交主 Agent 核对。PG 的 videos 表用于对照持久化的视频、计数和来源；其中没有 author 列。只有昵称、标题相近或其他视频的作者卡片时，将作者保留为未核实。

`evidence` 使用合同的作用域和角色分组，每个叶值只交一份本 Activity 已取得的可归档相对文件路径。仅引用已注册旧版的终态宿主回执时，以 `host_receipt_dir`、斜杠、实际动作名和 `.json` 拼出路径，实际结果从原文件的 `/response/output/result` 读取。状态文字、哈希、数据库键及 JSON 指针本身不能当作文件。

## 宿主恢复能力声明

恢复次数、授权范围和截止以本单为准。已确认成功的动作不重复执行。

<!-- agent-recovery-policy -->
```json
{"agent_recovery":{"max_additional_turns":1}}
```
