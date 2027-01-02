# 分工时读取参数摘要

主 Agent 在工作目录取一次本单参数摘要。按本单、本版和输入摘要复用。缺项、冲突或命令报错时按原合同定向补读，不补默认值。按片核对采样目标、剩余额度和认领时效。委派资格时让子 Agent 用冻结方法批核音轨，进度只报覆盖范围、异常位置和原件引用，正式交件保持完整。

```sh
jq -ce '.input.business | .scope as $s | $s.qualification_input.coverage as $c
| {comment_limit, target: $s.collection_scope.target, videos: ($s.video_ids | if type=="array" then length else null end), prefix_seconds: $c.prefix_seconds, max_asr_calls: $c.max_asr_calls}
| map_values(if type=="number" or type=="boolean" then . else null end)' ../frozen/workflow-run-input.json
```

摘要只用于分工。授权、租约、变化的现场与独立核验仍读原件。
