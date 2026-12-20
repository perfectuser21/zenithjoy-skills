---
name: qianchuan-feedback
description: 千川混剪反馈活动。校验单品快照、区分拒审和无曝光、计算四类复测配额并筛选库存人工复核项。离线只读。
metadata:
  version: "1.1.0"
---

# 反馈活动

从技能目录运行 `python3 scripts/feedback.py < snapshot.json`。只输出 JSON，退出非零则整批无效。无写入权限需求。可由 [单品工作流](../qianchuan-loop/SKILL.md) 调用。

## 输入合同

- scope 内 account、plan、product 为非空文本。调用者核实各行属于同一范围，页数完整、采集时间在有效期、窗口含今天后才置 fresh 为 true。total 为投放中视频唯一 ID 数，limit 为本轮非负整数上限。
- rows 每条含唯一文本 id、中文审核状态 audit 和非负数 views、clicks、cost、orders、net，依次为曝光、点击、消耗、支付订单和一小时净订单。缺失值禁止补零。
- protected 为布尔值。历史不完整、曾有投放或订单、范围或备份未确认时为 true。age_hours 为可核实的连续当前状态时长，未知填 null。不能从文件生成时间推断。
- stage 按下表显式传入。权重为内部试验初值。总额取 limit 与已核实的 available 中的较小值，按最大余数法分配。

|阶段|优势衍生 derive|对照 compare|未充分测试 untested|全新 new|
|---|---:|---:|---:|---:|
|cold|0|30|50|20|
|early|30|30|25|15|
|stable|45|25|15|15|
|mature|50|20|15|15|

## 回读

核对四条 actions、allocation 与库存。spent 为过审且有消耗的条数。protected_ids 列出需保护的拒审项。review_ids 仅含已核实全零、无保护、拒审至少 72 小时且保留至少 100 条过审的人工复核项。未审核、审核中、未送审均不进入复核名单。任何名单都不能直接触发删除。

## 视频容量输入

按 qianchuan-inventory 同次核对，传 capacity，例如
```json
{"scope":{"account":"1","plan":"2","product":"3"},"fresh":true,"used":491,"selected":0,"available":9}
```
scope 与快照一致。used 取商品视频占用，selected 和 available 分别取空白添加窗口的已选数和可用数。仅核实 500 上限且没有单批截断、期间无变动时置 fresh 为 true。缺失或冲突时 available_slots 为 null，配额为零，仍输出复盘。已满时 available_slots 为 0。

## 整组补片

allocation 只用于研究方向。看板、排产和发送共用 [pair_plan.py](scripts/pair_plan.py) 的同次结果。先核对账户、计划、商品和采集时间。用已核实的队列创建 queue.json，运行 `python3 scripts/pair_plan.py < queue.json`，也可调用 `decide(payload)`。全程离线，不修改库存或广告。

```json
{"used":498,"visible":498,"approved":477,"waiting":0,"reserved":2,"ready":2,"blocked":false}
```

- 七项均必填，数量单位为条。used 沿用已核实的商品占用，容量未知或过期传 null。visible 为视频列表总数，approved 为过审数，waiting 为审核中、未审核和未送审的合计。
- reserved 为已排队且尚未确认加入计划的总条数，包含已核完账户库回执且待加入的 ready。两者均按完整对照组计数。范围不明、队列有异常、提交结果未决或权限待核时置 blocked 为 true。
- available 是实际空位。join 为本批待加入上限。优先处理 ready，有库存待加入时 upload 为 0。否则 upload 为本批可核验后上传到账户库的上限。二者均最多 10 条，过审少于 100 条时先扣除等候数量，再将保底缺口向上取整到整组，受真实空位约束。
- produce 为扣除所有排队数量后可新设计的上限，最多 8 条。示例返回 join 2、upload 0、produce 0。三项上限独立读取，state 和 reason 只标明首要动作。执行前另核文件、权限和计划，每次队列或库存变化后重算。
- 容量未知或 blocked 时三项均为 0。缺字段、计数冲突或拆组时函数抛出 ValueError，命令退出非零。停止本轮，取得完整快照后重算。
