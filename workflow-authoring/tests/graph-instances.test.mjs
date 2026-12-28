import test from 'node:test';
import assert from 'node:assert/strict';
import {randomUUID} from 'node:crypto';
import {definition,runActivity} from '../../workflow-verification/scripts/local.mjs';
import {draft,digest} from '../../activity-authoring/scripts/activity.mjs';
import {simulate} from '../scripts/local.mjs';
import {fixture} from './local.mjs';

const sequence=['preflight','dedup','qualification','verify_stage','collection','cleanup','verify_final'];

function graph() {
  const spec=definition(randomUUID(),'a'.repeat(40),'设计者','隔离目录');
  const shared={id:randomUUID(),version_id:randomUUID(),sha256:digest(draft(spec).activity)};
  const contract={...spec,operation:'reuse',shared};
  const [base]=fixture().plan.steps;
  const calls=[],files={},input={text:'评论'},records={};
  const steps=sequence.map((key,i)=>{
    const needs=i?[sequence[i-1]]:[];
    if(!key.startsWith('verify')) return {...base,needs,contract:{...base.contract,key}};
    const input_mapping={};
    const common={id:'102',run_id:'隔离',object_id:'视频',phase:key,at:Date.now(),side_effects:[]};
    const output=key==='verify_stage'?{clip:'视频',eligible:true}:{clip:'视频',ids:[1,2],released:true};
    const packet={
      order:{source:'任务',actor:'委托人',expected:output,semantic:false,max_age_ms:60000,via:'快照'},
      delivery:{source:'回执',actor:'业务',output},
      readback:{source:'快照',actor:'观察者',output}
    };
    for(const role of Object.keys(spec.inputs.properties)){
      const name=key+'_'+role;
      input_mapping[role]=role==='delivery'?'$activity.'+needs[0]+'.text':'$input.'+name;
      input[name]=role==='review'?'':name;
      if(packet[role])files[name]={...common,...packet[role],ref:name};
    }
    return {...base,key,activity_key:spec.key,contract,needs,input_mapping};
  });
  const tag='verify_final/end';
  const goals={[tag]:{actor:'需求方',source:'目标库',ref:'目标',target:{verdict:'PASS'},via:spec.readback}};
  const run=async(key,args)=>{
    calls.push(key);
    const pointers={qualification:'verify_stage_delivery',cleanup:'verify_final_delivery'};
    const output=key.startsWith('verify')?await runActivity(args,(_,ref)=>files[ref]):{text:pointers[key]??args.text};
    records[key+'/end']={actor:'复核人',source:spec.readback,ref:'复验',id:'102',tag:key+'/end',value:output};
    return {actor:base.actor,ref:'交件/'+key,instance_key:key,output};
  };
  return {plan:{steps,ends:['verify_final']},order:{id:'102',source:'输入库',input,goals},run,
    observe:key=>records[key],files,calls};
}

test('102 隔离图五个业务节点，两处独立调用同一 004',async()=>{
  const x=graph(),result=await simulate(x);
  assert.equal(result.verdict,'PASS');
  assert.deepEqual(x.calls,sequence);
  assert.deepEqual(result.verification_plan,['verify_stage','verify_final'].map(key=>({key,stage:'end'})));
  for(const key of ['verify_stage','verify_final']){
    assert.ok(result.results.find(r=>r.key===key).refs.includes(key+'_readback'));
  }
});

test('004 非 PASS、实例串件或复用读回原件时停止依赖',async()=>{
  for(const status of ['FAIL','UNKNOWN','错实例','重复读回']){
    const x=graph(),run=x.run;
    if(status==='FAIL') x.files.verify_stage_readback.output={phase:'错件'};
    if(status==='UNKNOWN') delete x.files.verify_stage_readback;
    if(status==='错实例') x.run=async(...args)=>({...await run(...args),instance_key:'verify_final'});
    if(status==='重复读回'){
      x.order.input.verify_final_readback='verify_stage_readback';
    }
    const result=await simulate(x);
    assert.equal(result.verdict,'STOP');
    if(status==='重复读回') assert.notEqual(result.results.at(-1).status,'PASS');
    else {
      assert.equal(result.results[3].status,status==='错实例'?'UNKNOWN':status);
      assert.deepEqual(x.calls,sequence.slice(0,4));
    }
  }
});

test('显式实例拒绝未冻结、合同冲突、错定义及无效映射',async()=>{
  for(const patch of [
    s=>s.contract.operation='create',
    s=>s.contract.shared.sha256='0'.repeat(64),
    s=>s.contract.goal='不同目标',
    s=>s.activity_key='other',
    s=>s.input_mapping.order='$input.none',
    s=>s.key='verify_stage'
  ]){
    const x=graph();
    x.plan.steps[6]=structuredClone(x.plan.steps[6]);
    patch(x.plan.steps[6]);
    await assert.rejects(simulate(x));
    assert.deepEqual(x.calls,[]);
  }
});
