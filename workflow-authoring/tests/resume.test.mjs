import test from 'node:test';
import assert from 'node:assert/strict';
import {spawnSync} from 'node:child_process';
import {createHash} from 'node:crypto';
import {mkdtempSync,rmSync,writeFileSync,readFileSync} from 'node:fs';
import {join} from 'node:path';
import {tmpdir} from 'node:os';
import {sample,trusted,anchor} from './assessment.mjs';
import {recover,resume} from '../scripts/resume.mjs';

const version = n=>({entry:'collection',version:String(n),revision:String(n).repeat(40)});
const order = {scene:'13',target:'102'};
const feedback = {source:'incident',target:'102',base:'1',ref:'故障原件',source_id:'故障单',feedback:'漏项'};
const initial = sample('Workflow',version(1),Date.now()-30000,{feedback});
const id = initial.plan.id;
const flags = ['--state-dir','原单'];
const read = ['resume',id,...flags];
const start = ['run','请求',...flags];
const retry = [...read,'请求'];

function cli(t) {
  const cwd = mkdtempSync(join(tmpdir(),'中断恢复'));
  t.after(()=>rmSync(cwd,{recursive:true,force:true}));
  function run(args,code=0,data,verification=data,options=order,frozen,prepare) {
    const env = {};
    const command = [join(import.meta.dirname,'../scripts/factory.mjs'),...args];
    if (data) {
      writeFileSync(join(cwd,'请求'),JSON.stringify({...options,data}));
      const source = trusted(verification);
      prepare?.(source);
      const original = JSON.stringify(source);
      writeFileSync(join(cwd,'独立'),original);
      env.CECELIA_REQUIREMENTS_SHA256 = frozen ?? anchor(data);
      env.CECELIA_VERIFIER_SHA256 = createHash('sha256').update(original).digest('hex');
      command.push('--original','独立');
    }
    const child = spawnSync(process.execPath,command,{cwd,env,encoding:'utf8'});
    assert.equal(child.status,code,(child.stderr+child.stdout).slice(0,500));
    return JSON.parse(child.stdout);
  }
  return {run,dir:join(cwd,'原单')};
}

function revision(n,at) {
  const pin = version(n);
  return {...sample('Workflow',pin,at+1,{feedback}),change:{at,pin,ref:'隔离修订'+n}};
}

test('中断后按原单续评，补齐独立原件，未达标可继续，已通过不重放',t=>{
  const {run} = cli(t);
  const receipt = run(start,0,initial);
  assert.equal(receipt.status,'ready_for_revision');
  assert.equal(run(start,1,initial).status,'invalid');
  assert.equal(run(['resume','别单',...flags],1).status,'invalid');
  const {baseline,last,history} = run(read);
  assert.deepEqual(baseline,{...initial,receipt});
  assert.deepEqual(last,receipt);
  assert.deepEqual(history[0].refs,receipt.refs);
  const data = revision(2,last.at+1);
  const other = {...baseline,pin:version(4)};
  assert.equal(run(retry,1,{...data,baseline:other}).status,'invalid');
  assert.equal(run(retry,1,data,{...data,baseline},{...order,scene:'09'}).status,'invalid');
  assert.match(run(retry,1,data,{...data,baseline},order,'0'.repeat(64)).reason,/冻结需求摘要/);
  assert.equal(run(read).history.length,1);
  assert.equal(run(retry,1,data,{...data,baseline:other}).status,'invalid');
  assert.equal(run(read).last.owner_action,'repair_evidence_and_recheck');
  data.packets[0].readback.output.results.normal = false;
  assert.equal(run(retry,1,data,{...data,baseline}).status,'findings');
  const state = run(read);
  assert.deepEqual(state.retry,order);
  assert.deepEqual(state.last.findings,[{workflow_id:null,key:'normal'}]);
  const next = revision(3,state.last.at+1);
  const result = run(retry,0,next,{...next,baseline});
  assert.equal(result.status,'verified');
  assert.equal(result.before,receipt.evidence);
  assert.equal(result.applied,false);
  assert.equal(result.formal_release,false);
  assert.equal(run(retry,1,next,{...next,baseline}).status,'invalid');
  assert.deepEqual(run(read).history.map(h=>h.status),['ready_for_revision','invalid','findings','verified']);
});

test('相同恢复位置不能覆盖并发回执，损坏记录不放行',t=>{
  const {run,dir} = cli(t);
  const receipt = run(start,0,initial);
  const stale = recover(dir,id);
  const data = revision(2,receipt.at+1);
  run(retry,0,data,{...data,baseline:stale.baseline});
  const result = run(read).last;
  const prior = process.env.CECELIA_REQUIREMENTS_SHA256;
  try {
    process.env.CECELIA_REQUIREMENTS_SHA256 = anchor(data);
    assert.throws(()=>resume(dir,stale,{...order,data},'独立',()=>result),/新回执/);
  } finally {
    if (prior===undefined) delete process.env.CECELIA_REQUIREMENTS_SHA256;
    else process.env.CECELIA_REQUIREMENTS_SHA256 = prior;
  }
  assert.deepEqual(run(read).last,result);
  const file = join(dir,'003-0.json');
  writeFileSync(file,readFileSync(file,'utf8').replace('故障原件','偷换原件'));
  assert.match(run(read,1).reason,/损坏/);
});

test('故障改写或删除 retry 均不能变普通优化，用户纠正缺交接不能入场',t=>{
  const {run} = cli(t);
  const args = ['run','请求'];
  const receipt = run(args,0,initial);
  const options = {...order,scene:'09'};
  for (const retry of [undefined,options]) {
    const data = {...revision(2,receipt.at+1),baseline:{...initial,receipt:{...receipt,retry}}};
    assert.match(run(args,1,data,data,options).reason,/反馈/);
  }
  const data = sample('Workflow',version(1),Date.now()-30000,{feedback:{...feedback,source:'user'}});
  assert.match(run(args,1,data,data,{...order,scene:'32'}).reason,/交接/);
});

test('退修后旧候选改分、复用历史原件或倒签修订不能通过，补证后新版本可过',t=>{
  const {run} = cli(t);
  const baseline = {...initial,receipt:run(start,0,initial)};
  const old = revision(2,baseline.receipt.at+1);
  old.packets[0].readback.output.results.normal = false;
  const failed = run(retry,1,old,{...old,baseline});
  assert.equal(failed.status,'findings');
  old.packets[0].readback.output.results.normal = true;
  const reject = data=>assert.match(run(retry,1,data,{...data,baseline}).reason,/退修/);
  reject(old);
  reject(revision(3,failed.at));
  for (const edit of [
    data=>{
      data.pin.version=old.pin.version;
      for (const packet of data.packets) {
        for (const record of Object.values(packet)) record.phase=old.pin.version;
        for (const call of packet.readback.output.verification_trace?.calls ?? [])
          for (const record of Object.values(call.packet)) record.phase=old.pin.version;
      }
    },
    data=>data.pin.revision=old.pin.revision,
    data=>data.change.ref=old.change.ref,
    data=>data.packets[0].readback.output.grade_ref=old.packets[0].readback.output.grade_ref,
    data=>{for (const item of Object.values(data.packets[0])) item.run_id=old.packets[0].order.run_id;}
  ]) {
    const candidate = revision(3,failed.at+1);
    edit(candidate);
    reject(candidate);
  }
  const third = revision(3,failed.at+1);
  third.packets[0].readback.output.results.normal = false;
  const again = run(retry,1,third,{...third,baseline});
  assert.equal(again.status,'findings');
  const fourth = revision(4,again.at+1);
  assert.equal(run(retry,1,fourth,fourth).status,'invalid');
  const reused = structuredClone(fourth);
  reused.packets[0].readback.output.grade_ref = old.packets[0].readback.output.grade_ref;
  reject(reused);
  assert.equal(run(retry,0,fourth,{...fourth,baseline}).status,'verified');
});

for (const [reuse,versionNumber] of [['最早退修版本改分',2],['新版引用最早评分原件',6]]) {
  test('四轮退修后拒绝'+reuse+'，独立新版可通过',t=>{
    const {run} = cli(t);
    const baseline = {...initial,receipt:run(start,0,initial)};
    let last = baseline.receipt;
    let firstRef;
    for (const n of [2,3,4,5]) {
      const data = revision(n,last.at+1);
      const output = data.packets[0].readback.output;
      firstRef ??= output.grade_ref;
      output.results.normal = false;
      last = run(retry,1,data,{...data,baseline});
      assert.equal(last.status,'findings');
    }
    const candidate = revision(versionNumber,last.at+1);
    if (versionNumber===6) candidate.packets[0].readback.output.grade_ref = firstRef;
    const rejected = run(retry,1,candidate,{...candidate,baseline});
    assert.equal(rejected.status,'invalid');
    assert.match(rejected.reason,/退修/);
    const next = revision(6,last.at+1);
    assert.equal(run(retry,0,next,{...next,baseline}).status,'verified');
  });
}

test('换版、换原件、重排字段仍不得复用已退修的挑战输入',t=>{
  const {run} = cli(t);
  const baseline = {...initial,receipt:run(start,0,initial)};
  const bad = revision(2,baseline.receipt.at+1);
  bad.packets[0].readback.output.results.wrong = false;
  const previous = trusted({...bad,baseline}).challenge.order.expected.input;
  const failed = run(retry,1,bad,{...bad,baseline});
  assert.equal(failed.status,'findings');
  const next = revision(3,failed.at+1);
  const rejected = run(retry,1,next,{...next,baseline},order,undefined,source=>{
    const input = Object.fromEntries(Object.entries(previous).reverse());
    source.challenge.order.expected.input = input;
    source.challenge.delivery.output.input = input;
    source.challenge.readback.output.input = input;
    source.challenge_original.output.input = input;
  });
  assert.match(rejected.reason,/退修/);
  assert.equal(run(retry,0,next,{...next,baseline}).status,'verified');
});

test('故障退修可沿用改前重现原件，每个新候选须提交自己的回放',t=>{
  const {run}=cli(t);
  const baseline={...initial,receipt:run(start,0,initial)};
  const bad=revision(2,baseline.receipt.at+1);
  const failed=run(retry,1,bad,{...bad,baseline},order,undefined,({replay})=>{
    for (const row of [replay.after.delivery,replay.after.readback,replay.after_original])
      row.output.observation={recorded_ms:3000};
  });
  assert.deepEqual(failed.findings,[{workflow_id:null,key:'incident_replay'}]);
  const next=revision(3,failed.at+1);
  const prior=trusted({...bad,baseline}).replay.after;
  for (const edit of [
    r=>r.after.delivery.ref=prior.delivery.ref,
    r=>{
      for (const row of [...Object.values(r.after),r.after_original]) row.run_id=prior.order.run_id;
    }
  ]) {
    const rejected=run(retry,1,next,{...next,baseline},order,undefined,p=>edit(p.replay));
    assert.equal(rejected.status,'invalid');
  }
  const passed=run(retry,0,next,{...next,baseline});
  assert.equal(passed.status,'verified');
  assert.deepEqual(passed.replay_before,failed.replay_before);
});
