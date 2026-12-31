import {object, requireValue as check, text} from '../../activity-authoring/scripts/definition.mjs';

function field(value, path, missing, valid = text) {
  if (value == null) {
    missing.push(path);
    return null;
  }
  check(valid(value), path + ' 格式不符');
  return value;
}

function records(data, key, missing) {
  const rows = field(data[key], key, missing, Array.isArray);
  if (rows?.length === 0) missing.push(key);
  const ids = new Set();
  for (const row of rows ?? []) {
    check(object(row) && text(row.id) && !ids.has(row.id), key + ' 缺编号或编号重复');
    ids.add(row.id);
  }
  return rows ?? [];
}

export function assessmentOperation({plan, change, baseline, inventory}) {
  if (plan.feedback !== undefined || plan.handoff !== undefined || baseline !== undefined ||
    (Array.isArray(inventory?.costs) && inventory.costs.some(row => row?.baseline_pin !== undefined))) return '003';
  return change !== undefined ? '001' : '002';
}

function checkRelease(assessment, evidence, missing, evaluate) {
  const {expected,kind,differences} = evidence;
  const {plan,pin} = assessment ?? {};
  if (plan?.target && plan.target !== expected.target) differences.push('assessment.target');
  if (plan?.kind && plan.kind !== kind) differences.push('assessment.kind');
  if (pin?.version && pin.version !== expected.version) differences.push('assessment.version');
  if (differences.length) return;
  if (plan?.purpose !== 'release' || !plan.target || !plan.kind) {
    missing.push('assessment');
    return;
  }
  const {change,baseline} = assessment;
  const operation = assessmentOperation(assessment);
  if (operation === '003' && (!object(baseline) || !object(change))) {
    missing.push(!object(baseline) ? 'assessment.baseline' : 'assessment.change');
    return;
  }
  const receipt = evaluate?.(assessment,operation);
  if (!receipt) missing.push('--original');
  else if (receipt.status !== (operation === '002' ? 'evaluated' : 'verified')) {
    missing.push('assessment');
    if (receipt.owner_action === 'revise_and_retest') {
      const {owner_action,retry,findings} = receipt;
      return {owner_action,retry,findings};
    }
  } else if (receipt.plan.workflows.some(id => receipt.plan.release[id].endpoint !== expected.endpoint))
    differences.push('assessment.endpoint');
  else {
    evidence.assessment = receipt.evidence;
    evidence.assessment_operation = operation;
  }
}

function delivery({direction, target, data}, kind, missing, evaluate) {
  check(['publish','rollback'].includes(direction), '须指定发布或回退');
  const {from, to, endpoint, observed} = data;
  check([from,to,endpoint].every(text) && from !== to, '须指定目标端和不同的起止版本');
  check(observed == null || object(observed), '目标端读回应为对象');
  const expected = {target, endpoint, version:to};
  const differences = [], readback = {};
  for (const key of [...Object.keys(expected),'ref']) {
    const value = field(observed?.[key], 'observed.' + key, missing);
    readback[key] = value;
    if (value && key !== 'ref' && value !== expected[key]) differences.push(key);
  }
  const evidence = {kind, direction, from, recovery_version:from, expected, readback, differences, verification:'workflow-verification'};
  if (direction === 'publish' && !differences.length) {
    const revision = checkRelease(data.assessment, evidence, missing, evaluate);
    if (revision) return {status:'needs_evidence', evidence, ...revision, next:'按原场景和目标退修复评，禁止重发。'};
  }
  if (differences.length) return {status:'mismatch', evidence, next:'停止推进，核查目标端差异和受影响对象，禁止重发。'};
  if (direction === 'publish' && missing.length)
    return {status:'needs_evidence', evidence, next:'补齐目标端读回、同版发布整单评估和独立原件，按原场景复核，禁止重发。'};
  return {status:'pending_verification', evidence, next:missing.length
    ? '核对授权和当前版本，补取目标端独立读回，状态未知时禁止重发。'
    : '交 004 用独立原件核验对象、版本、入口、授权和副作用。'};
}

function dependents(value, path, missing) {
  return field(value, path, missing, list => Array.isArray(list) && list.every(text)
    && new Set(list).size === list.length);
}

function date(value) {
  return text(value) && /^\d{4}-\d\d-\d\d$/.test(value) && Number.isFinite(Date.parse(value))
    && new Date(value).toISOString().slice(0,10) === value;
}

function governance({scene, target, data}, kind, missing) {
  const ref = field(data.ref, 'ref', missing);
  let evidence, next;
  if (scene === '28') {
    const groups = new Map();
    const rows = records(data, 'capabilities', missing);
    for (const [i,row] of rows.entries()) {
      const contract = field(row.contract, 'capabilities[' + i + '].contract', missing);
      if (!contract) continue;
      if (!groups.has(contract)) groups.set(contract, []);
      groups.get(contract).push(row.id);
    }
    const duplicates = [...groups.values()].filter(ids => ids.length > 1);
    evidence = {duplicates, compared:[...groups.values()].flat().length};
    next = '对同合同候选核对版本、权限、使用方和实际效果，保留原件。';
  } else if (scene === '31') {
    const asOf = field(data.as_of, 'as_of', missing, date);
    const threshold = field(data.idle_days, 'idle_days', missing, n => Number.isSafeInteger(n) && n > 0);
    const items = records(data, 'items', missing).map((item, i) => {
      const path = 'items[' + i + '].';
      const last = field(item.last_used, path + 'last_used', missing, date);
      const users = dependents(item.dependents, path + 'dependents', missing);
      const days = asOf && last ? (Date.parse(asOf) - Date.parse(last)) / 86400000 : null;
      check(days === null || days >= 0, '末次使用晚于盘点日');
      const candidate = ref && days !== null && threshold && users ? days >= threshold && !users.length : null;
      return {id:item.id, days, dependents:users, candidate};
    });
    evidence = {as_of:asOf, idle_days:threshold, items};
    next = '逐项复查闲置候选的季节性使用和隐性依赖，交负责人裁定。';
  } else {
    check(/^2[1-4]$/.test(scene) && kind, '未知治理场景');
    const users = dependents(data.dependents, 'dependents', missing);
    evidence = {kind, target, dependents:users, affected:users?.length ?? null};
    next = users?.length ? '保留现有版本，先为使用方规划迁移和回归。' : '复核使用方清单完整性及恢复方案，交负责人审议退役。';
  }
  return {status:'advisory', evidence:{ref,...evidence}, next:missing.length ? '保留现状，补齐目录和使用证据。' : next};
}

// 监控只返回统计和从零开始的样本下标，分类码、脚本名和原始日志留在本地。
function groupSamples(rows, indices, key, missing) {
  const groups = new Map();
  for (const i of indices) {
    const value = field(rows[i][key], 'runs[' + i + '].' + key, missing);
    if (!value) continue;
    if (!groups.has(value)) groups.set(value, []);
    groups.get(value).push(i);
  }
  return [...groups.values()].sort((a,b) => b.length - a.length);
}

function incidentGroups(runs, failures, missing) {
  const keys = ['target','base','source_id'];
  if (!failures.some(i => keys.some(key => Object.hasOwn(runs[i],key)))) return;
  const sources = new Map(), groups = new Map();
  for (const i of failures) {
    const [target,base,source] = keys.map(key => field(runs[i][key], 'runs[' + i + '].' + key, missing));
    if (!target || !base || !source || !runs[i].code) continue;
    const group = JSON.stringify([target,base,runs[i].code]);
    if (sources.has(source)) {
      check(sources.get(source) === group, '同一事件来源的对象、版本或分类冲突');
      continue;
    }
    sources.set(source, group);
    if (!groups.has(group)) groups.set(group, []);
    groups.get(group).push(i);
  }
  if (!missing.length) return [...groups.values()].sort((a,b) => b.length - a.length);
}

function results(runs, missing) {
  return runs.map((row,i) => field(row.outcome, 'runs[' + i + '].outcome', missing,
    x => ['success','failure'].includes(x)));
}

function usage(runs, currency, missing) {
  const unit = field(currency, 'currency', missing, x => text(x) && /^[A-Z]{3}$/.test(x));
  check(!unit || runs.every(row => row.currency === undefined || row.currency === unit), '费用币种不一致');
  function sum(key, valid) {
    let total = runs.length ? 0 : null;
    for (const [i,row] of runs.entries()) {
      const value = field(row[key], 'runs[' + i + '].' + key, missing, valid);
      total = value === null || total === null ? null : total + value;
      check(total === null || valid(total), '统计值超出范围');
    }
    return total;
  }
  const tokens = n => Number.isSafeInteger(n) && n >= 0;
  const input = sum('input_tokens', tokens), output = sum('output_tokens', tokens);
  const cost = sum('cost', n => Number.isFinite(n) && n >= 0);
  const total = input === null || output === null ? null : input + output;
  check(total === null || tokens(total), 'Token 总量超出范围');
  const outcomes = results(runs, missing);
  const successes = outcomes.filter(x => x === 'success').length;
  const priced = unit && cost !== null && !outcomes.includes(null);
  const failed = priced ? runs.reduce((n,row) => row.outcome === 'failure' ? n + row.cost : n, 0) : null;
  return {input_tokens:input, output_tokens:output, total_tokens:total, currency:unit, cost:unit ? cost : null,
    failure_cost:failed, cost_per_success:priced && successes ? cost / successes : null, successes};
}

function monitoring({scene, data}, missing) {
  const runs = records(data, 'runs', missing);
  const indices = [...runs.keys()];
  let metrics, next;
  if (scene === '29') {
    metrics = usage(runs, data.currency, missing);
    next = '对照同口径账单复核用量与实付费用。';
  } else if (scene === '30') {
    const groups = groupSamples(runs, indices, 'script', missing);
    const flags = runs.map((row,i) => field(row.reused, 'runs[' + i + '].reused', missing, x => typeof x === 'boolean'));
    const reused = flags.filter(Boolean).length;
    metrics = {groups, reused, calls:runs.length, reuse_rate:missing.length ? null : reused / runs.length};
    next = '按脚本调用分组复查重复实现和未复用原因。';
  } else {
    check(/^2[567]$/.test(scene), '未知监控场景');
    const outcomes = results(runs, missing);
    const successes = indices.filter(i => outcomes[i] === 'success');
    const failures = indices.filter(i => outcomes[i] === 'failure');
    if (scene === '25') {
      metrics = {successes, failures, success_rate:missing.length ? null : successes.length / runs.length};
      next = '按相同周期和口径比较成功率，抽查失败样本。';
    } else {
      const samples = scene === '26' ? failures : successes;
      metrics = {samples, groups:groupSamples(runs, samples, 'code', missing)};
      next = scene === '26' ? '按频次复查失败原件和复现条件。' : '优先复查高频成功案例的可复用条件。';
      const incidents = scene === '26' && incidentGroups(runs, failures, missing);
      if (incidents) {
        metrics.incident_groups = incidents;
        next = '按候选组比对事件原件、原单和首次偏离，再按 003 规则复核。';
      }
    }
  }
  return {status:'report', evidence:{samples_count:runs.length,...metrics}, next:missing.length ? '补齐样本缺项后按同一口径重算。' : next};
}

export function runOperation(request, plan, evaluate) {
  check(object(request) && object(request.data) && text(request.target) && text(request.scene)
    && request.scene === plan?.scene, '缺少对象、场景、数据或计划不符');
  const missing = [];
  let result;
  if (plan.flow === 'deliver') {
    check(/^(1[789]|20)$/.test(plan.scene) && plan.kind, '未知交付场景');
    result = delivery(request, plan.kind, missing, evaluate);
  } else {
    check(request.direction === undefined, '仅交付可指定方向');
    if (plan.flow === 'govern') result = governance(request, plan.kind, missing);
    else {
      check(plan.flow === 'monitor', '未知工作流');
      result = monitoring(request, missing);
    }
  }
  if (missing.length && result.status !== 'mismatch') result.status = 'needs_evidence';
  return {...result, missing, applied:false, formal_release:false};
}
