---
name: douyin-leadgen-activity-102-collection
description: 交出持久化且身份可验证的评论。用于从合格视频采集评论并读回或接手同一评论采集 Activity；不执行整个工作流。
metadata:
  version: 0.10.12
  primary_execution: agent-v1
  activity_ref: douyin_video_processing.collection
  activity_version: 2.8.10
  validation: awaiting-real-run
  support_files: []

  method_role: single-activity
  instruction_dependencies: self-contained

---

# 交出持久化且身份可验证的评论

仅执行 `douyin_video_processing.collection`，使用业务合同版本 `2.8.10`。方法版本变化不修改Activity身份或公司业务政策。本版允许连续性可证时复用已验收的视频身份原件，保留普通API显式交接与凭证补齐方法；离线校验不等于实机验收。

## 合同、执行提案与独立验收

读取本run冻结的完整当前Activity Contract，核对来源、Activity身份、版本与摘要；输入输出、前后条件、DoD及已选公司政策以该合同为准，不从旧specific检查列表另立标准。执行者交付的是执行提案和原始证据，不是验收结论；独立通用Checker读取同一合同并用只读工具核实事实。模型自述、工具verified摘要或退出0不能代替原件，也不能替下一Activity判通过。

预算只引用冻结Activity Contract的 `budget` 与本run原绝对截止：业务受 `run.deadline_ms` 约束，收尾受 `run.cleanup_deadline_ms` 约束，实际可用时间取适用Activity预算和相应绝对截止的更早者。换Activity、恢复或新工具调用不重置剩余时间；不得挪用收尾窗口新增业务。

`agent_recovery` 仅声明方法可选能力，不是本次重试额度。只有本run实际冻结的 `runtime.checker_repair` 明确授权、剩余额度与原截止仍有效时，才按失败原因和证据进行允许的返工；没有该设置不自行增回合。保留原Task/run、动作身份和已成功成果；未知副作用先读回，未知不重做，不能换nonce或generation重放。返工不增加本次批次、评分、录制或发送授权，不重复已成功业务动作。Checker不执行业务写入，也不授予发送权。

## 执行上下文与工具边界

读取当前 Activity 的冻结合同、方法绑定及已授予的工具。沿用 Task/run、公司/租户/line、政策版本、对象范围、动作身份和绝对截止。现场只调用本 Activity 工具清单中的能力，参数取实际 schema。需要的能力未提供时交付已取得的原件及缺口，标记 `blocked/tool_unavailable`。不调用旧脚本、整段 Activity 处理器、裸 ADB 或 SQL。未知副作用按原动作读回，不换动作重试。

## 现场执行

判断下一步手机操作时，按冻结的 `business.observation_mode` 执行。默认 `tree_first`，每次页面变化后先调用 `phone_tree`，用当前树的节点文本、状态和边界确定目标。树读取失败、为空、已过期，或缺少本步所需的字段或唯一目标时，立即用 `phone_screenshot` 取当前页面的原图，由 Agent 看图决定本步；截图路径和摘要不能代替实际画面。下一步重新按同样顺序取证。`vision_only` 直接看每一步的当前原图。两种路径都要求目标清楚，动作后核对新页面。

记录本步实际使用的观测方式和原件。截图可以支持其可见事实；提交身份、数值或发送证据时，还需满足冻结合同。工具若只接受树证据，保留截图并把该项标为证据不足；不得将截图当作树或推断缺失字段。沿用预检的设备绑定和有效租约，出现重新连接、owner 变化或现场冲突才重新核对。

## 输入与交付

输入已领且有效matched的VID/链接、公司/政策、当前原生账号与租约、qualification回执、`comment_limit`/策略/范围/预算、原历史评论核验工具和提交/读回工具。采样数量来自当前任务；5条是已有实测任务的授权值，不是所有任务默认上限。

输出完整评论的原文、原显示时间/地区、昵称、稳定 `douyin_id`、主页/视频链接、真实评论ID或明确近似去重键、line、batch、原生关联证据、`recipient_evidence`、PG ID与读回；另列新增、history_verified、duplicates、coverage及最后成功批次。未知身份原件单独留存，不能冒完整可消费行。

## 操作

1. 复用本轮独立核验的资格与预检账号，核同 VID、有效租约和公司/政策。已有成功的视频身份原件，且从该回执以来无切页、锁交接、外部接管或未知导航时，结合新鲜页面继续，免重复分享取链。连续性不成立则按冻结链接重新核出精确 VID。
2. 观察当前详情或评论面板，逐屏按配额读取真实评论全文、昵称、原始时间/地区及列表锚点。广告、相关搜索、折叠回复计数不当作完整评论。对每条候选沿其头像进入原生主页，读取完整抖音号、主页链接和账号类型。返回同一视频的同一条评论，再核完整正文和昵称。保存前后配对原件；不能证明回到同一对象时标未决，不能造可触达身份。
3. 精确平台评论 ID 优先；缺 ID 时只用冻结合同允许的近似键并说明局限。以逐行主页证据、VID、原文、账号、公司及来源通过已授予的原子提交保存；读回真实 PG ID、UID、内容、VID、原批次。持久状态未知先读原动作，不能换批重交。历史命中须有同视频/正文/身份实证，组织或缺身份按公司原政策分别处理，不当新增。
4. 样本上限、真实页尾、停滞和超时分别记录。显式 committed_partial_ids 仅交调用方指定的 1～50 条及精确原批次映射，并保持 source_run=null；正式采样保留同批次资格与采集原件。保留原视频处理状态，不代 103 评分或发单。

comment_commit 只引用本轮评论面板、该人原生主页链接、同一视频真实链接及返回原评论的原件。动作名来自工具回执，完整正文和昵称必须能逐项对照；不能自行声明稳定 UID/URL 或复制另一人的证据。

先读取上一个 qualification Activity 交付的同一 `Video` 与资格原件，再在当前设备核画面、有效租约及连续性。若上游缺少可读的资格或视频身份，记录具体缺口。

`comment_commit` 单个 JSON 参数包含 `panel_action, profile_action, profile_link, reopen_action, reopened_profile_action, returned_action, video_link, nickname, body`。tree_first 用当前实际树原件；`phone_open_pasted_profile` 的 args 为 `[profile_link.result]`，随后读取新树核账号。同一链接组内的 `before,detail,share,panel,copy,field,paste,result` 分别引用基线、详情、打开分享、分享面板、复制、受控输入框、粘贴及其结果的真实动作名。

vision_only 全程使用新鲜 PNG。顶层另传 `observations`，映射每个截图动作名到其独立 `visual_observe` 动作名。每个 `profile_link`、`video_link` 各有自己的 `observations`。在新图定位评论入口 `comments_bounds`，滚动位置用 `comment_scroll_bounds`；选择评论和回到该评论时分别读 `nickname,body,comment_author,comment_row_bounds,comment_avatar_bounds`。归属须为 commenter。存在多行时可给独立读图工具行内像素 `row_point:[x,y]`。只点本行头像。地区与时间只有可见才交 `comment_region,comment_time`。

在原生资料页独立核 `profile_nickname,personal_profile,douyin_id,profile_more_bounds`；`personal_profile` 必须为 personal，资料 IP 可按 `profile_ip` 原样保留。在名片菜单核该人的 `profile_share_bounds,profile_nickname,douyin_id`，分享面板核 `copy_bounds`，用 `search_value` 读回受控输入框的唯一官方链接。用 `phone_open_pasted_profile` 传 `[profile_link.result,profile_link.observations[profile_link.result]]`，打开刚粘贴的真实链接。以新截图再次核相同完整账号、昵称和个人主页，记 `reopen_action,reopened_profile_action`。原路返回核同一行，再回原视频核真实 VID。两种链接组可复用 `profile_link.result` 为 `video_link.before`。提交后读回实际评论 ID 及原公司签署的图像证据，向 103 交付 `committed_partial_ids` 和原采集 run。103 从原公司运行快照验签、核原件，无需操作手机。无法核任何强制原件时该行保持未决。


## 成功条件

当前采样/范围目标满足，完整身份和本轮资格/来源逐条可核，实际PG行与本次所选交接模式的读回一致。未达配额或缺身份/交接为partial/blocked；真实0评论按正式替代证据单列，不冒采到0条就达成5条配额。

## 副作用

会导航评论区与原生评论人主页，写本次取证/批次工件、经授权的评论行/历史消费和采样回执。只收集证据，不执行意向评分；不点赞、关注、回复、私信或发布。缺失的原显示时间/地区保留unknown，不能推测填值；字段合同不接受缺失时留未决原件，不报完整行。

## 结果与验收

业务交付的一级键为`outputs.Comment`（数组）、`outputs.Video`（数组）。只交已核实的字段。

交接时以实际 PG 评论 ID 和公司、批次对住本轮 `comment_commit` 读回。独立 Checker 在同一评论行核 `comment_body` 和 `source_video_url`，再从该行受信、可验证的 `recipient_evidence` 核实真实身份及评论来自哪条视频。使用该活动已封存的原生树或签署的图片来源交叉核对。评论操作的入参 `body` 是现场选择的文本；它不能代替持久化的 `comment_body`。字段缺失、原件或归属不匹配时，该条保留未核实，再交付已证实的部分。

`evidence` 按本次合同的作用域和证据角色分组。每个叶值仅填写本 Activity 实际取得、可归档的相对文件路径。已确认终态宿主回执用输入的 `host_receipt_dir`、斜杠、真实动作名和 `.json` 形成该路径；业务读回取原文件的 `/response/output/result`。动作名、账号、正文、错误说明、哈希及 JSON 指针都不能独立作为凭证路径。

## 宿主恢复能力声明

以下 `agent_recovery` 只描述可选能力，不能被解释为本次已选额度。实际是否允许返工及其次数只读本run冻结的 `runtime.checker_repair`；原授权、动作累计次数、未知不重做和绝对截止仍约束所有回合。

<!-- agent-recovery-policy -->
```json
{"agent_recovery":{"max_additional_turns":1}}
```
