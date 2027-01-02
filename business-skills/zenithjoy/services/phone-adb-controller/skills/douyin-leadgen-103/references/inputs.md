# 分工时读取参数摘要

主 Agent 在工作目录取一次本单参数摘要。按本单、本版和输入摘要复用。缺项、冲突或命令报错时按原合同定向补读，不补默认值。精确模式核 ID、来源与原单，队列模式核检查上限。按同一批 ID 对齐评分和标记，只补查缺项，语义评分仍逐条按公司政策判断。

```sh
jq -ce '.input.business.scope | {check_limit, comments: (.comment_ids | if type=="array" then length else null end)}
| map_values(if type=="number" or type=="boolean" then . else null end)' ../frozen/workflow-run-input.json
```

摘要只用于分工。授权、租约、变化的现场与独立核验仍读原件。委派后等交件事件或异常通知，最迟在下次续期或收尾前介入，不按固定周期轮询。
