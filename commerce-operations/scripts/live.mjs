import {createHash, createHmac} from 'node:crypto'
import {readFile} from 'node:fs/promises'
import {setTimeout as sleep} from 'node:timers/promises'

const [account, plan, product, mode] = process.argv.slice(2)
const runDeadline = Date.now() + 570000
const today = () => new Date().toLocaleDateString('sv-SE', {timeZone: 'Asia/Shanghai'})
const day = today()
const url = new URL('https://qianchuan.jinritemai.com/uni-prom')
url.searchParams.set('aavid', account)
url.searchParams.set('dr', [day, day].join(','))

function inspect(expected, day, plan, page, previous, detailed, revisit, returning) {
  if (new Date().toLocaleDateString('sv-SE', {timeZone: 'Asia/Shanghai'}) !== day)
    return {error: '采集跨天'}
  if (location.href === 'about:blank' && !page && !previous) return {waiting: '等待计划页加载'}
  const locationURL = new URL(location.href)
  const target = new URL(expected)
  if (locationURL.origin !== target.origin || locationURL.pathname !== target.pathname ||
      [...target.searchParams].some(([key, value]) =>
        locationURL.searchParams.getAll(key).length !== 1 || locationURL.searchParams.get(key) !== value))
    return {error: '账户、日期或页面不符'}

  if (!document.body) return {waiting: '等待页面加载'}
  const visible = e => e.checkVisibility({opacityProperty: true, visibilityProperty: true}) &&
    e.getClientRects().length > 0
  const all = (root, selector) => [...root.querySelectorAll(selector)].filter(visible)
  const total = e => {
    const matches = [...e.innerText.matchAll(/共\s*(\d+)\s*条记录/g)]
    return matches.length === 1 ? Number(matches[0][1]) : null
  }
  const planIds = text => [...text.matchAll(/(?:^|\s)ID\s*[:：]\s*(\d{10,})(?=\s|$)/g)]
  const drawers = all(document, '.oc-drawer-body-wrap')
  if (!page) {
    if (drawers.length) return {error: '计划页已有抽屉'}
    const plans = []
    let row
    const rows = all(document, 'tr')
    for (const tr of rows) {
      const ids = planIds(tr.innerText)
      if (!ids.length) continue
      if (ids.length !== 1) return {error: '计划标识不唯一'}
      plans.push(ids[0][1])
      if (ids[0][1] === plan) row = tr
    }
    const snapshot = {plans, total: total(document.body)}
    if (!row || plans.length !== snapshot.total || new Set(plans).size !== plans.length) {
      const text = document.body.innerText
      const noResults = snapshot.total === 0 ||
        /暂无|没有符合|无匹配|未找到|没有计划|无计划|无数据|未查询到|(?:未|没有|尚无|还没).*计划/.test(text)
      const blocked = /登录|登陆|扫码|验证|异常|失败|错误|权限|受限|重试|出错|故障|error|login|sign in/i.test(text)
      const empty = !noResults && !blocked && !/计划\s*ID\s*[:：]/i.test(text) &&
        !rows.some(tr => /ID\s*[:：]/i.test(tr.innerText))
      return {waiting: '计划清单不全、重复或缺指定计划', empty}
    }
    if (detailed) {
      const lines = row.innerText.split(/[\n\t]/).map(line => line.trim())
      const setting = (label, read) => {
        const index = lines.findIndex(line => label.test(line))
        if (index < 0 || lines.some((line, i) => i > index && label.test(line))) return null
        const raw = read(lines[index], index)
        const number = Number(raw?.replaceAll(',', ''))
        return number > 0 && number < 1e12 ? number : null
      }
      snapshot.settings = [
        setting(/^(?:每日预算|预算\s*[(（]\s*元\s*[)）])/, (line, i) => {
          const value = line === '每日预算'
            ? lines[i + 1]?.match(/^([^元]+)元$/)?.[1]
            : line.match(/^预算\s*[(（]\s*元\s*[)）]\s*[:：]\s*每日\s*(.+)$/)?.[1]
          return value?.match(/^[¥￥]?\s*((?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d{1,2})?)\s*元?$/)?.[1]
        }),
        setting(/^(?:1\s*小时)?净成交\s*ROI\s*目标/, (line, i) => {
          if (/^净成交\s*ROI\s*目标$/.test(line)) {
            if (lines[i + 2] !== '退款优化周期' || lines[i + 3] !== '1小时净成交' ||
                lines.filter(text => text === '退款优化周期').length !== 1) return
            return lines[i + 1].match(/^(\d+(?:\.\d{1,4})?)$/)?.[1]
          }
          return line.match(/^1\s*小时净成交\s*ROI\s*目标\s*[:：]\s*(\d+(?:\.\d{1,4})?)$/)?.[1]
        })
      ]
    }
    if (previous && JSON.stringify(snapshot) === previous) {
      const button = all(row, '*').filter(e => e.innerText?.trim() === '素材').at(-1)
      if (!button) return {waiting: '缺素材入口'}
      button.click()
    }
    return snapshot
  }

  if (!drawers.length) return {waiting: '缺视频抽屉'}
  if (drawers.length !== 1) return {error: '多个视频抽屉'}
  const [drawer] = drawers
  const text = drawer.innerText
  const dates = all(drawer, 'input')
  const ids = planIds(text.split(/当前周期\s*[:：]/, 1)[0])
  if (!/投放状态\s*[:：]\s*投放中(?=\s|$)/.test(text)) return {waiting: '投放状态缺失或非投放中'}
  if (!ids.length || dates.length < 2 || !dates[0].value || !dates[1].value || !text.includes('添加视频')) return {waiting: '抽屉信息缺失'}
  if (ids.length !== 1 || ids[0][1] !== plan ||
      dates[0].value !== day || dates[1].value !== day) return {error: '计划、投放状态或日期不符'}

  const bars = all(drawer, '.oc-table-pagination')
  if (bars.length !== 1) return {waiting: '分页信息不全'}
  const [bar] = bars
  const count = total(bar)
  const active = all(bar, '.ovui-page-turner__item--active')
  const adjacent = page === 1 ? 2 : page - 1
  const button = n => all(bar, '.ovui-page-turner__item').filter(e => e.innerText.trim() === String(n))
  if (!Number.isSafeInteger(count) || !count || active.length !== 1 ||
      active[0].innerText.trim() !== String(returning ? adjacent : page)) return {waiting: '总数或页码待核'}

  if (returning) {
    if (count !== returning.count) return {error: '视频总数变化'}
    const back = button(page)
    if (back.length !== 1) return {waiting: '分页信息不全'}
    back[0].click()
    return {returned: true}
  }

  function identifier(value, label) {
    if (value.match(/ID\s*[:：]/g)?.length !== 1) return
    return value.match(label)?.[1]
  }
  const rows = []
  for (const tr of all(drawer, 'tr')) {
    if (!tr.innerText.includes('素材ID')) continue
    if (tr.cells.length !== 32) return {waiting: '视频列数不符'}
    const cell = i => visible(tr.cells[i]) ? tr.cells[i].innerText.trim() : ''
    const id = identifier(cell(1), /(?:^|\s)素材ID\s*[:：]\s*(\d{10,})(?=\s|$)/)
    const audit = cell(4).split('\n')[0].trim()
    const item = cell(5) === '商品已删除' ? null :
      identifier(cell(5), /(?:^|\s|商品\s*)ID\s*[:：]\s*(\d{10,})(?=\s|$)/)
    const columns = detailed ? [8, 9, 12, 13, 28, 14, 27] : [8, 9, 12, 13, 28]
    const metrics = columns.map(i => {
      const money = [12, 14, 27].includes(i)
      const raw = cell(i)
      if (!/^(?:\d+|\d{1,3}(?:,\d{3})+)(?:\.\d{1,2})?$/.test(raw)) return null
      const [whole, fraction = ''] = raw.replaceAll(',', '').split('.')
      if (!money && fraction) return null
      const value = Number(money ? whole + fraction.padEnd(2, '0') : whole)
      return Number.isSafeInteger(value) ? value : null
    })
    if (!id || item === undefined || !['审核通过', '审核通过可优化', '审核不通过', '-'].includes(audit) ||
        metrics.includes(null)) return {waiting: '视频字段待核'}
    rows.push({id, audit, item, metrics})
  }
  if (rows.length !== Math.min(10, count - 10 * (page - 1))) return {waiting: '视频页行数不符'}
  const snapshot = {count, rows}
  if (previous !== JSON.stringify(snapshot)) return snapshot
  if (revisit) {
    const away = button(adjacent)
    if (away.length === 1) {
      away[0].click()
      return {count, ids: rows.map(row => row.id)}
    }
  }
  if (page * 10 < count) {
    const buttons = button(page + 1)
    if (buttons.length !== 1) return {error: '下一页缺失或重复'}
    buttons[0].click()
  }
  return snapshot
}

const result = {status: '待核', usable: false, day, pages: 0, unique: 0, pending: 0}
function fail(reason) {
  result.reason = reason
  throw new Error()
}

async function collect(call, navigate) {
  const seen = new Set()
  const totals = Array(mode ? 7 : 5).fill(0)
  let rejectedPaid = 0
  const audits = {}
  const materials = []
  let retries = 6
  const key = mode && typeof materialKey === 'string' ? Buffer.from(materialKey, 'hex') : null
  async function stable(page) {
    const deadline = Math.min(Date.now() + 180000, runDeadline - 20000)
    let canRecover = page === 0
    let emptySince
    let revisit = false
    let returning = false
    let original
    let previous
    let reason = '页面未稳定'
    while (Date.now() < deadline) {
      if (today() !== day) fail('采集跨天')
      const args = JSON.stringify([url.href, day, plan, page, previous, Boolean(mode), revisit, returning && original])
      const reply = await call('Runtime.evaluate', {
        expression: `(${inspect})(...${args})`, returnByValue: true
      }, Math.min(15000, deadline - Date.now()))
      const data = reply.result.value
      if (today() !== day) fail('采集跨天')
      if (Date.now() >= deadline) fail(reason)
      if (data.error) fail(data.error)
      if (data.ids || data.returned) {
        if (data.ids) {
          retries--
          original = data
        }
        returning = Boolean(data.ids)
        revisit = false
        previous = undefined
        await sleep(500)
        continue
      }
      if (data.plans || data.empty === false) canRecover = false
      if (!data.empty) emptySince = undefined
      if (data.waiting) {
        reason = data.waiting
        previous = undefined
        if (canRecover && data.empty) {
          emptySince ??= Date.now()
          const remaining = deadline - Date.now()
          if (Date.now() - emptySince >= 60000 && remaining > 30000) {
            canRecover = false
            await navigate(remaining - 30000)
            continue
          }
        }
        await sleep(Math.min(1000, deadline - Date.now()))
        continue
      }
      if (page) {
        if (mode && data.count > 500) fail('统计超限')
        if (result.total !== undefined && data.count !== result.total) fail('视频总数变化')
        const ids = data.rows.map(row => row.id)
        if (new Set(ids).size !== ids.length) fail('页内素材重复')
        if (ids.some(id => seen.has(id))) {
          reason = '跨页素材重复'
          previous = undefined
          await sleep(1000)
          continue
        }
        if (original && data.count !== original.count) fail('视频总数变化')
        if (original && ids.some((id, i) => id !== original.ids[i])) fail('视频字段待核')
        if (data.rows.some(row => row.item && row.item !== product)) fail('商品不符')
      }
      const current = JSON.stringify(data)
      if (current === previous) return data
      previous = current
      revisit = !original && retries > 0 && !result.pending && data.count > 10 &&
        data.rows.every(row => row.item === null && row.audit === '-') &&
        Date.now() + 15000 < deadline
      const pending = data.rows?.some(row => !row.item || row.audit === '-')
      await sleep(revisit ? 8000 : pending ? 5000 : 1000)
    }
    fail(reason)
  }

  const listing = await stable(0)
  result.plans = listing.plans
  do {
    const {rows, count} = await stable(result.pages + 1)
    result.total = count
    result.pages++
    for (const {id, item, audit, metrics} of rows) {
      seen.add(id)
      if (key) materials.push({
        tag: createHmac('sha256', key).update(id).digest('hex'),
        audit: audit === '-' ? null : audit, product: Boolean(item)
      })
      if (!item || audit === '-') result.pending++
      else audits[audit] = (audits[audit] ?? 0) + 1
      if (audit === '审核不通过' && metrics[3] > 0) rejectedPaid++
      metrics.forEach((v, i) => {
        totals[i] += v
        if (!Number.isSafeInteger(totals[i])) fail('统计超限')
      })
    }
    result.unique = seen.size
  } while (result.unique < result.total)
  const [曝光, 点击, 消耗分, 支付订单, 净单] = totals
  Object.assign(result, {plan, product, audits, totals: {曝光, 点击, 消耗分, 支付订单, 净单}})
  if (mode) {
    const digest = text => createHash('sha256').update(text).digest('hex')
    Object.assign(result, {
      scope_hash: digest([account, plan, product].join('/')),
      id_hash: digest([...seen].sort().join('\n')),
      at: new Date().toISOString(), settings: listing.settings, rejected_paid: rejectedPaid,
      money: {gmv: totals[5], net_gmv: totals[6]}
    })
    if (key) {
      result.materials = materials
      result.material_hash = digest(JSON.stringify([result.id_hash, materials]))
    }
  }
}

async function run() {
  if ((process.argv.length !== 5 && !(process.argv.length === 6 && mode === '--window')) || ![account, plan, product].every(id => /^\d{10,}$/.test(id)))
    fail('参数须为三个十进制长编号，可追加 --window')
  const [port, path] = (await readFile('browser/DevToolsActivePort', 'utf8')).trim().split(/\r?\n/)
  if (!/^\d{1,5}$/.test(port) || !/^\/devtools\/browser\/[a-f0-9-]+$/i.test(path)) fail('本地浏览器入口无效')
  const ws = new WebSocket(`ws://127.0.0.1:${port}${path}`)
  let sequence = 0
  let sessionId
  function exchange(send, timeout = 15000) {
    let timer
    return new Promise((resolve, reject) => {
      timer = setTimeout(reject, timeout)
      ws.onclose = ws.onerror = () => reject()
      send(resolve, reject)
    }).finally(() => clearTimeout(timer))
  }
  function call(method, params = {}, timeout) {
    const id = ++sequence
    return exchange((resolve, reject) => {
      ws.onmessage = event => {
        const msg = JSON.parse(event.data)
        if (msg.id !== id || msg.sessionId !== sessionId) return
        if (msg.error || msg.result.exceptionDetails) reject()
        else resolve(msg.result)
      }
      ws.send(JSON.stringify({id, method, params, sessionId}))
    }, timeout)
  }
  async function navigate(timeout) {
    const navigation = await call('Page.navigate', {url: url.href}, timeout)
    if (navigation.errorText || !navigation.loaderId) fail('导航失败')
  }
  try {
    await exchange(resolve => { ws.onopen = () => resolve() })
    const {targetId} = await call('Target.createTarget', mode
      ? {url: 'about:blank', background: false, newWindow: true}
      : {url: 'about:blank', background: true})
    if (!targetId) fail('临时页创建失败')
    try {
      sessionId = (await call('Target.attachToTarget', {targetId, flatten: true})).sessionId
      if (!sessionId) fail('临时页连接失败')
      await navigate(180000)
      await collect(call, navigate)
    } finally {
      sessionId = undefined
      if (!(await call('Target.closeTarget', {targetId})).success) fail('临时页关闭待核')
    }
  } finally {
    ws.close()
  }
}

try {
  await run()
  if (today() !== day) fail('采集跨天')
  if (result.pending) fail('商品归属或审核待核')
  Object.assign(result, {status: '已核', usable: true})
} catch {
  if (result.reason !== '商品归属或审核待核') {
    delete result.materials
    delete result.material_hash
  }
  result.reason ??= '本地浏览器读取或关闭失败'
  process.exitCode = 1
}
console.log(JSON.stringify(result))
