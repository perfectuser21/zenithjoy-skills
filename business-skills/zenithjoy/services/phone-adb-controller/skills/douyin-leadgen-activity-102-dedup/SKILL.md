---
name: douyin-leadgen-activity-102-dedup
description: 交出本轮可处理的视频集合。用于核验本单视频来源、筛选与认领视频或接手同一判重 Activity；不执行整个工作流。
metadata:
  version: 0.8.27
  primary_execution: agent-v1
  activity_ref: douyin_video_processing.dedup
  activity_version: 3.3.14
  validation: awaiting-real-run
  support_files: []

  method_role: single-activity
  instruction_dependencies: self-contained

---

# 交出本轮可处理的视频集合

仅执行 `douyin_video_processing.dedup`，使用业务合同版本 `3.3.14`。方法版本变化不修改Activity身份或公司业务政策。实机验收以真实取链和后续业务回执为准。

## 合同、执行提案与独立验收

按本单冻结的 Activity 合同、公司政策和交件要求执行。子 Agent 直接读回关键业务结果，把原始回执与未确认项交给主 Agent。主 Agent 据此判断后续步骤，最终交付可从业务系统独立读回的记录。

预算只引用冻结Activity Contract的 `budget` 与本run原绝对截止：业务受 `run.deadline_ms` 约束，收尾受 `run.cleanup_deadline_ms` 约束，实际可用时间取适用Activity预算和相应绝对截止的更早者。换Activity、恢复或新工具调用不重置剩余时间；不得挪用收尾窗口新增业务。

恢复时沿用原 Task、run、动作身份和已完成成果。在本单授权和原截止内处理可恢复问题。写入、控制或发送结果未知时，先读回原动作和目标状态；未确认的动作不得重发。

## 执行上下文与工具边界

读取当前 Activity 的冻结合同、方法绑定及已授予的工具。沿用 Task/run、公司/租户/line、政策版本、对象范围、动作身份和绝对截止。受管工具入口按本 Activity 工具清单调用，参数取实际 schema。需要的能力未提供时交付已取得的原件及缺口，标记 `blocked/tool_unavailable`。受管工具入口不直接使用 ADB；两种入口均禁止旧脚本、整段 Activity 处理器或未授权 SQL。未知副作用按原动作读回，不换动作重试。

## 通用底座 1.0 直连设备

正式派单时核主 Agent 交来的本次任务身份、受管分配和预检租约。用同一设备的 `adb -P <adb_port> -s <adb_serial>` 现场操作。树用 `shell -T uiautomator dump /sdcard/window.xml`，成功后再用 `shell -T cat /sdcard/window.xml`；当前树读不到需要的信息时用 `shell -T screencap -p` 看原图。每次页面变化都重新观察，再决定一步。

正式业务服务可用时，逐一从本轮冻结清单选择 VID，使用 `inspect_videos`，输入仅 `{"video_id":"实际 VID"}`。保存实际原始回应，核唯一行的 `source_run`、`video_url`、归属与持久业务状态。沿下文同一业务规则核原生作者与页面评论总量，并将完整作者抖音号与返回的 `excluded_douyin_ids` 精确比对。来源、作者、公司名单或字段无法核实时，保留原因，保持未认领。

对已经核实可处理的 VID，通过该服务的 `claim_videos` 提交同一个 `{"video_id":"实际 VID"}`。只把 `owned=true`、实际 VID 与本次 run 都一致的终态回执记作认领；再用 `inspect_videos` 核同一持久行及本次 owner、批次、当前状态和更新时间。先后原件分别交上游来源、认领和认领读回，按实际返回字段交付。认领结果未知时只读原行确定结果。下文 `record_read`、`record_update` 参数供各自已注册旧版使用。

补证读到本轮实际复制的视频短链时，旧注册运行沿用已授权的 `link_resolve`。原生运行只在已有通用 HTTPS 能力及冻结链接授权时用 HEAD 读实际跳转，不自动跟跳。核入口名为 `v.douyin.com`，跳转名仅为冻结允许的 `v.douyin.com`、`www.douyin.com`、`www.iesdouyin.com`。只接受无用户信息、无显式端口、无空白的 HTTPS 链接，逐跳核 301、302、303、307 或 308 及实际 Location 后再访问，最多两跳，总时限取剩余 Activity 截止与 12 秒中的更早值。循环、超时、来源不明或终点不能读出同一 VID 时保持未认领。保留原复制值、HTTP 回执、跳转链和最终原生对象证据。

## 现场执行

判断下一步手机操作时，按冻结的 `business.observation_mode` 执行。默认 `tree_first`，每次页面变化后先调用 `phone_tree`，用当前树的节点文本、状态和边界确定目标。树读取失败、为空、已过期，或缺少本步所需的字段或唯一目标时，立即用 `phone_screenshot` 取当前页面的原图，由 Agent 看图决定本步；截图路径和摘要不能代替实际画面。下一步重新按同样顺序取证。`vision_only` 直接看每一步的当前原图。两种路径都要求目标清楚，动作后核对新页面。

记录本步实际使用的观测方式和原件。截图可以支持其可见事实；提交身份、数值或发送证据时，还需满足冻结合同。工具若只接受树证据，保留截图并把该项标为证据不足；不得将截图当作树或推断缺失字段。沿用预检的设备绑定和有效租约，出现重新连接、owner 变化或现场冲突才重新核对。

## 输入与交付

输入公司/政策、本单明确的视频范围与可核实来源、真实VID/链接、页面评论指标及 ordinary/deep/auto 策略、领取数量/截止和队列工具。输出逐VID的 received/eligible/claimed/skipped、排除原因、真实 owner/租约期限、原来源及后续资格输入。

正式 Video.author 取经原生证据核实的同 VID 的展示作者；Video.comment_count 取同一行认领事务返回的持久已采数，包括真实 0。页面显示的评论总数只用于策略。正式 `Video.keyword` 逐字取认领后 `record_read` 返回的顶层持久列 `keyword`，与认领回执行相互核对。即使发现证据中的搜索词更具体，也只能作为上游证据，不能填进正式 `Video.keyword`。持久字段缺失时保留未决。

## 操作

需要核对作者时，用本 Activity 获授的 `company_snapshot` 读取本轮公司账号。按工具 schema 传入 `{"path":["runtime_config","platform_accounts"]}`，核对返回的 run、公司、租户和政策版本与冻结输入一致。沿 `view.next_offset` 分页，结束后拼接 `view.text` 再解析账号数组，留下实际回执。只用同公司已启用且已核验的抖音号比对作者。缺页、工具未获授或身份不一致时保留未决，避免把空名单当作完成核验。

1. 先用 record_read 获取本单 VID 的持久行和终态回执。独立输入使用冻结的同租户规范链接，交付来源输入使用冻结的来源任务或别名。核公司、line、原批次、精确链接、同 VID 的展示作者和持久状态。排除合法完成、同政策已确认不合格、已隔离或其他 owner 的有效租约。没有可认领的有效行时结束该 VID，保留真实原因，再决定是否需要手机补证。
2. 读取该 VID 真实页面评论总量。同一冻结队列规则下，普通采集 ≤500，深采 >500。已采评论数、缺值或默认 0 不可替代。范围、原来源或作者不明时，只对仍在范围内的该 VID 补取现场原件。
3. 若本单已核实的来源原件能核验该 VID 的原生作者抖音号，直接复用，保留已验来源回执。否则只补缺失项，沿原视频链接核对实际 VID，从这条视频的作者入口进入主页，读取明确标作「抖音号」的完整字段，保存详情、导航、主页证据。以同轮原生分享链接核对实际 VID。打开工具若只返回截断 URI，先保留打开视频和从详情进入作者主页的原件，再从页内回到同一详情确认连续性。按当前控件树或原图找该视频的分享与复制。归档分享面板 `share_panel` 和同轮原生复制成功确认 `copy_confirmed`，按下方搜索编辑框方法取回实际粘贴的链接。规范链接含 VID 时直接核该 ID。短链而且当前获授 `link_resolve` 时，以原件中的完整 HTTPS URL 为唯一参数，核解析后规范路径的数字 VID 并把解析回执归到 `link`。只有短链且没有可验证的解析结果时保留未决。在详情与作者主页之间保留当前链接、作者入口和导航动作，确保原生账号来自同一视频。之后按本公司启用并已验证的 douyin_id 精确排除自家号。昵称、评论者、未映射的 sec_uid 不能用于该比较。身份不足保留 unknown，不认领。
4. 只用本轮获准的原子认领工具提交已核可认领的精确 VID；普通队列沿原事务规则，只有冻结输入明确提供受信的上游描述才走对应来源分支。不发空认领，不竞争旁单。按写回行核本轮 owner、line、批次、同 VID 租约；使用事务返回的原已采 comment_count，包括真实 0。认领回复未知只读原行。逐 VID 交 received/eligible/claimed/skipped 和理由，保留来源及 owner 到期依据，空集合附筛选事实。

**粘贴取证的搜索编辑框**

复制确认后，从当前控件树或原图找到唯一可编辑的搜索框。搜索栏外壳、搜索提交按钮和扫码入口不能当作清除控件。出现扫码页或相机权限弹窗时，不授予扫码或相机权限，沿已授予的返回操作或当前可见的唯一关闭入口退出，关闭后重新观察。
若当前树已证明同一搜索编辑框聚焦，但 `EditText.text` 有值且无法确认是输入还是提示，立刻取聚焦后的当前原图 `phone_screenshot`。聚焦前的截图不能替代该步原图。对这张 PNG 调 `visual_observe`，把真实原图动作名传给 `image_action`，`fields` 只请求 `["search_value","search_bounds"]`。核回执与当前 Task、run、Activity、设备和 PNG 摘要一致。只有回执的 `search_value` 为 `EMPTY_FIELD`，且 `search_bounds` 指向树已证明聚焦的同一编辑框，才能把该 PNG 归为 `paste_before`，把同次终态视觉回执归为 `paste_visual`。占位提示不算已有文字。真实文字只能用当前观察确认归属该编辑框的清除控件清除，再重新观察。已经明确有真实文字却没有明确的清除控件、回执为 null 或仍无法确认同一编辑框为空且聚焦时，保留证据并将该 VID 留作未决。
树本身能证明同一编辑框为空且聚焦时，归档当前树为 `paste_before`。有有效复制确认且剪贴板来源未变时，不重复打开分享面板。空框取证完成后用 `phone_paste` 一次，不提交搜索。再读同一编辑框的新树，归为 `paste_after`。树不能辨认链接时，从粘贴后的当前原图和同图视觉回执读出 `search_value`，把该 PNG 归为 `paste_after`。保留粘贴后视觉终态回执，供主 Agent 从本次动作账按图摘要一并核对。

使用获授的 `record_read`，唯一参数为含 `video_id` 的 JSON 字符串。它在返回行前核本轮授权对象、已验收来源、持久行和租户。若终态成功且同 VID 持久行的来源 run、公司、租户、业务线与冻结输入一致，立即把这份原始宿主回执归到 `evidence.<VID>.upstream`，它就是本活动取得的来源证据。主 Agent 交接时用冻结输入、精确回执及持久行交叉核对。当前 Activity 不额外请求一份 101 任务文件。读回失败、缺行或归属不符时保持未认领。确认符合本 Skill 的原生作者与业务条件后，通过 `record_update` 认领。参数含 `key`（仅 video_id）、`expected`（逐字抄本次读回的 video_url、discovery_metrics、process_status、harvest_batch、judgment_status）、`changes`（空对象）。工具从本轮身份设置租约持有人。只有更新回执 `updated=true` 且行指向本 run 才交 claimed；否则读回现状，不认领别人的租约。保留认领前读回、终态 update 及认领后同 VID 读回。认领后再次 `record_read` 的终态回执路径写入 `evidence.<VID>.claim_readback`。独立验收以冻结精确 VID、已核实持久来源、事务结果和同一行读回共同核验；不要用已不适用的旧工具参数补证明。交付使用同一行的实际 keyword、comment_count 和 updated_at。

纯视觉需要持久化可见事实时，先从本 Activity 的 phone_screenshot 取得原始 PNG，再调用 `visual_observe`，args 含一个 JSON 字符串，对象只含 `image_action` 与 `fields`。前者取该截图的实际动作名，后者只列本次需要的已注册可见字段。视频详情的可见评论总数用 `comment_count_raw`，实际作者身份从同视频的作者主页原件核实。读取返回的 raw_object_fields，并核 task/run、activity、profile、serial、image_action、image_sha256 与独立 verifier 回执。一张图缺字段时保留 null；屏上明确的 0 保留原文。 复用合格的上游 VID/原生作者身份原件；需要补证时分别读原图中完整 douyin_id 或 comment_count_raw。截图中的昵称、封面或计数不能单独建立视频与作者关系。无可独立验证的来源及关联时继续保持未认领。

独立输入的 `business.source_mode` 为 `tenant_record`，用 `scope.video_ids` 和 `scope.video_url` 选择本租户已登记的精确视频。持久行必须与输入链接和本轮公司归属吻合。交付来源输入用 `business.producer_key` 填写已验收的 101 任务 UUID 或本公司已登记的别名，并用 `scope.upstream[VID].run` 选择该原始运行。两种入口都只认可实际读回的同 VID 证据，缺原件或跨公司时保持未认领。

## 成功条件

候选集合和各排除原因可独立读回；每个 claimed VID 的公司、真实来源及唯一有效owner一致。真正无可处理输入记 empty/skipped，不报“已处理N条”或给资格阶段制造候选。

## 副作用

业务读回与事务视频租约领取或续期分别留痕。本Activity明确授权且现有设备锁、精确VID和业务截止均符合要求时，可使用既有设备上下文补读原生指标或作者身份。原生导航只为取证，不录音、采评论、评分、关注、点赞或发送。

## 结果与验收

业务交付的一级键为`outputs.Video`（数组）。只交已核实的字段。

按当前 Task、公司、租户和已冻结的公司版本核实际平台账号。交接时的公司只读事实从该公司行的 `runtime_config.platform_accounts` 核匹配账号，与本轮预检账号、来源和实际视频作者交叉核对。Actor 用当前已获的视频读取及领取工具，提交真实作者原件和领取回执；冻结派定号或不同来源的昵称不能单独证明同一作者。

`evidence` 按本次合同的作用域和证据角色分组。每个叶值仅填写本 Activity 实际取得、可归档的相对文件路径。已确认终态宿主回执用输入的 `host_receipt_dir`、斜杠、真实动作名和 `.json` 形成该路径；业务读回取原文件的 `/response/output/result`。动作名、账号、正文、错误说明、哈希及 JSON 指针都不能独立作为凭证路径。

## 宿主恢复能力声明

恢复次数、授权范围和截止以本单为准。已确认成功的动作不重复执行。

<!-- agent-recovery-policy -->
```json
{"agent_recovery":{"max_additional_turns":1}}
```
