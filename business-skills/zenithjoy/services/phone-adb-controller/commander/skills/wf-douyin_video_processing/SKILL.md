---
name: wf-douyin_video_processing
version: 0.16.3
changelog:
  - "同步 102 批核录音并按原单对齐五项交件。"
  - "同步 102 必需的共享核验与独立读回。"
  - "调用 102 工作流内的回执组装脚本，保留各活动原始证据。"
  - "同步 102 批筛与返回重排方法。候选数量不计入已提交。"
  - "区分原生短链授权与共享脚本清单"
  - "核验评论与当批合格视频的绑定。"
  - "同步 102 冻结交件范围与活动方法版本。"
  - "同步 102 工作流在 #550 更新的活动方法版本。"
  - "同步返回评论面板时的原生截图核验方法。"
  - "按冻结输入区分长片连续覆盖区间和严格前缀。"
  - "同步资格整秒进度核验版本。"
  - "同步资格录音与原生进度核验版本。"
  - "按同一采样量核对上限和实绩。"
  - "同步设备锁收尾责任与核销证据。"
  - "同步工作流与独立活动的恢复方法版本。"
  - "同步 102 同屏批查与逐条提交方法。"
  - "资格录音隔离标准输入，启播前确认停录保护。"
  - "资格录音期间不操作手机，停录后核验。"
  - "同步 102 批采、点击回执和本机锁交接方法。"
  - "同步 102 判重活动有效认领的续期与断点交接方法。"
  - "同步同轮只读结果复用方法。"
  - "同步只读能力范围与接管方法。"
  - "同步 102 原页面返回与同片差量交接。"
  - "同步按字段读取与交件核验的方法版本。"
  - "同步云手机录音的正向转发与受管连接恢复边界。"
  - "同步工作流固定段落格式。"
  - "同步逐片排除零评论，核队列和采集分档，独立候选继续。"
  - "同步活动分工与交接，分开核对音频覆盖和转写内容。"
  - "同步录音包依赖、单轮切片核实和授权恢复方法。"
  - "同步整单时间与步骤恢复方法。"
  - "同步预检读取嵌套政策字段的方法版本。"
  - "资格方法 0.9.35 使用同片音频和转写，不依赖视频帧。"
  - "同步资格方法 0.9.34 的录制启动核实与恢复记录。"
  - "主页重开须留同次完整回执，缺证不得入库。"
  - "同步来源核验与正式字段交接的方法版本。"
  - "同步现场恢复和原件交接的方法索引版本。"
  - "同步原生读写、凭据保护与短名交件规则。"
  - "同步子 Agent 现场直接执行的 Workflow 版本。"
  - "同步资格子 Agent 现场选择录制方法和转写来源的说明。"
  - "同步只按本单采样范围交件的 Workflow 方法版本。"
  - "同步 102 Workflow 原生子 Agent 交接版本，保持旧冻结入口兼容。"
  - "同步共用预检与收尾的冻结方法版本，保持旧运行调用方式。"
  - "同步新版 Activity Skill 清单，纯 Skill 入口按 Workflow Skill 直接启动。"
  - "同步本单原生粘贴和实际读回方法。"
  - "同步本轮已登记工具接口和独立 Activity 方法。"
  - "0.12.42: 同步判重 Activity 的本轮公司账号快照读取。"
  - "按当前冻结定义加载独立 Activity Skill，由 Agent 使用本轮工具执行。"
  - "0.12.19: 同步采集入口的视频身份交接版本"
  - "0.12.18: 同步视听证据在单次主判前固定"
  - "0.12.17: 同步无合格视频正常收尾及采集账号原件交接"
  - "0.9.0: 同步共享预检与清场的正式预算合同及方法依赖，原总额与授权不变"
  - "0.8.0: 同步official-child-v1精确内部宿主兼容；原授权和验收边界不变"
  - "0.7.0: 同步正常执行无工具回合方法；保留旧child恢复"
  - "0.4.0: 同步活动合同的承诺、来源去向与可判定读回；样本仍待业务核准"
  - "0.3.4: 同步102规范块格式兼容版本，方法合同与授权范围不变"
  - "0.3.3: 配套固定a83/beb单pending来源交接及事务领取方法，默认同源与v1不变"
  - "0.3.1: 配套collection0.2.1的显式零评论证据合同，沿冻结方法验收"
description: "抖音视频处理 wf_run 陪跑说明：显式加载本次冻结业务Skill，保持原合同与安全交接边界。"
---

# 抖音视频处理陪跑

本wrapper仅说明正式 `wf_run` 的冻结宿主兼容；普通API独立Activity直接使用各Activity方法，不加载本wrapper。

此薄 wrapper 对应 `product-map/contracts/douyin_video_processing.yaml` 的 `commander_skill`；业务真身只有 `services/phone-adb-controller/skills/douyin-leadgen-102/SKILL.md`，不在此复制动作。

使用本run实际冻结的执行入口、方法及工具；本wrapper只组织和交接，不赋予另开旧CLI、重派执行者或改变协议的权限。

先从本run已验证的冻结部署清单读取工作流业务Skill `runtime/skills/douyin-leadgen-102/SKILL.md` 及其 `references/activity-methods.json`，核对本run源码和每文件SHA。再从 `run-definition.json` 对应Activity的 `implementations` 选择确切 `kind: skill`、name/version/source/digest，并按真实 `execution_path` 读取独立Activity Skill及其支持文件。Workflow清单必须与各Activity冻结绑定完全一致；不能再把整流程业务Skill路径当成每个Activity方法。最新部署副本或本机Codex链接不能代替本run冻结字节，缺绑定或原件即阻断。

执行前确认 workflow_key 为 `douyin_video_processing`，实际公司、line、profile、serial、run_id、attempt、source_run（适用时）、执行权、截止时间及锁/租约均与冻结事实一致。保持原 Activity Commander、定义ACK、原件及PG独立读回；不改现场代码、不换账号、不扩大预算或输入范围。

本次只组织冻结Workflow及其明确Activity；执行者使用当前提供的独立Activity Skill和获授权工具，不要求先制造Code失败或调用旧handler。接手不能重跑整流程、伪造旧broker请求、并发接管活run或绕过源/身份/资源权限；失败与未知保留原件。

只处理102资格与评论采集。按冻结任务的来源模式核验同租户持久视频或已验收的上游 source_run；保持实际VID、音频、评论者身份、正文和返回面板守卫。首轮5评论与后续分档按授权及业务Skill支持情况执行，未实施分档不能冒称自动支持。

存在 matched 时，`outputs.Video` 每项必交非空 `video_id` 和 `judgment_status=matched`。每条评论只能绑定当批 `outputs.Video` 中已核实 matched 的 VID。

历史全部排除或本轮全部拒绝仍核对五项真实交件，按冻结方法区分两种只读结果，不交评分。仅实际采集后的交接须保留本轮 qualification 主 span 的逐 VID 身份、旧判断 run 与 collection 主 span 的精确评论 ID；旧 PG 判断 run 不重写。交接只报告实际运行、逐活动/Step核验、清理及业务读回；代码退出0、合同可加载或 planned登记均不等于业务PASS。未知外部副作用先取合法读回，不能补造证据或重放动作。

ordinary来源证明不等于producer_descriptor例外，按本次冻结输入区分。历史producer例外只在明确维护Task按原精确范围与权限执行，不把旧VID、卡数、时限或方法版本作为新任务默认条件。

陪跑者只根据真实事件提供指导或停止建议，不代替执行者操作、不批准发送、不改状态。执行权限、截止、停止事实由原运行机制管理；验收交给独立通用Checker，指导或abort请求本身不是已停止证明。

旧 wf_run 恢复沿用本说明。纯 Skill 发布以中央 Workflow Skill 及其 Activity 清单为入口。

## 方法升级

通用底座 1.0 的无头入口由主 Codex 加载 102 的 Workflow Skill，并按其中的冻结索引委派各项 Activity Skill。本陪跑 Skill 只供声明使用 Commander 接手的运行。

本流程依赖的Activity方法版本由业务Skill的 `references/activity-methods.json` 精确登记。方法变化要同步本陪跑Skill版本与合同 `commander_skill.version`；Commander只使用本run冻结组合。代码内部兼容评估、Skill实机验收和自动handoff能力分别记证据，不从文件存在推定已能接手。

本版依赖 工作流冻结目录及其 references/activity-methods.json 中的资格和采集方法。暂态复读和返工只取本次冻结合同及已选恢复设置；未知或活跃录制不借陪跑清场，未有实际交接证据不宣称恢复成功。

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
