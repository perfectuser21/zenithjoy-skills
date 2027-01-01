import {test} from 'node:test';
import assert from 'node:assert/strict';
import {spawnSync} from 'node:child_process';
import {createHash,randomUUID} from 'node:crypto';
import {mkdirSync,mkdtempSync,readFileSync,renameSync,rmSync,symlinkSync,writeFileSync} from 'node:fs';
import {join} from 'node:path';
import {tmpdir} from 'node:os';

function batch(t) {
  const root = mkdtempSync(join(tmpdir(),'history-'));
  t.after(()=>rmSync(root,{recursive:true,force:true}));
  const file = join(root,'index.json');
  function add(workflow='first',state='needs_review',key='preflight',edit=()=>{}) {
    const ids = {run_id:randomUUID(),task_id:randomUUID()};
    const binding = {...ids,definition_sha256:'a'.repeat(64),runtime_revision:'b'.repeat(64)};
    const activities = [{key:'preflight'},{key:'cleanup'}];
    const legacy = typeof workflow === 'string';
    const manifest = {run:{...binding,contract:{workflow,activities},input:'私有输入'}};
    const issue = {activity_id:'preflight',category:'skill',recovered:false,lesson:'私有说明'};
    const delivery = {activity_key:key,outputs:key==='cleanup' ? {} : {secret:'私有输出'}};
    const result = legacy ? {...binding,status:state,receipts:[{...delivery,workflow}]} :
      {...binding,status:'agent_exited',workflow_result:{...ids,status:state,deliveries:key ? [delivery] : []},
        agent_process:{run_review:{...ids,issues:[issue,issue,{...issue,category:'agent',recovered:true}]}}};
    result.workflow_id = 'commander-foundation:'+ids.run_id;
    const dir = join(root,ids.run_id);
    mkdirSync(dir);
    edit(result,manifest);
    const entry = {run_id:ids.run_id};
    for (const [name,data] of Object.entries({manifest,result})) {
      const bytes = JSON.stringify(data)+'\n';
      writeFileSync(join(dir,name+'.json'),bytes);
      entry[name+'_sha256'] = createHash('sha256').update(bytes).digest('hex');
    }
    return entry;
  }
  function run(entries,ok=false) {
    writeFileSync(file,JSON.stringify(entries));
    const res = spawnSync(process.execPath,[join(import.meta.dirname,'../scripts/history.mjs'),root,file],{encoding:'utf8'});
    assert.equal(res.status,ok ? 0 : 1,res.stderr);
    const report = JSON.parse(res.stdout);
    assert.equal(report.status,ok ? 'report' : 'invalid');
    assert.equal(report.applied,false);
    assert.equal(report.formal_release,false);
    assert.ok(!res.stdout.includes(root) && !res.stdout.includes('私有'));
    for (const item of entries) assert.ok(!res.stdout.includes(item.run_id));
    if (!ok) assert.deepEqual(Object.keys(report).sort().filter(k=>k!=='index'),['applied','formal_release','reason','status']);
    return report;
  }
  return {root,add,run};
}

test('双协议按清单顺序归组，收尾空回执仍需补证，重复与已恢复问题不虚增',t=>{
  const {root,add,run} = batch(t);
  const records = [add('first','completed'),add({key:'first'},'failed'),add('first','needs_review','cleanup'),
    add({key:'second'},'needs_review',null)];
  const original = join(root,records[1].run_id,'result.json');
  const before = readFileSync(original);
  const {rows,workflows,cross_workflow,management} = run(records,true);
  assert.deepEqual(rows.map(r=>r.lane),['control','effects','cleanup','trace']);
  assert.deepEqual(workflows[0].states,{completed:[0],failed:[1],needs_review:[2]});
  assert.deepEqual(workflows[0].missing_review,[0,2]);
  assert.deepEqual(workflows[0].missing_output,[2]);
  assert.deepEqual(workflows[1].missing_output,[3]);
  assert.deepEqual(cross_workflow,[{activity_id:'preflight',category:'skill',workflows:['first','second'],indices:[1,3]}]);
  assert.deepEqual(management,{'001':[1,2,3],'002':[1,3],'003':[0,1,2,3],'004':{control:[0],effects:[1],cleanup:[2],trace:[3]}});
  assert.deepEqual(readFileSync(original),before);
});

test('摘要、身份、原件、受控码任一异常均整批拒绝，符号链接不能替代原件或目录',t=>{
  const {root,add,run} = batch(t);
  const first = add(), other = add();
  run([]);
  for (const invalid of [first,{...other,run_id:'../outside'},{...other,result_sha256:'0'.repeat(64)},
    {...other,manifest_sha256:'0'.repeat(64)},{...other,run_id:randomUUID()}]) run([first,invalid]);
  for (const edit of [
    r=>r.workflow_result.deliveries.push(r.workflow_result.deliveries[0]),
    r=>r.agent_process.run_review.issues=Array(9).fill(r.agent_process.run_review.issues[0]),
    r=>r.receipts=[],r=>delete r.workflow_id,r=>r.workflow_result.deliveries[0].workflow='wrong',
    r=>r.workflow_id='commander-foundation:'+randomUUID(),r=>r.task_id=randomUUID(),r=>r.definition_sha256='f'.repeat(64),r=>r.runtime_revision='e'.repeat(64),
    r=>r.workflow_result.run_id=randomUUID(),r=>r.agent_process.run_review.task_id=randomUUID(),
    r=>r.agent_process.run_review.issues[0].category='私有说明',r=>r.workflow_result.status='unknown',
    (r,m)=>m.run.contract.workflow.key='私有输入'
  ]) run([first,add({key:'second'},'failed','preflight',edit)]);
  for (const suffix of ['manifest.json','result.json','']) {
    const entry = add();
    const path = join(root,entry.run_id,suffix);
    renameSync(path,path+'.old');
    run([first,entry]);
    symlinkSync(path+'.old',path);
    run([first,entry]);
  }
});

test('完成仍有问题时进入复查，未知活动不按共享活动归组',t=>{
  const {add,run} = batch(t);
  const entries = ['first','second'].map(key=>add({key},'completed','preflight',r=>{
    for (const i of r.agent_process.run_review.issues) { i.activity_id=null; i.category='unknown'; }
  }));
  const result = run(entries,true);
  assert.deepEqual(result.management['001'],[0,1]);
  assert.deepEqual(result.management['002'],[]);
  assert.deepEqual(result.management['004'].control,[0,1]);
  assert.deepEqual(result.cross_workflow,[]);
  assert.deepEqual(result.workflows[0].control_issues,[0]);
  assert.deepEqual(result.workflows[1].unattributed,[1]);
});
