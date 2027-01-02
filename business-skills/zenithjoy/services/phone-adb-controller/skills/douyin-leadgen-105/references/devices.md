# 委派前核冻结设备及双锁，缺一不触机

主 Agent 从 Worker 冻结的 `workflow-run-input.json` 核对本单 Task、run、宿主、租户与受管分配的物理设备、profile、ADB 端口和 serial。核实 `lease_management` 为 `local=worker`、`central=caller` 时，主 Agent 就是中央租约调用方。主 Agent 通过 Worker 受管入口申请和归还本地锁，由 Worker 续期。身份、分工或授权期限缺失或不符时停止，不操作手机。

领锁前只查宿主受管配置，核实本轮分配可用的受管导航入口及只读动作范围，不探测设备。只用宿主已授权的原生操作机制。入口缺失、权限不明或设备不符时不申请锁、不委派、不操作手机，保留水位交 `needs_review`。

先用 `GET /api/brain/device-locks` 查该设备。确认空闲且本轮无未决申请时，用冻结的 `cleanup_deadline_ms` 减当前毫秒时间，除以 60000 向上取整，作为整数 `ttl_minutes`。业务已截止、剩余时间非正或租期超出授权时不申请。

主 Agent 调用 `POST /api/brain/device-locks/acquire`，显式传 `ttl_minutes`、冻结的物理 `device_name`、本任务 UUID 作为 `locked_by`，附 `task_id`、`run_id`、`host` 供审计。保存取得回执，独立读回设备、owner、原 `lease_version` 和有效期，核实 `expires_at` 不早于清理截止，覆盖操作和收尾。已有锁只凭本轮原回执与当前状态一致沿用。他人持有时合并待查窗口，不抢占。结果未知只查原请求，不补领。缺证、版本变化或期限不足时不委派，已取得的锁仍进入收尾。

中央租约确认后，主 Agent 核实同一宿主的受管入口、原锁路径和冻结的 `profile`，用 `lock-status` 查本机锁。确认空闲且本轮未申请过时，在同一 `profile` 执行 `lock-acquire-new`，owner 为 `registered-<run_id>`，保存取得回执。已有本轮锁只凭原回执沿用。申请结果未知只查原请求，不补领。入口不明、他人占用、过期或缺证时不委派，转收尾。

再用 `lock-status` 独立读回同一路径、profile 和本轮 owner，确认 `lock=held`、`stale=false`、`age < ttl`。委派和补读前重新核验发送凭据与授权，核实 Worker 续期、双锁归属和有效期，中央版本仍与原回执一致，业务未截止，任一不符即停。
