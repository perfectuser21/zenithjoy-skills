import {originalsMatch} from '../scripts/originals.mjs';
import test from 'node:test';
import assert from 'node:assert/strict';
import {tmpdir} from 'node:os';
import {join} from 'node:path';
import {mkdtempSync,rmSync,writeFileSync,linkSync,readFileSync} from 'node:fs';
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
  const version = readFileSync(root+'SKILL.md','utf8').match(/^  version: "(.+)"$/m)[1];
  assert.equal(spec.implementation.version,version);
  assert.equal(draft(spec).activity.key,'verification');
  assert.deepEqual(verify(packet(),now,load("readback")),load('result'));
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
  assert.equal(verify(p,now,load("readback")).verdict,want);
});

test('独立语义结论绑定原件，缺证和改件不能沿用',()=>{
  const p = packet();
  p.order.semantic=true;
  p.review={actor:'reviewer',ref:'review/1',source:'quality',run_id:'R1',
    evidence_sha256:verify(p,now,load("readback")).evidence_sha256,stage:'verify',verdict:'pass',claimed_result:'success',agrees_with_claim:true,
    assertions:[{claim:'发布内容符合要求',result:'pass',basis:'audit/1'}],overreach:'无',missing:[]};
  assert.equal(verify(p,now,load("readback")).verdict,'PASS');
  p.review.assertions[0].result='unknown';
  assert.notEqual(verify(p,now,load("readback")).verdict,'PASS');
  p.review.assertions[0].result='pass';
  p.delivery.ref='receipts/2';
  assert.equal(verify(p,now,load("readback")).verdict,'UNKNOWN');
});

test('二值复核仅因缺证失败时待补证，差异、越权和矛盾优先',()=>{
  const p = packet();
  p.order.semantic = true;
  const assess = () => verify(p,now,load('readback'));
  const review = {actor:'reviewer',ref:'review/1',source:'quality',run_id:'R1',
    evidence_sha256:assess().evidence_sha256,stage:'verify',verdict:'fail',claimed_result:'success',agrees_with_claim:false,
    assertions:[{claim:'格式正确',result:'pass',basis:'audit/1'},
      {claim:'内容准确',result:'unknown',basis:'缺原文'}],overreach:'无',missing:['原文']};
  p.review = review;
  const pending = assess();
  assert.equal(pending.verdict,'UNKNOWN');
  assert.deepEqual(pending.differences,[]);
  assert.ok(pending.missing.length);
  for (const edit of [
    r=>r.assertions[0].result='fail', r=>r.overreach='重复写入',
    r=>r.agrees_with_claim=true, r=>r.verdict='pass',
    r=>r.assertions[1].result='pass', r=>r.missing=['验收标准冲突'],
    r=>r.assertions[1].conflict=true
  ]) {
    p.review = structuredClone(review);
    edit(p.review);
    assert.equal(assess().verdict,'FAIL',String(edit));
  }
  p.review = review;
  p.delivery.output.state='draft';
  review.evidence_sha256=assess().evidence_sha256;
  assert.equal(assess().verdict,'FAIL');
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

test('002 独立原件绑定读回全文，旧命令、换署名、同文件、篡改均不通过，恢复可验', t=>{
  const dir = mkdtempSync(join(tmpdir(),'readback-'));
  t.after(()=>rmSync(dir,{recursive:true}));
  const {p} = fresh();
  const original = structuredClone(p.readback);
  const file = join(dir,'original');
  writeFileSync(file,JSON.stringify(original));
  const paths = Object.keys(p).map(k=>join(dir,k));
  function run(...extra) {
    Object.values(p).forEach((r,i)=>writeFileSync(paths[i],JSON.stringify(r)));
    const r = spawnSync(process.execPath,['scripts/local.mjs','verify',...paths,...extra],{cwd:root});
    const result = JSON.parse(r.stdout);
    assert.equal(r.status,result.verdict==='PASS'?0:1);
    assert.equal(result.formal_release,false);
    return result.verdict;
  }
  const check = ()=>run('--original',file);
  assert.equal(check(),'PASS');
  assert.equal(run(),'UNKNOWN');
  const alias = join(dir,'alias');
  linkSync(paths[2],alias);
  assert.equal(run('--original',alias),'UNKNOWN');
  assert.equal(verify(p).verdict,'UNKNOWN');
  assert.equal(verify(p,Date.now(),p.readback).verdict,'UNKNOWN');
  p.readback.actor='另一位观察者';
  assert.equal(run(),'UNKNOWN');
  assert.equal(check(),'UNKNOWN');
  p.readback={...original,ref:'audit/other'};
  assert.equal(check(),'UNKNOWN');
  p.readback=original;
  assert.equal(check(),'PASS');
});

for (const [age,expected] of [[60000,'PASS'],[60001,'UNKNOWN'],[86400000,'UNKNOWN'],[7*86400000+500,'UNKNOWN']]) {
  test('读回有效期为一分钟，经过'+age+'毫秒应为'+expected,()=>{
    const p = packet();
    const result = verify(p,p.readback.at+age,load('readback'));
    assert.equal(result.verdict,expected);
    if (expected==='UNKNOWN') assert.ok(result.missing.includes('有效时段内的读回'));
  });
}
