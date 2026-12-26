import Foundation
#if !OFFLINE
import Cocoa
import ApplicationServices

typealias Element = AXUIElement

func chrome(_ pid: Int32) -> Element {
    guard NSRunningApplication(processIdentifier: pid)?.bundleIdentifier == "com.google.Chrome" else {
        fail("Chrome 进程不符")
    }
    return AXUIElementCreateApplication(pid)
}

func attr(_ element: Element, _ key: String) -> AnyObject? {
    var value: CFTypeRef?
    AXUIElementCopyAttributeValue(element, key as CFString, &value)
    return value
}

func press(_ element: Element) {
    guard AXUIElementPerformAction(element, kAXPressAction as CFString) == .success else {
        fail("控件操作失败")
    }
}

func waitSeconds(_ seconds: Double) { Thread.sleep(forTimeInterval: seconds) }
#endif

struct Report: Encodable {
    var usable = false
    var pages = 0
    var unique = 0
    var pending = 0
    var audits = [String: Int]()
    var reason: String?
}
var report = Report()

func finish() -> Never {
    print(String(decoding: try! JSONEncoder().encode(report), as: UTF8.self))
    exit(report.usable ? 0 : 1)
}

func fail(_ reason: String) -> Never {
    report.reason = reason
    finish()
}

func digits(_ text: String) -> Bool {
    !text.isEmpty && text.utf8.allSatisfy { (48...57).contains($0) }
}

let args = CommandLine.arguments
guard args.count == 5, args.dropFirst().allSatisfy(digits),
      let pid = Int32(args[1]), pid > 0 else { fail("需要 PID、账户、计划、商品四个数字参数") }
let account = args[2], plan = args[3], product = args[4]
let format = DateFormatter()
format.locale = Locale(identifier: "en_US_POSIX")
format.timeZone = TimeZone(identifier: "Asia/Shanghai")
format.dateFormat = "yyyy-MM-dd"
let today = format.string(from: Date())

func text(_ element: Element, _ key: String) -> String {
    attr(element, key) as? String ?? ""
}

func auditURL(_ window: Element) -> URLComponents? {
    let address = text(window, "AXDocument")
    guard address.filter({ $0 == "#" }).count == 1,
          let url = URLComponents(string: address), let fragment = url.percentEncodedFragment,
          fragment == "ops-audit" || fragment.hasPrefix("ops-audit?") else { return nil }
    return url
}

let root = chrome(pid)
func dedicated() -> Element {
    guard format.string(from: Date()) == today,
          let windows = attr(root, "AXWindows") as? [Element] else { fail("日期或窗口待核") }
    let marked = windows.filter { auditURL($0) != nil }
    guard marked.count == 1, let window = marked.first,
          let url = auditURL(window),
          url.scheme == "https", url.host == "qianchuan.jinritemai.com",
          url.port == nil, url.user == nil, url.password == nil,
          url.percentEncodedPath == "/overall-prom",
          let query = url.queryItems,
          query.filter({ $0.name == "aavid" }).map({ $0.value }) == [account],
          query.filter({ $0.name == "dateRange" }).map({ $0.value }) == ["\(today),\(today)"]
    else { fail("专用窗口范围不符") }
    return window
}
let window = dedicated()

func checkWindow() {
    guard dedicated() == window else { fail("窗口变化") }
}

let stopLabels = ["Stop", "Stop loading this page", "停止加载此页"]
struct Snapshot {
    var web = [Element]()
    var reload = [Element]()
    var loading = false
    var labels = [Element]()
    var lines = [String]()
    var dates = [String]()
    var pages = [String: [Element]]()
    var active = [String]()
    var planOK = false
    var cycles = 0
    var nodes = 0

    mutating func walk(_ node: Element, depth: Int = 0, content: Bool = false, toolbar: Bool = false,
                       classes: [String] = []) {
        nodes += 1
        guard depth <= 55, nodes <= 20000 else { fail("页面结构超限") }
        let role = text(node, "AXRole")
        if role == "AXWebArea" {
            if content { return }
            web.append(node)
        } else if content {
            let value = text(node, "AXValue").trimmingCharacters(in: .whitespacesAndNewlines)
            if role == "AXTextField", !value.isEmpty { dates.append(value) }
            if role == "AXStaticText" {
                if value == "当前周期：" {
                    cycles += 1
                    planOK = lines.filter { $0.hasPrefix("ID:") } == ["ID:" + plan]
                    lines.removeAll()
                    dates.removeAll()
                    pages.removeAll()
                    active.removeAll()
                }
                lines.append(value)
                if value == "素材" { labels.append(node) }
                if digits(value), classes.contains(where: { $0.contains("page-turner") }) {
                    pages[value, default: []].append(node)
                    if classes.contains(where: { $0.hasSuffix("--active") }) { active.append(value) }
                }
            }
        } else if toolbar, role == "AXButton" {
            let label = text(node, "AXDescription")
            if stopLabels.contains(label) { loading = true }
            if ["重新加载此页", "重新加载此页面", "Reload", "Reload this page"].contains(label) {
                reload.append(node)
            }
        }
        guard let children = attr(node, "AXChildren") as? [Element], !children.isEmpty else { return }
        let css = attr(node, "AXDOMClassList") as? [String] ?? []
        for child in children {
            walk(child, depth: depth + 1, content: content || role == "AXWebArea",
                 toolbar: toolbar || role == "AXToolbar", classes: css)
        }
    }
}

func snapshot() -> Snapshot {
    checkWindow()
    var view = Snapshot()
    view.walk(window)
    checkWindow()
    return view
}

func refresh() {
    let before = snapshot()
    guard before.web.count == 1, before.reload.count == 1, !before.loading else { fail("刷新入口待核") }
    let wasLoaded = attr(before.web[0], "AXLoaded") as? Bool == true
    press(before.reload[0])
    for _ in 1...60 {
        checkWindow()
        if stopLabels.contains(text(before.reload[0], "AXDescription")) ||
           (wasLoaded && attr(before.web[0], "AXLoaded") as? Bool == false) {
            return
        }
        let current = snapshot()
        if current.loading || (current.web.count == 1 && current.web[0] != before.web[0]) { return }
        waitSeconds(0.25)
    }
    fail("未确认刷新")
}

struct Row: Equatable {
    let name: String
    let id: String
    let audit: String?
}

func rows(_ view: Snapshot) -> [Row]? {
    let lines = view.lines
    guard lines.count > 120, !lines.contains("加载中..."),
          lines[17] == "整体展示次数", lines[21] == "整体消耗(元)", lines[22] == "净成交订单数",
          lines[28] == "整体点击率", lines[29] == "整体成交订单数" else { return nil }
    let indexes = lines.indices.filter { lines[$0].hasPrefix("素材ID") }
    guard indexes.count == 10 || indexes.count == 20 else { return nil }
    var result = [Row]()
    for i in indexes.prefix(10) {
        guard i > 0, i + 11 < lines.count, lines[i-1].hasPrefix("YZ"), lines[i-1].hasSuffix(".mp4")
        else { return nil }
        let id = String(lines[i].dropFirst(4)).trimmingCharacters(in: CharacterSet(charactersIn: " :："))
        let fields = lines[(i+1)...(i+11)]
        guard digits(id), let k = fields.firstIndex(of: "自选投放素材"), k < i + 11 else { return nil }
        let products = lines[(i+4)...(i+11)].filter { $0.hasPrefix("ID:") || $0.hasPrefix("ID：") || $0 == "商品已删除" }
        if products.isEmpty { return nil }
        guard products.count == 1, products[0] == "ID:" + product || products[0] == "商品已删除"
        else { fail("商品不符") }
        let audit = lines[k+1]
        guard ["审核通过", "审核通过可优化", "审核不通过", "-"].contains(audit) else { return nil }
        result.append(Row(name: lines[i-1], id: id, audit: products[0] == "商品已删除" || audit == "-" ? nil : audit))
    }
    if indexes.count == 20 {
        var originals = Set(indexes.prefix(10).map { [lines[$0-1], lines[$0]] })
        var expected = indexes[10]
        guard expected >= indexes[9] + 13 else { fail("固定列位置不符") }
        for i in indexes.suffix(10) {
            guard i == expected, originals.remove([lines[i-1], lines[i]]) != nil else {
                fail("固定列素材不符")
            }
            expected = i + (i + 1 < lines.count && lines[i+1] == "首发" ? 3 : 2)
        }
    }
    return result
}

refresh()
var opened = false
var ids = Set<String>(), names = Set<String>()
for page in 1...50 {
    var turned = false
    var previous: [Row]?
    for _ in 1...60 {
        waitSeconds(1)
        let view = snapshot()
        let lines = view.lines
        guard !view.loading, view.web.count == 1 else { continue }
        if page == 1 && !opened && view.cycles == 0 {
            guard lines.filter({ $0.hasPrefix("ID：") }).sorted() == ["ID：" + account, "ID：" + plan].sorted(),
                  lines.contains("共1条计划"), view.labels.count == 2 else { continue }
            press(view.labels[1])
            opened = true
            continue
        }
        guard view.cycles == 1, view.planOK, view.dates == [today, today, "10条/页"],
              Set(lines.filter({ $0.hasPrefix("共") && $0.hasSuffix("个视频") })) == ["共500个视频"],
              view.active.count == 1, !lines.contains("加载中...") else { continue }
        if view.active != [String(page)] {
            guard !turned, page > 1, view.active == [String(page - 1)],
                  let buttons = view.pages[String(page)], buttons.count == 1 else { continue }
            press(buttons[0])
            turned = true
            continue
        }
        guard let group = rows(view), Set(group.map(\.id)).count == 10, Set(group.map(\.name)).count == 10,
              group.allSatisfy({ !ids.contains($0.id) && !names.contains($0.name) }) else {
            previous = nil
            continue
        }
        if group != previous {
            previous = group
            if group.contains(where: { $0.audit == nil }) { waitSeconds(5) }
            continue
        }
        for row in group {
            ids.insert(row.id)
            names.insert(row.name)
            if let audit = row.audit { report.audits[audit, default: 0] += 1 }
            else { report.pending += 1 }
        }
        report.pages = page
        report.unique = ids.count
        break
    }
    guard report.pages == page else { fail("页码、范围或素材待核") }
}
checkWindow()
guard report.unique == 500, report.pending == 0 else { fail("商品归属或审核待核") }
report.usable = true
finish()
