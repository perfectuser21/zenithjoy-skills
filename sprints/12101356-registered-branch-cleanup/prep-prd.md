# Bug PrepPRD：登记仓合并后未回收本任务开发分支

## 症状

`engine-pr-watchdog/scripts/record-terminal.py` 只识别 Workspace 与 Toonflow 两种固定受管 checkout。登记产品仓的 PR 即使完成独立验签、CI、审查并真实合并，终态记录器也不会进入开发分支回收路径。

## 根因假设

`managed_clone_root` 用固定 `PRODUCT_CHECKOUTS` 白名单和固定两层目录判断受管仓，未识别 Brain 签发的 `registered-products/<owner>/<repo>/<task>/<run>/repository` checkout，也没有把任务的 `current_run_id` 纳入受管路径身份校验。

## 关联上下文

- 相关能力：skill_distribution 登记仓交付终态
- 相关 Issue：Brain Task `8ec634f4-58b6-497e-925f-a235173aee9d`
- 相关历史决策：`ea59fde7-9241-43ef-a659-5eeece8ea797`，全部仓库统一使用 P-Stack 完成 PR 跟进、合并与结果验证

## 修法

扩展终态记录器的受管 checkout 身份解析：从登记仓真实路径、任务 ID、运行 ID、仓库 owner/name 与 GitHub 真实默认分支共同确认本次 checkout。继续复用现有精确候选、squash tree、干净工作树、单 worktree 与原子 `update-ref` 回收逻辑。任何身份或验收不一致均保留现场。

## Regression Test 计划

在真实临时 Git 仓上新增登记仓布局用例。先证明当前代码在合并完成后仍保留 `cp-*` 分支；修复后证明只删除精确候选分支，并覆盖错误运行、错误仓、未合并或待验签状态均保留。

## 验收标准

- [ ] failing test 先 commit（commit-1）
- [ ] 修复代码让 test 变绿（commit-2）
- [ ] 已为本 bug 配 proven-to-fire 守卫（亲眼看它报红过一次）
- [ ] 独立 QA 签名、本仓 CI 与审查未就绪时保持原任务继续跟进且不回收分支
- [ ] 合并后核对真实默认分支，只回收同一任务、运行、仓库、PR、基线与候选的开发分支并读回
- [ ] 不相关仓库、任务、运行和未合并分支保留
- [ ] CI 全绿

