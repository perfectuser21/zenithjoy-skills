---
name: douyin-leadgen-activity-102-collection
description: 交出持久化且身份可验证的评论。用于从合格视频采集评论并读回或接手同一评论采集 Activity；不执行整个工作流。
metadata:
  version: 0.10.25
  primary_execution: agent-v1
  activity_ref: douyin_video_processing.collection
  activity_version: 2.8.13
  validation: awaiting-real-run
  support_files: []

  method_role: single-activity
  instruction_dependencies: self-contained

---

# 交出持久化且身份可验证的评论

仅执行 `douyin_video_processing.collection`，使用业务合同版本 `2.8.13`。方法版本变化不修改Activity身份或公司业务政策。本版允许连续性可证时复用已验收的视频身份原件，保留普通API显式交接与凭证补齐方法；离线校验不等于实机验收。

## 合同、执行提案与独立验收

按本单冻结的 Activity 合同、公司政策和交件要求执行。子 Agent 直接读回关键业务结果，把原始回执与未确认项交给主 Agent。主 Agent 据此判断后续步骤，最终交付可从业务系统独立读回的记录。

预算只引用冻结Activity Contract的 `budget` 与本run原绝对截止：业务受 `run.deadline_ms` 约束，收尾受 `run.cleanup_deadline_ms` 约束，实际可用时间取适用Activity预算和相应绝对截止的更早者。换Activity、恢复或新工具调用不重置剩余时间；不得挪用收尾窗口新增业务。

恢复时沿用原 Task、run、动作身份和已完成成果。在本单授权和原截止内处理可恢复问题。写入、控制或发送结果未知时，先读回原动作和目标状态；未确认的动作不得重发。

## 执行上下文与工具边界

读取当前 Activity 的冻结合同、方法绑定及已授予的工具。沿用 Task/run、公司/租户/line、政策版本、对象范围、动作身份和绝对截止。受管工具入口按本 Activity 工具清单调用，参数取实际 schema。需要的能力未提供时交付已取得的原件及缺口，标记 `blocked/tool_unavailable`。只在本次已授权的设备通道使用单次观察和单次动作。使用原生 ADB 时沿用宿主给出的设备和端点；不得绕开绑定、运行预写导航脚本、整段 Activity 处理器或 SQL。未知副作用按原动作读回，不换动作重试。

## 通用底座 1.0 直连设备

正式派单时核主 Agent 交来的本次任务身份、受管分配、预检租约及同 VID 的真实 `matched` 资格回执。用同一设备的 `adb -P <adb_port> -s <adb_serial>` 现场操作。树用 `shell -T uiautomator dump /sdcard/window.xml`，成功后再用 `shell -T cat /sdcard/window.xml`；当前树读不到需要的信息时用 `shell -T screencap -p` 看原图。每次页面变化都重新观察，再决定一步。

同一设备通道确认已授权且支持原生粘贴时，从本轮已授权复制页面看到成功提示后，现场确认未提交的抖音搜索编辑框已经获得焦点，再用同一连接的 `adb shell -T input keyevent 279` 粘贴一次。旧注册运行沿 `open_adb` 原回执的 `native_paste=true` 核该能力。保留 `control_receipt` 原件并立刻读当前树，核完整链接与同次复制的对象。键事件的成功回执只证明按键送达，能力未核实、字段没有变化或链接旧了就保留未决。确认链接后清理本轮草稿，不提交包含链接的搜索。后文的 `phone_paste` 在这条原生路径由这一步完成。

进评论区、到评论者本人主页、分享名片、复制后回评论区各是独立动作。每次页面变化重新读当前树，读不到关键入口或身份再看当前原图。

截图可用于确定当前唯一可操作位置。进入目标页面后重新先读树，以实际取得的主页身份树和返回对应评论之树保留可核验原件。纯截图可指引动作但无法取得正式业务验收支持的身份原件时，保留截图和实际缺口，该条不计为已经入库核验；继续处理本轮范围内的下一条可核评论。

本轮业务服务可用时，先凭 `inspect_videos` 同 VID 的真实读回核归属、URL 和持久标题。按下文完成当前评论、原生主页、分享名片及返回同一评论的配对取证。只打开本轮实际复制并核实的那个抖音 HTTPS 主页链接，从新页面读回同一原生身份，保留前后与返回原评论的实际原件。仅在本轮证据实际核实后，用 `collect_partial` 提交同一 `video_id` 与单条 `comment`，由服务根据冻结身份绑定公司和运行。保留本次写入回执，再以同一 VID 调 `certify_collected_comment_readback`，只交实际 `verified=true` 且运行匹配的 `comment_ids`。请求未知时用只读接口确定原结果，勿换评论或重新提交。同批部分入库需按实际覆盖范围交付。

业务服务的单条 `comment` 用 `sourceVideo`、`sourceVideoUrl`、`nickname`、`douyinId`、`profileUrl`、`commentBody` 交刚核验的字段。随 `recipientEvidence` 交 `version=1`、本条 `receipt_id`、实际核验状态和当前原始主页与返回评论的两份 XML（`raw.profile`、`raw.returned`）及各自实际 SHA-256。`scope` 填本轮真实昵称、抖音号、正文 SHA-256 与实际编码 `canonical` 或 `xml_raw`；归属由服务从冻结原单注入。归档证据 ID 使用同一评论序号。`profile_eid` 为 `<run>-v<VID>-collection-person<N>-t<尝试 1 至 3>`，`video_identity_eid` 为同轮 `<run>-v<VID>-collection-after-card<N>`。在 `video_identity` 交该份真实视频回读的 `evidence_id`、`content_type`、`expected_video_id`、`observed_video_id` 与核实状态，只有实际一致才标已核验。原图可作为导航依据，业务端接受相应受信截图原件时才可作为持久身份证据。

## 现场执行

逐条在当前评论、资料页和返回后的评论中读回身份。`phone_open_pasted_profile` 只打开本轮原件中已经确认的一个链接；选择何时打开、随后核对哪个账号、何时返回原评论，都由 Agent 依每一步新观测决定。

每次页面变化后，Codex 现场发起一次控件树读取，再决定一个动作。使用冻结的 `business.observation_mode`，默认 `tree_first`。本次提供原生 ADB 时，按宿主给出的单次读取方式取树，保留真实动作回执。其他已注册运行使用当前的 `phone_tree` 取原件。Codex 根据新树的文本、状态和节点边界选目标，旧页面、固定坐标和预先排好的点击序列都不可复用。

树读取失败、为空、已过期，或当前步骤缺少关键字段或唯一目标时，由 Codex 现场取当前页原图。已授权原生 ADB 时直接取截图；其他已注册运行调用 `phone_screenshot`。打开原图确认目标，执行一个动作，再核对新页面。下一步回到先读树的顺序。仅在任务明确选择该模式时，`vision_only` 直接看每一步的当前原图。

读树和截图取证可以出现在同一条评论上。每份原件分别报实际动作名和 `xml` 或 `png`。使用截图证明昵称、完整抖音号等入库字段时，用已授予的 `visual_observe` 复核同一张原图，并保留该次观察回执。

记录本步实际使用的观测方式和原件。截图可以支持其可见事实；提交身份、数值或发送证据时，还需满足冻结合同。工具若只接受树证据，保留截图并把该项标为证据不足；不得将截图当作树或推断缺失字段。沿用预检的设备绑定和有效租约，出现重新连接、owner 变化或现场冲突才重新核对。

## 输入与交付

输入已领且有效matched的VID/链接、公司/政策、当前原生账号与租约、qualification回执、`comment_limit`/策略/范围/预算、原历史评论核验工具和提交/读回工具。采样数量来自当前任务；5条是已有实测任务的授权值，不是所有任务默认上限。

输出完整评论的原文、原显示时间/地区、昵称、稳定 `douyin_id`、主页/视频链接、真实评论ID或明确近似去重键、line、batch、原生关联证据、`recipient_evidence`、PG ID与读回；另列新增、history_verified、duplicates、coverage及最后成功批次。未知身份原件单独留存，不能冒完整可消费行。

## 操作

1. 复用本轮独立核验的资格与预检账号，核同 VID、有效租约和公司/政策。已有成功的视频身份原件，且从该回执以来无切页、锁交接、外部接管或未知导航时，结合新鲜页面继续，免重复分享取链。连续性不成立则按冻结链接重新核出精确 VID。
2. 观察当前详情或评论面板，逐屏按配额读取真实评论全文、昵称、原始时间/地区及列表锚点。广告、相关搜索、折叠回复计数不当作完整评论。对每条候选沿其头像进入原生主页，读取完整抖音号、主页链接和账号类型。返回同一视频的同一条评论，再核完整正文和昵称。保存前后配对原件；不能证明回到同一对象时标未决，不能造可触达身份。
3. 精确平台评论 ID 优先；缺 ID 时只用冻结合同允许的近似键并说明局限。以逐行主页证据、VID、原文、账号、公司及来源通过已授予的原子提交保存；读回真实 PG ID、UID、内容、VID、原批次。持久状态未知先读原动作，不能换批重交。历史命中须有同视频/正文/身份实证，组织或缺身份按公司原政策分别处理，不当新增。
4. 样本上限、真实页尾、停滞和超时分别记录。显式 committed_partial_ids 仅交调用方指定的 1～50 条及精确原批次映射，并保持 source_run=null；正式采样保留同批次资格与采集原件。保留原视频处理状态，不代 103 评分或发单。

先从 qualification 的已验收交付核同一 `Video` 与资格，用 `record_read` 按冻结 VID 核实际租约、已入库 matched 和同本轮资格，再在当前设备核画面连续性。使用本轮原始评论面板、用户原生主页、复制后重新打开同一主页、返回同一条评论这四份原件。按实际观察用控件树或 PNG，记录真实动作名和格式。树无法确认单一作者或正文时，在当前原图读相同行与完整身份。

核主页完整抖音号、个人主页类型及昵称；匹配公司已启用抖音账号时排除，不能用昵称去猜抖音号。用该行头像进入主页、读取分享链接、回到同一条评论并逐字核对正文。纯视觉回到该行时重新读取昵称、正文和 comment_author；归属必须为 commenter。有多行时，独立看图按可见行锚核对。同一主页的原生回读通过后才提交，未确认的链接或昵称相似不能当同一身份。

进入该评论者的个人主页后，先从当前资料页核对唯一抖音号和昵称，再点右上角三个点，打开「分享名片」，在分享面板点「复制链接」。每次打开菜单或面板后，先从当前控件树确定目标，树读不到时看当前截图。找到了「分享名片」就当场取链，再离开主页。若树和截图均确认该主页没有此入口，记录缺项并换同一视频的下一条候选。沿受控空输入框粘贴并按当前原件确认唯一链接。树可确认时调用 `phone_open_pasted_profile`，args 为 `[粘贴结果树动作名]`，随后读取新树核账号。树无法唯一确认时，抓当前 PNG，经 `visual_observe` 读取 `search_value`，用 `[粘贴结果截图动作名,同图视觉观察动作名]` 打开，随后用新截图再次核相同完整账号、昵称和个人主页。回到同一视频的同一条评论，再核正文。四份原始观测按实际格式交付。

用 `record_insert` 提交一个 JSON 字符串，外层仅含 `record` 和 `artifacts`。record 填 source_video（同一 VID 的 `record_read` 回执中持久 `title` 原值）、comment_body、nickname、douyin_id、profile_url、account_type、comment_time、profile_ip、region、recipient_evidence。未知可选字段填 null；recipient_evidence 只填写本次身份判断和真实原件之间的关联说明。租户、视频来源、批次、正文摘要和旧款去重键由工具按冻结定义绑定。artifacts 提供 profile、panel、returned、reopened 四个对象，各含 action（本轮原件动作名）、format（xml 或 png）。

原写入回执中的 row 提供真实评论 ID、批次与原始证据引用。只有本轮新增、字段与当前所选评论一致，才计入提交。去重命中保留原行并记历史；缺转入资格、超过配额或原件不足时按实际缺项交付。向 103 交付独立验收的 ID 与原采集任务、运行身份。103 按同一冻结来源验证身份和业务行。

## 成功条件

当前采样/范围目标满足，完整身份和本轮资格/来源逐条可核，实际PG行与本次所选交接模式的读回一致。未达配额或缺身份/交接为partial/blocked；真实0评论按正式替代证据单列，不冒采到0条就达成5条配额。

## 副作用

会导航评论区与原生评论人主页，写本次取证/批次工件、经授权的评论行/历史消费和采样回执。只收集证据，不执行意向评分；不点赞、关注、回复、私信或发布。缺失的原显示时间/地区保留unknown，不能推测填值；字段合同不接受缺失时留未决原件，不报完整行。

## 结果与验收

业务交付的一级键为`outputs.Comment`（数组）、`outputs.Video`（数组）。只交已核实的字段。

交接时以实际 PG 评论 ID 和公司、批次对住本轮 `record_insert` 写入和读回。主 Agent 交接时在同一评论行核 `comment_body` 和 `source_video_url`，再从该行受信、可验证的 `recipient_evidence` 核实真实身份及评论来自哪条视频。使用该活动已封存的原生树或原始截图交叉核对。评论操作所见的正文 是现场选择的文本；它不能代替持久化的 `comment_body`。字段缺失、原件或归属不匹配时，该条保留未核实，再交付已证实的部分。

`evidence` 按本次合同的作用域和证据角色分组。每个叶值仅填写本 Activity 实际取得、可归档的相对文件路径。已确认终态宿主回执用输入的 `host_receipt_dir`、斜杠、真实动作名和 `.json` 形成该路径；业务读回取原文件的 `/response/output/result`。动作名、账号、正文、错误说明、哈希及 JSON 指针都不能独立作为凭证路径。

## 宿主恢复能力声明

恢复次数、授权范围和截止以本单为准。已确认成功的动作不重复执行。

<!-- agent-recovery-policy -->
```json
{"agent_recovery":{"max_additional_turns":1}}
```
