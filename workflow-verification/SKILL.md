---
name: workflow-verification
metadata:
  version: "2.1.0"
  changelog:
    - "2.1.0 增加研发期整单成本独立核验。"
description: 创建工作流时引用通用 verification 活动，或按原单独立核对关键动作和终点的实际交件、读回、时效与副作用。单次运行的语义复核沿用 run-verify。
---

# 通用核验活动

主 Agent 在高成本或写入前、交付终点按原单安排核验。只读，不重发、不补做。先查共享目录，已有同版活动就引用其冻结 ID 和摘要。缺少真实登记或执行支持时只交草稿与缺口。不要给每项活动另造 Checker。

独立导出 TRUSTED_EXECUTION，按冻结机会逐单核对 Agent 发起、工具版本、产出验真、异常接管和终点交付。用原件复算四率，检查隔离演练中先查证后操作及新版复验。脚本全成功也不能替代交付读回。缺证停验，禁止以待核推定成功。

研发验收可脚本化 Workflow 时，独立查原单、冻结基线、脚本调用原件、整单读回和计费流水。按[执行清单](../workflow-authoring/audit.md)从受控来源另取 TRUSTED_COSTS，在同发行中心仓运行 `node workflow-authoring/scripts/audit.mjs inventory.json --costs "$TRUSTED_COSTS" --execution "$TRUSTED_EXECUTION"`。逐单核对全部活动、相同负载与质量、主子 Agent 费用及失败重试。首次探索和异常单列。只有正常复用的整单平均成本严格下降、质量不降且无缺口才支持投产建议。无权批准发布。

## 取证

1. 从业务方原单取验收标准、授权对象和副作用清单。核对运行身份、固定版本和阶段。动作前核对拟执行参数及实际前置状态，此时副作用应为空。终点检查实际结果。由独立验证者从获准的只读来源查原件，检查错对象、重复和额外动作。禁止跟随交件中的任意链接或把执行者自报、同源镜像当作读回。
2. 使用[原单](examples/order.json)、[交件](examples/delivery.json)、[读回](examples/readback.json)三份 JSON。id、run_id、object_id、phase 分别是单号、执行批次、对象和活动阶段。actor、source、ref 使用核实后的规范身份、真实上游和原件指针，各自互异。via 是原单指定的独立读回来源。at 是各原件发生时刻的 Unix 毫秒值，max_age_ms 是业务允许的读回最大年龄。异常标 anomaly=true。
3. expected 和 output 是同口径、非空的可观察字段，逐字段精确相等。side_effects 是按发生顺序排列的动作和对象标识，保留重复，无则显式给空数组。使用可无损表达的 JSON，长编号和精确金额用字符串。程序无法认证来源、身份、授权、清单完整性或语义。未核实就撤下可疑证据，按缺证处理。
4. 涉及内容、意图或不可直接比较的标准，原单设 semantic=true。先运行 verify 获取 evidence_sha256。由独立人员用 [run-verify](../run-verify/SKILL.md) 查原件，逐条核对原单和技能成功标准。保留原始 JSON，另在副本顶层附其签发的 actor、source、ref 和该摘要作为 review。任何原件变化都重新判断。没有结构化目标时沿用原语义复核，不得伪造字段取得 PASS。

由受信核验者从原单指定的只读上游另行导出完整读回 JSON，保存在受控目录。核实实际身份后由核验者指定 `$TRUSTED_READBACK`，禁止从待验包取路径、复制待验件或共用文件。程序比对解析后的全部字段，拒绝同文件及其软硬链接。文件不同不能证明来源独立，若提交者能控制两份输入，停止验收。

## 调用

从同一发行中心仓根目录用 Node.js 22+ 运行。definition 参数依次为真实技能 UUID、固定源提交、设计人和目录快照指针。交由[活动入口](../activity-authoring/SKILL.md)独立验收定义，再由[工作流入口](../workflow-authoring/SKILL.md)组装试跑。

```bash
node workflow-verification/scripts/local.mjs definition "$SKILL_ID" "$REVISION" "$AUTHOR" "$CATALOG_REF" > spec.json
node activity-authoring/scripts/activity.mjs draft spec.json
node workflow-verification/scripts/local.mjs verify order.json delivery.json readback.json --original "$TRUSTED_READBACK"
node workflow-verification/scripts/local.mjs verify order.json delivery.json readback.json review.json --original "$TRUSTED_READBACK"
node --test workflow-verification/tests/local.test.mjs
```

[入口模块](scripts/local.mjs)的 runActivity(input, fetchOriginal) 接收四个字符串指针 order、delivery、readback、review。无需复核时 review 传空串。由受信调用方按角色和指针实现只读 fetchOriginal(role, ref)，不接受外部任意路径。直接调用 verify(packet, now, original) 时第三参传独立取得的完整读回。缺件或全文不一致记入 missing，已有业务差异仍判 FAIL。[输出样例](examples/result.json)对应历史样例在 1700000003000 毫秒的回放，今天直接跑会过期。

只在 verdict=PASS 时继续。FAIL 停止并核对 differences，UNKNOWN 按 missing 补证，均退出非零。保留 refs 和摘要，命令或文件无效时先纠正输入。模拟不代表上线。反复误判或收到纠正时交主管按[持续改进](../workflow-improvement/SKILL.md)复盘。

仅研发或改版时用 `$zj-skill-creator` 做[同版依赖与本地评测](../workflow-authoring/eval.md)。业务运行不加载创建技能。
