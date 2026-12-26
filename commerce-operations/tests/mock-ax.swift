import Foundation

let scenario = ProcessInfo.processInfo.environment["CASE"]!
let mirrored = scenario.hasPrefix("mirror")
var page = -1
var loading = false
var pageReads = 0

class Element: NSObject {
    var values: [String: Any]
    init(_ role: String, _ value: String = "", _ children: [Element] = []) {
        values = ["AXRole": role, "AXValue": value, "AXChildren": children]
    }
}

let app = Element("AXApplication")
let win = Element("AXWindow")
let old = Element("AXWebArea")
let web = Element("AXWebArea")
let reload = Element("AXButton")
let tab = Element("AXStaticText", "素材")
var next: Element?

func chrome(_ pid: Int32) -> Element {
    precondition(pid == 321)
    reload.values["AXDescription"] = mirrored ? "Reload" : "重新加载此页"
    return app
}

func waitSeconds(_ seconds: Double) {
    if seconds >= 1, scenario == "reuse" { loading = false }
}

func press(_ element: Element) {
    if page == -1 {
        precondition(element === reload)
        loading = ["reuse", "stuck"].contains(scenario)
        if scenario != "stale" { page = scenario.hasPrefix("drawer") ? 1 : 0 }
    } else if page == 0 {
        precondition(element === tab)
        page = 1
    } else {
        precondition(element === next)
        page += 1
    }
}

func attr(_ node: Element, _ key: String) -> AnyObject? {
    if key == "AXLoaded" {
        if scenario == "transition" { return (page == -1) as NSNumber }
        if ["drawerFalse", "constantFalse"].contains(scenario) { return false as NSNumber }
    }
    if node === reload && key == "AXDescription" && loading { return "Stop" as NSString }
    if node === app && key == "AXWindows" {
        return (scenario == "duplicateWindow" ? [win, win] : [win]) as AnyObject
    }
    if node === win && key == "AXDocument" {
        var url = "https://qianchuan.jinritemai.com/overall-prom?aavid=123&dateRange=\(today)%2C\(today)"
        switch scenario {
        case "account": url += "&aavid=123"
        case "drift" where page == 2: url += "&aavid=999"
        case "date": url += "&dateRange=other"
        case "path": url = url.replacingOccurrences(of: "overall-prom", with: "overall-prom2")
        case "host": url = url.replacingOccurrences(of: ".com/", with: ".com.invalid/")
        default: break
        }
        if scenario.hasPrefix("drawer") || scenario == "suffix" {
            return (url + "#ops-audit?marGoal=1&view=2") as NSString
        }
        return (url + (scenario == "fragment" ? "#ops-audit2?marGoal=1" : "#ops-audit")) as NSString
    }
    if node === win && key == "AXChildren" {
        var contents = [Element("AXToolbar", "", [reload]), page < 0 && !["reuse", "stuck", "constantFalse", "transition"].contains(scenario) ? old : web]
        if scenario == "twoWeb" { contents.append(Element("AXWebArea")) }
        return contents as AnyObject
    }
    if node === old && key == "AXChildren" && scenario == "drawer" {
        return [Element("AXWebArea")] as AnyObject
    }
    if node === web && key == "AXChildren" {
        func label(_ value: String) -> Element { Element("AXStaticText", value) }
        if page == 0 {
            return [label("ID：123"), label("ID：456"), label("共1条计划"), label("素材"), tab] as AnyObject
        }
        if page == 2 { pageReads += 1 }
        var lines = Array(repeating: "PRIVATE", count: 45)
        lines[0] = "当前周期："
        lines[17] = "整体展示次数"
        lines[21] = "整体消耗(元)"
        lines[22] = "净成交订单数"
        lines[28] = "整体点击率"
        lines[29] = "整体成交订单数"
        lines[30] = scenario == "total" ? "共501个视频" : "共500个视频"
        var copies = [String]()
        if mirrored {
            lines += Array(repeating: "共500个视频", count: 5)
            lines.append(scenario == "mirrorTotal" ? "共501个视频" : "共500个视频")
        }
        for index in 0..<10 {
            let id = page * 10 + index
            let name = scenario == "name" ? 1 : id
            let deleted = scenario == "pending" && id == 10
            let missing = page == 2 && (scenario == "missing" || scenario == "delayed" && pageReads <= 2)
            let filename = "YZPRIVATE\(name).mp4"
            let material = "素材ID: \(scenario == "repeat" ? index : id)"
            copies += [scenario == "mirrorName" ? "YZOTHER.mp4" : filename,
                       scenario == "mirrorID" ? "素材ID: 999" : material]
            lines += [filename, material]
            if scenario == "mirrorTag" && index % 3 == 1 {
                copies.append("首发")
                lines.append("首发")
            }
            if scenario == "mirrorBadTag" { copies.append("PRIVATE") }
            lines += ["追投", "编辑", "删除",
                      "自选投放素材", scenario == "pending" && id == 20 ? "-" : "审核通过",
                      "PRIVATE", missing ? "" : deleted ? "商品已删除" : scenario == "product" ? "ID:999" : "ID:789"]
            lines += Array(repeating: "PRIVATE", count: 4)
        }
        if mirrored {
            if scenario == "mirrorDuplicate" { copies[0...1] = copies[2...3] }
            lines += copies
        }
        var nodes = [label(["plan", "drawerWrongPlan"].contains(scenario) ? "ID:999" : "ID:456")] + lines.map(label)
        if scenario == "drawer" { nodes.append(Element("AXWebArea", "", [label("共1个视频")])) }
        nodes += [today, scenario == "dates" ? "other" : today, "10条/页"].map { Element("AXTextField", $0) }
        let current = Element("AXGroup", "", [label(scenario == "page" ? "2" : String(page))])
        current.values["AXDOMClassList"] = ["ovui-page-turner__item--active"]
        next = label(String(page + 1))
        let button = Element("AXGroup", "", [next!])
        button.values["AXDOMClassList"] = ["ovui-page-turner__item"]
        return (nodes + [current, button]) as AnyObject
    }
    return node.values[key] as AnyObject?
}
