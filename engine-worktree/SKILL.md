---
name: engine-worktree
version: 17.1.0
updated: 2026-12-23
description: Cecelia /dev 使用独立的 cp-* 工作树，核对会话锁后继续原任务的 P-Stack 剧本。
trigger: /dev 为当前开发任务准备独立工作树
changelog:
  - "17.1.0: 按目标仓要求传递任务字段。"
  - "17.0.0: 从目标仓和原任务取得工作树锚点。"
  - "16.1.4: 用同一发行清单解析固定剧本版本。"
---

> **CRITICAL LANGUAGE RULE**: 所有输出简体中文。

## 运行

先核对原任务的执行权和目标仓当前的分支保护。仅在目标仓要求时，按其规则核实并传入任务字段。例如，要求锚点时通过环境变量 `GP_ANCHOR` 传入原任务的锚点。

```bash
bash scripts/dev/worktree/worktree-manage.sh init-or-check "$TASK_NAME"
```

在主仓运行时，脚本创建独立的 `cp-*` 工作树并打印路径。先 `cd` 到该路径，再执行后续操作。禁止在主仓切换到任务分支开发。

在已有工作树运行时，脚本补齐缺失的会话锁并检查分支。核对锁归属，不能接管其他会话的工作树。

## 完成标志

- `git rev-parse --git-dir` 含 `worktrees`
- 分支 `cp-*`
- `.dev-lock.<branch>` 存在且含 `owner_session`

---

## 回到当前开发任务

工作树检查通过后，把路径和已核实的分支交还给调用方 `/dev`。继续同一条 Brain Task，沿用该任务已登记的 claim。在 `result.coding_pathway_selection` 读取已选 PLAY 和来源版本，继续该 PLAY 的下一项尚未验收的步骤。

P-Stack 的 PLAY 定义见中央 `/dev` 固定的上游版本（见同发行的 `dev/pstack.lock.json`）。已登记来源的任务按原记录续跑。缺少 PLAY 记录时，由调用方按中央入口规则在当前任务解析并记录选择。后续执行仍须遵守目标仓的分支保护和操作所需的真实授权。
