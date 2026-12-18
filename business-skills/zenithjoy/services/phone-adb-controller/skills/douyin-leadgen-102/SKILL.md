---
name: douyin-leadgen-102
description: Workflow 102的活动组织与交接目录；实际执行由各Activity自己的Skill完成，不作为单Activity操作方法。
metadata:
  change_summary: "0.15.1 交接前主动续期并从原断点继续"
  version: 0.15.1
  validation: awaiting-real-run
  support_files:
    - services/phone-adb-controller/skills/douyin-leadgen-102/references/activity-methods.json

  document_role: workflow-index

---

# Workflow 102 · 视频处理与评论采集

`douyin_video_processing` 是 Workflow；下表各 Activity 的 Skill 才是具体操作方法。消费可验证101来源，原子领取、按原政策判资格，合格才采评论。

## 通用底座 1.0

<!-- shared-capabilities -->
```json
{"shared_capabilities":["android.ui-tree","records.dedup","douyin.comment-rows"]}
```

只交接受信宿主提供的只读能力。同一原件、参数与版本只解析一次，交接摘要和原件引用，主 Agent 独立核证时按需取字段，不重复展开整树。以本单授权、冻结工作流与当前活动声明的交集为限。核对每次调用的版本、原件与结果，异常交原活动 Agent 接管。修复须独立验收再复用，不能据此扩大权限或重放写入。

按活动 ID 使用本单绑定的 agent_type。补证优先续接原子线程，确需接替时沿用同一步的角色、证据和剩余预算。主 Agent 交接本单实际 ADB 端口、序列号和原件位置，确认录音进程实际使用预检的 ADB 服务端口，不能只核序列号。资格步骤先核同片、连续音轨和单轮物理边界；文字完整性在转写后检查，不把人工预听作为调用百炼的前提。百炼返回 ASR_RESPONSE_HAVE_NO_WORDS 时，核对请求与 WAV 摘要、播放源、有效音量和覆盖区间。未识别出词不等于已证实无语音。仅在有可纠正的原因且有剩余额度时复试；仍无可靠文字则按本单政策处理，依据不足保留 unknown。已核实的有效旧判按原政策复用，不重复评分。

多目标单按逐条结果推进。单条未决先保留原件，继续本单已授权且不依赖该条的其他目标。未获资格的条目不得进采集，不把局部成功报成整批完成。单目标不擅自换片。

主 Agent 只读本单冻结的 Workflow Skill、活动索引、合同与运行输入，按索引逐项委派。子 Agent 只读自己的 Activity Skill、本单输入及前序真实交件，现场观察后逐步执行。双方不调用自写业务脚本、业务代理或预置执行器。只传已授权的原生工具、只读能力、数据源和凭据引用，不传密钥。主 Agent 等交件事件，按最早租约和截止预留续期与收尾时间。正常执行不轮询子线程或复读现场文件。按设备锁、视频认领、业务截止和收尾余量算出最早介入时间。支持消息提前唤醒时，一次等待到该时间或工具允许的上限，取较早者，不按固定短周期唤醒。子 Agent 在交件、异常或租约变化时主动通知。租约不明先查清，禁止睡过续期点。异常、续期或接近截止时主动介入。交件按原件引用从同租户正本和本轮原件独立核验，缺项只补相关证据，再交接。

同片同批已授权多条时，在一个采集 Activity 内逐条独立取证、去重和读回。只传差量、累计数量和原件引用。不要为每条重启整单或重复资格判定。不得扩大配额、串单复用或省略单条身份核验。单条任务仍只采一条。

由启动指令交来 `workflow-run-input.json` 时，主 Agent 从中取得本次任务、运行编号、输入和截止。按下表逐个启动子 Agent，每次明确指定 `fork_turns=none`。启动指令须交代当前 Activity 名称与目标、实际冻结的 Activity Skill 绝对路径、`workflow-run-input.json` 绝对路径、`run.deadline_ms` 与 `run.cleanup_deadline_ms`，以及当前 Activity 所需的前序真实交件原件引用。子 Agent 据此读取自己的方法、冻结输入和实际前序交件，在本轮截止和资源范围内现场执行。主 Agent 核对真实返回后再启动下一项。

子 Agent 使用 Codex 当前可用的工具，按 Activity Skill 现场选择操作。业务读写沿用本单的账号、设备、租户和目标范围。同一个动作结果未知时，先读回原动作的状态。

持有视频时，在每次交接前和等待期间用数据库时间复核最新认领回执。领取或续期满 8 分钟前安排唤醒，若预计本步加核验和收尾将越过到期点则提前介入。转入采集时剩余不足 10 分钟，先续再交。让当前执行者停在安全断点并确认无在途写入，交原判重子 Agent 按同单续期规则核验。确认新期限后将新回执交给执行者及收尾步骤，从原断点继续，不重做已完成的转写、判定或提交。等待回复不能睡过介入点。续期未确认时先核实原动作，不能仅凭余量不足判失败。若确实无法续且剩余时间不足以安全完成，趁有效尽早按收尾规则归还，保留断点和阻碍证据。

主 Agent 在预检后核对本次分配的 `source_sha256` 与受管来源，从该来源核实公司、租户、业务线、政策 ID 和版本。将同版政策原件引用随预检、判重结果交给资格子 Agent，录前从同租户分配的 `context.credentials.provider_env_files` 核实唯一获授权的 DashScope 服务引用，交接本单批准的百炼地域、模型、端点及录音和转写剩余预算的依据。只交引用，不展开文件内容。缺少交件时先从本单冻结分配及已授权配置补查，不让下一个子 Agent 自行猜版本或地域。活动内可恢复的现场问题由当前子 Agent 在原预算内继续处理，不重新认领。

资格子 Agent 报录音依赖缺失、循环越界或尾词重复时，主 Agent 先查原进程、音轨、切片边界、已用请求和剩余租约。让原子 Agent 先修复同包依赖或复用原件核实完整单轮，核验新切片后再判断是否仍可转写。只在本单批准的剩余额度内继续，未知请求先查原动作，不重置次数。已有可信转写则接续资格判断，不重复收费；确实无法补齐时记录证据、有效办法和受阻环节，按合同收尾。

从冻结公司配置核公司、租户、line、政策版本与目标账号。使用授权 PostgreSQL 客户端查正本与条件写入，提交后独立读回。保存本轮真实原件和回执。缺同租户访问、原子条件或读回能力时交 `blocked/tool_unavailable`。资格子 Agent 用抖音原生 1.5 倍播放，现场只录播放音频，核同片音源和连续播放范围，恢复原倍速，直接向百炼 qwen-audio-3.0-asr-flash 提交已核实的 WAV。

正式派单时，从冻结输入的 `resources` 读取受管设备和账号分配，并由预检子 Agent 核对和取得本轮租约。预检返回实际持锁与本人账号证据后，再交给有相应需要的后续子 Agent。换 Activity 时交接同一租约，清理时只归还本单拥有的资源。设备、账号或租约未确认时，保留已有证据并报告受阻。

用标准 `adb -P <adb_port> -s <adb_serial>` 指向本单冻结的 `device_binding.adb_port` 和 `device_binding.adb_serial`。每遇新页面先用 `shell -T uiautomator dump /sdcard/window.xml`，成功后用 `shell -T cat /sdcard/window.xml` 读取当前 XML。树失败、空白或缺当前步骤所需信息时，用 `shell -T screencap -p` 保存并查看当前原图。子 Agent 看结果决定一个动作，操作后重新观察。每条命令沿用本单连接，禁止另开 TCP 连接。

读回本次视频逐项判定、合格视频的评论结果和实际入库记录；部分采集须标明范围和仍欠的证据。业务结果由主 Agent 在全部必要 Activity 和收尾完成后提交。在当前可写工作目录创建 `workflow-result.json`，字段为原输入文件中的 `task_id`、`run_id`，以及 `status`、`summary`、`evidence`、`deliveries`。状态取 `completed`、`failed` 或 `needs_review`。已完成须有读回的业务产物引用，写入 `evidence` 里的 `{"ref":"原业务记录引用"}` 对象。取不到证据时按实际状态提交；Activity 返回文字和进程退出都不能当业务产物。

主 Agent 核验下列边界，业务写入只由获授权的子 Agent 执行。仅在获授权的原生客户端进程内读取本轮凭据引用。命令行、终端、日志和交件都不得输出连接串、密钥或原生异常。出错仅报脱敏错误类别、操作和未决范围。无法保证时停止。不调用业务服务、业务脚本或预制代理。涉及数据库时，按冻结授权直连 PostgreSQL，用参数化查询限定租户、公司、line 和目标范围。以原生读写和提交后独立读回的原件验收，不拼造旧协议回执。

每个已完成的 Activity 在 `deliveries` 中交一项。`deliveries[].activity_key` 逐字取冻结合同 `activities[].key` 的短名，不带工作流前缀，不得用 `activity_ref`。`outputs` 为该 Activity Skill 实际交回、主 Agent 已核实的非空对象。只有交件覆盖本次合同的全部 Activity，且业务和收尾验收通过，才写 `completed`。失败或待核时只保留已核实的交件，在 `summary` 写明缺项；没有已核实的交件时写空数组。预检和收尾分别填 `preflight`、`cleanup`。提交前核 `summary` 为 1–2000 字，`evidence` 最多 24 条，每项仅含非空 `ref`，每个引用最多 500 字。

供下游 Workflow 使用的共享交件来自 `collection`，按其 Activity Skill 交 `Comment`。保留后续比对所需的真实业务字段、记录 ID 和证据摘要。下游仍从本公司业务库读回相同记录并核原运行，缺失或不一致时保持受阻。不要把截图原件、大段原始页面或凭据放入交件。

## 合同、执行提案与独立验收

按本单冻结的 Activity 合同、公司政策和交件要求执行。子 Agent 直接读回关键业务结果，把原始回执与未确认项交给主 Agent。主 Agent 据此判断后续步骤，最终交付可从业务系统独立读回的记录。

预算只引用冻结Activity Contract的 `budget` 与本run原绝对截止：业务受 `run.deadline_ms` 约束，收尾受 `run.cleanup_deadline_ms` 约束，本版各业务步骤共用整单剩余时间，收尾共用清理窗口。主 Agent 在将受阻结果提交为终态之前，须独立复核原件并尝试可行的替代方法。换Activity、恢复或新工具调用不重置剩余时间；不得挪用收尾窗口新增业务。

恢复时沿用原 Task、run、动作身份和已完成成果。在本单授权和原截止内处理可恢复问题。写入、控制或发送结果未知时，先读回原动作和目标状态；未确认的动作不得重发。

主 Agent 对本单目标负责。子 Agent 报错时，先核对目标差距、最后一次成功的原件、实际副作用、剩余时间与额度。能恢复就要求原子 Agent 换一种可验证的办法，从首个未完成处继续，核实结果再交接。原执行已停且合同允许时才可接替。不要并发争用资源、盲目重复或另开任务重置预算。

云手机仅经原受管连接正向转发录音。连接变化或未授权时，核实本单录音已停，保全已有原件并交维护，原连接恢复且租约有效后再续。录音器未就绪，先核进程、原件与计次依据。区分启动失败、录制中断和转写失败。已验证的同片音频可以沿用时只补转写，转写已核实就只补判定。

未达目标时，主 Agent 必须核实硬性阻碍的证据。仅在授权、租约、额度或截止不允许继续，或核实必要条件确实无法满足且安全替代方法已用尽时，才结束受影响的动作。继续其余获准且独立的工作，按合同收尾。正常业务判定按原标准交付，不为达标放宽证据或改变结论。

每次故障在本轮工作目录留脱敏记录，恢复成功也要记录。写明 Activity、现象、证据引用、尝试与结果、有效办法或剩余阻碍，以及应改进的 Workflow 或 Activity。主 Agent 在 `summary` 汇总，按既有 `evidence` 格式引用记录，避免暴露个人信息和凭据。不得修改本轮冻结的 Skill。

## 活动组织

`preflight → dedup → qualification → collection → cleanup`

资格已逐项验收、所有目标真实 rejected 时，保留结果并从 qualification 进 cleanup。只有合格视频才进入 collection。采集账号取自本轮受管分配和预检实际原生读回。主 Agent 与资格子 Agent 按同片纯音频、有效播放范围和百炼转写原文验收，不要求视频帧或片头截图，再依据当前公司冻结政策判断并记录原文依据。

| Activity | 唯一操作Skill | 方法版本 |
|---|---|---|
| `preflight` | [douyin-leadgen-activity-102-preflight](../douyin-leadgen-activity-102-preflight/SKILL.md) | `0.14.0` |
| `dedup` | [douyin-leadgen-activity-102-dedup](../douyin-leadgen-activity-102-dedup/SKILL.md) | `0.10.1` |
| `qualification` | [douyin-leadgen-activity-102-qualification](../douyin-leadgen-activity-102-qualification/SKILL.md) | `0.11.0` |
| `collection` | [douyin-leadgen-activity-102-collection](../douyin-leadgen-activity-102-collection/SKILL.md) | `0.12.0` |
| `cleanup` | [douyin-leadgen-activity-102-cleanup](../douyin-leadgen-activity-102-cleanup/SKILL.md) | `0.13.0` |

机器引用真身为[Activity方法清单](references/activity-methods.json)，版本必须与上述方法文件一致。101/102共用同一份preflight与cleanup，不复制。

**领取前复核与接续**

每个视频先查同一 VID 的页面评论总量及证据，再判重、认领。主 Agent 复核判重交件里的来源、原文、数量、时间和分流依据，覆盖原发现、历史库存、缓存命中、续跑和直接指定。零评论不得进入资格判定，不能因过去转写、判定合格或已在队列就继续。总量缺失、冲突或只有「评论」时先让原步骤补取同片原件。页面已明确为空就记排除，仍无法核实则记未决。核对未发生认领或新增写入。已存在本人认领时按收尾规则核归属，保留既有结果。

单个视频未决先在原预算内换方法补证。确认没有在途设备动作和不明写入、仅此视频受影响且允许独立处理时，保留失败原因和断点，转向授权清单内下一个独立候选。单片任务不换片。不得用其他视频的成绩填补本片目标。

## 输入与交接

- 由调用者提供真实Task/run、公司/租户/line、冻结公司配置与原政策、处理范围/数量/截止及各Activity获授权工具和资源。Workflow负责组织与交接，不替Activity猜账号、扩大范围或自创工具权限。
- 每个Activity只读本次明确输入和自己的方法，不回读本目录作操作前提，不再加载旧业务Skill。后继Activity消费前驱真实持久回执；未知或失败不能用文字补pass。cleanup仍按原责任处理，不能把业务失败洗成完成。
- 正式有界采样的 `collection` 完成交件可进入本轮最终 `deliveries`。核本次采样达到冻结配额，以及同批评论、原件、真实 PG 独立读回和 `outputs.Comment`、`outputs.Video` 一致；视频仍留真实未穷尽状态，不进入 103 默认队列。只用确切 Task/run、原批次和明确范围向下游交接。
- 103普通队列不绑定某次102；正式采样必须明确来源并核交接，不得意外继承或自行补造SOURCE_RUN。资格、采集、评分、标记、配送分别报告；104发送仍需独立授权。

## 工作流之间的异步交接

101持久化视频，102消费已验证视频并采评论；103独立消费本公司合格的已提交评论，104独立消费配送已确认的合格订单。各Workflow内部按Activity顺序执行，Workflow之间通过持久队列解耦，不强制同一run或等整批上游完成。

普通103默认队列仍要求评论所属视频已核资格且状态为“评论已采”。部分写入只证明已逐条提交且读回的评论，视频按原进度和本轮租约收尾；此结果不会自动进入默认评分队列。

普通API活动可由调用者显式交接 `committed_partial_ids` 精确评论ID清单（1～50条，`source_run=null`）：仅接纳原生身份与视频配对证据完整verified、同102来源批次、账号绑定和102/103冻结公司/租户/line/版本/政策及评分规则一致的已提交评论。视频保留“待判定”或原102处理租约；unknown凭证不能评分，具体补证据和操作分别见collection、scoring、mark_leads各自方法。此模式不扩大默认队列。

正式102采样仍须明确指定其102 `source_run`，并核对该run合格的reconciliation、完整spans及qualification/collection精确交接；普通API显式交接不能替代这些正式凭证。未完成或失败来源不能靠改状态放行，任务显式限批时保留原来源范围。

“可独立消费”说明队列关系，不代表已有常驻消费者或自动唤醒；每次由已配置的调度或本次任务实际启动，启动方式与运行证据分别核实。同一手机的101/102/104仍遵守设备锁，103评分和标记不占手机。

## 实现与状态

每个 Activity 使用自己的 Skill。子 Agent 逐步选择要做的操作，按本轮可用的通用工具执行并核结果。原生客户端的实际权限以本单授权为准。

方法与分发版本、通用工具就绪、真实实机和持久读回分别验收。从本单冻结合同核资格、评论写入和正式采样的证据要求。

## 宿主恢复能力声明

恢复次数、授权范围和截止以本单为准。已确认成功的动作不重复执行。

<!-- agent-recovery-policy -->
```json
{"agent_recovery":{"max_additional_turns":1}}
```
