import test from 'node:test';
import assert from 'node:assert/strict';
import {spawnSync} from 'node:child_process';
import {createHash} from 'node:crypto';
import {mkdtempSync,rmSync,writeFileSync} from 'node:fs';
import {join} from 'node:path';
import {tmpdir} from 'node:os';
import {sample,trusted,verifierExport,anchor} from './assessment.mjs';

function repair(t,kind='Activity') {
  const cwd=mkdtempSync(join(tmpdir(),'incident-'));
  t.after(()=>rmSync(cwd,{recursive:true,force:true}));
  const scene=String(13+['Workflow','Activity','Skill','Script'].indexOf(kind));
  const target=kind==='Workflow' ? '101' : '101.record';
  const old={entry:'record',version:'1',revision:'a'.repeat(40)};
  const pin={...old,version:'2',revision:'b'.repeat(40)};
  const feedback={source:'incident',source_id:'单据101',ref:'读回/101',feedback:'局部静音后录音提前停止',target,base:old.version};
  const fields={target,feedback,workflows:['101'],scope:'短片局部静音后恢复'};
  function run(data,proof) {
    const raw=JSON.stringify(proof);
    writeFileSync(join(cwd,'proof'),raw);
    writeFileSync(join(cwd,'request'),JSON.stringify({scene,target,data}));
    const env={CECELIA_REQUIREMENTS_SHA256:anchor(data),CECELIA_VERIFIER_SHA256:createHash('sha256').update(raw).digest('hex')};
    const result=spawnSync(process.execPath,[join(import.meta.dirname,'../scripts/factory.mjs'),'run','request','--original','proof'],
      {cwd,encoding:'utf8',env});
    const report=JSON.parse(result.stdout);
    assert.equal(result.status,['invalid','findings'].includes(report.status)?1:0,result.stderr);
    assert.equal(report.applied,false);
    assert.equal(report.formal_release,false);
    return report;
  }
  const base=sample(kind,old,Date.now()-30000,fields);
  base.packets[1].readback.output.results.wrong=false;
  const receipt=run(base,trusted(base));
  assert.equal(receipt.status,'ready_for_revision');
  const at=receipt.at+1;
  const data={...sample(kind,pin,at+1,fields),baseline:{...base,receipt},change:{pin,ref:'修订/101',at}};
  return {data,assess:(edit,build=trusted)=>{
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
