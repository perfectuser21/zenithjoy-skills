# 取链授权

**领设备前核对取链授权**

主 Agent 在委派 `preflight` 前、申请中央租约或本地锁前，先只读核本轮冻结输入、独立受管来源和宿主能力。参数、标题、任务描述、设备可用或工具存在都不能授权。不得先开分享页试探。

- 保留旧合同已独立获准的路径。直接读取须有同一作品原生分享原件可直接提供规范链接和 VID 的依据，不推定打开分享面板就能读到。直接读不要求复制授权，不得顺带复制或联网。无 `business.link_check` 时不补默认权限，旧合同的复制路径仍须有本单独立授权和完整能力。
- 新增的可选 `business.link_check` 只限单个关键词补池，正整数 `target_new=1`、`max_attempts≤20`、`max_screens≤3`。逐项核 `native_copy=true`、`native_paste=true`、`method=HEAD`、`entry_hosts=["v.douyin.com"]`、`redirect_hosts=["v.douyin.com","www.douyin.com","www.iesdouyin.com"]`、`max_hops=2`，`decision_ref` 为完整 UUID。字段仅限定范围，缺项、越界或冲突不得回落旧规则放行。
- 悦升仅从系统登记的执行用户主目录下按 UUID 只读定位 `运营监察/悦升获客/101取链授权/<decision_ref>.json`。禁止枚举目录或决策列表，不接受任务提供的路径或附件，不得自行补写。按受管配置逐级核属主、权限与真实路径，拒绝软链、可替换路径、非普通文件、非授权方可写或他人可读的原件，只读打开后核同一文件。
- 核实原件独立签发、来源可信、决策引用一致，并核对本 Task/run 或受信原派单可验证的单次派发绑定。对照本单租户、公司、业务线、设备账号、关键词、配额和全部取链范围，核签发时间、有效期及未撤销状态。错单、复用、失效或不可核实均拒绝。不得用任务自述补齐原件。其他公司不得套用悦升授权。

复制前优先核已获准直接读的规范链接。否则须分别获准且能执行本机复制、原生粘贴及可能遇到短链时的原生 HTTPS HEAD，缺项不复制。新范围须核全三项。无独立依据或无可行路径时不委派预检、不申请锁、不触机，交 `needs_review` 和脱敏缺项，不得报空结果。已持锁只按原授权收尾核双锁，不虚报未领资源的归还。

核实后将获准路径、授权原件引用、绑定、范围、有效期和宿主能力依据交给 `preflight`，领锁前复核。将同一依据随预检交件传给 `collect_videos`，恢复、换手或依据变化时重新只读核实。不得传凭据或新增交件字段。

只读提取本单配额摘要。仅用于分工，缺项或冲突核冻结原件，不补默认值。

```sh
jq -ce '.input.business | {max_attempts, max_screens: .search_filters.pool.max_screens, target_new: .search_filters.pool.target_new}
| map_values(if type=="number" or type=="boolean" then . else null end)' ../frozen/workflow-run-input.json
```
