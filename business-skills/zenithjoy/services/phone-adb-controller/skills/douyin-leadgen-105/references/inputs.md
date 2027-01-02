# 分工时读取参数摘要

主 Agent 在工作目录取一次本单参数摘要。按本单、本版和输入摘要复用。缺项、冲突或命令报错时按原合同定向补读，不补默认值。has_window 只表示时间格式有效且上界晚于水位，仍须核对授权原件、会话绑定与起止水位。只补读范围内缺口，不推进正式水位。

```sh
jq -ce 'def instant:
  select(type=="string") | select(endswith("Z"))
  | try (capture("^(?<utc>[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2})(?:[.](?<ms>[0-9]{1,3}))?Z$") as $t
    | ($t.utc + "Z" | fromdateiso8601) as $time
    | select(($time | todateiso8601) == ($t.utc + "Z"))
    | $time * 1000 + ((($t.ms // "") + "000")[:3] | tonumber)) catch empty;
.input.business.scope
| [(.confirmed_watermark | instant),(.sample_until | instant)] as $bounds
| {read_only, draft_only, has_window: (($bounds | length) == 2 and $bounds[0] < $bounds[1])}
| map_values(if type=="number" or type=="boolean" then . else null end)' ../frozen/workflow-run-input.json
```

摘要只用于分工。授权、租约、变化的现场与独立核验仍读原件。委派后等交件事件或异常通知，最迟在下次续期或收尾前介入，不按固定周期轮询。
