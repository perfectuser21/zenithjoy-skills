---
name: engine-worktree
version: 16.1.2
updated: 2026-12-05
description: Cecelia /dev 接力链 1/2。确保工作在独立 git worktree 的 cp-* 分支（GP锚定闭环刀6b：经 GP_ANCHOR env 把锚写进 .dev-mode）。用于自主接力执行（Superpowers using-git-worktrees 是交互式的）。
trigger: /dev 为当前开发任务准备独立工作树
---

> **CRITICAL LANGUAGE RULE**: 所有输出简体中文。

## 运行

```bash
# GP_ANCHOR = PrepPRD「GP-Anchor 声明」段拍板的锚（三形态：<line>/<gp>#stepN、
# <line>/<gp> keep-green、none(infra|docs|config|backlog)）。
# branch-protect v31（GP锚定闭环刀6）起 .dev-mode 无合法 gp_anchor 会在首次 Write/Edit
# 被硬拦——不传 GP_ANCHOR 也能建 worktree，但写码前必须补锚（报错自带指引）。
GP_ANCHOR="<PrepPRD拍板的锚>" bash scripts/dev/worktree/worktree-manage.sh init-or-check "$TASK_NAME"
```

该子命令：
- 已在 worktree → 补齐 `.dev-lock.<branch>`（含 session_id + owner_session），自检通过
- 在主仓库 → `worktree add` 创 cp-* 分支 + 新 worktree + 写 .dev-lock，**echo 出 worktree 路径**。脚本是子进程，**无法 cd 调用方进程的 cwd**——cd 是调用方（你）的责任。

> ⚠️ **必须 cd**：脚本在主仓库创建 worktree 后只能打印路径，不会（也不能）把你带进去。**收到路径后你必须 `cd <worktree_path>`，后续所有操作（含 git checkout/commit/push）都在该 worktree 内进行**。绝不在主仓库 checkout cp-* 分支开发——会与其它任务争用主仓库工作目录、踩踏 git 状态（Cecelia 的 main-repo-write-guard 拦截主仓写入，branch-protect 校验独立 worktree）。

## 完成标志

- `git rev-parse --git-dir` 含 `worktrees`
- 分支 `cp-*`
- `.dev-lock.<branch>` 存在且含 `owner_session`

---

## 回到当前开发任务

工作树检查通过后，把路径和已核实的分支交还给调用方 `/dev`。继续同一条 Brain Task，沿用该任务已登记的 claim。在 `result.coding_pathway_selection` 读取已选 PLAY 和来源版本，继续该 PLAY 的下一项尚未验收的步骤。

P-Stack 的 PLAY 定义见中央 `/dev` 固定的[上游版本](https://github.com/cursor/plugins/tree/2f87c854fe3e2fcda44ca86b46ede35aad3c46b7/pstack/skills/poteto-mode)。已登记来源的任务按原记录续跑。缺少 PLAY 记录时，由调用方按中央入口规则在当前任务解析并记录选择。后续执行仍须遵守仓库规定的 DevGate 和操作所需的真实授权。
