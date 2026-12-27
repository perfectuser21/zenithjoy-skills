---
name: engine-ship
version: 19.3.0
updated: 2026-12-27
description: 登记并读回原任务的 PR 候选、事实与验收证据。
trigger: /dev 候选登记
changelog:
  - "19.3.0: 直接引用独立验收原件，自动计算本地摘要。"
  - "19.2.0: 冻结前逐份核对基线报告和验收项。"
  - "19.1.0: 支持按任务和分支登记候选，兼容旧交付标记。"
---

所有输出使用简体中文。按同发行 `dev` 的原版剧本和目标仓现行门禁验收。这里只登记已开 PR 的原单候选。

## 候选证据

在仓库外准备 JSON，按实填写，不含凭据或原始日志。

- `facts` 为非空事实字符串数组。`evidence` 为非空对象数组，每项含 `path`、`sha256`、`command`、`result` 四个非空字符串。填实际命令与结果。脚本核对本地绝对路径文件的 SHA256，HTTPS 地址只校验格式。
- `dod_evidence` 将已验收的原单 `acceptance` 原文映射到上述本地原件路径或其摘要。只记事实可传 `{}`。同 PR、同 HEAD 可追加，不能替换已有绑定。合并后才可验收的项交 `engine-pr-watchdog`。
- 按 Shipping 核对 PR 独立结论，复用核验者交回的原件。本地报告证据另填 `verifier`（未参与编写且不同于 actor）和完整 `head_sha`，`result` 仅 `PASS` 或 `PASS+NOTES` 算通过。保留建单基线。`base_sha` 填实际对照的 PR 基线，须与 HEAD 不同。冻结前将每份带基线报告的摘要绑定到它实际验证的验收项。没有对应项时先补做验收，禁止借用其他判据或替换原绑定。

## 登记并读回

在干净的候选工作树执行。`LOADED_SKILL_MD` 填实际加载的本技能绝对路径。沿用原单 Brain 根地址（默认 `http://localhost:5221`），测试只用隔离的本机端口。

```bash
# engine-ship candidate receipt
LOADED_SKILL_MD='<本次实际加载的SKILL.md绝对路径>'
if ! SHIP_HELPER=$(python3 - "$LOADED_SKILL_MD" <<'PYTHON'
from pathlib import Path
import re
import sys
try:
    loaded = Path(sys.argv[1])
    if not loaded.is_absolute():
        raise ValueError('必须给实际加载Skill绝对路径')
    skill = loaded.resolve(strict=True)
    parts = skill.read_text(encoding='utf-8').split('---', 2)
    if (skill.name != 'SKILL.md' or skill.parent.name != 'engine-ship'
            or len(parts) != 3 or parts[0].strip()
            or re.findall(r'^name:\s*(.+?)\s*$', parts[1], re.M) != ['engine-ship']
            or re.findall(r'^version:\s*(.+?)\s*$', parts[1], re.M) != ['19.3.0']):
        raise ValueError('Skill身份或版本不符')
    helper = skill.parent / 'scripts/record-candidate.py'
    if not helper.is_file() or helper.resolve(strict=True) != helper:
        raise ValueError('同release helper缺失或物理路径越界')
    print(helper)
except (OSError, ValueError):
    sys.exit(12)
PYTHON
); then
  echo 'SHIP_UNKNOWN: 无法确认实际加载Skill的同release helper' >&2
  exit 12
fi
python3 "$SHIP_HELPER" \
  --loaded-skill "$LOADED_SKILL_MD" \
  --task-id '<Task UUID>' --repo '<owner/repo>' --pr '<PR号>' \
  --head '<当前候选完整HEAD>' --actor '<执行者>' \
  --facts-file '<事实证据JSON绝对路径>' --dev-mode '<本仓.dev-mode绝对路径>' \
  --brain-url '<Brain API根地址>'
```

使用当前工作树根目录的 `.dev-mode` 或 `.dev-mode.<分支>`。每行一个字段，`task_id` 填原单规范 UUID，`branch` 填当前 Git 分支，命名遵守目标仓规则。含斜杠的分支使用根目录的 `.dev-mode`。无阶段标记时，脚本核对原单仓库、分支、认领人及冻结选择，并确认 Git origin、当前分支和提交与同仓开放 PR 一致。原单只记仓库短名时，以原单 `base_repo` 为准，未提供时仅接受团队 `perfectuser21` 下的同名仓库。读回 `result.ship_candidate` 后复核标记，保持原文不变。旧标记保留唯一的 `step_4_ship`，读回成功后仅把 pending 改为 done。重试沿用同一候选，原单仍为 in_progress，交回原负责人看护。

返回 12 时保留现场，先读回原单和 PR，已关闭或已合并则核实终态。
