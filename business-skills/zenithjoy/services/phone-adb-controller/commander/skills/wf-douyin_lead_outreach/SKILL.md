---
name: wf-douyin_lead_outreach
version: 0.15.4
changelog:
  - "按本单交件和核验结果接续原活动。"
  - "核完原范围内各单的只读证据，缺证保留未决。"
  - "同步 104 必需的共享核验与独立读回。"
  - "按只读合同核最早订单与历史尝试"
  - "同步 104 冻结交件范围与活动方法版本。"
  - "同步 104 工作流在 #550 更新的活动方法版本。"
  - "区分只读选单、预检缺证和完整交件。"
  - "分开核验只读检查量和单笔交接。"
  - "同步工作流与独立活动的恢复方法版本。"
  - "按企业工作台绑定区分 PostgreSQL 事实和 Notion、飞书交付"
  - "限定跨来源核验同一批订单，缺绑定只复核原单"
  - "同步区分指定单与只读队列筛选。"
  - "同步同轮只读结果复用方法。"
  - "同步只读能力范围与接管方法。"
  - "同步按字段读取与交件核验的方法版本。"
  - "同步原单认领依据、单次发送和双侧回执核验。"
  - "同步工作流固定段落格式。"
  - "同步下一轮核查未决单、冷却与双侧回写恢复。"
  - "同步活动分工与交接，分开发送和补写回执。"
  - "同步整单时间与步骤恢复方法。"
  - "同步现场恢复和原件交接的方法索引版本。"
  - "同步原生读写、凭据保护与短名交件规则。"
description: "抖音线索触达 wf_run 陪跑说明：显式加载本次冻结业务Skill，保持原合同与安全交接边界。"
---

# 抖音线索触达陪跑

此薄 wrapper 对应 `product-map/contracts/douyin_lead_outreach.yaml` 的 `commander_skill`；实发入口为 `services/phone-adb-controller/skills/douyin-leadgen-104/SKILL.md`，不在此复制动作。

使用本run实际冻结的执行入口、方法及工具；本wrapper只组织和交接，不赋予另开旧CLI、重派执行者或改变协议的权限。

`send_dm` 按本轮冻结方法核验原订单的评分来源，再按当前Activity合同核真实发送结果；没有原生发送证据保持失败或未知，不以旧specific探针名字或执行者自述替代证据。

只读输入遇四步合同退回，不裁剪。冻结的两项只读公司队列仅使用 `runtime/skills/douyin-leadgen-104-readonly/SKILL.md` 及对应索引，核实版本和摘要，按 preflight、cleanup 两项交接后返回。禁止切换合同、指定单或发信。以下实发入口仅适用于四项合同。

先从本run已验证的冻结部署清单读取工作流业务Skill `runtime/skills/douyin-leadgen-104/SKILL.md` 及其 `references/activity-methods.json`，核对本run源码和每文件SHA。再从 `run-definition.json` 对应Activity的 `implementations` 选择确切 `kind: skill`、name/version/source/digest，并按真实 `execution_path` 读取独立Activity Skill及其支持文件。Workflow清单必须与各Activity冻结绑定完全一致；不能再把整流程业务Skill路径当成每个Activity方法。最新部署副本或本机Codex链接不能代替本run冻结字节，缺绑定或原件即阻断。

执行前确认 workflow_key 为 `douyin_lead_outreach`，实际公司、line、profile、serial、run_id、attempt、source_run（适用时）、执行权、截止时间及锁/租约均与冻结事实一致。保持原 Activity Commander、定义ACK、原件及PG独立读回；不改现场代码、不换账号、不扩大预算或输入范围。

本次只组织冻结Workflow及其明确Activity；执行者使用当前提供的独立Activity Skill和获授权工具，不要求先制造Code失败或调用旧handler。接手不能重跑整流程、伪造旧broker请求、并发接管活run或绕过源/身份/资源权限；失败与未知保留原件。

实发只处理104 canonical ready队列的已批准触达与写回。保持原prepared、一次发送、全池去重、账号及原生目标身份、批准正文、风险和ratecaps；暂停未解除不发送。已发送或结果未知先按原状态机读回，不重复POST、不释放prepared重发，不用裸private-message-send或旧outreach-tick代替正式入口。

普通 `company_queue` 入口只读筛选，不领取、不发送、不写单；单条授权验收须显式 `LEADGEN_OUTREACH_MODE=exact` 并提供私有 `LEADGEN_OUTREACH_SCOPE_FILE`，按 workspace.platform 冻结原订单、comment 及来源。notion 固定 PG outbox.id，feishu 另核原飞书记录。旧入口不支持该身份时停止，不代填。精确输入缺失或不符不得退回普通队列。

只读选单的检查量、候选或未选原因记入 `summary`，候选不构成发送授权。实发预检完成后，逐项核对本轮原件与 `outputs.Device` 的 `online/call_state/lock_holder`、`outputs.Account` 的 `logged_in` 和 `outputs.Run` 的 `run_tag/profile/serial`。派单信息不能证明在线、登录或持锁。预检未完成、缺字段或缺原件时，已核事实与缺项仅作证据，空对象、候选或残缺的 `preflight` 不进 deliveries，不进入发送。保留占用回执，按实际占用收尾。

交接只报告实际运行、逐活动/Step核验、清理及业务读回；代码退出0、合同可加载或 planned登记均不等于业务PASS。未知外部副作用先取合法读回，不能补造证据或重放动作。

陪跑者只根据真实事件提供指导或停止建议，不代替执行者操作、不批准发送、不改状态。执行权限、截止、停止事实由原运行机制管理；验收交给独立通用Checker，指导或abort请求本身不是已停止证明。

## 方法升级

通用底座 1.0 的无头入口由主 Codex 加载 104 的 Workflow Skill，并按其中的冻结索引委派各项 Activity Skill。本陪跑 Skill 只供声明使用 Commander 接手的运行。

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
