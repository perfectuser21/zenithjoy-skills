# 中央开发技能回归 P-Stack

原单 2149164d-3338-455a-b0c7-fb7665fedcdf，原话「完全的 coding path 是 PSTACK，额外自建的直接删，一次性删完」。仅中央仓普通 PR 到 CI 和独立复核通过，等待三仓协调。禁止合并、发布、切换消费者或改保护。

基线 53d22bc 的候选登记会派发工作流，轮询读取额外签名，终态依赖两份验收记录。选择沿用原单 ship_candidate 的事实和证据，不再维护平行凭证。原负责人按固定 Shipping 核对独立验证者对实际补丁的结论、原生 CI、审查和基线。候选变更须重新核验。未合并只报告就绪。合并后核对真实目标分支及业务结果，缺证保留任务，失权停止。

- 前置检查已核对原单、租约、固定剧本、独立分支、仓库与开放 PR。
- 先用替身 GitHub 和 Brain 复现旧依赖，再验证无派发、无额外等待、失败拦截、候选重试、终态和交接。
- 候选、轮询、终态、技能说明分文件维护，共享字段由原负责人统一复核。用仓内 CI、独立验证与 PR 实际检查验收。
- 跨仓协调后由授权负责人把 Cecelia 的 `.skills-source.json`（cecelia）、Workspace 的 `.claude/skills/.skills-source.json`（coding）及 Toonflow 的 `skillsSource.json`（coding）更新到中央合并提交。分别通过仓内加载器、`scripts/ensure-coding-skills-source.sh` 和 `scripts/ensureCodingSkillsSource.sh` 还原校验。回退使用先前固定版本，历史执行沿用原发行。
