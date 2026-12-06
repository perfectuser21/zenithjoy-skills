---
name: douyin-leadgen-activity-101-collect-videos
description: 按关键词交出筛选后的视频链接。用于采集关键词搜索结果或接手同一视频发现 Activity；不执行整个工作流。
metadata:
  version: 0.13.8
  primary_execution: agent-v1
  activity_ref: douyin_video_discovery.collect_videos
  activity_version: 5.6.6
  validation: awaiting-real-run
  support_files: []

  method_role: single-activity
  instruction_dependencies: self-contained

---

# 按关键词交出筛选后的视频链接

仅执行 `douyin_video_discovery.collect_videos`，使用业务合同版本 `5.6.6`。方法版本变化不修改Activity身份或公司业务政策。本版为说明重写，离线校验不等于实机验收。

## 合同、执行提案与独立验收

读取本run冻结的完整当前Activity Contract，核对来源、Activity身份、版本与摘要；输入输出、前后条件、DoD及已选公司政策以该合同为准，不从旧specific检查列表另立标准。执行者交付的是执行提案和原始证据，不是验收结论；独立通用Checker读取同一合同并用只读工具核实事实。模型自述、工具verified摘要或退出0不能代替原件，也不能替下一Activity判通过。

预算只引用冻结Activity Contract的 `budget` 与本run原绝对截止：业务受 `run.deadline_ms` 约束，收尾受 `run.cleanup_deadline_ms` 约束，实际可用时间取适用Activity预算和相应绝对截止的更早者。换Activity、恢复或新工具调用不重置剩余时间；不得挪用收尾窗口新增业务。

`agent_recovery` 仅声明方法可选能力，不是本次重试额度。只有本run实际冻结的 `runtime.checker_repair` 明确授权、剩余额度与原截止仍有效时，才按失败原因和证据进行允许的返工；没有该设置不自行增回合。保留原Task/run、动作身份和已成功成果；未知副作用先读回，未知不重做，不能换nonce或generation重放。返工不增加本次批次、评分、录制或发送授权，不重复已成功业务动作。Checker不执行业务写入，也不授予发送权。

## 执行上下文与工具边界

读取当前 Activity 的冻结合同、方法绑定及已授予的工具。沿用 Task/run、公司/租户/line、政策版本、对象范围、动作身份和绝对截止。现场只调用本 Activity 工具清单中的能力，参数取实际 schema。需要的能力未提供时交付已取得的原件及缺口，标记 `blocked/tool_unavailable`。不调用旧脚本、整段 Activity 处理器、裸 ADB 或 SQL。未知副作用按原动作读回，不换动作重试。

## 现场执行

读取本任务冻结的 `business.observation_mode`。默认 `tree_first`，默认读取当前控件树，按本轮节点的文本、角色和边界定位。指定 `vision_only` 时不调用控件树，纯视觉模式直接观察当前原截图；树为空、过期或节点含糊时也可改用截图。图片必须实际可见，只有路径、摘要或文字描述时不能据此点击。截图可用于普通导航；持久化身份或指标时逐项满足冻结合同的原件要求。若纯视觉模式缺合同要求的其他证明，保留已取得的图像并报告缺口，不偷偷读取树。动作后再看新页面，页面或目标身份不清时停止。沿用预检的设备绑定和有效租约，出现重新连接、owner 变化或现场冲突才重新核对。

## 输入与交付

输入已通过的设备/账号上下文、公司与 line、关键词及其任务/公司启用配置来源、排序/时间/地区/时长/范围筛选、唯一成功视频上限、尝试/屏数上限和截止。数量缺失先从当前任务或运营配置取，仍缺则由调用方补齐；不把某次1条冒烟当默认产能。

输出逐视频真实 `line_key/video_id/video_url/title/author/keyword/comment_count/harvest_batch` 与 `discovery_metrics`：同视频原始点赞/页面评论显示值、解析值或 null、分档、观测时间、身份与证据摘要。业务字段 `comment_count` 保留102“已采评论数量”语义，不存页面评论总数。另报实际成功唯一VID数、尝试数、重复观测、停止原因和 `all_results_scanned`。

## 操作

1. 沿本轮预检绑定观察当前页面，进入搜索并输入冻结关键词，核对「视频」已选和结果已加载。按真实控件选择本次排序、时间、地区、时长和其他筛选，分别保存面板、选中项及筛选后原首屏。已选项不再点击。
2. 按原首屏顺序记录槽位、标题、作者、时长、广告及未知项。只处理冻结额度允许的槽位，点开前再观察当前原槽位。进入视频详情观察分享面板，选择「复制链接」，从工具实际提供的可信回读或原生未提交输入框的粘贴内容读回完整链接。仅在本轮工具可解析时把短链确认为规范视频 URL 和 VID。图文另列，不向联系人转发，不按标题猜 VID。
3. 用同一次详情原件关联 VID、原生作者、页面点赞/评论原文、观测时间。精度不足或缺失的数值保留 null，记录原显示值；按冻结业务契约交分档和公司绑定。页面评论数与 PG 已采评论数分别保存。回不到同一首屏和筛选时交部分结果。
4. 按 VID 先读取持久现状，通过本活动获准的原子视频写入提交完整观测，再读回保持了旧行资格、转写、归属和已采数的同 VID 真行。写入未知只读回。无持久化能力可保留原生发现与缺口，不能计为已保存。每一行 outputs.Video 都交完整业务字段；新增、已存在、重复尝试、未决、搜索上限和实际停止原因分别报告。

保留当前正式 `Run.discovery_input`：schema1 的 `max_candidates` 限首屏卡片数，超额零候选动作；schema2 的 `max_attempts` 限实际尝试，只试前N个原槽位。两模式互斥、唯一关键词、单首屏，不翻屏、不恢复视口、不用重入重置额度。重复、缺身份、失败均耗尝试；失败或未知按原安全规则停止，不为凑N补槽。`target_count` 是独立成功唯一VID上限。schema2已知无失败且达到尝试N时，可完成有界采样，但必须 `all_results_scanned=false`，不能声称新增N条或搜尽。

真实 `no_cards` 只在同一搜索范围内明确的原生空结果证据符合当前合同的empty条件时交付empty，并停止依赖视频产物的后续业务，不凑造视频。

逐 VID 的 `outputs.Video` 行交同一原行的 line_key、video_id、video_url、title、keyword、comment_count、harvest_batch、discovery_metrics 及同 VID 原生证据支持的 author。discovery_metrics 交原完整层级和值，含点赞及评论的 raw/value、分档、观测身份与时间、政策/公司绑定、evidence 类型和摘要。拿不到原值保持未决。用 handoff 按 VID 交原卡片、分享链接、指标原件、写前状态、写入和写后读回；按 run 交搜索页签、筛选、首屏和真实空态。大 XML 引用实际归档，不把摘要当成原件。

按本轮冻结的 delivery.report 保留 video_page_screenshot、cards_screenshot，要求 XML 时保留实际 video_page_xml、cards_xml。两种观察方式均以同一关键词、已选页签和同一首屏为依据。每行原始指标保留 company_binding、source_commit、evidence_id、comment_tier、observed_at 和 digest。持久 inserted 只用原写入回执；judgment_status 属于资格，与本次新增独立。保留写前后原件和取链/详情动作名，不能事后补写前状态。

video_commit 只引用本轮真实详情及链接动作原件；title、keyword 须与原始任务及现场一致。视频 ID、规范链接、点赞/评论指标只以原件和独立读回为准。

`video_commit` 的 args 为含一个 JSON 字符串的数组，对象只含 `title, keyword, link`。链接证明对象的键是 `before, detail, share, panel, copy, field, paste, result`。每个值填同一 Activity 中已完成的真实动作名，分别关联开始观察、详情、打开分享、分享面板、复制链接、读回输入框、原生粘贴、读到结果。 视频 ID 和指标从原件核出，不能用提案自报值写库。

纯视觉需要持久化可见事实时，先从本 Activity 的 phone_screenshot 取得原始 PNG，再调用 `visual_observe`，args 含一个 JSON 字符串，对象只含 `image_action` 与 `fields`。前者取该截图的实际动作名，后者只列本次需要的可见字段。读取返回的 raw_object_fields，并核 task/run、activity、profile、serial、image_action、image_sha256 与独立 verifier 回执。一张图缺字段时保留 null；屏上明确的 0 保留原文。

纯视觉取链时，每个链接证明对象在原八个动作外增加第九个键 `observations`，值是「本轮手机截图动作名 → 针对该图的 visual_observe 动作名」的映射。对首次粘贴留下的 before 图、复制后确认空输入框的 field 图、最终粘贴的 result 图分别取 search_value；空框须明确为 EMPTY_FIELD。detail 图取 share_bounds，panel 图取 copy_bounds。若需点安全搜索框，用动作前的新截图取 search_bounds。只使用各自原图的像素边界，份数、顺序或前后剪贴板结果不足以证明本次复制时交未决。 发现视频时在同一 detail 图同时取 title、likes_raw 和 comment_count_raw，保留实际原文和缺失项。把含 observations 的 link 放入本次 video_commit 参数。

## 成功条件

本轮真实视频身份、原生筛选、指标与来源均有原件，实际持久行和专用指标独立读回通过，计数/停止原因可回算。只交发现结果；不录音、不判断视频业务资格、不采评论、不调用103，也不释放共享设备资源。

## 副作用

实际副作用包括搜索/筛选/详情导航、工具取链带来的剪贴板变化、截图/XML工件，以及经授权的视频/指标持久化。关键词、卡片/链接可交本次批准的解析/定位工具；不发送评论、点赞、关注、私信或作品，不调ASR/评分。

## 结果与验收

业务交付的一级键为`outputs.Video`（数组）、`outputs.Run`（对象）。逐项按合同字段交真实业务值。

用本轮同一 VID 的原生详情、作者卡片或该原图的独立观察核实作者。将作者原件与该作真实链接及本轮取链动作关联，交独立 Checker。PG 的 videos 表用于对照持久化的视频、计数和来源；其中没有 author 列。只有昵称、标题相近或其他视频的作者卡片时，将作者保留为未核实。

`evidence` 使用合同的作用域和角色分组，每个叶值只交一份本 Activity 已取得的可归档相对文件路径。引用终态宿主回执时，以 `host_receipt_dir`、斜杠、实际动作名和 `.json` 拼出路径，实际结果从原文件的 `/response/output/result` 读取。状态文字、哈希、数据库键及 JSON 指针本身不能当作文件。

## 宿主恢复能力声明

以下 `agent_recovery` 只描述可选能力，不能被解释为本次已选额度。实际是否允许返工及其次数只读本run冻结的 `runtime.checker_repair`；原授权、动作累计次数、未知不重做和绝对截止仍约束所有回合。

<!-- agent-recovery-policy -->
```json
{"agent_recovery":{"max_additional_turns":1}}
```
