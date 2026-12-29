import {existsSync,realpathSync} from 'node:fs';
import {isDeepStrictEqual} from 'node:util';
import {readFileSync,statSync,fstatSync} from 'node:fs';

const text = value => typeof value === 'string' && value.trim() !== '' && value.trim() === value;
const fields = (row, keys) => keys.every(key => text(row?.[key]));
const matches = (a, b, keys) => keys.every(key => a[key] === b[key]);
const pin = ['entry','version','revision'];
const binding = [...pin,'skill','workflow_id','activity_id'];
const modes = ['script','visual','ai','tool','mixed','orchestration'];
const self = {
  'workflow-authoring':'orchestration',
  'activity-authoring':'mixed',
  'workflow-improvement':'mixed'
};

const meters = ['input','cache_write','cache_read','output'];
const terms = ['workflow_id','workload','quality','environment'];
const unique = values => values.every(text) && new Set(values).size === values.length;
const counts = row => meters.every(key => Number.isSafeInteger(row?.[key]) && row[key] >= 0);
const validRates = row => counts(row) && Object.keys(row).length === meters.length;
const chargeFields = new Set(['ref','order','agent','model','attempt',...meters]);
const pinned = row => fields(row,pin) && /^[a-f0-9]{40}$/.test(row.revision);

function validPricing({model,pricing,rates}) {
  if (text(model)) return text(pricing) && validRates(rates);
  if (!model || typeof model !== 'object' || Array.isArray(model) || !Object.hasOwn(model,'main')
    || !fields(pricing,['version','currency']) || pricing.precision !== 6
    || !rates || typeof rates !== 'object' || Array.isArray(rates)) return false;
  const models = new Set(Object.values(model));
  return Object.keys(model).every(text) && models.size === Object.keys(rates).length
    && [...models].every(id => text(id) && Object.hasOwn(rates,id)
      && validRates(rates[id]));
}

function auditCost(plan, run, used, gap, findings) {
  if (!plan) return gap('缺整单成本');
  if (!fields(plan,[...terms,'source','reader','ref']) || plan.reader !== run.reader
    || plan.workflow_id !== run.workflow_id || plan.environment !== 'isolated'
    || !unique([plan.source,run.actor,plan.reader]) || !validPricing(plan)
    || !pinned(plan.baseline) || !pinned(plan.script) || matches(plan.baseline,plan.script,pin)
    || (run.kind === 'script_run' && !matches(plan.script,run,pin))
    || !Array.isArray(plan.steps) || plan.steps.length < 2 || !unique(plan.steps)
    || !plan.steps.includes(run.activity_id) || !Array.isArray(plan.orders)) {
    return gap('缺冻结口径或脚本版本');
  }
  const totals = {baseline:0n,reuse:0n,exploration:0n,exception:0n};
  const tokens = {...totals};
  let repeats = 0, bases = 0;
  const baseline = plan.orders.find(o => o?.phase === 'baseline');
  function record(ref) {
    if (!text(ref) || used.has(ref)) gap('缺失或重复成本原件');
    used.add(ref);
  }
  record(plan.ref);
  for (const order of plan.orders) {
    const phase = order?.phase;
    if (!text(phase) || !Object.hasOwn(totals,phase) || !matches(order,plan,terms)
      || !isDeepStrictEqual(order.model,plan.model) || !isDeepStrictEqual(order.pricing,plan.pricing)
      || !isDeepStrictEqual(order.rates,plan.rates) || order.scope !== 'workflow'
      || !isDeepStrictEqual(order.steps,plan.steps) || !Array.isArray(order.receipts)
      || order.receipts.length !== plan.steps.length || order.status !== 'passed'
      || !Number.isSafeInteger(order.score) || order.score < 0 || order.score < baseline?.score
      || order.quality_pass !== true || order.reader !== plan.reader || order.actor !== run.actor
      || !Array.isArray(order.charges) || !order.charges.length) return gap('整单不完整或口径不符');
    record(order.ref);
    record(order.readback);
    order.receipts.forEach(record);
    if (phase !== 'reuse' && order.normal === true) gap('非复跑单标为正常');
    if (phase === 'baseline') {
      bases++;
      if (!isDeepStrictEqual(order.implementation,plan.baseline)) gap('基线版本不符');
    } else if (phase === 'reuse') {
      repeats++;
      if (!matches(order,run,binding) || !isDeepStrictEqual(order.implementation,plan.script)
        || order.reused !== true || order.normal !== true) gap('非正常复用');

    }
    const single = text(plan.model);
    let cost = 0n;
    const children = new Set();
    const attempts = new Set();
    for (const charge of order.charges) {
      const model = single ? plan.model : plan.model[charge?.agent];
      if (!text(model) || !counts(charge) || Object.keys(charge).some(k => !chargeFields.has(k))
        || !text(charge.agent) || charge.order !== order.ref
        || charge.model !== model || !Number.isSafeInteger(charge.attempt)
        || charge.attempt < 1 || charge.attempt > order.charges.length) return gap('计费明细不完整');
      record(charge.ref);
      if (charge.agent !== 'main') children.add(charge.agent);
      else attempts.add(charge.attempt);
      const rates = single ? plan.rates : plan.rates[model];
      for (const key of meters) {
        tokens[phase] += BigInt(charge[key]);
        cost += BigInt(charge[key]) * BigInt(rates[key]);
      }
    }
    if (!Number.isSafeInteger(order.retries) || attempts.size !== order.retries + 1
      || !attempts.has(1) || order.charges.some(c => c.attempt > attempts.size)
      || !Array.isArray(order.children) || !unique(order.children)
      || (!single && children.size + 1 !== Object.keys(plan.model).length)
      || order.children.length !== children.size || order.children.some(id => !children.has(id))) gap('缺主子或重试明细');
    if (!order.charges.some(c => c.agent === 'main'
      && meters.some(k => c[k] > 0))) gap('缺主 Agent 实际用量');
    totals[phase] += cost;
  }
  if (bases !== 1 || repeats < 2) gap('缺基线或多次复跑');
  else if (totals.reuse >= totals.baseline * BigInt(repeats)) gap('整单平均成本未下降');
  const stringify = row => Object.fromEntries(Object.entries(row).map(([k,v]) => [k,String(v)]));
  const summary = {trigger:run.trigger,repeats,...stringify(totals)};
  const target = plan.token_reduction_pct;
  if (target !== undefined) {
    const base = tokens.baseline * BigInt(repeats);
    if (!Number.isInteger(target) || target < 1 || target > 99 || !base) return gap('整单 Token 目标或基线无效');
    const saved = base - tokens.reuse;
    if (saved * 100n < BigInt(target) * base) {
      if (findings) findings.push({workflow_id:run.workflow_id,key:'token_reduction'});
      else gap('整单 Token 降幅未达标');
    }
    Object.assign(summary,{tokens:stringify(tokens),token_reduction_pct:target,reduction_bps:String(saved * 10000n / base)});
  }
  return summary;
}

const sha256 = value => text(value) && /^[a-f0-9]{64}$/.test(value);
const agentName = value => text(value) && /^[a-z][a-z0-9_-]{0,63}$/.test(value);
const object = value => value !== null && typeof value === 'object' && !Array.isArray(value);

function activityAgents(plan,log,gap) {
  const {activities,bindings,workflow_key:key} = log;
  if (!text(key) || key !== plan.workflow_key || log.workflow_id !== plan.workflow_id
    || !Array.isArray(activities) || !unique(activities.map(a => a.key))
    || !isDeepStrictEqual(activities.map(a => a.id),plan.steps)) return gap('整单活动与冻结流程不符');
  if (!agentName(bindings?.default) || !object(bindings.workflows)) return gap('缺实际 Agent 绑定');
  const binding = Object.hasOwn(bindings.workflows,key) ? bindings.workflows[key] : {};
  if (!object(binding) || (binding.agent !== undefined && !agentName(binding.agent))
    || (binding.activities !== undefined && !object(binding.activities))) return gap('流程 Agent 绑定无效');
  const overrides = binding.activities ?? {};
  for (const [name,agent] of Object.entries(overrides)) {
    if (!activities.some(a => a.key === name) || !agentName(agent)) gap('无效活动绑定 '+name);
  }
  return activities.map((activity,i) => {
    if (activity.key !== plan.opportunities[i].key) gap(activity.id+' 活动键不符');
    if (activity.scriptable !== plan.opportunities[i].scriptable) gap(activity.key+' 脚本适用性不符');
    return Object.hasOwn(overrides,activity.key) ? overrides[activity.key] : binding.agent ?? bindings.default;
  });
}

function auditExecution(plan,run,log,used,gap) {
  const frozen = plan.opportunities;
  const orders = plan.orders.filter(o => ['reuse','exception'].includes(o.phase));
  if (!log || log.freeze !== plan.ref || !unique([log.source,plan.source,run.actor,run.reader])
    || !Array.isArray(log.orders) || log.orders.length !== orders.length
    || !Array.isArray(frozen) || frozen.length !== plan.steps.length
    || frozen.some((s,i) => s?.id !== plan.steps[i] || !text(s.reason)
      || typeof s.scriptable !== 'boolean' || (s.existing !== null && !pinned(s.existing))
      || (!s.scriptable && (s.existing || s.tool !== null))
      || (s.tool !== null && !pinned(s.tool))
      || (s.id === run.activity_id && !isDeepStrictEqual(s.tool,plan.script)))) {
    return gap('缺冻结机会或独立执行记录');
  }
  const agents = activityAgents(plan,log,gap);
  if (!agents) return;
  const strict = plan.token_reduction_pct !== undefined || log.token_reduction_pct !== undefined
    || log.usage !== undefined || frozen.some(s=>s.fixed_actions !== undefined)
    || log.activities.some(s=>s.fixed_actions !== undefined)
    || log.orders.some(o=>o?.steps?.some(s=>s?.call?.actions !== undefined));
  const fixed = [0,0];
  if (strict) {
    if (!plan.token_reduction_pct || log.token_reduction_pct !== plan.token_reduction_pct
      || !unique(plan.orders.map(o=>o.task_id))
      || !isDeepStrictEqual(log.usage,plan.orders.map(({ref,task_id,charges})=>({ref,task_id,charges})))) {
      return gap('缺独立整单 Token 目标、任务或流水不符');
    }
    for (const [i,slot] of frozen.entries()) {
      const ids = slot.fixed_actions;
      if (!Array.isArray(ids) || !unique(ids) || Boolean(ids.length) !== slot.scriptable
        || !isDeepStrictEqual(ids,log.activities[i].fixed_actions)) return gap(slot.id+' 固定动作清单不符');
    }
  }
  const coverage = [0,0], reuse = [0,0], success = [0,0], recovery = [0,0];
  const repairs = new Map();
  const rewrites = log.orders.some(e => e?.steps?.some(s => s?.recovery?.mode === 'rewrite'));
  if (rewrites && (!unique(plan.orders.map(o => o.task_id))
    || plan.orders.some(o => !Number.isSafeInteger(o.started_at) || o.started_at <= 0))) {
    gap('修复对照缺独立任务或开始时间');
  }
  function evidence(...refs) {
    for (const ref of refs) {
      if (!text(ref) || used.has(ref)) gap('缺失或重复执行原件');
      used.add(ref);
    }
  }
  for (const {id,existing,tool,upgrade} of frozen) {
    if (!existing || !tool) continue;
    if (matches(existing,tool,pin)) {
      if (existing.sha256 !== tool.sha256) gap(id+' 同版脚本内容不符');
      continue;
    }
    if (!text(upgrade?.reason) || existing.version === tool.version || existing.revision === tool.revision) {
      gap(id+' 缺有效升级依据');
    } else evidence(upgrade.check);
  }
  for (const [i,order] of orders.entries()) {
    const event = log.orders[i];
    const normal = order.phase === 'reuse';
    if (!event || !matches(event,order,['ref','actor','reader','readback','environment'])
      || !Array.isArray(event.steps) || event.steps.length !== frozen.length) return gap('整单交付未核实');
    if (event.children !== undefined && (!Array.isArray(order.children) || !Array.isArray(event.children) || !unique(event.children)
      || !isDeepStrictEqual(new Set(event.children),new Set(order.children)))) gap('执行与账单子 Agent 不符');
    if (event.retries !== undefined && event.retries !== order.retries) gap('执行与账单重试次数不符');
    if (strict && event.task_id !== order.task_id) gap('整单任务不符');
    if (rewrites && !matches(event,order,['task_id','started_at'])) gap('任务或时间与账单不符');
    if (event.delivery !== 'passed') gap('交付待核或失败');
    let failures = 0;
    for (const [j,slot] of frozen.entries()) {
      const step = event.steps[j];
      if (step?.id !== slot.id || step.receipt !== order.receipts[j]) return gap('步骤回执不符');
      if (step.agent !== agents[j]) gap(slot.id+' 实际 Agent 不符');
      if (normal && slot.scriptable) {
        coverage[1]++;
        if (strict) fixed[1] += slot.fixed_actions.length;
      }
      if (normal && slot.existing) reuse[1]++;
      const {call,recovery:fix} = step;
      if (!slot.tool) {
        if (normal && slot.scriptable) gap(order.ref+' '+slot.id+' 漏用脚本');
        if (!text(step.manual) || call !== undefined || fix !== undefined) gap('人工判断记录不符');
        continue;
      }
      const historical = !normal && fix?.mode === 'rewrite' && slot.existing
        && isDeepStrictEqual(fix.implementation,slot.tool);
      const expected = historical ? slot.existing : slot.tool;
      if (slot.id === run.activity_id && !isDeepStrictEqual(order.implementation,expected)) gap('整单脚本版本不符');
      if (!call || step.manual !== undefined || call.actor !== run.actor || call.initiator !== 'agent'
        || call.kind !== 'run' || !sha256(slot.input_sha256) || call.input_sha256 !== slot.input_sha256
        || !sha256(expected.sha256) || call.loaded_sha256 !== expected.sha256
        || !isDeepStrictEqual(call.implementation,expected)
        || !['ok','failed','unknown'].includes(call.status) || typeof call.verified !== 'boolean'
        || (call.status !== 'ok' && call.verified)) return gap('调用身份、版本或结果不符');
      evidence(call.decision,call.ref,call.output,call.check);
      if (strict && call.verified) {
        const ids = slot.fixed_actions;
        if (!Array.isArray(call.actions) || call.actions.length !== ids.length
          || call.actions.some((a,k)=>a?.id !== ids[k] || a.call !== call.ref || a.status !== 'ok')) {
          gap(slot.id+' 固定动作未由同次调用完整执行');
        } else {
          evidence(...call.actions.map(a=>a.ref));
          if (normal) fixed[0] += ids.length;
        }
      }
      if (normal) {
        if (slot.id === run.activity_id && call.ref !== order.script_receipt) gap('非本单脚本');
        coverage[0]++;
        if (slot.existing && matches(slot.existing,slot.tool,pin)) reuse[0]++;
        success[1]++;
        if (call.verified) success[0]++;
        else gap('正常单脚本未验真');
      }
      if (normal || call.verified) {
        if (fix !== undefined) gap('多余恢复');
        continue;
      }
      failures++;
      recovery[1]++;
      if (!fix || fix.actor !== run.actor || !text(fix.reason) || fix.verified !== true
        || (fix.mode === 'readback' ? fix.effect !== 'confirmed' : fix.effect !== 'absent')
        || !['visual','rewrite','readback'].includes(fix.mode)
        || (fix.mode !== 'rewrite' ? fix.implementation !== undefined :
          !pinned(fix.implementation) || fix.implementation.revision === expected.revision
          || fix.implementation.version === expected.version)) {
        gap('接管、查证或复验不完整');
        continue;
      }
      evidence(fix.takeover,fix.probe,fix.action,fix.output,fix.check);
      recovery[0]++;
      if (fix.mode === 'rewrite') {
        if (repairs.has(slot.id)) gap('同一步多次改写须分别冻结对照');
        repairs.set(slot.id,{fix,order,historical,position:i,stepIndex:j});
      }
    }
    if (!normal && !failures) gap('异常单无故障');
  }
  if (!recovery[1]) gap('缺隔离恢复演练');
  const metrics = {trigger:run.trigger,coverage,reuse,success,recovery};
  if (strict) metrics.fixed_actions = fixed;
  if (repairs.size) {
    let verified = 0;
    for (const [id,{fix,order,historical,position,stepIndex}] of repairs) {
      const linked = historical && Number.isSafeInteger(fix.verified_at) && fix.verified_at >= order.started_at
        && orders.every((next,i) => next.phase !== 'reuse' || (i > position
          && next.started_at > fix.verified_at && next.task_id !== order.task_id
          && log.orders[i].steps[stepIndex].call.repair === fix.check));
      if (linked) verified++;
      else gap(id+' 缺修复版后续独立复跑');
    }
    metrics.repair_reuse = [verified,repairs.size];
  }
  return metrics;
}

export function audit(data, checkSelf, trusted, costs, execution, metrics, used=new Set(), findings) {
  for (const source of Object.values(data?.sources ?? {})) used.add(source);
  for (const row of [...(trusted ?? []),...(execution ?? [])]) used.add(row.source);
  const gaps = [];
  function rows(key, id) {
    const input = data?.[key];
    if (!Array.isArray(input) || !input.length) {
      gaps.push(key+':缺清单');
      return [];
    }
    const seen = new Set();
    return input.filter((row,i) => {
      if (!text(row?.[id])) {
        gaps.push(key+'['+i+']:缺'+id);
        return false;
      }
      if (seen.has(row[id])) gaps.push(row[id]+':重复'+key);
      seen.add(row[id]);
      return true;
    });
  }
  if (data?.schema !== 1 || !fields(data?.sources,['registry','triggers','runs'])) gaps.push('缺格式或来源');
  const skills = rows('skills','id');
  const registry = rows('registry','skill');
  const triggers = rows('triggers','id');
  const runs = rows('runs','trigger');
  for (const run of runs) {
    used.add(run.ref);
    used.add(run.readback);
    used.add(run.activity_receipt?.ref);
  }
  if (data?.costs !== undefined || trusted !== undefined) {
    if (!Array.isArray(data?.costs) || !isDeepStrictEqual(data.costs,trusted)
      || data.costs.length !== new Set(data.costs.map(c => c.trigger)).size
      || data.costs.some(c => !triggers.some(t => t.id === c.trigger)
        || Object.values(data.sources).includes(c.source))) gaps.push('成本来源不独立或不符');
  }
  if (data?.execution !== undefined || execution !== undefined || data?.costs?.length) {
    if (!Array.isArray(execution) || !isDeepStrictEqual(data.execution,execution)
      || execution.length !== data.costs?.length || !unique(execution.map(e => e.trigger))
      || execution.some(e => !data.costs.some(c => c.trigger === e.trigger)
        || Object.values(data.sources).includes(e.source))) gaps.push('执行来源不独立或不符');
  }
  if (checkSelf) {
    const required = checkSelf === '--self-all' ? {...self,'workflow-verification':'mixed'} : self;
    if (checkSelf === '--self-all' && triggers.some(t => t.skill === 'workflow-verification' && t.kind !== 'activity_run')) {
      gaps.push('workflow-verification:核验须为活动');
    }
    for (const [id,mode] of Object.entries(required)) {
      const skill = skills.find(s => s.id === id);
      if (skill?.mode !== mode || skill.script !== 'package' || skill.role !== 'default' || skill.family !== id || skill.entry !== id+'/SKILL.md') gaps.push(id+':自检标签');
    }
  }
  for (const family of new Set(skills.map(s => s.family))) {
    const active = skills.filter(s => s.family === family && s.role !== 'retired');
    if (active.length && active.filter(s => s.role === 'default').length !== 1) gaps.push(family+':默认版本不唯一');
  }
  for (const s of skills) {
    const gap = reason => gaps.push(s.id+':'+reason);
    if (!fields(s,['family','responsibility','exclude','error','recovery'])) gap('职责或恢复');
    if (!modes.includes(s.mode) || !['package','shared','none'].includes(s.script)
      || (s.mode === 'script' && s.script === 'none')) gap('执行标签');
    const activeWithoutScript = s.role !== 'retired' && s.script === 'none';
    const requiresScriptable = activeWithoutScript && ['mixed','orchestration'].includes(s.mode);
    if ((requiresScriptable || s.scriptable !== undefined) && typeof s.scriptable !== 'boolean') gap('脚本适用性');
    if (activeWithoutScript && s.scriptable === true) gap('未实现脚本');
    if (!pinned(s)) gap('入口或固定版本');
    if (s.role === 'default' ? s.scope !== undefined : (!['experiment','candidate','retired'].includes(s.role) || !text(s.scope))) gap('角色或范围');
    for (const key of ['normal','wrong','missing','boundary','exception','recovery']) {
      const value = s.eval?.[key];
      if (!text(value) && !(['boundary','exception','recovery'].includes(key) && text(value?.na))) gap('eval.'+key);
    }
    const reg = registry.find(r => r.skill === s.id);
    if (!reg || !fields(reg,binding) || !matches(reg,s,[...pin,'family','role','scope'])) gap('登记不符');
    const entries = triggers.filter(t => t.skill === s.id);
    if (s.script === 'none' && entries.some(t => t.kind === 'script_run')) gap('无脚本却触发脚本');
    if (s.role === 'default' && entries.length !== 1) gap('默认入口不唯一');
    if (s.role === 'retired' && entries.length) gap('退役仍触发');
    if (s.role !== 'retired' && !entries.length) gap('缺入口及实测');
  }
  for (const reg of registry) {
    if (!skills.some(s => s.id === reg.skill)) gaps.push(reg.skill+':缺标签');
  }
  for (const t of triggers) {
    const gap = reason => { gaps.push(t.id+':'+reason); };
    const reg = registry.find(r => r.skill === t.skill);
    if (!reg || !fields(t,binding) || !matches(t,reg,[...binding,'scope'])
      || !['script_run','workflow_run','activity_run'].includes(t.kind)) gap('无人管理');
    const run = runs.find(r => r.trigger === t.id);
    if (!run) {
      gap('缺回执');
      continue;
    }
    if (runs.some(r => r !== run && r.ref === run.ref)) gap('重复回执');
    if (!matches(run,t,[...binding,'scope','kind'])) gap('运行偏差');
    const skill = skills.find(s => s.id === t.skill);
    const plan = data.costs?.find(c => c.trigger === t.id);
    if (plan && skill?.script === 'none') gap('复用与脚本标签不符');
    if (skill?.script !== 'none' || skill?.scriptable || t.kind === 'script_run' || plan) {
      if (plan && registry.some(r => r.workflow_id === run.workflow_id && r.role !== 'retired'
        && !plan.steps?.includes(r.activity_id))) gap('整单缺登记活动');
      const summary = auditCost(plan,run,used,gap,findings);
      if (summary) {
        costs.push(summary);
        const rates = auditExecution(plan,run,execution?.find(e => e.trigger === t.id),used,gap);
        if (rates) metrics.push(rates);
      }
    }
    if (t.kind === 'script_run') {
      const receipt = run.activity_receipt;
      if (!fields(receipt,['ref','run','workflow_id','activity_id']) || receipt.run !== run.ref
        || !matches(receipt,run,['workflow_id','activity_id'])
        || [run.ref,run.readback].includes(receipt.ref)) gap('活动回执');
    }
    if (!fields(run,['actor','reader','ref','readback']) || run.actor === run.reader || run.ref === run.readback) gap('独立读回');
    if (!['isolated','production'].includes(run.environment) || run.status !== 'passed') gap('实测');
  }
  for (const run of runs) {
    if (!triggers.some(t => t.id === run.trigger)) gaps.push(run.trigger+':未知触发');
  }
  if (gaps.length) {
    for (const row of metrics) if (row.repair_reuse) row.repair_reuse[0] = 0;
  }
  return gaps;
}

if (import.meta.main ?? (process.argv[1] && existsSync(process.argv[1]) && realpathSync(process.argv[1]) === realpathSync(import.meta.filename))) {
  const [file,...args] = process.argv.slice(2);
  const costs = [], metrics = [];
  let gaps;
  try {
    const data = JSON.parse(readFileSync(file === '-' ? 0 : file, 'utf8'));
    const checkSelf = ['--self','--self-all'].includes(args[0]) && args.shift();
    const files = [file === '-' ? fstatSync(0) : statSync(file)];
    function original(flag) {
      if (args[0] !== flag) return;
      args.shift();
      const path = args.shift();
      const stat = statSync(path);
      if (!stat.isFile() || files.some(f => f.dev === stat.dev && f.ino === stat.ino)) throw Error();
      files.push(stat);
      return JSON.parse(readFileSync(path,'utf8'));
    }
    const trusted = original('--costs');
    const execution = original('--execution');
    if (args.length) throw Error();
    gaps = audit(data,checkSelf,trusted,costs,execution,metrics);
  } catch {
    gaps = ['无法读取清单、成本或执行原件'];
  }
  console.log(JSON.stringify({gaps,costs,metrics,formal_release:false}));
  process.exitCode = gaps.length ? 1 : 0;
}
