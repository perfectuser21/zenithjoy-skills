import {originalsMatch} from '../scripts/originals.mjs';
import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {spawnSync} from 'node:child_process';
import {fileURLToPath} from 'node:url';
import {verify, definition, runActivity} from '../scripts/local.mjs';
import {draft, conforms} from '../../activity-authoring/scripts/activity.mjs';

const now = 1700000003000;
const root = fileURLToPath(new URL('../',import.meta.url));
const load = name => JSON.parse(readFileSync(root+'examples/'+name+'.json'));
const packet = () => ({order:load('order'),delivery:load('delivery'),readback:load('readback')});

test('定义可交旧入口，样例输出与契约一致', () => {
  const spec = definition('12345678-1234-1234-1234-123456789abc','a'.repeat(40),'设计者','目录/1');
  assert.equal(draft(spec).activity.key,'verification');
  assert.deepEqual(verify(packet(),now),load('result'));
  assert.ok(conforms(load('result'),spec.outputs));
});

for (const [label,edit,want] of [
  ['缺读回',p=>delete p.readback,'UNKNOWN'],
  ['读回来源是交件副本',p=>p.readback.source=p.order.via=p.delivery.source,'UNKNOWN'],
  ['复用原件',p=>p.readback.ref=p.order.ref,'UNKNOWN'],
  ['执行者自验',p=>p.readback.actor=p.delivery.actor,'UNKNOWN'],
  ['串单',p=>p.delivery.id='O2','FAIL'],
  ['旧运行',p=>p.readback.run_id='R2','FAIL'],
  ['错对象',p=>p.readback.object_id='doc-9','FAIL'],
  ['阶段不符',p=>p.delivery.phase='publish/write','FAIL'],
  ['过期',p=>p.order.max_age_ms=999,'UNKNOWN'],
  ['未来',p=>p.readback.at=now+1,'UNKNOWN'],
  ['提前读回',p=>p.readback.at=p.order.at,'UNKNOWN'],
  ['错交',p=>p.delivery.output.state='draft','FAIL'],
  ['自报与读回都错',p=>p.delivery.output.state=p.readback.output.state='draft','FAIL'],
  ['异常',p=>p.readback.anomaly=true,'FAIL'],
  ['漏报副作用',p=>delete p.delivery.side_effects,'UNKNOWN'],
  ['重复写入',p=>p.readback.side_effects.push('publish:doc-7'),'FAIL'],
  ['超出安全整数范围',p=>p.order.expected=p.delivery.output=p.readback.output={n:2**54},'UNKNOWN'],
  ['空目标',p=>p.order.expected=p.delivery.output=p.readback.output={},'UNKNOWN'],
  ['缺语义判断',p=>p.order.semantic=true,'UNKNOWN']
]) test(label,()=>{
  const p = packet();
  edit(p);
  assert.equal(verify(p,now).verdict,want);
});

test('独立语义结论绑定原件，缺证和改件不能沿用',()=>{
  const p = packet();
  p.order.semantic=true;
  p.review={actor:'reviewer',ref:'review/1',source:'quality',run_id:'R1',
    evidence_sha256:verify(p,now).evidence_sha256,stage:'verify',verdict:'pass',claimed_result:'success',agrees_with_claim:true,
    assertions:[{claim:'发布内容符合要求',result:'pass',basis:'audit/1'}],overreach:'无',missing:[]};
  assert.equal(verify(p,now).verdict,'PASS');
  p.review.assertions[0].result='unknown';
  assert.notEqual(verify(p,now).verdict,'PASS');
  p.review.assertions[0].result='pass';
  p.delivery.ref='receipts/2';
  assert.equal(verify(p,now).verdict,'UNKNOWN');
});

test('真实 CLI 按当前时钟拒绝历史样例，缺文件也不可通过',()=>{
  for(const files of [['order','delivery','readback'],['order','delivery','missing']]){
    const r=spawnSync(process.execPath,['scripts/local.mjs','verify',...files.map(k=>'examples/'+k+'.json')],{cwd:root});
    assert.equal(r.status,1);
    assert.equal(JSON.parse(r.stdout).verdict,'UNKNOWN');
  }
});

function fresh() {
  const p = packet();
  const input = {review:''};
  for (const [k,r] of Object.entries(p)) {
    input[k]=r.ref;
    r.at=Date.now()-(now-r.at);
  }
  return {p,input};
}

test('按输入指针自取原件，拒绝错指针和读回异常',async()=>{
  const {p,input} = fresh();
  assert.equal((await runActivity(input,k=>p[k])).verdict,'PASS');
  assert.equal((await runActivity(input,k=>{
    if(k==='readback') throw new Error('断线');
    return p[k];
  })).verdict,'UNKNOWN');
  input.readback='audit/other';
  assert.equal((await runActivity(input,k=>p[k])).verdict,'UNKNOWN');
});

test('自取原件不能用非 JSON 值冒充一致证据',async()=>{
  const {p,input} = fresh();
  for (const state of [undefined,NaN,Infinity,new Date(),1n]) {
    p.order.expected=p.delivery.output=p.readback.output={state};
    assert.equal((await runActivity(input,k=>p[k])).verdict,'UNKNOWN');
  }
});

test('原件按角色与指针只读查找，拒绝重名、错侧与混入请求字段', () => {
  const {order,readback} = packet();
  const claims = {order:[order],readback:[readback]};
  const originals = structuredClone(claims);
  assert.equal(originalsMatch(originals,claims),true);
  assert.deepEqual(originals,claims);
  assert.equal(originalsMatch({order:[readback],readback:[order]},claims),false);
  assert.equal(originalsMatch({...originals,order:[order,order]},claims),false);
  assert.equal(originalsMatch({...originals,steps:{}},claims),false);
  assert.equal(originalsMatch(originals,{...claims,order:[order,order]}),false);
});
