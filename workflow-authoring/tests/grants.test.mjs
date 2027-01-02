import {anchor,trusted} from './assessment.mjs';
import test from 'node:test';
import assert from 'node:assert/strict';
import {spawnSync} from 'node:child_process';
import {createHash} from 'node:crypto';
import {mkdtempSync,rmSync,writeFileSync} from 'node:fs';
import {tmpdir} from 'node:os';
import {join} from 'node:path';
import {fileURLToPath} from 'node:url';
import {digest} from '../../activity-authoring/scripts/definition.mjs';
import {release} from './release.mjs';

function assess(t,edit) {
  const dir = mkdtempSync(join(tmpdir(),'授权与收尾-'));
  t.after(()=>rmSync(dir,{recursive:true,force:true}));
  const data = release();
  const actual = data.packets[1].readback.output.installation;
  const {receipt,readback} = actual.closeout;
  edit(actual.operations.resolve_short_link,receipt,readback,actual,data);
  readback.receipt_sha256 = digest(receipt);
  const bytes = JSON.stringify(trusted(data));
  writeFileSync(join(dir,'original'),bytes);
  writeFileSync(join(dir,'data'),JSON.stringify(data));
  const cli = fileURLToPath(new URL('../scripts/cycle.mjs',import.meta.url));
  const result = spawnSync(process.execPath,[cli,'002','data','--original','original'],{cwd:dir,
    env:{HOME:dir,CECELIA_REQUIREMENTS_SHA256:anchor(data),CECELIA_VERIFIER_SHA256:createHash('sha256').update(bytes).digest('hex')},encoding:'utf8'});
  assert.ok(result.stdout,result.stderr);
  const report = JSON.parse(result.stdout);
  assert.equal(result.status,report.status==='evaluated'?0:1);
  return report;
}

test('逐项授权、业务完成与消费者读回分别留证',t=>{
  for (const output of [['实际交件'],{count:1},{count:0},{items:[]}]) {
    const report = assess(t,(_,receipt)=>{
      receipt.output = output;
      delete receipt.reason;
    });
    assert.equal(report.status,'evaluated');
    for (const ref of ['broker/resolve_short_link','ledger/receipt','ledger/read']) assert.ok(report.refs.includes(ref),ref);
  }
});

test('拒绝撤销、矛盾、过期、未知字段与复用的操作原件',t=>{
  for (const edit of [
    g=>g.revoked=true,g=>g.status='denied',g=>g.valid_until=Date.now()-1,
    g=>g.valid_until='永久',g=>g.unknown=true,
    (g,r,b,x,data)=>{
      data.plan.release['101'].operations.push('read');
      x.operations.read={...g};
    }
  ]) assert.deepEqual(assess(t,edit).findings,[{workflow_id:'101',key:'operations'}],String(edit));
});

test('即使摘要一致且已收件，仍逐项复核业务结果与独立读回',t=>{
  for (const edit of [
    (_,r)=>r.status='failed',(_,r)=>r.status='pending',(_,r)=>r.reason='missing_authorization',
    (_,r)=>r.output={count:0},(_,r)=>r.output={items:[]},
    (_,r)=>r.goal_met=false,(_,r)=>delete r.goal_met,(_,r)=>delete r.output,(_,r)=>delete r.ref,
    (_,r,b)=>b.goal_met=false,(_,r,b)=>delete b.goal_met,(_,r,b)=>b.ref=r.ref,
    (_,r,b)=>b.pending=true,(_,r,b,x)=>x.closeout.failed=true
  ]) assert.deepEqual(assess(t,edit).findings,[{workflow_id:'101',key:'closeout'}],String(edit));
});
