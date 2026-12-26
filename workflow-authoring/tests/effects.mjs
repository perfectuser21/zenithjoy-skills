import {draft,digest} from '../../activity-authoring/scripts/activity.mjs';
import {example} from './example.mjs';

export function effectSpec(spec,side_effects) {
  return {...spec,side_effects,semantic:true,authorization_ref:'沙盒范围',
    retry_if:'已确认未执行且授权有效',compensation:'人工核账',idempotency:'按业务单和步骤查重'};
}

export function evidence(spec,id,input,expected,output,actor) {
  const key = spec.key;
  const common = {id,fingerprint:draft(spec).fingerprint,run_id:id+'/'+key,object_id:'记录1',
    phase:key+'/end',at:Date.now(),side_effects:[spec.side_effects],idempotency_key:id+'/'+key};
  const order = {...common,actor:'业务验收者',ref:key+'/单/'+id,source:'需求库',via:spec.readback,
    max_age_ms:60000,semantic:spec.semantic,input,expected};
  const delivery = {...common,actor,ref:key+'/交件/'+id,source:'执行记录',destination:spec.destination,output};
  const readback = {...common,actor:'观察者',ref:key+'/读回/'+id,source:spec.readback,output:expected};
  if (!spec.semantic) return {order,delivery,readback};
  const review = {actor:'独立评审',ref:key+'/审/'+id,source:'审计记录',run_id:order.run_id,
    evidence_sha256:digest({order,delivery,readback}),stage:'verify',verdict:'pass',claimed_result:'success',
    agrees_with_claim:true,assertions:[{claim:'仅操作指定记录',basis:readback.ref,result:'pass'}],overreach:'无',missing:[]};
  return {order,delivery,readback,review};
}

export function effectExample(action,semantic=true) {
  const x = example();
  const spec = {...effectSpec(x.spec,action),semantic};
  const {suite,runs} = x;
  suite.fingerprint = draft(spec).fingerprint;
  for (const c of suite.cases) {
    const {id,input,expected} = c.order;
    const {order,...run} = evidence(spec,id,input,expected,runs[id].delivery.output,'执行者');
    c.order = order;
    runs[id] = c.verdict === 'UNKNOWN' ? {delivery:run.delivery} : run;
    if (c.verdict === 'PASS') x.trial.steps.trim = structuredClone({order,...run});
  }
  x.state.catalog.readbacks = {trim:Object.fromEntries(Object.entries(runs)
    .filter(([,run]) => run.readback).map(([id,run]) => [id,structuredClone(run.readback)]))};
  x.packages.trim.spec = spec;
  return {...x,spec};
}
