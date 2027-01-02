# 101 独立核验交接

**主 Agent 核验与交接**

主 Agent 从本单冻结输入取参数。按冻结词序、筛选与三项上限分批补池，交已核新增 VID、断点与缺口。派发前按索引逐项核对活动身份、路径、方法版本与实载摘要，缺失或不符停对应链。

主 Agent 从本任务受管回执的 `.result.foundation_runner.release.payload.activities[].payload.contract` 按 `.key` 唯一匹配活动，核对本轮身份与冻结版本。派发时交代 `delivery.schema` 要求，接收时按该定义逐份核对原件。不按数组位置、任务标签或线上最新版推断。

采集的 `evidence.run` 须含 `filters_receipt`、`selected_page`、`results_page`，再配一对 `video_page_screenshot` 和 `cards_screenshot` 或 `video_page_xml` 和 `cards_xml`。主 Agent 打开原件核 `video_page_*` 的已选视频页签或筛选项、`cards_*` 的同轮筛选后首屏卡片或真实空态。两项都可见才可同图。

对 `outputs.Video` 每行逐 VID 核原卡所在结果屏和槽位，沿打开回执核同片详情、取链、指标与持久读回。首屏不得代替后屏原卡，不凭文件名判断。无命中时按冻结合同核实空态与零写入，未决不算新增。身份、动作、统计、首屏和逐屏去重等额外原件另存旁证，不扩展封闭字段。

已取得收尾现场结果时，按本轮归位、双锁释放原回执及独立读回交 `outputs.Device.lock_holder` 和 `outputs.Run.status`。后者只表示收尾状态，不代表达成业务目标。缺项交原线程凭本轮原件核实补交，不重放动作、不补造。确无可交对象时按空交件规则保留缺口。

引用有误时由原活动据本轮原件另存更正件，保留旧件，不重放动作。缺证或冲突未解交 `needs_review`。三份交件均符合合同且 `outputs` 非空，主 Agent 按 `scope` 顺序读回预检、采集、收尾定稿原件，核实后才发 `PHASE_FACTS` 并委派独验。

发出阶段事实后，任一交件字节或相对路径有变，即使只改证据引用、`outputs` 相同，旧阶段事实、读回和结论也失效。主 Agent 重读完整 `scope` 并逐项复核，重发 `PHASE_FACTS` 后再启动独立新子线程。交件未变不反复提交或重派。

受信宿主从本单授权目录绑定共享活动 004 `verification`，逐次比对实载 activity_id、version_id、skill_id、version、revision、合同 contract_sha256、入口 `workflow-verification/scripts/local.mjs#runActivity` 及文件 sha256。共享版本独立核对。未登记、不可用、版本不符或缺证即停受影响链，不得报成功，仍按原授权安全收尾。核验不授予实发权，不增加业务活动或 deliveries。

主 Agent 按实例的 scope、criteria 和 evidence 组织核验。`input_mapping` 中的 `$input` 指主 Agent 的核验上下文，不新增客户输入。受信宿主按映射将 order、delivery、readback、review 原件指针和只读取证函数交给 `runActivity`。涉及语义时由未参与执行者按 run-verify 复核同批原件，原件变化重验，无需复核时 review 传空串。

主 Agent 每次用 `fork_turns=none` 新建 `verify_final_readback`。首次路径为 `/root/verify_final_readback`，重新核验时按宿主规则依次新建 `verify_final_readback__retry_2`、`verify_final_readback__retry_3` 等独立线程，避开已用名，不续用旧线程。子线程独立重读本版全部交件，重新只读查询获准上游，在 `evidence/` 下另名新建脱敏报告，保留旧报告。

使用宿主可识别的直接只读查询。在已绑定的受管数据库连接中直接执行 `psql -X -Atq -c "SELECT … FROM … WHERE …"`，按本企业、业务线及同片 VID 核对交件与库存，不在命令中传凭据。脚本转述、旧查询输出和设备状态不能替代业务读回。没有可用连接或宿主未采信时说明缺口，保留交件，不重采。

报告的 `checks` 是按 `scope` 顺序排列的字符串数组，各项取对应交件原始字节的 SHA-256，不嵌文件名或对象。`query_sha256` 取该线程本轮独立上游只读查询输出去除首尾空白后的 SHA-256。摘要均为 64 位小写十六进制，无前缀。`assessment` 用非空字符串说明核验依据和结论。提交前读回核对本轮身份、类型、顺序和实算摘要。

仅演示读回格式，禁止提交。摘要样本为 `{"outputs":{"sample":"K"}}`（K 逐项替换为 scope 中的短名，UTF-8 无换行），查询样本输出为 `1`。

```json
{"task_id":"T","run_id":"R","phase":"verify_final","verdict":"PASS","checks":["2a16d928685b27d75b713888ff5bdd53596446ec7f6dca13a56cffc27dc4cd8e","27ea083b66e6d8cb732d19d2567ff8be0c909d50549acf5d0769aa30394237ad","1e3c40888730d2905a676e43e847dbba950e4e4769897de1326ebfe1223ab14d"],"query_sha256":"6b86b273ff34fce19d6b804eff5a3f5747ada4eaa22f1d49c01e52ddb7875b4b","assessment":"样例一致"}
```

独立核验者按 `instance_key` 分存实际输入、实载版本、交件、独立读回和完整回执。每个实例从获准来源重新读回，核 Task/run、对象、版本、时效、预期字段与按序保留重复的副作用。读回不得早于所核动作，最终核验重新核对原单与实际交付，不跨实例复用读回或旧回执。仅宿主对本版返回 verdict=PASS 才放行依赖，FAIL 查差异，UNKNOWN 只补证。非 PASS 停止依赖业务，不得报成功，仍按原授权安全收尾，不重放副作用。

向下游交同一 VID 的规范链接、实际分享原件及解析回执引用，不继承网络授权。

可并查冻结的设备账号绑定与关键词、筛选和配额。领锁后串行操作。写入或刷新前核同一 VID 的原卡、发布时间、筛选意图、正评论数和去重结果。采集终点按公司、业务线和 VID 查视频正本与同片指标，分开核实新增、重复、排除、未决和真实空态。收尾核双锁账。

本版 `collect_videos` 的 `outputs.Run` 仅含 `status`、`stop_reason`、`all_results_scanned`。前两项须为有原件依据的非空字符串，末项为布尔值。达到配额不证明搜尽。缺字段或混入统计即退回原采集者按原件重交，缺事实保留待核。关键词、配额和实际计数另存脱敏证据，在 summary 汇总并用 evidence 引用，不重采。

结构检查不能放行。缺证或结果未知只查原件，保留成果和断点，停受影响链，安全收尾。

- 将预检读回的政策原件、设备锁归属和到期时间交采集。核对本次实测目标与尝试上限，分别报告新增、已提交的重复发现更新和只读重复命中。补池遇历史 VID，按槽位、同片原件和原行独立核实未发起写入，核尝试计数与剩余额度。仅对实际写入核写前后原件和提交回执，已发起但结果未知时只对账。只有本轮新增计入目标，零新增不报达标，配额用尽就交真实结果，不追加候选。
