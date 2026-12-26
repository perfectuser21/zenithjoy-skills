## [2026-12-26] 电商独立窗口复盘 — updated

commerce-operations 1.12.0 增加当日成交额、净成交额、素材集合摘要和可缺省设置。复盘区分过期与待核，巡检保留各角色阻断原因。独立窗口有待核行时退出非零。仅更新中心源码。

## [2026-12-26] 电商原生核验 — updated

commerce-operations 1.11.1 允许如实记录已恢复问题和改进建议，仍拒绝未恢复问题。zenithjoy 仅引用中心正文。

## [2026-12-26] 电商主管原生核验 — updated

commerce-operations 1.11.0 增加单主 Agent 四活动快照核验、主管收件和独立结果校验。保留原定时与接力入口。

## [2026-12-26] 电商主管 — updated

commerce-operations 1.10.0 用 activity.py 封装五项只读核验与模型判断后的主管接力，按原单返回脱敏状态。

## [2026-12-26] 抖音评论采集 — updated

102 collection 0.13.1（活动 2.8.21）将采集判定移入操作段。102 0.17.1 和 Commander 0.15.1 逐条核对评论与当批合格视频。

## [2026-12-26] 抖音获客与管理技能 — updated

102 区分历史排除和本轮拒绝，104 单独分发只读队列入口，105 按实际核查交付八项指标。管理技能复用同轮独立验收。

## [2026-12-26] commerce-operations — updated

**症状** 全域后台页偶发空抽屉，商品待核时丢失完整合计。乘方首批素材缺少隔离核验入口。
**修改** 全域可追加 `--window`，待核保留完整统计并非零退出。乘方新增 macOS 专窗只读脚本和离线回放。

## [2026-12-26] commerce-operations — updated

**症状** 罗盘样本缺日期，主管无法核对全域计划当日视频库存。
**根因** 日期映射遗漏 window_end，现有覆盖核对只接收离线清单。
**修改** 优先读取 window_end，增加后台临时页只读盘点和模拟页面回归。缺页、重复或商品归属不明均返回待核。

## [2026-12-26] commerce-operations — updated

新增只读小时复盘、罗盘关键词样本和多户计划覆盖核对。历史数据与待核原因单列，不依赖自动补片。

## [2026-12-26] commerce-operations — updated

主管可按批发起内部登记核验或显式沙箱试剪。每棒保留模型回执，复核六片指纹，丢单回执只查不重发。

## [2026-12-26] 管理技能 — updated

002 按合同和原单决定是否需要语义复核。001 回放复用同轮一致的样例结论，研发评估汇总独立回执和成本，003 按差错补验。保留外部上架入口。

## [2026-12-26] 管理技能 — updated

创建时查重并交付可复用脚本，研发验收拦截正常整单漏调与无据换版。通用核验区分语义缺证和实错，保留 Run Verify 二值总评。

## [2026-12-26] commerce-operations — updated

新增 200 只读登记对账，按户记录变更、缺失和恢复，冲突保留上次可信结果。

## [2026-12-25] 抖音获客 101–104 Commander — updated

补齐 #550 配套的四个 Commander 补丁版本，保持执行正文和权限不变。

## [2026-12-25] workflow-authoring、activity-authoring、workflow-improvement、workflow-verification — updated

三项自检无法发现整组缺少核验活动，定义还引用旧版本。保留 --self，整组用 --self-all 查活动绑定。对齐核验定义与正文，区分参数变化和能力缺口，按原件接管异常，用未见整单复验质量与成本。

## [2026-12-25] skill-creator — updated

**症状** 正文缺少判断边界，空稿、未完成步骤和失效脚本引用仍能打包。
**根因** 起草时未区分固定约束与现场参数，打包前只核验元数据。
**修改** 用分页采集说明何时复用脚本、何时由 Agent 接管。补充近似意图、独立执行和留出验证，盲评先查硬条件。沿用打包前校验拦截空白字段、占位描述、草稿和缺失的本地脚本。

## [2026-12-25] skill-creator、四项管理技能 — updated

**症状** 团队创建技能与系统入口重名，旧评测断线可误判反例通过。
**根因** 创建即安装，触发判断依赖旧客户端，缺少隔离的跨包复验。
**修改** 保留中心源码，按需生成 Codex 别名。以候选读回判定触发，Team 6 引导选择正反样例各一次均符合预期。补齐四项管理技能同版与缺件回归。

## [2026-12-25] workflow-authoring、activity-authoring、workflow-improvement、workflow-verification — updated

**症状** 有账单和脚本回执指针就能通过复用验收，无法区分调用、验真和交付。
**根因** 缺少冻结机会、逐步执行和异常接管的独立对账。
**修改** 在原 audit 入口核验 Agent 调用和隔离恢复演练，按机会输出四率，保留整单成本对照。

## [2026-12-25] workflow-authoring — updated

**症状** 主子使用不同模型时，整单对照无法核算。
**根因** 核验只接受一个模型和一组费率。
**修改** 支持冻结角色分配，按每笔所属模型计价，保留单模型格式。

## [2026-12-25] workflow-authoring、activity-authoring、workflow-improvement、workflow-verification — updated

**症状** 脚本跑通或单步省钱就可能建议投产。
**根因** 执行清单没有核对整单同条件复用的账单与质量。
**修改** 研发验收核对独立成本原件，比较基线和多次正常复跑，未降本或降质交回复盘。正式发布权限不变。

## [2026-12-25] commerce-operations — updated（1.4.0 同户计划隔离）

**症状** 停采和储备计划进入复盘，单条缺店铺时同户任务全部消失。
**根因** 实测和目录共用校验，丢失计划模式且要求目录每行都有店铺。
**修改** 逐计划隔离并单列可执行数，完整实测照计，同户其他已核实计划继续执行。

## [2026-12-25] commerce-operations — 多账户盘点

主管可离线核对各浏览器实测、计划目录和跟踪实验。停采与错户单列，正常户继续走原六流程。

## [2026-12-25] commerce-operations — updated

**症状** 补片关闭后主管缺独立核验入口，11 项活动缺复验说明。
**根因** 原脚本只处理已核摘要，无法区分快照时效与旧调度状态。
**修改** 增加四模式只读核验和模拟回归，明确历史优先、缺件停点与独立复验。

## [2026-12-25] workflow-verification、workflow-improvement — 核对独立读回与评分

原先只换成陌生署名也能通过。verify 和 review 现在要求核验者用 `--original 文件` 另交完整读回或评分。同步活动验收、工作流回放及电商调用。旧命令缺证停止，评分通过仍仅交人工。

## [2026-12-25] wf-douyin_video_discovery、wf-douyin_lead_outreach — updated

**症状**: 101 和 104 的方法检查报 COMMANDER_SKILL_VERSION_NOT_ADVANCED。
**根因**: 采集与预检交件更新时遗漏了两个 Commander。
**修改**: 101 升至 0.15.4，分开核对采集终态和统计。104 升至 0.14.3，拦截残缺预检。同步分发摘要与验收版本。

## [2026-12-25] workflow-authoring、workflow-verification、workflow-improvement — 隔离核对原件

整链回放过去只检查包内引用，盲评只检查来源标识是否重复。现在由独立核验人另行提供原件，按角色、指针与全文核对。旧回放缺证不能通过，旧票仍可复查评分并标明来源未经核实。未更改生产引用。

## [2026-12-25] workflow-authoring、activity-authoring、workflow-improvement — updated（隔离回放与盲评）

**症状**: 两段旧版无法升级，模拟写入与只读声明混用，同次回放的不同指针可被当成独立证据。
**根因**: 版本比较混入身份匹配，组装未核对冻结版本原件，评分缺少交件绑定。
**修改**: 隔离升级保留原始基线，作用节点只回放独立证据，盲评核对来源与交件摘要。旧包须补证，仍交人工审批。仅更新中央源码和对应分发摘要。

## [2026-12-25] 抖音获客 101–105 主入口与交件

五条主流程按冻结合同核验关键动作与各分支终点，沿用原回执和主管复盘流程。101 采集统计另交证据，104 不把部分预检当完整交件。同步两份方法索引和分发摘要。中央源码更新，未切换业务引用或实机运行。

## [2026-12-25] deploy — updated（Cecelia 发布磁盘缺口）

**症状**: Brain 发布入口已迁移，磁盘不足时无法判断能否回收或继续。
**根因**: 技能仍引用旧工作流，缺少美国数据盘、Mac 验收容器各自的预算与证据要求。
**修改**: 沿 ci.yml 核对正式发布链，限定逐项回收、归档试恢复和同盘复测。六个只读场景复评通过，未执行部署或清理。

## [2026-12-25] workflow-verification、workflow-improvement — created，workflow-authoring、activity-authoring — updated

**症状**: 关键动作核验难以复用，用户纠正后缺少可复核的改进提案。
**根因**: 本地试跑只在图内比对目标，缺少跨流程的原件时效、副作用和旧新盲测契约。
**修改**: 提供 verification 定义、原件复核和持续改进盲测入口，两个创建技能引用同一套方法。保留原验收路径，不启用线上流程。

## [2026-12-25] workflow-authoring、activity-authoring — updated

创建时显式声明依赖和关键动作。本地模拟支持并行、条件跳过、成本和写入前拦截、终点独立读回与部分完成。保留旧版逐单检查和串行组装，未改变线上执行能力。

## [2026-12-24] workflow-authoring — updated、activity-authoring — created

**症状**: 缺活动时无法独立补交定义，纯 Skill 试跑缺少客户端推进入口。
**根因**: 既有客户端只覆盖手工六阶段，未区分活动设计验收、逐单核对和整链回读。
**修改**: 增加活动草稿、独立样例复核、运行核对、工作流连线和整链重放。显式协议沿用 Brain 测试资格，正式启用仍走原授权。

## [2026-12-24] dev、engine-ship、engine-pr-watchdog — updated

**症状**: 未关联验收项的基线报告能被登记并触发结单，技能改名却会使 CI 失败。
**根因**: 登记与结单对报告的判定不一致，入口检查依赖技能名和章节标题。
**修改**: 登记和结单逐份核对基线报告，只读 Brain 已接受的补证。CI 检查登记命令和交付证据，/dev 按当前目标判断授权。

## [2026-12-24] douyin-leadgen-105 — updated

**症状**: 回访误用订单号查询任务，未核实发送就误点收藏。
**根因**: 领锁前缺少独立发送凭据核验，控件树为空时缺少安全定位条件。
**修改**: 主流程先核单，核查步骤复核凭据和双方身份。仅在当前画面能唯一定位安全目标时点击，误触立即停止复核。

## [2026-12-24] douyin-leadgen-105 — updated

**症状**: 两次待核回执均被 Worker 拒收。
**根因**: 收尾未限定回执结构，业务字段混入顶层，证据引用写成字符串数组。
**修改**: 各退出路径统一交付五字段回执，分开保存脱敏证据和复核材料，保留受阻状态。

## [2026-12-24] douyin-leadgen-105 — updated

**症状**: 双锁空闲时，105 取得中央租约后仍无法委派回访。
**根因**: Worker 只续期已有本机锁，流程遗漏了申请和归还的执行者。
**修改**: 主 Agent 通过受管入口按本轮身份取得本机锁，读回后才委派。收尾先核实本机归还，再释放中央原版本。

## [2026-12-24] douyin-leadgen-105、douyin-leadgen-activity-105-review — updated

**症状**: 105 巡检在设备空闲时等待调用方提供租约。
**根因**: 主 Agent 未识别自己是中央租约调用方。
**修改**: 主 Agent 委派前申请并核验中央租约，收尾按原版本释放并读回。本地锁由 Worker 管理，子 Agent 只读核查。

## [2026-12-24] douyin-leadgen-103、mark_leads — updated

**症状**: 已评 A 的评论未能保存线索。
**根因**: 标记步骤按表级权限判定不可写，改写时又指定了自动列。
**修改**: 按授权视图逐列核权，用返回主键关联订单。主 Agent 核对原事务和列级证据，提交未知只对账。

## [2026-12-24] douyin-leadgen-102、qualification、wf-douyin_video_processing — updated

资格方法 3.6.21 按冻结策略核验长片从片头连续覆盖 175 至 180 秒。整秒时间条隐藏时可核实后只读展开。旧单仍验严格前缀，短片仍验完整一轮。

## [2026-12-24] engine-ship、engine-pr-watchdog、dev — updated

**症状**：只写原单和分支的工作树无法登记候选，旧模板还生成空锚点。
**根因**：候选脚本依赖固定阶段，跨行匹配还会误收畸形阶段。
**修改**：19.1.0 核对任务、执行者、分支、仓库和 PR 同头，登记和恢复时保留无阶段标记。旧标记读回后仅更新 pending。中央模板按需写入原单和锚点。

## [2026-12-23] engine-worktree — updated

**症状**：未传锚点时，工作树入口提示首次写码一定会被拦截。
**根因**：中央技能和脚本把特定版本的仓库规则当成了固定前提。
**修改**：按目标仓要求传入任务字段，保留分支检查和会话锁，用临时 Git 仓验证两种输入及分支拒绝。

## [2026-12-23] dev、engine-ship、engine-pr-watchdog — updated

**症状**：候选登记要求跨仓执行 Cecelia 专用脚本，主线前移时另行规定同步步骤。
**根因**：团队回执说明重复定义了原版剧本和目标仓负责的开发决策。
**修改**：移除文档与脚本前置要求，按原单验收项绑定证据。保留执行权、同发行校验、仓库保护、独立验收和交接。

## [2026-12-23] douyin-leadgen-101 至 104 — updated

**症状**：换批量时可能沿用旧额度、带着冲突目标开工，或把检查数当成成果。
**根因**：工作流未在委派前统一核对本单数量、计数单位和授权范围。
**修改**：按本单核对新增、采样与队列检查上限，分列实绩和停止原因。同步活动索引、陪跑版本与分发摘要，增加可变批量和异常回归。

## [2026-12-23] dev、engine-worktree、db-update、golden-path-scoping — updated

**症状**：已授权开发仍要求另写启动文档和等待确认。
**根因**：入口、工作树、脚本和评测各自规定开发步骤。
**修改**：直接执行固定版 P-Stack。移除重复流程与旧入口引用，保留任务执行权、工作树锚点、仓库保护和交付回执。

## [2026-12-23] dev、engine-ship、engine-pr-watchdog — updated

**症状**：已有原生看护结果，原负责人仍要等团队轮询才可继续。
**根因**：交付入口、后台 hook 和 CI 脚本重复执行看护与交付判断。
**修改**：/dev 按锁定上游运行 watch-pr 和 Shipping。两种发行分发同一启动器，保留原单租约、仓库保护、候选和终态回执。旧单沿用冻结发行。

## [2026-12-23] dev、engine-ship、engine-pr-watchdog — updated

**症状**：独立验证和原生 CI 已通过，部分候选仍在等待额外签名。
**根因**：候选通知、轮询和结单分别依赖额外状态和重复凭证。
**修改**：原负责人按 P-Stack Shipping 核对独立验证。原单候选统一记录事实和 DoD，保留执行权、仓库保护和合并后验收。消费者须协调升级固定版本。

## [2026-12-23] commerce-source-read — created

**症状**：只有原片时，组稿缺少可复核的分镜输入。
**根因**：文字稿中的切点与动作无法追溯到展示帧。
**修改**：按展示时间提取画面和独立音轨，校验逐镜观察后导出底稿。

## [2026-12-23] 抖音获客 102 — updated

**症状**：未决转写阻碍设备归还，部分成果缺少交接证明。
**根因**：锁登记与宿主接管混淆，网络错误未细分，部分结果缺少补验边界。
**修改**：凭原件核接管，分开判断手机安全和外部请求，按异常阶段留脱敏证据，仅交接已核子集。

## [2026-12-21] 抖音获客 101–104 — updated

**症状**：短片切片可能跨轮，转写异常后难以判断是否已提交。部分结果的交接标准不一致。
**根因**：工作流与活动重复规定操作和恢复条件，缺少计费前的切片核验和逐阶段的请求证据。
**修改**：工作流核对交件，活动维护操作方法。按实际新增交付，离线核验音频样本并区分未发与未决，逐条恢复评分，隔离模拟触达和平台回执。

## [2026-12-21] dev、engine-worktree、engine-pr-watchdog — updated

**症状**：更新固定剧本需要修改多个入口，前台会话停止后无法确定谁继续交付。
**根因**：技能分别引用上游提交，领取与看护缺少统一的运行交接条件。
**修改**：从上游提交生成清单，读取器展示同发行版本。完整交付按客户端和独占租约接续，受管任务保留现有执行者。

## [2026-12-20] 千川主管统计口径

区分单日、小时差额、昨日同期与近七天，分开估算短期扣减和最终结算。

## [2026-12-20] 102 评论采集同屏批查

首人采集用了 54 条命令。同屏观察与查重分散，现一次取新树批查标签，复用参数化语句，保留逐人四证、独立回执与提交后读回。

## [2026-12-20] 千川整组补片

余量有两条时，研究配额可能将两个名额分给不同方向，导致看板暂停而发送端已选中一组。反馈和交接技能共用整组计算，先核对已有队列，再安排新方案。

## [2026-12-20] 102 资格录音停录保护

录音截断且进程残留。启播命令读走了后续停录指令。隔离标准输入，音轨就绪后先确认独立停录保护，再启播。

## [2026-12-20] 千川视频容量复核

分列视频列表、商品占用和添加窗口余量。缺容量证据时只复盘，AIGC 集合与子视频分开核对。

## [2026-12-20] 102 资格录音

录音期间不操作手机。录前和录后核实播放范围，取图超时不影响停录。

## [2026-12-20] 102 同片批采与手机锁交接

单人缺证保留未决及其他已核评论，头像点击单独留退出码。按资源核对续期责任和本机锁有效期。

## [2026-12-19] 千川单品反馈闭环

新增 qianchuan-loop 和 qianchuan-feedback，分步核验快照、测试名额和库存保护。


## [2026-12-19] 千川混剪与库存核对

新增 qianchuan-remix 和 qianchuan-inventory。按单品快照生成去重对照组，验收成片，独立核算计划库存与拒审复核名单。

## [2026-12-18] 101 多屏补池

**症状**：候选不足。
**根因**：采样仅限首屏。
**修改**：显式补池按屏核验、排除零评论、读回新增 VID。保留旧单额度。

## [2026-12-18] 102 指挥技能版本同步

**症状**：业务仓版本演进核验拒绝固定续期方法。
**根因**：指挥技能仍沿用上一版号。
**修改**：同步 0.14.1 和分发校验值。

## [2026-12-18] 抖音 102 视频认领续期

**症状**：采集前视频认领余量不足，评论证据未齐便进入收尾。
**根因**：认领续期只有留痕要求，缺少介入时机与同单更新条件。
**修改**：交接前复核，判重活动仅续有效本人认领，读回确认后再接续。

## [2026-12-18] 抖音回访业务分发

**症状**：105 无法从业务目录发现。
**根因**：根目录技能未映射生产清单。
**修改**：拆分工作流和只读核查活动，加入分发及回归测试。

## [2026-12-18] douyin-leadgen-105 — created

**症状**：抖音触达后缺少真实回复、拒收和留资统计。
**根因**：评论时间不能证明私信回复，个人微信添加也不能代表主动留资。
**修改**：新增观察与拟答技能，按原单版本归因，断档保留水位。未注册生产派单。

## [2026-12-17] 获客和发布复用受信只读能力

101 至 104 与多平台发布按冻结范围复用控件树解析、记录筛重或评论提取。失败由原活动接管，候选独立验收后才能复用。业务动作与收尾仍按原合同执行。

## [2026-12-17] 获客与 RPA 技能的上下文管理

四条获客工作流按交件事件推进。活动保留原件，按字段交接，手机操作只用当前页面的候选编号。技能创建、提炼和流程组装补充缺失与歧义回放、整单读回和每次成功成本的评测口径。

## [2026-12-15] 104 原单认领与发送核验

明确换机和单次授权的核验来源，按授权用业务库认领，发前复核飞书原单，发送后分别读回两侧结果。

## [2026-12-15] 通用运行复盘

新增独立优化 Workflow 和分析 Activity 两份纯 Skill，使用同一租户的冻结统计，交付版本对比和隔离回归计划。

## [2026-12-15] 102 云手机录音

资格活动沿原受管连接正向转发，录制 FLAC 纯音频。连接异常时保全本单原件，不干预共享服务。

## [2026-12-15] 获客流程部署文档格式

四份工作流的补充说明用粗体标识，沿用既有段落。业务正文和 Activity 保持原样。

## [2026-12-15] 101–104 恢复获客业务规则

按公司启用词和授权批次选词，核筛选、目标和断点。逐片排除零评论，核队列和采集分档，独立候选继续。疑难评分复核、同人新评论高亮与配送恢复。下一轮核查未决单、冷却与双侧回写恢复。保留原单授权、证据标准和首次发送保护。

## [2026-12-14] 101 只收有评论的视频

详情评论数缺失或冲突时核对同片评论面板。无评论和未核实的候选不入库，零条合格不算目标达成。

## [2026-12-14] 获客四条流程按活动绑定 Agent

主 Agent 使用 general，资格判定和线索评分使用 analyst，其余步骤使用 operator。四份 Workflow Skill 明确中断恢复、转写、配送和回执处理。

## [2026-12-14] 102 录音依赖和单轮切片核验

先核对录音包的客户端、动态库和服务端。用百炼前核对完整单轮并排除下一轮开声，原件可用时先纠正切片。

## [2026-12-14] 103 精简评分与标记交件

保留完整审计记录，交件只传必要业务字段、摘要和原件引用。提交前核实整份回执的 UTF-8 字节数，超限时不重复执行业务。

## [2026-12-14] 通用 Agent 主动检查资源有效期

交接和长任务等待时核实最早到期的资源，安排已授权的续期并读回。保留原任务时限与归属边界。

## [2026-12-14] 主 Agent 复核与恢复

四条流程的业务步骤共用整单剩余时间，收尾保留独立窗口。主 Agent 在宣布受阻前核对原件并尝试恢复。101 和 102 预检从本单绑定读取政策编号和版本。

## [2026-12-14] 102 纯音频资格判断

不再用视频帧证明录音起止。按原生 1.5 倍播放、连续音轨和授权范围核验覆盖，只向百炼发送目标音频，依据转写原文和公司政策判断。

## [2026-12-14] 102 方法索引版本

102 资格方法升级后，消费端要求同步更新索引版本。补齐版本声明，执行方式不变。

## [2026-12-14] 101–104 主 Agent 恢复与复盘

102 录音器未就绪后直接收尾，原交接没有明确计次依据和恢复责任。四条 Workflow 要求主 Agent 核实后从断点继续，保留恢复记录。102 增加校准后的倍速复核和启动故障处理。

## [2026-12-13] 102 主页回执与 103 飞书防重

102 同行最多尝试三次，缺少同次重开时间或完整链接不得入库。103 独立复核原件，在原订单锁内查重并核对原表回执。

## [2026-12-13] 103 配送方法段落格式

按现有合同保留二级标题，原表核对和配送说明改用正文，业务条件不变。

## [2026-12-13] 102、103 生产来源与字段交接

102 录前核同租户服务引用、原生进度和已批准的评论去重口径。103 复用原评分，按原表和配送标记查重，仅在本单授权范围内提交。

## [2026-12-13] douyin-leadgen-101–104 — 现场恢复与原件交接

101 和 102 共用预检按收尾截止申请租约。102 区分任务预算与账户额度，交接同版政策和评论动作原件。103 按评论回查历史证据。104 区分隔离验证、发送登记与真实回执。仅修改 Skill、分发引用和测试。

## [2026-12-13] douyin-leadgen-101–104 — 修正凭据、取证与交件

原方法没有明确客户端如何保护凭据，判重仍指向领取工具，采集证据不足以复核评论者身份。主 Agent 也可能把完整活动引用填入短名字段。

四条流程按合同短名交件并校验摘要与引用长度。子 Agent 只在原生客户端进程内读取授权引用，使用参数化 PG 读写和独立读回。102 核同片作者并保存逐条点击与返回证据，103 回查原采集原件。未接触生产数据。

## [2026-12-13] douyin-leadgen-101–104 — updated

**症状**: Workflow 要求子 Agent 先发现宿主业务接口，102 还要求录像与帧图。
**根因**: 分发目录与活动步骤绑定旧资源协议，纯音频原件无法按原步骤交接。
**修改**: 主 Agent 按冻结索引委派，子 Agent 现场用原生工具执行并读回。102 采用抖音原生 1.5 倍、播放音频及百炼转写，保留同片、覆盖、恢复与服务证据。

## [2026-12-11] 通用摘要验收 Skill 提交 Activity 回执

子 Agent 从独立会话读取冻结输入，主 Agent 将本轮摘要和子线程证据写入统一交件。已用无头 Codex 和独立摘要计算验证。

## [2026-12-12] douyin-leadgen-101–104 — updated（分发共用的受管资源说明）

**症状**: 共享说明有中央原稿，四个 Workflow 的冻结包里缺少可交给子 Agent 的文件。
**根因**: Workflow 分发目录只映射了活动方法清单。
**修改**: Workflow 索引引用各自目录中的说明，四个分发路径取同一份中央原稿与摘要。

## [2026-12-12] foundation-managed-resources — created（无头 Agent 发现和使用受管资源）

**症状**: 现场执行的 Workflow 能看到设备分配，仍需要当前可用的记录资源和原件回执形状。
**根因**: 共享业务套接字的发现与捕获接口此前没有统一的 Agent 用法。
**修改**: 增加底座通用 Skill，记录资源发现、真实原件请求和写后读回。

## [2026-12-10] 102 资格子 Agent 直接录制原始音视频

资格 Skill 接收已核设备连接与固定 scrcpy，由 Agent 选择录制起止并提交前后同片观测。宿主独立解码连续录像和 WAV，核对同片播放时长与覆盖。

## [2026-12-10] 101 和 102 预检与收尾兼容中央分发

按通用 Activity 标题组织共用方法，同步对应 Workflow 和 Commander 兼容索引。手机现场操作和评论采集方法保持原义。

## [2026-12-10] 101 和 102 预检 Skill 读取受管设备分配

共享预检核对本轮冻结的设备和账号，读回中央租约和既有本地设备锁，再由子 Agent 按当前控件树逐步操作。当前树缺信息时看原图。共用收尾从同一预检原件核对并精确归还本地锁和中央租约。

## [2026-12-10] 修复有头任务跟进 PR 期间租约到期

原负责人通过团队 /dev 保留认领回执，Babysit 在实际观察同一任务和候选时按原租期续约。

## [2026-12-10] engine-pr-watchdog — updated（登记仓分支回收）

**症状**: 登记产品仓的候选完成独立验收并合并后，开发 checkout 仍保留本任务的 `cp-*` 分支。
**根因**: 终态记录器只识别 Workspace 与 Toonflow 的固定受管目录，没有识别包含任务和运行标识的 `registered-products` checkout。
**修改**: 读回同一任务、运行、仓库、PR、基线和候选的独立 QA 签名、本仓 CI 与批准审查；结单后读取 GitHub 真实默认分支，只原子回收精确候选分支并读回。身份不一致或未就绪时保留原任务与分支。

## [2026-12-09] 102 评论采集 Skill 补齐主页取链步骤

从作者主页右上角三点菜单打开「分享名片」，选择「复制链接」。入口缺失时记录现场并检查下一条候选。

## [2026-12-09] 102 评论采集 Skill 明确现场观察

Codex 逐步读取当前控件树并选择一个动作。当前步取不到所需证据时看原图，下一步重新先读树。保留同一评论的树和截图原件及实际回执。

## [2026-12-08] 102 判重核对搜索框占位提示

已聚焦的搜索框在控件树里可能把推荐词显示为输入值。新版在聚焦后取当前原图，由已注册的视觉检查确认同一编辑框实际为空并留存原件，再进行一次粘贴。

## [2026-12-08] 102 工作流入口版本随判重方法更新

同步推进业务流程目录和 Commander 入口的版本，使消费者能够绑定 0.8.20 的判重 Skill。

## [2026-12-08] 102 判重链接粘贴取证

明确扫码权限弹窗的退出方式，以及清除已有文字、再次核对同一编辑框和保全粘贴前后原件的条件。

## [2026-12-08] 101 输入前再次确认输入法和焦点
当批准的输入法已生效时，Codex 仍须在输入前单独刷新输入法状态和编辑器归属。

## [2026-12-08] 102 与 104 活动合同版本
102 判重的独立视频来源和 104 发送的单步授权分别进入新活动版本，方法与分发摘要跟随正式合同。

## [2026-12-08] 102 清场与 104 本人页
102 由 Agent 按每次 Home 后的真实前台决定是否继续。104 由 Agent 从当前控件树选中本人入口，保留实屏原件核验。

## [2026-12-08] 101 现场输入与 103 配送
101 由 Agent 选定当前编辑框，输入后另读控件树或原图核对。103 由 Agent 指定原单并提交经原件核对的资格与配送字段。

## [2026-12-08] 102 判重认领
先读回本单指定视频，核实同租户来源，再由 Agent 补取缺失的手机原件。新增同租户视频独立接单的 Skill 方法，保留已验收交付来源。

## [2026-12-07] 抖音 101、102 共用预检
搜索页返回后若仅收起键盘，Agent 根据新观察定位页内返回，逐步前往本人主页核对完整抖音号。

## [2026-12-06] 抖音获客 — updated（逐步切换观测）
**症状**: 树读取不足后，部分手机工具缺少接受当步视觉证据的明确方法。
**修改**: 确认搜索输入、评论人主页回验和触达本人页时，记录当前原件及正确的视觉工具参数，保留原账号与原件验证。

## [2026-12-06] 抖音获客 101–104 Activity Skills — updated
**症状**: 手机步骤在控件树缺少目标时停住，部分 Activity 依赖专用业务执行入口。
**修改**: 按独立 Activity Skill 选择动作，默认先读控件树，无法确认时改看当前截图。用受限记录与配送工具提交可核原件，私信导航和最终发送使用独立权限。

## [2026-12-05] douyin-leadgen-activity-102-preflight — updated（详情起点）
**症状**: 云手机重开抖音后保留在视频详情，完整原图没有本人入口。
**根因**: 101 与 102 的共用预检缺少已确认详情起点的单次恢复分支。
**修改**: 首次账号读取前，按本轮原生前台、双锁、操作与录制终态和剩余预算决定是否关闭并复开一次。保留原本人页证据及视觉次数。

## [2026-12-05] douyin-leadgen-activity-102-preflight — updated（接住原生界面树缺失）
**症状**: 受管云手机的账号读取返回 `visual_required`，101 在预检结束。
**根因**: 共用预检方法没有明确从本轮截图定位本人入口后的证据交付。
**修改**: 补充一次本轮可见入口定位及点击取证，以原生只读本人主页读回复核账号。

## [2026-12-05] dev、engine-worktree、engine-ship — updated（沿用同一 P-Stack 开发任务）
**症状**: 开发入口先走本地项目模板，工作树和开 PR 后可能改走其他流程。
**根因**: 需求入口、工作树回交和 PR 看护各自有独立流程。分发没有提供 Cecelia 工作树入口。
**修改**: 先保留原话并按固定版本 P-Stack 取证、选 PLAY，再落地 PrepPRD。工作树继续原任务；按完整候选交给受保护合并入口。自动化检查只验证。

## [2026-12-05] engine-pr-watchdog — updated（Babysit 观察范围）
**症状**: 守卫在没有指定目标时跨仓扫描，CI 绿后会发起合并。
**根因**: PR 观察、候选修复和合并执行由同一守卫入口承担。
**修改**: 只读取已授权的单个 PR，按候选 HEAD 报告阻塞和就绪，让原负责人沿独立验收和受保护入口完成交付。

## [2026-12-05] douyin-leadgen-activity-102-preflight — updated
**症状**: 正式预检以 task_id 请求中央设备锁，被宿主拒绝。
**根因**: 方法没有写出宿主已部署的字段名。
**修改**: 写明 device_name、locked_by 与两类 owner 的关系，同步 101 和 102 的版本引用。

## [2026-12-04] douyin-leadgen-activity-102-preflight — updated
**症状**: 受管云手机的原生探测发生在设备租约之前，预检无法启动。
**根因**: 手机访问要求本轮已持有中央和本地两把锁。
**修改**: 预检依次核台账、取得并读回两把锁、检查手机和账号。更新 101、102 及 Commander 的方法引用。

## [2026-12-04] engine-pr-watchdog — updated（Workspace 签名合并守卫）
**症状**: Workspace 受管候选的源码检查完成时，独立验收可能尚未签名。
**根因**: 旧守卫只读通用 CI 汇总即可预约合并。
**修改**: 按原任务和完整候选提交读回当前基线及独立验签证明，取得合并准入后绑定提交 SHA 合并。已有预约会明确报告。

## [2026-12-04] engine-ship — updated（Workspace 候选通知）
**症状**: Workspace 的 L3 先完成时，迟到的候选缺少独立验收通知。
**根因**: 候选回执读回后只有 Cecelia 会发起重新核验。
**修改**: Workspace 已验证候选读回后，使用现有 GitHub 身份发送固定候选通知。

## [2026-11-30] engine-ship — updated（历史冻结执行者）
**症状**: 历史任务用 original_executor 记录原执行者，候选入口无法读取。
**根因**: 候选入口只识别 actor 与 executor.actor。
**修改**: 只读核对独立历史形态与当前 claim，凭证继续绑定冻结的 source_revision。

## [2026-11-30] engine-pr-watchdog — updated（历史冻结候选读回）
**症状**: 历史任务的终态核验无法读取 original_executor。
**根因**: 终态核验使用同版本候选读取器。
**修改**: 采用同版本读取器，在确认同候选终态时核对原身份和已保存凭证。

## [2026-11-29] engine-ship — updated（候选阶段验收）
**症状**: PR 已有本地验收证据，但发布项目只能合并后执行，候选回执因此无法写入。
**根因**: 候选入口要求一次覆盖原任务全部 DoD，并使用完整验收凭证记录。
**修改**: 单独写候选证据和待验项目，保留完整凭证的全量要求，按 Task、候选 HEAD 和当前执行者验真。

## [2026-11-29] engine-pr-watchdog — updated（合并事实读回）
**症状**: GitHub 合并后，剩余验收尚未完成时仍可能写 PASS 并删除工作树。
**根因**: 旧终态回执只看 GitHub 状态。
**修改**: 核对原候选和完整 HEAD。存在待验项目时只登记合并事实，后置真实证据覆盖全部 DoD 后再读回完整凭证、任务终态并清理。

## [2026-11-29] dev — updated（按原 DoD 分阶段验收）
**症状**: 开发入口把原 DoD 全量验收放在候选阶段，且把合并描述为任务终态。
**根因**: 接力说明缺少合并后验收的步骤。
**修改**: 从同一固定技能 release 走候选、合并、后置验收，读回完整凭证后再结单。

## [2026-11-27] android-bilibili-verify-existing — created（固定稿件只读核验）
**症状**: 轻盈底座需要独立核验小白上的既有私密稿件。
**根因**: 原 B 站发布 Skill 包含投稿操作，中央台账缺专用于既有稿件的只读入口。
**修改**: 新增固定 xian-m4 小白、本人 UID 和 BVID 的核验 Skill，按同次原件和双锁收尾收证。

## [2026-11-26] dev — updated
**症状**: 当前 /dev 仍把小改与大功能交给退役自主编码 runner。
**根因**: 中心执行说明及入口合同保留旧自动编排调用。
**修改**: 统一有头 /dev 分支PR与验收接力，保留普通 codex_dev 派发、任务claim和project；同步直接消费者与回归守卫。

## [2026-11-19] 获客 Activity 方法 — updated
**症状**: 四流程方法与当前合同、通用Checker及实际截止的表述存在冲突，旧恢复示例易被当成本次额度。
**根因**: 历史宿主specific判据、固定预算和兼容操作混在现行方法中，版本一致未保证语义一致。
**修改**: 十二Activity对齐当前合同版本与独立通用Checker；预算与返工只引用冻结合同和绝对截止，保未知不重放及原单次授权。同步四Workflow、四Commander、方法目录和分发摘要；补原工具签名与PG写回承诺。未作手机或业务运行验收。

## [2026-11-19] douyin-leadgen-activity-102-dedup — updated
**症状**: 普通精确 VID 认领被误套 producer_descriptor 例外，已 matched 且待判定的视频只检查未认领。
**根因**: 方法未区分101来源证明与认领请求中的受信 producer_descriptor。
**修改**: 澄清 ordinary 精确认领签名和原接口原子校验；保留 descriptor 的 pending/CAS 限制、公司/VID/租约范围和领取0条不换领。Activity 合同版本不变；验证为静态情景审查和现有 lint，尚不代表真实 Agent 或真机验收。

## [2026-11-11] douyin-leadgen-direct — created（草稿，待真实运行）
**症状**: 用户要求直接由 API Codex 执行获客 Skill，现有入口仍依赖 Commander、OpenClaw 和旧 Runner 身份。
**根因**: 业务方法与旧启动、接手协议混在同一执行合同中；手机 epoch 工具尚无独立 Codex 任务准入。
**修改**: 新建独立入口与101—104方法参考，明确阶段交接、真实持久读回、设备锁和104独立授权；补两例离线行为评测。现有工具准入未修改，尚未真实跑通，不作为已发布运行方法。

## [2026-11-07] plan（Cecelia 兼容入口）— updated
**症状**: 意图识别把旧 PR 预算预测当作层级判定前提，缺少产能数据时无法可靠判断。
**根因**: 旧拆解模型与固定产出数字仍留在通用识别技能中。
**修改**: 移除预测字段与固定产量依赖，保留意图识别和原有非拆解用途；无头建议缺少范围或挂载点时返回未知，不创建结构。旧拆解路由与其他领域信息未在本次迁移。

## [2026-11-05] leadgen 101–103 / runner-commander — updated（显式无工具回合方法）
**症状**: 公共 Runner 与 Commander 的纯 Skill 执行链尚未闭合，不能用新 raw run 伪造旧 child 身份。
**根因**: 旧 execute 方法明确绑定 sessions_spawn child；仅改内部代码不满足方法合同。
**修改**: 八 Activity 方法、三 Workflow 消费者、三陪跑 wrapper 及两 Commander 方法升 minor，明确新冻结 raw-model-v1 身份、Code broker 工具、纠偏与终态；旧 child/恢复、业务合同及 104 保持。状态仍 awaiting-real-run，发布不等于实机通过。

## [2026-11-04] engine-ship — updated

**症状**: 创建PR后仍调用已移除Engine路径、旧快照生成器，并在未验合并时把Task写成completed。
**根因**: 交付仪式沿用旧目录和本地Markdown台账，将候选提交与真实合并终态混为一谈。
**修改**: 实际加载Skill绑定同release候选回执helper；校验PR/head/Task，证据要求路径/URL、64位SHA256、非空命令与结果，本地产物真实hash比对；事实写入后精确读回，失败返回未知；终态交watchdog。退休旧completed回调，不创建新Markdown或通知。

## 2026-11-04 · dev 21.14.3

- 裸建单示例明确传入真实目标分支和完整基线 SHA，避免服务端缺 checkout 时推断失败；提醒新请求不得重放回执中的内部路由字段。
- 发送前核对显式目标仓Git/origin、拟建cp分支与实际基准commit；错误Git、缺分支、假SHA或错仓均零请求拒绝。
- 有头claim严格使用本次成功JSON响应中的规范UUID；创建HTTP失败、坏响应或claim HTTP失败均非零退出，无头模式仍只交runner认领。
- 保留仓库/地图归位、有头字符串与立即 claim；实际示例 Bash 通过隔离 HTTP 永久回归。

## [2026-11-04] engine-pr-watchdog — updated
**症状**: Step1 将 API 失败和空白混同无 PR，规则5错误宣称返空已合并；Step3a 使用本机不支持的检查字段，失败日志读取失效。
**根因**: 发现列表管道隐藏退出码与 JSON 结构；日志定位混用了 checks 与 runs 的字段合同。
**修改**: 全部仓库读取及严格 JSON 校验通过后才交付目标；未知返回12，合法空数组只表示无待监控。使用真实 bucket/link 字段定位本仓失败 Actions run，读取失败保留未知。版本3.5.3、同release版本检查及旧版本负例同步；真实命令块回归接入既有CI，不改安装引用。

## [2026-11-04] engine-pr-watchdog — updated
**症状**: 固定新版 Skill 后仍可能调用共享旧 main 的 ci-poll，正文与实际守卫版本分叉。
**根因**: Bash 命令写死共享工作树路径，未消费本次实际加载 Skill 的物理来源。
**修改**: 从加载上下文明确提供的 SKILL.md 绝对路径解析同 release 脚本；错误身份、缺失布局或跨 release 脚本拒绝执行；真实毒化旧 main/CWD 回归接入既有 CI。未更新任何现有安装引用。

## [2026-11-04] engine-pr-watchdog — updated
**症状**: gh 查询失败或检查缺失时 ci-poll 仍报告绿色，watchdog 可能继续进入合并。
**根因**: 文本计数把空响应当零失败，消费者只处理 10/11 且把空 PR 状态当已合并。
**修改**: 解析同次 PR JSON，未知返回 12；真实 pending 继续等待，watchdog 对所有非零拒绝合并，清理前再次读取精确终态，关闭未合并只记 failed/FAIL；在既有 CI 执行真实脚本及命令块回归。

## [2026-11-04] douyin-leadgen-101/102/103 — updated
**症状**: Skill 文件已存在，但现入口只允许 Code 失败后接手，不能证明从第一步由 Agent 执行。
**根因**: 方法只描述恢复 broker，与新 Agent-first 执行入口和受控业务原语不配套。
**修改**: 升级八个 Activity 方法、三份工作流及 Commander 配套版本，声明 execute 与恢复的独立准入、原语边界、持久结果及原独立验收。104 不启用 execute；仍标 awaiting-real-run，不以文档或模拟替代实机验证。

## [2026-11-02] engine-worktree / Cecelia 技能分发 — updated
**症状**: Engine、Quality 包退役后，worktree 技能仍指向旧脚本，技能恢复会重新创建旧包目录并发出含失效命令的旧 dev 正文。
**根因**: 技能命令、guard 说明和 Cecelia 分发 profile 没有随实际执行入口与当前中央 dev 合同归位。
**修改**（Brain 任务 b1df0724）: engine-worktree 16.1.1 改用 scripts/dev/worktree/worktree-manage.sh，按实际 main-repo-write/branch-protect 说明安全兜底。Cecelia 仅把当前中央 dev/SKILL.md 物化到 .claude/skills/dev/SKILL.md，8 份旧分发记录转为只读 retired_files 并保留源字节摘要；当前 runtime_files 移除旧 Engine/Quality 路径，按 Cecelia 候选实存归位到 scripts/dev/hooks、lib、worktree 与 Brain codex-bridge，加上原 Workflows 共 13 项，其他 profile 不变。真实 bootstrap 新工作区恢复测试确认不生成 Engine/Quality、正文为当前 coding_workflow 合同；分发回归 33/33 通过，未执行外部模型评测、未发布或同步生产登记。

## [2026-10-24] collection请求归还 — updated
**症状**: Code已产出但独立验收失败后，原停止规则拒绝只读接手和本人清场。
**根因**: 请求确定归还与业务成功、OS全子树停止未分层，正式方法缺精确受限例外。
**修改**: collection/cleanup明确私有归还能力仅准同run一次readback_only与受管cleanup；原FAIL、OSunknown及child未知拒绝保持。共享support变化机械递增12方法及四父/Commander、依赖清单，不改变业务合同或现场权限。实机仍awaiting-real-run。Task1f3。

## [2026-10-24] douyin-leadgen-102 / collection / Commander — updated（显式零评论证据合同）
**症状**: 35f真实零评论分支未打开panel/screen，被原StepDoD拒绝；代码不能按Step key隐式放宽合同。
**根因**: 原方法只描述有评论面板路径，未声明逐VID已证零结果；无数字、禁用或错包也不能据此当零。
**修改**: collection方法0.2.1/活动合同2.5.1，父工作流和Commander0.3.1及方法清单同步；只有显式零替代合同与同run/VID原XML/identity/hash齐全才交0，正数panel/screen、未知拒绝、PG/停止清场不变。真实fixture回归与独立合同评审另留证，未冒称新真机已通过。

## [2026-10-24] wechat-contact-intake — created（候选）
**症状**: 云微信日常 CRM 采集缺少首次联系人与群聊盘点、人工分类和客户归属回写入口；现有扫描可能直接把新联系人设为客户。
**根因**: 联系人渠道、客户主档、采集开关和自动回复没有独立的首次登记合同，历史测试通过也不能证明生产采集名单已就绪。
**修改**: 新增一个业务技能，复用业务仓固定 runtime，覆盖有证据的个人／群盘点、私有审阅分类和增量采集门禁；默认待分类、未知身份不归并、重扫保留人工标记、客户群支持多客户／项目关联，验证状态保留候选。

## [2026-10-22] 101指标合同5.0.0 / 方法0.3.0 / Workflow与陪跑0.4.0 — updated
**症状**: 新增同视频指标强制持久化与读回探针，旧Activity仍无对应输出与后置条件。
**修改**（任务3d0df78b）: 101明确Video.discovery_metrics（运行结果Video.metrics）、专用discovery_metrics及独立完整读回；unknown不填0，重复VID仅相同观测幂等或较新观测更新，保留102进度及历史来源。配套业务合同5.0.0 breaking，同步方法依赖与catalog摘要；102–104及共享支持文件不变。候选实现已补，仍awaiting-real-run，未声明运行宿主已发布或实机验收通过。

## [2026-10-21] deploy 2.0.0 — updated
**症状**: 旧部署说明声称两个仓库完全一致，允许紧急直发，并把 Brain 直接上线描述为正常流程。
**根因**: Skill 未随分组件准入与真实业务验收要求更新，混淆候选、业务成功及生产发布。
**修改**（任务 f0124540）: 改为按实际 SHA 读取入口，区分 CI/候选/业务/生产证据、安卓与 Windows 验收，要求前驱恢复与真实读回；明确待合并机制不能当已部署事实，取消旧绕过 CI 指令，沿用用户已有授权。

## [2026-10-20] 获客12Activity方法 / 4Workflow / 4陪跑 / workflow-commander — updated（原run有界Agent恢复）
**症状**: Code异常已可交同Activity Skill，但Skill/Agent确认失败或产出不符后，现行方法仅规定停止，无法表达用户批准的有限原run续行。
**根因**: 缺少冻结的额外Agent turn政策与跨turn共享原业务额度、精确撤权的合同。
**修改**（任务2c8f9af6）: 12方法续至0.2.0，4Workflow及4陪跑续至0.3.0，通用Commander续至2.1.0；显式冻结agent_recovery.max_additional_turns=1，旧无字段仍一次性。仅双停止已证/原权限和截止内复用原broker与业务nonce；resume一次/native读证两次累计，已resume后仅读回核验；unknown不重派，send_dm/collection partial/能力权限阻断不变。新增冻结配置按真实Activity合同minor续版，并同步12方法activity_version；同步真实依赖及catalog摘要，业务支持文件仍由业务仓维护，不迁移、不冒称发布或实机通过。

## [2026-10-18] multi-platform-publish 1.0.1 — updated（固定发布来源说明）

## [2026-10-18] douyin-leadgen-activity-102-qualification 0.1.4 / douyin-leadgen-102 0.2.6 / wf-douyin_video_processing 0.2.6 — updated
**症状**: 102 Code已新增明确通知duck的有界被动复读，Skill仍要求未知立即拒绝，方法与实现失配。
**根因**: 恢复策略只更新Code，未按决策e62b485e同步Activity方法、Workflow依赖及陪跑说明。
**修改**（任务2639d238）: 明确通知暂态仍为unknown，保存首次原件后最多4×500ms被动复读，fresh原守卫通过才继续；补同run/owner且无活跃录制的最多两次只读broker入口，最多一次原slot resume和独立核验。同步方法清单、调用映射、陪跑及catalog摘要，保业务Activity3.2.0、原评分/资格/账号政策与awaiting-real-run状态。

**症状**: 根技能仍指示正式运行读取相邻手册并覆盖开发目录，与固定发布路由的实际拒绝行为冲突。
**根因**: 生成物来源已锁定，执行说明仍沿用无锁探索路径。
**修改**（Brain 任务 cd5e7802）: 明确固定业务 Git 版本、Skills SHA、`.skills-runtime` 手册与只读对象缓存，区分无锁探索；不改运行脚本或冻结合同。

## [2026-10-15] tree / db-update / notion / dev / credentials — updated（生产层级与投影口径纠错）
**症状**: 旧五层、兼容路由和过时凭据说明混入现行操作，易把提案表当能力树，或修改 Notion 投影。
**修改**（Brain 任务 a2b3101f，批准 5155c28c）: 六层实体与 FK、生产身份及兼容 API 分流按实查更新；局部地图不代替全树；目录自动分批同步并读回名称和关系；知识内容保留 Notion 真身；删除路径 C 的旧 Ability/Feature 注册步骤，凭据字段探查不输出秘密。
**验证**: 全仓 lint、GP 合同层、learning 占位符及 Brain 契约守卫通过；独立审查发现的旧注册指令冲突已修正。

## [2026-10-12] dev 21.14.0 / line-strategist 1.3.0 — updated（建单合同字段）
**症状**: new-task 与裸 curl 旧示例缺少 mutation 分类及地图锚点；旧入口曾误分 coding_review、清空 repo 后被错误仓库 daemon 领取，修复后的入口会拒绝不完整请求。
**根因**: 技能示例没有随 coding_workflow 路由入口的必填合同更新。
**修改**（Brain 任务 d7dc39f9）: 单条/批次计划补 change_kind、map_scope_hint，裸 curl 补 mutation_intent、repo_hint；批次可继承但每条按事实选值，明确 F1 仅为真实 Cecelia 节点示例。未登记/未启用仓库无头建单会被拒，不声称可 queued 等待。

## [2026-10-12] dev 21.13.0 / line-strategist 1.2.0 / harness-* — updated（A3 真身对齐）
**症状**: Cecelia #6356 已退役无头 harness 点火，但技能真身仍指示创建 harness_initiative，照做被入口拒绝；快照同步还会覆盖修复。
**根因**: 前次修改只覆盖 Cecelia engine/workflows 中的 seed 快照；skills 自身的 Brain 契约守卫仍要求 skill-relay。
**修改**（Brain 任务 7d5a5660）: dev、line-strategist 路径 C 改为 coding_workflow + repo + acceptance；先查 runner 仓库配置，不支持则有头 /dev 记账并立即 claim。七个 harness 技能在 description 及正文首段标注只供历史回溯；有头 hooks 不改。更新入口合同守卫并保留 exact-run 安全断言；静态合同对照旧版 0/9、新版 9/9，仓库全部 CI 本地检查通过（lint 两个既有缺 SKILL.md 警告）。

## [2026-10-12] workflow-lifecycle 1.2.0 / skill-factory 工位 / skill-publish — updated（第一阶段起就是 workflow + 陪跑 skill 线）
**症状**: 熟化规定写「①～③ Commander 不用」「S1 不在场」，工厂线光着起 Codex 跑 skill，没有外壳与 Commander；陪跑 skill 只能靠猜名字 `wf-<能力>`，白名单要人手改。
**根因**: 主理人决策 2186700a / 26df670a 修正熟化模型：任何 skill 从第一阶段起就以 workflow 雏形运行（共享外壳准备 → 业务 skill → 共享外壳收尾），Commander 第一天就在；陪跑 skill 由合同 `commander_skill` 指定。
**修改**（Brain 任务 c0fe7e30）: workflow-lifecycle 加「第一阶段起就是 workflow」与「两条熟化线」节，S1 改为先立大流程（合同 + 登记树 + Brain 派发入口）再补业务 skill、Commander 陪跑；clawd-skill-factory AGENTS.md 总表 ⓪ 入口产出大流程合同与派发入口、①～④ Commander 在场，新增经外壳派来的执行单规矩（锁由外壳拿放、`ui-evidence <run_id>-<活动>-original` 读回、最后一行 `WF_DELIVERY`、不 PATCH Brain）；skill-publish 上架 wf-<能力> 时同 PR 设合同 `commander_skill`，白名单由 deploy.sh 自动放开。配套代码：zenithjoy-workspace #2127、cecelia #6350。

## [2026-10-11] engine-pr-watchdog 3.5.0 / engine-ship / hooks/session-start — updated（handoff 下一步四类 + 有头续接）
**修改**（Brain 任务 db556cfa，主理人 2026-10-11 决策）: Step 5.5 的 next_steps 改为带 kind 的对象，四类 resume_headed（有头续接，不派发，进待续列表）/ dispatch_headless（无头派发，自动建子任务，≡旧 task）/ decision / note；handoff 写入从 psql 直写本地库改为 PATCH Brain API（触发接棒 + 回 handoff_next_steps 反馈，unrecognized 即报错重写）。engine-ship 终态说明同步。hooks/session-start.sh 加「你有 N 条待续交接」注入（读 GET /api/brain/handoffs/pending-resume）。

## [2026-10-09] skill-factory 工位 — 通用层故障处置已入仓库，AGENTS.md 列出对象 key
**修改**（Brain project bdec465d 第③棒 dca8ebda）: cecelia PR #6093 合并部署后，经 `POST/PATCH /enablers` 把通用层初始值灌进仓库：新建 android_ui / network / adb_channel / input_method / model_api / feishu_table / openclaw_gateway / host_disk / platform_risk_control / outward_action，合并写 device_lock / account_selfcheck，共 12 对象 20 行，逐个读回核对 0 异常；xian-m4 实测可读。AGENTS.md 列出对象 key 供「依赖对象」选用，初始值表改为仓库读不到时兜底。

## [2026-10-09] skill-solidify / skill-retire — created（固化判定、退役）
**症状**: 五阶段第⑤步固化只有 code-verify（核验代码），缺「哪步写代码、哪步留 AI」的判定；第⑥步退役（决策 9b3b027b）没有 skill。AGENTS.md 两处标「未就绪」。
**修改**（Brain project bdec465d 第⑤棒 182ef650）: skill-solidify：核对计数 reached（固化前 K=30）→ 逐步统计频率 / 失败率 / 形状数 / 近 10 次新分支 / 判据能否机械观测 / 是否不可逆写入 → 贴 code / code_required / ai / ai_for_now / blocked（三条同时满足才写代码、不可逆写入永远走代码、判定层不写死、代码不写坐标，决策 ca9f3d7b / 28ca1f69）→ 频率 × 失败率排优先级 → 每步给探针、反向退化、AI 兜底、开发任务草稿；只判不写代码。skill-retire：两段式，先出建议清单（30 天未跑 / 被取代、要归档的 skill、仓库物件还有谁在用、调度依赖），主理人逐条确认后只移不删地执行。AGENTS.md 两阶段改为就绪，manifest 加入。

## [2026-10-09] skill-publish — created（上架登记）+ wf-<能力> 模板 + skill-distill 产出对齐登记接口
**症状**: 沉淀之后没人负责登记，AGENTS.md 上架阶段标「未就绪」；skill-distill 的产出（kebab-case key、步骤只在 Markdown 里、needs_human 是数组）对不上 Brain 已有的沉淀登记接口。
**根因**: 树 + 仓库 v3.0 第 4 刀（路 B）已在 Brain 做了 `POST /skill-settlement/register`（登记候选 Activity + Steps + 8 灰格 + 待拍板三问），但技能工厂这边没接上。
**修改**（Brain project bdec465d 第④棒 d79d00e4）: 新建 skill-publish：核对验收独立 → 技能库 PR → 按表组装草稿调 `/skill-settlement/register` 登记候选（journey_id 实为能力 id，由 `/workflows` 的 capability_code 查）→ `/activity_uses` 登记依赖 → 到转正门槛的处置表行经 `/enablers` 新建或合并写回并读回核对 → wf-<能力> 提 PR 到 zenithjoy-workspace commander 真身、白名单交有头会话；新增 `templates/wf-capability.md`（链路 / 诊断与计数 / 三档权限 / 流程手册 / 回流）。skill-distill：activity_key 改 snake_case，activity_spec 加 name、inputs/outputs 改数组、needs_human 改 `{cases, alert}`，新增结构化 `steps`（key/order/name/action/inputs/outputs/readback/on_fail），无 steps 不得交稿。AGENTS.md 上架阶段改为就绪；manifest 加 skill-publish。原计划的「树补 Activity.uses 列」取消：`activity_uses` 表与写接口早已存在。
**未验证**: 登记接口未在生产实调（会生成真实候选与待拍板），留待第⑦棒样板实跑。

## [2026-10-09] skill-boundary — created（摸边界，技能工厂五阶段第②步「探索」）
**症状**: 决策 5826ddd7 / 1b469079 定了探索阶段怎么摸边界（三类、每轮混几项、稳定 3 次、上限 20 轮、摸到的写回去），但没有 skill，AGENTS.md 标「未就绪」，探索任务只能报 blocked；处置表的取法还指向不返回 failure_semantics 的旧接口。
**修改**（Brain project bdec465d 第③棒 dca8ebda）: 新建 skill-boundary：第 0 轮按「每一步 × 每个依赖对象 × 三种出错」逐格列清单、每项先写预期、每种造法先证实能造能恢复；造法只用控制器已有命令（抖音控制器现有 close-app / return-safe-desktop，断网、锁屏、切输入法、掉线、抢前台均未就绪，记 not_probed 不卡出口）；轮次规则与五种结论；写回去向；稳定轮与出口（含给验证的 10 个输入）；每轮交付 JSON。AGENTS.md：探索阶段改用 skill-boundary，处置表取法改为 `GET /enablers?keys=`（Brain ≥ 1.389.0）与 `GET /activity_uses`；manifest 加 skill-boundary；skill-explore 不适用项指向 skill-boundary。补第②棒交接镜像。

## [2026-10-08] skill-factory 工位 — count_streak 改走 chain + 并行逐张取，修跑场机上超时
**症状**: OpenClaw 实测 skill-factory 在 xian-m1 上跑 count_streak，卡在拉审计单列表，会话超时无输出。
**根因**: xian-m1 到 Brain 链路约 14 KB/s，全量拉 500 条审计单 1.25 MB 要 88 秒、秋米任务 2 MB 要 123 秒；单张 GET 只要 0.5～1 秒，chain 0.4 秒。旧版默认全量扫描。
**修改**: 执行单与审计单建单都带 parent_task_id=阶段任务；默认只走 /tasks/<阶段任务>/chain + 8 路并行逐张 GET，全量扫描移到 --scan；读不到 Brain 输出 error 并以 2 退出，不当作 0 次。AGENTS.md 同步约定。
**验证**: 15 例全过（新增 3 例：经 chain 配对、默认不全量扫描、无审计单为待核验）；变异「总是全量扫描」被抓红；真接口 xian-m1 由数分钟降到约 2 秒。注：变异测试须 `python3 -B` 或清 __pycache__，同长度替换在同一秒还原会命中旧字节码缓存，本次因此误判过一次。

## [2026-10-08] skill-factory 工位 — 运行记录约定 + 连续通过计数脚本 count_streak.py
**症状**: 验证阶段要「同一版本、不同输入、连续 10 次」，沉淀后重跑要连续 30 次，但没有任何地方记录每次运行用的版本与输入，也没人数；Brain 任务查询接口忽略 project_id / parent_task_id / search 筛选，只能按 task_type 拉取。
**修改**（决策 5826ddd7 / 6ec463c3 / 1b469079，Brain project bdec465d 第②棒 abb80d73）: AGENTS.md 加「运行记录与怎么数」：阶段任务写 K，执行单【执行参数】写阶段 / 计数阶段任务 / Skill@版本 / 输入 / 处置表片指纹，审计单 source_task_id 指回执行单；片指纹算法（第③棒前取「故障处置表」一节）；阶段收尾必须跑计数且 reached=false 不得进下一阶段。新增工位 `bin/count_streak.py`（只读，标准库，Python 3.9 可跑）：经 /tasks/<id>/chain 与正文「计数阶段任务」找执行单，按 source_task_id 配审计单，从新往旧数（版本 / 片指纹变即停、作废跳过、失败即停、重复输入不计、缺字段不计）。运行环境补 gateway_exec 5211 代理与工位同步延迟说明。补第①棒交接镜像 docs/handoffs/202610082240-139107c4.md。
**验证**: test_count_streak.py 12 例全过（MMV 与 xian-m1 Python 3.9）；5 个变异（外部原因不作废 / 片指纹变不清零 / 重复输入照计 / 版本变不清零 / 达标写死）全部被测试抓红；真接口冒烟 MMV 与 xian-m1 均返回正确空结果。

## [2026-10-08] skill-factory 工位 / skill-explore / run-verify / skill-distill — 对齐五阶段沉淀循环
**症状**: 决策 5826ddd7 把技能工厂改成五阶段（试跑→探索→验证→沉淀→固化），但 skill 仍按旧七阶段写：skill-distill「第一次沉淀默认不拆」、只交一个 skill，与「先证明整流程稳定再拆成 activity 链」相反；skill-explore 名为探路，与第②步「探索」撞名，且没人负责写整流程 skill v1；run-verify 交付物缺版本与输入，K=10 连续计数无法核对；AGENTS.md 的 K 值仍是 3～5 / 20～30。
**根因**: 决策更新后只改了 AGENTS.md 的部分段落，各阶段 skill 与运行环境（OpenClaw Codex 运行时，跑场机上 localhost:5221 不通）没有同步。
**修改**（决策 6ec463c3 / 1b469079 / 9b3b027b，Brain project bdec465d 第①棒 139107c4）: AGENTS.md 写入「一条流程的一生」总表（入口、五阶段、退役，每阶段 Commander / 谁干 / skill / 输入 / 产出 / 出口），K 值改 10 / 30，补连续计数、回流、摸边界规则、故障处置表（三层、四分类、取法、表外兜底与转正、通用层初始值）与运行环境；skill-explore 改为「试跑协议」，加载处置表、表外故障登记候选行，收尾写整流程 skill v1；run-verify 交付物加 skill / input / slice_digest / external_cause；skill-distill 改为把冻结 vN 拆成 activity 链（Activity 认定只用 /tree 标准）并产出给 Commander 的 wf-<能力>，故障处置按四分类拆进 Activity / Step，声明拆完重跑 K=30。摸边界、skill-publish、固化判定、清理四个 skill 标「未就绪」，由后续棒补。

## [2026-10-08] douyin-phone-runtime 1.0.0 — 当前账号只读与真实证据

## 2026-10-08 抖音只读 1.0.1

- 修复图片回传占锁超时：桌面XML与前台核对后先原owner精确释放，再回传JPG；保留读取失败与独立审计判据。
**症状**：员工Notion任务能读取账号，但缺少可复用的独立任务收尾与账号证据合同。
**修改**：合并已有共享runtime，新增当前账号读取子流程，明确Brain原任务/运行身份、同屏JPG/XML、本人主页标记、设备锁和独立核验；多阶段任务继续由cleanup收尾。根目录链接到唯一共享真身，技能工厂manifest加载同一份。
**验证**：真实小蓝抖音探路与独立run-verify通过；contract-reviewer独立验收无问题。其他平台、账号切换或对外动作未计入本次验收。

## [2026-10-08] capability→tree 2.4.0 / controller 1.3.3 / mapper 2.2.2 / proposer 1.8.2 / reviewer 1.9.1 — 门面改名 + 部门定义规则
**症状**: 门面 skill 叫 capability，但它管的是整棵树六层（部门→价值流→能力→流程→Activity→Step），名字只覆盖能力一层；
且 doctrine 对部门只有一句话，部门按产品线切（10 个部门 8 个只管一条同名价值流），没有新增 / 合并 / 退出的规则。
**修改**（主理人 10-08 拍板，决策 14512222，任务 8a84cc31）: 门面目录与 name 由 capability 改 tree（旧名 /capability
兼容识别）；流水线 capability-controller / mapper / proposer / reviewer 不改名（只管提案一个能力），仅同步对
tree/references/ 的路径引用；plan / decomp / android-*-leadgen 里的 /capability 同步为 /tree。doctrine v3.3 新增
§4A 部门判定：部门回答「谁负责」、价值流回答「卖什么」，按职能切；两个区域（Cecelia 内驱 / ZenithJoy 对外）；
成立条件、「服务谁」判据（管家部 / 经营管理部）、新增 / 合并 / 退出顺序（Notion 旧页勾 Archive 不删页）；当前名册
只放 Brain areas 表不写进 skill；巡逻新增筛子⑪（部门按产品线切，提醒级）；evals 加三条部门用例（eval 22/26=85%）。

## [2026-10-08] capability 2.3.0 / reviewer 1.9.0 / mapper 2.2.1 / proposer 1.8.1 — 共享 Activity 的合同变更
**症状**: Activity 是共享的，改了它的输入输出会把引用它的其他流程搞坏，doctrine 没有规矩。
**修改**（决策 eb9f8f77 补充，任务 c74d6f26）: doctrine 新增 §19——合同四项（承诺 / 输入字段+来源 / 输出字段+去向 /
读回）+ semver；兼容升小版本直接用、不兼容发大版本逐个流程切换并验证读回（过渡期新旧并存，运行绑定当时版本）、
只一个流程要就分叉成新 Activity；改被 ≥2 个流程引用的 Activity 合同前必须先出影响表。获客样板补「判定」输入来源
变更实例；巡逻新增筛子⑩（版本不一致 SQL + semver / 影响表 / 过渡期人工核对项及所需字段）；设计模式第 5 步加
合同核对；Mode B 接合同变更输入产出影响表；reviewer 加打回项；evals 加一条。

## [2026-10-08] capability 2.2.0 / mapper 2.2.0 / proposer 1.8.0 / reviewer 1.8.0 / controller 1.3.2 — 流程边界两条件 + 定义定稿
**症状**: 巡逻发现 v3.0 的单条件「能不能放下」会把视频剪辑这种能放下但总是连着跑的流水线切碎；「平台不同就是
不同能力」会把抖音、小红书获客拆成两个能力；「定时作业」桶和口号式 Activity 没有判据。
**根因**: 流程边界是运行设计（约束 + 选择），不是纯业务事实，只有约束（能放下）没有选择（分开跑的理由）会过度拆分；
能力是客户买的结果，平台默认只是走法。
**修改**（主理人 10-08 拍板定稿，决策 eb9f8f77 取代 c63688cf，任务 19732857）: doctrine v3.1——§1 写入 Activity /
流程定稿原文；流程边界改为「① 能放下 且 ② 有分开跑的理由（节奏 / 资源 / 一对多·多对一 / 等人）」，默认同一流程，
附七行接缝样例表；§0 改为「Activity 和能力只看业务事实，流程边界看约束加运行理由」；能力边界改为平台默认是走法；
获客样板改为能力「智能获客」下四个「抖音·…」流程，补安卓多平台发布、视频剪辑对照；巡逻⑥⑦降为提醒、新增⑧定时作业桶
⑨口号式 Activity；Mode E 第 3 步按两条件；evals 新增三条并修正平台即能力；家族引用同步。

## [2026-10-07] capability 2.1.0 / mapper 2.1.0 / proposer 1.7.0 / reviewer 1.7.0 / controller 1.3.1 — 两个问题定层 + 设计模式
**症状**: 2.0.x 用「Activity 三测试 + 异步规则」判层，获客被画成「一个流程 7 个 Activity」，关键词 / 对标被登记成
两个能力；主理人讨论后认定这些画法不对，且 skill 不能在设计新东西时预先拆结构。
**根因**: 「换执行者 / 异步」不是业务事实，按它切会把能停下的接缝连成一个流程；「能力下只有 1 个流程属正常」
「多个执行体不等于多个流程」把执行器的编排当成了层级依据。
**修改**（主理人 10-07 晚拍板，决策 c63688cf，任务 8bc8d65a）: doctrine v3.0——能力 = 客户买的结果（找法不同同一
能力、平台不同不同能力）；问题一「能不能放下」定流程边界，问题二「有没有能验收、能从这里重来的结果」定
Activity；三测试与异步规则退役、旧说法作废；获客样板重写为抖音智能获客四个流程 + 问题一接缝表 + 问题二样例表
+ 去重规则 + 现状（wf-run.sh 顺序跑 ①②③）；新增 §18 / Mode E 设计模式；Mode D 巡逻改用两个问题并加筛子⑥⑦；
step-cutting.md 改为两个问题扫刀；evals 加获客四流程 / 判定与采集同流程 / 一个脚本跑多个流程；家族冲突句同步修正。

## [2026-10-07] capability 2.0.1 — 获客样板按真实脚本更正
**症状**: 2.0.0 的 doctrine §11 获客样板与 step-cutting.md 切刀记录表把判定 / 评分写成「独立 agent 捞池子」、
顺序写成「评分 → 触达 → 配送」、归位当 Activity，依据的是未核实的说法。
**根因**: 样板没对照 xian-m4 / MMV 上的真实脚本。实际是 harvest-keyword.sh 逐个视频同步调用判定 AI，
batch2.sh 落池后立即调用评分 AI，只有 outreach-tick.sh（crontab 每 30 分钟捞线索池）真正异步。
**修改**: 样板改为一个流程、三类执行者，7 个 Activity（预检 → 发现 → 判定 → 采集 → 配送（落池）→ 评分 → 触达），
逐个标「怎么启动」；归位按测试②降为运行收尾 Step；判定是 Activity 的依据改为 换执行者 + judgment_status
写回 + 可单独重判；错误画法与反模式加「把同步调用的 AI 当成独立 agent 流程」；切刀记录表同步更正；
注明生产库「评分 → 配送」登记顺序是反的。

## [2026-10-07] capability 2.0.0 / mapper 2.0.0 / proposer 1.6.0 / reviewer 1.6.0 / controller 1.3.0 — 判层标准升级为六层
**症状**: /capability 是全系统判定"一个东西属于哪一层"的唯一标准，但规则文件还停在旧词（Golden Path、
line、骨干 3–5 步、挂片、工序词黑名单），与 Brain 现行六层真表（部门 → 价值流 → 能力 → 流程 →
Activity → Step）对不上；Step 0 还在读已下线的 `/journeys`、`/golden-paths`；mapper 附录另抄了一份旧 doctrine。
**根因**: 树和表已经按六层重建（迁移 520~529），判层标准没有跟着改，进门判定和巡逻缺一把共同的尺子。
**修改**（主理人 10-07 拍板，决策 0cee5452，任务 f2fe13ae）: doctrine.md 主体改写——总原则"按做成了
什么判，不按谁做、怎么做判"、六层一句话定义、Activity 三测试（交接/结果/重试，依据 APQC PCF/BPMN/
Temporal）、异步规则、一次运行算法、agent 换代码、智能获客正反样板、巡逻模式、旧词→新词对照表；
step-cutting.md 改为 Activity 边界扫刀（关键词获客 8 个 Activity 样例）；SKILL.md Step 0 改读六层真表、
新增 Mode D 巡逻（五个规则筛子 SQL）、触发词加判层/巡逻；mapper 删除附录副本改引用 doctrine，
proposer/reviewer/controller 中与新标准冲突的旧判据改为引用 doctrine。

## [2026-10-02] workflow-authoring 1.0.0 — OpenClaw 创建与更新工作流

用户在对话中发起创建／更新 workflow，按 Brain 六阶段回执自动接力；复用现有目录与开发流程，整链验证后事务登记。包含可重试调用器和本流程六活动定义生成器，来源真身在本仓库，Cecelia 保留验收快照。

## [2026-10-01] dev 21.11.0 / capability 1.3.1 — 新增 Phase -1「归位」，建单统一走 /projects/:id/tasks
**症状**: 有头会话里主理人随口说"去做 X"，/dev 只能人工先判断这句话该挂哪个现存 project（还是要
新建一个），再手动拼 payload 建单；GTD Project 模型（决策 ee4842a6/3feeae3e）上线后，裸建
`POST /tasks` 也拿不到自动的 `project_id`/`sequence_no`/`depends_on`。
**根因**: `/dev` 只有"带 --task-id"（Brain 已派发）一条入口，没有"没有 task-id、人随口一句话"
时自动归位的一步；`/capability`"下一步（拍板后）"只写了"点火 capability-controller"，没讲清
该怎么建单。
**修改**: cecelia 侧新增 `POST /api/brain/projects/locate`（embedding 优先、800ms 超时/无 key 回退
中文 bigram 关键词打分，判 attach/create）+ `POST /api/brain/projects/:id/tasks`（project 下一步
建单，自动填 project_id/sequence_no/depends_on，链 2afa6d69 棒3，任务 8a40825a）。`dev` 21.11.0：
Phase 0 之前新增 Phase -1，没带 --task-id 先 locate → attach 时一步建单、create 时先建 project
（挂 KR）再建第 1 棒，拿到 task-id 再进 Phase 0 claim；带 --task-id 跳过本节。`capability` 1.3.1：
"下一步（拍板后）"补一句——点火产生的 task 走 locate 归位 + `/projects/:id/tasks` 一步建单，
不裸建 `POST /tasks`。

## [2026-09-30] openclaw douyin-phone-runtime（三份副本）— 手机锁被占改为 DEVICE_BUSY 约定，Brain 排队重试
**症状**: 0930 09:15 实证：苏彦卿任务 160d1a2a（小彩）派出时，小彩正被另一张秋米测试任务 8ecb8384 持锁；agent 预检通过、`lock-acquire` 失败后按技能"拿不到锁就返回 blocked"直接收尾报「受阻」，Brain 收割器判 completed_no_pr——活没干账却销了。主理人：手机有活时，任务接了之后应该等待，而不是说受阻。
**根因**: 技能对"锁被占"只有自然语言的 blocked 收尾，没有机器可读的回报约定；Brain 看不到西安 Mac 本机文件锁（采收/触达 cron 也会持锁），收割器只能按退出码判完成。
**修改**: 快速预检第 2 步与「手机锁与清理」节改为 DEVICE_BUSY 约定：`lock-acquire` 失败 → 只读回读一次 `lock-status` 确认持有者，不重试抢锁、不 sleep 等待、不做任何手机操作，最后一行只输出 `DEVICE_BUSY owner=<持有者> serial=<序列号>` 后结束；WORKER_RESULT 协议下照返 blocked 并原样带这一行。Brain 侧配套 cecelia PR（收割器见标记回队 5 分钟后重试、派单前同机串行）。三份副本同步改。Brain 任务 5ad81457。

## [2026-09-29] openclaw douyin-phone-runtime（三份副本）— 截图只回传 JPEG + 节点断连核实后重试一次
**症状**: 0929 实证：agent 用 `file_fetch` 回传原图 PNG（荣耀 1200x2664 约 3MB，base64 约 4MB），与指令同走节点 ws 通道，西安上行约 315KB/s → 30s 超时 → 后续指令排队 15s 超时 → 网关判 node disconnected；节点约 1 秒即重连，但 agent 按技能规则直接收尾判失败。
**根因**: 技能只要求"回传控制器返回的路径"，控制器此前只产原图 PNG；技能对 DISCONNECTED / gateway request timeout 没有"先核实重连再重试"的分支，"连续截图失败立即停止"被当成断连的处置。
**修改**: 新增「截图回传与节点断连」节：回传一律 `file_fetch` 控制器输出的 `jpg=` / `*_jpg=` 路径（控制器侧由 zenithjoy-workspace 配套 PR 生成宽 720/质量 70 的 JPEG 副本），禁止回传原图 PNG（正文明确要原图时须放宽超时 ≥60000ms）；无 jpg 行按 screenshot inaccessible 重截；断连时先 `nodes status` 确认已重连，只读步骤直接重试一次，写操作（私信/发布/切号/锁/录制）先只读核对上次是否已生效再决定，仍失败才收尾。clawd-media / clawd-jinoshengyuan-social-media / clawd-zenithjoy-shared-social-media 三份同步改。Brain 任务 aaa6163d。

## [2026-09-28] workflow-lifecycle 1.1.0 — 入库 + 统一四套口径 + Commander 进退场
**症状**: 讨论"新活怎么从跑通走到代码化、Commander 何时进何时退"时，仓库里并存四套口径（技能工厂七阶段、workflow-lifecycle S1-S5、COMMANDER.md 熟化四态、获客搭建标准 脚本→ADB→Kotlin），互不引用；且 workflow-lifecycle 自 0912 起只在本机、从未入库；四套里没有一套定义 Commander 何时退场。
**根因**: 各框架在不同颗粒度（动作/workflow/判例/步骤）上各自长出来，没有对照表；Commander 只定义了"进场"（救火 S2、审计 S4）。
**修改**: 原样入库后升 1.1.0：新增四套口径对照表与实现阶梯 L0-L4；Commander 扩为五档在场（不在场→陪跑救火→审计→抽样→异常召唤），给出按步骤退场（L3 + code-verify 通过 + 连续 K 轮零新判例 + 能报"判不了"）、整条降档、自动重进判据，异常召唤档永久保留；附行业对照（workflow-use / Skyvern / Stagehand、分级自治）。阈值 K/M 为草案待拍板。Brain 任务 592910f5。

## [2026-08-02] harness-contract-proposer 9.19.1 — local_api 模板与硬规则对齐
**症状**: 9.19.0 正文要求 Fleet `DB_URL`、真实 migration 和 signup/login 自举，但同一 Skill 的 local_api 示例仍使用 `$DB`、直接 INSERT 业务数据且没有会话自举；同步时还会再次删除 Cecelia 已补的 `android_realmachine` 枚举。
**根因**: 新规则只加在领域约束和 Reviewer 条款，没有同步改写 Proposer 最常复制的 E2E 模板；SSOT 落后于 Cecelia 的 9.17.1 本地枚举补丁。
**修改**: local_api 模板改为 attempt-scoped `DB_URL`，先跑仓库真实 migration/schema bootstrap，再启动 API、通过真实 signup/login 创建两个临时 cookie jar/tenant，最后走真实业务入口与时间窗 DB oracle；恢复 `android_realmachine` 枚举并加机械回归守卫。

## [2026-08-02] harness-contract-proposer 9.19.0 + harness-contract-reviewer 9.10.0 — Kernel local_api 资源闭环
**症状**: 真实 Kernel canary 已完成 planner/GAN/generator 并打开全绿 PR，Evaluator 却因合同要求操作员预注入 `DB_URL`、两组 `AUTH_COOKIE` 和 `TENANT_ID` 返回 `needs_context`；即使补上隔离 Postgres，空库也没有业务 schema。
**根因**: 合同技能只要求第三方 repo 显式传数据库 URL，没有定义 attempt-scoped 空库初始化和业务登录自举；Reviewer 因此把预存 session/tenant 当成合法环境前置放行。
**修改**: Proposer 要求 local_api E2E 只消费 Fleet 注入的短期 `DB_URL`，先运行仓库真实 migration/schema bootstrap，再通过生产同形 signup/login/onboarding 动态创建临时用户、cookie jar 与 tenant；禁止预注入长期业务状态、复制生产数据或假设 sidecar 自带 schema。Reviewer 新增第 23 条镜像打回规则，将缺 migration、自举登录或依赖 `AUTH_COOKIE*`/`TENANT_ID*` 的合同判为 REVISION。

## [2026-07-30] harness-controller 2.10.0 — updated：Run 回写全面切换 canonical run_id
**症状**: Controller 每个阶段都向 `relay-runs/:initiative_id` PATCH 中间态；同一 initiative 有多条历史 run 时，一次进度上报会批量覆盖整段历史，Judge 请求也无法证明裁决属于哪条 run。
**根因**: Skill 只保存 initiative 聚合身份，没有接住 Brain canonical create 返回的 `run_id`，前台模式甚至把无 initiative_run、PATCH 404 当作正常路径。
**修改**: Step 0 幂等取得、校验并持久化 `HARNESS_RUN_ID`，恢复时复用 receipt；全部进度/verdict/PR URL/终态 mutation 改走 `/relay-runs/by-id/:run_id`，Judge 显式传 `run_id`，identity 缺失或 task 归属不符 fail closed；Brain 契约 CI 新增回归断言，永久禁止 initiative-addressed PATCH 回流。

## [2026-07-26] harness-evaluator 1.32.2 — updated：统一 E2E 解析、跨仓 runtime 与 attempt 证据归属
**症状**: Harness 的测试金字塔、ratchet、evaluator 各自解析 `Test Contract`，同一条 sprint E2E 在不同 gate 中被分别判成已登记或孤儿；evaluator 在非 Cecelia 仓库执行时还依赖不存在的本地脚本，导致合法合同在 Judge 前被基础设施自举死锁。
**根因**: 合同路径解析存在多份实现，且 Skill 只描述调用 Cecelia 仓内脚本，没有把唯一解析器作为可执行 runtime 随 Skill 一起交付。
**修改**: 同步 1.31.0 的 evidence ownership 规则并补齐所有 PASS/FAIL verdict 的 attempt 绑定；1.32.x 统一唯一 `## E2E 验收` 段与多个 bash fenced block 合并语义，并在 Skill 内嵌与 Cecelia canonical extractor 字节一致的 Node.js runtime，运行时先落 `/tmp` 再执行，因此 Claude/Codex/Grok 及跨仓 worker 均走同一套结构化证据解析，不从自然语言猜测。

## [2026-07-24] golden-path 1.1.0 — created：GP 体系判定门面（想法→合格定义）+ doctrine 唯一权威版
**症状**: 主理人丢一个粗想法想定义成 Golden Path 时没有入口——mapper 只接「切整个领域」、proposer/reviewer/controller 是无头流水线只接已命名 GP，scoping（判定粒度）从未部署过；「什么叫好的 GP」判定标准散落 mapper 附录/scoping/proposer 三处互相不引用。实测账本恶果：golden_paths 表 14 条里混着工作包/工厂件/加厚动作，3 组撞格重复，10 条锚点损坏（journey_id 空 6、挂 deprecated 1、悬空外键 3），无一条有承诺式骨干。
**根因**: GP 体系只建了后段（提案→对抗→demo），缺前门判定 gate；判定标准无唯一权威文档；且判定类工作从不装载 journeys 已拍板 line→GP 地图，在真空里判"是不是路"（v1.0 eval 中连 AI 也把图上已有的 F5 指挥舱/F3 夜间体检重新发明成"新路"）。
**修改**: 新建 golden-path skill（三模式：A 提炼=想法→判定链→承诺式骨干→GAN 三镜头对抗→呈拍板；B 划分=一坨东西→line/路格子坐标；C 概念答疑），references/doctrine.md 收编全部判定标准为唯一权威版（三问法/两把尺子/三反模式/承诺式骨干/场景八格/归位五关/七动作），1.1.0 迭代新增 §1.5 Line 判定、§1.6 判定链、Step 0 先装地图铁律（判定结论必须落格子坐标）、旧词 Ability/Feature 对齐、FR/NFR 归属、凌驾 steps 之上仅三样（路级断言/Gate/横切件）。Eval：14 条真实账本清洗，v1.1 10/10（对照 baseline 7/9，并纠出人工参考答案两处误判）。后续单独 PR：mapper/scoping 退役收编（退役不与新增混提交）。

## [2026-07-17] janitor 2.1.0 — daily 清单加第10项 docker 容器/镜像清理
**症状**: us-mac 磁盘可用一度掉到 19-22Gi/228Gi，第2次因磁盘紧张被动处理（第1次是07-15的23G preview泄漏）。排查发现 OrbStack 虚拟磁盘占 59G，容器 rw layer snapshot 损坏一度导致 docker 清理命令卡死；复核时该损坏已自愈，但更根本的问题是 janitor.sh daily 清单 9 项完全没有 docker 容器/镜像清理，Exited 容器和旧版镜像 tag 会无限堆积不会自动回收。
**根因**: janitor 的清扫清单是历史沿革的 9 项（日志/npm/brew/tmp/git分支/worktree），从未覆盖 docker 层——这是结构性缺口，不是一次性事件，只要有容器化部署（cecelia-brain 蓝绿部署每次 bump 版本都留一个旧 tag）就会持续复发。
**修改**: daily 模式新增第 10 步：`docker container prune -f` 清理 Exited 容器 + 删除未被任何容器（running/stopped 均算）引用的旧版 `cecelia-brain` 镜像 tag，显式排除 `latest`/`blue-fallback`（部署回滚用）；docker 不可用时优雅跳过不中断其余 9 项。修复过程中用 `bash -c` 实测发现并修掉一个真 bug：`$var` 紧跟全角标点（无 ASCII 分隔）在 macOS 自带 bash 3.2 下会把变量值渲染成乱码字节（proven-to-fire 抓到，与变量取值无关，纯粹是 3-byte UTF-8 全角逗号与变量替换相邻触发的解析问题），改为 `${var} |` 分隔后验证正常。同步补 4 条测试断言（TOTAL_STEPS=10/prune命令存在/tag保护逻辑/降级跳过逻辑），并顺手修了 `__tests__/janitor_orphan.test.sh` 里一条断言旧版本迁移前遗留的过期断言（软链接目标校验字符串从 `cecelia` 改成 `zenithjoy-skills`，反映脚本仓库已迁移的现状）。

## [2026-07-17] golden-path-mapper 1.1.0 — 归位模式 Mode2 + 承诺地图体系 doctrine 补丁
**症状**: mapper 只覆盖「切一个新领域」（Mode 1），主理人日常更高频的问题是「这个新东西该归到哪条已有路的哪一步」——没有对应流程，只能凭经验口头判断，容易把一次性事件塞进高频路骨干、或把共享前置复制进每条路造成分叉。
**根因**: 昨天首版（#151）只定型了切分侧（三问法+挂片三规则+归位四步+动骨干豁免），归位侧的判定链（频率对齐/场景覆盖/共享前置裁决/动作类型分类）从未系统化，散落在口头约定里，AI 判断时经常漏判。
**修改**: ①新增 Mode 2（归位模式），触发词：归位、这个加到哪、放哪个golden path、XX算什么、帮我看看XX属于哪；流程=读 Brain 现有地图（不可达则退化为读文档）→ 五关判定链（频率判据→三问法→承诺翻译测试→四问归家→输出归位裁决单）→ 拍板后按 db-update 落账，裁决前不写库；②doctrine 附录追加四块：七动作总表（贯穿/加厚/修复/动骨干/退役/探索spike/置换，供归位裁决单「动作类型」字段引用）、场景牌组（承诺×八场景矩阵，proposer必填/reviewer逐格过牌，空格=红灯）、频率判据与共享前置裁决（步骤频率必须等于路的触发频率；一次性进场链独立成公司级「首次成功路径」GP，禁止把共享步骤复制进每条路前面）、例外与铁律（止血例外24h内补裁决/软格子eval+judge+人工抽样显式标软/账本写入必须是流水线自动副作用禁「记得手动更新」）。Mode 1 原有内容零删改，纯增量。

## [2026-07-14] arch-review 1.2.0 — 部署配置漂移探针（decision be038f9e 铁律配套）
**症状**: 「验证过了、汇报完成了、隔天又崩」复发 5+ 次——每轮完成只验证运行时当下状态（容器 env 对、进程连对库），下次正常部署/重启把状态冲掉。eval 首跑即抓到活漏洞：com.zenithjoy.api plist DATABASE_NAME=cecelia 与运行时 zenithjoy 漂移（issue b2cce1ac）。
**根因**: 持久化配置（.env.docker 双仓、deploy 脚本默认值、LaunchDaemon plist、GitHub 仓库变量）与运行时状态之间没有任何巡检方核对一致性，验收标准只看「现在跑得对」。
**修改**: 4A 新增第 9 项探针C【部署配置漂移】：docker inspect / launchctl print 取运行时 env，对比持久化源推导值；关键变量运行时≠持久化 🔴 开 Issue，持久化源互相矛盾 ⚠️。eval 实跑修正 5 处：.env.docker 主仓+部署根两份都比且互 diff、launchd 扫全量 plist 不按 manifest（会漏 zenithjoy 系）、sed 取整段代替 grep -A20 截断、gh variable 验 exit code、不存在的部署脚本跳过不卡住。探针C 与 A/B 同为非代码类，「无 packages/brain/src」时照常执行。

## [2026-07-14] harness-contract-proposer 9.12.0 + harness-generator 7.10.0 + harness-evaluator 1.24.0 — 禁 mock 被改的边三棒接力（刀2）
**症状**: 接缝层 bug 全 mock 单测结构性抓不到——#3830 recovery 钩子被剪断、#3848 sprint_dir 跨节点传递丢失、#3808 completed↔queued 状态振荡、#3840 PR 池不幂等，四起事故全长在模块↔模块/代码↔DB 的接缝，测试全绿真机全炸。
**根因**: 合同层对"被改的那条边能不能 mock"零约束——mock 出来的邻居永远配合，真邻居才翻脸；下游 generator/evaluator 也没有对应的执行/执法条款。
**修改**: ①proposer 9.12.0 新增硬规则「禁 mock 被改的边」：本单涉及调度/状态机/跨模块数据传递/生命周期钩子/DB写路径之一 → 合同 failing test 必须不 mock 被改的边（真 Postgres/真相邻模块，只许 mock 更外层无关依赖），合同必含 `## 禁 mock 边清单` 段逐条列禁 mock 的边（空清单须写理由，仅纯UI/纯文档类允许），自查 checklist 第 9 条；②generator 7.10.0 TDD 纪律加执行规则：清单内的边 vi.mock/stub 命中即违约（CONTRACT IS LAW），需真 PG 的测试按合同放 integration 命名/位置，CI 由 brain-integration job 起真 Postgres 跑；③evaluator 1.24.0 新增 Step B-1.8b 机械核查：读清单 → grep 测试文件 vi.mock/jest.mock/stub 目标 → 命中 = CONTRACT-IS-LAW FAIL（含证据文件+行号），清单缺失但涉接缝改动 = contract_invalid 归责 GAN。

## [2026-07-14] harness-controller 2.7.0 + engine-ship 16.4.0 — 毕业步（sprint 测试入册永久池，刀1b）
**症状**: cecelia 主仓上线 test-pyramid-guard 后孤儿棘轮锁 0——sprints/ 下留测试的 PR 会被 CI 拦红，但 relay 与有头两条路径都没有"毕业"动作，PR 到 merge 前测试仍留在 sprints/ 下必然撞闸。
**根因**: 主仓 scripts/graduate-sprint-tests.mjs（tests→tests/regression/<slug>/、e2e-verify.sh→scripts/smoke/e2e/<slug>.sh）已就位，但两条交付路径的 skill 都没接线这个机械步。
**修改**: ①controller 2.7.0 Step 6 在 judge PASS 后、SHA 锚定与 merge 前插入毕业机械步（仓库存在 graduate 脚本才执行，无则跳过如 zenithjoy-workspace；跑脚本→commit"chore(quality): 毕业 sprint 测试入册永久池（纯 rename）"→push→ci-poll 等绿再锚定），并给 SHA 锚定条款加与 update-branch 对称的毕业 commit 豁免（git diff --stat HEAD~1 证明纯 rename 零内容变更 → re-anchor 不触发 Step 4 全量重评）；插点依据=evaluator B-1 固化 e2e-verify.sh 之后、merge 之前是唯一时点。②engine-ship 16.4.0 新增 §1.5 毕业步（有头路径）：harness_mode=true 跳过（relay 由 controller 负责）；本分支 sprints/*/tests/ 或 sprints/*/e2e-verify.sh 有新增文件且 repo 有 graduate 脚本 → 逐 sprint 跑毕业 → commit+push（此时 PR 已开、watchdog 未接手，追加 commit 重触 CI 属正常）。

## [2026-07-14] arch-review 1.1.0 — 台账-现实一致性双探针（handoff 0714 刀4）
**症状**: 台账漂移无人察觉——journeys Path2/Path4 updated_at 停在 05-22 与持续 merge 的 PR 脱节 46 天；golden-path-2-smoke.sh 还在测已删除的飞书流程，与 07-07 去飞书决策打架。
**根因**: arch-review Mode 4 只巡 repo 代码结构（且有「无 packages/brain/src 则跳过」前置），Brain DB 台账与现实的一致性没有任何巡检方。
**修改**: 4A 新增第 7/8 项：探针A【台账新鲜度】journeys.updated_at 落后该线最近 merged PR >7 天 ⚠️ / >21 天 🔴 开 followup；探针B【smoke 一致性】e2e_test_path 脚本 grep 近 60 天 decisions 废弃关键词，命中 🔴 开 Issue。前置跳过改为只跳代码类检查，探针查 Brain DB 照常执行；任一探针 🔴 → verdict 不得 HEALTHY。

## [2026-07-14] harness-report 6.7.0 — Phase B 翻牌义务（handoff 0714 刀3）
**症状**: 台账只在点火时写、交付后不翻牌——journeys 表 Path2/Path4 updated_at 停在 2026-05-22，Path2 定义还是已废弃的飞书版（与用户 07-07「去飞书改本地」决策打架 46 天）；journey_features「视频/图文内容判定门槛」status=planned 而现实已合并 11 个 PR；「Step3 绑飞书」status=done 而方案已废。
**根因**: harness-report Phase B 有写 journeys/journey_features 的代码路径，但「翻牌」从来不是强制步骤——报告阶段只加新记录不翻旧状态，台账漂移无人察觉。
**修改**: Phase B 新增「翻牌义务」强制清单（关键步）：①Feature status 按 evaluator verdict 翻牌（禁止交付后仍 planned）；②journey step 回写 + journeys.updated_at 必刷；description 与 decisions 冲突 → 标待人工确认 + 开 issue；③smoke 一致性核对（e2e_test_path 脚本测已废弃方案 → 开 issue）。完成标志追加「翻牌清单」输出，空清单无原因 = 关键步失败。

## [2026-07-14] harness-contract-proposer 9.10.0 + harness-contract-reviewer 9.5.0 + harness-controller 2.5.0 — 真实链路四硬规则（handoff 0714 刀2）
**症状**: Contract 断言 ≠ 生产现实——07120952-line02-content-judgment-gate 合同 8 条 BEHAVIOR 里 5 处外部调用全用 force_result/force_timeout/假图顶替，没有一条真调 Gemini → 模型下线(#1269)/API 格式错(#1271)全漏过；DoD 用 body 传 tenant_id，真实 Android agent 发 x-agent-id header，测的永远绿、真的从没人碰(#1267)；windows_wechat 通道存在但 #1256 的 sprint 没路由过去，合并后真机爆 5 个致命 bug。
**根因**: 合同阶段对"真实调用方 shape / 第三方真调 / mock 豁免透明化 / 环境路由"四件事零强制，pipeline 的"完成"定义到 evaluator PASS 为止照不到生产现实。
**修改**: ①proposer 新增「真实链路四硬规则」节+自查 checklist 第 8 条：规则A 真实调用方请求 shape 段（DoD 认证字段与生产调用方逐字段一致）/ 规则B 第三方至少真调一次（真 key 真请求真响应校验）/ 规则C mock 豁免显式登记（## 未覆盖真实链路清单）/ 规则D target_environment 强制路由（微信 RPA 必 windows_wechat，Android 通道未落地前真机段必入清单）；②reviewer Golden Path 覆盖审查新增第 14-17 条逐规则打回判据 + 第 6 维领域清单补两行；③controller Step 3/Step 7 把未覆盖清单原样转呈 PR 描述与最终报告，禁止静默。
## [2026-07-14] harness 七棒 EVA v2 批量修复 — updated
**症状**: EVA v2 重打分（均分 55.4→67.0，RUBRIC/BASELINE 首次入库 docs/eval/）暴露 30 余处缺口：planner 枚举 2/3 跑非法+恢复路径 299 行穿透+未定义变量 bug；generator Red 阶段与 relay 现实脱节+TDD 可事后补标；controller cost 条文空转+judge_verdict 仅 2/30 落库；proposer 自查可被标题式格式骗过（d063b3e5 实证）；reviewer 判定点 3 行登记全静默漏写+放行全角 bug 脚本；evaluator verdict 无真跑证据；report 被 mjs 降级脚本架空+英文 Placeholder 逃逸守卫。
**根因**: 自查普遍是"自觉 checklist"无机械闸；跨棒协议留真空（多代码块拼接/PR 带 task id/rubric 7 维）；回写动作缺对称条文（judge_verdict）或缺数据源（cost）。
**修改**: 七棒同批落地——planner 8.15.0（发货前机械闸+四态出口+FR 语义反例+bug 修）/ generator 7.9.0（Red 双分支+防补标+Step 6.7 门禁自查+update-branch+FAILED 接线）/ controller 2.6.0（cost 诚实化+judge_verdict 上报+pr_opened 留痕+PR 带 task id 验收+gan 7 维质量门+report 行明细）/ proposer 9.11.0（自查三补丁+拼接语义+禁文本自证+三源加载）/ reviewer 9.6.0（判定点回读自证+RESULT_FILE 参数化+bash -n 审查+第 6 维收紧+中文强制）/ evaluator 1.23.0（verdict 带 exit_code+log_tail+detached HEAD 固化分支+awk 正则放宽+变量表补行）/ report 6.8.0（placeholder 英文指纹+RESULT_FILE 参数化+learnings 计数核验+Phase B 核验+mjs 共存声明）。系统级 5 项移交 cecelia 侧（见 docs/eval/BASELINE-2026-07-14.md）。

## [2026-07-13] harness-generator 7.8.0 + harness-contract-proposer 9.9.0 — updated
**症状**: Generator 开发 RPA 代码时盲写——容器内 vitest 绿≠真机能跑,微信 UIA/几何类改动反复真机炸、来回修二十几轮;合同层"真机真收真回"断言没有统一可执行 oracle,evaluator 无法机检。
**根因**: RPA 快验通道(cecelia #3839/#3843 + zenithjoy-workspace #1270/#1272,已上生产并真机验收)修好了路,但 proposer/generator skill 一个字没提——通道存在与否 Generator 不知情,"不盲写"靠人记得而非系统保证。
**修改**: ①proposer 领域验证规则新增「RPA 快验通道 dev-verify」小节:windows_wechat 等真机 RPA 类合同至少一条 [BEHAVIOR] 必须写成快验通道回执断言(exit_code=0+stdout 领域内容,含防作弊注记);②generator 新增 Step 5.5:碰 RPA 执行路径的 sprint 在 push 前必须经 POST /api/brain/rpa/dev-verify 真机自验(RPA 快验通道纪律),回执贴进 Test Evidence。

## [2026-07-12] line-report v1.0.0 — created（按 Line 维度的经营日报/周报/月报）

**症状**: 系统只有垂直领域报告（daily-report=Line04 客户销售复盘、ci-patrol=CI 健康巡检），没有跨 Line 的经营视角报告——主理人无法回答"每条 Line 今天/这周/这个月完成了多少任务、做了多少决策、和上一周期比怎么样"（用户 2026-07-12 提出，/plan 判 Initiative）。
**根因**: Brain 里数据齐全（tasks/decisions/journeys），但缺聚合层：①Line=journey 的映射只存在于 Memory；②tasks 列表 API 不带 status 过滤时缺 payload/completed_at 字段且截断在旧数据；③约 3/4 completed 任务没盖 completed_at、decisions 无硬归属字段——没有一个 skill 把这些坑封装成可复现的取数+归属纪律。
**修改**: 新建 line-report skill：Step1 取数脚本（因 repo 政策 .py 走 /dev，脚本以 markdown 内联块存于 references/fetch-script.md，运行时落 scratchpad；带 status 过滤取全字段、updated_at 兜底盖章缺失并计数、smoke/deprecated journey 排除、Asia/Shanghai 自然日/周/月窗口+等长环比）→ Step2 语义归属补齐（硬字段优先，推断必须标注，禁止静默丢弃）→ Step3 模板输出（总览表/分线明细/未归属/数据口径四段）。附 references/line-registry.md（Line 编号↔journey 映射+归属关键词）、report-template.md、无头模式（[LINE_REPORT] 定时触发）。
**eval**: 2 用例（今日全线日报、Line2+4 周报）× with/without 对照：with-skill 10/10 (100%)，baseline 83.3%（漏未归属节+口径未披露 completed_at 缺章导致完成数低估），with-skill 平均快 177s。

## [2026-07-12] golden-path-controller / golden-path-proposer / golden-path-reviewer v1.0.0 — created（GP loop T3：AI 自提 Golden Path 提案三件套）

**症状**: 「AI 自提 Golden Path」模式已定稿立项（cecelia decisions cb6be3f6/b416bfb3，架构 docs/architecture/2026-07-12-golden-path-mode），但三镜头对抗流程只在朋友圈试点会话里手工编排过一次，未沉淀成 skill——`golden_path_proposal` task_type（T2 接线）派发后无 controller 可选。
**根因**: 试点是会话内手工编排，提案/对抗/收敛/demo/回写各环节的纪律（判级规则、REFUTE 反驳权、findings_log 归档、无 MAX_ROUNDS）只存在于记忆和 scratchpad。
**修改**: 新建三个 skill：①golden-path-controller——复制 harness-controller 2.1.0 横切纪律（append-only 台账/phase-event 自报/文件接力脚本 vendored/四态出口/Step 0 装载恢复/收尾 tmux 自杀），Step 主线替换为 探索+判级→提案→镜头分级扇出对抗（内部小改 1v1；碰真机/客户/钱三镜头）→收敛→HTML demo（docs-center 发布）→PATCH golden_paths converged+findings_log（含 REFUTED 条目及归属，只存不算分）；②golden-path-proposer——产物契约=提案文档（现状标注必须引用代码证据/Gate 前置/验收断言/判定点登记表），修订轮逐条核销或带证据 REFUTE；③golden-path-reviewer——沿用 rubric+VERDICT 结构，GP 专属 5 维（现状真实性/路径完整/断言可验证/判定点完备/风险与门），镜头参数化 LENS=tech/product/risk/solo，收敛轮兼裁 REFUTE。朋友圈试点 v2.1 提案终稿从 session scratchpad 抢救入 repo 作 golden 样例（golden-path-proposer/examples/moments-golden-path-v2.md）。无 MAX_ROUNDS 纪律保持（DoD N3）。
**eval**: 三个 skill 触发词与 harness-* 系列有区分度（golden path 提案/GP 对抗/镜头审查 vs 合同/GAN/sprint），lint 跨 skill 相似度检测通过；主要触发方=Brain relay loadSkill 按 task_type 机械选择，非语义触发，recall 以接线测试（cecelia T2 的 F2 断言）为准。

## [2026-07-11] engine-pr-watchdog v3.3.0 + harness-controller v2.1.0 — 收尾自杀式 tmux 关窗

**症状**: 有头派发的 tmux 会话跑完任务（handoff 写好 + Brain task status=completed）后不会自己关掉所在的 tmux 窗口，全靠控制会话手动 `send-keys /exit` + `tmux kill-session` 才能收尾。2026-07-08/09 派发的 T2/T3/T4 三个任务就因为控制会话没盯到底，空转了两天没人关。
**根因**: /dev 路径 A/B 终态（engine-pr-watchdog Step 5.5 写完 handoff 之后）与路径 C 终态（harness-controller Step 7 report）都只负责把工作状态收尾干净，从未处理"自己所在的 tmux 会话该由谁关掉"，这个动作此前只存在于控制会话的人工习惯里，没有机器化。
**修改**: 两个 skill 的收尾流程真正最后一步各加一段 bash：检测 `$TMUX` 是否非空 → `tmux display-message -p '#S'` 读自己会话名 → 用 `(sleep 2 && tmux kill-session -t "$SESSION_NAME") & disown` 延迟后台自杀（避免截断尚未输出完的收尾信息）→ 读不到会话名或 tmux 不存在则降级为 echo 提示，不阻塞收尾判定；非 tmux 环境直接跳过。engine-pr-watchdog 新增 Step 5.6，harness-controller 在 Step 7 末尾原地追加。

## [2026-07-11] harness-controller v2.0.0 — 重写（自我进化 P3→P5 试点首刀）

**背景**: skill 分层自我进化蓝图的 P3→P5 试点：controller 从 1.0.0 到 1.9.0 共 9 版全是踩坑打补丁式修订，正文里散落大量历史事故叙事（N4/run4/#3540 实证……），横切纪律（台账 / 进度上报 / phase-event / 文件接力）分散在四处，阅读时序与执行时序脱节。
**修改**: 整体重写重组——①新增「横切纪律」独立一节（A 台账+进度上报 / B phase-event 自报 / C 文件接力），各 Step 只引用不重复；②Step 0 拆出 0.3 前台点火防护 / 0.4 恢复规则子节；③Step 1 验收清单从"两段+四项扩展"合并为五项同权清单；④历史事故叙事压缩为短引用（事件号保留）。
**不变量**: 操作规则零新增零删除；13 个 bash 块原样保留；全部 API 契约字符串（relay-runs / phase-event / judge / staging-e2e / skill-relay）原样保留；check-brain-contract.sh 全过。
**流程**: 走 rewrite/* 分支（decision e6c57e2f，非 cp-* 不 auto-merge），人工 review diff 批准。

## [2026-07-11] harness-controller v1.9.0 — Step 4 补 evaluate_verdict 上报
- 症状：initiative_runs.evaluate_verdict 全 NULL——controller 只在 Step 7 终局发 judge 的 verdict，evaluator 裁决只活在台账文本里，机器不可读，skill 自我进化没有基准线。
- 根因：cecelia#3754 前写侧根本不接这个字段；写侧接住后 controller 没有发送动作。
- 修改：Step 4 evaluator 出裁决（含 fix loop 每轮重评）后立刻 best-effort PATCH relay-runs 带 evaluate_verdict（PASS/FAIL/FIXED 原样发，Brain 侧归一+COALESCE 覆盖）；Step 7 注明不必重发。

## [2026-07-11] line-strategist v1.1.0 手册阅读纪律 + 首次入库（skill 分层配套）
- 症状：line-strategist 目录一直是未跟踪状态（不在 repo 里但已被 sync-skills-snapshot.sh 当 SSOT 源），且军师没有"读哪层手册"的纪律。
- 修改：①目录首次正式入库（SKILL.md + evals）；②frontmatter 补 version；③Step 1 末尾加「手册阅读纪律」——只读操作层（line 作战手册 + 全局操作 skill），不读台账层（Notion Notes [LineXX][台账]/learnings/历史 handoff）。

## [2026-07-10] 九要素 T5：判定点写库通电（harness-contract-reviewer v9.4.0 / harness-contract-proposer v9.8.0 / dev v21.8.0）
**症状**: 判定点登记表模板 07-07 已进 proposer(9.6.0)/reviewer(9.3.0) 合同层，但 `decisions category=judgment` 至今 0 条——登记表写在合同 markdown 里就死在合同里，账本保鲜守卫（T1）的「判定点活性」指标（近 30 天新增 judgment 条数，0 = 学习回路断电告警）没有任何数据源；/dev 的对抗深挖与 PrepPRD 完全没有判定点概念，e035dad8 第②条「误判后果严重的判定点升拍板点请教用户」从未落地。
**根因**: 模板刀只落了"写进合同"，没落"写进库"——缺写入方（谁在什么时机把登记表行变成 judgment 记录）与 /dev 侧入口（拍板点升级 + PrepPRD 段）。
**修改**: ①reviewer 9.4.0：Step 5 APPROVED 后新增逐行解析合同判定点登记表 → POST /api/brain/strategic-decisions category=judgment（跳过表头/示例/N-A，失败只 WARN）；②proposer 9.8.0：登记表加机器可解析约定（行自含语义/示例行前缀/⚠️ 严重后果标记 + judgment-pending-user notes 约定）；③dev 21.8.0：综合呈现两流改三流（判定点流，严重后果升拍板点）+ 大功能 PrepPRD 加判定点登记表段 + 确认后路径 A/B 写 judgment（路径 C 由 reviewer 统一写不重复）。E2E：真实合同样例跑 Step 5 解析脚本，判定点行真实落库 category=judgment。

## [2026-07-10] wechat-cs-troubleshooting v2.0.0 瘦身 + 新增 windows-agent-diagnostics v1.0.0（skill 分层 P0）
- 症状：wechat-cs-troubleshooting 长到 30KB，约六成是历史台账（PR 号/实证时间线/自省记录），操作层被淹没，"活台账"模式让 skill 无限增生。
- 根因：教训记录与操作手册混在同一层，缺少"台账进 Notion Notes、正文只读、攒批定期重写"的分层纪律（决策见 memory handoff_skill_layering_self_evolution_0710）。
- 修改：①§1 已解决全录/§2 实证细节/§4.5 守卫架构/§5 memory 索引迁 Notion Notes（[Line04][台账] 前缀 3 条，Type=Learning，已验证 15 个关键标识可检索）；②skill 瘦身为纯操作层（关键事实+已解决速查表+未解决薄清单+诊断法+起手式），frontmatter 声明"新教训写 Notes 不写回本文件"；③跨线通用诊断通道（session0/1 边界、schtasks、日志编码、截图 ground truth 铁律）抽出为第一个全局 skill windows-agent-diagnostics。

## [2026-07-10] harness-report — updated（九要素 T11：Step 8 learning 模板修真 + 接通 learnings 数据管道）
**症状**: Step 8 用 heredoc 静态模板生成 learning.md：四类目全是「（无 / 填写…）」占位符，「下次预防清单」三条每次一模一样（硬编码文本非真实总结）；且只写 git 文件从不调 Brain API——harness 产出的结构化复盘永远进不了 learnings 表（T9/T10 修好的那条数据管道）。
**根因**: 模板填充式生成没有强制 AI 回顾本次 sprint 真实记录，占位符照样能通过「learning.md 存在」的出口核验；DB 写入步骤从未设计过。
**修改**: harness-report 6.4.0 → 6.5.0 — Step 8 改为 AI 回顾台账/GAN 轮次/fix 记录/CI 往返后亲自撰写；Step 8c 运行时占位符守卫（命中 → DONE_WITH_CONCERNS）；Step 8e 原子条目 POST /api/brain/learnings-received（必带 task_id 挂谱系，issues_found 故意不传防多余 fix task）；Step 8f capture_atoms 探测式 best-effort（T10 入口落地后自愈）；CI 新增 lint-learning-placeholders 闸门（fixture self-test 6/6，proven-to-fire）拦占位符原文与预防清单整段照抄。

## [2026-07-09] dev — updated（新增 Phase 0 --task-id 立即 claim）
**症状**: Phase 2.5 GitHub 撞车检查上线当天，同一个 task（f30dace8，session resume 孤儿 worktree 自愈那个 bug）又撞车了一次——这次是人工交互式 `/dev` 流程和 Brain 自身的 tick 自动派发同时处理了同一个 task，各自独立开出 PR #3665（人工，已合并）和 #3663（Brain 自动，事后关闭），实现方式完全不同（worktree list 校验 vs .meta 文件方案）。
**根因**: `POST /api/brain/tasks` 建的任务默认 `status='queued'` 且 `claimed_by=NULL`；Brain tick 循环每 2 分钟扫一次这个状态的任务自动派发到容器跑 headless claude。注册后如果不立刻上锁，2 分钟内必被 tick 当"无主任务"抢走——这不是查重能防的问题（两边在各自开始时都还没有分支/PR 可查，Phase 2.5 的 `gh pr list` 检查天然查不到），唯一有效防线是注册后立刻 claim。系统本来就有现成的 `POST /api/brain/tasks/:id/claim` 端点和 `claimed_by` 乐观锁，只是没人在注册后调用它。
**修改**: 新增 Phase 0（有头模式第一动作，早于 Phase 1/PrepPRD）：收到 `--task-id` 立即 `POST /tasks/:id/claim`；成功则继续，409（已被抢）则停下告知用户查证，避免在已经跑着的任务上再做一遍。version 21.6.0 → 21.7.0。

## [2026-07-09] dev — updated（新增 Phase 2.5 GitHub 撞车检查）
**症状**: 2026-07-09 同一个 PRD（补齐 task/issue 创建入口的 journey_id 写入）被 4 个独立并发 session 各自实现，产出 4 个内容几乎相同的 PR（#3658/#3659/#3660/#3661），其中 3 个还各自和 main 冲突或 CI 真实失败，靠人工事后 `gh pr list` 才发现撞车并清理。
**根因**: dev skill 路径 A/B 的 Phase 2 上下文查询只查 Brain 的 tasks/decisions/journeys，从不查 GitHub 上是否已有人在做同一件事——Brain 查询看不到"另一个并发 session 已经手动开分支在改"这种状态，导致撞车只能靠运气或事后发现。
**修改**: 新增 Phase 2.5「GitHub 撞车检查」（三路径共用，PrepPRD 前必做）：`gh pr list --search "<关键词>" --state open` 查语义相近的 open PR；查到接近可合并的就认领而非重新实现；查到 stale/冲突/CI真失败的就先关旧 PR 注明重复再动手。version 21.5.0 → 21.6.0。

## [2026-07-08] skill-evaluator — updated（新增 Form B 结构化输出模式 report_data）
**症状**: Form B 网页服务（员工上传 skill zip 自动出报告）需要机器可读的结构化数据来画「输入→skill 内部逻辑→输出」的 n8n 式连线图，但 skill-evaluator 只出人看的 markdown 报告，渲染器无从画图。
**根因**: skill 缺一个稳定的结构化输出契约（report_data schema），尤其是把 skill 的真实执行流程表达成一条可渲染的 pipeline（load 读数据 / judge 判断 / gate 硬闸 + 全部前置 vs 穿插判定）。
**修改**: 新增 references/report-data-schema.md 锁定 report_data pipeline schema（input / loadMode / kernelName / pipeline[按来源方式 库·文档·API·上下文 + 具体来源名] / outputs / verdict / stats / nextSteps / health），SKILL.md 加 Step 7b 结构化输出模式 + description 提及。验证：headless claude 拉起改后 skill 靠自读 schema 即吐出合法 report_data（16 步 pipeline 全合规、JSON 直接解析零加固），渲染器正常出图（40 节点 + 箭头 + 三段带 + 全图弹窗），未走 fallback。

## [2026-07-08] daily-report-cs — renamed to line04-cs-reply
**症状**: daily-report-cs 名字前缀跟 daily-report（日报生成 skill）太像，容易被误认成同一套东西的两个模式，实际它是完全不同职责的"Line04 客服实时对话"内核。
**根因**: 命名未按 Line 层级化约定，两个语义不同的 skill（"customer report" vs "customer talking"）撞了几乎相同的名字。
**修改**: `daily-report-cs/` 目录整体改名 `line04-cs-reply/`，version 1.0.0 → 1.1.0，明确标注已接入生产 wechat-draft.ts（PR #1181）。后续朋友圈回复板块升级时按同一命名法沿用 `line04-cs-moments`。

## [2026-07-08] line-strategist — created
**症状**: 系统缺"谁决定下一个任务"的角色——派发链纯 FIFO 无 ability/line 感知,PR 终局后无人根据结果判定下一步,推进方向全靠主理人人脑。
**根因**: 推进项模型 PR3(军师 producer)此前设计为"全局大军师日批",2026-07-08 主理人 9 条决策重定型为 Line 级原子军师+事件驱动,需要一个承载该角色的 skill。
**修改**: 新建 line-strategist skill:事件驱动决策环(防抖→四查快照→优先级阶梯不跳级→自审 confidence 阈值→执行→决策留痕晨报聚合),跨 line 登记不执行,DRY_RUN 干跑模式。Eval 12/12 (100%) vs 基线 10/12。

## [2026-07-08] harness-controller — updated
**症状**: controller merge PR 后不会产生 staging_e2e 任务，staging→production 放行层自 07-05 relay 迁移后已悬空超过 10 天（消费该任务的旧 LangGraph 图早已停用），zenithjoy 侧新代码上线后缺少 staging E2E 回归验证这道关卡。
**根因**: 唯一能派生 staging_e2e 任务的代码（原 mergePrNode._spawnStagingE2eTask）躺在已停用的 harness-task.graph.js 里，relay 单 session skill 接力模式取代 LangGraph 编排后没人调它。
**修改**: harness-controller Step 6 merge 确认后（自己 merge 或发现已被外部合并两条路径都算）新增 best-effort 调用 cecelia 新上线的 `POST /api/brain/harness/staging-e2e` 端点，恢复该层任务产生入口；version 1.6.0 → 1.7.0。

## [2026-07-08] wechat-cs-troubleshooting — updated（新增 §2.J：自愈重启后欢迎回来确认屏无自动点击）
**症状**: rog 生产实测：清理进程残留后通过正规入口重启 line04 客服，UIA 死区自愈逻辑自动触发一次微信重启，重启后卡进 `mmui::LoginWindow`（title=微信）的"欢迎回来"确认屏（账号已登录，仅需点"进入微信"，不需要密码），listener 心跳持续 `locked=True sessions=0`，生产完全收不到客户消息，直到人工点击"进入微信"才恢复。
**根因**: `find_weixin.py` 的 `is_privacy_locked()` 只做检测，没有自愈/自动点击逻辑；该状态和真正的隐私锁密码验证共用同一窗口 class/title，代码目前无法区分也无法自动跳过。
**修改**: §2 新增条目 J，记录现象、根因，以及三种自动点击方案失败的排除记录（`click_input()` 无效/`InvokePattern.invoke()` 报告成功但控件无视觉响应/复用 `_click_screen_point` PostMessage 方案坐标未命中疑似 DPI 缩放偏差），为下次实现自愈补上排除清单；已建 Notion issue e78d98bc（P1）跟进代码修复。

## [2026-07-08] daily-report-cs — created
**症状**: daily-report skill 生成的是"聊天记录→日报"，报告体、全量 system prompt（~15k tokens），不适合实时客服场景（客户一句话进来要几秒内回一句话），且完整版报告类字段（两层日报/资料范围模块/变更记录）客服场景用不上。
**根因**: 判断内核（A1-A4/四感/推进信号/询价分级/高风险识别/事实边界+资料缺失句式库）本身是通用的，缺的是"单轮、短输出、可控延迟"的裁剪版本。
**修改**: 从 daily-report v1.5 裁出判断内核，砍掉日报结构件，输出格式改为"一条可发送回复+内部判断标签 JSON"。15 客户×3 模型档实测：gpt-5.4-mini 首响 p50≈2s、总时长 p50≈3.5s、零编造，配合代码层兜底（JSON 缺失重试+post_check 编造检测出口+escalate 安全默认值）后，高风险客户转人工 3 遍复测 100% 稳定命中，内部标签准确率追平更贵的 reasoning 档模型。测过 Claude Haiku 4.5 / Gemini 3.5 Flash / Gemini 3.1 Flash-Lite / DeepSeek v4-flash 作为更快候选，均未跑赢 mini（Haiku 4.5 在当前 prompt 封装方式下有 60% 概率拒绝执行/输出元评论，暂不可用）。

## [2026-07-08] wechat-cs-troubleshooting — updated（新增 §2.I：卡住打不开 vs 读不到会话）
**症状**: 2026-07-08 排查 P0 客服丢消息/自愈重启两个 bug 期间，CI `job3 真机气泡可读性 gate` 在 xian-rog 上连续两次（含一次 rerun）报 `bubbles=0`/`session list 里找不到 文件传输助手`——表面看和 §1.1 UIA 树塌缩、§A CRM 破坏 UIA 是同一症状（读不到会话）。
**根因**: 已用代码走读排除是当次 PR 代码把 rog 微信杀挂（改动只在 `run_real_listen()` 主循环，job2 的 dryrun 路径 `run_dryrun_inject()` 完全不碰）。用户下午上机核实：这次是**微信窗口本身直接卡死打不开**，跟"窗口在但 UIA 读不出内容"是两种完全不同的根因，旧台账没有区分这两态，容易误诊。
**修改**: §2 新增条目 I，明确记录"卡住打不开"和"读不到会话"是两个不同现象、排障时要先分清；并指出现有自愈只覆盖"进程在但UIA读不到"和"树塌缩"两态，都假设窗口是活的，"窗口完全无响应"目前没有自愈路径，后续复现需要补窗口无响应检测。

## [2026-07-07] harness-controller — updated（v1.4.0：Step 0.3 前台点火防护）
**症状**: 07-06 infrastructure 前台点火 harness 任务 8e281976：payload 缺 orchestrator 字段被 Brain 41 秒标 terminal failed（missing_orchestrator_flag），前台 session 浑然不觉继续裸跑当 controller，进度上报全 404（v2 run not found）还硬走——Brain 记账与实际执行彻底分裂。
**根因**: controller 的前台接管路径没有任何注册后核验：不查任务是否已被 Brain 判死，不认领任务（queued 停留会被下一 tick 捡走双 spawn），也没写明"前台无 initiative_runs 行、上报 404 属预期"。skill 声称"两种触发行为一致"，但前台缺少 Brain dispatch 自带的建档与状态机保障。
**修改**: Step 0 新增 0.3 前台点火防护段——a. GET 任务确认未被标 failed（failed 即停，禁止带死任务裸跑）；b. queued 则 PATCH status=in_progress 认领防双跑；c. 写明前台无 run 行时 relay-runs 上报 404 是预期行为（relay-watchdog 只扫 initiative_runs 行，不会误重点火），Brain 侧前台建档端点落地后更新本段。

## [2026-07-07] skill-creator — updated
**症状**: sync-skill-to-notion.py 注册新 skill 时，数据被误写进 _smoke-test-skill 脏记录（daily-report 注册时实锤，此前 harness-controller 描述也曾污染同一条）。
**根因**: Brain API GET /api/brain/skills 无视 name= 查询参数返回全表，脚本取 existing[0] 直接 PATCH——找不到目标时误伤列表第一条；且 limit=5 使已存在 skill 也可能查不到导致重复建行。
**修改**: 改为全量拉取(limit=1000)后客户端按名字精确匹配（兼容 / 前缀），匹配不到才 POST 新建。函数级三用例验证：新建走POST/已存在走PATCH/斜杠前缀兼容。

## [2026-07-07] skill-evaluator — created
**症状**: 员工在 Codex/ChatGPT 上做的 skill 交来后无人能系统验收：说不清包几条功能线、输入依赖是否真实存在、有没有内部矛盾/编造红线；0707 日报 skill 四轮人肉评估花了一整天才理清。
**根因**: 缺一个把"功能地图解构 + 逻辑校验 + 断言合同 + 评估管线"固化成流程的验收工具，每次评估都从零手搓。
**修改**: 新建 skill-evaluator（SKILL.md + 6 references）：Step0 归一化（Codex/ChatGPT/Claude 三格式）→ 功能地图（逐线输入依赖审计）→ yes/no 梳理向导（答案转二值断言合同，无头保守替判）→ 8 类逻辑校验（含"样例也是条款"矛盾扫查、全文件清扫、单列纪律）→ full 模式三配置模拟+3遍投票评分 → 验收报告（功能地图第一屏）。Eval：拿日报 skill v1.2 当考题（14 项已验证缺陷为标准答案），3 轮迭代 8/10→9/10→10/10，最终召回 11/14（H 级 4/4 全中），baseline 对照 5/10；全程只读红线守住。

## [2026-07-07] daily-report — created
**症状**: 用户上传的客户日报 skill（v1.1-7.6）只在会话里流转，无仓库注册、无版本管理、无评测留痕。
**根因**: skill 由外部制作，从未走 skill-creator 注册流程进入 zenithjoy-skills。
**修改**: 经 5 轮 Eval 迭代（15 样本小型回归 × 7 模型 × 159 Run）后以 v1.5.0 注册。相对上传版：推进信号判档规则、价格量级禁令、隐含资源承诺越界判定、H2 收口矛盾修复、Eval 纯二值化+3遍多数投票、收口优先范围限定、资料缺失标准句式库、scripts/post_check.py 后置编造检查器。评测结论：Claude/Sonnet/GPT-5.5 通过；gpt-5.4-mini 独立模式 45/45 零编造；DeepSeek v4-pro 需独立模式+检查器兜底。完整报告: https://docs.zenjoymedia.media/daily-report-skill-eval-0707/
## [2026-07-05] repo-audit — updated（check-ci.sh coverage 门禁判定扩展到 vitest/jest config）
**症状**: zenithjoy 给 dashboard vitest.config.ts 加了 coverage thresholds（真实门禁、proven-to-fire），check-ci.sh 仍报 no_coverage_gate 误报。
**根因**: 脚本只 grep .github/workflows/ 找 thresholds，而 vitest 的门禁惯例写在 vitest.config.* 里（`vitest run --coverage` 自动读 config），workflow 里根本不会出现该关键词。
**修改**: THRESHOLD 判定增加第二来源——find 仓库内 vitest.config.*/jest.config.*（排除 node_modules，maxdepth 4）grep thresholds/coverageThreshold；任一来源命中即视为有门禁，并在 ✅ 输出里打印门禁所在文件。局限（保留 heuristic）：不校验每个跑 --coverage 的 app 都各自有门禁。

## [2026-07-05] dev / harness-planner / harness-controller / harness-evaluator / harness-generator / cecelia-harness-debug — updated（relay lockdown 契约对齐 + Brain 契约 CI 守卫）
**症状**: cecelia #3554（2026-07-05）上线 orchestrator 硬校验后，/dev 路径C 点火模板缺 `orchestrator: "skill-relay"` 字段——任何新 harness_initiative 会被 Brain 秒拒（terminal failed / missing_orchestrator_flag），路径C 实质断链；同时多个 harness skill 仍以 LangGraph 图为现行编排语义描述自己（planner 自称"Brain executor Layer 1 节点"、evaluator 称 env 由图注入等），与 relay 单 session 现实矛盾。
**根因**: skills 仓库与 cecelia Brain 分属两 repo，契约变更靠人脑同步；#3554 的 ROLLOUT NOTE 明确要求先改 skills 侧再部署 Brain，实际 Brain 先部署了，协调发布断档；且此类跨 repo 漂移没有任何机器守卫，只能靠人发现。
**修改**: ①dev v21.4.0 点火 payload 补 `orchestrator: "skill-relay"` 硬性字段 + 警示说明；②harness-planner v8.13.0 / harness-controller v1.3.1 / harness-evaluator / harness-generator / cecelia-harness-debug 全部改为 relay 唯一编排语义，LangGraph 表述统一加废弃标注；③新增 `.github/workflows/scripts/check-brain-contract.sh` 契约一致性守卫并接进 lint-skills CI（proven-to-fire：首跑即抓到 generator/evaluator 两处人工漏网的残留），后续 cecelia 侧契约变更 PR 必须同步更新该脚本断言。

## [2026-07-02] harness-planner — updated（v8.12.1：补回 review_required 字段，修 SSOT↔镜像历史漂移）
**症状**: cecelia real-env-smoke 的 b22-review-required-smoke 失败：harness-planner SKILL.md 缺 review_required 字段——发生在镜像同步 v8.12.0（cecelia #3510）之后。
**根因**: review_required（B22：planner 判断 evaluator PASS 后是否需人工确认）当年直接改在 cecelia 镜像里、从未进 SSOT——SSOT 与镜像早已分叉；用 SSOT 覆盖镜像时把该字段覆盖丢了，而 Brain graph 仍消费 planner verdict JSON 的 review_required。
**修改**: SSOT Step 3 最后一条消息补回 review_required 字段 + 判断规则（true=新功能/UI/行为变更需人工确认；false=bugfix/重构/配置/文档自动合；默认 false）。教训：镜像同步前先 diff 双向差异，镜像可能藏有 SSOT 没有的功能字段。

## [2026-07-02] harness-planner — updated（v8.12.0：A1 加载整条 line 历史约束进合同 + 修 Step 0.3 NFR 坏查询）
**症状**: harness 一会儿好一会儿坏——每个 sprint 的 planner 只看自己新合同，Line04 五条客服铁律（不进群/不回自己/防假成功/后台静默/租户隔离）和本 line 已验收行为对 proposer/generator/evaluator 完全不可见，新 sprint 会回退/破坏已验收的行为；且 Step 0.3 的 NFR 查询 `GET /decisions?category=nfr` 是假通的门。
**根因**: ①planner 全流程没有任何一步读 invariant / 累积 FR（验收一次性，没沉淀复用）；②`GET /api/brain/decisions` 路由实际读的是 `decision_log`（LLM 审计日志 9 万+ 行）而非 `decisions` 表，且忽略 category 参数——拉回的是审计噪音。
**修改**: 新增 Step 0.4「加载整条 line 的 invariant + 累积 FR」——step（golden-path-decisions）/ journey_feature（invariants?target_type=journey_feature）/ area（invariants?level=area）三源 invariant 合并去重 + `GET /journeys/:id/golden-paths` 聚合累积 FR，注入 sprint-prd.md「## Invariant 约束」「## 累积 FR」两段（每行 `- [标签] 铁律文字（来源: 层级）`，此格式即 E1 的解析契约）；无数据写占位"（本 line 暂无历史）"优雅降级；两段不计入 Thin Slice 100 行上限。Step 0.3 坏查询改为 golden-path-decisions?category=nfr + abilities/:id/decisions（jq 过滤）双源，并加禁止使用坏端点的警告。Eval 11/11 (100%)（旧版基线 6/11），核心行为断言：Line04 五条铁律真实从 DB 走到合同。

## [2026-06-29] wechat-cs-troubleshooting — created
**症状**: 微信客服一连串问题（不回复 / 读不到会话 / 客服模块显示未安装 / 客户全黑名单改不了 / staging 看不到机器 / 新装 agent 旧进程没杀）反复排查，多个不同根因的 bug 被混在一起说，已修的和没修的分不清，用户每次都要重新理一遍"到底解决了没"。
**根因**: 缺一份把 line04 微信客服系统【已解决 vs 未解决】分清的活台账——读会话（UIA 树塌缩，已修 1.0.72）、回复（离屏 _open_chat，未修）、未安装假象（preflight 并发/旧 listener 没杀，未修）、全黑名单（接管默认 bug，未修）、环境错位（安装包写死生产 vs staging 库）各是独立根因，没台账就反复重诊、反复混淆。
**修改**: 新建 wechat-cs-troubleshooting skill（知识 catalog，非客观输出，eval N/A）。固化：系统三层链路 + 关键环境事实、已解决项（根因+修法+PR/版本）、未解决项（按卡人程度排序，含根因+计划）、session-1 诊断复用法（schtasks /it、GBK 日志 base64 读法）、排障起手式（怀疑顺序）。声明为活台账，每次排查后回来更新。

## [2026-06-24] codex-login — created
**症状**: 西安 Mac 上 codex team3(subodou)账号登不上、跑任务报认证失败;排查耗时极长,反复在"网络/出口/中转/账号"之间打转。
**根因**: ①team3 access_token 过期 + 老 refresh_token 已被轮换作废(refresh_token_reused),只能重登;②国内机器连 auth.openai.com(登录/刷新端点)被地域封 403,但 API 端点其实是通的——缺这条认知导致误判为"网络全坏";③缺一份"怎么修登录"的 runbook。
**修改**: 新建 codex-login skill,固化:四条心智模型(地域只封登录端点/refresh_token 一次性轮换/干净出口判定)、三种失败分诊、codex login + localhost:1455 回调投递重登法、防复发(单机持有+只读同步)、报错速查表。
## [2026-06-19] dashboard-deploy — updated（触发率冲到 100%：补"改了内容要它生效=部署 vs 新建/修bug=开发"区分）
**症状**: 去 DA 换真实词后触发 eval 已 90%，但还差 1 句——"Cecelia 的 dashboard 更新一下，设备页加了新字段"没触发（介于开发和部署两可），用户要 100%。
**根因**: 描述没明确区分"已改好的内容要部署生效"(=触发) 和"还在新建组件/修bug"(=开发不触发)，模型对"改了X更新一下"这类摇摆。
**修改**: description 加一句明确判据——"用户说'dashboard/设备页/某页面 改了/加了字段/加了内容，更新一下/让它生效/让它显示出来/上线' = 部署已改的东西，必触发；只有'新建/做一个/加组件/写新功能/修bug'这种还在写代码没说上线的才是开发(走/dev)不触发"。用修好的触发 eval **每句跑 3 次取多数**实测：**recall 100%(10/10，每句 3/3 全票)、specificity 100%(10/10，每句 0/3)、准确率 100%**。10 个开发/运维近似负例(加组件/修bug/部署后端/重启brain/配电脑等)全部正确不触发。

## [2026-06-19] wechat-uia-silent-send — updated（方向检测物理不可能→永久废弃 REPLY_DIRECTION_CHECK，不回自己靠未读角标，纠正"ListItem 子元素/校准后重开"中间错结论）
**症状**: skill 里多处留着一个过时的中间错结论——"消息是 ListItem，方向看【行内气泡子元素的左右偏移】，真机校准 incoming/outgoing 判据后【再开启 REPLY_DIRECTION_CHECK】"。这会误导后人继续花时间去"校准后重开方向检测"，而这条路根本走不通。
**根因**: 之前的认知只走到"消息气泡是 ListItem 不是 Text"就停了，推测能靠 ListItem 内部"行内气泡子元素左右偏移"判方向，标成"待校准后重开"。这是个被后续真机进一步 dump 证伪的中间结论，但 skill 没回头改。2026-06-19 xian-rog 真机逐条 ListItem 全 dump 证明：ListItem 是叶子（子元素=0，根本没有"行内气泡子元素"）、聊天区无头像、收发 `automation_id` 完全相同（都=`chat_message_list.qt_scrollarea_viewport.chat_bubble_item_view`）、ListItem 满宽 → 微信 4.1.8 的 UIA 里收发消息无任何可区分特征 = **没有方向信号**。方向检测是物理不可能，不是阈值/校准问题。
**修改**: 把"方向检测"节、变更记录、调试指引、禁止使用表里所有"行内气泡子元素 / 校准后重开 REPLY_DIRECTION_CHECK"措辞改成最终真相——(1)「方向检测」节标题与正文改为"UIA 无方向信号→方向检测物理不可能→REPLY_DIRECTION_CHECK 永久废弃（非待校准后重开）"，补 dump 实测证据（子元素=0/无头像/automation_id 相同/满宽），并讲清"不回自己"一直靠**未读角标机制**（自己发的不产生未读角标→scan_unread 路径1 只对有角标会话动手），唯一"回自己"风险=自回复风暴（故障模式1，content 追踪 bug，不碰方向)；(2) 变更记录顶部加 2026-06-19 终结结论行，并把旧"⚠️待修:改找 ListItem+校准后重开"行标为"已被进一步 dump 证伪"；(3) 调试指引「方向检测判反」根治改为"物理不可能→废弃，不回自己靠未读角标，自回复风暴另见故障模式1"，旧 PR #797 那条加覆盖说明；(4) 禁止使用表加一行「REPLY_DIRECTION_CHECK 气泡方向检测=UIA 无方向信号，物理不可能，永久废弃；不回自己用未读角标」。不动 description frontmatter、不删未读角标机制（路径1）、不删故障模式1 描述。

## [2026-06-19] dashboard-deploy — updated（描述去掉误导词 DA，换用户真实说法 + 跑通触发 eval）
**症状**: 上一版描述把"DA"当主触发词加进去，但用户澄清"DA"是语音/手滑的误导词、他根本不用，真实说法是 dashboard / 中控 / 前台 / 前端。另外 skill-creator 的触发 eval 在本机一直跑出 recall=0% 的假结果，没法量化验证。
**根因**: (1) "DA"非用户真实词汇，是噪音；(2) skill-creator 的 run_eval 在本环境两个调用 bug——① subprocess 没设 `stdin=subprocess.DEVNULL`，裸 `claude` CLI 傻等 stdin 行为异常；② 测试用唯一命名临时命令，但真 skill 已安装，模型触发的是真名 `dashboard-deploy`，harness 找临时名永远不匹配 → 假 0%。
**修改**: description 删除所有"DA"，触发词改为用户真实说法（dashboard/中控/前台/前端/ZD）。用修好的自测脚本（裸 claude + stdin=/dev/null + 匹配真 skill 名 + grep 流缓冲 + 检测到即 kill 防执行部署）跑 20 句真实词 eval：**recall 90%（9/10）、specificity 100%（10/10）、准确率 95%**（仅"dashboard 更新一下设备页"这种开发/部署两可的句子没触发）。skill-creator 上游与本副本逐字节相同，无可升级版本；两个 eval bug 待另行修进 run_eval。

## [2026-06-19] dev — updated（立「哨兵(回归守卫)死规矩」）
**症状**: 反复出现的病——bug 修了但没留下"会报警的守卫"，换台机器/换个人就再犯。守卫一直靠人/AI 每次自觉判断（=祈祷），没有像 test 那样的死规矩管谁写/啥时候/写哪/谁卡。环境接缝（真机/生产 env/真实调用方）尤其裸奔，因为 CI 是干净假环境根本测不到。
**根因**: dev skill 只有 regression test（逻辑类守卫）一种形态，缺「环境类守卫=运行时/启动自检，打包进程序」的概念，更缺「机器闸门：PR 碰环境接缝却没带自检→CI 红」这条强制；接缝清单虽已在 pre-PRD/Contract 要求，但没规定每条必须配一个 proven-to-fire 的守卫。
**修改**: dev/SKILL.md（21.2.0→21.3.0）PrepPRD 落地后新增「哨兵（回归守卫）死规矩」节——核心(每 bug/功能配对种类·在对环境跑·被机器卡的守卫) + 谁写(开发者AI同PR，永非用户)/啥时候(接缝清单每条配守卫，标done前必 proven-to-fire 亲眼看报红)/写哪(逻辑接缝→CI test；环境接缝→自检代码打包进程序，CI测不到) + 谁卡(CI闸门，同 lint-feature-has-smoke 性质，实现另一PR建) + 失控程度越高守卫越重(客户机Agent运行时自检>生产机启动自检>Dashboard真URL冒烟>纯逻辑CI test) + 一份代码两处用(检查代码只写一份在主repo，打包进Agent+参考机发版前先跑)；Bug PrepPRD 的 Regression Test 计划加守卫指针 + 验收项加 proven-to-fire。不动现有步骤编号/路径A·B·C/trigger frontmatter。

## [2026-06-19] dashboard-deploy — updated（修正 Cecelia 部署流程 + 触发词补 DA）
**症状**: 部署 Cecelia dashboard 反复出问题——手动 `npm run build` 只更新本机、漏了 HK 生产实例，用户走公网还是看到旧版；改 UI 改错副本（改了 `frontend/` 而非真正服务源 `apps/api/features`，部署后页面没变化）；走 Brain webhook 时漏 deploy token 被拒。另外用户说"部署 DA"时 skill 经常不触发。
**根因**: (1) Cecelia dashboard 有本机 perfect21:5211 + HK 生产（cecelia-core-hk）两个实例，只有 Brain webhook（跑 deploy-local.sh）才同步两个，手动 build 只动本机；(2) apps/dashboard 经 vite 别名 `@features/core→apps/api/features` 构建，改 `frontend/` 副本不生效；(3) Brain deploy 端点要 `DEPLOY_TOKEN`（在 brain 容器 env，不在 ~/.credentials）；(4) description 里压根没有"DA"这个用户最常用的 dashboard 缩写，必然漏触发。
**修改**: Cecelia 章节重写——标注两个实例 + 强制走 Brain webhook（含 token 取法 `docker exec cecelia-node-brain printenv DEPLOY_TOKEN`）、新增「改 `apps/api/features` 不是 `frontend`」小节、轮询改等 `success`、验证改成本机vsHK bundle hash 对比 + 无头浏览器真实渲染断言；description 补「DA/ZD/中台/前端」同义说明 + 大量口语触发说法（部署一下 DA / 推一下 DA / 发一下前端 / DA 没更新）。触发优化 loop 在本环境测量失真（短部署指令 recall 测不准、test 段 0s），故按根因人工定描述，未盲信失真分数。

## [2026-06-18] harness-contract-proposer / harness-contract-reviewer — updated (补接缝断言规则)
**症状**: 微信客服端到端调试发现，很多"修复"在假环境（CI/mock/开发机）绿了就标 done，碰真环境（真机微信几何/UIA、生产 mmv env、真实 agent 调用方）逐个炸，来回修二十几轮。
**根因**: DoD 的验收标准定在了照不到真实世界的地方。两个 contract skill 已有"真实目标环境验证 + 禁止 mock Golden Path + 领域验证规则（视频 ffprobe/发布真出/DB/UI）"，但缺「真机 RPA / 生产 env」这一类领域，也缺「DoD 分逻辑断言 / 接缝断言」的概念——接缝点（真机 UIA、生产 env、真实调用方）没人强制要求在真目标上验。
**修改**: proposer（9.2.0→9.3.0）领域验证规则表加「真机 RPA / 生产环境集成」一行（Final E2E 必须真目标验证，不是 CI 绿），新增「DoD 必须分两类断言（接缝 vs 逻辑）」小节（接缝清单 1-3 条 + logic-done-pending 状态 + 禁写死环境假设值）；reviewer（9.1.0→9.2.0）Golden Path 覆盖审查加两条打回信号（接缝只用 mock 断言 → 打回；写死环境假设值无真验 → 打回）+ 第 6 维核对清单加真机 RPA/生产 env 一行。reviewer 7 个维度名（接口约定）一个未动，只在描述/审查项里加内容。

## [2026-06-18] wechat-uia-silent-send — updated (补客服端到端调试 8 个坑)
**症状**: 微信客服端到端联调连环踩坑——租户隔离回归后客服全员不回（400 NO_TENANT_CONTEXT）；改 agent 代码后已装客户端不更新；mmv 中台 launchctl 重启卡旧进程（坑 3 次）；.env 漏 TOAPI_API_KEY 导致"成功但不回"且失败静默；气泡方向检测假设错把所有来信判 outgoing 永不回；license QUOTA_EXCEEDED；OFFSCREEN_X 不够窗口闪前台。
**根因**: (1) 中台 draft-generate 加租户隔离要 tenant_id/X-Tenant-Id，listen_chat 不传任何租户标识；(2) 模块版本号未 6 处一致 bump、core 改动未 bump package.json；(3) `launchctl stop/start`/`kickstart -k` 不杀旧进程 PID 不变；(4) .env 漏 TOAPI_API_KEY 且 aiError 不打日志 → reply undefined → skip；(5) `_last_bubble_direction` 凭假设写未真机校准；(6) free 装机上限 1 名额被占；(7) -2600 在双屏/高分屏离屏不够。
**修改**: SKILL.md「变更记录」表顶部加 8 行（含 PR #796/#797）；「调试指引」补 8 条对应排查（agent_id 反查租户 / 6 处版本 bump + core bump package.json / 模块更新≠core更新 / pkill+bootout+bootstrap 干净重启并验证 PID+required_version+reply / TOAPI_API_KEY 缺失诊断 llm_audit / REPLY_DIRECTION_CHECK 默认 False + 真机 dump 校准 / QUOTA_EXCEEDED v1.1 兼容路径 / OFFSCREEN_X 按机器调 machine.config.json 覆盖）。

## [2026-06-18] dev — updated (PrepPRD 新增步骤0.5 对抗深挖)
**症状**: /dev 流水线只围绕用户说出口的 golden path（FR）建，系统性漏掉"理所应当但没人写"的横切铁律和 NFR——生产里连续暴露 AI 回复自己、误回群聊、客服数据不按租户隔离三类弱智 bug，全是用户肉眼发现，流程没有任何环节负责挖
**根因**: PrepPRD 阶段只有"展示 Golden Path 草稿"，没有对抗深挖步骤；缺少横切不变量登记表当逼问清单；单租户测试让隔离漏洞看不见
**修改**: PrepPRD 新增「步骤0.5 对抗深挖」——5 轮换镜头（顺利路径/失败边界/横切铁律/NFR/知识记忆），按 /dev 路径缩放深度，先喂横切不变量登记表（decisions category=invariant）+ 历史 learnings，产出分【要用户拍的 policy】与【机器铁律自动标注】两流，并把生产新坑回灌登记表形成闭环；配套已种 10 条铁律（5 系统级 + 5 Line04 级）

## [2026-06-18] dashboard-deploy — updated（合并 upgrade-dashboard，删重复）
**症状**: 同一件事（部署 dashboard / 给页面一个能打开的地址）存在两个 skill——`upgrade-dashboard`（旧）和 `dashboard-deploy`（#34 已是合并版）。生效目录里挂的偏偏是过时的 `upgrade-dashboard`，正确的 `dashboard-deploy` 没接软链、从不触发；还有个死链 `zenithjoy-deploy` 残留。
**根因**: `dashboard-deploy` 建好后没接进 `~/.claude/skills` / `~/.claude-account1/skills`；`upgrade-dashboard` 架构描述已过时（520/521 nginx + deploy-hk.sh + /home/xx 路径），与现实（hk-vps + autopilot-dashboard + Cloudflare Tunnel + perfect21:5211）不符。
**修改**: 以 dashboard-deploy 为唯一 skill，从 upgrade-dashboard 捞两段有用内容补入（SW 注销 console 脚本 + nginx no-cache 配置）；删除 upgrade-dashboard 目录与软链、清死链 zenithjoy-deploy、把 dashboard-deploy 接进两个生效目录；新增 eval-4（单页预览给地址场景）。iteration-3 eval：合并版 20/20 (100%) vs 旧 upgrade-dashboard 12/20 (60%)。

## [2026-06-08] device-transfer — updated (eval iteration-1 + 触发词补全)
**症状**: skill 存在但触发不稳定——Claude 在国内机器遇到下载失败/超时时不会自动调用，每次需要用户手动提醒
**根因**: description 触发词只覆盖主动发起传输的场景，没有覆盖"中途遇到下载失败"的报错词；CLAUDE.md 也没有全局规则兜底
**修改**: 补充 13 个触发词（下载失败、timeout、Connection refused、apt/pip/npm/curl 慢等）；CLAUDE.md 新增"国内外网下载失败"全局规则；新建 evals 3 条，iteration-1 结果 with_skill=12/12 (100%) vs without_skill=1/12 (8.3%)

## [2026-06-08] dev/db-update/feature-update/feature-map — updated
概念对齐到 Ability/Feature/GoldenPath 新模型；feature-update 标废弃。

## [2026-06-08] wechat-uia-silent-send — updated (eval iteration-1 + 2 bug fixes)
**症状**: 实际使用中发现 2 个 bug：(1) skill 里写命令文件的示例用 `cmd /c echo` 遇中文乱码；(2) IPC 代码在 json.load 异常时 os.remove 不执行，带 BOM 的文件导致每 3 秒死循环刷屏
**根因**: (1) `cmd /c echo` 无法处理中文/引号，正确做法是 pure ASCII JSON + `\uXXXX` 转义；(2) `os.remove` 放在 `json.load` 之后，parse 失败时文件未删，需改 `encoding='utf-8-sig'` + 读完立即删
**修改**: 修复写命令文件章节（改为 ASCII+`\uXXXX` 方案），修复 IPC 代码示例（utf-8-sig + 先删后解析），补充"联系人找不到时 dump 会话列表"调试指引；新建 evals 3 条，iteration-1 结果 with_skill=100% vs without_skill=75%

## [2026-06-08] wechat-uia-silent-send — created
**症状**: 无文档说明微信后台 UIA 发送机制，每次开发重复踩坑（等待时间/版本限制/前台路径无效）
**根因**: 经过多轮调试才摸清 `Invoke()` 后需 2s 等待、UIA SetValue+PostMessageW 才是唯一可靠路径
**修改**: 新建 skill，记录静默发送架构、命令文件 IPC、成功验证方法、禁止使用的死路

## [2026-06-03] zenithjoy-deploy — removed
**症状**: zenithjoy-deploy 和 dashboard-deploy 并存，功能重复
**根因**: 应直接替换而不是新建
**修改**: 删除 zenithjoy-deploy，由 dashboard-deploy 完全替代

## [2026-06-03] dashboard-deploy — created
**症状**: zenithjoy-deploy skill 只覆盖 ZenithJoy，Cecelia dashboard 无 skill；旧 skill 缺公网验证步骤
**根因**: 两个 dashboard 架构差异大，需统一入口；旧 skill 不含 Cloudflare tunnel ingress 知识
**修改**: 新建 dashboard-deploy 覆盖 ZenithJoy（rsync+HK VPS）和 Cecelia（本地 bind mount），含公网验证和 502 排查

# ZenithJoy Skills Changelog

每次通过 skill-creator 创建或更新 skill 后，在此文件顶部追加一条记录。

格式（必须含三段）：
```
## [YYYY-MM-DD] <skill-name> — <created|updated>
**症状**: 触发本次修改的现象（什么行为失效、什么 CI 报错、什么用户反馈）
**根因**: 造成症状的根本原因
**修改**: 本次做了什么改动
```

---

## [2026-06-01] db-update — created
**症状**: 无统一数据写入规范，Feature 表被测试数据污染，截图存 COS 费用高
**根因**: notion-sync 名称误导（以为目的是同步 Notion），缺少所有表的 Output Template，截图路径未规范
**修改**: renamed notion-sync → db-update，补全 10 张表 + 5 种 Notes Type 的 Output Template，harness-report 截图改 VPS scp

## [2026-06-01] harness-report — updated
**症状**: Report 格式冗长，缺 Usage 表、DOD 对齐、截图证明
**根因**: Step 6 report 模板无结构，截图走 COS 未规范
**修改**: 新增紧凑 Report 模板，截图改 scp 到 us-vps，Phase B 调用 db-update skill

## [2026-05-30] dev + harness-planner — updated (eval 修复)
**症状**: (1) dev eval：三条路径（Bug/小改动/大功能）写 decision 时用 `type: bug_fix` 而非 `category: bug-fix`，Brain API 只认 category 字段，数据写入失效；(2) harness-planner eval：thin-slice-size 断言以 ≤50 行为标准，但含 smoke script 的真实 PRD 常见 80-110 行，eval 持续误报
**根因**: (1) dev SKILL.md bash snippet 注释说"换成实际值后执行"，Claude 自行重写 JSON 时忽略 category 写成 type；(2) ≤50 行限制是 2026-05-12 防 254 行 PRD 临时设的，未考虑 smoke script 正常占 20-40 行
**修改**: (1) dev v19.4.0: 三条路径 decision bash snippet 加 ⚠️ 注释 + 加粗强调 `category` 不能写 `type`；(2) harness-planner v8.7.0: ≤50 行改为 ≤100 行，evals.json thin-slice-size 断言同步更新为 <=100

## [2026-05-30] harness-report — updated (v6.0.0, merged harness-sprint-state)
**症状**: harness-report 和 harness-sprint-state 是两个独立 skill 但职责重叠（都是 Sprint 完成后的收尾工作），造成混乱
**根因**: 历史上 sprint-state 从 evaluator 拆出后未与 report 合并
**修改**: 将 harness-sprint-state 全部内容合并入 harness-report（Phase A=交付报告 6步，Phase B=Sprint状态同步8个DB）；harness-sprint-state 目录和 symlink 已删除；sprint-state 详细实现移入 harness-report/references/sprint-state-sync.md

## [2026-05-30] harness-evaluator + harness-contract-proposer + harness-contract-reviewer — updated + eval iteration-1
**症状**: (1) harness-evaluator v1.11.0 的空壳 workflow 检测正则漏掉 `npm test`/`npm ci` 和 PowerShell 业务命令，导致真实 `agent-qr-windows-verify.yml`（含 `npm test`）会被误判为空壳，Evaluator 提前 FAIL 而不触发 workflow；(2) harness-contract-proposer 没有 windows_cloud workflow 内容审查规则，直接按假设写 BEHAVIOR 不验证 CI 真实内容；(3) harness-contract-reviewer 缺少 ci_workflow_alignment 维度评审
**根因**: (1) 正则只覆盖 `npm run` 未覆盖 `npm test`/`npm ci`，PowerShell 命令完全未收录；(2)(3) v8.0 上线时只更新了 proposer 描述未添加强制读取 workflow 文件规则，reviewer 未对应增加第 7 维评分
**修改**: (1) evaluator v1.11.1: 正则加入 `npm test|npm ci|Set-Content|New-Item|ConvertTo-Json|Write-Host.*PASS`；(2) proposer v8.1.0: 新增 windows_cloud BEHAVIOR 1:1 映射强制规则 — 必须 cat workflow 读实际内容后对比用户路径；(3) reviewer v8.0.0: 新增第 7 维 ci_workflow_alignment；三个 skill eval iteration-1 完成，with-skill pass rate: evaluator 100%、reviewer 100%、proposer 100%

## [2026-05-29] engine-pr-watchdog — updated
**症状**: PR BEHIND，watchdog 检测到需要 rebase，rebase 完成后 push 用了 run_in_background=true，bash tool 立刻返回，Claude 输出文字结束 turn，轮询循环断裂，PR 永远卡在 BEHIND 未合并
**根因**: run_in_background=true 让 push 异步执行，bash call 立刻返回控制权给 Claude，Claude 自然结束 turn
**修改**: 禁止 run_in_background，Step 4 rebase/push 全部改为同步执行

## [2026-05-29] harness-contract-reviewer + harness-report — updated
**症状**: harness pipeline 在单 Sprint 单 PR 模式下，reviewer 第 7/8 维依赖多 Workstream 前提，评审无意义；report 创建多个 Sprint Task 与单 Sprint 模型矛盾
**根因**: 早期多 Workstream 设计残留，与 Anthropic 官方 v2（一 Sprint = 一 PR）冲突
**修改**: reviewer 删第 7/8 维，report 改为单 Sprint Task 创建

## [2026-05-29] harness-contract-proposer + harness-generator — updated
**症状**: proposer/generator 仍按多 Workstream 逻辑分配任务，产生冗余分支，与 pipeline 整体方向冲突
**根因**: 多 WS 拆分概念在 skill 里未清除，与官方 v2 单 Sprint 设计不兼容
**修改**: 移除 Workstream 拆分概念，对齐官方 v2（一个 Sprint = 一个 Generator = 一个 PR）

## [2026-05-29] hooks/ — created
**症状**: 全局 hooks 散落在 ~/.claude/hooks/，每次修改无版本记录，无法 review，出问题无法回溯
**根因**: hooks 不在 git 管理下，缺乏变更追踪
**修改**: 迁移到 zenithjoy-skills/hooks/，统一版本控制

## [2026-05-29] harness-generator — updated
**症状**: generator 开完 PR 后立刻退出，CI 未等待，PR 长期 open 无人跟进，需要人工手动合并
**根因**: generator 把"开 PR"视为任务终点，没有后续监控机制
**修改**: Step 7.5 PR 创建后轮询 CI 直到合并（后被独立 engine-pr-watchdog skill 接管）

## [2026-05-29] engine-pr-watchdog — updated v3.0.0
**症状**: watchdog 只监控当前 repo，跨 repo PR（cecelia / zenithjoy-workspace / zenithjoy-skills）被漏掉；WTBASE 路径错导致 worktree 找不到
**根因**: scope 设计过窄，只检查当前目录的 repo；路径变量赋值有误
**修改**: 改为查询所有三个 repo 的 open PR，修复 WTBASE 路径错误，放宽 trigger 条件

## [2026-05-29] engine-pr-watchdog — updated
**症状**: watchdog bash loop 运行超 600s（Bash tool 上限）后超时退出，Claude 自然输出文字结束 turn，轮询断裂，PR 被遗忘
**根因**: Bash tool 有 10 分钟硬上限，超时后控制权回到 Claude，Claude 不会自动继续轮询
**修改**: 超时后必须立刻重新发起 Bash 调用，不得输出任何文字，不得结束 turn

## [2026-05-29] skill-creator — updated
**症状**: skill 改动时有人绕过 skill-creator 直接编辑文件，CHANGELOG 未更新，zenithjoy-skills 同步状态不一致
**根因**: 缺少强制约束，AI 可以直接修改 skill 文件跳过流程
**修改**: 加入 ZenithJoy 强制规则（所有改动必须经过 skill-creator）；Post-Creation 步骤新增 zenithjoy-skills 同步 + CHANGELOG 更新

## 2026-10-13 主理人技能退役

- 按 Notion 人工选择退役 79 个唯一技能（43 删除、36 待定）；待定本次明确表示现在不用。
- 64 份仓库说明书移入 `_archive/2026-10-13/`；共用脚本、引用资源及未选中的 `solo-company-case` 保留。
- Claude/Codex 安装入口、OpenClaw 启用配置与 Brain 台账同步退役；恢复以档案清单与现场备份为准。
- 校验器通过路径和摘要校验读取档案，现行开发入口的合同检查继续执行。

## 2026-10-13 Skill 发现与首次状态注入精简

- 精简 18 个团队 Skill 的发现描述，原触发范围与运行约束移入按需读取正文；保留业务步骤。
- 修复 tree/dev 等既有 changelog 的 YAML 标量格式，并给已有版本号追加补丁版本。
- Session context 的三个 Brain 只读查询并行执行，保留每会话首次注入、摘要与离线静默行为。
- 增加真实 Hook 协议回归：并发重叠、首次/后续注入、离线与异常响应。
