import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {createHash} from 'node:crypto';

const root = new URL('../../',import.meta.url);
const read = path => readFileSync(new URL(path,root),'utf8');
const catalog = JSON.parse(read('distribution/catalog.json')).profiles.zenithjoy.files;
function released(path) {
  const [file] = catalog.filter(row=>row.path===path);
  const body = read(file.source);
  assert.equal(createHash('sha256').update(body).digest('hex'),file.sha256);
  return body;
}

import {randomUUID} from 'node:crypto';
import {draft,digest} from '../../activity-authoring/scripts/activity.mjs';
import {simulate} from '../../workflow-authoring/scripts/local.mjs';
import {fixture} from '../../workflow-authoring/tests/local.mjs';

const plans={
  '101':'preflight collect_videos cleanup verify_final',
  '102':'preflight dedup qualification verify_stage collection cleanup verify_final',
  '103':'scoring mark_leads verify_final',
  '104':'preflight verify_stage send_dm write_back cleanup verify_final',
  '104-readonly':'preflight cleanup verify_final',
  '105':'review verify_final'
};

for(const [id,plan] of Object.entries(plans)){
  test(id+' 从分发索引组装共享实例，核验缺证、错单、错版和额外发送',async()=>{
    const prefix='services/phone-adb-controller/skills/douyin-leadgen-'+id+'/';
    const body=released(prefix+'SKILL.md');
    const {verification:v,activities,workflow_key}=JSON.parse(released(prefix+'references/activity-methods.json'));
    assert.equal(v?.key,'verification');
    assert.equal(v.skill,'workflow-verification');
    assert.equal(v.entry,'workflow-verification/scripts/local.mjs#runActivity');
    assert.doesNotMatch(body,/等效独立核验|verification\.steps/);
    assert.ok(Array.isArray(v.instances),'缺独立核验实例');
    const business=activities.map(a=>a.activity_ref.split('.').at(-1));
    const sequence=business.flatMap(key=>[key,...v.instances.filter(s=>s.after===key).map(s=>s.key)]);
    assert.equal(sequence.join(' '),plan);
    assert.deepEqual(v.instances.map(i=>i.key),sequence.filter(k=>k.startsWith('verify_')));
    const [file,method]=v.entry.split('#');
    const api=await import(new URL(file,root));
    const spec=api.definition(randomUUID(),'a'.repeat(40),'设计者','隔离目录');
    const shared={id:randomUUID(),version_id:randomUUID(),sha256:digest(draft(spec).activity)};
    const contract={...spec,operation:'reuse',shared};
    const [base]=fixture().plan.steps;
    const input={text:'业务动作仅占位'},files={};
    const steps=sequence.map((key,i)=>{
      const needs=i?[sequence[i-1]]:[];
      const instance=v.instances.find(s=>s.key===key);
      if(!instance)return {...base,needs,contract:{...base.contract,key}};
      assert.equal(instance.activity_key,v.key);
      assert.deepEqual(instance.scope,business.slice(0,business.indexOf(instance.after)+1));
      for(const field of ['criteria','evidence'])assert.ok(instance[field]?.length);
      const ids={id,run_id:id+'/回放',object_id:workflow_key,phase:key,at:Date.now(),side_effects:[]};
      const output={scope:instance.scope,version:body.match(/^  version: (.+)$/m)[1]};
      const original={
        order:{actor:'原单',source:'需求',expected:output,via:'快照',max_age_ms:60000,semantic:false},
        delivery:{actor:'执行者',source:'交件',output},
        readback:{actor:'观察者',source:'快照',output}
      };
      for(const role of spec.inputs.required){
        const ref=key+'_'+role;
        assert.equal(instance.input_mapping[role],'$input.'+ref);
        input[ref]=role==='review'?'':ref;
        if(original[role])files[ref]={...ids,...original[role],ref};
      }
      return {...base,key,contract,needs,activity_key:v.key,input_mapping:instance.input_mapping};
    });
    const tag='verify_final/end';
    const goals={[tag]:{actor:'主管',source:'目标库',ref:'目标',target:{verdict:'PASS'},via:spec.readback}};
    async function play(fault,change){
      const calls=[];
      let end;
      const run=async(key,args)=>{
        calls.push(key);
        const output=business.includes(key)?args:await api[method](args,(_,ref)=>ref===fault?change:files[ref]);
        if(key==='verify_final')end=output;
        return {instance_key:key,ref:'交件/'+key,actor:base.actor,output};
      };
      const result=await simulate({plan:{steps,ends:['verify_final']},order:{id,input,source:'输入库',goals},run,
        observe:()=>({id,tag,ref:'终点',actor:'独立观察',source:spec.readback,value:end})});
      return {calls,...result};
    }
    const happy=await play();
    assert.equal(happy.verdict,'PASS');
    assert.deepEqual(happy.calls,sequence);
    assert.deepEqual(happy.verification_plan,v.instances.map(({key})=>({key,stage:'end'})));
    for(const {key} of v.instances){
      const ref=key+'_readback',r=files[ref];
      for(const edit of [undefined,{id:'其他单'},{output:{...r.output,version:'历史版'}},{side_effects:['额外发送']}]){
        const result=await play(ref,edit&&{...r,...edit});
        assert.equal(result.verdict,'STOP');
        assert.equal(result.results.find(row=>row.key===key).status,edit?'FAIL':'UNKNOWN');
        assert.deepEqual(result.calls,sequence.slice(0,sequence.indexOf(key)+1));
      }
    }
  });
}
