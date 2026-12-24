---
name: douyin-leadgen-105
description: 组织抖音私信回访，核对触达后回复、拒收与有效留资。
metadata:
  version: 0.2.1
  validation: awaiting-real-run
  document_role: workflow-index
  support_files:
    - services/phone-adb-controller/skills/douyin-leadgen-105/references/activity-methods.json
---

# 105 抖音私信回访

部门负责人每半小时发起一次。主 Agent 核对本单企业、账号、设备、授权会话范围与上次确认水位。任务缺失来源时报告未接入，不报零。禁止主动发信、加好友或修改客户状态。

## 委派前核对设备

主 Agent 从 Worker 冻结的 `workflow-run-input.json` 核对本单 Task、run、宿主、租户与受管分配的物理设备、profile、ADB 端口和 serial。核实 `lease_management` 为 `local=worker`、`central=caller` 时，主 Agent 就是中央租约调用方。本地锁只由 Worker 管理。身份、分工或授权期限缺失或不符时停止，不操作手机。

先用 `GET /api/brain/device-locks` 查该设备。确认空闲且本轮无未决申请时，用冻结的 `cleanup_deadline_ms` 减当前毫秒时间，除以 60000 向上取整，作为整数 `ttl_minutes`。业务已截止、剩余时间非正或租期超出授权时不申请。

主 Agent 调用 `POST /api/brain/device-locks/acquire`，显式传 `ttl_minutes`、冻结的物理 `device_name`、本任务 UUID 作为 `locked_by`，附 `task_id`、`run_id`、`host` 供审计。保存取得回执，独立读回设备、owner、原 `lease_version` 和有效期，核实 `expires_at` 不早于清理截止，覆盖操作和收尾。已有锁只凭本轮原回执与当前状态一致沿用。他人持有时合并待查窗口，不抢占。结果未知只查原请求，不补领。缺证、版本变化或期限不足时不委派，已取得的锁仍进入收尾。

确认 Worker 本地锁归本轮后，主 Agent 按 references/activity-methods.json 召唤子 Agent，交冻结身份、中央取得回执及双锁读回引用和截止时间，现场执行一次只读 review。不调用自写业务脚本。遇到缺页，先复核双锁和剩余时间，再带原水位和缺页范围让子 Agent 补读，不重复统计。

## 收尾

成功、中止或未委派均核对动作终态和 Worker 本地锁回执。有在途动作、结果未知或本地归还未确认时保留保护并报告未决。确认本地锁已释放或从未取得后，只对本轮确实取得且当前设备、owner 和版本仍匹配的中央锁，由主 Agent 调用 `POST /api/brain/device-locks/release`，传原 `device_name`、原 `locked_by` 和原版本 `expected_lease_version`。保留释放回执，再独立读回中央状态核实原租约已解除。换主、换版、409 或结果未知只查证并报告，不追新版本、不按 owner 单独释放、不重发。

主 Agent 核对设备归还、实际覆盖、按原单版本去重的回复和留资、拒收与未归因。拒收优先通知负责人暂停相关触达，未收到停联回执不得宣称已生效。未接入、断档、未核销均不得标为完整统计。仅交脱敏摘要，原文及联系方式不得进入任务回执。
