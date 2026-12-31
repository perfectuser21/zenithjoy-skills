import {isDeepStrictEqual as equal} from 'node:util';
import {digest,object,requireValue as check,text,uuid} from '../../activity-authoring/scripts/definition.mjs';
import {verify,verificationVersion} from './local.mjs';
import {createHash} from 'node:crypto';
import {readFileSync} from 'node:fs';

const loaded = createHash('sha256').update(readFileSync(new URL('./local.mjs',import.meta.url))).digest('hex');

export function checkpoints(steps, graph=false) {
  check(Array.isArray(steps) && (graph ? steps.some(s=>s?.end===true) : steps.at(-1)?.end===true),'缺整单终点');
  const keys = new Set(), points = [];
  for (const {key,action,end} of steps) {
    check(text(key) && !keys.has(key) && ['read','write','cost','send'].includes(action)
      && typeof end==='boolean','步骤重复或动作、终点未冻结');
    keys.add(key);
    if (action!=='read') points.push({key,stage:'before'});
    if (end) points.push({key,stage:'end'});
  }
  return points;
}

export function bound(binding) {
  return binding?.key==='verification' && [binding.activity_id,binding.version_id,binding.skill_id].every(uuid)
    && binding.version===verificationVersion && binding.entry==='workflow-verification/scripts/local.mjs#runActivity'
    && binding.sha256===loaded && text(binding.contract_sha256) && /^[a-f0-9]{64}$/.test(binding.contract_sha256)
    && text(binding.revision) && /^[a-f0-9]{40}$/.test(binding.revision);
}

export function traceRefs(host,original,now,requiredPlan) {
  const {order,delivery,readback:{output}} = host;
  const {workflow_id,pin,plan,verification_trace:trace} = output;
  if (!object(trace) || !bound(trace.binding) || !Array.isArray(trace.calls)) return;
  const {steps,binding,calls} = trace;
  if (!Array.isArray(steps) || !equal(requiredPlan?.binding,binding) ||
      !equal(requiredPlan.steps,steps.map(({key,action,end})=>({key,action,end})))) return;
  let points;
  try { points = checkpoints(steps); } catch { return; }
  if (calls.length!==points.length) return;
  const fingerprint = digest({steps:steps.map(({key,action,end})=>({key,action,end})),binding});
  const required = new Set(points.map(({key,stage})=>stage+'/'+key));
  const refs = [];
  const timeline = new Map();
  let cursor = order.at;
  for (const {key,action,at} of steps) {
    if (!Number.isSafeInteger(at) || at<cursor || at>delivery.at) return;
    timeline.set(key,{action,at});
    cursor = at;
  }
  for (const [index,call] of calls.entries()) {
    if (!object(call)) return;
    const {key,stage} = call;
    if (!text(key) || !['before','end'].includes(stage) || !required.delete(stage+'/'+key)) return;
    const {action,at} = timeline.get(key);
    const source = original?.calls?.[index];
    if (!equal(call.binding,binding)
      || !Number.isSafeInteger(call.at) || call.at>delivery.at || call.at<order.at
      || (stage==='before' && call.at>=at)) return;
    const packet = call.packet;
    if (!object(packet?.order) || !object(packet.delivery) || !object(packet.readback)) return;
    const expected = packet.order.expected;
    if (!['id','run_id','object_id','phase','max_age_ms'].every(k=>packet.order[k]===order[k])
      || packet.order.at<order.at || packet.readback.at>call.at
      || (stage==='end' && packet.delivery.at<at)
      || [packet.delivery.actor,packet.readback.actor,packet.review?.actor].includes(plan.owner)
      || (stage==='before' && packet.order.side_effects?.length!==0)
      || !object(expected?.value) || !Object.keys(expected.value).length
      || !equal(expected,{workflow_id,pin,key,stage,action,fingerprint,value:expected.value})) return;
    const result = verify(packet,now,source?.packet?.readback);
    if (result.verdict!=='PASS' || !equal(call.result,result)) return;
    refs.push(...result.refs);
  }
  return refs;
}
