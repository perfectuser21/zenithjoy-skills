import {test} from 'node:test';
import assert from 'node:assert/strict';
import {spawnSync} from 'node:child_process';
import {createHash} from 'node:crypto';
import {mkdtempSync,writeFileSync,rmSync} from 'node:fs';
import {tmpdir} from 'node:os';
import {join} from 'node:path';
import {fileURLToPath} from 'node:url';
import {release} from './release.mjs';
import {anchor,trusted} from './assessment.mjs';
import {digest} from '../../activity-authoring/scripts/definition.mjs';
import {verify} from '../../workflow-verification/scripts/local.mjs';

function assess(t,edit,legacy=false) {
  const dir = mkdtempSync(join(tmpdir(),'frozen-'));
  t.after(()=>rmSync(dir,{recursive:true,force:true}));
  const data = release('101',Date.now()-30000,'isolated/runner','Workflow');
  const cost=data.inventory.costs[0],log=data.inventory.execution[0];
  const pin=anchor(data),source=trusted(data);
  edit(data.packets[1].readback.output.verification_trace,cost,log,data,source);
  source.verification=data;
  const bytes=JSON.stringify(legacy?{verification:data}:source);
  writeFileSync(join(dir,'original'),bytes);
  writeFileSync(join(dir,'data'),JSON.stringify(data));
  const child=spawnSync(process.execPath,[fileURLToPath(new URL('../scripts/cycle.mjs',import.meta.url)),'002','data','--original','original'],
    {cwd:dir,encoding:'utf8',env:{CECELIA_REQUIREMENTS_SHA256:pin,CECELIA_VERIFIER_SHA256:createHash('sha256').update(bytes).digest('hex')}});
  const result=JSON.parse(child.stdout);
  assert.equal(result.formal_release,false);
  return result;
}

test('原单冻结与独立账单不得随评估包一起缩减',t=>{
  assert.equal(assess(t,()=>{}).status,'evaluated');
  assert.equal(assess(t,()=>{},true).status,'invalid');
  for (const edit of [
    (trace,c,l,d,s)=>s.requirements.entry='other',
    (trace,c,l,d)=>d.plan.scope='改目标',
    (trace,c,l,d)=>d.pin.entry='other',
    (trace,c,l)=>{c.opportunities[0].fixed_actions.length=l.activities[0].fixed_actions.length=1;
      for (const o of l.orders) if (o.steps[0].call.actions) o.steps[0].call.actions.length=1;},
    (trace,c,l)=>{for(const o of c.orders){o.children=[];o.charges=o.charges.filter(ch=>ch.agent==='main');}
      l.usage=c.orders.map(({ref,task_id,charges})=>({ref,task_id,charges}));}
  ]) assert.equal(assess(t,edit).status,'invalid',String(edit));
});

test('004 即使按删改后的步骤重新生成一致回执也不能通过',t=>{
  for(const edit of [
    trace=>{trace.steps.shift();trace.calls.splice(0,2);},
    trace=>{trace.binding.version='0.0.1';trace.binding.sha256='0'.repeat(64);}
  ]) {
    const result=assess(t,trace=>{
      edit(trace);
      const fingerprint=digest({steps:trace.steps.map(({key,action,end})=>({key,action,end})),binding:trace.binding});
      for (const call of trace.calls) {
        call.binding=trace.binding;
        call.packet.order.expected.fingerprint=fingerprint;
        call.result=verify(call.packet,call.at,structuredClone(call.packet.readback));
        assert.equal(call.result.verdict,'PASS');
      }
    });
    assert.deepEqual(result.findings,[{workflow_id:'101',key:'verification_trace'}]);
  }
});

test('001 从声明冻结计划，不能把执行时刻或评估结果当作原始步骤',t=>{
  const dir=mkdtempSync(join(tmpdir(),'freeze-'));
  t.after(()=>rmSync(dir,{recursive:true,force:true}));
  const a=release(),{requirements}=trusted(a);
  const input={plan:a.plan,entry:a.pin.entry,workflows:requirements.workflows};
  const file=join(dir,'plan');
  const freeze=()=>{
    writeFileSync(file,JSON.stringify(input));
    return spawnSync(process.execPath,[fileURLToPath(new URL('../scripts/factory.mjs',import.meta.url)),'freeze',file],{encoding:'utf8'});
  };
  assert.deepEqual(JSON.parse(freeze().stdout),{requirements,requirements_sha256:anchor(a)});
  input.workflows[0].steps[0].at=Date.now();
  assert.equal(freeze().status,1);
});
