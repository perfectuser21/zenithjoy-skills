---
name: deploy
version: 2.2.1
changelog:
  - "2.2.1 按现役工作流区分杭州 API、Dashboard 和手机整包的发布、验收与回退。"
  - "2.2.0 修正 Brain 发布入口，按两端实测缺口限定回收与复测。"
description: 部署或回退 ZenithJoy、Cecelia；先核对仓库与组件的实际发布入口，固定候选版本，预检空间和传输容量，验证 staging 和真实业务证据，再按已有授权晋级并读回生产结果。用于部署代码、promote 上线、候选验收和发布失败恢复。
---

# 部署与回退

## 开始前

1. 读取目标仓库 AGENTS.md、当前分支和实际工作流；查关联 Project、Task、上一棒交接及现行发布记录。按 dev / db-update 登记或续接任务，再执行。
2. 明确仓库、组件、机器、环境、候选完整 SHA 和授权范围。ZenithJoy 业务与 Cecelia 调度基础设施分别发布。按原单逐项验收受影响的业务和调用方。
3. 代码变更走独立 worktree、PR 和完整必需 CI。不直推 main、不管理员合并、不以紧急为由直跑旧部署脚本。凭据按 credentials skill 获取，禁止出现在日志或提交中。
4. 用户已有的发布授权继续有效；仅在新动作超出授权或 AGENTS.md 明确要求确认时说明具体风险并确认。`confirm=PROMOTE` 是入口参数，不能替代真实验收。

## 发布前容量检查与清理

每次运行发布或晋级前，按目标主机、候选产物和实际传输路径做一次只读容量检查。优先使用仓库现有 preflight。分别核对下载与解包所在文件系统、备份所在文件系统、宿主预留空间，以及链路适用的流量或传输配额。多个步骤共用一个文件系统时，以发布期间同一时点的峰值为准。Toonflow 从当前发布器读取镜像传输所需空间、备份胶囊容量、卷数据估算和宿主预留，使用现有私有 COS 传输合同。

| 实测结果 | 接续操作 |
| --- | --- |
| 香港磁盘不足 | 加载 `zenithjoy-hk-disk-cleanup`，先盘点，再执行已授权可清理项 |
| 杭州磁盘不足 | 加载 `zenithjoy-hz-disk-cleanup`，按生产边界盘点和清理已授权项 |
| 流量额度不足或传输超时 | 加载 `device-transfer`，读回提供商剩余额度或传输错误。只在现有发布合同和授权内复用已校验的镜像或中转物，或改用已批准的传输通道 |

处理后用同一目标主机、路径和口径重新检查，记录清理前后可用字节、传输额度读数和实际差额。磁盘清理与流量额度分开核对。容量达标且发布事务允许继续时，使用原来的候选和正常入口。仍不足时，记录具体差额与需要授权的操作。保留现役数据、被引用的备份和回滚材料。遇到未结束的发布事务，读取原事务并走该入口支持的恢复流程。

## 四层证据分别判断

| 层 | 通过证据 | 未证明的事项 |
|---|---|---|
| CI | 候选 SHA 对应必需检查成功 | 生产业务能用 |
| 候选 | 固定源码与产物哈希、staging 实际运行和读回 | 业务验收通过 |
| 业务 | 同一候选、账号、输入的真实输出及独立读回 | 已经生产发布 |
| 生产 | 准入通过后切换，生产实际版本及目标业务读回 | 其他设备/组件也成功 |

测试失败、取消、未执行、登录失效、证据缺失都不能写成通过。任务只按实际完成范围回写；构建或安装成功不得表述为“业务已修好”。

## ZenithJoy 入口地图

下面是查找入口，不是替代代码的运行参数表。每次先读目标 SHA 的 YAML、被调用脚本及验收合同，核实当前 main 是否已包含所需机制。

| 组件 | 候选/验收入口 | 正式晋级/回退入口 |
|---|---|---|
| API | 香港预发 `deploy-staging-hk.yml`，由 `hz-api-release-verification.yml` 核对运行镜像并实测认证、草稿和重试 | 杭州生产 `hangzhou-api-release.yml`，回退使用已核验的留存镜像 |
| Dashboard | `deploy-dashboard-staging.yml`，由 `dashboard-release-verification.yml` 在香港预发实测浏览器业务 | `zenithjoy-dashboard-production.yml`，核对两个源站，回退到记录的前驱版本 |
| 安卓运行包 | `deploy-phone-adb-controller.yml` 的 `mode=candidate` | 同入口 `mode=promote`，恢复或回退用 `recover` 或 `rollback` 并提供原 `transaction_id` |

- API 和 Dashboard 分别从 main 运行对应生产工作流。预发通过不授予生产权限，保留各环境保护。只读检查用 `action=inspect`。晋级与回退分别用 `action=promote`、`action=rollback`，传完整 `sha` 及对应的 `confirm=PROMOTE` 或 `confirm=ROLLBACK`。
- API 晋级须通过 `hz-api-business-review.mjs` 对受影响业务证据的核验，绑定候选 SHA、预发运行 ID 和尝试编号。Dashboard 验收前后核对前端和 API 各自的实际版本、预发运行 ID 和尝试编号。任一版本或运行变化，重新验收。
- 手机手动准备候选或晋级时，传已合入 main 的 `candidate_sha` 和同版成功的 Pilot `implementation_run_id`。晋级另传 Brain 原始 `business_run_ids` 和逐项对应的独立验收任务 `business_acceptance_task_ids`。不得用聊天自述或自填 PASS 代替。
- Pilot Release Verification 只证明它合同内的内容；源码核验通过不等于采集、触达或发布业务成功。
- 手机整包晋级前按候选的 `deployment-targets.mjs` 和 `verifyBusinessAdmission` 补齐所有目标的业务证据。101–103 核实视频、评论持久化、评分结果。104 只触达获批账号和收件人。发布只用获批账号与素材。队列领取范围大于授权范围时，先修到可限定，再执行，不领取整家公司队列试发。
- 手机整包必须把 MMV/M4、Commander、手册、运行文件和配置一起纳入原始快照及恢复合同。生产准入前读候选的 `deployment-protocol.json`；缺少所需事务协议不能声称已有整包回退。

## Cecelia Brain

按目标 SHA 读 `.github/workflows/ci.yml`。main push 通过 ci-passed 后，brain-deploy 调用 `scripts/ci/run-brain-deploy.sh`，经 `brain-deploy-preflight.mjs` 判定需要发布才走 `gate3-trigger-deploy.sh` → POST `/api/brain/deploy`，由 `gate3-wait-deploy.sh` 等待核实。沿 `packages/brain/src/routes/ops.js` 查现役 webhook → `scripts/deploy-local.sh` → 需要 Brain 时的 `scripts/brain-deploy.sh`，核对其调用的 `scripts/brain-build.sh` 与 `scripts/lib/brain-staging.sh` 中的 `stage_candidate`。单独的 `scripts/staging-deploy.sh` 不替代正式链。

生产改动前必须核验：固定 SHA 构建的同一镜像，已在隔离数据库完成迁移、启动及真实 API/数据库读回；staging 不继承生产凭据、生产挂载和对外调度。receipt 必须绑定本次 request、SHA、镜像；旧 receipt、skip 或安装成功都不能放行。隔离验收失败时，不执行生产迁移或生产切换。

这些机制若只存在于待合并 PR，明确记为“尚未上线”；先完成代码修复及正常 CI，不凭本说明假设生产具备隔离闸门。成功切换后独立核对运行 SHA、版本、数据库目标、健康状态和本次功能效果。

Cecelia Dashboard 单独读取当前 UI 工作流与实际部署目标；不要把 Brain 的 5222 验证端口当成 UI staging。旧 AI Gateway/N8N 路径须先核实仍在使用，不能按历史说明直接执行。

### Cecelia 发布磁盘不足

长期决策 `265ef095-a715-4ee6-b8b2-530e489ff032` 仅适用于已获准的 Cecelia 发布在对应目标盘实测不足时。先核对现役和候选版本、请求、阶段、执行身份、Docker daemon、挂载与文件系统。记录可用字节、门槛和缺口。以下严格大于的门槛按 `max(0, 门槛 + 1 - 可用字节)` 算缺口，相等仍拒绝。不得下调 5 GiB 保留线。

- **美国数据盘**。沿 `scripts/brain-build.sh` 镜像导入前和 `scripts/lib/brain-snapshot.sh` 快照导出前分别核对 `scripts/lib/brain-candidate-docker.sh` 的 `brain_us_disk_budget`。确认生产 Brain 只读绑定 `/mnt/openclaw_data/docker` 到 `/run/cecelia-docker-data`，mountinfo 设备与容器 df 唯一对应。导入门槛为 5368709120 字节加该不可变候选的 `candidate_import_bytes`，导出前重新核对 5368709120 字节。仅由正式发布在该阶段使用实际启用且可信的能力，禁止独立调用清理。预算检查本身不代表支持自动回收。
- **Mac staging**。按 `scripts/lib/brain-staging.sh` 与 `brain-snapshot.sh` 锁定本次验收库容器完整 ID，每次核对 `cecelia.staging=admission-v1` 和 `cecelia.staging.request=<本次 request_id>`。只取该冻结 ID 容器内 `df -Pk /var/lib/postgresql/data` 的 Available KiB × 1024，必须严格大于本次生产库 `pg_database_size(current_database())` 字节数 × 2 + 5368709120。主机 df 无效。容器清场后不得借其他容器、同名重建实例或历史读数复测放行。
- 若该版本提供 `[staging-disk]`，只采信本次正式发布 GET `/api/brain/deploy/status` 返回的 `log_path` 关联原日志。逐项比对 request_id、完整 sha、冻结容器 ID、镜像 ID、双标签、daemon 和文件系统身份，核实单位、非负安全整数和计算结果。拒绝旧日志、转贴片段、矛盾或缺失字段。仅有通过后打印的 `[staging]` 或笼统报错，不能反推失败缺口。

Mac 清场后，若上述正式日志仍完整绑定本次失败，授权工具能独立确认原 daemon、执行身份、同一文件系统及当前余量，可扣除清场已释放的空间，仅按实测剩余缺口逐项回收和复测。不能确认则停止。此读数只用于回收，不放行旧事务。下一轮须由正常新事务用新请求和新容器独立复检。

实测不足且有安全入口时，立即按缺口处理，不逐批询问，不等定时任务。每次只选一个能释放目标盘空间的对象，操作前再核对归属和引用。

1. 保护现役、在途、最近五版与最近五次成功发布的并集、锁、回退链、prev、别名指向、所有容器及卷、业务数据和备份。核查镜像全部标签和停止的容器。禁止全局清理、强删或扩权。
2. 只回收可重建且无引用的旧验收产物。旧测试依赖目录本身须独立、不是链接、可按锁文件重建，逐项排除外部链接、进程、挂载、PR、任务、服务、共享及回退引用。根锁登记的工作区 `link:true`、私有 `.bin` 和确认仅在目录内的硬链接本身不证明共享。只处理目录项，不遍历链接目标。外部共享或无法排除外部引用就跳过。
3. 退役无引用镜像只用交付前已隔离试恢复通过的归档流程。生产每次移除前从独立磁盘回读归档，校验压缩格式、SHA-256、全层完整性、镜像 ID 与标签绑定，确认可恢复后才移除原副本。校验失败或缺证一律保留原件。
4. 只用获授权工具。每项后以同一身份、同一 daemon、同一文件系统和相同阶段口径重测，记录对象、回执、前后读数与剩余缺口。够用即停，按原事务继续正常准入。无安全入口、无合格对象、身份变化、回执不明或证据不足时停止操作，保留拒绝，报告剩余缺口与缺证项，无法计算标明未知。不臆造命令或宣称已自动回收。

## 失败恢复与收尾

1. 安装前确认原版本、备份/事务日志、实际恢复入口与所需磁盘空间；恢复材料必须先于覆盖落盘。
2. 失败后按原事务状态决定继续恢复或回退；提交结果未知时先读回，不能盲目重发、反向恢复或清除锁。跨宿主部分失败保持执行屏障，恢复后逐端核对原始字节和原生发布记录。
3. API 镜像、前端指针和手机整包各用自己的恢复入口。除上述 Cecelia 缺口回收外，只清理本次拥有的资源；网络变更、生产容器强删等依仓库规则确认。
4. 实际备份验收要读回真实备份、校验哈希，并在隔离库恢复验证。CI fixture 导出只能证明演练脚本；不能声称生产数据已有异地备份。
5. 向原 Task 写事实、证据、actor，以及已做/未做/下一步交接，保留原 Project 与根目标。Brain 负责 Notion 投影，再读回目标页面正文与项目关系；不直接修投影。
