# 技能维护源与业务仓引用

## 中央工作流候选包

在本仓根目录按 Workflow 选择已核对的完整提交。构建只读本仓的 Git 对象，目标目录必须尚未创建。浅克隆还须取回 `distribution/verification-source.json` 指定的 004 提交。

```bash
revision=$(git rev-parse HEAD)
out=$(mktemp -d)
python3 distribution/workflow_bundle.py douyin_video_discovery "$revision" "$out/101"
```

`distribution/workflows/<key>.json` 保存候选合同，输入结构取自 `runtime.input_schema`。方法版本来自 Skill 和活动索引，构建时解析共享活动、脚本和独立 004。主线检查通过后，Actions 保存按工作流分目录的候选包。包内 `bundle.json` 的 `built_not_registered` 只表示构建完成。

回退时选择原工作流已验收的包，按原摘要核对。历史包不随最新版重新绑定。正式来源登记、目标机观测和业务结果分别验收。已有 Workspace 固定版继续按原协议读取。

## 已有 Workspace 消费者

技能正文与纯参考资料只在此仓维护。`catalog.json` 按来源仓库记录原路径、中心路径、SHA-256 与来源版本；同名但不同内容的业务版本保留来源路径，不覆盖现有技能。

业务仓提交 `.skills-source.json`，固定本仓完整 commit 和 profile。业务原路径是被 Git 忽略的生成文件；加载器校验全部源文件后再还原，发现本地修改就拒绝覆盖。Windows 与部署使用普通文件，不依赖符号链接。

```bash
# 在业务仓运行；使用已有 Git 认证读取私有技能仓
python3 scripts/skills-source.py install
python3 scripts/skills-source.py verify
```

运行脚本、发布器、设备控制器及依赖业务目录的代码保留在业务仓，清单 `runtime_files` 逐项列出。技能的执行目录仍为 `execution_directory` 指定的业务仓原目录；直接从中心查看技能时，先还原并切换到该目录运行命令。

`retired-in-shared-catalog` 表示该名称已在共享技能目录退役。迁移只保存业务兼容版本，不重新注册、启用或自动安装为全局技能。现有 `_archive`、有效根技能与业务来源版本的合并应分别评审。

更新时先改本仓对应中心文件与清单校验和，验证后提交；再更新业务仓锁定的 commit。CI 用 `SKILLS_SOURCE_SSH_KEY` 只读 deploy key 拉取固定版本，不随 main 自动更新。禁止在业务生成文件上维护正文。

`retired_files` 精确记录已停止向业务仓物化的历史文件及其来源摘要；这些源文件保留并继续校验字节，不进入 `files` 安装清单。Cecelia 的 `/dev` 正文还原到 `.claude/skills/dev/SKILL.md`，使用当前中央 `dev/SKILL.md`，不再恢复旧 Engine/Quality 目录。

Workspace 的 Dependabot 拉取请求（仅 perfectuser21/zenithjoy-workspace、pull_request、dependabot[bot] 且没有 SSH 密钥）由复合动作先在运行器独立目录匿名获取公开技能仓的锁定提交。禁用凭据助手、重定向和全局 Git 配置。安装和校验成功后，后续步骤才能复用该目录。公开获取失败即停止。

原 SSH 加载器首次下载只使用明确的 `SKILLS_SOURCE_SSH_KEY` 文件身份，禁用交互和 ssh-agent，不回退到 HTTPS 或其他凭据。连接超时为 10 秒，单次 fetch 进程上限 35 秒；暂态连接故障或公钥认证拒绝在同一固定身份预算内最多尝试 3 次，间隔 1、2 秒，总 fetch 预算不超过 108 秒。每次请求始终使用同一个完整 commit、私钥临时文件及严格 host-key 校验。已缓存的固定对象仍可不带网络凭据本地还原。

私钥格式、host-key、仓库不存在与固定对象不存在属于永久错误，立即失败；重试耗尽仍输出原失败原因并非零退出。源 loader 校验、install 或 verify 失败不进入网络重试。`test_bootstrap_fetch.py` 以真实 bootstrap 子进程和真实临时 Git 对象覆盖这些边界，网络传输仅由本地 fixture 接管，不接触真实凭据。

首次 fetch 前诊断临时身份，只输出派生公钥的类型和 SHA256 fingerprint；不输出公钥、私钥或任何密钥正文片段。`ssh-keygen -y -P ''` 关闭标准输入且限时 5 秒；诊断不可用时仅报告固定提示，实际 fetch 与后续字节校验仍按原规则成功或失败。SSH 使用 `-F /dev/null`，不继承 runner 的用户配置。

Git SSH 命令文本保持常量；身份和 known-hosts 临时路径只经双引号环境变量传入。known-hosts 参数另按 OpenSSH 配置语法转义，含空格、单双引号、反引号或 `$()` 的临时目录不能改变执行代码。隔离测试经过真实 shell 和 `ssh -G` 配置解析，不访问网络。

## Toonflow 的只读分发

Toonflow 使用 `skillsSource.json` 和生成状态 `skillsSourceState.json`。维护脚本按固定
Git 提交检出中央源，并通过 Toonflow 的统一文件入口读取锁、状态和目标。中央程序读取标准
输入的产品快照及中央源，产品目录无需作为命令参数。

```bash
python3 /path/to/pinned/distribution/skills_source.py manifest --source /path/to/pinned --lock-name skillsSource.json < snapshot.json
python3 /path/to/pinned/distribution/skills_source.py plan --source /path/to/pinned --lock-name skillsSource.json < observed.json
```

- `manifest` 的标准输入含 `lock` 对象和 `state_base64`。状态缺席用 `null`，其余传原始文件字节的
  Base64。输出包含版本、固定提交、profile、`state_path` 和 `paths`。相对路径包含现行目标及上一状态中可能移除的目标。
- `plan` 使用相同的快照，再加 `current` 对象。它必须为每个 `paths` 项提供实际 SHA-256，缺席时
  用 `null`。目标漂移、未知路径或缺项会拒绝整个计划。
- 输出包含 `operations` 和单列的 `state`。每项给出 `action`、相对 `path`、`old_sha256`、
  `sha256`、`content_base64` 和 `mode`。删除项的后三个字段为 `null`。消费者通过统一文件入口
  校验路径和预计旧哈希、应用操作，再最后写入状态。工作区文件与计划不符时重新读取快照。

需要读取产品指定提交的锁时，`bootstrap.py cat` 从 `--workspace` 对应的 Git 子目录定位文件。
Toonflow 参数为 `--lock-name skillsSource.json`，并提供已有固定提交的 `--source`。这一读取路径
无需在产品仓建立缓存。

### 同步单条 Activity 方法

在中央仓只改一个已登记方法的正文，保持相关文件未暂存。用目录中的 `source` 路径预览，核对全部工作流、Commander 和文件后，确认合同语义未变才写入。

```bash
src=business-skills/zenithjoy/services/phone-adb-controller/skills/douyin-leadgen-activity-102-preflight/SKILL.md
python3 distribution/release_method.py "$src"
python3 distribution/release_method.py "$src" --apply '<预览的 digest>' --method-only
```

`--contract-change` 会拒绝生成，合同变更交下游评审。工具只更新中央仓工作树。发布、下游锁定版本和安装仍需另行授权。

### 悦升获客调度的 102 恢复核查

在原定时任务的超时命令与 Codex 之间插入以下参数，保留只读沙箱、工作目录、调度频率和原提示。使用已通过独验的管理发行。

```sh
/usr/bin/python3 -I -B "$HOME/.local/share/zenithjoy-skills/management-releases/current/distribution/yuesheng_recovery.py" "$HOME/.local/state/cecelia/yuesheng-acquisition-recovery"
```

状态目录仅供本机运行用户读写。按 001 的历史覆盖矩阵冻结 pinned.json 和 settlements.json，用最新的 102 同源原单，每片一条，保留同序的原运行与正式结算。新增或更换原单时，独立核实历史和归属，在调度空闲时成对更新，先以隔离入口核查再启用。未覆盖的来源禁止凭此恢复。新增视频仍须按原业务规则完成查重。

每轮实时调用 001，按视频号对照同轮杭州读回与经理交接。评论的任务和批次同时对应采集单才可将待核收紧为禁止重采。last.json 仅供追溯，调度不读上轮结果。核查异常时只阻止恢复，回执报告 unavailable。该入口向原调度 Agent 追加约束，不替代执行端的权限、额度和幂等检查。

回退时待调度空闲再恢复原启动参数并核对加载值，不手动触发额外轮次。
