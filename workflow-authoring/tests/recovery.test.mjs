import test from 'node:test';
import assert from 'node:assert/strict';
import {assessRecovery} from '../scripts/recovery.mjs';

function input(qualification='pending') {
  const id='f2ca22f0-f0d6-4959-ad34-3e1a74828895', run_id='b60322cd-88ac-4dad-b9b3-4a330aebf01f';
  const object_id='1234567890123456789', binding_key='company-abc';
  const coverage={max_capture_sessions:3,capture_max_seconds:375,max_asr_calls:1,asr_max_request_seconds:300,max_judge_primary_calls:1};
  const entry={run_id,manifest_sha256:'a'.repeat(64),result_sha256:'b'.repeat(64),action_ledger_sha256:null};
  const run={task_id:id,run_id,deadline_ms:10000,input:{binding_key,business:{source_mode:"tenant_record",comment_limit:2,scope:{
    video_ids:[object_id],collection_scope:{kind:'task_sample',target:2},qualification_input:{video_id:object_id,coverage}
  }}}};
  const row={workflow:'douyin_video_processing',state:'failed',settlement:'failed',mismatch:false,action_ledger:null};
  const outputs = {manifest_sha256:entry.manifest_sha256,result_sha256:entry.result_sha256,action_ledger_sha256:null,
    binding_key,qualification,authorization_valid_until_ms:9999,committed:0,verified:0,
    checks:{no_inflight:true,collection_incomplete:true,terminated:true,failed:true,video_returned:true,local_returned:true,central_returned:true,no_pending:true,
      no_successor:true,history_complete:true,authority_valid:true,limits_enforced:true,first_recovery:true,
      ...(qualification==='matched'?{reuse_enforced:true,transcript_valid:true,policy_valid:true}:{asr_not_submitted:true,not_billed:true,fault_cleared:true})},
    used:{max_capture_sessions:2,capture_max_seconds:23,max_asr_calls:0,asr_max_request_seconds:0,max_judge_primary_calls:0},
    limits:{...coverage,capture_max_seconds:250,comment_limit:5}};
  const meta=(at,actor)=>({id,run_id,object_id,phase:'recovery',actor,ref:actor,source:actor,at,side_effects:[]});
  const packet={order:{...meta(1,'order'),via:'ledger',max_age_ms:100,semantic:false,expected:outputs},
    delivery:{...meta(2,'dispatch'),output:outputs},readback:{...meta(3,'ledger'),output:outputs}};
  return {run,entry,row,packet,deliveries:[{activity_key:'dedup',outputs:{Video:[{}]}}],now:5};
}
function assess(x){return assessRecovery({...x,original:structuredClone(x.packet.readback)});}

test('待判定沿用原目标，按原链余量与新上限取小，匹配后严格禁止重复费用',()=>{
  const result=assess(input());
  assert.equal(result.status,'review');
  assert.equal(result.retry_allowed,false);
  assert.equal(result.formal_release,false);
  assert.deepEqual(result.delivered_steps,['dedup']);
  assert.deepEqual(result.remaining,{max_capture_sessions:1,capture_max_seconds:250,max_asr_calls:1,asr_max_request_seconds:300,max_judge_primary_calls:1,comment_limit:2});
  const reuse=input('matched');
  reuse.packet.readback.output.used.max_asr_calls=1;
  assert.deepEqual(assess(reuse).remaining,{max_capture_sessions:0,capture_max_seconds:0,max_asr_calls:0,asr_max_request_seconds:0,max_judge_primary_calls:0,comment_limit:2});
  assert(!JSON.stringify(result).includes('company-abc'));
});

test('未决、过期、错绑、超额及缺少独立原件时不得提供执行额度',()=>{
  assert.equal(assessRecovery(input()).status,'hold');
  for(const change of [x=>x.run.input.business.source_mode='unsupported', (x,v)=>v.authorization_valid_until_ms=x.now,
    x=>x.deliveries.push({activity_key:'qualification',outputs:{Video:[{}]}}),
    x=>x.row.action_ledger={pending:[{}]},x=>x.row.mismatch=true,x=>x.row.settlement=null,
    x=>x.run.deadline_ms=x.now,x=>x.now=104,x=>x.entry.manifest_sha256='0'.repeat(64),
    x=>x.run.task_id='another',x=>x.run.run_id='unmatched',x=>x.run.input.binding_key='elsewhere',
    x=>x.run.input.business.scope.video_ids.push('another'),x=>x.run.input.business.comment_limit=3,
    (x,v)=>v.used.max_capture_sessions=3,(x,v)=>v.used.max_asr_calls=1,(x,v)=>v.used.capture_max_seconds=-1,
    (x,v)=>v.limits.comment_limit=1,(x,v)=>delete v.used.max_judge_primary_calls,
    x=>x.packet.readback.side_effects=['write'],x=>x.packet.delivery.actor='ledger']){
    const x=input();change(x,x.packet.readback.output);
    assert.equal(assess(x).status,'hold',String(change));
    assert.equal(assess(x).remaining,null);
  }
  for(const kind of ['matched','pending'])for(const key of Object.keys(input(kind).packet.readback.output.checks)){
    const x=input(kind);delete x.packet.readback.output.checks[key];
    assert.equal(assess(x).status,'hold',key);
  }
});

test('已写入、采样达标或已完成均不可重做，原件未决仍须提示',()=>{
  for(const change of [x=>x.packet.readback.output.committed=1,x=>x.packet.readback.output.verified=2,
    x=>x.deliveries.push({activity_key:'collection',outputs:{Comment:[{id:'private'}]}}),
    x=>{x.row.settlement='completed';x.row.state='completed';}]){
    const x=input();change(x);
    assert.equal(assess(x).status,'no_repeat');
    assert.equal(assess(x).remaining,null);
  }
});

function scoring(category='workflow') {
  const x=input();
  const id='cc9c9060-4139-4ddc-b343-56fe959b50c5';
  x.run.input.business={scope:{input_mode:'committed_partial_ids',comment_ids:[id],
    source_tasks:{[id]:'e534aa2a-e850-4209-b3aa-b079c90aed79'},sources:{[id]:'f002d6d1-b831-47ac-ad52-35cc537e1502'}}};
  x.row={workflow:'douyin_comment_scoring',state:'needs_review',settlement:'blocked',mismatch:false,
    issues:[{activity_id:'scoring',category,lesson:'私有说明'}]};
  x.deliveries=[];
  return x;
}

test('103 单条评分仅给补核方向，保留未决和时限，不返身份、原文或额度',()=>{
  for (const [category,reason] of [['workflow','model_binding'],['data','profile_evidence']]) {
    const x=scoring(category);
    x.now=x.run.deadline_ms;
    x.row.action_ledger={pending:[{}]};
    assert.deepEqual(assess(x),{status:'hold',reasons:['pending_action','deadline',reason],
      remaining:null,delivered_steps:[],retry_allowed:false,formal_release:false});
  }
  const both=scoring();
  both.row.issues.push(...scoring('data').row.issues,...scoring().row.issues);
  assert.deepEqual(assess(both).reasons,['model_binding','profile_evidence']);
});

test('103 错绑、交件、结算分歧或其他活动不推定评分原因',()=>{
  for (const change of [
    s=>s.input_mode='company_queue',s=>s.comment_ids.push(s.comment_ids[0]),s=>s.comment_ids=[],
    s=>s.comment_ids='bad',s=>s.comment_ids=['bad'],s=>delete s.source_tasks,s=>s.sources=null,
    s=>s.source_tasks={other:Object.values(s.source_tasks)[0]},s=>s.sources.extra='bad',
    s=>s.sources[s.comment_ids[0]]='not-a-run',s=>s.source_tasks[s.comment_ids[0]]='not-a-task'
  ]) {
    const x=scoring();change(x.run.input.business.scope);
    assert.deepEqual(assess(x).reasons,['scope']);
  }
  for (const [reason,change] of [
    ['settlement',x=>x.row.settlement=null],['settlement',x=>x.row.mismatch=true],
    ['settlement',x=>x.row.state='failed'],['settlement',x=>x.row.settlement='completed'],
    ['check_delivered_steps',x=>x.deliveries=[{activity_key:'scoring',outputs:{}}]],
    ['evidence',x=>x.row.issues[0].activity_id='mark_leads'],['evidence',x=>x.row.issues[0].recovered=true],
    ['evidence',x=>x.row.issues[0].category='platform'],['evidence',x=>x.row.issues=[]]
  ]) {
    const x=scoring();change(x);
    assert.deepEqual(assess(x).reasons,[reason]);
  }
});
