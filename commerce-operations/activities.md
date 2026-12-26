# 主管如何核对交件

每三小时由主管主 Agent 先取同范围历史原件，再看本轮回执。沿用[流程表](flows.json)的 workflow、key 和末步 verification。交件带原单、范围、批次、采集时间、原件指针及版本。独立复核者按末列另取原件。缺件时记录差异和待补原件，补齐后从该行复验。脚本负责计数、去重和字段比对。主 Agent 负责解释变化、反证和取舍，保留判断依据。

## 主管只读核对

- 原 activity.py review 命令不变。小时报告的 live 单列本机 A 最新一次盘点的 task_id、起止时间、总数、待核、拒审、汇总和有效性。live 入口在私有 live 目录用 .scope-key 对完整账户、计划、商品做 HMAC 关联，不外传密钥。只认北京时间当日最近一小时内开始并完成的同范围记录。采集回包缺计划号、商品号或日期不符，盘点与小时复盘均待核。旧文件仅计入 unbound，尾号不能绑定。最新异常不回退，现场部分统计只供排查。旧库故障或任一来源缺证均待核，严禁推算空位。
- 小时报告的 receipt_at 为角色回执时间，旧库快照与统计在 legacy 下。独立窗口完整时保留顶层成交额与设置。

新文件名为 A-北京时间-微秒-范围摘要-随机串.json。回归用 `python3 -B -m unittest discover -s tests -p test_hourly.py`。

## 主管复查 H1 至 H6

在技能目录运行 `python3 -I -B scripts/hypotheses.py examples/hypotheses.json`。实查时换成外部脱敏台账。示例返回六条到期 actions 和空的 escalate。用 `python3 -B -m unittest discover -s tests -p test_hypotheses.py` 回归。

主管每轮提供带时区的 at 和完整 items，as_of 是本次复查时点。每项保留原 id、负责人 owner、指标 metric、缺口 gap、复验时点 review_at、来源 source（文档名#记录号）、反证条件 counter 和 status。相同轮次可重放，冲突、缺项或漏掉以前新增的编号会拒绝整份输入。待验证项到期按 actions 取证，连续两轮缺口相同的按 escalate 提请主管协调。只有主管已给出成立或证伪，并附 evidence 的 source、observation 和带时区的 at，才能登记结论。脚本只查字段和时序，原件和因果由主管复核，不回写台账。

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
