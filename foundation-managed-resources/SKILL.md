---
name: foundation-managed-resources
description: "在通用底座召起的无头 Codex 中发现本次运行的受管资源，通过宿主业务套接字读取或写入记录，或采集可核验的 Android 控件树和截图。"
---

# 使用通用底座的受管资源

沿本次 Workflow 和 Activity Skill 执行。读取 `workflow-run-input.json` 里的任务、运行、设备分配和截止时间。需要访问受管记录、公司配置或可信设备原件时，先发现当前运行可用的接口。

## 发现资源

使用进程环境里的 `FOUNDATION_BUSINESS_SOCKET`。通过 Unix 套接字向 `/business` 提交 JSON。`describe` 的 `input` 是空对象。

```bash
curl --silent --show-error --fail-with-body --unix-socket "$FOUNDATION_BUSINESS_SOCKET" \
  --header 'Content-Type: application/json' \
  --data-binary '{"operation":"describe","input":{}}' \
  http://localhost/business
```

HTTP 200 返回顶层 `protocol: "foundation-business-capabilities/v1"` 和 `operations`。只有当前运行已获得的操作出现在 `operations`。把子 Agent 实际需要的描述随本项输入交接。

- `record_read`、`record_insert`、`record_update` 的条目按 `record_resource` 找资源，再读 `stores` 里的 `payload_keys`、`key`、`fields` 和可选的 `expected_fields`。请求形如 `{"operation":"record_read","input":{"record_resource":"描述中的资源名","payload":{}}}`。按描述填 `payload`，多存储资源按描述选择 `store`。条件更新前读回同键原行，按 `expected_fields` 填 `expected`。写入后核对 `inserted` 或 `updated`，再读回同一记录及本轮归属与目标字段。返回 `false` 时保留实际冲突或已有行。
- 有 `company_snapshot` 时传 `input: {}`。`fields` 描述返回范围，使用返回的公司配置核对本单冻结身份。所需操作或资源缺失时把具体缺项交回主 Agent。

## 取得可核验的设备原件

先沿本轮设备分配和当前持有的共享设备租约，用控件树判断当前页面。树缺少完成当前操作所需的信息时，看同一页面截图。每次页面变化后重新观察。需要把当前页面原件绑定到业务记录时，在同一页面调用宿主捕获。原件应对应这次实际看到的对象和状态。

```bash
curl --silent --show-error --fail-with-body --unix-socket "$FOUNDATION_BUSINESS_SOCKET" \
  --header 'Content-Type: application/json' \
  --data-binary '{"operation":"capture_adb_original","input":{"format":"xml"}}' \
  http://localhost/business
```

`format` 只用 `xml`（当下控件树）或 `png`（当下截图）。宿主按本单分配取设备并核验当前租约，调用方只传 `format`。HTTP 200 回执在顶层返回 `reference`、`format`、`sha256`、`started_at_ms`、`captured_at_ms` 和 `path`。用 `path` 打开本次返回的原件副本。有原件要求的记录写入按描述提交 `evidence: {"reference":"原回执引用","format":"原回执格式"}`。只提交原回执的引用和格式。保留完整回执用于交接，以其引用和摘要核验写后记录。

## 处理结果

HTTP 400 表示请求无效，按实际错误和接口描述核对。403 表示运行归属校验未通过，检查原运行和设备租约。503、连接中断或超时无回执都按执行结果未知处理。写入或设备操作的结果未知时，先读回同一动作或目标状态，再按原任务决定是否继续。工具回执和写后读回都齐备时，才把对应业务交件交给主 Agent。
