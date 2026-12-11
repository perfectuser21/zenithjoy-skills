---
name: douyin-leadgen-activity-102-dedup
description: 交出本轮可处理的视频集合。用于核验本单视频来源、筛选与认领视频或接手同一判重 Activity；不执行整个工作流。
metadata:
  version: 0.8.32
  primary_execution: agent-v1
  activity_ref: douyin_video_processing.dedup
  activity_version: 3.3.15
  validation: awaiting-real-run
  support_files: []

  method_role: single-activity
  instruction_dependencies: self-contained

---

# 交出本轮可处理的视频集合

仅执行 `douyin_video_processing.dedup`，使用业务合同版本 `3.3.15`。方法版本变化不修改Activity身份或公司业务政策。实机验收以真实取链和后续业务回执为准。

## 合同、执行提案与独立验收

按本单冻结的 Activity 合同、公司政策和交件要求执行。子 Agent 直接读回关键业务结果，把原始回执与未确认项交给主 Agent。主 Agent 据此判断后续步骤，最终交付可从业务系统独立读回的记录。

预算只引用冻结Activity Contract的 `budget` 与本run原绝对截止：业务受 `run.deadline_ms` 约束，收尾受 `run.cleanup_deadline_ms` 约束，实际可用时间取适用Activity预算和相应绝对截止的更早者。换Activity、恢复或新工具调用不重置剩余时间；不得挪用收尾窗口新增业务。

恢复时沿用原 Task、run、动作身份和已完成成果。在本单授权和原截止内处理可恢复问题。写入、控制或发送结果未知时，先读回原动作和目标状态；未确认的动作不得重发。

## 执行上下文与工具边界

按冻结任务身份、公司/租户、对象范围和截止执行，保存本轮原始业务响应。未知的副作用先读回原动作。缺少所需能力时交已有证据、具体缺口和 `blocked/tool_unavailable`。

## 通用底座 1.0 直连设备

正式派单时核主 Agent 交来的本次任务身份、受管分配和预检租约。用同一设备的 `adb -P <adb_port> -s <adb_serial>` 现场操作。树用 `shell -T uiautomator dump /sdcard/window.xml`，成功后再用 `shell -T cat /sdcard/window.xml`；当前树读不到需要的信息时用 `shell -T screencap -p` 看原图。每次页面变化都重新观察，再决定一步。

用冻结声明的 `company_snapshot` 取本公司账号排除名单和原政策，先用冻结快照的 `excluded_douyin_ids` 逐项核实际完整抖音号；标准快照未投影该字段时，用同公司同版本的 `runtime_config.platform_accounts` 中启用且已核实的抖音账号完整 `douyin_id` 做自家号排除。显式配置的其他排除账号照原政策合并。没有可核快照或完整身份时保持未认领。对冻结清单逐 VID 用 `record_read` 读取 `zenithjoy.leadgen_videos` 的唯一 `(line_key, video_id)`、原批次或来源证据、链接、处理及资格状态、更新时间。按下文核原生作者和页面评论总量。来源、作者、公司账号名单或字段未核清时保留原因，保持未认领。

Agent 根据原状态和有效租约判断能否认领。用 `record_update` 提交 `key:{video_id}`、同一原行的 `expected:{video_url,discovery_metrics,process_status,harvest_batch,judgment_status}` 及 `changes:{}`。通用存储按冻结合同核公司范围、原处理状态、原批次及资格状态，并在写入时自动填本轮 `process_status`、`harvest_batch` 和 `updated_at`。更新时间在本轮用于读回，不输入条件更新。未过期的其他 owner 不触碰。独立 `record_read` 核同一行的本轮 owner、批次、实际更新时间与有效期；保留原来源、条件更新回执和本次读回。

调用前以实际 Activity 截止核剩余时间，通用工具的完成时限须在本轮剩余时间内。每个 VID 的认领条件更新只提交一次；超时、空回包或冲突时先独立读取同一 VID 和原 Task/run 归属，确认未知时保留未决，不重发认领。通用工具不支持同一记录的比较更新时交 `blocked/tool_unavailable`。

补证读到本轮实际复制的视频短链时，只在已有通用 HTTPS 能力及冻结链接授权时用 HEAD 读实际跳转，不自动跟跳。核入口名为 `v.douyin.com`，跳转名仅为冻结允许的 `v.douyin.com`、`www.douyin.com`、`www.iesdouyin.com`。只接受无用户信息、无显式端口、无空白的 HTTPS 链接，逐跳核 301、302、303、307 或 308 及实际 Location 后再访问，最多两跳，总时限取剩余 Activity 截止与 12 秒中的更早值。循环、超时、来源不明或终点不能读出同一 VID 时保持未认领。保留原复制值、HTTP 回执、跳转链和最终原生对象证据。

## 现场执行

默认按 `tree_first` 一步一看：先对当前设备读控件树，出现过期、空树或缺项时用当下截图。截图须实际查看。操作后观察新页面。

沿本轮设备分配及预检锁，现场发起单次原生 ADB 观察并依据该结果决定一个动作。页面变化后先读当前控件树，树不足时看当前截图，再对操作后的实际界面取证。断线重连、归属变化或现场冲突时重新核对本轮设备与锁。

## 输入与交付

输入公司/政策、本单明确的视频范围与可核实来源、真实VID/链接、页面评论指标及 ordinary/deep/auto 策略、领取数量/截止和队列工具。输出逐VID的 received/eligible/claimed/skipped、排除原因、真实 owner/租约期限、原来源及后续资格输入。

正式 Video.author 取经原生证据核实的同 VID 展示作者；Video.comment_count 取认领后正本同一行的持久已采数，包括真实 0。页面显示的评论总数仅用于策略。正式 `Video.keyword` 逐字取同一持久行的顶层 `keyword`。发现原词留作上游证据。持久字段缺失时保留未决。

## 操作

以冻结的公司快照核当前公司已验证账号排除名单。名单缺失、读回失败或身份冲突时，保留原因和原件，保持未认领。

1. 先读本单 VID 的持久行和来源证据。独立输入使用冻结的同租户规范链接，交付来源输入使用冻结的来源任务或别名。核公司、line、原批次、精确链接、同 VID 的展示作者和持久状态。排除合法完成、同政策已确认不合格、已隔离或其他 owner 的有效租约。无可认领的有效行时保留真实原因。
2. 读取该 VID 真实页面评论总量。同一冻结队列规则下，普通采集 ≤500，深采 >500。已采评论数、缺值或默认 0 不可替代。范围、原来源或作者不明时，只对仍在范围内的该 VID 补取现场原件。
3. 若已验来源原件包含同 VID 的原生作者抖音号，保留该原件。否则只补当前字段：从该视频的作者入口进入主页，读完整抖音号，与本公司启用账号精确比对；保留详情、作者入口与主页原件。返回此视频核实际链接和连续性。从实际分享面板取回链接，规范链接含 VID 页面仍须核实际作品。短链按前述通用 HTTPS 读回核定。昵称、评论者或未映射 sec_uid 不能代替作者抖音号。
4. 对每个实际合格的精确 VID 按上述原行条件认领，读回本人租约，逐个交 received/eligible/claimed/skipped、主键及理由。原发现批次及来源证据随本次交接保留；不以重写原发现凭证建立身份。空集合附筛选事实。

**粘贴取证的搜索编辑框**

先从分享面板读到实际复制确认。若当前唯一可编辑的搜索框已授权粘贴，核其聚焦且输入为空，再发一个粘贴动作。选不准或树把提示当正文时先读当前原图。保持焦点，按顺序归档 `paste_before` 与 `paste_after`；在现场读实际粘贴结果并核与所选视频一致，随后清自己的草稿。搜索栏外壳、搜索提交按钮和扫码入口都不用于清除。相机／权限弹窗不得授权，退出后重新观察。

独立输入的 `business.source_mode` 为 `tenant_record`，用 `scope.video_ids` 和 `scope.video_url` 选择本租户已登记的精确视频。持久行必须与输入链接和本轮公司归属吻合。交付来源输入用 `business.producer_key` 填写已验收的 101 任务 UUID 或本公司已登记的别名，并用 `scope.upstream[VID].run` 选择该原始运行。两种入口都只认可实际读回的同 VID 证据，缺原件或跨公司时保持未认领。

## 成功条件

候选集合和各排除原因可独立读回；每个 claimed VID 的公司、真实来源及唯一有效owner一致。真正无可处理输入记 empty/skipped，不报“已处理N条”或给资格阶段制造候选。

## 副作用

业务读回与事务视频租约领取或续期分别留痕。本Activity明确授权且现有设备锁、精确VID和业务截止均符合要求时，可使用既有设备上下文补读原生指标或作者身份。原生导航只为取证，不录音、采评论、评分、关注、点赞或发送。

## 结果与验收

业务交付的一级键为`outputs.Video`（数组）。只交已核实的字段。

按当前 Task、公司、租户和已冻结的公司版本核实际平台账号。交接时的公司只读事实从该公司行的 `runtime_config.platform_accounts` 核匹配账号，与本轮预检账号、来源和实际视频作者交叉核对。Actor 用当前已获的视频读取及领取工具，提交真实作者原件和领取回执；冻结派定号或不同来源的昵称不能单独证明同一作者。

`evidence` 按冻结合同的作用域和角色分组。每个叶值只引用本轮实际归档的原件相对路径；哈希和状态文字只用于核对原件。

## 宿主恢复能力声明

恢复次数、授权范围和截止以本单为准。已确认成功的动作不重复执行。

<!-- agent-recovery-policy -->
```json
{"agent_recovery":{"max_additional_turns":1}}
```
