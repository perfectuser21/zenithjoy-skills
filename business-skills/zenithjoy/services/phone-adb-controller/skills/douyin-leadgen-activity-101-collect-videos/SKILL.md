---
name: douyin-leadgen-activity-101-collect-videos
description: 按关键词交出筛选后的视频链接。用于采集关键词搜索结果或接手同一视频发现 Activity；不执行整个工作流。
metadata:
  version: 0.13.29
  primary_execution: agent-v1
  activity_ref: douyin_video_discovery.collect_videos
  activity_version: 5.6.11
  validation: awaiting-real-run
  support_files: []

  method_role: single-activity
  instruction_dependencies: self-contained

---

# 按关键词交出筛选后的视频链接

仅执行 `douyin_video_discovery.collect_videos`，使用业务合同版本 `5.6.11`。方法版本变化不修改Activity身份或公司业务政策。按本轮冻结输入确认模式与配额。

## 合同、执行提案与独立验收

按本单冻结的 Activity 合同、公司政策和交件要求执行。子 Agent 直接读回关键业务结果，把原始回执与未确认项交给主 Agent。主 Agent 据此判断后续步骤，最终交付可从业务系统独立读回的记录。

预算只引用冻结Activity Contract的 `budget` 与本run原绝对截止：业务受 `run.deadline_ms` 约束，收尾受 `run.cleanup_deadline_ms` 约束，实际可用时间取适用Activity预算和相应绝对截止的更早者。换Activity、恢复或新工具调用不重置剩余时间；不得挪用收尾窗口新增业务。

恢复时沿用原 Task、run、动作身份和已完成成果。在本单授权和原截止内处理可恢复问题。写入、控制或发送结果未知时，先读回原动作和目标状态；未确认的动作不得重发。

## 执行上下文与工具边界

按冻结任务身份、公司/租户、对象范围和截止执行，保存本轮原始业务响应。未知的副作用先读回原动作。缺少所需能力时交已有证据、具体缺口和 `blocked/tool_unavailable`。

## 通用底座 1.0 直连设备

手机步骤使用 `resources` 中的 `managed-device-assignment/v1`，核本单 Task/run、公司、机器、账号和设备。沿预检取得并读回的同一中央租约和本地锁交接，仅让收尾归还本轮资源。区分手机物理标识和冻结的 ADB locator，各项使用各自字段。

子 Agent 用 `adb -P <adb_port> -s <adb_serial>` 操作本次设备。每次页面变化先用 `shell -T uiautomator dump /sdcard/window.xml` 及随后 `shell -T cat /sdcard/window.xml` 读取实时树。树读不到所需信息时，调用 `shell -T screencap -p` 保存并看当前原图。按当场结果决定一个动作，操作后重新观察。

原生搜索：从冻结输入读取关键词。确认唯一编辑框、实际焦点和已批准的输入法能力后，由 Agent 用当前连接逐项确认实际输入与原输入法恢复，再决定是否提交。未知、编辑器变化或能力缺失时保留现场。原生自复制：从本轮详情确认分享面板与唯一「复制链接／分享链接」入口，现场点选一次，保存复制成功原件；返回唯一、已证实为空且聚焦的搜索编辑框。只有当前通道已授权且支持原生粘贴时才以同一 `adb` 连接提交 `input keyevent 279`，立即重新观察并核同次唯一作品链接，清理自己的草稿。保留同次真实动作和原件。

规范链接直接核 VID；短链只从本轮实际复制值出发，用已授权的 HTTPS 解析能力，逐跳核冻结允许域、禁止自动跟跳和环路、最多两跳及原截止；保留实际响应和同作品原件。由 Agent 现场选择详情、作者、指标和原槽位的取证。

从冻结能力声明定位 `zenithjoy.leadgen_videos`。Agent 核同一 VID 的真实原件后，用 `record_read` 按本公司和 `(line_key, video_id)` 查原行。没有原行时以该唯一键用 `record_insert` 写入真实字段；发现同一 VID 的有效进行中租约时保留在途原件并报告冲突。冻结合同允许刷新同一记录时，仅以 `record_update` 比较本轮读到的原状态、原批次和版本，更新声明的发现字段，保留原处理状态、原采量和资格。写入或条件冲突之后，用新的 `record_read` 查同一行。无法归因于本轮的写入不得计作本轮保存。

写入请求的 `record` 只传 `video_id`、`video_url`、`title` 和 `discovery_metrics`。`discovery_metrics` 只填 Agent 现场看到的指标原文、解析值和分档。正式交件使用 `likes: {raw,value}`、`comment_total: {raw,value}`、`comment_tier` 和已归档的 `evidence_id`。页面评论数未知记 `unknown`，0 记 `zero`，1–100 记 `1_100`，101–500 记 `101_500`，超过 500 记 `over_500`。以本轮真实取链及详情原件关联 `evidence_id`，不能用旧记录代填。把实际页面原件作为独立的 `evidence` 参数交给通用工具。工具从本轮任务、绑定和原件附加 `task_id`、`run_id`、`run`、`observed_at`、`source_commit`、`profile`、`line_key`、`company_binding`、`evidence` 和 `digest`，写入前不要把这些字段放进 `discovery_metrics`。完整交件的这些值从写后读回取得。收到字段校验拒绝时，先按同一 VID 确认没有产生写入，再使用同一有效原件和正确字段提交；结果未知时只读回。

## 现场执行

默认按 `tree_first` 一步一看：先对当前设备读控件树，出现过期、空树或缺项时用当下截图。截图路径和摘要不能代替实际画面。操作后观察新页面。

沿本轮设备分配及预检锁，现场发起单次原生 ADB 观察并依据该结果决定一个动作。页面变化后先读当前控件树，树不足时看当前截图，再对操作后的实际界面取证。断线重连、归属变化或现场冲突时重新核对本轮设备与锁。

**原生分享面板取链**

在同一详情看到唯一自复制入口（「复制链接」或「分享链接」）时，按当前树或截图执行一次。微信、QQ、联系人、发送和其它入口不用于自复制。多个候选控件、前一动作结果未知或无原生复制成功事实时保留未决。原件保留详情、打开分享、复制成功的原始截图、粘贴前空输入框、粘贴后实际链接和解析回执；在同一未提交的聚焦输入框读出真实 URL。解析核同一 VID，原作品可由 `https://www.douyin.com/video/<VID>` 或 `www.iesdouyin.com/share/video/<VID>/` 确认；只有证据明确时在同一 VID 重新打开取真实字段。再次操作仍从当前页面观察开始。

## 输入与交付

输入已通过的设备/账号上下文、公司与 line、关键词及其任务/公司启用配置来源、排序/时间/地区/时长/范围筛选、唯一成功视频上限、尝试/屏数上限和截止。数量缺失先从当前任务或运营配置取，仍缺则由调用方补齐；不把某次1条冒烟当默认产能。

输出逐视频真实 `line_key/video_id/video_url/title/author/keyword/comment_count/harvest_batch` 与 `discovery_metrics`：同视频原始点赞/页面评论显示值、解析值或 null、分档、观测时间、身份与证据摘要。业务字段 `comment_count` 保留102“已采评论数量”语义，不存页面评论总数。另报实际成功唯一VID数、尝试数、重复观测、停止原因和 `all_results_scanned`。

## 操作

1. 从冻结输入读取业务范围、公司配置、允许的 Video 记录和本单证据目录。沿预检设备分配执行搜索并核对「视频」与实际筛选。保存筛选面板、选中项和筛选后原首屏。已选项不再点击。
2. 按原首屏顺序记录槽位、标题、作者、时长、广告及未知项。只处理冻结额度允许的槽位，点开前再观察当前原槽位。进入本卡片的视频详情后打开原生分享面板，按当前入口对应的取链方法读取该作品的链接和 VID。图文另列，不按标题猜 VID。
3. 用同一次详情原件关联 VID、原生作者、页面点赞/评论原文、观测时间。精度不足或缺失的数值保留 null，记录原显示值；按冻结业务契约交分档和公司绑定。页面评论数与 PG 已采评论数分别保存。回不到同一首屏和筛选时交部分结果。
4. 在冻结证据目录保存首屏、每个实际槽位的详情及已读回的完整链接原件。记录文件名和实算 SHA-256；普通复制成功提示另行保留。用证据逐一核同视频、来源、筛选、合法原始链接和字段，再按原槽位顺序逐 VID 写入。写入后独立读回真实持久行及其证据引用。允许回写的字段由冻结声明决定。

单个 VID 已由其他运行认领、证据不足或写入未确认时，交具体 VID、已有成果及未决状态。原截止内恢复仍沿原首屏和同一槽位，只读回结果未知的原动作。独立已确认的持久行不改批次，也不重复写入。

从冻结 Activity Contract 和派单参数读取配额。`max_candidates` 对应首屏卡片上限，超额零候选动作；`max_attempts` 对应实际尝试上限，首屏卡片多于 N 时只尝试前 N 个原槽位，成功的唯一 VID 也不得超过 N。额度来自当前正式任务，冲突或混用两种模式时在打开候选前停止。

两模式互斥、唯一关键词、单首屏，不翻屏、不恢复视口、不用重入重置额度。重复、缺身份、失败均耗尝试；失败或未知按原安全规则停止，不为凑N补槽。`target_count` 是独立成功唯一VID上限。schema2已知无失败且达到尝试N时，可完成有界采样，但必须 `all_results_scanned=false`，不能声称新增N条或搜尽。

真实 `no_cards` 只在同一搜索范围内明确的原生空结果证据符合当前合同的empty条件时交付empty，并停止依赖视频产物的后续业务，不凑造视频。

每一行 outputs.Video 都交完整业务字段，含同一原行的 line_key、video_id、video_url、title、keyword、comment_count、harvest_batch、discovery_metrics 及同 VID 原生证据支持的 author。discovery_metrics 交原完整层级和值，含点赞及评论的 raw/value、分档、观测身份与时间、政策/公司绑定、evidence 类型和摘要。拿不到原值保持未决。用 handoff 按 VID 交原卡片、分享链接、指标原件、写前状态、写入和写后读回；按 run 交搜索页签、筛选、首屏和真实空态。大 XML 引用实际归档，不把摘要当成原件。

按本轮冻结的 delivery.report 保留 video_page_screenshot、cards_screenshot，要求 XML 时保留实际 video_page_xml、cards_xml。两种观察方式均以同一关键词、已选页签和同一首屏为依据。每行原始指标保留 company_binding、source_commit、evidence_id、comment_tier、observed_at 和 digest。持久 inserted 只用原写入回执；judgment_status 属于资格，与本次新增独立。保留写前后原件和取链/详情动作名，不能事后补写前状态。

## 成功条件

本轮真实视频身份、原生筛选、指标与来源均有原件，实际持久行和页面指标独立读回通过，实际停止原因与计数均可回算。只交发现结果；不录音、不判断视频业务资格、不采评论、不调用103，也不释放共享设备资源。

## 副作用

实际副作用包括搜索/筛选/详情导航、工具取链带来的剪贴板变化、截图/XML工件，以及经授权的视频/指标持久化。关键词、卡片/链接可交本次批准的解析/定位工具；不发送评论、点赞、关注、私信或作品，不调ASR/评分。

## 结果与验收

原生运行把实际筛选命令的退出状态、当场动作和筛选后 XML 或截图同时归档，再交合同的 `run.filters_receipt`；只提交可从本轮动作原件核验的路径。若筛选终态原件缺失，保留已有页面证据并说明缺项。

业务交付的一级键为`outputs.Video`（数组）、`outputs.Run`（对象）。逐项按合同字段交真实业务值。

用本轮同一 VID 的原生详情、作者卡片或该原图的独立观察核实作者。将作者原件与该作真实链接及本轮取链动作关联，交主 Agent 核对。PG 的 videos 表用于对照持久化的视频、计数和来源；其中没有 author 列。只有昵称、标题相近或其他视频的作者卡片时，将作者保留为未核实。

`evidence` 使用合同的作用域和角色分组，每个叶值只交一份本 Activity 已取得的可归档相对文件路径。状态文字、哈希、数据库键及 JSON 指针本身不能当作文件。

## 宿主恢复能力声明

恢复次数、授权范围和截止以本单为准。已确认成功的动作不重复执行。

<!-- agent-recovery-policy -->
```json
{"agent_recovery":{"max_additional_turns":1}}
```
