---
name: skill-creator
description: 为 ZenithJoy 团队创建、修改、评测或打包中心仓技能，优化 Codex 触发描述，组织基线对照和独立盲评。仅运行现有业务技能时不加载。
---

团队研发先按[研发场景](../workflow-authoring/cycle.md#研发场景)选路，已有计划沿用原单。

# 团队技能研发

团队技能创建后、优化前后调用[同版评估入口](../workflow-authoring/cycle.md)。只评现状用操作 002。

在 Codex 用 `$zj-skill-creator`。以简体中文交付。先核实用户目标、权限、输入、成功判据和已有证据，从缺项继续。仓库改动走团队 `/dev`，沿用原单。只在 perfectuser21/zenithjoy-skills 的独立工作树和任务分支维护源码。业务实现留在业务仓。

## 起草

先查重。沉淀已跑通的方法时按[技能提炼](../skill-distill/SKILL.md)划分边界。新建时在中心工作树绝对路径下运行 `bash skill-creator/scripts/create-skill.sh <name> <description> [simple|complex]`。更新时直接改原目录。用 description 写清用户意图和不触发边界，正文只留执行决策、输入输出、证据与异常恢复。相对路径从本技能源码解析，长资料按需引用。

从真实请求和最终交件倒推正文。把必须成立的事实与每单会变的参数分开。可撤销的整理任务给输入、结果和一个反例即可，允许执行者选方法。涉及写入或难以恢复时，写清如何核对对象和权限、何时停手、去哪里读回成功证据。

创建时先从正常样例中标出可重复验证的固定动作。按输入、权限、版本和回执查重共享能力与包内入口，适用就调用。缺口在首次交付补齐参数化脚本和回归。纯判断和首次探索留给 Agent。涉及流程时沿用[冻结机会](../workflow-authoring/audit.md)，禁止事后改成手工步骤。

例如采集 1 条和 20 条共用去重入口，只换数量。Agent 核对对象并发起调用，按返回的唯一编号、游标、停止原因和原件核实交件。游标重复就接管，保留已采编号。写入断线先查原回执，未知就停，已生效只读回。确认未生效且授权有效才补缺，按原判据复验。

管理技能改版沿用 001 冻结的对照，按[回执复用](../workflow-verification/SKILL.md#回执复用)核对已有结果。以下验证只补缺项，将独立执行、评分原件与版本一并交[研发评估](../skill-evaluator/SKILL.md)汇总。

## 验证

按影响选择验证。纯结构变更用实际分发、解析和正反例验证。判断或行为变化执行下列对照，触发描述变化才测触发，涉及设备才做 RPA 评测。保留原单硬门禁和独立验收。

1. 先冻结自然请求、正常与历史失败样例、可观察结果和判据。结构改动先让回归在基线失败。用相同脱敏输入在干净目录分别运行候选和旧版（新建时用无技能基线），让未参与编写的执行者只看自然请求、必要素材和本轮可用工具，从头交件，隐藏评分细则、参考答案和另一版本。检查实际交件、原始回执、缺依赖、异常和恢复，结果未知先读回。
2. 先核对权限、交件正确性和必需回执，硬条件失败或缺证不能靠文风等偏好分抵消。每轮在仓外按 `eval-N/{with_skill,without_skill}/run-1/` 保存 outputs、执行记录和耗时。按[数据格式](references/schemas.md)交给未参与编写的[独立评分者](agents/grader.md)逐条核验证据，保存 grading.json。盲评时随机隐藏版本和文件线索，交[比较者](agents/comparator.md)判定。两份均未达标时记录双方缺口，不选赢家。有胜方再揭盲交[分析者](agents/analyzer.md)定位差异。无法独立验证时注明缺口。
3. 在 skill-creator 目录运行 `python3 -m scripts.aggregate_benchmark <轮次目录>`，用 `python3 eval-viewer/generate_review.py <轮次目录> --static <报告路径>` 复核原件。记录通过数、总数、失败原因和反馈，从失败轨迹找出判断错在哪一步，换一组参数或相近意图检验修正，避免逐句追加例外。重跑旧例后，用从未参与调参的样例做最终验证。用过结果来改稿的样例转入开发集，另留新例。仅当冻结计划要求时运行[四项本地评测](../workflow-authoring/eval.md)。

### RPA 技能评测

给每步写明要辨认的事实、必须保留的原件和最小回显。用同一批脱敏页面对照原树、候选编号和截图补证，覆盖目标缺失、同名、换页和写后断线。固定模型比较上下文，再固定输入比较角色组合。记录每次成功成本（含失败、重试和主子 Agent 的总费用除以独立验收成功数，零成功时未定义）、耗时、误操作与漏证。回放和真实执行分开报告。候选须通过整单回归，别把局部通过率当成整单保证。 合并只读检查时仍须保留逐动作回执；总退出码不能证明每个动作成功。

## 触发与迭代

沿用当前获授权的 Codex 订阅，不选择或切换账号，拒绝 API 登录。在源码 skill-creator 目录用脱敏样例执行。成对选取用词相近、交件不同的请求，检查误触和漏触。输入 JSON 如 `[{"query":"帮团队改写中心仓的订单整理技能","should_trigger":true},{"query":"用中心仓的订单整理技能处理这批订单","should_trigger":false}]`。

```bash
python3 -m scripts.run_eval --skill-path . --eval-set "$CASES"
python3 -m scripts.run_loop --skill-path . --eval-set "$CASES" --model "$MODEL" --report none --results-dir "$OUT"
```

替换 `.` 可测其他技能。Codex 在临时仓只选择技能。只有已完成的命令读回含随机标识的候选全文才计触发。模型自报无效。失败、超时或断流须补测。该探针只测引导选择，不能证明自然触发率或任务成功。迭代只提议描述，复核误触和漏触后再改源文件。

## 交付

在根 CHANGELOG.md 记录变更，核验 frontmatter、相对引用和原仓 CI。打包前替换默认步骤和未完成的 TODO，确认正文引用的本地脚本随包提供。需要打包时在 skill-creator 目录用装有 PyYAML 的 Python 运行 `python3 -m scripts.package_skill <源码目录> <输出目录>`。上架前按[合同评审](../contract-reviewer/SKILL.md)处理致命问题。按原单走独立验收、PR 和主线读回。

创建、评测和合并均不自动安装、登记或发布。另获安装授权时，`bash skill-creator/scripts/register-skill.sh core skill-creator "" "$PWD/skill-creator"` 在 ~/.agents/skills/zj-skill-creator 生成只引用原文的入口，保留系统 skill-creator。保持被引用的源目录有效，回收工作树前按分发流程切换到持久版本。消费者另按授权更新固定版本，验证还原，不提交生成正文。
