import test from 'node:test';
import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {spawnSync} from 'node:child_process';
import {mkdtempSync,writeFileSync,rmSync} from 'node:fs';
import {tmpdir} from 'node:os';
import {join} from 'node:path';
import {anchor,trusted} from './assessment.mjs';
import {release} from './release.mjs';

function fixture(t) {
  const home=mkdtempSync(join(tmpdir(),'delivery-'));
  t.after(()=>rmSync(home,{recursive:true,force:true}));
  const assessment=release();
  const {plan,pin}=assessment;
  const {id,target,max_age_ms}=plan;
  const endpoint=plan.release['101'].endpoint;
  const from='0.9.0', to=pin.version;
  const observed={target,endpoint,version:to,ref:'snapshot'};
  const data={from,to,endpoint,observed,assessment};
  const request={scene:'20',target,direction:'publish',data};
  const expected={target,endpoint,from,pin,direction:'publish'};
  const stamp=Date.now();
  const record=(actor,ref)=>({actor,source:actor,ref,id,phase:'publish/end',object_id:target,run_id:'本次发布',
    at:stamp,side_effects:['安装目标版本']});
  const packet={
    order:{...record('签发方','授权原单'),expected,via:'独立观察',semantic:false,max_age_ms},
    delivery:{...record('发布者','交件'),output:expected},
    readback:{...record('独立观察','snapshot'),output:expected}
  };
  const store=(key,value)=>{
    const json=JSON.stringify(value);
    writeFileSync(join(home,key),json);
    return createHash('sha256').update(json).digest('hex');
  };
  const env={CECELIA_REQUIREMENTS_SHA256:anchor(assessment),CECELIA_VERIFIER_SHA256:store('source',trusted(assessment))};
  return (edit,receipt=true,badHash=false)=>{
    const proof=structuredClone(packet), input=structuredClone(request);
    edit?.(proof,input);
    store('request',input);
    const args=[join(import.meta.dirname,'../scripts/factory.mjs'),'run','request','--original','source'];
    if(receipt)args.push('--delivery','proof');
    const sha=store('proof',proof);
    const child=spawnSync(process.execPath,args,{cwd:home,encoding:'utf8',
      env:{...env,CECELIA_DELIVERY_SHA256:badHash?'0'.repeat(64):sha}});
    return {...JSON.parse(child.stdout),code:child.status};
  };
}

test('交付按原单复验真实 004，缺证不结单，重读不重发',t=>{
  const run=fixture(t);
  const waiting=run(null,false);
  assert.equal(waiting.status,'pending_verification');
  assert.equal(waiting.owner_action,'verify_delivery');
  const complete=run();
  assert.equal(complete.status,'delivery_verified');
  assert.equal(complete.code,0);
  assert.equal(complete.owner_action,'record_and_close');
  assert.equal(complete.verification.verdict,'PASS');
  assert.equal(complete.applied,false);
  assert.deepEqual(run(),complete);
  for (const edit of [
    p=>delete p.readback,
    p=>p.readback.actor=p.delivery.actor,
    p=>p.readback.ref='别次快照',
    p=>p.readback.side_effects.push('意外写入'),
    p=>p.readback.output.pin.version='另一个版本',
    p=>{for(const r of Object.values(p))r.id='别单'},
    p=>{for(const r of Object.values(p))r.at=Date.now()-3600000},
    (_,r)=>r.data.observed.endpoint='别处',
    (_,r)=>delete r.data.assessment,
    (_,r)=>r.data.assessment.plan.purpose='behavior',
  ]) {
    const result=run(edit);
    assert.notEqual(result.owner_action,'record_and_close');
    assert.notEqual(result.code,0);
  }
  assert.notEqual(run(null,true,true).code,0);
});
