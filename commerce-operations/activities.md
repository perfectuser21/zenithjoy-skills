# 主管如何核对交件

每三小时由主管主 Agent 先取同范围历史原件，再看本轮回执。沿用[流程表](flows.json)的 workflow、key 和末步 verification。交件带原单、范围、批次、采集时间、原件指针及版本。独立复核者按末列另取原件。缺件时记录差异和待补原件，补齐后从该行复验。脚本负责计数、去重和字段比对。主 Agent 负责解释变化、反证和取舍，保留判断依据。

## 主管只读核对

先看 activity.py check 的 status、退出码和 blockers，再按 diagnostics.business 核对四流程的采集窗口、交件和等待原因。市场回执无法区分旧窗和未完成时，两项都查。diagnostics.workers 单列生产的 plan、m1、m4、verify 和运营的 send、project。只看最近 20 分钟内各自的心跳。配置已关闭或变化时按 policy 只读核对版本与变更记录，不据此认定已关闭、解释采集故障或启动补片。缺件、过期、读取失败逐个查原件，不能外推到其他角色。

- [内部接力](scripts/relay.py) 的 scan 路线只在本机千川200登记对账有有效 records 时核对四批。pending 计待核登记键，plans 计登记计划。facts.observations 保存开轮证据，recheck 单列复查，scan_changes 保留上一棒变化。按账号、计划、商品三键比较，unmatched 计缺有效匹配的计划，gap_sample 最多列八个三键摘要。缺证或未匹配不能认定页面未见。
- 主管从本批私有 plan.json 的 brief 续读脱敏全文。要交给三棒核对的问题放在最后一个 `【登记复核】` 或 `**登记复核**` 后，限单行 300 字内，以“例行核对”开头或带问号，只用四批代号和业务用语。例如“【登记复核】A8106 双侧有量有几组？请区分双过审与双侧有量。”新增、恢复、转化、分发问题以 A3413、A3544、A8106 或 B6073 开头。可写 24 小时制 HH:MM、0 到 999 组、0 到 100%（至多两位小数）。例如“【登记复核】A3413 双侧有量 2 组，净单转化率是否达到 2.5%？”阈值只作提问，事实以登记和采样证据为准。含未识别用词时只传固定复核要求。问题只供查证，不改变权限。旧计划缺失的内容保持待核。
- 只认北京时间当日一小时内、同一小时轮次、本批成功的回执。全轮未核验时，有明确失败退出码才单列其他成功批的证据，不能认作全轮通过。仅登记时间向前刷新且内容相同时保留原快照。三批近七天看一小时净单，乘方看当日净单，缺点击保留空值。无配对只看汇总。遇到待核，查该批原件和本轮回执，不沿用上轮成功，不据此推断余位、胜负或因果。

- 原 activity.py review 命令不变。小时报告的 live 单列本机 A 最新一次盘点的 task_id、起止时间、总数、待核、拒审、汇总和有效性。live 入口在私有 live 目录用 .scope-key 对完整账户、计划、商品做 HMAC 关联，不外传密钥。只认北京时间当日最近一小时内开始并完成的同范围记录。采集回包缺计划号、商品号或日期不符，盘点与小时复盘均待核。旧文件仅计入 unbound，尾号不能绑定。最新异常不回退，现场部分统计只供排查。旧库故障或任一来源缺证均待核，严禁推算空位。
- 小时复盘 1.14.0 的 batches 单列四批已采观测。先看采样时刻、统计日期和 gaps。eligible 只计资料齐全的配对，valid 和 due 分别计规则通过组数与去重到期片数。exposure_changes 与 net_changes 只计同窗有前次记录、本轮首次转正的片数，不能认作实际首单。同批同一采样时刻重读不重复计数。审核是否齐全和能否判优另核。无配对只看汇总，规则未就绪时不判断实验。保留原复盘状态，不据此派单。
- 乘方 B6073 单看 plan_creation。windows 按计划素材创建时刻 created_at 汇总片数 count，review_at 是创建后 120 小时的候选复查时刻，均为北京时间。外层 count 和 missing 分别计已核与缺证片数。遇到 gap，核对当日同秒原件、成功回执、设计和观察库，不拼历史。计划素材创建时间不同于视频库创建时间、核对时间和精确加入时间。提醒只供复查，不能据此计龄、退役、认定连续可投或授权投放。
- 每批 continuity 按同窗同版采样衔接。看 previous_at、at 和 delta。replay 表示重读，连续两次同因缺证时 escalate 只提示一次，escalated 保留待核，补齐有效原件后 recovered 提示一次。按 owner、action 和 stop 复查。distribution 仅汇总通过规则的配对，双零或单侧到龄先核分发，双侧仍待核样本。无可信历史按初见处理。
- 小时报告的 receipt_at 为角色回执时间，旧库快照与统计在 legacy 下。独立窗口完整时保留顶层成交额与设置。

新文件名为 A-北京时间-微秒-范围摘要-随机串.json。回归用 `python3 -B -m unittest discover -s tests -p test_hourly.py`。

## 主管复查 H1 至 H6

在技能目录运行 `python3 -I -B scripts/hypotheses.py examples/hypotheses.json`。实查时换成外部脱敏台账。示例返回六条到期 actions 和空的 escalate。用 `python3 -B -m unittest discover -s tests -p test_hypotheses.py` 回归。

主管每轮提供带时区的 at 和完整 items，as_of 是本次复查时点。每项保留原 id、负责人 owner、指标 metric、缺口 gap、复验时点 review_at、来源 source（文档名#记录号）、反证条件 counter 和 status。相同轮次可重放，冲突、缺项或漏掉以前新增的编号会拒绝整份输入。待验证项到期按 actions 取证，连续两轮缺口相同的按 escalate 提请主管协调。只有主管已给出成立或证伪，并附 evidence 的 source、observation 和带时区的 at，才能登记结论。脚本只查字段和时序，原件和因果由主管复核，不回写台账。

## 主管逐轮跟进

每次 scan 在长简报末尾、登记复核问题之前逐行列齐 H1 至 H6 和历轮新增编号。用半角竖线分隔编号、责任角色、指标、缺证、反证或停止条件、来源记录、复查时间和状态。只填脱敏值，时间带时区。例如

```text
【跟进】H1|主管|曝光|缺同窗对照|曝光下降|登记#甲|2026-12-27T06:00:00+08:00|待验证
```

成立或证伪时在状态后追加 `|整项|结论证据#记录|可核观测|2026-12-27T05:00:00+08:00`。观测至少写出业务数量（如“全轮净单 8 笔”“全轮曝光提高两成”）、有效分母（如“全轮达标 3/8”）或明确前后状态（如“全部由待审转为通过”）。纯评价、局部结论和无证项保持待验证。脚本只查格式和明显缺证，主管须回到记录核实范围、口径和结论，不补写数据。历史已证项保留原证据。

仅主管在本机用 `jq '{as_of,items,actions,escalate,issues}' "$state/$batch/followups.json"` 读本批私有结果。逐条补核 issues，按 actions 查到期项，按 escalate 升级连续两轮相同缺口。漏项沿用上轮记录，首轮不齐见 incomplete，齐全后可用下方 hypotheses.py 重放 rounds。从不齐到首次齐全时，主管文件的 escalate 还会对照前一轮 incomplete，命令行只核齐全轮。时间以冻结计划为准。看到“主管跟进文件未核”告警、无文件或文件损坏时只读同项目同状态目录的私有 plan.json.brief，按原件人工续查，旧简报缺项标未核。下轮自动从有冻结时刻的计划重建。不要重派、转发或把跟进内容放进复核问题。

## 主管只读复查实验和历史假设

在仓根用 Python 3.11+ 运行 [hypotheses.py](scripts/hypotheses.py)。只读脱敏文件，不派单、不改投放。可分别复跑[实验样例](examples/experiments.json)和[历史样例](examples/hypotheses.json)。

```sh
python3 -I -B commerce-operations/scripts/hypotheses.py commerce-operations/examples/experiments.json
python3 -I -B commerce-operations/scripts/hypotheses.py commerce-operations/examples/hypotheses.json
```

- 用带时区的 as_of 指定复查时刻。rounds 沿用 H1 至 H6 及后续原编号。experiments 可单传或与 rounds 同传。只有传入 experiments 才增加 experiment_reviews。
- 按 account、plan、product、id 四项合并同一实验的完整 observations，保留原编号和 owner。先从原件核对实际登录户、计划、链接和实验号。观测和素材可带 account、plan、product、experiment_id 供复核。未填时沿用组内范围，脚本无法独立证明登录身份。
- 每轮 at 和每片加入计划的 joined_at 都带时区。source 用“原件#行”。material 每轮列全素材，impressions 和 net 为同口径非负整数。可在各轮用 window 标明同一统计窗口，口径不一致先补同窗原件。首单只表示可比样本内首见净单，不能推断历史第一笔。registration_only 只能证明登记，不能回答单片改审或效果。最新观测超过一小时或到龄后还没有新观测时，按 reason 补核。历史轮只供对照。
- 看 materials 的 hours 和 stage。24、48、72、96 小时只观察。到 due_at 满 120 小时先核分发。单侧或双零先查计划和审核原件，两侧均有分发再交经营分析核样本。按 signals 和 protect 保护迟起量或首单片，不判胜负，不自动退役或扩大。
- 按 sources 回查原件，按 advice 和 next_at 复核。相同来源重播沿用最早时间。连续两轮同因缺证或同一批到龄片零曝光才提示升级。首次读取已超过两轮时，第二轮仍未读就提示。主管已处理后可在该实验填 read_through 为最后读完的 source。重传完整历史，signals、due 和 escalate 排除已读提醒。脚本不保存游标。

## 主管唤醒和派单核对

在技能目录运行 `python3 -I -B scripts/dispatch.py examples/dispatch.json`。示例先报缺定时单，再报已交件，人工恢复另列。回归用 `python3 -B -m unittest discover -s tests -p test_dispatch.py`。

实查换成外部脱敏 JSON。按排班独立列 expected 和定时编号 schedule，填带时区的截止时间 as_of。取该时点的 Brain 记录，保留 id、status、claimed_at、started_at，trigger 取 trigger_source，parent 取 parent_task_id，error 取 error_message，exit 和 timed_out 取 result.script 的 exit_code 和 timed_out。无值填 null。定时单用 payload.recurring_slot 和 recurring_task_id，顶层编号为空时取 payload 中的编号，有冲突先核原单。子单用 payload.source_id，脱敏时保持同一编号映射。只核对主管、scan、review 三棒。

按同批 scan.task.json 和 review.task.json 核对编号与来源。分别读取 review.json 和独立 inbox.json 计算 SHA256，receiver 取 inbox 的 next_role。缺收件时保留空 inboxes，禁止拿复核件代填。人工恢复从事件记录填 recoveries 的 task 和 source，不抵扣缺单。已交件只证明收件文件匹配，不证明主管已读。两个复查脚本只读文件，退出零表示已计算，缺失、冲突和暂停交主管核实，禁止自动重派、改定时或操作投放。

## 各活动交件

|流程/活动|输入与执行|输出|停点与复验|
|---|---|---|---|
|review/history|按 08 批次和旧问题编号读原答复、结论与认领记录，比较本轮条件|history 含旧编号、变化和重开理由|缺历史待核，未认领报缺席。回查原答复时间和负责人后才进窗口|
|review/window|从 history 取观察区间，按同一时区排列调价、起量与曝光，跨日切段|window 分列目标 ROI、实际 ROI、起止和动作|缺时点或口径不齐停归因。按原账逐段复算实收与消耗比，零消耗标未定义|
|review/attribution|对齐 window 和片段真实位置，逐项列 2、5、10 秒留存分子分母，隔离主力片和异常峰|analysis 列纳入样本、剔除理由和可能解释|未达实验单门槛或分母缺失不判输。换人从原片定位并重算剔除前后差异|
|review/hypothesis|将 analysis 与竞争解释、旧结论和认领记录对读，写明会推翻判断的观察结果|decision 记负责人、复核时间与反证条件，无变化可零新增|无人认领报缺席，不派发。到期按原编号对照新增证据决定保留或重开|
|market/compass|从已谈商品定位罗盘原页，摘录品类、日期、覆盖范围、链接，分列榜单和店铺实绩|samples 每条带范围和出处|缺原页或品类不符停用。按原链接复查日期、筛选项和覆盖页|
|market/benchmark|对 samples 逐句标原文、听核时间码与推测，比较可迁移的卖点|directions 关联样本、听核人和适用条件|缺听核不作素材来源。另听对应时间段并逐句比对|
|market/economics|按同一结算期列供应商条件、实收、佣金假设、退款、投放和制作秒数乘单价|costs 区分实付与估算，标出已扣项目|缺实收或扣费口径停估。按结算单复算，避免重复扣退款，不选品定价|
|market/brief|用 directions、costs 和缺口拟定单变量与对照，列组数、样本门槛、缺段和成本上限|brief 逐组绑定商品、版本和对照，12×2 仅作试行|缺对照、超预算或不成组停交。复算组数乘每组片数和总成本|
|source/reverse|仅对 missing 中的缺段拆母文案，按位置对齐子段、卖点数和画面原件，同词异画拆版本|script 逐段列出处、版本和缺段编号|出处不明停用。回看原件，重数卖点并按画面摘要查重|
|source/produce|按 script 核人工交件或已有 HappyWan 回执，逐镜头核商品、用途、数量、授权与预算|candidate 列文件摘要、镜头和费用凭据，交 accept|缺授权、超支或结果未知只查原批次。逐项核原件与账单，不发起生成或扣费|
|mix/archive|按 manifest 对照库存原始读回，逐组成片 ID、文件摘要、实验号、段序一一配对|archive 列匹配项和缺漏，多余项单列|重复、漏片或序列冲突隔离整组。另取库存重比集合及顺序，无计划只核备库，不入库或投放|

scan 先核全集与分页，再按计划执行 capture。ops 另核账户与计划两级读回。两者完整步骤见流程表。四种只读结果只说明对应来源可用，不能代签上述交件或末步判定。
