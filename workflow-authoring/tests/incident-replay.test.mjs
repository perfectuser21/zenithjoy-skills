import test from 'node:test';
import assert from 'node:assert/strict';
import {spawnSync} from 'node:child_process';
import {createHash} from 'node:crypto';
import {mkdtempSync,rmSync,writeFileSync} from 'node:fs';
import {join} from 'node:path';
import {tmpdir} from 'node:os';
import {sample,trusted,verifierExport} from './assessment.mjs';

const factory=join(import.meta.dirname,'../scripts/factory.mjs');

function repair(t,kind='Activity') {
  const cwd=mkdtempSync(join(tmpdir(),'incident-'));
  t.after(()=>rmSync(cwd,{recursive:true,force:true}));
  const scene=String(13+['Workflow','Activity','Skill','Script'].indexOf(kind));
  const workflow='douyin_video_processing';
  const target=kind==='Workflow' ? workflow : workflow+'.qualification';
  const old={entry:'qualification',version:'1',revision:'a'.repeat(40)};
  const pin={...old,version:'2',revision:'b'.repeat(40)};
  const feedback={source:'incident',source_id:'断音单',ref:'录音读回',feedback:'局部静音后录音提前停止',target,base:old.version};
  const fields={target,feedback,workflows:[workflow],scope:'短片局部静音后恢复'};
  const base=sample(kind,old,Date.now()-30000,fields);
  const {entry,workflows}=trusted(base).requirements;
  const freeze=incident_expected=>{
    writeFileSync(join(cwd,'plan'),JSON.stringify({plan:base.plan,entry,workflows,incident_expected}));
    return JSON.parse(spawnSync(process.execPath,[factory,'freeze','plan'],{cwd,encoding:'utf8',env:{}}).stdout);
  };
  const {requirements_sha256}=freeze({recorded_ms:12000});
  function run(data,proof) {
    const raw=JSON.stringify(proof);
    writeFileSync(join(cwd,'proof'),raw);
    writeFileSync(join(cwd,'request'),JSON.stringify({scene,target,data}));
    const env={CECELIA_REQUIREMENTS_SHA256:requirements_sha256,CECELIA_VERIFIER_SHA256:createHash('sha256').update(raw).digest('hex')};
    const result=spawnSync(process.execPath,[factory,'run','request','--original','proof'],
      {cwd,encoding:'utf8',env});
    const report=JSON.parse(result.stdout);
    assert.equal(result.status,['invalid','findings'].includes(report.status)?1:0,result.stderr);
    assert.equal(report.applied,false);
    assert.equal(report.formal_release,false);
    return report;
  }
  base.packets[1].readback.output.results.wrong=false;
  const receipt=run(base,trusted(base));
  assert.equal(receipt.status,'ready_for_revision');
  const at=receipt.at+1;
  const data={...sample(kind,pin,at+1,fields),baseline:{...base,receipt},change:{pin,ref:'隔离修订',at}};
  return {data,freeze,assess:(edit,build=trusted)=>{
    const proof=build(data);
    edit(proof);
    return run(data,proof);
  }};
}

test('003 录音提前停止，四项全绿和独立时间反例仍不能代替原故障回放',t=>{
  const {assess}=repair(t);
  for (const build of [trusted,verifierExport]) {
    const result=assess(source=>{delete source.replay},build);
    assert.equal(result.status,'invalid');
    assert.equal(result.owner_action,'repair_evidence_and_recheck');
  }
});

function observed(proof,stage,observation) {
  const {delivery,readback}=proof.replay[stage];
  for (const record of [delivery,readback,proof.replay[stage+'_original']]) record.output.observation=observation;
}

test('13–16 只在旧版重现、候选修好且独立反例通过时放行',t=>{
  for (const kind of ['Workflow','Activity','Skill','Script']) {
    const {assess}=repair(t,kind);
    const passed=assess(()=>{});
    assert.equal(passed.status,'verified',passed.reason);
    assert.equal(passed.owner_action,'continue_if_authorized');
    const failed=assess(proof=>observed(proof,'after',{recorded_ms:3000}),verifierExport);
    assert.equal(failed.status,'findings',failed.reason);
    assert.deepEqual(failed.findings,[{workflow_id:null,key:'incident_replay'}]);
    assert.equal(failed.owner_action,'revise_and_retest');
  }
});

test('回放与冻结输入、预期、反馈、独立来源、版本或时序不符须补证',t=>{
  const {assess,data,freeze}=repair(t);
  for (const expected of [undefined,{},true]) assert.equal(freeze(expected).status,'invalid');
  const {baseline,plan,change}=data;
  for (const edit of [
    p=>delete p.replay.before_original,
    p=>delete p.replay.after_original,
    p=>delete p.challenge,
    p=>delete p.requirements.incident_expected,
    p=>p.replay.after_original.output.observation={recorded_ms:4000},
    p=>observed(p,'before',p.replay.before.order.expected.observation),
    p=>observed(p,'before',{pass:false}),
    p=>observed(p,'after',{pass:true}),
    p=>p.replay.after.order.at=change.at,
    p=>p.replay.before.readback.at=p.replay.before_original.at=change.at,
    p=>{
      for (const row of [...Object.values(p.replay.before),p.replay.before_original])
        row.at=baseline.receipt.at-plan.max_age_ms-1;
    },
    p=>p.replay.before.order.max_age_ms=plan.max_age_ms*2,
    p=>p.replay.after.delivery.actor=plan.owner,
    p=>p.replay.before.delivery.source=p.replay.before.readback.source,
    p=>p.replay.after.order.expected.observation={recorded_ms:3000},
    p=>p.replay.before.delivery.ref=p.challenge.order.ref,
    p=>p.replay.after.delivery.ref=p.replay.before.order.ref,
    p=>p.replay.after.delivery.ref=baseline.receipt.refs[0],
    p=>p.replay.before.delivery.ref=change.ref,
    p=>p.replay.after.delivery.ref=plan.feedback.ref,
    p=>p.replay.after.order.side_effects=['发布'],
    p=>{
      for (const stage of ['before','after']) p.replay[stage].order.expected.observation={recorded_ms:4000};
      observed(p,'after',{recorded_ms:4000});
    },
    p=>{
      for (const stage of ['before','after']) {
        const {order,delivery,readback}=p.replay[stage];
        for (const row of [order.expected,delivery.output,readback.output,p.replay[stage+'_original'].output])
          row.input={duration_ms:4000};
      }
    },
    p=>{
      const {order,delivery,readback}=p.challenge;
      for (const row of [order.expected,delivery.output,readback.output,p.challenge_original.output])
        row.input=p.replay.after.order.expected.input;
    },
    ...['run_id','id','object_id','phase'].map(key=>p=>{
      for (const record of [...Object.values(p.replay.after),p.replay.after_original])
        record[key]=key==='run_id'?p.challenge.order.run_id:'其他';
    }),
    ...['pin','feedback'].map(key=>p=>{
      const {order,delivery,readback}=p.replay.after;
      for (const row of [order.expected,delivery.output,readback.output,p.replay.after_original.output])
        row[key]=key==='pin'?baseline.pin:{...plan.feedback,source_id:'另一故障'};
    })
  ]) {
    const result=assess(edit);
    assert.equal(result.status,'invalid',String(edit));
    assert.equal(result.owner_action,'repair_evidence_and_recheck');
  }
});
