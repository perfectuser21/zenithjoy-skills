---
name: foundation-hash-challenge
version: 1.0.1
description: "验证通用底座能否从冻结输入启动主 Agent 和 Activity 子 Agent，交回可独立核验的随机摘要与线程回执。"
---

# 验证通用任务执行

读取启动指令提供的 `workflow-run-input.json`，其所在目录为本次冻结目录。本次目标是计算 `input.challenge` 原样 UTF-8 字节的 SHA-256，并把本次任务及执行证据交回。

1. 在当前工作区读取自己的 `CODEX_THREAD_ID`。用原生子 Agent 工具启动一个子 Agent，明确设置 `fork_context: false`。请它读取冻结目录中 `.claude/skills/foundation-hash-challenge-digest/SKILL.md`，告知冻结输入和当前工作区的绝对路径。
2. 使用 Codex 的原生等待工具（如 `wait_agent`）等待所启动的子 Agent，取得该子线程的完成回执。随后读回当前工作区的 `digest.json`，核对 task_id、run_id、challenge 和子线程身份。单独轮询文件不能证明子 Agent 已完成；缺少原生回执时报告未验收。同一任务只需一个子 Agent。
3. 在当前工作区写入 `workflow-result.json`。字段为原始 `task_id`、`run_id`、`status`（成功为 `completed`）、中文 `summary`、`evidence` 和 `deliveries`。成功时在 `summary` 显示实际 SHA-256，证据为 `[{"ref":"sha256:<实际摘要>"},{"ref":"parent:<主线程 UUID>"},{"ref":"child:<子线程 UUID>"}]`，`deliveries` 为 `[{"activity_key":"digest","outputs":{"sha256":"<实际摘要>","child_thread_id":"<子线程 UUID>"}}]`。读回核对。失败时如实写原因，并把未完成的交件留空。
