---
name: douyin-leadgen-101
description: Workflow 101的活动组织与交接目录；实际执行由各Activity自己的Skill完成，不作为单Activity操作方法。
metadata:
  change_summary: "0.15.25 复核无三角时同片暂停状态，收尾按实际解释器核非空时间原件"
  version: 0.15.25
  validation: awaiting-real-run
  support_files:
    - services/phone-adb-controller/skills/douyin-leadgen-101/references/activity-methods.json

  document_role: workflow-index

---

# Workflow 101 · 视频发现

`douyin_video_discovery` 是 Workflow；下表各 Activity 的 Skill 才是具体操作方法。按公司关键词与真实筛选发现视频；输入数量是上限，不能保证搜到。

## 通用底座 1.0

主 Agent 在委派活动前告知执行者，已授权的现场脚本在 `native-action` 认领前，先在同目录用同一解释器实跑无副作用探针。Node 的 CommonJS 用 `.cjs`（`process.stdout.write(JSON.stringify([process.execPath,require.main.filename]))`），ESM 用 `.mjs`（`process.stdout.write(JSON.stringify([process.execPath,(await import("node:url")).fileURLToPath(import.meta.url)]))`）。语法检查不能替代实跑。已认领且结果未决只查原回执，不换键、不重放。

委派采集时明确传递第 4 步启动预检，创建写入文件前先定模块格式。主 Agent 核实探针退出码为零、实际解释器及探针文件绝对路径与本次计划一致，目录和扩展名均须与写入文件相同。失败或缺证不认领，原线程可在本地修正后重验。核准后仅原采集线程按原授权执行。

主 Agent 在工作目录取一次本单参数摘要。按本单、本版和输入摘要复用。缺项、冲突或命令报错时按原合同定向补读，不补默认值。按原词和筛选项交采集。采集子 Agent 复用本版观察脚本，逐屏更新新槽位、去重结果、剩余量和证据引用，按原合同交件。

委派采集时明确，预检后在当前页（含我页）先批查「搜索」，树图确认唯一可用的全局入口就直达搜索页，核空框与焦点，不绕行首页。已在首页的搜索入口、同词综合单列与筛选入口、补池筛选面板、结果和详情导航取树明确报空闲错误时，由原采集 Agent 在原授权内按采集方法复核两张新原图。原图不能替代聚焦框、详情指标或取链必需的 XML。

补池到达屏数上限后不再翻屏，同屏复核及同槽详情往返不加屏数。合规单列卡的评论气泡为正数时，按采集方法双帧核对唯一视频主体与安全区。获准打开才点一次，读回已离开列表且仍是原作，核同次详情指标 XML。仍在列表不重试。

同片详情连续取树未空闲时，先核本单播放控制权限。没有独立暂停按钮时，原采集线程按采集方法双帧核实同一原生全屏播放面、进度前移和安全内区，才可单击一次。无播放三角时，主 Agent 亲看动作前后原图、回执和最近两次独立取得的新树，核完整同片详情、进度停止和唯一可播放状态，确认暂停后才继续。歧义或冲突只读，不再点。仍缺同片指标 XML 不入库。分享面板或复制返回复核不适用。

取树未空闲不直接报 `tool_unavailable`。遇疑在采集报失败和启动收尾前，主 Agent 按原线程提供的路径打开原图，核可用树、动作回执、页签、选中项、首屏及末卡锚点。证据冲突或动作未决只读核对，不重放、不报空结果。可恢复且授权、双锁和预算仍有效时由原线程接续，排除首卡仍按同词同筛选续查，沿用已耗屏数、尝试及原截止。收尾开始后不再采集，不重领、不重派。

```sh
jq -ce '.input.business | {max_attempts, max_screens: .search_filters.pool.max_screens, target_new: .search_filters.pool.target_new}
| map_values(if type=="number" or type=="boolean" then . else null end)' ../frozen/workflow-run-input.json
```

摘要只用于分工。授权、租约、变化的现场与独立核验仍读原件。委派后等交件事件或异常通知，最迟在下次续期或收尾前介入，不按固定周期轮询。

单个关键词补池从本单 `business.search_filters.pool` 读取 `target_new` 和 `max_screens`，另核冻结的 `max_attempts`。`target_new` 只限去重新增，`max_attempts` 限新检查槽位，`max_screens` 限屏数。三项不设默认，须为合同范围内的正整数，新增上限不得超过尝试上限。缺失或冲突在派发前退回。按新槽位扣尝试，重叠槽位不重扣。按公司、业务线和 VID 去重，只计本轮提交且独立读回的有效新增。分别交上限、实际尝试、屏数、`actual_new` 和停止原因。

<!-- shared-capabilities -->
```json
{"shared_capabilities":["android.ui-tree","records.dedup"]}
```

只传已授权的原生工具、只读能力、原件引用及必要摘要，不传密钥。交件后按原件和同租户正本独立核验。

模型流中断时先核最后设备回执、已提交 VID、待查写入与首个未核实槽位。原执行在途时不重开同一视频。区分尝试、重复和实际新增。

主 Agent 读本单冻结的 Workflow Skill、活动索引、合同与运行输入，按索引逐项委派。可只读核对本轮交件或断点所引的最少必要原图、树、动作账与回执，采集操作仍由原采集线程执行。子 Agent 只读自己的 Activity Skill、本单输入及前序真实交件，按现场证据执行。主、子 Agent 不调用自写业务脚本、业务代理或预置执行器。只在本单授权、冻结声明和宿主能力交集内复用版本化工具。历史复用清单不证明本轮可用。

**领设备前核对取链授权**

主 Agent 在委派 `preflight` 前、申请中央租约或本地锁前，先只读核本轮冻结输入、独立受管来源和宿主能力。参数、标题、任务描述、设备可用或工具存在都不能授权。不得先开分享页试探。

- 保留旧合同已独立获准的路径。直接读取须有同一作品原生分享原件可直接提供规范链接和 VID 的依据，不推定打开分享面板就能读到。直接读不要求复制授权，不得顺带复制或联网。无 `business.link_check` 时不补默认权限，旧合同的复制路径仍须有本单独立授权和完整能力。
- 新增的可选 `business.link_check` 只限单个关键词补池，正整数 `target_new=1`、`max_attempts≤20`、`max_screens≤3`。逐项核 `native_copy=true`、`native_paste=true`、`method=HEAD`、`entry_hosts=["v.douyin.com"]`、`redirect_hosts=["v.douyin.com","www.douyin.com","www.iesdouyin.com"]`、`max_hops=2`，`decision_ref` 为完整 UUID。字段仅限定范围，缺项、越界或冲突不得回落旧规则放行。
- 悦升仅从系统登记的执行用户主目录下按 UUID 只读定位 `运营监察/悦升获客/101取链授权/<decision_ref>.json`。禁止枚举目录或决策列表，不接受任务提供的路径或附件，不得自行补写。按受管配置逐级核属主、权限与真实路径，拒绝软链、可替换路径、非普通文件、非授权方可写或他人可读的原件，只读打开后核同一文件。
- 核实原件独立签发、来源可信、决策引用一致，并核对本 Task/run 或受信原派单可验证的单次派发绑定。对照本单租户、公司、业务线、设备账号、关键词、配额和全部取链范围，核签发时间、有效期及未撤销状态。错单、复用、失效或不可核实均拒绝。不得用任务自述补齐原件。其他公司不得套用悦升授权。

复制前优先核已获准直接读的规范链接。否则须分别获准且能执行本机复制、原生粘贴及可能遇到短链时的原生 HTTPS HEAD，缺项不复制。新范围须核全三项。无独立依据或无可行路径时不委派预检、不申请锁、不触机，交 `needs_review` 和脱敏缺项，不得报空结果。已持锁只按原授权收尾核双锁，不虚报未领资源的归还。

核实后将获准路径、授权原件引用、绑定、范围、有效期和宿主能力依据交给 `preflight`，领锁前复核。将同一依据随预检交件传给 `collect_videos`，恢复、换手或依据变化时重新只读核实。不得传凭据或新增交件字段。

**取链与采集交接**

委派时说明，独立详情分享图标仅因整页非交互外层禁用而无批查中心时，主 Agent 先查两份新 XML、原图及回执，核同片、唯一可用图标、局部启用和取链授权。仍持双锁、未超预算且无未决动作，才由原采集线程按采集方法开面板一次，核实落点。首页、局部禁用、遮挡、证据不全或冲突不操作。此规则不适用于面板内复制、退出或粘贴。

取链交接时核同片、原槽位和路径。自复制须核面板重排后两次独立稳定观察、最新唯一自复制目标、单次动作与复制成功原件、空框粘贴前后及链接读回。退出核系统返回后的原页面。发现误选、草稿或状态不明即停采，不派新动作纠正，交原授权收尾核双锁。动作账与送达分开记录，缺独立依据保留送达未知，交 `needs_review`，不得据面板消失或无发送动作判定未送达。

若复制成功面板留到收尾，向 `cleanup` 交本次复制原件、动作账和以下限制。只在本人双锁、归位授权与动作终态均已核实、尚未返回时，重新连续两次独立取当前树与原图。两帧均须同片、面板稳定无遮挡，完整显示「链接已复制成功，去粘贴分享：」，仅微信、微信朋友圈、微博三个未选通道，唯一勾选只属于下方「可以通过分享的链接找到我」。确属视频背景的「助力成功」不证明动作结果。任何联系人、其它勾选、草稿、发送控件、其它弹层、树图冲突或归属不明都停止并保留保护。

本次面板退出采集和收尾合计只准系统返回一次。不点面板、不改选项、不重放。主 Agent 交接动作账、返回回执、同片原槽位对照原件和复核结果。已返回只核现场，收尾不得恢复采集或粘贴。

返回后立即核新树和原图。仅返回回执成功、其间无其他动作、取树明确报空闲错误（`image_only`）时，按采集第 4 步核两张连续独立原图。须同槽作者、发布文案与可辨计数相符，面板消失且无联系人、发送、草稿、键盘或遮挡。缺证、动作未知或与新树冲突只读留证。此结论只证明返回，不替代退出前树图核验、粘贴前空框核验或独立送达记录。

由启动指令交来的 `workflow-run-input.json` 读取原 Task、run、业务入参和截止。主 Agent 按下表为每个 Activity 启动子 Agent，明确 `fork_turns=none`，传该 Activity 的 Skill 绝对路径、冻结输入文件路径、两条绝对截止、上一步回执和实际需要的其他前序真实交件。主 Agent 核实际返回和原件再启动下一项。

手机步骤按 `resources` 中的 `managed-device-assignment/v1` 交接同一设备、账号、中央租约和本地锁。按最早到期时间核唯一续期责任。Worker 已接管只核读回，否则在原授权内交原预检续本机锁并核新回执。归属或续期未明即停用。只有收尾可归还本人本轮资源。

实测要求落库时至少核实一条持久记录，空结果按冻结合同验收。业务结果由主 Agent 在全部必要 Activity 和收尾完成后提交。在当前可写工作目录创建 `workflow-result.json`，字段为原输入文件中的 `task_id`、`run_id`，以及 `status`、`summary`、`evidence`、`deliveries`。状态取 `completed`、`failed` 或 `needs_review`。已完成须有读回的业务产物引用，写入 `evidence` 里的 `{"ref":"原业务记录引用"}` 对象。取不到证据时按实际状态提交；Activity 返回文字和进程退出都不能当业务产物。

由获授权的子 Agent 执行业务写入。凭据仅限获授权的原生客户端进程内使用，不暴露连接串、密钥或原生异常。不调用业务服务。核验参数化读写范围绑定租户、公司、业务线及目标，要求提交回执与独立读回。

每个已完成且有非空输出的 Activity 在 `deliveries` 中交一项。`deliveries[].activity_key` 逐字取冻结合同 `activities[].key` 的短名，不带工作流前缀，不得用 `activity_ref`。`outputs` 为该 Activity Skill 实际交回、主 Agent 已核实的对象。空 `outputs` 不进入 `deliveries`，即使活动合同允许。若 `cleanup` 只交空对象，将真实归还凭据另存并用 `evidence` 引用，保留已核实的非空预检等交件，不补造字段、不重放收尾。只有交件覆盖本次合同的全部 Activity，且业务和收尾验收通过，才写 `completed`。失败或待核时只保留已核实的交件，在 `summary` 写明缺项；没有已核实的交件时写空数组。提交前核 `summary` 为 1–2000 字，`evidence` 最多 24 条，每项仅含非空 `ref`，每个引用最多 500 字。

已确认失败用 `failed`，授权、交件或归还未决用 `needs_review`。以下仅示意没有可交活动输出时的回执，标识和引用须换成本轮真实值。

```jsonl
{"task_id":"T","run_id":"R","status":"needs_review","summary":"取链授权未核实，已停采，收尾核对结果见证据。","evidence":[{"ref":"cleanup.json"}],"deliveries":[]}
```

供下游 Workflow 使用的共享交件来自 `collect_videos`，按其 Activity Skill 交 `Video`。保留后续比对所需的真实业务字段、记录 ID 和证据摘要。下游仍从本公司业务库读回相同记录并核原运行，缺失或不一致时保持受阻。不要把截图原件、大段原始页面或凭据放入交件。

## 合同、执行提案与独立验收

以冻结 Activity Contract 的 budget、`run.deadline_ms` 和 `run.cleanup_deadline_ms` 为限。交接、补证与恢复不重置预算，收尾窗口不新增业务。核实硬性阻碍和可行替代后，仅停止受影响项。

按活动 ID 使用本单绑定的 agent_type。恢复先核原线程、最后回执、实际副作用及剩余预算。优先续接原子线程，原执行已停且合同允许才可接替，沿用原 Task、run、角色和动作身份。已成功只补缺证，结果未知只对账，不重发。确认未执行才在原授权内换可验证的方法继续。

搜索页状态丢失时，先核已入库的视频与未处理的候选。回到同一关键词和筛选条件，从未核实的卡片继续，不重复入库。

从首个未完成处继续，未确认的动作不得重发。无法恢复时交硬性阻碍的证据。每次故障在本轮工作目录留脱敏记录，恢复成功也要记录。写明 Activity、现象、证据引用、尝试与结果、有效办法或剩余阻碍，以及应改进的 Workflow 或 Activity。主 Agent 在 `summary` 汇总，按既有 `evidence` 格式引用记录，避免暴露个人信息和凭据。不得修改本轮冻结的 Skill。

**主 Agent 核验与交接**

主 Agent 从本单冻结输入取参数。按冻结词序、筛选与三项上限分批补池，交已核新增 VID、断点与缺口。派发前按索引逐项核对活动身份、路径、方法版本与实载摘要，缺失或不符停对应链。

主 Agent 从本任务受管回执的 `.result.foundation_runner.release.payload.activities[].payload.contract` 按 `.key` 唯一匹配活动，核对本轮身份与冻结版本。派发时交代 `delivery.schema` 要求，接收时按该定义逐份核对原件。不按数组位置、任务标签或线上最新版推断。

采集的 `evidence.run` 须含 `filters_receipt`、`selected_page`、`results_page`，再配一对 `video_page_screenshot` 和 `cards_screenshot` 或 `video_page_xml` 和 `cards_xml`。按 VID 核其余合同证据。身份、动作、统计、首屏和逐屏去重等额外原件另存旁证，不扩展封闭字段。

委派收尾时明确，`native-action` 用 `/bin/bash` 执行 `.sh`。认领前在同目录用 `/bin/bash cleanup-probe.sh <私有新路径>` 实跑下列独立探针，退出码为零且读回非空的 `ok` 才继续。用 `printf`，不用 zsh 的 `print`。

```sh
# cleanup-probe.sh
set -eCu
printf '%s\n' ok > "$1"
IFS= read -r value < "$1"
[[ "$value" = ok ]]
printf '%s\n' "$value"
```

原收尾线程按次分存开始时刻、原生命令回执、终态时间及二次复核原件。动作前须用 `printf` 排他写入真实开始时刻，读回非空且一致才执行。采集或复制证据时拒绝同名覆盖。缺失只查本轮原始记录，不以 `stat` 代替，不补造时间、不重放动作。缺时间原件不得报完整验收。

委派收尾前明确，持本人双锁按合同强停应用后，若放锁前独立读回前台已是本机解析出的默认 HOME，交强停终态回执、桌面解析和前台原件证明直接归位。未发 HOME 不补按、不造按键回执。确需且获准另发 HOME 时，单独交该动作终态回执和放锁前的新前台读回。仍须核进程、音轨及双锁，未决保留保护。

已取得收尾现场结果时，按本轮归位、双锁释放原回执及独立读回交 `outputs.Device.lock_holder` 和 `outputs.Run.status`。后者只表示收尾状态，不代表达成业务目标。缺项交原线程凭本轮原件核实补交，不重放动作、不补造。确无可交对象时按空交件规则保留缺口。

三份交件均符合合同且 `outputs` 非空，主 Agent 按 `scope` 顺序读回预检、采集、收尾原件，核实后才发 `PHASE_FACTS` 并委派独验。缺证或未决不报 PASS。

仅并行无依赖的只读核对，按前序交件推进，设备动作和写入串行。普通步骤核字段和原件指针。

派发前按 `references/activity-methods.json` 的 `verification.instances` 与合同冻结业务顺序，在 `cleanup` 后插入 `verify_final`。无命中时按冻结合同核实空态与零写入，未决不算新增。计费、写入、发送前仍由原活动逐次核对象、授权、额度与幂等状态。条件未命中不执行、不计成功。按实际结束分支核交件、未执行依据和副作用，不补造缺项。

受信宿主从本单授权目录绑定共享活动 004 `verification`，逐次比对实载 activity_id、version_id、skill_id、version、revision、合同 contract_sha256、入口 `workflow-verification/scripts/local.mjs#runActivity` 及文件 sha256。共享版本独立核对。未登记、不可用、版本不符或缺证即停受影响链，不得报成功，仍按原授权安全收尾。核验不授予实发权，不增加业务活动或 deliveries。

主 Agent 按实例的 scope、criteria 和 evidence 组织核验。`input_mapping` 中的 `$input` 指主 Agent 的核验上下文，不新增客户输入。受信宿主按映射将 order、delivery、readback、review 原件指针和只读取证函数交给 `runActivity`。涉及语义时由未参与执行者按 run-verify 复核同批原件，原件变化重验，无需复核时 review 传空串。

主 Agent 须告知独验子线程 `verify_final_readback`，`evidence/verify-final-readback.json` 的 `checks` 是按 `scope` 顺序排列的字符串数组，各项取对应交件原始字节的 SHA-256，不嵌文件名或对象。`query_sha256` 取该线程本轮独立上游只读查询输出去除首尾空白后的 SHA-256。摘要均为 64 位小写十六进制，无前缀。`assessment` 用非空字符串说明核验依据和结论。提交前读回核对本轮身份、类型、顺序和实算摘要。

仅演示读回格式，禁止提交。摘要样本为 `{"outputs":{"sample":"K"}}`（K 逐项替换为 scope 中的短名，UTF-8 无换行），查询样本输出为 `1`。

```json
{"task_id":"T","run_id":"R","phase":"verify_final","verdict":"PASS","checks":["2a16d928685b27d75b713888ff5bdd53596446ec7f6dca13a56cffc27dc4cd8e","27ea083b66e6d8cb732d19d2567ff8be0c909d50549acf5d0769aa30394237ad","1e3c40888730d2905a676e43e847dbba950e4e4769897de1326ebfe1223ab14d"],"query_sha256":"6b86b273ff34fce19d6b804eff5a3f5747ada4eaa22f1d49c01e52ddb7875b4b","assessment":"样例一致"}
```

独立核验者按 `instance_key` 分存实际输入、实载版本、交件、独立读回和完整回执。每个实例从获准来源重新读回，核 Task/run、对象、版本、时效、预期字段与按序保留重复的副作用。读回不得早于所核动作，最终核验重新核对原单与实际交付，不跨实例复用读回或旧回执。仅 verdict=PASS 放行依赖，FAIL 查差异，UNKNOWN 只补证。非 PASS 停止依赖业务，不得报成功，仍按原授权安全收尾，不重放副作用。

向下游交同一 VID 的规范链接、实际分享原件及解析回执引用，不继承网络授权。

可并查冻结的设备账号绑定与关键词、筛选和配额。领锁后串行操作。写入或刷新前核同一 VID 的原卡、发布时间、筛选意图、正评论数和去重结果。采集终点按公司、业务线和 VID 查视频正本与同片指标，分开核实新增、重复、排除、未决和真实空态。收尾核双锁账。

本版 `collect_videos` 的 `outputs.Run` 仅含 `status`、`stop_reason`、`all_results_scanned`。前两项须为有原件依据的非空字符串，末项为布尔值。达到配额不证明搜尽。缺字段或混入统计即退回原采集者按原件重交，缺事实保留待核。关键词、配额和实际计数另存脱敏证据，在 summary 汇总并用 evidence 引用，不重采。

结构检查不能放行。缺证或结果未知只查原件，保留成果和断点，停受影响链，安全收尾。

每条退出路径把脱敏结果、未决项、核验与收尾证据引用作为 Run Report 随既有回执交宿主入 Brain，核同单读回，未确认只查原回执，不增字段。收到明确用户纠正，或去重后同类错误至少发生两次独立事件时，交主管按 003 workflow-improvement 复盘整单。对照原件查各步实际入口、版本、重复调用和未复用原因。隔离演练故障，费用另列。同负载、角色和费率下旧新盲评，修订后正常复跑至少两次，另验未见整单。每次成功成本按含失败和重试的主子总费用除以独立验收成功数。缺费用或零成功不报降本，质量不降且成本严格下降才提请人工审核推广。

## 活动组织

`preflight → collect_videos → cleanup`

| Activity | 唯一操作Skill | 方法版本 |
|---|---|---|
| `preflight` | [douyin-leadgen-activity-102-preflight](../douyin-leadgen-activity-102-preflight/SKILL.md) | `0.14.2` |
| `collect_videos` | [douyin-leadgen-activity-101-collect-videos](../douyin-leadgen-activity-101-collect-videos/SKILL.md) | `0.16.23` |
| `cleanup` | [douyin-leadgen-activity-102-cleanup](../douyin-leadgen-activity-102-cleanup/SKILL.md) | `0.13.3` |

机器引用真身为[Activity方法清单](references/activity-methods.json)，版本必须与上述方法文件一致。101/102共用同一份preflight与cleanup，不复制。

**选词、配额与续跑**

按冻结公司、租户、业务线、政策、授权词序和筛选交接。单个关键词补池不套用旧批次估算。仅合同支持自动批次时由采集活动选词，逐词核目标与剩余配额。合同只收单词时，交运营分单，列明剩余词和已用配额，不自行追加任务。续跑核对原批次交件，跳过已完成的词，保留失败词的已耗尝试、已入库 VID 和首个待核槽位。

## 输入与交接

- 逐条核对有评论的证据。无评论或未核实不得入库、刷新或交下游。已写入不能代替核验。
- 多屏按公司、业务线和 VID 排重，核重叠槽位、逐屏累计、停止原因和实际有效新增。未达目标且有授权槽位、时间及安全条件时续接原断点。触及真实边界则按实际新增交付，未满不等同失败。零条合格不能算目标达成，也不自动等同空结果。
- 将预检读回的政策原件、设备锁归属和到期时间交采集。核对本次实测目标与尝试上限，分别报告新增、已提交的重复发现更新和只读重复命中。补池遇历史 VID，按槽位、同片原件和原行独立核实未发起写入，核尝试计数与剩余额度。仅对实际写入核写前后原件和提交回执，已发起但结果未知时只对账。只有本轮新增计入目标，零新增不报达标，配额用尽就交真实结果，不追加候选。
- 视频身份、筛选、同视频指标与来源持久读回。101不做公司业务资格判断、录音或评论采集。

## 工作流之间的异步交接

视频新增不授权直接评分。ordinary 模式的 committed_partial_ids 由 102 显式交给 103，不能替代 formal 采样的来源验收。

仅将已提交且核实的 Video 交给 102，按持久队列解耦，不强制同一 run 或整批完成。下游独立核验来源与授权。

## 实现与状态

方法与分发版本、通用工具就绪、真实实机和持久读回分别验收。从本单冻结合同确认候选最大数量、为空的正常条件和采样范围。

## 宿主恢复能力声明

恢复次数、授权范围和截止以本单为准。已确认成功的动作不重复执行。

<!-- agent-recovery-policy -->
```json
{"agent_recovery":{"max_additional_turns":1}}
```
