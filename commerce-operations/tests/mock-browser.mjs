import timers from 'node:timers/promises'
import {syncBuiltinESMExports} from 'node:module'
import {runInNewContext} from 'node:vm'
import assert from 'node:assert/strict'

const scenario = process.env.SCENARIO
const started = Date.now()
let time = started
Date.now = () => time
timers.setTimeout = async ms => { time += ms }
syncBuiltinESMExports()
const [, , account, plan, product] = process.argv
const day = new Date().toLocaleDateString('sv-SE', {timeZone: 'Asia/Shanghai'})
let page = 0
let read = 0
let entered
let firstPending
let navigations = 0
const departed = new Set()
let href
function element(innerText, children = {}, props = {}) {
  return {innerText, querySelectorAll: key => children[key] ?? [],
    checkVisibility: () => true, getClientRects: () => [1], ...props}
}
function dom() {
  const body = scenario === 'loading' && time - started < 5000 ? null : element('PRIVATE 共 2 条记录')
  if (!page) {
    const button = element('素材', {}, {click() { console.error('开抽屉'); page = 1; entered = time }})
    const row = element('名称\nID：' + plan + (scenario === 'settings' ? '\n预算（元）：每日1,500.00\n1 小时净成交 ROI 目标: 1.80' : ''), {'*': [element('投放'), element('素材'), button]})
    const other = element('ID：999999999999')
    const rows = [row, scenario === 'duplicate' ? row : other]
    if (scenario === 'missing') rows.pop()
    const elapsed = time - started
    if (scenario === 'noTarget') rows.splice(0, 1)
    if (scenario === 'zero') {
      for (let i = 0; i < 4; i++) rows.push(element('ID：80000000000' + i))
      body.innerText = elapsed < 70000 ? '共 0 条记录' : '共 6 条记录'
    }
    if (scenario === 'bare' && navigations === 1) return element('', {}, {body: element('')})
    if (scenario === 'recover') body.innerText = '账户 ID：' + account + '\n共 2 条记录'
    const message = {
      notCreated: '尚未创建任何计划 共 0 条记录', zeroTotal: '共 0 条记录', uncreated: '还未创建推广计划',
      noData: '暂无数据 共 0 条记录', noPlans: '暂无计划', filtered: '没有符合条件的计划'
    }[scenario]
    if (message) return element('', {}, {body: element(message)})
    if (scenario === 'invalidId') return element('', {tr: [element('ID：***')]}, {body})
    if (scenario === 'login') body.innerText = '请登录'
    if (scenario === 'error') body.innerText = '加载失败'
    if (scenario === 'lateEmpty' && elapsed < 130000) return element('', {}, {body: null})
    if (['seen', 'partialSeen'].includes(scenario) && elapsed ||
        ['stuck', 'lateEmpty', 'login', 'error', 'expired', 'rollover', 'wrongDay', 'wrongAccount'].includes(scenario) ||
        navigations === 1 && ['recover', 'navError', 'navSlow', 'interrupted'].includes(scenario)) rows.length = 0
    if (scenario === 'partialSeen' && !elapsed) rows.pop()
    if (scenario === 'interrupted' && elapsed === 45000) return element('', {}, {body: null})
    if (scenario === 'wrongDay') href = href.replace(day, '2099-01-01')
    if (scenario === 'wrongAccount') href = href.replace(account, '0')
    return element('', {tr: rows}, {body})
  }
  if (page === 1 && ['unknown', 'removed', 'slow'].includes(scenario)) {
    if (firstPending !== undefined) assert.ok(time - firstPending >= 5000)
    firstPending ??= time
  }
  read++
  if (scenario === 'drift') href = href.replace(account, '0')
  const late = scenario === 'latePages' && [2, 48].includes(page) && time - entered < 8000
  const retry = scenario.startsWith('retry') && [1, 3, 12, 28, 31, 49].includes(page)
  const count = {retryPages: 498, retryChanged: 498, latePages: 498, allPending: 500, pending40: 500, batch1: 21, batch2: 21}[scenario]
    ?? (scenario === 'changed' && page === 2 ? 12 : 11)
  const bar = element('共 ' + count + ' 条记录', {
    '.ovui-page-turner__item--active': [element(String(page))],
    '.ovui-page-turner__item': [element(String(page - 1), {}, {
      click() {
        console.error('回退', page)
        departed.add(page)
        page--
        entered = time
      }
    }), element(scenario === 'gap' ? '3' : String(page + 1), {}, {
      click() {
        console.error('翻页', page, time - entered)
        departed.add(page)
        page++
        entered = time
      }
    })]
  })
  const rows = Array.from({length: Math.min(10, count - (page - 1) * 10)}, (_, i) => {
    const id = scenario === 'batch2' && page === 3 ? 4999999999999999 : 4000000000000000 + i + (scenario === 'repeat' ? 0 : page * 10)
    const cells = Array.from({length: 32}, () => element('PRIVATE'))
    cells[1] = element('素材ID:' + id + (scenario === 'extraVideo' ? '\n素材ID:444444444444' : ''))
    const first = page === 1 && i === 0
    cells[4] = element((first && scenario === 'unknown') || scenario === 'deleted' || (scenario === 'pending40' && page <= 4) ? '-' : '审核通过可优化\nPRIVATE')
    cells[5] = element((first && scenario === 'removed') || scenario === 'deleted' || (scenario === 'slow' && read === 1)
      ? '商品已删除' : (scenario === 'legacy' ? '商品 ID: ' : 'PRIVATE商品名称\nID:') +
        (scenario === 'wrong' ? plan : product) + (scenario === 'extraProduct' ? '\n商品 ID: 456789000000' : ''))
    for (const j of [8, 9, 13, 28]) cells[j] = element('2')
    cells[12] = element(scenario === 'bad' ? '3元' : '1.05')
    cells[14] = element(scenario === 'noGMV' ? '-' : '1,009.99')
    cells[27] = element(scenario === 'noNet' ? '' : '8.01')
    if (retry && departed.has(page) && scenario === 'retryChanged' && !i) cells[1] = element('素材ID:444444444444')
    if (late || scenario === 'allPending' || (retry && !departed.has(page))) {
      cells[4] = element('-')
      cells[5] = element('商品已删除')
      cells[8] = element('0')
    }
    if (scenario === 'rejected' && first) cells[4] = element('审核不通过')
    if (scenario === 'batch1' && page === 1) cells[4] = element('-')
    if (scenario === 'batch2') {
      if (page === 1 && i > 0) cells[4] = element('-')
      if (page === 2 && i === 0) cells[5] = element('商品已删除')
      if (page === 2 && i === 1) cells[4] = element('审核通过')
    }
    return element('素材ID', {}, {cells})
  })
  const loading = scenario === 'partial' && read < 4
  const status = loading ? '' : '投放状态：投放中'
  const drawer = element('ID：' + plan + '\n当前周期：今天\n' + status + '\n添加视频\n' +
    rows.map(row => row.cells[5].innerText).join('\n'), {
    input: [{...element(''), value: loading && read === 1 ? '' : day}, {...element(''), value: scenario === 'date' ? '' : day}],
    '.oc-table-pagination': [bar], tr: rows
  })
  return element('', {'.oc-drawer-body-wrap': [drawer]}, {body})
}

globalThis.WebSocket = class {
  constructor(address) {
    assert.equal(address, 'ws://127.0.0.1:9222/devtools/browser/abc')
    queueMicrotask(() => this.onopen())
  }
  send(message) {
    const {id, sessionId, method, params} = JSON.parse(message)
    if (method === 'Target.closeTarget') console.error('Target.closing', JSON.stringify(params))
    console.error(method)
    let result
    if (method === 'Target.createTarget') {
      assert.deepEqual(params, process.argv[5] === '--window' ? {url: 'about:blank', background: false, newWindow: true} : {url: 'about:blank', background: true})
      result = {targetId: 'new'}
      console.error('Target.created', JSON.stringify({params, ...result}))
    } else if (method === 'Target.attachToTarget') {
      assert.deepEqual(params, {targetId: 'new', flatten: true})
      result = {sessionId: 'attached'}
    } else if (method === 'Target.closeTarget') {
      assert.deepEqual(params, {targetId: 'new'})
      result = {success: scenario !== 'close'}
    } else {
      assert.equal(sessionId, 'attached')
      if (method === 'Page.navigate') {
        assert.equal(params.url, `https://qianchuan.jinritemai.com/uni-prom?aavid=${account}&dr=${day}%2C${day}`)
        href = params.url + '&extra=1'
        navigations++
        console.error('导航', time - started)
        result = {loaderId: 'loaded'}
        if (navigations === 2 && scenario === 'navError') result.errorText = 'failed'
        if (navigations === 2 && scenario === 'navSlow') time += 120000
      } else {
        assert.equal(method, 'Runtime.evaluate')
        const document = dom()
        if (scenario === 'midnight' && page) {
          Date.prototype.toLocaleDateString = () => '2099-01-01'
        }
        if (scenario === 'loading' && time - started < 120000) document.querySelectorAll = () => []
        const value = runInNewContext(params.expression, {document, location: {href}, URL, Date})
        if (time - started >= 60000 && scenario === 'rollover') Date.prototype.toLocaleDateString = () => '2099-01-01'
        if (time - started >= 60000 && scenario === 'expired') time = started + 550000
        result = {result: {value}}
      }
    }
    this.onmessage({data: JSON.stringify({id, sessionId, result})})
  }
  close() { console.error('end', page, time - started) }
}
