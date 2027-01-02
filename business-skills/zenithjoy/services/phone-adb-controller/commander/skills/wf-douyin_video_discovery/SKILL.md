---
name: wf-douyin_video_discovery
version: 0.16.4
changelog:
  - "按本单交件和核验结果接续原活动。"
  - "按本单与后续更正核对取链范围，旧单引用仅供追溯。"
  - "同步 101 主编排及按角色冻结的交接文件。"
  - "同步 101 逐 VID 交件核对与更正后重新独验。"
  - "同步 101 收尾探针的注释修正，避免大纲误读。"
  - "同步 101 无三角暂停复核和收尾 Bash 探针。"
  - "同步 101 写入前模块启动回执和收尾原件分存要求。"
  - "同步 101 独立详情分享图标的原树和原图复核。"
  - "同步 101 同片播放面暂停取证与实际归位回执交接。"
  - "同步 101 单列视频详情入口、换页核对和末屏计数。"
  - "同步 101 当前页搜索、可逆导航双图复核与收尾前接续。"
  - "同步 101 评论栏可见范围估算与现场脚本运行前检查。"
  - "同步 101 补池导航双帧复核、末卡锚点与同次详情取证。"
  - "同步 101 补池综合页筛选面板取树未空闲时的原图复核。"
  - "同步 101 返回后空闲错误的原图复核和收尾交接。"
  - "同步 101 复用单屏观察和本轮补池参数。"
  - "同步 101 复制成功面板隐私勾选核对与单次退出限制。"
  - "同步 101 搜索历史受限恢复方法。"
  - "领设备前核取链授权原件，随预检交接获准路径与范围。"
  - "分享面板位置稳定后核实链接按钮，禁止按旧坐标触碰联系人。"
  - "补池命中历史视频时只读计次，未决写入另行查证。"
  - "同步 101 取链前授权核对与空收尾交件处理。"
  - "同步 101 必需的共享核验与独立读回。"
  - "按同屏批查与本轮授权核分享链接"
  - "同步 101 工作流在 #550 更新的活动方法版本。"
  - "分开核对采集终态、视频与统计原件。"
  - "按本单分开核算新增、槽位和屏数。"
  - "同步设备锁收尾责任与核销证据。"
  - "同步工作流与独立活动的恢复方法版本。"
  - "同步同轮只读结果复用方法。"
  - "同步只读能力范围与接管方法。"
  - "同步按字段读取与交件核验的方法版本。"
  - "同步工作流固定段落格式。"
  - "同步按公司启用词和授权批次选词，核筛选、目标和断点。"
  - "同步只收有评论视频的发现方法和目标验收。"
  - "同步活动分工与交接，核实模型中断后的采集进度。"
  - "同步整单时间与步骤恢复方法。"
  - "同步预检读取嵌套政策字段的方法版本。"
  - "同步现场恢复和原件交接的方法索引版本。"
  - "同步原生读写、凭据保护与短名交件规则。"
  - "同步子 Agent 现场直接执行的 Workflow 版本。"
  - "同步当前原生 Skill 索引和方法版本，原冻结旧版仍可恢复。"
  - "同步共享清理方法的当前冻结索引；发现活动和旧入口保持。"
  - "同步共用预检与收尾的冻结方法版本，保持旧运行调用方式。"
  - "同步采集 Activity 的筛选终态回执交接。"
  - "同步本单原生粘贴和实际读回方法。"
  - "同步本轮已登记工具接口和独立 Activity 方法。"
  - "按当前冻结定义加载独立 Activity Skill，由 Agent 使用本轮工具执行。"
  - "0.9.0: 同步共享预检与清场的正式预算合同及方法依赖，原总额与授权不变"
  - "0.8.0: 同步official-child-v1精确内部宿主兼容；原授权和验收边界不变"
  - "0.7.0: 同步正常执行无工具回合方法；保留旧child恢复"
description: "抖音视频发现 wf_run 陪跑说明：显式加载本次冻结业务Skill，保持原合同与安全交接边界。"
---

# 抖音视频发现陪跑

此薄 wrapper 对应 `product-map/contracts/douyin_video_discovery.yaml` 的 `commander_skill`；业务真身只有 `services/phone-adb-controller/skills/douyin-leadgen-101/SKILL.md`，不在此复制动作。

使用本run实际冻结的执行入口、方法及工具；本wrapper只组织和交接，不赋予另开旧CLI、重派执行者或改变协议的权限。

先从本run已验证的冻结部署清单读取工作流业务Skill `runtime/skills/douyin-leadgen-101/SKILL.md` 及其 `references/activity-methods.json`，按主文分工使用本版冻结的授权、采集异常、收尾与独验交接文件，核对本run源码和每文件SHA。再从 `run-definition.json` 对应Activity的 `implementations` 选择确切 `kind: skill`、name/version/source/digest，并按真实 `execution_path` 读取独立Activity Skill及其支持文件。Workflow清单必须与各Activity冻结绑定完全一致；不能再把整流程业务Skill路径当成每个Activity方法。最新部署副本或本机Codex链接不能代替本run冻结字节，缺绑定或原件即阻断。

执行前确认 workflow_key 为 `douyin_video_discovery`，实际公司、line、profile、serial、run_id、attempt、source_run（适用时）、执行权、截止时间及锁/租约均与冻结事实一致。保持原 Activity Commander、定义ACK、原件及PG独立读回；不改现场代码、不换账号、不扩大预算或输入范围。

本次只组织冻结Workflow及其明确Activity；执行者使用当前提供的独立Activity Skill和获授权工具，不要求先制造Code失败或调用旧handler。接手不能重跑整流程、伪造旧broker请求、并发接管活run或绕过源/身份/资源权限；失败与未知保留原件。

只处理101视频发现。本流程共享的设备预检与收尾引用 douyin_video_processing.preflight / cleanup；遇到这两个 Activity，按冻结Activity方法目录分别加载 `douyin-leadgen-activity-102-preflight` 或 `douyin-leadgen-activity-102-cleanup`，只执行对应Activity范围，不启动102资格判断或评论采集。本次冻结的collect_videos合同保留正式输出 `Video.discovery_metrics`（正式交付 `outputs.Video[].discovery_metrics`）：核对同视频指标原件、解析与独立PG完整观测及公司绑定持久读回；发现链接或旧观测存在不能冒充指标已持久化。逐条按主流程核实同片有评论证据，unknown不填0，旧观测拒绝不能计成功。本版方法配套仍awaiting-real-run，候选源码修复不代表运行宿主已发布或本版实机验收通过。

按本轮冻结的 `collect_videos` 合同核对交件。本版 `outputs.Run` 仅含非空字符串 `status`、`stop_reason` 和布尔值 `all_results_scanned`。只有从头连续覆盖、末屏处理完且有到底原件才认可 true，达到配额不能证明搜尽。逐条核对 `Video.keyword`。关键词、目标、尝试与屏数上限及实际新增、尝试、屏数、重复、排除和未核实数另存脱敏原件，在 `summary` 汇总并用 `evidence` 引用，统计不进 Run 或 Video。混入统计或缺字段时只按原件核对修正，缺证待核，不重采。

交接只报告实际运行、逐活动/Step核验、清理及业务读回；代码退出0、合同可加载或 planned登记均不等于业务PASS。未知外部副作用先取合法读回，不能补造证据或重放动作。

显式 business.search_filters.pool 的新版合同按新增目标、累计尝试、屏数和截止独立核验，允许跨屏，只有已提交读回的新增 VID 计目标。以下首屏限制只适用于旧单。判读数量时读取本次冻结的 `discovery_input`：schema 1 严格限首屏卡片数，超额零候选动作；schema 2 显式 `max_attempts` 才允许首屏较多时处理前 N 槽位。实际显示、尝试、唯一保存和新增数分别读回；重复/失败/缺身份消耗尝试，不为凑数量建议新 run 或翻屏。schema 2 无失败/缺口且 `attempt_limit_reached` 仅本次采样完成，`all_results_scanned=false` 不能说搜尽；执行未知仍阻断，不以新方法洗旧 strict 失败。完整输入约束取业务 Skill 的本次版本。

陪跑者只根据真实事件提供指导或停止建议，不代替执行者操作、不批准发送、不改状态。执行权限、截止、停止事实由原运行机制管理；验收交给独立通用Checker，指导或abort请求本身不是已停止证明。

## 方法升级

通用底座 1.0 的无头入口由主 Codex 加载 101 的 Workflow Skill，并按其中的冻结索引委派各项 Activity Skill。本陪跑 Skill 只供声明使用 Commander 接手的运行。

本流程依赖的Activity方法版本由业务Skill的 `references/activity-methods.json` 精确登记。方法变化要同步本陪跑Skill版本与合同 `commander_skill.version`；Commander只使用本run冻结组合。代码内部兼容评估、Skill实机验收和自动handoff能力分别记证据，不从文件存在推定已能接手。

## 合同、执行提案与独立验收

读取本run冻结的完整当前Activity Contract，核对来源、Activity身份、版本与摘要；输入输出、前后条件、DoD及已选公司政策以该合同为准，不从旧specific检查列表另立标准。执行者交付的是执行提案和原始证据，不是验收结论；独立通用Checker读取同一合同并用只读工具核实事实。模型自述、工具verified摘要或退出0不能代替原件，也不能替下一Activity判通过。

预算只引用冻结Activity Contract的 `budget` 与本run原绝对截止：业务受 `run.deadline_ms` 约束，收尾受 `run.cleanup_deadline_ms` 约束，实际可用时间取适用Activity预算和相应绝对截止的更早者。换Activity、恢复或新工具调用不重置剩余时间；不得挪用收尾窗口新增业务。

`agent_recovery` 仅声明方法可选能力，不是本次重试额度。只有本run实际冻结的 `runtime.checker_repair` 明确授权、剩余额度与原截止仍有效时，才按失败原因和证据进行允许的返工；没有该设置不自行增回合。保留原Task/run、动作身份和已成功成果；未知副作用先读回，未知不重做，不能换nonce或generation重放。返工不增加本次批次、评分、录制或发送授权，不重复已成功业务动作。Checker不执行业务写入，也不授予发送权。

## 宿主恢复能力声明

以下 `agent_recovery` 只描述可选能力，不能被解释为本次已选额度。实际是否允许返工及其次数只读本run冻结的 `runtime.checker_repair`；原授权、动作累计次数、未知不重做和绝对截止仍约束所有回合。

<!-- agent-recovery-policy -->
```json
{"agent_recovery":{"max_additional_turns":1}}
```

陪跑核对只读能力回执与原件，不自行运行候选。陪跑只交接授权引用，沿用冻结 Workflow 的交件规则。核对执行者是否遵循以下边界，陪跑不代执行。仅在获授权的原生客户端进程内读取本轮凭据引用。命令行、终端、日志和交件都不得输出连接串、密钥或原生异常。出错仅报脱敏错误类别、操作和未决范围。无法保证时停止。不调用业务服务、业务脚本或预制代理。涉及数据库时，按冻结授权直连 PostgreSQL，用参数化查询限定租户、公司、line 和目标范围。以原生读写和提交后独立读回的原件验收，不拼造旧协议回执。
