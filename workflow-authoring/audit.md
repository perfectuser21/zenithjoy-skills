# 执行清单自检

在同发行中心仓根目录用 Node.js 22+ 执行。先按[合成示例](tests/audit.json)准备独立文件，别把新字段塞进原接口。

```bash
node workflow-authoring/scripts/audit.mjs workflow-authoring/tests/audit.json
node workflow-authoring/scripts/audit.mjs inventory.json
node workflow-authoring/scripts/audit.mjs authors.json --self
```

首行应退出 1，报告 daily 缺实测。也可用 `-` 从标准输入读取。退出 1 时逐项处理 gaps，旧包缺证回原件补。退出 0 只表示本次清单一致。始终 formal_release=false。程序不联网、不执行输入，无法鉴定来源、别名或未提供的触发。由独立核验人核对清单覆盖面、身份、原件内容和授权。

## schema 1

每次按同一环境和时间窗独立导出登记、全部实际触发（含定时、手工、调度器和直接脚本）及逐入口最新回执。sources 留三份原件指针。按业务职责归并 family，别用版本号、目录名或别名拆开同族。保留无归属行和失败记录。将复用实现按调用位置分别标识，所有标识及指针用非空字符串。

- skills 每个 id 一行。mode 选 script、visual、ai、tool、mixed、orchestration，script 选 package、shared、none。entry 填实际调用路径，version 填固定版本，revision 填来源完整小写提交。写明负责和禁止做什么、异常判定及恢复动作。eval 六项填各用例通过的证据指针，错结果和缺证须被正确拦下。业务边界、异常、恢复确实不适用时各填 `{"na":"具体理由"}`。
- 每个在用 family 只留一个 default 版本、一个默认入口，不填 scope。experiment、candidate、retired 写明 scope 并逐表匹配，前两者仅限获准范围，退役不得触发。创建时将隔离试跑的候选与现行默认一起检查。全新流程用隔离环境的拟定默认及试跑登记快照，明确标注来源，正式登记后重取。
- registry 每个 skill 一行，绑定流程、活动、版本和入口。triggers 按独立触发 id 逐行列实际绑定，kind 为 workflow_run、activity_run 或 script_run。多个定时任务走同一生产入口时保留各自原始记录，核实确实共用同一入口后按入口汇总。旁路不得合并隐藏。
- runs 每个 trigger 对应一条本次回执，保留实际绑定、状态、执行人与独立读回人及双方原件。script_run 还要从受管活动取得同次 activity_receipt，核实调用链，禁止仅凭 workflow_id 归属。只有 isolated 或 production 的真实 passed 可补实测，simulation 仅供回放。隔离跑通不证明生产启用。

## 三者自检

用同一格式准备 authors.json，分别以 workflow-authoring、activity-authoring、workflow-improvement 为 id 和 family，entry 为对应的 `<id>/SKILL.md`，按各自正文标记执行方式，记录实际发行提交和被调用脚本的原件。运行上面的 --self 命令，缺任一种默认标签或证据均须报告。未登记、未运行就保留缺口，禁止以示例补齐。
