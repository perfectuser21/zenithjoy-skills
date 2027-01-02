# 分工时读取参数摘要

主 Agent 在工作目录取一次本单参数摘要。按本单、本版和输入摘要复用。缺项、冲突或命令报错时按原合同定向补读，不补默认值。按片核对采样目标、剩余额度和认领时效。委派资格时让子 Agent 用冻结方法批核音轨，进度只报覆盖范围、异常位置和原件引用，正式交件保持完整。

```sh
jq -ce '.input.business | .scope as $s | $s.qualification_input.coverage as $c
| {comment_limit, target: $s.collection_scope.target, videos: ($s.video_ids | if type=="array" then length else null end), prefix_seconds: $c.prefix_seconds, max_asr_calls: $c.max_asr_calls}
+ (if .source_mode=="tenant_record" then {tenant_record:(.source_mode=="tenant_record"),
   link_scope_matches:(.source_mode=="tenant_record" and .link_check=={"method":"HEAD","entry_hosts":["v.douyin.com"],"redirect_hosts":["v.douyin.com","www.douyin.com","www.iesdouyin.com"],"max_hops":2})} else {} end)
| map_values(if type=="number" or type=="boolean" then . else null end)' ../frozen/workflow-run-input.json
```

独立库存只认顶层 `business.link_check`。摘要只比较本版合同范围，true 不证明获准。false 不妨碍复用已独立核准且无需现场补证的 101 同片作者原件。现场补证须交同次复制与空框粘贴原件，规范长链也不能省略。若需复制可能返回的短链，交判重前核对用户原单及后续更正、复制和粘贴能力、本单 HEAD 范围。缺项只补证，不让子线程先复制再问。不把该字段套给上游交付单。

摘要只用于分工。授权、租约、变化的现场与独立核验仍读原件。
