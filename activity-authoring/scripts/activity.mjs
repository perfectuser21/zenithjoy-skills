import { createRequire } from 'node:module';
import { createHash } from 'node:crypto';
import { readFileSync } from 'node:fs';
import { isDeepStrictEqual as equal } from 'node:util';
import { pathToFileURL } from 'node:url';

export const digest = value => createHash('sha256').update(JSON.stringify(value,
  (_, v) => object(v) ? Object.fromEntries(Object.keys(v).sort().map(k => [k, v[k]])) : v)).digest('hex');
const checker = createHash('sha256').update(readFileSync(new URL(import.meta.url))).digest('hex');
const object = v => v !== null && typeof v === 'object' && !Array.isArray(v);
export const text = v => typeof v === 'string' && v.trim().length > 0 && v === v.trim();
export const key = v => text(v) && /^[a-z][a-z0-9_.-]{0,99}$/.test(v);
export const uuid = v => text(v) && /^[a-f0-9]{8}(?:-[a-f0-9]{4}){3}-[a-f0-9]{12}$/i.test(v);
export const version = v => text(v) && /^(0|[1-9]\d*)(\.(0|[1-9]\d*)){2}$/.test(v);
export function requireValue(ok, message) {
  if (!ok) throw new Error(message);
}

export function fields(schema) {
  requireValue(schema?.type === 'object' && object(schema.properties), '缺对象字段定义');
  const names = Object.keys(schema.properties);
  requireValue(names.length && names.every(k => /^[A-Za-z_][A-Za-z0-9_]*$/.test(k)
    && !['__proto__','prototype','constructor'].includes(k) && object(schema.properties[k]))
    && Array.isArray(schema.required) && equal([...schema.required].sort(), names.sort()) && schema.additionalProperties === false, '须显式列出全部必填字段');
  return names;
}

export function newer(next, old) {
  requireValue(version(next) && version(old), '须提供三段数字版本');
  const parts = old.split('.');
  const candidate = next.split('.');
  const index = candidate.findIndex((part,i) => part !== parts[i]);
  requireValue(index >= 0 && BigInt(candidate[index]) > BigInt(parts[index]), '须提升版本');
}

export function draft(spec) {
  const {goal, author, operation, previous, consumers, implementation: impl, acceptance, inputs, outputs} = spec;
  for (const k of ['goal','author','name','destination','readback','failure','missing','idempotency','dependencies','catalog_ref','decision']) {
    requireValue(text(spec[k]), '缺少 ' + k);
  }
  requireValue(key(spec.key) && version(spec.version) && ['create','update','reuse'].includes(operation), '活动标识、版本或操作无效');
  if (operation === 'update') {
    requireValue(previous?.key === spec.key && text(previous.ref) && text(spec.consumers_ref)
      && Array.isArray(consumers) && consumers.every(c => text(c.workflow) && version(c.version) && text(c.retest)), '缺旧版或使用方复验清单');
    newer(spec.version, previous.version);
  }
  requireValue(Array.isArray(acceptance) && acceptance.length && acceptance.every(text), '缺验收条件');
  requireValue(spec.mutation_intent === undefined || spec.mutation_intent === spec.side_effects, '作用声明冲突');
  const effect = spec.side_effects !== 'none';
  requireValue(typeof spec.semantic === 'boolean', '须声明语义判断要求');
  if (effect) {
    requireValue(operation !== 'reuse', '暂不支持复用有作用的冻结活动');
    requireValue(['write','cost','send'].includes(spec.side_effects) && spec.semantic
      && [spec.authorization_ref,spec.retry_if,spec.compensation].every(text)
      && spec.destination !== spec.readback, '隔离作用缺授权依据、复核、查重或补偿说明');
  } else {
    requireValue(spec.authorization_ref === undefined && spec.compensation === undefined, '只读活动不能夹带作用合同');
  }
  requireValue(impl?.kind === 'skill' && uuid(impl.skill_id) && version(impl.version)
    && /^[\w.-]+\/[\w.-]+$/.test(impl.repo) && /^(?:[\w-]+\/)+SKILL\.md$/.test(impl.path)
    && impl.ref === impl.path && (impl.revision === 'contract' || /^[a-f0-9]{40}$/.test(impl.revision)), '缺固定 Skill 实现');
  requireValue(text(spec.source?.ref) && text(spec.source.repo) && /^[a-f0-9]{40}$/.test(spec.source.revision)
    && (impl.revision !== 'contract' || impl.repo === spec.source.repo), '缺固定定义来源');
  for (const k of fields(inputs)) requireValue(text(spec.sources?.[k]), '缺输入来源 ' + k);
  fields(outputs);
  const activity = {key:spec.key, name:spec.name, executor_kind:'agent', mutation_intent:'none',
    input_schema:inputs, output_schema:outputs, implementation:impl, acceptance};
  if (operation === 'reuse') {
    const ref = spec.shared;
    requireValue(uuid(ref?.id) && uuid(ref.version_id) && /^[a-f0-9]{64}$/.test(ref.sha256), '缺共享活动冻结版本');
    Object.assign(activity, {reuse_activity_id:ref.id, reuse_activity_definition_version_id:ref.version_id,
      reuse_contract_sha256:ref.sha256});
  }
  const fingerprint = digest({spec,checker});
  if (effect) Object.assign(activity,{mutation_intent:spec.side_effects,fingerprint});
  return {activity, goal, author, fingerprint, formal_release:false};
}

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

export function check(spec, packet) {
  const {order,delivery,readback,judgment,review} = packet;
  const {fingerprint} = draft(spec);
  const records = [order, delivery, readback];
  if (spec.side_effects !== 'none') {
    const {verify} = createRequire(import.meta.url)('../../workflow-verification/scripts/local.mjs');
    const result = verify(packet);
    const {differences,missing} = result;
    if (!conforms(order?.input,spec.inputs) || !conforms(order?.expected,spec.outputs)) missing.push('原单输入或预期');
    for (const r of records.filter(Boolean)) {
      if (!text(r.idempotency_key)) missing.push('幂等键');
      else if (text(order?.idempotency_key) && r.idempotency_key !== order.idempotency_key) differences.push('幂等键');
      if (r.fingerprint !== fingerprint) differences.push('活动版本');
    }
    if (order && (!equal(order.side_effects,[spec.side_effects]) || order.semantic !== true
      || order.phase !== spec.key+'/end' || order.via !== spec.readback)) differences.push('作用合同');
    if (delivery && delivery.destination !== spec.destination) differences.push('去向');
    if (review && review.claimed_result !== 'success') missing.push('语义复核未确认成功');
    if ([order,readback,review].some(r => r?.actor === spec.author)) missing.push('独立复核');
    const verdict = differences.length ? 'FAIL' : missing.length ? 'UNKNOWN' : 'PASS';
    return {...result,verdict,fingerprint,reverify:verdict !== 'PASS',retry_allowed:false};
  }
  const differences = [], missing = [];
  if (records.some(r => r?.side_effects !== undefined && !equal(r.side_effects,[]))) differences.push('只读活动出现副作用');
  if (spec.semantic) records.push(judgment);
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
  if (spec.semantic) {
    if (!['PASS','FAIL'].includes(judgment?.verdict) || judgment.actor === spec.author
      || judgment.evidence_sha256 !== digest({order,delivery,readback})) missing.push('独立语义判断');
    else if (judgment.verdict === 'FAIL') differences.push('语义');
  }
  if (records.some(r => r?.anomaly)) differences.push('运行异常');
  const verdict = differences.length ? 'FAIL' : missing.length ? 'UNKNOWN' : 'PASS';
  return {verdict, differences, missing, refs, fingerprint, reverify:verdict !== 'PASS'};
}

export function verify(spec, suite, runs) {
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
    const result = check(spec,{...run,order});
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
if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) cli({draft,verify,check});
