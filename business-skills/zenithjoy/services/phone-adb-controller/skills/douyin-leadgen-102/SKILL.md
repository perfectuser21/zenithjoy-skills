---
name: douyin-leadgen-102
description: Workflow 102的活动组织与交接目录；实际执行由各Activity自己的Skill完成，不作为单Activity操作方法。
metadata:
  change_summary: "区分默认队列、显式已提交评论交接与正式采样，保留完整身份及单次评分边界"
  version: 0.13.59
  validation: awaiting-real-run
  support_files:
    - services/phone-adb-controller/skills/douyin-leadgen-102/references/activity-methods.json

  document_role: workflow-index

---

# Workflow 102 · 视频处理与评论采集

`douyin_video_processing` 是 Workflow；下表各 Activity 的 Skill 才是具体操作方法。消费可验证101来源，原子领取、按原政策判资格，合格才采评论。

## 通用底座 1.0

由启动指令交来 `workflow-run-input.json` 时，主 Agent 从中取得本次任务、运行编号、输入和截止。按下表为每个 Activity 启动子 Agent，给它该 Activity 的 Skill 绝对路径、本次输入、设备绑定和需要的上一步回执。实际操作由子 Agent 现场决定。涉及手机时，先读本次指定设备的控件树，读不到当前动作所需信息再看截图。根据真实读回和公司政策决定下一步；缺所需设备、账号或业务接口时，保留已完成结果并报告缺口。

通用底座提供 `resources.registered_activity.allowed_tools` 时，主 Agent 把本步名单及资源交给对应子 Agent。子 Agent 只调用本步所需的已登记能力。使用 `callStandaloneSkillTool(connection_file, 'invoke', {activity_key, kind, action_name, args})`，其中 `args` 是该能力需要的字符串数组，`action_name` 在本 Activity 内对应一次已定义操作。读取 `result.state`、`result.exit_code` 和 `result.output.result`，保留返回的实际 `evidence_ref`。未知请求保留原动作回执，禁止更换动作名补发。

正式派单把本单设备资源交在冻结输入的 `resources.registered_activity`。主 Agent 把其中的 `client`、`connection_file`、本次 `task_id`、`run_id` 和该步 `activity_key` 交给对应子 Agent。子 Agent 可从该 `client` 导入 `callStandaloneSkillTool`，按 `callStandaloneSkillTool(connection_file, operation, {activity_key})` 单步租用资源，读取 `result`。预检使用 `lease_acquire`，设备观察或控制的 Activity 在操作前使用 `open_adb`。清理子 Agent 核实本单动作和归位状态后使用 `lease_release`。设备连接只在当前 Activity 内用，下一个 Activity 以自己的键申请。资源缺失、锁申请失败或动作仍未确认，保留现有证据与对应状态。

拿到 `open_adb` 返回的 `adb_server_socket` 和 `serial` 后，用标准 ADB，设置 `ADB_SERVER_SOCKET` 并用 `adb -s <serial>` 指定本单设备。设备串号须与任务中已指定的 `device_binding.adb_serial` 一致。每遇新页面先用 `shell -T uiautomator dump /sdcard/window.xml`，成功后用 `shell -T cat /sdcard/window.xml` 读取本次完整 XML。树失败、空白或缺当前步骤所需信息时，用 `shell -T screencap -p` 保存并查看当前原图。子 Agent 看结果决定一个动作，操作后重新观察。每条命令沿用本单连接，禁止另开 TCP 连接。

读回本次视频逐项判定、合格视频的评论结果和实际入库记录；部分采集须标明范围和仍欠的证据。业务结果由主 Agent 在全部必要 Activity 和收尾完成后提交。在当前可写工作目录创建 `workflow-result.json`，字段为原输入文件中的 `task_id`、`run_id`，以及 `status`、`summary`、`evidence`。状态取 `completed`、`failed` 或 `needs_review`。已完成须有读回的业务产物引用，写入 `evidence` 里的 `{"ref":"原业务记录引用"}` 对象。取不到证据时按实际状态提交；Activity 返回文字和进程退出都不能当业务产物。

本单有可供后续 Workflow 消费的已确认产物时，把它们加入回执的 `deliveries` 数组。每个 Activity 只交一项，字段为 `activity_key` 和 `outputs`；本流程的共享交件来自 `collection`，按其 Activity Skill 交 `Comment`。保留后续比对所需的真实业务字段、记录 ID 和证据摘要。下游仍从本公司业务库读回相同记录并核原运行，缺失或不一致时保持受阻。不要把截图原件、大段原始页面或凭据放入交件。

以下冻结宿主的验收约定供该入口的既有运行使用。两种入口都保留本次公司政策、业务证据和副作用边界。

## 合同、执行提案与独立验收

读取本run冻结的完整当前Activity Contract，核对来源、Activity身份、版本与摘要；输入输出、前后条件、DoD及已选公司政策以该合同为准，不从旧specific检查列表另立标准。执行者交付的是执行提案和原始证据，不是验收结论；独立通用Checker读取同一合同并用只读工具核实事实。模型自述、工具verified摘要或退出0不能代替原件，也不能替下一Activity判通过。

预算只引用冻结Activity Contract的 `budget` 与本run原绝对截止：业务受 `run.deadline_ms` 约束，收尾受 `run.cleanup_deadline_ms` 约束，实际可用时间取适用Activity预算和相应绝对截止的更早者。换Activity、恢复或新工具调用不重置剩余时间；不得挪用收尾窗口新增业务。

`agent_recovery` 仅声明方法可选能力，不是本次重试额度。只有本run实际冻结的 `runtime.checker_repair` 明确授权、剩余额度与原截止仍有效时，才按失败原因和证据进行允许的返工；没有该设置不自行增回合。保留原Task/run、动作身份和已成功成果；未知副作用先读回，未知不重做，不能换nonce或generation重放。返工不增加本次批次、评分、录制或发送授权，不重复已成功业务动作。Checker不执行业务写入，也不授予发送权。

## 活动组织

`preflight → dedup → qualification → collection → cleanup`

资格已逐项验收、所有目标真实 rejected 时，保留结果并从 qualification 进 cleanup。只有合格视频才进入 collection。采集的账号标识取自宿主交接，昵称取自本轮预检的原生回执。资格主判先固定同片视听证据，再走原有单次调用。

| Activity | 唯一操作Skill | 方法版本 |
|---|---|---|
| `preflight` | [douyin-leadgen-activity-102-preflight](../douyin-leadgen-activity-102-preflight/SKILL.md) | `0.12.9` |
| `dedup` | [douyin-leadgen-activity-102-dedup](../douyin-leadgen-activity-102-dedup/SKILL.md) | `0.8.23` |
| `qualification` | [douyin-leadgen-activity-102-qualification](../douyin-leadgen-activity-102-qualification/SKILL.md) | `0.9.16` |
| `collection` | [douyin-leadgen-activity-102-collection](../douyin-leadgen-activity-102-collection/SKILL.md) | `0.10.21` |
| `cleanup` | [douyin-leadgen-activity-102-cleanup](../douyin-leadgen-activity-102-cleanup/SKILL.md) | `0.11.14` |

机器引用真身为[Activity方法清单](references/activity-methods.json)，版本必须与上述方法文件一致。101/102共用同一份preflight与cleanup，不复制。

## 输入与交接

- 由调用者提供真实Task/run、公司/租户/line、冻结公司配置与原政策、处理范围/数量/截止及各Activity获授权工具和资源。Workflow负责组织与交接，不替Activity猜账号、扩大范围或自创工具权限。
- 每个Activity只读本次明确输入和自己的方法，不回读本目录作操作前提，不再加载旧业务Skill。后继Activity消费前驱真实持久回执；未知或失败不能用文字补pass。cleanup仍按原责任处理，不能把业务失败洗成完成。
- 逐VID真实资格、完整原生评论身份、PG新增/历史/重复与正式采样交接。采样达标不等于全量采尽。
- 103普通队列不绑定某次102；正式采样必须明确来源并核交接，不得意外继承或自行补造SOURCE_RUN。资格、采集、评分、标记、配送分别报告；104发送仍需独立授权。

## 工作流之间的异步交接

101持久化视频，102消费已验证视频并采评论；103独立消费本公司合格的已提交评论，104独立消费配送已确认的合格订单。各Workflow内部按Activity顺序执行，Workflow之间通过持久队列解耦，不强制同一run或等整批上游完成。

普通103默认队列仍要求评论所属视频已核资格且状态为“评论已采”。`collect_partial`只表示部分评论已提交，不证明身份完整或视频已采尽，也不会自动进入默认评分队列。

普通API活动可由调用者显式交接 `committed_partial_ids` 精确评论ID清单（1～50条，`source_run=null`）：仅接纳原生身份与视频配对证据完整verified、同102来源批次、账号绑定和102/103冻结公司/租户/line/版本/政策及评分规则一致的已提交评论。视频保留“待判定”或原102处理租约；unknown凭证不能评分，具体补证据和操作分别见collection、scoring、mark_leads各自方法。此模式不扩大默认队列。

正式102采样仍须明确指定其102 `source_run`，并核对该run合格的reconciliation、完整spans及qualification/collection精确交接；普通API显式交接不能替代这些正式凭证。未完成或失败来源不能靠改状态放行，任务显式限批时保留原来源范围。

“可独立消费”说明队列关系，不代表已有常驻消费者或自动唤醒；每次由已配置的调度或本次任务实际启动，启动方式与运行证据分别核实。同一手机的101/102/104仍遵守设备锁，103评分和标记不占手机。

## 实现与状态

本版每个 Activity 绑定独立 Skill。Agent 读取方法和已授予的工具，按现场观测决定下一步。正式宿主照原冻结合同/绑定授权，普通API任务照本次明确工具授权，二者不能伪装或互相降级。旧managed工具说明保留为历史兼容资料，不是新的执行前置。

本文件说明Workflow组织；具体实现和发布状态按该次Task及固定源码核实。方法自包含/离线评审与真实实机、工具能力验收分别记录；缺专用指标或正式采样回执时如实报告，不宣称整版通过。

## 宿主恢复能力声明

以下 `agent_recovery` 只描述可选能力，不能被解释为本次已选额度。实际是否允许返工及其次数只读本run冻结的 `runtime.checker_repair`；原授权、动作累计次数、未知不重做和绝对截止仍约束所有回合。

<!-- agent-recovery-policy -->
```json
{"agent_recovery":{"max_additional_turns":1}}
```
