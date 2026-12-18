---
name: douyin-leadgen-105
description: 组织抖音私信回访，核对触达后回复、拒收与有效留资。
metadata:
  version: 0.2.0
  validation: awaiting-real-run
  document_role: workflow-index
  support_files:
    - services/phone-adb-controller/skills/douyin-leadgen-105/references/activity-methods.json
---

# 105 抖音私信回访

部门负责人每半小时发起一次。主 Agent 核对本单企业、账号、设备、授权会话范围与上次确认水位。任务缺失来源时报告未接入，不报零。禁止主动发信、加好友或修改客户状态。

按 references/activity-methods.json 召唤子 Agent 现场执行一次 review，只读核查消息。不调用自写业务脚本。设备忙时合并待查窗口。遇到缺页，主 Agent 带原水位和缺页范围让子 Agent 补读，不重复统计。身份不符时停止操作。

主 Agent 核对设备归还、实际覆盖、按原单版本去重的回复和留资、拒收与未归因。拒收优先通知负责人暂停相关触达，未收到停联回执不得宣称已生效。未接入、断档、未核销均不得标为完整统计。仅交脱敏摘要，原文及联系方式不得进入任务回执。
