---
name: douyin-leadgen-activity-101-collect-videos
description: 按关键词交出已确认有评论的视频链接。用于采集关键词搜索结果或接手同一视频发现 Activity；不执行整个工作流。
metadata:
  version: 0.16.18
  primary_execution: agent-v1
  activity_ref: douyin_video_discovery.collect_videos
  activity_version: 5.7.4
  validation: awaiting-real-run
  support_files: []

  method_role: single-activity
  instruction_dependencies: self-contained

---

# 按关键词交出已确认有评论的视频链接

仅执行 `douyin_video_discovery.collect_videos`，使用业务合同版本 `5.7.4`。方法版本变化不修改Activity身份或公司业务政策。按本轮冻结输入确认模式与配额。

**接手先核取链范围**

首次设备操作前和恢复时，按主 Agent 交接的授权原件引用与受信派单复核独立签发来源、本 Task/run 或可核实的单次派发绑定、租户公司、业务线、设备账号、关键词、配额、有效期、路径与宿主能力。参数、标题或口头交接不能授权。依据缺失、失效、冲突或路径不可用即不触机，交缺项和断点，按原授权收尾，不报空结果。只准直接读取时仅核同片原生原件已显示的规范链接与 VID，不准复制、粘贴或联网。旧合同未列新字段时沿用原独立授权，不推定扩权。

若有 `business.link_check`，只限单个关键词补池正整数 `target_new=1`、`max_attempts≤20`、`max_screens≤3`。逐项比对 `decision_ref` 的 UUID 与受管原件及 `native_copy=true`、`native_paste=true`、`method=HEAD`、`entry_hosts=["v.douyin.com"]`、`redirect_hosts=["v.douyin.com","www.douyin.com","www.iesdouyin.com"]`、`max_hops=2`。全项一致且三项原生能力均已核实才可走复制路径。每次动作前复核授权仍有效。取链不授权对外分享、发送或触碰联系人。

## 合同、执行提案与独立验收

按本单冻结的 Activity 合同、公司政策和交件要求执行。子 Agent 直接读回关键业务结果，把原始回执与未确认项交给主 Agent。主 Agent 据此判断后续步骤，最终交付可从业务系统独立读回的记录。

预算只引用冻结Activity Contract的 `budget` 与本run原绝对截止：业务受 `run.deadline_ms` 约束，收尾受 `run.cleanup_deadline_ms` 约束，实际可用时间取适用Activity预算和相应绝对截止的更早者。换Activity、恢复或新工具调用不重置剩余时间；不得挪用收尾窗口新增业务。

恢复时沿用原 Task、run、动作身份和已完成成果。在本单授权和原截止内处理可恢复问题。写入、控制或发送结果未知时，先读回原动作和目标状态；未确认的动作不得重发。

## 执行上下文与工具边界

<!-- shared-capabilities -->
```json
{"shared_capabilities":["android.ui-tree","records.dedup"]}
```

子 Agent 按冻结声明和本单授权选受信宿主的稳定版只读脚本。先核能力 ID、冻结版本与实载摘要，一致才调用。旧执行器禁用，历史脚本和 reuse-map 只供溯源。仅处理本租户、本公司、本轮已授权的最少脱敏数据，不传凭据、原始身份或跨单缓存。

合并同屏完整标签，按实屏宽高用 `android.ui-tree` 一次批查 `nodes` 和 `matches`。仅 count 为 1 且 center 非空才核对候选归属，禁止用节点中心代替。旧版不支持时分查，标签不明用 `{"xml":"…"}` 本地筛选。静态页面未变可复用原件，要求独立观察时必须重取。滚动、返回、弹层或身份变化即失效。

稳定键按原槽位一次交 `records.dedup`（`{"keys":["甲","乙"],"known":["甲"]}`），核 fresh、duplicates 零基下标无重叠且覆盖全批。现场复制短链时同样比对本轮不同目标的链接摘要。重复须排查剪贴板残留，未重复也须核实目标。筛重不能替代正本查验。

在工作目录用 `node "$CECELIA_CAPABILITY_CLI" run <id> <相对输入.json>` 批查。留参数、版本、停止原因和原回执，按输入逐项对照输出与原件。同版同参同原件复用已核结果。缺入口、版本不符、漏项或报错时弃用可疑输出，Agent 按下文原生方法接管，无法核实就交缺口。

仅获准修复时用 `node "$CECELIA_CAPABILITY_CLI" show <id>` 查只读转换，以 `node "$CECELIA_CAPABILITY_CLI" propose <id> <相对候选.py> <相对输入.json>` 交独立验收。`pending:true` 只在隔离环境用 run 复测原失败和正常样例，不直接运行候选。独立核实输出且另有接纳授权才用 `node "$CECELIA_CAPABILITY_CLI" accept <id> <候选版本sha256> <相对输入.json>` 并读回版本。不替换本轮冻结版，禁止重放业务动作。

从当前窗口提取操作候选，保留同名项。给每个已启用、可点击的节点（或最近可点击父节点）分配候选编号，列出标签和必要的同一行标识。仅当标签和行身份确定唯一目标时才按本次边界操作。缺失或歧义选 0，不点击，补读局部或看当步截图。页面变化即失效，重新观察。编号不能证明身份或授权。无可点击候选时，首页搜索、搜索历史、筛选入口、补池筛选面板和补池导航仅按下文各自条件用原图定位，不把空中心当作候选。分享面板另按取链规则。

子 Agent 只读自己的 Activity Skill、本单冻结输入和前序真实交件。按字段取证，保留完整原件，只回显关键值、差异和引用，缺证定向补读。不调用自写业务脚本、业务代理或预置执行器。只用本单授权的原生工具和上述受信只读能力。涉及数据时，先核冻结公司配置与政策来源，再用获授权的 PostgreSQL 客户端核实际表、列和约束。

仅在获授权的原生客户端进程内读取本轮凭据引用。命令行、终端、日志和交件都不得输出连接串、密钥或原生异常。出错仅报脱敏错误类别、操作和未决范围。无法保证时停止。不调用业务服务、业务脚本或预制代理。涉及数据库时，按冻结授权直连 PostgreSQL，用参数化查询限定租户、公司、line 和目标范围。以原生读写和提交后独立读回的原件验收，不拼造旧协议回执。

只保存授权范围内的实际来源标识、表和字段、条件与非敏感绑定值、Task/run、时间及真实查询结果。写入须另有授权，用事务和原子条件防并发，核原行版本或唯一键、受影响行数、返回主键与提交结果。提交后另起查询独立读回同一行。冲突或结果未知时查原动作，禁止重写。缺实际证据或合同要求的签名时交未决，不代签。

按冻结任务身份、公司/租户、对象范围和截止执行，保存本轮原始业务响应。未知的副作用先读回原动作。缺少所需能力时交已有证据、具体缺口和 `blocked/tool_unavailable`。

## 通用底座 1.0 直连设备

手机步骤使用 `resources` 中的 `managed-device-assignment/v1`，核本单 Task/run、公司、机器、账号和设备。沿预检取得并读回的同一中央租约和本地锁交接，仅让收尾归还本轮资源。区分手机物理标识和冻结的 ADB locator，各项使用各自字段。

子 Agent 用 `adb -P <adb_port> -s <adb_serial>` 操作本次设备。每次页面变化复用下方观察脚本。脚本先用 `shell -T uiautomator dump /sdcard/window.xml`，仅本次明确写入成功且无报错才用 `shell -T cat /sdcard/window.xml` 读取新树，失败不读旧文件。需看图时用 `shell -T screencap -p` 取当前原图。按现场结果决定一个动作，操作后重新观察。

**每次只观察一屏。** 已核授权、双锁、截止与稳定版后，在本单私有工作目录从冻结的本 Activity 文件 `$activity_skill` 原样提取一次。恢复时核对同版再复用，不逐帧写脚本。

~~~sh
(umask 077; set -C; awk '/^# observe-101$/{p=1} p&&/^```$/{exit} p' "$activity_skill" > observe101.py)
~~~

由 Agent 显式调用 `python3 -I observe101.py <adb_port> <adb_serial> <实宽> <实高> <最早绝对截止毫秒> <已核树能力版本摘要> <证据目录下新帧相对路径> <tree或png>`。标准输入传完整标签 JSON 数组，未知用 `[]`。常规批查用 `tree`。补池导航、原图取证、搜索历史恢复及分享面板复核直接用 `png`，同次先取树再取图，无需另跑 `tree`。若 `tree` 取树失败，仅收到“取树未空闲”提示才按下文换新路径调用 `png`，不反复取树。两次独立观察须分两次调用，逐次换新路径。复制后须立即原生截图，不等取树。

```python
# observe-101
import hashlib, json, os, subprocess, sys, time
from pathlib import Path

step = "观察参数"
try:
    port, serial, w, h, end, version, folder, mode = sys.argv[1:]
    screen = [int(w), int(h)]
    deadline = int(end) / 1000
    labels = json.load(sys.stdin)
    cli = os.environ["CECELIA_CAPABILITY_CLI"]
    dest = Path(folder)
    if (not isinstance(labels, list) or mode not in ("tree", "png") or not serial
            or not 0 < int(port) <= 65535 or min(screen) <= 0 or dest.is_absolute()
            or dest.resolve() != Path.cwd() / dest):
        raise ValueError
    os.umask(0o077)
    dest.mkdir(mode=0o700)
    summary = {"dir": folder, "observed_ms": time.time_ns() // 1000000, "sha256": {}}

    def run(*args):
        remaining = deadline - time.time()
        if remaining <= 0:
            raise TimeoutError
        return subprocess.run(args, stdin=subprocess.DEVNULL, capture_output=True, timeout=remaining)

    def adb(*args):
        result = run("adb", "-P", port, "-s", serial, "shell", "-T", *args)
        result.check_returncode()
        return result

    def save(name, data):
        (dest / name).write_bytes(data)
        summary["sha256"][name] = hashlib.sha256(data).hexdigest()

    def finish():
        line = json.dumps(summary, separators=(",", ":"))
        (dest / "summary.json").write_text(line)
        print(line)

    def check_idle_frame(png, screen):
        import struct, zlib
        if not png.startswith(b"\x89PNG\r\n\x1a\n"):
            raise ValueError
        pos, data = 8, bytearray()
        while pos < len(png):
            size, tag = struct.unpack_from(">I4s", png, pos)
            end = pos + 8 + size
            if zlib.crc32(png[pos+4:end]) != struct.unpack_from(">I", png, end)[0]:
                raise ValueError
            if pos == 8:
                x, y, depth, color, comp, filt, interlace = struct.unpack(">IIBBBBB", png[pos+8:end])
                if (tag != b"IHDR" or [x, y] != screen or color not in (2, 6)
                        or (depth, comp, filt, interlace) != (8, 0, 0, 0)):
                    raise ValueError
                stride = 1 + x * (4 if color == 6 else 3)
            elif tag == b"IDAT":
                data.extend(png[pos+8:end])
            elif tag == b"IEND" and size == 0 and end + 4 == len(png):
                stream = zlib.decompressobj()
                raw = stream.decompress(data, stride * y + 1)
                if (stream.eof and not stream.unused_data and len(raw) == stride * y
                        and max(raw[::stride]) <= 4):
                    return
                raise ValueError
            elif not tag[:1].islower():
                raise ValueError
            pos = end + 4
        raise ValueError

    step = "取树"
    path = "/sdcard/window.xml"
    dump = adb("uiautomator", "dump", path)
    if not dump.stdout and dump.stderr.strip() == b"ERROR: could not get idle state.":
        if mode == "tree":
            sys.exit("取树未空闲，请换新路径调用 png")
        step = "取图"
        capture = adb("screencap", "-p")
        if capture.stderr.strip():
            raise ValueError
        check_idle_frame(capture.stdout, screen)
        save("frame.png", capture.stdout)
        summary.update(image_only=True, tree_error="idle", review_required=True,
                       review="待人工或 Agent 复核原图", action_authorized=False)
        finish()
        sys.exit(0)
    valid = {f"UI {label} dumped to: {path}".encode() for label in ("hierchary", "hierarchy")}
    if dump.stderr.strip() or dump.stdout.strip() not in valid:
        raise ValueError
    current = adb("cat", path)
    if current.stderr.strip():
        raise ValueError
    xml = current.stdout
    save("tree.xml", xml)
    if mode == "png":
        step = "取图"
        png = adb("screencap", "-p").stdout
        save("frame.png", png)
        if not png.startswith(b"\x89PNG\r\n\x1a\n"):
            raise ValueError
    step = "批查"
    query = {"xml": xml.decode()}
    if labels:
        query.update(labels=labels, screen=screen, include_nodes=True)
    source = dest / "input.json"
    source.write_text(json.dumps(query, ensure_ascii=False), encoding="utf-8")
    reply = run("node", cli, "run", "android.ui-tree", str(source))
    (dest / "receipt.json").write_bytes(reply.stdout)
    reply.check_returncode()
    receipt = json.loads(reply.stdout)
    if (receipt["ok"] is not True or receipt["pending"] is not False
            or receipt["id"] != "android.ui-tree" or receipt["version"] != version
            or not receipt["result"]["nodes"]):
        raise ValueError
    hits = receipt["result"].get("matches", {})
    summary["matches"] = [hits[label] for label in labels]
    finish()
except Exception as error:
    sys.exit(f"{step}失败，{type(error).__name__}")
```

`matches` 与输入同序，只供定位。按 `dir` 定向读 `receipt.json` 的对应节点和 `tree.xml` 核本屏身份、行与控件归属。保留 `input.json`、回执和 `summary.json`，不回传整树。零命中只表示树中未找到该标签。目标缺失、同名、中心为空或过期时选 0，按下文视觉规则补核。证据冲突不点。空树、有效树缺目标时在原授权内看当前原图，缺图再独立调用 `shell -T screencap -p`。

只有取树退出码为 0、标准输出为空且标准错误仅为 `ERROR: could not get idle state.`，`tree` 才提示改用 `png`，`png` 才只留本次原图和摘要，不读树、不批查。`action_authorized=false` 表示脚本只取证，不授权、不点击。设备或授权异常、输出冲突、超时及其他错误不得走此路径。

**可逆导航共用复核。** 搜索与筛选入口、补池筛选面板、结果列表、详情及只读评论面板每步先核原单授权、前台、设备账号、双锁、原截止和剩余额度，确认无未决动作。遇 `image_only=true` 且 `tree_error=idle`，用同一脚本新路径再取一次，两次之间不操作。Agent 必须逐张打开原图，确认两次均为此错误，且同一页面、对象、布局和目标位置稳定，才能按图定位。仅视频画面、弹幕和播放进度自然变化不算布局变化，无需两图像素或摘要相同。树恢复按常规核树和原图。遮挡、跨页、换片、树图或两图冲突、目标不唯一即停。

只按最新一帧执行下文允许的一步，立即核命令回执并按同法重新观察。旧定位作废，结果不明只读查证，不重放。不改查其他窗口、不读旧树、不循环试取。原图不替代聚焦框或详情指标必需的 XML。上述导航不涵盖输入、提交、分享、复制、粘贴或写入，复制返回后的原图只按取链第 4 步复核。

预检后先在当前页（含我页）用 `png` 批查「搜索」和导航标签，树图确认唯一、启用、可点击的全局搜索入口才点一次直达，不绕行首页。排除页内搜索、作品和互动区。仅当已在首页且取树确切未空闲，双图确认底部首页选中、顶部导航一致，才点一次导航栏唯一的搜索放大镜，读回搜索页。两条路径均须用新树核唯一空框和焦点，再按下文搜索。

提交后先核冻结原词的结果页。补池只在同词结果中逐步确认综合页签、单列布局和筛选入口，打开后核同页筛选面板。已满足不点，明确未满足才点一次，每步读回再继续，切换后重核原词与筛选。

原生搜索：从冻结输入读取关键词。确认唯一编辑框、实际焦点和已批准的输入法能力后，由 Agent 用当前连接逐项确认实际输入与原输入法恢复，再决定是否提交。未知、编辑器变化或能力缺失时保留现场。

仅当本单已授权按冻结关键词做只读搜索、尚未提交且唯一搜索框为空且聚焦时，才可从搜索历史恢复。原树与原图须共同确认框内无输入，仅显示占位提示也算空框，无法区分则停止。仅限历史行标为按钮，关键词节点及祖先均无可点击标记，批查 `count=1`、`center=null`。连续两次独立获取当前树和原始截图，不复用旧帧。两次均须确认历史区内文字与冻结关键词完整匹配、同屏唯一、位置稳定，目标可见且启用。原树中节点及祖先均须已启用，任一明确不可见即停止。可见性字段可缺，文字边界须完整在屏内且与原图无遮挡的文字位置一致。

全部满足才按最新原图在历史词文字中心点一次，避开删除、清空和相邻项。禁止猜点或用整行、节点中心代替。任一条件不明不点。点后立即按共用复核读回，确认已进入同一关键词结果页才继续筛选。仍在搜索页、词不符或结果不明时只读留证，交断点，不得重试或另行提交。

复制前复核本轮授权和宿主能力。优先从同一作品已获准读取的原生分享原件直接核规范链接和 VID，保留原件，不复制。否则须确认复制已授权且支持原生粘贴，粘贴也须在授权内，可能返回短链时还须有原生 HTTPS HEAD 依据，缺项不复制，报告缺口和原槽位。不得拼接网址。

原生自复制只按下文「原生分享面板取链」执行。动态面板即使未换页也须重新观察，不能复用旧帧作为稳定证据。

规范链接直接核 VID。仅在本 Task/run 明确冻结原生 HTTPS HEAD 权限且宿主支持时，从本轮实际复制的 v.douyin.com 短链出发。不带凭据，不自动跟跳。逐跳先核 HTTPS 和完整主机名，仅限 v.douyin.com、www.douyin.com、www.iesdouyin.com 与冻结范围的交集，拒绝用户信息、端口、空白和环路。仅沿 301、302、303、307、308 的唯一 Location 最多两跳，遵守原截止。核最终作品路径的唯一 VID，保留实际响应和同作品原件。缺证不写入。由 Agent 现场选择详情、作者、指标和原槽位的取证。

**先确认有评论，再取链和写入。** 同一视频详情的可靠正数可以直接作为有评论的证据。核对它是本片评论数，排除点赞、转发及相邻视频的数字。明确为零或显示「暂无评论」就排除，不新增、不刷新，也不交给下游。

只显示「评论」、总数未知、数字冲突或归属不清时，现场打开同一视频的评论面板。先读控件树，信息不足再看当前截图。页面加载中就等稳定后再观察。核对视频未切换，有能区分于占位、推荐和输入提示的真实评论正文才准入。冲突未消除、仅有输入框或仍无法确认时，留存现场原件与原因，未核实不入库。

把详情和必要的面板证据按原槽位、作品身份、时间和摘要关联，返回详情核同一作品后再取链核 VID。只核实存在而无法确定总数时，保留原文、值 null 和分档 unknown，不能把可见条数当总数，不能填 1。仅判断是否存在，不采集评论人或评论明细。排除和未核实均计入尝试；能确认仍在原结果屏、筛选和设备归属不变时，继续下一个已授权槽位。

从获授权的数据库核实 `zenithjoy.leadgen_videos`。Agent 核同一 VID 的真实原件后，用 `SELECT` 按本公司和 `(line_key, video_id)` 查原行。先核本轮原动作，写入结果未知时只对账，不得改判只读或重试。遇有效在途租约保留原件并报告冲突，停止处理该 VID。

- 补池命中历史 VID 时只读跳过，保留原槽位、同片证据和原行读回。不创建写入动作，不刷新指标，不进 `outputs.Video`。新槽位耗一次尝试，不算新增，有额度且安全时继续下一新槽位。
- 没有原行时以该唯一键用 `INSERT` 写入真实字段。唯一键冲突须先核原动作和同一行，不转为刷新。
- 仅非补池、冻结合同允许且本单明确授权刷新时，才可对历史行用条件 `UPDATE` 比较原状态、原批次和版本，只更新冻结声明允许的发现字段。保留原 `harvest_batch`、转写、实采 `comment_count`、处理状态及资格，用 `discovery_metrics.run_id` 记录本轮来源。其余历史命中只读记录。

实际写入或条件冲突之后，用新的 `SELECT` 查同一行。无法归因于本轮的写入不得计作本轮保存。

发现业务字段为 `video_id`、`video_url`、`title` 和 `discovery_metrics`。`discovery_metrics` 只填 Agent 现场看到的指标原文、解析值和分档。正式交件使用 `likes: {raw,value}`、`comment_total: {raw,value}`、`comment_tier` 和已归档的 `evidence_id`。页面评论数未知记 `unknown`，0 记 `zero`，1–100 记 `1_100`，101–500 记 `101_500`，超过 500 记 `over_500`。以本轮真实取链及详情原件关联 `evidence_id`，不能用旧记录代填。保存实际页面原件及独立的 `evidence` 引用。从本轮任务、绑定和原件逐项核实并按真实表结构与合同保存 `task_id`、`run_id`、`run`、`observed_at`、`source_commit`、`profile`、`line_key`、`company_binding`、`evidence` 和 `digest`。禁止猜值或自行填写系统签名。完整交件的这些值从写后读回取得。收到字段校验拒绝时，先按同一 VID 确认没有产生写入，再使用同一有效原件和正确字段提交；结果未知时只读回。

## 现场执行

按 `tree_first` 一步一看。树过期、为空或缺项时看当下截图，截图路径和摘要不能代替实际画面。导航遇空闲错误先做共用复核，不直接报 `tool_unavailable`。仍有疑点，在报失败和收尾前交主 Agent 原图、树和回执的可用路径，核实可恢复才由原线程在原授权和预算内继续。收尾开始后不再采集。断线重连、归属变化或现场冲突时重新核对本轮设备与锁。

**原生分享面板取链**

1. 先排除发送风险。联系人加载会把关闭按钮顶上去，原位置可能变成联系人。禁止点关闭坐标、取消控件或遮罩。除第 4 步严格核实的复制成功页隐私选项外，任何勾选均停。出现其它勾选、已选联系人、待发送草稿、发送按钮，或选择、草稿、前一动作结果未知时，不再触碰面板或编辑框，不尝试撤选、清空、返回或重开。只读留证，停采交主 Agent 和收尾，不以本地状态推断送达。
2. 复制路径获准时，在同一作品分享面板等加载结束。按实屏批查当前树，例 `{"xml":"…","labels":["分享给","复制链接","分享链接","取消","发送"],"screen":[720,1280],"include_nodes":true}`。另看当下原图核勾选、遮挡与控件归属。动作前连续两次独立观察，面板边界、联系人行、工具行和目标位置都稳定才继续。期间重排、换页或中断即废弃旧定位；树图冲突不点。只对相同树复用解析，保留两次观测时间与原件。
3. 只点最新稳定工具行的唯一自复制入口（「复制链接」或「分享链接」）。两标签合计仅一个、语义确为本机复制、中心明确且与联系人和发送区隔离，才用最新定位点一次。树有命中须 count 为 1 且 center 非空；树缺标签时仅在两次原图均能独立确认上述条件时按图定位。微信、QQ、联系人、发送和其它入口禁点。多个候选控件或无法稳定定位不复制。点后立即取复制成功的原始截图，缺少明确复制确认不粘贴。
4. 退出前核本次动作账、授权和双锁。普通分享面板仍须确认同片、无选择、无草稿、无未知动作。复制成功面板另按以下条件核实，不能当普通面板退出。
   - 必须有本片本次唯一自复制的成功原件。连续两次独立获取当前树和原始截图，保留时间与原件。两帧均须确认面板边界、控件和位置稳定，标题完整为「链接已复制成功，去粘贴分享：」，通道仅微信、微信朋友圈、微博，唯一勾选紧邻且只属于下方全局隐私选项「可以通过分享的链接找到我」。批查不含勾选归属，须核原图和原树，不能凭发送标签零命中放行。
   - 两帧均无联系人行、已选联系人、通道选中、草稿、发送控件或其它弹层。仅能确证随同片播放变化且位于面板外的视频背景文字（如「助力成功」）不作操作回执。任一帧遮挡、树图冲突、归属不明或前序动作未知即按第 1 步停止。
   - 仅对应面板条件全部满足、获准退出且本次尚未返回时，才可系统返回一次。不点面板、不改选项，不点关闭、通道或背景。立即用 `png` 取新树和原图核面板消失、回到同片原槽位。不连退、不重放。
   - 返回回执成功且期间无其他动作，若遇 `image_only`，按原身份、双锁和截止用新路径再取一次。由 Agent 对照本槽详情和两张连续独立原图，逐张核同一作者、发布文案、可辨计数及页面布局，确认已回原槽位且无面板、联系人、草稿、键盘、发送控件或遮挡。有新树也须一致。留存回执、前后原件路径、摘要、时间与复核结论交收尾。冲突、缺证或动作未知只读留证。确认后仅采集可按第 5 步重新观察，不用复核图定位点击。
5. 已确认复制成功并核实返回后才回到唯一、已证实为空且聚焦的搜索编辑框，在授权通道用同一 `adb` 连接提交一次 `input keyevent 279`，立即重新观察，不提交搜索。仅当同框内容完整匹配本次粘贴且归属明确时清理自己的草稿并核空。结果不明只读留证，不重复复制或粘贴。

原件保留详情、打开分享、复制成功的原始截图、粘贴前空输入框、粘贴后实际链接和解析回执；在同一未提交的聚焦输入框读出真实 URL。解析核同一 VID，原作品可由 `https://www.douyin.com/video/<VID>` 或 `www.iesdouyin.com/share/video/<VID>/` 确认；只有证据明确时在同一 VID 重新打开取真实字段。再次操作仍从当前页面观察开始。

## 输入与交付

输入已通过的设备/账号上下文、公司与 line、关键词及其任务/公司启用配置来源、排序/时间/地区/时长/范围筛选、唯一成功视频上限、尝试/屏数上限和截止。缺数量退回本单，不从历史批次或运营配置补量。

输出逐视频真实 `line_key/video_id/video_url/title/author/keyword/comment_count/harvest_batch` 与 `discovery_metrics`：同视频原始点赞/页面评论显示值、解析值或 null、分档、观测时间、身份与证据摘要。业务字段 `comment_count` 保留102“已采评论数量”语义，不存页面评论总数。另报实际成功唯一VID数、尝试数、重复观测、停止原因和 `all_results_scanned`。

**本词的搜索条件与断点**

**选词仅用于合同明确支持的自动批次。** 单词合同直接使用冻结关键词，跳过批次估算。

先核本单公司、业务线、授权批次、关键词和目标。指定单词、单条或明确槽位时按原范围执行，不自行增词。仅对明确授权的自动选词批次，从同公司、同业务线已启用的关键词配置读词、有效线索数、搜索视频数和最后测试时间。过滤空词、停用和异公司记录。未测词优先探索。沿用原效率分，搜索视频数为正时用有效线索数除以搜索视频数的四分之一；没有视频时，未测试记 99 分，已测试记 0 分。降序选取，同分先取最久未测的词。配置缺失不改用别家词库。

有日目标时先对照同日同业务线的有效线索实绩。已达标则停止扩采，记本轮无需新增，不把既有线索当作本次成果。补池不套用旧批次估算。仅旧合同明确授权每词首屏 4 张卡时，才用该口径估算。缺口为正时，沿用九月预算公式，缺口除以 0.3 再除以 4 向上取整，至少 6 词、最多 12 词。估值只用于安排工作，始终受授权词数、卡数和截止限制。未核实绩不因缺口扩大额度。

每次搜索只处理分给自己的一个关键词。按授权范围，未启用补池时默认选「视频」、近半年、最多点赞、地区不限、时长不限，逐项核对实际选中值，不把同城当不限。按本单冻结的每词卡数执行。明确单词、单卡或冻结的尝试上限优先，不能把批次余量挪给本词。达到本词目标即停。

旧单按原首屏顺序记录槽位。筛选丢失时重新打开同一关键词，恢复原筛选后逐一比对原首屏槽位与作品，不重置尝试，不用新卡顶替原卡，不向下翻搜索结果。先核已成功入库和未知动作的结果，再从可确认的原槽位继续。无法恢复对应关系，保留部分结果和断点。
单个关键词补池从本单 `business.search_filters.pool` 读取 `target_new` 和 `max_screens`，另核冻结的 `max_attempts`。`target_new` 只限去重新增，`max_attempts` 限新检查槽位，`max_screens` 限屏数。三项不设默认，须为合同范围内的正整数，新增上限不得超过尝试上限。缺失或冲突在派发前退回。按新槽位扣尝试，重叠槽位不重扣。按公司、业务线和 VID 去重，只计本轮提交且独立读回的有效新增。分别交上限、实际尝试、屏数、`actual_new` 和停止原因。执行前复核，发现错派立即退回。

本单核算示例，数值仅用于演示。

| target_new | 已尝试槽位 | 重复或未新增 | actual_new | 停止原因 |
|---|---|---|---|---|
| 5 | 8 | 3 | 5 | 达到目标 |
| 10 | 12 | 5 | 7 | 屏数用尽 |
| 20 | 24 | 4 | 20 | 达到目标 |

**多屏补池**

仅冻结合同允许且 business.search_filters.pool 存在时启用。pool.target_new、pool.max_screens 均为 1–100 的整数，target_new 不超过 max_attempts，必须单词、最多点赞、时长不限、地区和范围不限。time_layer 用 one_day、one_week、thirty_days 或 six_months。参数冲突或缺失先纠正，不扩大范围。

综合页切单列，内容形式选视频。切换页签或布局后重新核对关键词和全部选中项，不沿用视频页的筛选。一天内、一周内、半年内按冻结值核对。近 30 天选半年内后按北京时间含今天的 30 个自然日逐条筛，模糊日期跨边界的不收。

**筛选与结果导航。** 按共用复核执行。`image_only` 时含首帧连续两次独立取得原图，逐步核实以下条件。

- 两帧须为同一冻结关键词、同一综合页筛选面板，控件可用、位置和选中态稳定。按行名与完整标签核唯一目标，区分「内容形式」的「视频」和顶部页签，逐行核「不限」。两图冲突、树图不符、遮挡或归属不明都不点。
- 已选不点，只对明确未选的冻结项按最新原图点一次。每次立即核命令回执并用新帧读回选中态，旧定位失效。全部条件核准后，按同样双帧要求只点一次「查看结果」，不碰「重置选项」。
- 立即读回面板消失、同词综合单列结果，留存选中项、操作回执及筛选后首屏。点后无变化、回执不明或结果冲突，留证交断点，不重试、不报空结果。

**同词同筛选的综合单列列表。** 对照本轮选项原件、应用回执和首屏，按顺序核每张新卡。广告、图文、超期先排除，不因一张过旧认定后续都过旧。同卡评论栏完整可见后核气泡，双列卡点赞不能代替评论数。零评论不点开，缺数先复看，仍不明记未核实。已排除的作品不进入、不互动，仍可滚动列表。

- 前卡评论数不得算给后卡。按卡片分界关联作者、文案、视频和下方评论栏。评论栏在屏外时，保留末卡可辨文字、边界及可见计数作锚点，有额度就继续查看该槽，不重扣尝试。到上限仍看不清记未核实。
- 首屏计一屏，同屏复核不加屏数。`max_screens=3` 时最多再看两屏。剩余屏数为上限减已看屏数。剩余为零或触及其他停止条件时，不计算位移、不再上滑。按目标卡顶和同版式实测卡高估算评论栏下沿（预计栏底），计入视频下方的选集等区域。首屏仅有排除卡时，先按下一整卡预留。扣除系统栏和遮挡确定可见底界，按现场留余量。以原图像素估算每屏所需内容位移，`参考净位移 = max(0, 预计栏底 + 余量 - 可见底界) / 剩余屏数`。
- 估算只供规划，不能代替同卡读数。双帧确认安全路径和可辨重叠，不越过未查槽。在列表连续留白处上滑一次，尽早用足安全空间，让同卡评论栏完整可见。按实际锚点位移校准手势距离和速度，不受均分值限制。全程避开视频、文字链接、作者、互动栏、浮层和系统边缘，无安全路径即停。滑后核回执、同词同筛选、锚点位移与重叠，按新图及剩余屏数调整下一步。结果未知、锚点丢失或页面异常只读留证，不重做。
- 同卡评论数确为正数、日期和归属明确且无排除证据时，才点唯一详情入口一次，避开互动控件。逐项核同槽作者、文案和指标归属，按上文验证评论。需补证时仅打开同片只读评论面板，不聚焦输入、不互动。评论面板回详情、详情回列表均须先确认当前层级、无其他弹层、草稿或未知动作，按层系统返回一次，分别核同片、原列表与锚点，不连退。

**详情与取链交接。** 本次取链须在离开详情前留存同片原生指标 XML。合格详情连续两次取树均报空闲错误且原图可见同片自动播放时，仅当本单授权允许控制该片，且唯一可用的暂停控件清晰稳定、远离互动区，才点一次。禁止盲点画面、双击、改系统设置或控制其他媒体。立即核回执和新截图，确认同片已暂停后用观察脚本取新 XML，核对作品与指标归属。无暂停权限、无安全控件或仍缺 XML，记未核实。仅确认动作已结束且可安全返回时回原列表继续。暂停结果不明则停，不再操作。

详情评论和取链授权均已核实才打开同片唯一分享入口一次，按「原生分享面板取链」逐步核验。有效树缺标签与取树失败分开处理，不凭 `image_only` 点复制或退出面板。逐步取链还须保留未提交的聚焦框 XML、同一身份重新打开的回执，原图不能替代必需的 XML。

分屏调用筛重时，keys 按本屏候选顺序，known 带入同范围历史键和前屏已见键。按返回下标回查原槽位，待核键另记断点，不能因重复命中丢弃。按屏号和槽位记录，标题、作者、时长与相邻卡仅定位重叠，最终按公司业务线和 VID 去重。每个新检查的槽位消耗一次尝试，包括排除、未核实、失败和历史重复；同一重叠槽位不重复计。只有新增 VID 提交并独立读回才计入 target_new。逐屏保存选项、卡片原件、累计计数和末卡锚点。返回或恢复时先核原筛选和锚点，查清未知写入，不重置预算；核实后再向下滚动保留部分重叠。连续两屏无新卡先核加载及滚动，恢复无进展交断点。不以无新增入库代替无新卡。

达到新增目标、尝试或屏数上限、截止、真实到底即停。仅从头连续覆盖且最后一屏处理完并有明确到底证据才可报穷尽；其他情况 all_results_scanned=false。交实际屏数、尝试、重复、排除、未核实、新增及停止原因。首屏只作起点，多屏时按每张原卡所在屏取证。

补池在摘要分列实际有效新增数 `actual_new`、`target_new` 和停止证据，不扩展合同字段。按本次提交回执与独立读回交集，排除既有 VID、重复更新、无评论和未核实项。未满不等同失败。例：目标 2，最多两屏。首屏甲零评论、乙新增，次屏乙为同槽重叠、丙为历史重复。合计 3 次尝试、1 条新增，按屏数上限交付，不宣称达标或搜尽。

## 操作

1. 从冻结输入读取业务范围、公司配置、允许的 Video 记录和本单证据目录。沿预检设备分配执行搜索并核对视频页签或补池的综合单列视频选项与实际筛选。保存筛选面板、选中项和筛选后原首屏。已选项不再点击。
2. 按当前结果屏顺序记录槽位、标题、作者、时长、广告及未知项。只处理冻结额度允许的槽位，点开前再观察当前原槽位。进入本卡片的视频详情后按上述规则确认有评论，通过后才打开原生分享面板，按当前入口对应的取链方法读取该作品的链接和 VID。图文另列，不按标题猜 VID。
3. 用同一次详情原件关联 VID、原生作者、页面点赞/评论原文、观测时间。精度不足或缺失的数值保留 null，记录原显示值；按冻结业务契约交分档和公司绑定。页面评论数与 PG 已采评论数分别保存。回不到同一结果屏和筛选时交部分结果。
4. 在冻结证据目录保存首屏及后续各屏、每个实际槽位的详情及已读回的完整链接原件。记录文件名和实算 SHA-256；普通复制成功提示另行保留。用证据逐一核同视频、来源、筛选、合法原始链接和字段，仅对有评论证据的作品按原槽位顺序逐 VID 执行上述查重与写入分支。写入后独立读回真实持久行及其证据引用。允许回写的字段由冻结声明决定。

单个 VID 已由其他运行认领、证据不足或写入未确认时，交具体 VID、已有成果及未决状态。原截止内恢复仍沿原结果屏和同一槽位，只读回结果未知的原动作。独立已确认的持久行不改批次，也不重复写入。

从冻结 Activity Contract 和派单参数读取配额。`max_candidates` 对应首屏卡片上限，超额零候选动作；`max_attempts` 对应实际尝试上限，旧单首屏卡片多于 N 时只尝试前 N 个原槽位，成功的唯一 VID 也不得超过 N。额度来自当前正式任务，冲突或混用两种模式时在打开候选前停止。

两模式互斥、每次唯一关键词。以下仅适用于未启用补池的旧单：限首屏，不翻屏、不用新视口替换原槽位、不用重入重置额度。重复、缺身份、失败均耗尝试；设备归属或写入结果未知按原安全规则停止，不为凑N补槽。`target_count` 是独立成功唯一VID上限。schema2已知无失败且达到尝试N时，可结束有界采样；零条合格不能算目标达成，但必须 `all_results_scanned=false`，不能声称新增N条或搜尽。

真实 `no_cards` 只在同一搜索范围内明确的原生空结果证据符合当前合同的empty条件时交付empty，并停止依赖视频产物的后续业务，不凑造视频。

每一行 outputs.Video 都交完整业务字段，含同一原行的 line_key、video_id、video_url、title、keyword、comment_count、harvest_batch、discovery_metrics 及同 VID 原生证据支持的 author。discovery_metrics 交原完整层级和值，含点赞及评论的 raw/value、分档、观测身份与时间、政策/公司绑定、evidence 类型和摘要。拿不到原值保持未决。对实际写入用 handoff 按 VID 交原卡片、分享链接、指标原件、写前状态、写入和写后读回；按 run 交搜索页签、筛选、首屏和真实空态。大 XML 引用实际归档，不把摘要当成原件。

按本轮冻结的 delivery.report 保留 video_page_screenshot、cards_screenshot，要求 XML 时保留实际 video_page_xml、cards_xml。两种观察方式均以同一关键词、已选页签和同一原始结果屏为依据。每行原始指标保留 company_binding、source_commit、evidence_id、comment_tier、observed_at 和 digest。持久 inserted 只用原写入回执；judgment_status 属于资格，与本次新增独立。保留取链和详情动作名，实际写入须保留写前后原件，不能事后补写前状态。

## 成功条件

本轮真实视频身份、原生筛选、指标与来源均有原件，实际持久行和页面指标独立读回通过，实际停止原因与计数均可回算。只交发现结果；不录音、不判断视频业务资格、不采评论、不调用103，也不释放共享设备资源。

## 副作用

实际副作用包括搜索/筛选/详情导航、工具取链带来的剪贴板变化、截图/XML工件，以及经授权的视频/指标持久化。关键词、卡片/链接可交本次批准的解析/定位工具；不发送评论、点赞、关注、私信或作品，不调ASR/评分。

## 结果与验收

原生运行把实际筛选命令的退出状态、当场动作和筛选后 XML 或截图同时归档，再交合同的 `run.filters_receipt`；只提交可从本轮动作原件核验的路径。若筛选终态原件缺失，保留已有页面证据并说明缺项。

业务交付的一级键为`outputs.Video`（数组）、`outputs.Run`（对象）。本版 `collect_videos` 的 `outputs.Run` 仅含 `status`、`stop_reason`、`all_results_scanned`。从本轮实际终态和停止依据取前两项非空字符串，不照抄整单状态。只有从头连续覆盖、末屏处理完且有明确到底原件才交 true，否则交 false。缺状态只交缺口，不补造成功。关键词、目标、尝试与屏数上限、实际新增、尝试、屏数、重复、排除和未核实数另存脱敏统计原件，向主 Agent 交引用。统计不进 Run，不给 Video 加统计字段，逐条保留合同要求的 Video.keyword。

用本轮同一 VID 的原生详情、作者卡片或该原图的独立观察核实作者。将作者原件与该作真实链接及本轮取链动作关联，交主 Agent 核对。PG 的 videos 表用于对照持久化的视频、计数和来源；其中没有 author 列。只有昵称、标题相近或其他视频的作者卡片时，将作者保留为未核实。

`evidence` 使用合同的作用域和角色分组，每个叶值只交一份本 Activity 已取得的可归档相对文件路径。状态文字、哈希、数据库键及 JSON 指针本身不能当作文件。

## 宿主恢复能力声明

恢复次数、授权范围和截止以本单为准。已确认成功的动作不重复执行。

<!-- agent-recovery-policy -->
```json
{"agent_recovery":{"max_additional_turns":1}}
```
