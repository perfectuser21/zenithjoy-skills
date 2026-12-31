---
name: douyin-leadgen-102
description: Workflow 102的活动组织与交接目录；实际执行由各Activity自己的Skill完成，不作为单Activity操作方法。
metadata:
  change_summary: "0.18.5 按原录音截止复核短片自然回绕后的完整新轮"
  version: 0.18.5
  validation: awaiting-real-run
  support_files:
    - services/phone-adb-controller/skills/douyin-leadgen-102/references/activity-methods.json

  document_role: workflow-index

---

# Workflow 102 · 视频处理与评论采集

`douyin_video_processing` 是 Workflow；下表各 Activity 的 Skill 才是具体操作方法。消费可验证101来源，原子领取、按原政策判资格，合格才采评论。

## 通用底座 1.0

主 Agent 在工作目录取一次本单参数摘要。按本单、本版和输入摘要复用。缺项、冲突或命令报错时按原合同定向补读，不补默认值。按片核对采样目标、剩余额度和认领时效。委派资格时让子 Agent 用冻结方法批核音轨，进度只报覆盖范围、异常位置和原件引用，正式交件保持完整。

```sh
jq -ce '.input.business | .scope as $s | $s.qualification_input.coverage as $c
| {comment_limit, target: $s.collection_scope.target, videos: ($s.video_ids | if type=="array" then length else null end), prefix_seconds: $c.prefix_seconds, max_asr_calls: $c.max_asr_calls}
| map_values(if type=="number" or type=="boolean" then . else null end)' ../frozen/workflow-run-input.json
```

摘要只用于分工。授权、租约、变化的现场与独立核验仍读原件。

从本单冻结输入读取 `comment_limit`，不设默认。显式采样的 `task_sample.target` 必须与它同源、同值，均为合同允许的正整数。按模式核必填项，缺失、越界、不同源或不相等均在首次派发前退回，不取较小值消解冲突，不触机、不认领、不计费。合同只给上限时不补造采样目标。核对通过后才按授权、分档和剩余额度取最小可采量。大视频分档不得提高小任务上限。已提交待核也占额度，写入未知先对账，不补采凑数。按原目标分报已提交、已核、未决和停止原因。未达标保留已核 ID 和断点，不能报采样完成。

<!-- shared-capabilities -->
```json
{"shared_capabilities":["android.ui-tree","records.dedup","douyin.comment-rows"]}
```

主 Agent 只读本单冻结的 Workflow Skill、活动索引、合同与运行输入。按活动 ID 使用本单绑定的 agent_type，逐项委派，每次指定 `fork_turns=none`。交接目标、冻结 Activity Skill 绝对路径、`workflow-run-input.json` 绝对路径、`run.deadline_ms`、`run.cleanup_deadline_ms` 及本步所需的前序真实交件引用。子 Agent 只读自己的方法、本单输入和前序交件，现场决定操作，不回读本目录或旧方法。

主、子 Agent 不调用自写业务脚本、业务代理或预置执行器。只在本单授权、冻结声明和宿主能力交集内复用版本化工具。历史复用清单不证明本轮可用。同一原件、参数及版本只解析一次，按需核字段、摘要与引用。

只传已授权的原生工具、只读能力、原件引用和必要摘要。主 Agent 独立核验权限与交件。业务读写只交获授权的子 Agent，不调用业务服务。凭据只交引用，仅限授权原生客户端进程内取值。不得输出连接串、密钥或原生异常。按冻结租户、公司、line 和目标核参数化读写范围、条件提交回执与同租户正本的独立读回。缺同租户访问、原子条件或读回能力时交 `blocked/tool_unavailable`。

预检核 `resources` 内的受管分配 `managed-device-assignment/v1`、`source_sha256`、本人账号和双锁。后续按需交接同一租约、`device_binding.adb_port`、`device_binding.adb_serial` 与实际原件。交资格时附同版政策、判重结果、录音及百炼授权和剩余预算依据。缺项从原分配补证，禁止猜测或替换资源。

## 合同、执行提案与独立验收

遵守冻结 Activity Contract 的 `budget` 与原绝对截止，取最早期限。换活动、恢复和补证均不重置。不得挪用收尾窗口新增业务。交件、异常或租约变化由子 Agent 主动通知。主 Agent 等交件事件，不轮询子线程，不按固定短周期唤醒，最迟在下次续期、业务截止与收尾余量要求的最早介入时间唤醒。

主 Agent 逐项确认唯一续期责任。Worker 已接管时只核读回，不并发续期。否则在原授权下，将本机锁续期交原预检子 Agent；锁失效、换主或归属未明即停用，不能重领。无法证明续期时保留断点交还。

持有视频时，在每次交接前和等待期间用数据库时间复核最新认领回执。领取或续期满 8 分钟前安排唤醒，若预计本步加核验和收尾将越过到期点则提前介入。转入采集时剩余不足 10 分钟，先续再交。若 Worker 已接管，按上文核验。否则让当前执行者停在安全断点并确认无在途写入，交原判重子 Agent 按同单续期规则核验。确认新期限后将新回执交给执行者及收尾步骤，从原断点继续，不重做已完成的转写、判定或提交。等待回复不能睡过介入点。续期未确认时先核实原动作，不能仅凭余量不足判失败。若确实无法续且剩余时间不足以安全完成，趁有效尽早按收尾规则归还，保留断点和阻碍证据。

恢复沿用原 Task、run 和动作身份。主 Agent 复核已完成成果、故障阶段、原件、实际副作用和剩余预算，优先让原子 Agent 补缺。原执行已停且合同允许才接替。控制、提交或写入结果未知只对账，不重发。录音中断先核原件与进程。转写只允许授权内单次提交，明确未提交才可在原预算内恢复。已提交保留原响应，只接续有据的后续步骤。收到 ASR_RESPONSE_HAVE_NO_WORDS 交资格活动核原件，不能据此认定无语音或重新提交。

从首个未完成处继续，未确认的动作不得重发。无法恢复时交硬性阻碍的证据。每次故障在本轮工作目录留脱敏记录，恢复成功也要记录。写明 Activity、现象、证据引用、尝试与结果、有效办法或剩余阻碍，以及应改进的 Workflow 或 Activity。主 Agent 在 `summary` 汇总，按既有 `evidence` 格式引用记录，避免暴露个人信息和凭据。不得修改本轮冻结的 Skill。

**主 Agent 核验与交接**

主 Agent 从本单冻结输入取参数。按冻结 VID 范围、采样模式与额度交已核评论。续跑先核原转写与判定，缺证不重复计费。派发前按索引逐项核对活动身份、路径、方法版本与实载摘要，缺失或不符停对应链。

仅并行无依赖的只读核对，按前序交件推进，设备动作和写入串行。普通步骤核字段和原件指针。

派发前按 `references/activity-methods.json` 的 `verification.instances` 与合同冻结业务顺序，在 `qualification` 后插入 `verify_stage`，在 `cleanup` 后插入 `verify_final`。阶段通过后只采 matched 项。全拒绝时按合同委派 collection 只读复核空集，未决不作拒绝。计费、写入、发送前仍由原活动逐次核对象、授权、额度与幂等状态。条件未命中不执行、不计成功。按实际结束分支核交件、未执行依据和副作用，不补造缺项。

受信宿主从本单授权目录绑定共享活动 004 `verification`，逐次比对实载 activity_id、version_id、skill_id、version、revision、合同 contract_sha256、入口 `workflow-verification/scripts/local.mjs#runActivity` 及文件 sha256。共享版本独立核对。未登记、不可用、版本不符或缺证即停受影响链，不得报成功，仍按原授权安全收尾。核验不授予实发权，不增加业务活动或 deliveries。

主 Agent 按实例的 scope、criteria 和 evidence 组织核验。`input_mapping` 中的 `$input` 指主 Agent 的核验上下文，不新增客户输入。受信宿主按映射将 order、delivery、readback、review 原件指针和只读取证函数交给 `runActivity`。涉及语义时由未参与执行者按 run-verify 复核同批原件，原件变化重验，无需复核时 review 传空串。

独立核验者按 `instance_key` 分存实际输入、实载版本、交件、独立读回和完整回执。每个实例从获准来源重新读回，核 Task/run、对象、版本、时效、预期字段与按序保留重复的副作用。读回不得早于所核动作，最终核验重新核对原单与实际交付，不跨实例复用读回或旧回执。仅 verdict=PASS 放行依赖，FAIL 查差异，UNKNOWN 只补证。非 PASS 停止依赖业务，不得报成功，仍按原授权安全收尾，不重放副作用。

可并查冻结视频与分享链、同租户认领记录及转写额度。串行核设备和当前视频，认领前确认去重与可领状态。录音、付费转写和写入前分别核同片身份、授权、余量和已有回执。按下文覆盖规则复核标题、文案、音频与资格依据。错片不采，转写未知只查原请求。资格终点查转写回执与视频判定，采集终点按 VID、批次和评论 ID 查归属及提交集合，收尾核认领和双锁账。

结构检查不能放行。缺证或结果未知只查原件，保留成果和断点，停受影响链，安全收尾。

每条退出路径把脱敏结果、未决项、核验与收尾证据引用作为 Run Report 随既有回执交宿主入 Brain，核同单读回，未确认只查原回执，不增字段。收到明确用户纠正，或去重后同类错误至少发生两次独立事件时，交主管按 003 workflow-improvement 复盘整单。对照原件查各步实际入口、版本、重复调用和未复用原因。隔离演练故障，费用另列。同负载、角色和费率下旧新盲评，修订后正常复跑至少两次，另验未见整单。每次成功成本按含失败和重试的主子总费用除以独立验收成功数。缺费用或零成功不报降本，质量不降且成本严格下降才提请人工审核推广。

## 活动组织

`preflight → dedup → qualification → collection → cleanup`

| Activity | 唯一操作Skill | 方法版本 |
|---|---|---|
| `preflight` | [douyin-leadgen-activity-102-preflight](../douyin-leadgen-activity-102-preflight/SKILL.md) | `0.14.2` |
| `dedup` | [douyin-leadgen-activity-102-dedup](../douyin-leadgen-activity-102-dedup/SKILL.md) | `0.11.1` |
| `qualification` | [douyin-leadgen-activity-102-qualification](../douyin-leadgen-activity-102-qualification/SKILL.md) | `0.12.9` |
| `collection` | [douyin-leadgen-activity-102-collection](../douyin-leadgen-activity-102-collection/SKILL.md) | `0.14.0` |
| `cleanup` | [douyin-leadgen-activity-102-cleanup](../douyin-leadgen-activity-102-cleanup/SKILL.md) | `0.13.3` |

机器引用真身为[Activity方法清单](references/activity-methods.json)，版本必须与上述方法文件一致。101/102共用同一份preflight与cleanup，不复制。

主 Agent 复核同片评论总量、来源与判重分流依据。零评论不得进入资格判定。来源缺失或冲突先交判重补证，未核清不新领，已有本人认领的交收尾。

派发判重时原样传本单冻结的原生 HTTPS HEAD 权限、域名、跳数和已验 101 来源引用。共享脚本清单不授予或撤销原生权限。只凭旧链接不得认领。

本版受管 scope.video_ids 只接单 VID，空或多项在派发前退回。仅对独立授权且合同支持多 VID 的批次，核实历史排除与本轮认领判定互斥、并集等于冻结全集。任何遗漏、争用、重复或未决均停交。A 有证历史排除、B 本轮明确 rejected 时，核实未采集后交 Comment=[]，Video 只列 B 的真实拒绝记录，evidence.run 在 scope、qualification、readback 外用 exclusions 单列 A 的原件。不采集、不写入、不送 103。存在 matched 时仅采已验收的合格项。

历史全部排除与本轮拒绝分开。冻结 VID 非空且全部已独立证实历史终态或同片自有作者，无有效或争议认领时，dedup、qualification、collection 各自只读核实排除依据和实际无适用对象，按 done 交接。逐项核 Video=[] 和 Run.metrics 的 excluded_count 等于冻结数量、eligible_count=0，collection 还须交 Comment=[]。每项核 evidence.run 的 scope、exclusions、readback 真实原件。不造 rejected，不新领、不录音、不采集、不写入、不送 103。空范围、缺证或争用一律待核。

资格验收逐 VID 核原生 1.5 倍速纯音频、从片头连续覆盖的证据（不足 180 秒完整一轮，长片默认严格前 180 秒。仅冻结输入整数 `prefix_seconds=180` 且 `padding_policy` 含连续原文“长片原生连续覆盖下限175秒、上限180秒”时，按资格方法核实 175 至 180 秒，优先约 177 秒）、单轮边界、百炼转写原文、同版政策与持久判定。缓存按原政策核原判断证据，不重复评分。只有持久行和本轮资格原回执均证实 matched 才交采集。缺本轮交件的历史结果只保留来源，不改原判断。逐 VID 独立读回持久判定，全部真实 rejected 仍委派 collection 只读复核，unknown、空批或缺证不得按全拒绝处理。核实未采集，验收空 Comment 和覆盖整批的 Video（逐条 video_id、judgment_status=rejected），不送 103，随后收尾。混合批只交已处理的合格视频，拒绝项另附证据。存在 matched 时，`outputs.Video` 每项必交非空 `video_id` 和 `judgment_status=matched`。每条评论只能绑定当批 `outputs.Video` 中已核实 matched 的 VID。

单个视频未决先在原预算内换方法补证。确认没有在途设备动作和不明写入、仅此视频受影响且允许独立处理时，保留失败原因和断点，转向授权清单内下一个独立候选。单片任务不换片。不得用其他视频的成绩填补本片目标。

内嵌 Python 只从实载方法按唯一块名提取，核对冻结版本与摘要，同轮复用，不重写。临时改稿只供隔离回归，不替代冻结入口或独立核验。

主 Agent 在采集前和每次续采前核对目标差额及复核和收尾余量，按活动与运行最早业务截止、收尾截止、租约和本轮耗时证据安排提前介入。只有采集交回正余量且仍获授权才可继续。缺证先复核，余量不足立即停止新增，优先交回已核集合与未决断点，按时转收尾。正式采样按真实已核数量验收，未达目标不报足额，不以收尾成功替代上游终态。

同片同批不得扩大配额。采集 Activity 只传差量、累计数及逐条原件引用。只计已读回且通过验收的评论，未决不占成果名额，尝试和耗时照计。单人缺证、余量为正且没有在途动作或不明写入时，让原采集子 Agent 继续核下一位。指定评论或指定人不替换，不扩大配额。未达标保留已核 ID、批次及断点。

收尾只归还本单实际取得的资源。分列前序异常、已核成果和收尾结果。未决不得报成功，局部成果不能代表整批完成。

## 输入与交接

- 由调用者提供真实Task/run、公司/租户/line、冻结公司配置与原政策、处理范围/数量/截止及各Activity获授权工具和资源。Workflow负责组织与交接，不替Activity猜账号、扩大范围或自创工具权限。
- 正式有界采样的 `collection` 完成交件可进入本轮最终 `deliveries`。核本次采样达到冻结配额，以及同批评论、原件、真实 PG 独立读回和 `outputs.Comment`、`outputs.Video` 一致；视频仍留真实未穷尽状态，不进入 103 默认队列。只用确切 Task/run、原批次和明确范围向下游交接。
- 103普通队列不绑定某次102；正式采样必须明确来源并核交接，不得意外继承或自行补造SOURCE_RUN。资格、采集、评分、标记、配送分别报告；104 模拟不授权发送，实际发送须另核授权。

## 工作流之间的异步交接

101持久化视频，102消费已验证视频并采评论；103独立消费本公司合格的已提交评论，104 按冻结路由核合格 PG 订单，仅飞书路径另核配送确认，Notion 路径不以投影代替授权。各Workflow内部按Activity顺序执行，Workflow之间通过持久队列解耦，不强制同一run或等整批上游完成。

普通103默认队列仍要求评论所属视频已核资格且状态为“评论已采”。部分写入只证明已逐条提交且读回的评论，视频按原进度和本轮租约收尾；此结果不会自动进入默认评分队列。

主 Agent 逐条核实提交回执、PG 独立读回和身份原件。只有三者正文逐字一致、身份与视频配对可核、同一 102 批次且账号绑定及 102/103 冻结公司、租户、line、版本、政策与评分规则一致的 ID 才进入已核子集。未决单列，实际提交数与已核数分报。4 写 3 核 1 待核时保留已核 3 条和未决断点，不把待核项交 103，不把 partial 报成完成。

- 正式采样必须指定 102 的 `source_run`，核成功终态、合格的 reconciliation、完整spans 及 qualification/collection 精确交接。保留已核成果。未完成或失败来源不能靠改状态放行，也不得切换普通 API 绕过正式凭证。
- 普通 API 显式 `committed_partial_ids` 限调用方指定的 1～50 条精确评论 ID，`source_run=null`，逐条交原批次映射。受管 `business.scope.input_mode=committed_partial_ids` 仅限冻结的单个精确 ID 和对应 `sources`，不得套用批量上限或换人。两者不要求整个 102 完成，不扩大默认队列或修改视频状态与租约。
- 交接不授予评分。保留采集原值，`observed` 仅表示原件留存。103 仍须逐条独立核验上游、身份和入库。合同要求持久化 verified 时不可用临时回执代替，未知凭证不得评分。

“可独立消费”说明队列关系，不代表已有常驻消费者或自动唤醒；每次由已配置的调度或本次任务实际启动，启动方式与运行证据分别核实。同一手机的101/102/104仍遵守设备锁，103评分和标记不占手机。

## 实现与状态

读回本次视频逐项判定、合格视频的评论结果和实际入库记录；部分采集须标明范围和仍欠的证据。业务结果由主 Agent 在全部必要 Activity 和收尾完成后提交。在当前可写工作目录创建 `workflow-result.json`，字段为原输入文件中的 `task_id`、`run_id`，以及 `status`、`summary`、`evidence`、`deliveries`。状态取 `completed`、`failed` 或 `needs_review`。已完成须有读回的业务产物引用，写入 `evidence` 里的 `{"ref":"原业务记录引用"}` 对象。取不到证据时按实际状态提交；Activity 返回文字和进程退出都不能当业务产物。

每个已完成且有非空输出的 Activity 在 `deliveries` 中交一项。`deliveries[].activity_key` 逐字取冻结合同 `activities[].key` 的短名，不带工作流前缀，不得用 `activity_ref`。`outputs` 为该 Activity Skill 实际交回、主 Agent 已核实的对象。收尾合同允许的空对象仅留在活动原件，独立核实后引用归还或未决证据，禁止填造。按受信宿主的冻结范围逐项独立复核，禁止自行删减。活动 evidence 按对象和字段嵌套非空原件引用，终态只留 evidence[].ref。缺证或与宿主全量要求冲突时交 needs_review。交齐冻结合同的全部活动，且业务和收尾验收通过，才写 `completed`。空 `outputs` 不进入 `deliveries`，缺项不得报成功。失败或待核时只保留已核实的非空交件，每项仅含 `activity_key` 和 `outputs`，活动证据另存并引用。没有可交项则交 `deliveries: []`。在 `summary` 写明缺项。预检和收尾分别填 `preflight`、`cleanup`。提交前核 `summary` 为 1–2000 字，`evidence` 最多 24 条，每项仅含非空 `ref`，每个引用最多 500 字。

**成功回执组装。** 五项独立验收通过且 004 的阶段、最终核验均为 PASS 后，主 Agent 在本轮工作目录调用一次冻结的 `workflow-receipt`。标准输入为上述终态字段，将 `deliveries` 换成 `files`，五个活动短名各映射一个 `evidence/` 下的本单已核交件 JSON 相对路径。脚本从 `../frozen/workflow-run-input.json` 核 Task、run 和 VID 范围，按活动核交件和批次。收尾只采纳已独验的成功状态（`success`、`completed`、`done` 或 `cleanup_completed`）。每条评论的身份原件在顶层或 `scope` 内须同时对应本单、运行和视频。历史排除和全拒绝沿用各自的只读交件。

成功时将标准输出原样保存为 `workflow-result.json`。每项只交 `activity_key` 和 `outputs`，完整 `evidence` 留在活动原件，顶层引用沿用已核清单。组装不代替验收。组装失败只核对本单原件和映射，不改写状态、不重做采集。缺证、收尾空对象或业务未完成时按上文交失败或待核回执。

```python workflow-receipt
import json
import sys
from pathlib import Path

keys = ("preflight", "dedup", "qualification", "collection", "cleanup")

def require(ok):
    if not ok:
        raise ValueError

def nonblank(value):
    return isinstance(value, str) and value.strip()

def by_id(rows, field="video_id"):
    require(isinstance(rows, list))
    indexed = {row[field]: row for row in rows}
    require(len(indexed) == len(rows) and all(map(nonblank, indexed)))
    return indexed

def check_deliveries(records, frozen):
    run = frozen["run_id"]
    tag = frozen["input"].get("run_tag", run)
    ids = frozen["input"]["business"]["scope"]["video_ids"]
    require(isinstance(ids, list) and ids and all(map(nonblank, ids)) and len(set(ids)) == len(ids))
    pre, dedup, qualification, collection, cleanup = (records[k]["outputs"] for k in keys)
    require(set(pre) == {"Device", "Account", "Run"} and set(cleanup) == {"Device", "Run"})
    require(all(isinstance(obj, dict) and obj for obj in (*pre.values(), *cleanup.values())))
    require(pre["Run"]["run_tag"] == tag and cleanup["Run"].get("run_tag", tag) == tag)
    require(cleanup["Run"]["status"] in ("success", "completed", "done", "cleanup_completed"))

    claimed, judged, collected = (by_id(out["Video"]) for out in (dedup, qualification, collection))
    comments = by_id(collection["Comment"], "id")
    require(claimed.keys() == judged.keys() <= set(ids))
    require(records["dedup"] != records["qualification"])
    if not claimed:
        require(not collected and not comments)
        for key in ("dedup", "qualification", "collection"):
            out = records[key]["outputs"]
            require(set(out) <= {"Video", "Comment", "Run"} and out.get("Comment", []) == [])
            require(out["Run"] == {"metrics": {"excluded_count": len(ids), "eligible_count": 0}})
            require({"scope", "exclusions", "readback"} <= records[key]["evidence"]["run"].keys())
        return
    require(set(dedup) == set(qualification) == {"Video"} and set(collection) == {"Video", "Comment"})
    for row in claimed.values():
        require({"author", "comment_count", "keyword"} <= row.keys())
    for row in judged.values():
        require(row["judgment_status"] in ("matched", "rejected") and {"judgment_reason", "transcript"} <= row.keys())
    for row in (*claimed.values(), *judged.values(), *collected.values()):
        if "harvest_batch" in row:
            require(row["harvest_batch"] == run)
    matched = {vid for vid, row in judged.items() if row["judgment_status"] == "matched"}
    require(collected.keys() == (matched or judged.keys()))
    for vid, row in collected.items():
        require(row["judgment_status"] == judged[vid]["judgment_status"])
    if not matched:
        require(all(set(row) == {"video_id", "judgment_status"} for row in collected.values()))
        require({"scope", "qualification", "readback"} <= records["collection"]["evidence"]["run"].keys())
    for row in comments.values():
        require(row["video_id"] in matched and row["harvest_batch"] == run)
        identity = row["recipient_evidence"]
        require(isinstance(identity, dict) and identity)
        binding = dict(video_id=row["video_id"], task_id=frozen["task_id"], run=run, run_id=run)
        sources = (identity, identity.get("scope", {}))
        for source in sources:
            require(all(source[k] == binding[k] for k in source.keys() & binding.keys()))
        require(any({"task_id", "video_id"} <= s.keys() and ("run_id" in s or "run" in s) for s in sources))

try:
    result = json.load(sys.stdin)
    files = result.pop("files")
    require(set(result) == {"task_id", "run_id", "status", "summary", "evidence"})
    require(result["status"] == "completed" and isinstance(files, dict) and set(files) == set(keys))
    require(all(nonblank(result[k]) for k in ("task_id", "run_id", "summary")) and len(result["summary"]) <= 2000)
    frozen = json.loads(Path("../frozen/workflow-run-input.json").read_text(encoding="utf-8"))
    require(all(result[k] == frozen[k] for k in ("task_id", "run_id")))
    refs = result["evidence"]
    require(isinstance(refs, list) and 1 <= len(refs) <= 24)
    for item in refs:
        require(isinstance(item, dict) and set(item) == {"ref"} and nonblank(item["ref"]) and len(item["ref"]) <= 500)
    root = Path.cwd() / "evidence"
    seen = set()
    records = {}
    for key in keys:
        path = Path(files[key])
        require(not path.is_absolute() and path.parts[0] == "evidence" and ".." not in path.parts)
        path = path.resolve(strict=True)
        require(root in path.parents and path.is_file() and path not in seen)
        seen.add(path)
        data = json.loads(path.read_text(encoding="utf-8"))
        require(set(data) == {"outputs", "evidence"} and all(isinstance(v, dict) and v for v in data.values()))
        for group in data["evidence"].values():
            require(isinstance(group, dict) and group and all(map(nonblank, group.values())))
        records[key] = data
    check_deliveries(records, frozen)
    result["deliveries"] = [{"activity_key": key, "outputs": records[key]["outputs"]} for key in keys]
    print(json.dumps(result, ensure_ascii=False, allow_nan=False))
except (OSError, ValueError, KeyError, TypeError, IndexError, AttributeError, RuntimeError):
    sys.exit("终态摘要或活动交件不完整，请核对本单原件")
```

## 宿主恢复能力声明

恢复次数、授权范围和截止以本单为准。已确认成功的动作不重复执行。

<!-- agent-recovery-policy -->
```json
{"agent_recovery":{"max_additional_turns":1}}
```
