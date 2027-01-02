# 分工时读取参数摘要

主 Agent 在工作目录取一次本单参数摘要。按本单、本版和输入摘要复用。缺项、冲突或命令报错时按原合同定向补读，不补默认值。窗口字段齐全也须核对授权原件、会话绑定与起止水位。只补读范围内缺口，不推进正式水位。

```sh
jq -ce '.input.business.scope | {read_only, draft_only,
  has_window: ([.confirmed_watermark,.sample_until] | all(type=="string" and length>0))}
| map_values(if type=="number" or type=="boolean" then . else null end)' ../frozen/workflow-run-input.json
```

摘要只用于分工。授权、租约、变化的现场与独立核验仍读原件。委派后等交件事件或异常通知，最迟在下次续期或收尾前介入，不按固定周期轮询。
