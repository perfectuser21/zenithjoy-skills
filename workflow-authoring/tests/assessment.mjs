import {createHash} from 'node:crypto';
import {readFileSync} from 'node:fs';
import {digest} from '../../activity-authoring/scripts/definition.mjs';
import {verify,verificationVersion} from '../../workflow-verification/scripts/local.mjs';

const sha256 = createHash('sha256').update(readFileSync(new URL('../../workflow-verification/scripts/local.mjs',import.meta.url))).digest('hex');
const input={duration_ms:12000,silence_ms:[3000,4500]};
const incident_expected={recorded_ms:12000};
const binding = {key:'verification',activity_id:'cccccccc-1111-2222-3333-444444444444',
  version_id:'dddddddd-1111-2222-3333-444444444444',skill_id:'eeeeeeee-1111-2222-3333-444444444444',
  version:verificationVersion,revision:'f'.repeat(40),entry:'workflow-verification/scripts/local.mjs#runActivity',
  contract_sha256:'c'.repeat(64),sha256};

function trace(ids,workflow_id,pin,at,max_age_ms) {
  const steps = [{key:'保存',action:'write',end:true,at:at+1},{key:'查看',action:'read',end:true,at:at+1}];
  const fingerprint = digest({steps:steps.map(({at,...step})=>step),binding});
  function call({key,action},stage,time) {
    const output = {workflow_id,pin,key,stage,action,fingerprint,value:{对象:'隔离样例'}};
    const record = actor=>({...ids,actor,source:actor,ref:[ids.run_id,key,stage,actor].join('/'),at:time,side_effects:[]});
    const packet = {order:{...record('出单人'),via:'取证人',max_age_ms,semantic:false,expected:output},
      delivery:{...record('执行人'),output},readback:{...record('取证人'),output}};
    return {key,stage,at:time,binding:{...binding},packet,result:verify(packet,time,structuredClone(packet.readback))};
  }
  return {steps,binding:{...binding},calls:[call(steps[0],'before',at),call(steps[0],'end',at+1),call(steps[1],'end',at+1)]};
}

export function sample(kind,pin,at,fields={}) {
  const plan = {id:'研发单',batch:'隔离批次',kind,target:kind==='Workflow'?'102':'102.collection',scope:'只读评论',contract:'合同/1',
    input_sha256:digest(input),workflows:['102'],purpose:'behavior',owner:'维护人',environment:'isolated',max_age_ms:600000,...fields};
  const packets = [null,...plan.workflows].map(workflow_id=>{
    const key = pin.version+'/'+(workflow_id ?? 'object');
    const ids = {id:plan.id,object_id:plan.target,phase:pin.version,run_id:key};
    const output = {plan,pin,workflow_id,grade_ref:key+'/grade',results:{normal:true,wrong:true,missing:true,unseen:true}};
    if (workflow_id!==null) output.verification_trace = trace(ids,workflow_id,pin,at,plan.max_age_ms);
    const record = (actor,offset)=>({...ids,actor,source:actor,ref:key+'/'+actor,at:at+offset,side_effects:[]});
    return {order:{...record('主管',0),via:'核验者',max_age_ms:plan.max_age_ms,semantic:false,expected:output},
      delivery:{...record('评审',1),output},readback:{...record('核验者',2),output}};
  });
  return {plan,pin,packets};
}

export function verifierExport(assessment) {
  const packets = [...(assessment.packets ?? []),...(assessment.baseline?.packets ?? [])];
  const grades = packets.map(({delivery:{run_id,actor,output:{grade_ref,results}}})=>
    ({run_id,actor,grade_ref,results}));
  return {...challengeEvidence(assessment),requirements:requirements(assessment),assessment:structuredClone(assessment),grades:structuredClone(grades)};
}

export function requirements(data) {
  const {plan,pin,inventory} = data;
  const steps = [{key:'保存',action:'write',end:true},{key:'查看',action:'read',end:true}];
  const workflows = plan.workflows.map(id=>{
    const row = inventory?.costs?.find(c=>c.workflow_id===id);
    const actions = row?.opportunities?.map(({key,fixed_actions})=>({key,fixed_actions:fixed_actions??[]}));
    return {id,steps,binding,...(actions && {actions})};
  });
  return structuredClone({plan_sha256:digest(plan),entry:pin.entry,workflows,
    ...(plan.feedback?.source==='incident' && {incident_expected})});
}

export const anchor = data=>digest(requirements(data));

export function trusted(verification) {
  if (!verification?.plan) return {verification};
  const usage = data=>data?.inventory?.costs?.map(({workflow_id,orders})=>({workflow_id,
    orders:orders.map(({ref,children,retries,charges})=>({ref,children,retries,charges}))}));
  return structuredClone({...challengeEvidence(verification),verification,requirements:requirements(verification),
    usage:usage(verification),previous_usage:usage(verification.baseline)});
}

// 只供隔离用例构造独立核验者的导出格式。
function challengeEvidence(data) {
  if (!data.baseline || !data.change || !data.pin || !data.plan) return {};
  const {plan,pin,change,baseline}=data;
  function packet(label,version,at,expected,observation=expected.observation) {
    const run_id=label+'/'+version.revision;
    const record=actor=>({id:plan.id,object_id:plan.target,phase:version.version,run_id,actor,source:actor,
      at,ref:run_id+'/'+actor,side_effects:[]});
    const output={...expected,pin:version,observation};
    return {
      order:{...record('出题人'),expected:{...expected,pin:version},semantic:false,max_age_ms:plan.max_age_ms,via:'观察者'},
      delivery:{...record('复跑人'),output},readback:{...record('观察者'),output}
    };
  }
  const challenge=packet('新例',pin,change.at+1,
    {input:{age:86400000+parseInt(digest(pin).slice(0,6),16),limit:60000},observation:{accepted:false}});
  const proof={challenge,challenge_original:challenge.readback};
  if (plan.feedback?.source==='incident' && baseline.receipt) {
    const expected={feedback:plan.feedback,input,observation:incident_expected};
    const before=packet('回放',baseline.pin,baseline.receipt.at,expected,{recorded_ms:3000});
    const after=packet('回放',pin,change.at+1,expected);
    proof.replay={before,before_original:before.readback,after,after_original:after.readback};
  }
  return JSON.parse(JSON.stringify(proof));
}
