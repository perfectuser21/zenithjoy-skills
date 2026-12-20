---
name: qianchuan-feedback
description: 千川混剪反馈活动。校验单品快照、区分拒审和无曝光、计算四类复测配额并筛选库存人工复核项。离线只读。
metadata:
  version: "1.0.1"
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
