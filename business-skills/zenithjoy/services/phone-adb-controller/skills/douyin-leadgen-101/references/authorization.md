# 取链授权

**领设备前核对取链授权**

主 Agent 在委派 `preflight` 前、申请中央租约或本地锁前，只读核对用户原单或受信派单、后续更正、本轮冻结输入和宿主能力。参数、标题、任务自述、设备可用或工具存在都不能授权。不得先开分享页试探。

核本 Task/run 对应的租户、公司、业务线、设备账号、关键词、剩余配额、有效期及允许的操作。单次授权不得复用，过期、撤销、错单或范围冲突时停止。不得外发、分享给他人或触碰联系人。

- 直接读取须有同一作品原生分享原件可直接提供规范链接和 VID 的依据，不推定打开分享面板就能读到。直接读不要求复制授权，不得顺带复制或联网。无 `business.link_check` 时仅走旧合同与本单均允许的路径，不补默认权限。
- 可选的 `business.link_check` 只限单个关键词补池，正整数 `target_new=1`、`max_attempts≤20`、`max_screens≤3`。逐项核 `native_copy=true`、`native_paste=true`、`method=HEAD`、`entry_hosts=["v.douyin.com"]`、`redirect_hosts=["v.douyin.com","www.douyin.com","www.iesdouyin.com"]`、`max_hops=2`。这些限制缺项、越界或冲突不得回落旧规则放行。`decision_ref` 可省略，旧单所带 UUID 仅供追溯。

复制前优先核已获准直接读的规范链接。否则须分别获准且能执行本机复制、原生粘贴及可能遇到短链时的原生 HTTPS HEAD，缺项不复制。有 `business.link_check` 时须核全三项。无本单授权依据或无可行路径时不委派预检、不申请锁、不触机，交 `needs_review` 和脱敏缺项，不得报空结果。已持锁只按原授权收尾核双锁，不虚报未领资源的归还。

核实后将获准路径、授权原件引用、绑定、范围、有效期和宿主能力依据交给 `preflight`，领锁前复核。将同一依据随预检交件传给 `collect_videos`，恢复、换手或依据变化时重新只读核实。不得传凭据或新增交件字段。

只读提取本单配额摘要。仅用于分工，缺项或冲突核冻结原件，不补默认值。

```sh
jq -ce '.input.business | {max_attempts, max_screens: .search_filters.pool.max_screens, target_new: .search_filters.pool.target_new}
| map_values(if type=="number" or type=="boolean" then . else null end)' ../frozen/workflow-run-input.json
```
