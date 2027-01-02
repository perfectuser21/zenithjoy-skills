---
name: douyin-leadgen-105
description: 组织抖音私信回访，核对触达后回复、拒收与有效留资。
metadata:
  change_summary: "0.4.6 核对回访时间锚与窗口连续性"
  version: 0.4.6
  validation: awaiting-real-run
  document_role: workflow-index
  support_files:
    - services/phone-adb-controller/skills/douyin-leadgen-105/references/activity-methods.json
    - services/phone-adb-controller/skills/douyin-leadgen-105/references/inputs.md
    - services/phone-adb-controller/skills/douyin-leadgen-105/references/verification.md
    - services/phone-adb-controller/skills/douyin-leadgen-105/references/authorization.md
    - services/phone-adb-controller/skills/douyin-leadgen-105/references/devices.md
    - services/phone-adb-controller/skills/douyin-leadgen-105/references/cleanup.md
    - services/phone-adb-controller/skills/douyin-leadgen-105/references/receipt.md
---

# 105 抖音私信回访

主 Agent 只接本单 `douyin_inbox_review`，不加载 00 管理技能，不串跑其他工作流。限定原会话与时间窗，只委派 review。先核采样上界严格晚于已确认水位。缺页只补读缺段，不推进未核水位，不发送。覆盖不全、时间锚缺失或无法归属的会话不得交为零回复。核 verify_final 后按实交回。

普通交接按合同核对执行回执。关键点只认本次独立核验。FAIL 按差异退回原活动，已生效只修交件。UNKNOWN 定向补证，verifier_error 查核验环境。停住依赖，确认未执行且仍获准才从断点接管。更正后重新核验，仍未决就安全收尾。按既有协议交回 Brain。

部门负责人每半小时发起一次。主 Agent 核对本单企业、账号、设备、授权会话范围与上次确认水位。任务缺失来源时报告未接入，不报零。禁止主动发信、加好友或修改客户状态。

**主 Agent 核验与交接**

[分工时读取参数摘要](references/inputs.md)。

主 Agent 从本单冻结输入取参数。按原订单、账号、授权窗口与起始水位交只读回访结果和覆盖缺口。业务活动仅委派 review。派发前按索引逐项核对活动身份、路径、方法版本与实载摘要，缺失或不符停对应链。

仅并行无依赖的只读核对，按前序交件推进，设备动作和写入串行。普通步骤核字段和原件指针。

派发前按 `references/activity-methods.json` 的 `verification.instances` 与合同冻结业务顺序，在 `review` 后插入 `verify_final`。仅只读回访。review 后先由主 Agent 按下文安全收尾，再核最终状态。未获授权不得接触设备或补读，未委派不造交件。条件未命中不执行、不计成功。按实际结束分支核交件、未执行依据和副作用，不补造缺项。

[派发前核实独立核验绑定，每次核验按此交接](references/verification.md)。

可并查原发送凭据与授权窗口、上次水位。凭据通过后才按下文顺序领锁。每次操作锁前核本轮归属条件，接触设备前核双锁与范围。模糊目标不可点击。只读终点核原会话连续覆盖、本人来信、拒收、留资与版本归因，排除自动消息，核无发送、收藏或客户写入。缺页不报零，即使覆盖完整也不推进正式水位。收尾终点查双锁账。

结构检查不能放行。缺证或结果未知只查原件，保留成果和断点，停受影响链，安全收尾。

每条退出路径把脱敏结果、未决项、核验与收尾证据引用作为 Run Report 随既有回执交宿主入 Brain，核同单读回，未确认只查原回执，不增字段。收到明确用户纠正，或去重后同类错误至少发生两次独立事件时，交主管按 003 workflow-improvement 复盘整单。对照原件查各步实际入口、版本、重复调用和未复用原因。隔离演练故障，费用另列。同负载、角色和费率下旧新盲评，修订后正常复跑至少两次，另验未见整单。每次成功成本按含失败和重试的主子总费用除以独立验收成功数。缺费用或零成功不报降本，质量不降且成本严格下降才提请人工审核推广。

## 领锁前核验发送凭据

[领锁前逐项核对发送凭据、授权有效期、confirmed_watermark 与 sample_until，未通过不申请锁](references/authorization.md)。

## 委派前核对设备

[委派前核冻结设备及双锁，缺一不触机](references/devices.md)。

主 Agent 按 references/activity-methods.json 召唤子 Agent，交受管导航上下文（宿主入口、设备绑定和只读动作范围）、冻结范围、本单授权及绑定依据、发送凭据的受控引用、冻结身份、双锁取得回执及双锁读回引用和截止时间，现场执行一次只读 review，只拟答、不发送。不调用自写业务脚本。误触或动作未决直接收尾。遇到缺页，先复核双锁和剩余时间，再带原水位和缺页范围让子 Agent 补读，不重复统计。

## 收尾

[所有退出路径核归还、覆盖与未决](references/cleanup.md)。

## 交付回执

[交回前核对只读结果和回执样例](references/receipt.md)。
