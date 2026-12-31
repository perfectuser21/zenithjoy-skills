import { createRequire } from 'node:module';
import { readFileSync } from 'node:fs';
import { isDeepStrictEqual as equal } from 'node:util';
import { pathToFileURL } from 'node:url';
import { digest, draft, fields, object, requireValue, text } from './definition.mjs';

export { digest, draft, fields, key, newer, requireValue, text, uuid, version } from './definition.mjs';

function matches(value, schema) {
  if (!object(schema) || Object.keys(schema).some(k => !['type','items','enum','description'].includes(k))) return false;
  const types = Array.isArray(schema.type) ? schema.type : [schema.type];
  return types.some(type => {
    if (type === 'array') return Array.isArray(value) && value.every(item => matches(item, schema.items));
    if (type === 'null') return value === null;
    if (type === 'integer') return Number.isSafeInteger(value);
    return ['string','number','boolean'].includes(type) && typeof value === type;
  }) && (schema.enum === undefined || (Array.isArray(schema.enum) && schema.enum.some(v => equal(value,v))));
}
export function conforms(value, schema) {
  return object(value) && equal(Object.keys(value).sort(), fields(schema))
    && Object.entries(value).every(([k,v]) => matches(v, schema.properties[k]));
}

function checkAcceptance(criteria, assertions, differences, missing) {
  if (criteria.length === 1 && assertions === undefined) return;
  const rows = Array.isArray(assertions) ? assertions : [];
  if (rows.some(a => a?.result === 'fail' || a?.result === 'unknown' || a?.conflict)) {
    differences.push('语义');
    return;
  }
  const covered = new Set();
  for (const row of rows) {
    if (!text(row?.claim) || !text(row.basis) || row.result !== 'pass') {
      missing.push('完整语义断言');
      return;
    }
    const named = criteria.indexOf(row.claim);
    const {acceptance_index:index = criteria.length === 1 ? 0 : named} = row;
    if (Number.isInteger(index) && index >= 0 && index < criteria.length &&
      (named === -1 || criteria[index] === row.claim)) covered.add(index);
  }
  for (const i of criteria.keys()) if (!covered.has(i)) missing.push('acceptance['+i+']');
}

export function check(spec, packet, original) {
  const {order,delivery,readback,judgment,review} = packet;
  const {fingerprint} = draft(spec);
  const records = [order, delivery, readback];
  const semantic = spec.semantic || order?.semantic === true;
  if (spec.side_effects !== 'none') {
    const {verify} = createRequire(import.meta.url)('../../workflow-verification/scripts/local.mjs');
    const result = verify(packet,Date.now(),original);
    const {differences,missing} = result;
    if (!conforms(order?.input,spec.inputs) || !conforms(order?.expected,spec.outputs)) missing.push('原单输入或预期');
    for (const r of records.filter(Boolean)) {
      if (!text(r.idempotency_key)) missing.push('幂等键');
      else if (text(order?.idempotency_key) && r.idempotency_key !== order.idempotency_key) differences.push('幂等键');
      if (r.fingerprint !== fingerprint) differences.push('活动版本');
    }
    if (order && (!equal(order.side_effects,[spec.side_effects]) || (spec.semantic && order.semantic === false)
      || order.phase !== spec.key+'/end' || order.via !== spec.readback)) differences.push('作用合同');
    if (delivery && delivery.destination !== spec.destination) differences.push('去向');
    if (review && review.claimed_result !== 'success') missing.push('语义复核未确认成功');
    if (semantic && result.verdict === 'PASS') checkAcceptance(spec.acceptance,review?.assertions,differences,missing);
    if ([order,readback,review].some(r => r?.actor === spec.author)) missing.push('独立复核');
    const verdict = differences.length ? 'FAIL' : missing.length ? 'UNKNOWN' : 'PASS';
    return {...result,verdict,fingerprint,reverify:verdict !== 'PASS',retry_allowed:false};
  }
  const differences = [], missing = [];
  if ([...records,judgment].some(r => r?.side_effects !== undefined && !equal(r.side_effects,[]))) differences.push('只读活动出现副作用');
  if (semantic) records.push(judgment);
  const refs = records.map(r => r?.ref).filter(text);
  const actors = records.map(r => r?.actor).filter(text);
  if (order?.actor === spec.author || readback?.actor === spec.author) missing.push('独立目标或读回');
  if (!text(order?.id) || new Set(refs).size !== records.length || new Set(actors).size !== records.length) missing.push('独立原件');
  for (const record of records) {
    if (!record) continue;
    if (record.id !== order?.id || record.fingerprint !== fingerprint) differences.push('原单或版本');
  }
  if (!conforms(order?.input, spec.inputs) || !conforms(order?.expected, spec.outputs)) missing.push('原单输入或预期');
  if (readback && readback.source !== spec.readback) differences.push('读回来源');
  if (delivery && delivery.destination !== spec.destination) differences.push('去向');
  for (const [label, record] of [['交件',delivery],['读回',readback]]) {
    if (!object(record?.output)) { missing.push(label); continue; }
    for (const k of fields(spec.outputs)) {
      if (!Object.hasOwn(record.output,k)) missing.push(label + '.' + k);
      else if (Object.hasOwn(order?.expected ?? {}, k) && !equal(order.expected[k],record.output[k])) differences.push(label + '.' + k);
    }
    if (Object.keys(record.output).some(k => !Object.hasOwn(spec.outputs.properties,k))) differences.push(label + '多余字段');
  }
  for (const k of fields(spec.outputs)) {
    if (!Object.hasOwn(order?.expected ?? {},k) && Object.hasOwn(delivery?.output ?? {},k)
      && Object.hasOwn(readback?.output ?? {},k) && !equal(delivery.output[k],readback.output[k])) {
      differences.push('交件与读回.' + k);
    }
  }
  if (semantic) {
    if (!['PASS','FAIL'].includes(judgment?.verdict) || judgment.actor === spec.author
      || judgment.evidence_sha256 !== digest({order,delivery,readback})) missing.push('独立语义判断');
    else if (judgment.verdict === 'FAIL') differences.push('语义');
    else checkAcceptance(spec.acceptance,judgment.assertions,differences,missing);
  }
  if (records.some(r => r?.anomaly)) differences.push('运行异常');
  const verdict = differences.length ? 'FAIL' : missing.length ? 'UNKNOWN' : 'PASS';
  return {verdict, differences, missing, refs, fingerprint, reverify:verdict !== 'PASS'};
}

export function verify(spec, suite, runs, readbacks) {
  const candidate = draft(spec);
  requireValue(suite.goal === spec.goal && text(suite.ref) && text(suite.actor) && suite.actor !== spec.author
    && suite.fingerprint === candidate.fingerprint, '独立目标或版本不符');
  const keys = new Set();
  const seen = new Set(), coverage = new Set(), results = [];
  requireValue(Array.isArray(suite.cases) && object(runs), '缺样例或试跑');
  for (const {order, verdict} of suite.cases) {
    requireValue(['PASS','FAIL','UNKNOWN'].includes(verdict) && text(order.id) && !seen.has(order.id) && order.actor === suite.actor
      && order.fingerprint === candidate.fingerprint && text(order.ref)
      && conforms(order.input, spec.inputs) && conforms(order.expected, spec.outputs), '样例原单无效');
    seen.add(order.id);
    if (spec.side_effects !== 'none') {
      requireValue(text(order.idempotency_key) && !keys.has(order.idempotency_key), '缺幂等键或重复试跑');
      keys.add(order.idempotency_key);
    }
    const run = Object.hasOwn(runs, order.id) && runs[order.id];
    requireValue(run && !Object.hasOwn(run,'order') && run.delivery?.actor !== suite.actor, '缺独立试跑 ' + order.id);
    const result = check(spec,{...run,order},readbacks?.[order.id]);
    requireValue(result.verdict === verdict, '样例结论不符 ' + order.id);
    if (verdict === 'PASS') coverage.add('PASS');
    if (verdict === 'FAIL' && !result.missing.length && conforms(run.delivery?.output,spec.outputs)
      && equal(run.readback?.output,order.expected) && !equal(run.delivery.output,order.expected)
      && result.differences.every(d => d.startsWith('交件.') || d === '语义')) coverage.add('FAIL');
    if (verdict === 'UNKNOWN' && !run.readback && run.delivery?.actor !== order.actor
      && run.delivery?.ref !== order.ref && text(run.delivery?.ref) && text(run.delivery.actor)
      && equal(run.delivery.output,order.expected)) coverage.add('UNKNOWN');
    results.push({id:order.id,...result});
  }
  requireValue(coverage.size === 3
    && seen.size === Object.keys(runs).length, '须覆盖正常、错误、缺证及全部试跑');
  return {...candidate, suite_ref:suite.ref, results};
}

export function cli(commands) {
  try {
    const [name,...paths] = process.argv.slice(2);
    requireValue(Object.hasOwn(commands,name), '可用命令 ' + Object.keys(commands).join('、'));
    const result = commands[name](...paths.map(path => JSON.parse(readFileSync(path,'utf8'))));
    console.log(JSON.stringify(result));
    if (result.reverify || result.gaps?.length) process.exitCode = 1;
  } catch (error) {
    console.log(JSON.stringify({gaps:[error.message],reverify:true,formal_release:false}));
    process.exitCode = 1;
  }
}
const entry = process.argv[1] && pathToFileURL(process.argv[1]).href;
if (import.meta.main ?? (entry && (import.meta.url === entry || import.meta.url === import.meta.resolve(entry)))) cli({draft,verify,check});
