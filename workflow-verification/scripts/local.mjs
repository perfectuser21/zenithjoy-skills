import {originalPath, validOriginal} from './originals.mjs';
import { readFileSync } from 'node:fs';
import { pathToFileURL } from 'node:url';
import { isDeepStrictEqual as equal } from 'node:util';
import { digest, draft, text } from '../../activity-authoring/scripts/definition.mjs';

export const verificationVersion = '2.6.0';

function schema(properties) {
  return {type:'object', properties, required:Object.keys(properties), additionalProperties:false};
}

export function definition(skill_id, revision, author, catalog_ref) {
  const path = 'workflow-verification/SKILL.md';
  const repo = 'perfectuser21/zenithjoy-skills';
  const version = verificationVersion;
  const names = ['order','delivery','readback','review'];
  const list = {type:'array',items:{type:'string'}};
  const spec = {
    key:'verification', name:'独立核验', goal:'核对原单、交件和独立读回', author, version,
    operation:'create', catalog_ref, decision:'复用通用核验技能', source:{repo,revision,ref:'workflow-verification/scripts/local.mjs'},
    implementation:{kind:'skill',skill_id,repo,path,ref:path,revision,version},
    inputs:schema(Object.fromEntries(names.map(k=>[k,{type:'string'}]))),
    sources:Object.fromEntries(names.map(k=>[k,'$input.'+k])),
    outputs:schema({verdict:{type:'string',enum:['PASS','FAIL','UNKNOWN']},differences:list,missing:list,
      refs:list,evidence_sha256:{type:'string'},formal_release:{type:'boolean',enum:[false]}}),
    acceptance:['只在同单同次同对象、独立且新鲜、结果与副作用一致、所需语义复核通过时给出 PASS'],
    destination:'原单核验报告', readback:'独立复验记录', side_effects:'none', semantic:false,
    dependencies:'activity-authoring、run-verify', failure:'停止依赖动作', missing:'独立补证',
    idempotency:'按原件复核，不重做业务动作', retry_if:'获准只读复查'
  };
  draft(spec);
  return spec;
}

const fields = v => v && typeof v === 'object' && !Array.isArray(v) && Object.keys(v).length;
const effects = v => Array.isArray(v) && v.every(text);
const timestamp = v => Number.isSafeInteger(v) && v > 0;

function observable(value) {
  if (typeof value === 'number') return Number.isFinite(value) && (!Number.isInteger(value) || Number.isSafeInteger(value));
  if (value && typeof value === 'object') return Object.values(value).every(observable);
  return value === null || ['boolean','string'].includes(typeof value);
}

export function verify(packet, now=Date.now(), original) {
  return assess(packet,now,independentReadback(packet,original));
}

export function independentReadback({readback},original) {
  return !!original && original !== readback && equal(original,readback);
}

function semanticVerdict({verdict,assertions,overreach,claimed_result,agrees_with_claim,missing}) {
  const pass = verdict === 'pass';
  if ((text(overreach) && overreach !== '无') || (Array.isArray(missing) && missing.includes('验收标准冲突'))
    || (Array.isArray(assertions) && assertions.some(a=>a?.result === 'fail' || a?.conflict))
    || (text(claimed_result) && typeof agrees_with_claim === 'boolean'
      && agrees_with_claim !== (pass === (claimed_result === 'success')))) return 'FAIL';
  if (overreach !== '无' || !text(claimed_result) || typeof agrees_with_claim !== 'boolean'
    || !effects(missing) || !Array.isArray(assertions) || !assertions.length
    || !assertions.every(a=>text(a?.claim) && text(a.basis) && ['pass','unknown'].includes(a.result))) {
    return verdict === 'fail' ? 'FAIL' : 'UNKNOWN';
  }
  if (assertions.some(a=>a.result === 'unknown')) return verdict === 'fail' ? 'UNKNOWN' : 'FAIL';
  if (!pass) return 'FAIL';
  return missing.length ? 'UNKNOWN' : 'PASS';
}

export function fresh({order,delivery,readback}, now) {
  return [order?.at,delivery?.at,readback?.at,now,order?.max_age_ms].every(timestamp)
    && order.at <= delivery.at && delivery.at <= readback.at && readback.at <= now
    && now-readback.at <= order.max_age_ms;
}

function assess({order,delivery,readback,review}, now, matched) {
  const differences = [], missing = [];
  if (!matched) missing.push('与读回全文一致的独立原件');
  const evidence_sha256 = digest({order,delivery,readback});
  const records = [order,delivery,readback];
  if (order?.semantic || review !== undefined) records.push(review);
  for (const field of ['ref','actor','source']) {
    const values = records.map(r=>r?.[field]);
    if (!values.every(text) || new Set(values).size !== records.length) missing.push('独立原件.'+field);
  }
  if (records.some(r=>r?.anomaly)) differences.push('运行异常');
  for (const field of ['id','run_id','object_id','phase']) {
    const values = [order,delivery,readback].map(r=>r?.[field]).filter(text);
    if (values.length !== 3) missing.push(field);
    if (new Set(values).size > 1) differences.push(field);
  }
  if (!text(order?.via)) missing.push('指定读回来源');
  else if (text(readback?.source) && order.via !== readback.source) differences.push('读回来源');
  if (!fresh({order,delivery,readback},now)) missing.push('有效时段内的读回');

  const expected = order?.expected;
  if (!fields(expected) || !observable(expected)) missing.push('原单目标');
  if (!effects(order?.side_effects)) missing.push('预期副作用');
  for (const [label,r] of [['交件',delivery],['读回',readback]]) {
    if (!fields(r?.output) || !observable(r.output)) missing.push(label);
    else if (fields(expected)) {
      for (const k of new Set([...Object.keys(expected),...Object.keys(r.output)])) {
        if (!Object.hasOwn(r.output,k)) missing.push(label+'.'+k);
        else if (!Object.hasOwn(expected,k) || !equal(expected[k],r.output[k])) differences.push(label+'.'+k);
      }
    }
    if (!effects(r?.side_effects)) missing.push(label+'副作用');
    else if (effects(order?.side_effects) && !equal(order.side_effects,r.side_effects)) differences.push(label+'副作用');
  }
  if (typeof order?.semantic !== 'boolean') missing.push('语义要求');
  if (order?.semantic || review !== undefined) {
    if (review?.stage !== 'verify' || review.run_id !== order?.run_id || review.evidence_sha256 !== evidence_sha256) {
      missing.push('绑定原件的 run-verify 结论');
    } else {
      const result = semanticVerdict(review);
      if (result === 'FAIL') differences.push('语义复核');
      if (result === 'UNKNOWN') missing.push('完整语义断言',...(effects(review.missing) ? review.missing : []));
    }
  }
  const verdict = differences.length ? 'FAIL' : missing.length ? 'UNKNOWN' : 'PASS';
  return {verdict,differences,missing,refs:records.map(r=>r?.ref).filter(text),evidence_sha256,formal_release:false};
}

export async function runActivity(input, fetchOriginal) {
  const packet = {};
  for (const key of ['order','delivery','readback','review']) {
    const ref = input?.[key];
    if (key === 'review' && ref === '') continue;
    packet[key] = null;
    if (!text(ref)) continue;
    try {
      const record = structuredClone(await fetchOriginal(key,ref));
      if (validOriginal(record,ref)) packet[key] = record;
    } catch {
      continue;
    }
  }
  return assess(packet,Date.now(),Boolean(packet.readback));
}

function read(file) {
  return JSON.parse(readFileSync(file,'utf8'), (_,v)=>{
    if (typeof v === 'number' && !Number.isFinite(v)) throw new Error('数字超界');
    return v;
  });
}

const entry = process.argv[1] && pathToFileURL(process.argv[1]).href;
if (import.meta.main ?? (entry && (import.meta.url === entry || import.meta.url === import.meta.resolve(entry)))) {
  const [, , command,...args] = process.argv;
  try {
    if (command === 'definition' && args.length === 4) console.log(JSON.stringify(definition(...args)));
    else if (command === 'verify') {
      const file = originalPath(args);
      if (![3,4].includes(args.length)) throw new Error('参数错误');
      const [order,delivery,readback,review] = args.map(read);
      const result = verify({order,delivery,readback,review},Date.now(),file && read(file));
      console.log(JSON.stringify(result));
      if (result.verdict !== 'PASS') process.exitCode=1;
    } else throw new Error('参数错误');
  } catch {
    console.log(JSON.stringify({verdict:'UNKNOWN',missing:['请检查命令、定义参数或原件文件'],formal_release:false}));
    process.exitCode=1;
  }
}
