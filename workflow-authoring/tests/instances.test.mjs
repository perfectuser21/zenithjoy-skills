import test from 'node:test';
import assert from 'node:assert/strict';
import {randomUUID} from 'node:crypto';
import {definition,runActivity} from '../../workflow-verification/scripts/local.mjs';
import {draft,digest} from '../../activity-authoring/scripts/activity.mjs';
import {compose,replay} from '../scripts/compose.mjs';
import {example,sampleOriginals} from './example.mjs';

const phases=['verify_stage','verify_final'];

async function prepare() {
  const skill=randomUUID();
  const {state,plan}=example(skill);
  const spec=definition(skill,'a'.repeat(40),'设计者','隔离目录');
  const contract=draft(spec).activity;
  const id=randomUUID(),version_id=randomUUID(),sha256=digest(contract);
  state.catalog.activities=[{id,contract,status:'active',contract_sha256:sha256}];
  state.catalog.activity_versions=[{id:version_id,activity_id:id,contract_sha256:sha256,payload:{activity_id:id,contract}}];
  state.outputs.reuse.candidates.push({kind:'activity',id,decision:'reuse'});
  Object.assign(spec,{operation:'reuse',shared:{id,version_id,sha256}});
  const properties={},input={},steps={};
  const {fingerprint}=draft(spec);
  const actor='独立验收',trialId='trial';
  plan.steps=[];
  for(const key of phases) {
    const value=key===phases[0]?{clip:'片一',eligible:true}:{ids:[1,2],released:true};
    const refs={},input_mapping={};
    for(const [role,type] of Object.entries(spec.inputs.properties)){
      const name=key+'_'+role;
      properties[name]=type;
      refs[role]=input[name]=role==='review'?'':key+'/'+role;
      input_mapping[role]='$input.'+name;
    }
    plan.steps.push({key,activity_key:spec.key,goal:spec.goal,input_mapping});
    const ids={id:trialId,run_id:'隔离',object_id:'片一',phase:key,at:Date.now(),side_effects:[]};
    const files={
      order:{...ids,ref:refs.order,source:'任务',actor:'委托人',expected:value,semantic:false,max_age_ms:60000,via:'快照'},
      delivery:{...ids,ref:refs.delivery,source:'回执',actor:'业务',output:value},
      readback:{...ids,ref:refs.readback,source:'快照',actor:'观察者',output:value}
    };
    const output=await runActivity(refs,(role,ref)=>files[role]?.ref===ref?files[role]:undefined);
    assert.equal(output.verdict,'PASS');
    const base={id:trialId,fingerprint,instance_key:key};
    steps[key]={
      order:{...base,ref:key+'/需求',actor,input:refs,expected:output},
      delivery:{...base,ref:key+'/交付',actor:'核验者',destination:spec.destination,output},
      readback:{...base,ref:key+'/复核',actor:'复核者',source:spec.readback,output}
    };
  }
  const suite={actor,ref:'基准',goal:spec.goal,fingerprint,cases:[]},runs={};
  for(const verdict of ['PASS','FAIL','UNKNOWN']){
    const {order,delivery,readback}=structuredClone(steps.verify_stage);
    order.id=delivery.id=readback.id=verdict;
    suite.cases.push({order,verdict});
    if(verdict==='FAIL')delivery.output={...delivery.output,verdict:'FAIL'};
    runs[verdict]=verdict==='UNKNOWN'?{delivery}:{delivery,readback};
  }
  const packages={verification:{spec,suite,runs}};
  Object.assign(plan.workflow,{input_schema:{type:'object',properties,required:Object.keys(properties),additionalProperties:false},output_schema:spec.outputs});
  plan.output_mapping=Object.fromEntries(Object.keys(spec.outputs.properties).map(k=>[k,'$activity.verify_final.'+k]));
  const build=()=>compose(state,plan,packages);
  const result=build();
  assert.ok(result.definition,'两个实例应解析到同一个包');
  const base={id:trialId,source:'总回执',fingerprint:digest(result.definition)};
  const expected=steps.verify_final.delivery.output;
  const trial={order:{...base,ref:'总原单',actor,input,expected},steps,readback:{...base,ref:'总读回',actor:'独立观察',output:expected}};
  return {result,id,plan,packages,state,build,trial,run:()=>replay(state,plan,packages,trial,sampleOriginals(trial))};
}

test('001 同一 004 定义两次引用，参数、回执及终点独立',async()=>{
  const {result,id,run,trial}=await prepare();
  assert.deepEqual(result.definition.activities.map(a=>[a.key,a.activity_key,a.reuse_activity_id]),phases.map(k=>[k,'verification',id]));
  assert.deepEqual(result.verification_plan,phases.map(key=>({key,stage:'end'})));
  assert.equal(run().verdict,'PASS');
  trial.steps.verify_final.order.input=trial.steps.verify_stage.order.input;
  assert.throws(run,/上游/);
});
test('001 拒绝重复实例、非共享包、缺失输入、错版和重复原件',async()=>{
  for(const edit of [
    x=>x.plan.steps[1].key=phases[0],
    x=>x.packages.verification.spec.source.ref='other',
    x=>x.packages.verification.spec.operation='create',
    x=>x.plan.steps[1].input_mapping.order='$input.none',
    x=>x.state.catalog.activity_versions[0].contract_sha256='0'.repeat(64)
  ]){
    const x=await prepare();edit(x);assert.throws(x.build);
  }
  const x=await prepare();
  x.trial.steps.verify_final.readback.ref=x.trial.steps.verify_stage.readback.ref;
  assert.throws(x.run,/重复/);
});
test('001 阶段核验缺原件不能放行，补回后沿原单复查',async()=>{
  const x=await prepare();
  const step=x.trial.steps.verify_stage,original=step.readback;
  delete step.readback;
  assert.equal(x.run().verdict,'UNKNOWN');
  step.readback=original;
  assert.equal(x.run().verdict,'PASS');
});
test('001 独立实例不得换证，失败或证据不足不推进',async()=>{
  const x=await prepare();
  x.trial.steps.verify_final.readback.instance_key='verify_stage';
  assert.throws(x.run,/实例/);
  for(const verdict of ['FAIL','UNKNOWN']){
    const y=await prepare();
    const s=y.trial.steps.verify_stage;
    s.delivery.output.verdict=verdict;
    const result=y.run();
    assert.equal(result.verdict,verdict);
    assert.equal(result.step,'verify_stage');
  }
});
test('001 输入完全相同时，前一实例的独立读回不能冒充本次证据',async()=>{
  const x=await prepare();
  const {verify_stage:a,verify_final:b}=x.trial.steps;
  for(const role of Object.keys(a.order.input)){
    x.trial.order.input['verify_final_'+role]=a.order.input[role];
  }
  b.order.input=a.order.input;
  x.trial.order.expected=x.trial.readback.output=b.order.expected=b.delivery.output=b.readback.output=a.delivery.output;
  assert.throws(x.run,/重复|复用/);
});
