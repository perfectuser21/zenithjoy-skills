---
name: foundation-hash-challenge
version: 1.0.0
description: "验证通用底座能否从冻结输入启动主 Agent 和 Activity 子 Agent，交回可独立核验的随机摘要与线程回执。"
---

# 验证通用任务执行

读取启动指令提供的 `workflow-run-input.json`，其所在目录为本次冻结目录。本次目标是计算 `input.challenge` 原样 UTF-8 字节的 SHA-256，并把本次任务及执行证据交回。

1. 在当前工作区读取自己的 `CODEX_THREAD_ID`。用原生子 Agent 工具启动一个子 Agent（不复用主线程），请它读取冻结目录中 `.claude/skills/foundation-hash-challenge-digest/SKILL.md`，告知冻结输入和当前工作区的绝对路径。
2. 等子 Agent 返回，读回当前工作区的 `digest.json`，核对 task_id、run_id、challenge 和子线程身份。同一任务只需一个子 Agent。
3. 在当前工作区写入 `workflow-result.json`。字段为原始 `task_id`、`run_id`、`status`（成功为 `completed`）、中文 `summary` 和 `evidence`。摘要应包含实际 SHA-256；证据为 `[{"ref":"sha256:<实际摘要>"},{"ref":"parent:<主线程 UUID>"},{"ref":"child:<子线程 UUID>"}]`。读回确认证据齐全。失败时如实写失败和原因。
