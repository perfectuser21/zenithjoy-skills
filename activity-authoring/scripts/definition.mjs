import { createHash } from 'node:crypto';
import { readFileSync } from 'node:fs';
import { isDeepStrictEqual as equal } from 'node:util';

export const digest = value => createHash('sha256').update(JSON.stringify(value,
  (_, v) => object(v) ? Object.fromEntries(Object.keys(v).sort().map(k => [k, v[k]])) : v)).digest('hex');
const checker = createHash('sha256')
  .update(readFileSync(new URL(import.meta.url)))
  .update(readFileSync(new URL('./activity.mjs',import.meta.url))).digest('hex');
export const object = v => v !== null && typeof v === 'object' && !Array.isArray(v);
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
