# 执行清单自检

在同发行中心仓根目录用 Node.js 22+ 执行。先按[合成示例](tests/audit.json)准备独立文件，别把新字段塞进原接口。

```bash
node workflow-authoring/scripts/audit.mjs workflow-authoring/tests/audit.json
node workflow-authoring/scripts/audit.mjs inventory.json
```

首行应退出 1，报告 daily 缺实测和整单成本。也可用 `-` 从标准输入读取。退出 1 时逐项处理 gaps，旧包缺证回原件补。退出 0 只表示本次清单一致。始终 formal_release=false。程序不联网、不执行输入，无法鉴定来源、别名或未提供的触发。由独立核验人核对清单覆盖面、身份、原件内容和授权。

## schema 1

每次按同一环境和时间窗独立导出登记、全部实际触发（含定时、手工、调度器和直接脚本）及逐入口最新回执。sources 留三份原件指针。按业务职责归并 family，别用版本号、目录名或别名拆开同族。保留无归属行和失败记录。将复用实现按调用位置分别标识，所有标识及指针用非空字符串。

- skills 每个 id 一行。mode 选 script、visual、ai、tool、mixed、orchestration，script 选 package、shared、none。entry 填实际调用路径，version 填固定版本，revision 填来源完整小写提交。写明负责和禁止做什么、异常判定及恢复动作。eval 六项填各用例通过的证据指针，错结果和缺证须被正确拦下。业务边界、异常、恢复确实不适用时各填 `{"na":"具体理由"}`。
- 每个在用 family 只留一个 default 版本、一个默认入口，不填 scope。experiment、candidate、retired 写明 scope 并逐表匹配，前两者仅限获准范围，退役不得触发。创建时将隔离试跑的候选与现行默认一起检查。全新流程用隔离环境的拟定默认及试跑登记快照，明确标注来源，正式登记后重取。
- registry 每个 skill 一行，绑定流程、活动、版本和入口。triggers 按独立触发 id 逐行列实际绑定，kind 为 workflow_run、activity_run 或 script_run。多个定时任务走同一生产入口时保留各自原始记录，核实确实共用同一入口后按入口汇总。旁路不得合并隐藏。
- runs 每个 trigger 对应一条本次回执，保留实际绑定、状态、执行人与独立读回人及双方原件。script_run 还要从受管活动取得同次 activity_receipt，核实调用链，禁止仅凭 workflow_id 归属。只有 isolated 或 production 的真实 passed 可补实测，simulation 仅供回放。隔离跑通不证明生产启用。

## 管理技能自检

用同一格式准备 authors.json，分别以 workflow-authoring、activity-authoring、workflow-improvement 为 id 和 family，entry 为对应的 `<id>/SKILL.md`，按各自正文标记执行方式，记录实际发行提交和被调用脚本的原件。仅复查这三项用下方 --self。缺任一种默认标签或证据均须报告。未登记、未运行就保留缺口，禁止以示例补齐。

整组评测必须用 --self-all。清单另含 workflow-verification（同名 family、默认入口 workflow-verification/SKILL.md、mixed / package）。按实际宿主 workflow_id、核验 activity_id 和 activity_run 登记触发与回执，不单建 Workflow。缺核验标签、错入口或冒充流程均停验。

## 研发期整单成本

在 reuse 逐项判定能否脚本化。可脚本化就填 skill 的 `scriptable:true`，尚无实现也要填。mixed、orchestration 确无脚本时明确填 false 并在职责中说明依据。原有纯判断等无脚本清单可沿用。package、shared 或直接脚本触发始终核账，不能用 false 豁免。逐项核实漏标与漏报，发现偏差停验。

核验者从受控只读上游独立导出成本数组，指定文件路径。拒绝待验方提供的路径、同源副本和可由执行者改写的原件。程序只检查文件身份与解析结果，无法认证来源。提交者在清单顶层填 costs 数组，与独立文件逐项相符。对照[合成样例 comparison](tests/authoring.test.mjs)准备，禁止拿样例作实测。

```bash
node workflow-authoring/scripts/audit.mjs inventory.json --costs "$TRUSTED_COSTS" --execution "$TRUSTED_EXECUTION"
node workflow-authoring/scripts/audit.mjs authors.json --self --costs "$TRUSTED_COSTS" --execution "$TRUSTED_EXECUTION"
node workflow-authoring/scripts/audit.mjs management.json --self-all --costs "$TRUSTED_COSTS" --execution "$TRUSTED_EXECUTION"
```

- 每个适用 trigger 一项。先冻结 ref、独立账源 source、核验人 reader、workflow_id、完整有序 steps（活动 ID 到交付终点）、workload（同一输入快照、数量和范围）、quality（同一验收与评分规则，分高为优）、model、pricing（版本和币种）、rates、environment=isolated。baseline 和 script 分别填原做法和复用实现的 entry、version、revision。直接脚本须与实际触发版本一致。
- 单模型沿用 model 字符串、pricing 字符串和一组 rates。分模型时按[合成样例 splitBilling](tests/authoring.test.mjs)填表。model 用稳定角色 ID（main 和每个子 ID）映射到模型 ID，可共用模型。rates 按模型 ID 各列一组四项单价。pricing 统一填 version、currency 和 precision=6（百万分之一货币单位）。逐单原样保留三张配置，所有角色均须有流水。
- orders 逐单保留相同口径、ref、actor、reader、readback、scope=workflow、steps、按步骤排列的独立原件指针 receipts、status、quality_pass、整数 score 和实际 implementation。一次 baseline 对比至少两次独立正常 reuse。复用必须带真实触发绑定、normal=true、reused=true 和独立 script_receipt。按原件核对该次确实调用冻结脚本，排除复用旧判定和缩小工作量。exploration 首次探索、exception 异常恢复单独列账，不混入正常样本。失败、少交、降质均停验。保留失败账，修复后另开完整对照，禁止挑样。
- 按执行记录列全 children 子 Agent ID 和 retries 重试次数。charges 每笔独立计费事件一行，ref 全局唯一，order 对应整单 ref，agent 为 main 或子 ID，attempt 从 1 到 retries+1，每次均保留主 Agent 记录，model 与该角色的冻结模型一致。用互斥的 input（未缓存）、cache_write、cache_read、output 非负整数用量乘该模型 rates 中对应的每单位整数微额。按统一精度无损换算，禁止再加汇总费用。逐笔与独立流水对账，有其他无法计入的费用或计价不可比就停验。
- 输出按阶段列总额（整数字符串）和正常复跑次数 repeats。仅当 reuse 总额小于 baseline 总额乘 repeats、质量不降且 gaps 为空才可建议投产。无固定金额门槛。任何结果均不授权发布。

## 整段复用

固定重复任务研发在开工前按原单冻结整单 Token 降幅目标，通常 95%–99%。范围给下限时用下限，指定单值按原单。成本计划与独立执行导出都填 token_reduction_pct（整数百分数，1–99）。旧单无该约定、无整段字段时沿用原费用检查，不能据此声称达到新目标。按[合成反例](tests/block-reuse.test.mjs)核对格式。

1. 从实际操作轨迹划分连续固定动作。在权限、判断或副作用边界交回 Agent。每段一个脚本机会，由 Agent 一次发起，段内可调用共享工具。opportunities 和独立活动清单 activities 各自按顺序列 fixed_actions（动作 ID 数组，段内唯一，纯判断填空数组）。逐项核对实际范围，禁止只列控件树读取而漏掉整屏筛选、去重和交件。
2. 每个验真通过的 call 附有序 actions，每项填 id、call（本次调用 ref）、独立动作原件 ref 和 status=ok。metrics.fixed_actions 计正常复跑中整段通过的动作数与应执行数。失败或结果未知交 Agent 按下文查证恢复。改写后另验新单。
3. 成本和执行 orders 按真实任务填 task_id，禁止同单拆分。从执行侧独立导出 usage，按全部账单顺序逐单列 ref、task_id 和完整 charges，含探索、异常、失败重试与主子 Agent。用实际事件对账，禁止复制待验账单。逐单核对工作量和终点，发现缩量、漏单、挑样或混用上游立即停验。
4. costs 中 tokens 按阶段汇总未缓存输入、缓存写入、缓存读取和输出的互斥计数。正常复跑降幅为 1 减去复跑平均 Token 除以基线 Token。reduction_bps 用万分数显示，向零截断。用未取整值判定，须达到原单目标且原费用与质量检查均通过。输出字节数、局部调用耗时或估算不能补实账。证据完整但降幅不足时，002 列出 token_reduction，003 可据此建立改前基线，改后仍不达标须修订复测。缺原件先补证。

## 逐步核对脚本使用

按[合成样例 execution](tests/authoring.test.mjs)准备。研发前在每份成本计划中按 steps 顺序冻结 opportunities。每步填 id、reason、布尔 scriptable、已有适用版本 existing 和计划调用版本 tool。版本沿用 script 三字段，无则明确填 null。触发活动的 tool 必须是 plan.script。独立核验人对照原目录和完整任务查漏，拒绝事后缩小分母。

冻结计划另填 workflow_key，opportunities 每项填活动 key。每个脚本机会填 input_sha256，tool 和实际调用的旧版 existing 填 sha256，均为小写 64 位十六进制。按约定序列化的同一输入快照和实际执行文件字节计算，plan.script 与触发机会的 tool 保持一致。

正常复跑逐步核对，scriptable=true 必须有 tool 和实际调用，manual 只用于纯判断。已有适用版本按 entry、version、revision 复用。确需替换时在该机会附 upgrade.reason 和独立复验原件指针 upgrade.check，版本与提交均须更换。核验者对照原件确认旧版限制、新版适用性与回归结果。升级不计原版复用。仅 reuse 可标 normal=true。

从执行日志另取只读数组 TRUSTED_EXECUTION，核对清单顶层 execution。每个 trigger 一份，freeze 指向计划 ref，source 独立于账单和登记等来源。orders 按账单顺序覆盖每次 reuse 和 exception，逐单匹配 ref、actor、reader、readback，查验终点后填 delivery。只有 passed 可通过。

从独立上游还原以下字段，缺证停验。不要从成本计划反填执行记录。

- 每份 execution 按实际 workflow_id、workflow_key 取该版完整有序 activities，每项填登记 id、活动 key 和独立核定的布尔 scriptable。再从执行端当次加载的 workflow-agents.json 提取 bindings，保留 default 和 workflows 原结构。逐步记实际 agent，依次按活动覆盖、工作流 agent、全局默认核对。指定的活动必须属于冻结版本。104 只读只含 preflight、cleanup，即使同名旧索引有四步也不得指定 send_dm 或 write_back。
- 每笔执行订单注明 environment=isolated。从调用原件读取 call.kind=run、实际输入 input_sha256 和实载文件 loaded_sha256。show、示例、单步成功均不能证明整单复跑。102 按同一批录音逐单核对预检、去重、判定、采集、清理及终点。纯语义判断留判断依据，能脚本化的部分逐项查调用。隔离结果仅用于研发，投产另查生产绑定、实际调用和独立终点读回。

- steps 逐步对应 id 和 receipt。人工步骤填 manual 判断依据。脚本步骤填 call，保留 initiator=agent、actor、发起决定 decision、调用 ref、实际 implementation、状态 status（ok、failed 或 unknown）、输出或错误原件 output、验真记录 check 和布尔 verified。正常单的触发活动调用须对应 script_receipt。一次机会一条记录，禁止把读源码、重复调用或旧回执当新增机会。
- exception 在隔离环境注入故障。每个失败或未验真的步骤附 recovery，含接管人 actor、原因 reason、接管记录 takeover、查证记录 probe 和副作用 effect。未决即停。confirmed 只允许 readback，absent 可 visual 或 rewrite。保留 mode、动作 action、产出 output、复验 check、verified=true。仅 rewrite 附新版 implementation，须更换版本和提交。逐项查原件时序和授权，复验通过才可提候选。
- metrics 按触发输出 [分子,分母]。正常复跑按单和步骤计数。coverage 为实调数除以可脚本化机会，reuse 为匹配已有版本的调用数除以已有适用机会，success 为返回成功且验真的调用数除以实际调用数。recovery 单算隔离演练中复验成功数除以异常数。零分母保留 [0,0]，表示不适用。无演练不能验收复用。gaps 非空时数字仅供排查，不支持投产。

## 改写后的新单

按[合成样例 repaired](tests/authoring.test.mjs)复用上述两份受信导出。先在原异常单查证并复验。只完成这一步可报恢复，仍缺修复版复用。把故障原件带入新一轮冻结对照，保留旧计划和失败账。existing 固定故障版，tool 固定修复版，按升级规则交回依据。触发活动改写时 plan.script 和候选触发均绑定修复版，exception 的实际 implementation 与失败 call 仍填故障版，recovery.implementation 填修复版。

1. 成本 orders 各填上游独立 task_id 和 started_at（正整数 Unix 毫秒），执行 orders 同步读回两字段。按实际顺序列异常及后续正常单。每步一次改写一轮对照。异常单 recovery.verified_at 填通过复验的时刻，同一时间单位。
2. 至少两笔正常 reuse 都须在复验后以不同新任务启动。由 Agent 判断并调用修复版，该步 call.repair 引用原 recovery.check，另留本单决定、调用、输出、验真和终点读回。核对真实任务来源和时间，拒绝重试换号、同单拆分和复制原件。纯判断仍填 manual。
3. metrics.repair_reuse 只在改写时列出通过后续复用核验的步数与改写步数。清单有缺口时不确认复用。原 reuse 仍衡量旧版沿用，recovery 只衡量异常恢复。获准的隔离新单可验证候选，合成样例只验程序。无需先投产。整单质量不降、平均费用下降且全部通过才可提投产建议，投产另按授权与实际读回判定。
