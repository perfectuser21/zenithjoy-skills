import test from 'node:test';
import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {spawnSync} from 'node:child_process';
import {mkdtempSync,rmSync,writeFileSync} from 'node:fs';
import {tmpdir} from 'node:os';
import {join} from 'node:path';
import {digest} from '../../activity-authoring/scripts/definition.mjs';
import {verify} from '../../workflow-verification/scripts/local.mjs';
import {anchor,trusted} from './assessment.mjs';
import {release} from './release.mjs';

function publish(t,edit) {
  const cwd=mkdtempSync(join(tmpdir(),'terminal-'));
  t.after(()=>rmSync(cwd,{recursive:true,force:true}));
  const assessment=release();
  const {plan,pin,packets,inventory}=assessment;
  const {installation,verification_trace}=packets[1].readback.output;
  const [normal,,exception]=inventory.execution[0].orders;
  const close=installation.closeout;
  const run_id=edit({normal,exception,close,inventory,trace:verification_trace}) ?? 'publish';
  close.readback.receipt_sha256=digest(close.receipt);
  const {target,id,max_age_ms}=plan;
  const endpoint=installation.endpoint, direction='publish', from='0.9.0';
  const output={target,endpoint,from,pin,direction};
  const observed={target,endpoint,version:pin.version,ref:'snapshot'};
  const at=Date.now();
  const record=actor=>({actor,ref:actor,source:actor,id,run_id,phase:'publish/end',object_id:target,
    at,side_effects:['安装目标版本']});
  const proof={order:{...record('owner'),expected:output,semantic:false,max_age_ms,via:'snapshot'},
    delivery:{...record('installer'),output},readback:{...record('snapshot'),output}};
  function save(name,value) {
    const bytes=JSON.stringify(value);
    writeFileSync(join(cwd,name),bytes);
    return createHash('sha256').update(bytes).digest('hex');
  }
  save('request',{scene:'20',target,direction,data:{from,to:pin.version,endpoint,assessment,observed}});
  const env={CECELIA_REQUIREMENTS_SHA256:anchor(assessment),CECELIA_VERIFIER_SHA256:save('source',trusted(assessment)),
    CECELIA_DELIVERY_SHA256:save('proof',proof),TMPDIR:cwd};
  const child=spawnSync(process.execPath,[join(import.meta.dirname,'../scripts/factory.mjs'),'run','request',
    '--original','source','--delivery','proof'],{cwd,encoding:'utf8',env});
  return {...JSON.parse(child.stdout),code:child.status};
}

function result(output) {
  return ({close})=>{
    close.receipt.output=output;
    delete close.receipt.reason;
  };
}

for (const [name,edit] of [
  ['脚本动作冒用收尾回执',({normal,close})=>{normal.steps[0].call.actions[1].ref=close.receipt.ref}],
  ['恢复复核冒用收尾读回',({exception,close})=>{exception.steps[0].recovery.check=close.readback.ref}],
  ['收尾冒用计费流水',({inventory,close})=>{close.receipt.ref=inventory.costs[0].orders[0].charges[0].ref}],
  ['交件早于动作但读回晚于动作',({trace})=>{
    const call=trace.calls.find(c=>c.stage==='end');
    call.packet.order.at=call.packet.delivery.at=trace.steps[0].at-1;
    call.result=verify(call.packet,Date.now(),structuredClone(call.packet.readback));
    assert.equal(call.result.verdict,'PASS');
  }],
  ['实际目标未达',result({goal_met:false})],
  ['提前收尾仍待核',result({status:'needs_review',deliveries:[]})],
  ['运行明确失败',result({status:'failed',deliveries:[]})],
  ['发布冒用复跑任务号',({normal})=>normal.task_id],
  ['发布冒用异常恢复任务号',({exception})=>exception.task_id],
  ['发布冒用复跑调用回执',({normal})=>normal.steps[0].call.ref]
]) test('不得结单 · '+name,t=>{
  const receipt=publish(t,edit);
  assert.notEqual(receipt.owner_action,'record_and_close');
  assert.equal(receipt.code,1);
});

test('允许有依据的空结果、业务拒绝明细和预期安全拒绝',t=>{
  for(const edit of [()=>{},result([{status:'failed',goal_met:false}]),result({status:'rejected',accepted:false})]){
    const receipt=publish(t,edit);
    assert.equal(receipt.code,0);
    assert.equal(receipt.owner_action,'record_and_close');
    assert.equal(receipt.verification.verdict,'PASS');
  }
});
