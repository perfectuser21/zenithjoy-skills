import {test} from 'node:test';
import assert from 'node:assert/strict';
import {spawnSync} from 'node:child_process';
import {createHash,randomUUID} from 'node:crypto';
import {mkdirSync,mkdtempSync,readFileSync,realpathSync,renameSync,rmSync,symlinkSync,writeFileSync} from 'node:fs';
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
  function settle({run_id},status) {
    const {task_id} = JSON.parse(readFileSync(join(root,run_id,'result.json')));
    return {run_id,task_id,status};
  }
  function run(entries,ok=false,settlements) {
    writeFileSync(file,JSON.stringify(entries));
    const args = [join(import.meta.dirname,'../scripts/history.mjs'),root,file];
    if (settlements !== undefined) {
      const path = join(root,'settlements.json');
      writeFileSync(path,JSON.stringify(settlements));
      args.push(path);
    }
    const res = spawnSync(process.execPath,args,{encoding:'utf8'});
    assert.equal(res.status,ok ? 0 : 1,res.stderr);
    const report = JSON.parse(res.stdout);
    assert.equal(report.status,ok ? 'report' : 'invalid');
    assert.equal(report.applied,false);
    assert.equal(report.formal_release,false);
    assert.ok(!res.stdout.includes(root) && !res.stdout.includes('私有'));
    for (const item of entries) assert.ok(!res.stdout.includes(item.run_id));
    if (Array.isArray(settlements)) for (const item of settlements) assert.ok(!res.stdout.includes(item?.task_id));
    if (!ok) assert.deepEqual(Object.keys(report).sort().filter(k=>k!=='index'),['applied','formal_release','reason','status']);
    return report;
  }
  return {root,add,run,settle};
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
    r.workflow_result.deliveries.push({activity_key:'cleanup',outputs:{done:true}});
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

test('执行完成不覆盖正式受阻，双向分歧均退出对照，待复核对应受阻',t=>{
  const {add,run,settle} = batch(t);
  const complete = ()=>add({key:'first'},'completed','preflight',r=>{
    r.workflow_result.deliveries.push({activity_key:'cleanup',outputs:{done:true}});
    r.agent_process.run_review.issues=[];
  });
  const entries = [complete(),complete(),add('first','failed'),add('first','needs_review','cleanup'),add('first','completed')];
  const statuses = ['blocked','completed','completed','blocked','failed'];
  const report = run(entries,true,entries.map((e,i)=>settle(e,statuses[i])));
  assert.deepEqual(report.rows.map(r=>r.settlement),statuses);
  assert.deepEqual(report.rows.map(r=>r.mismatch),[true,false,true,false,true]);
  assert.deepEqual(report.workflows[0].states,{completed:[0,1,4],failed:[2],needs_review:[3]});
  assert.deepEqual(report.workflows[0].settlements,{completed:[1,2],failed:[4],blocked:[0,3]});
  assert.deepEqual(report.workflows[0].mismatches,[0,2,4]);
  assert.deepEqual(report.management['001'],[0,2,3,4]);
  assert.deepEqual(report.management['004'],{control:[1],effects:[0,2,4],cleanup:[3],trace:[]});
});

test('未带结算时，现代协议完成缺步骤须补证，旧完成仍可回查',t=>{
  const {add,run,settle} = batch(t);
  const entries = [add({key:'first'},'completed','preflight',r=>r.agent_process.run_review.issues=[]),add('first','completed')];
  for (const ledger of [undefined,entries.map(e=>settle(e,'completed'))]) {
    const report = run(entries,true,ledger);
    assert.deepEqual(report.workflows[0].missing_output,[0]);
    assert.deepEqual(report.management['001'],[0]);
    assert.deepEqual(report.management['004'].control,[1]);
    assert.equal(report.rows[0].settlement,ledger ? 'completed' : null);
    assert.equal(report.rows[0].mismatch,ledger ? false : null);
  }
});

test('结算顺序、长度、身份或字段异常时拒绝整批',t=>{
  const {add,run,settle} = batch(t);
  const entries = [add(),add()];
  const [a,b] = entries.map(e=>settle(e,'blocked'));
  for (const invalid of [null,{},[],[a],[a,b,b],[b,a],[a,a],[a,null],[a,{...b,task_id:a.task_id}],
    [a,{...b,run_id:a.run_id}],[a,{...b,status:'needs_review'}],[a,{...b,note:'私有备注'}]]) {
    run(entries,false,invalid);
  }
});

test('交齐活动但交件为空仍须查证，带空数组的真实输出可作对照',t=>{
  const {add,run,settle}=batch(t);
  const entries=[{}, {ids:[]}].map(outputs=>add({key:'first'},'completed','preflight',r=>{
    r.workflow_result.deliveries.push({activity_key:'cleanup',outputs});
    r.agent_process.run_review.issues=[];
  }));
  const report=run(entries,true,entries.map(e=>settle(e,'completed')));
  assert.deepEqual(report.workflows[0].missing_steps,[]);
  assert.deepEqual(report.management['004'].control,[1]);
  assert.deepEqual(report.management['001'],[0]);
});

const sha = value=>createHash('sha256').update(value).digest('hex');

function job(root,entry) {
  const agent = join(root,entry.run_id,'workflow-agent');
  const {run_id,task_id} = JSON.parse(readFileSync(join(root,entry.run_id,'result.json')));
  const workspace = join(agent,'workspace');
  const input = join(agent,'frozen','workflow-run-input.json');
  mkdirSync(workspace,{recursive:true});
  mkdirSync(join(agent,'frozen'));
  const bytes = JSON.stringify({run_id,task_id,private:'私有输入'});
  writeFileSync(input,bytes,{mode:0o600});
  const scope = sha(JSON.stringify([realpathSync(workspace),sha(bytes)]));
  function claim(key,diagnostic) {
    const path = join(workspace,'.native-action-'+sha(key));
    mkdirSync(path,{mode:0o700});
    const request = {protocol:'native-action/v1',task_id,run_id,scope,key,script_sha256:sha('script'),invocation_sha256:sha('args')};
    const save = (name,data)=>writeFileSync(join(path,name+'.json'),JSON.stringify(data),{mode:0o600});
    save('claim',request);
    if (diagnostic) save('diagnostic',diagnostic);
    return {path,request,save,success:()=>save('receipt',{...request,status:'succeeded',exit_code:0})};
  }
  return {agent,workspace,input,claim};
}

test('没有交件也按原生认领查副作用，退出诊断不算核销，成功结算不掩盖未决',t=>{
  const {root,add,run,settle}=batch(t);
  const entries=[add('first','completed'),add({key:'first'},'needs_review',null),add('first','completed')];
  const first=job(root,entries[0]),second=job(root,entries[1]);
  const ok=first.claim('secret-ok'),pending=first.claim('secret-lock',{kind:'exit',exit_code:1});
  ok.success();
  second.claim('secret-unknown');
  const records=entries.map((e,i)=>settle(e,i===1?'blocked':'completed'));
  const inspect=()=>run(entries,true,records);
  const report=inspect();
  assert.deepEqual(report.management['004'],{control:[2],effects:[0,1],cleanup:[],trace:[]});
  assert.deepEqual(report.management['001'],[0,1]);
  assert.deepEqual(report.workflows[0].pending_actions,[0,1]);
  assert.equal(report.rows[0].settlement,'completed');
  assert.equal(report.rows[0].follow_up,'reconcile_action');
  const ledger=report.rows[0].action_ledger;
  assert.equal(ledger.claimed,2);
  assert.equal(ledger.succeeded,1);
  assert.deepEqual(ledger.pending,[{claim_sha256:sha(JSON.stringify(pending.request)),diagnostic:'exit',exit_code:1}]);
  assert.equal(report.rows[1].action_ledger.pending[0].diagnostic,'missing');
  assert.equal(report.rows[2].action_ledger,null);
  assert.ok(!JSON.stringify(report).includes('secret-'));
  assert.deepEqual(inspect(),report);
  pending.save('diagnostic',{kind:'timeout'});
  assert.notEqual(inspect().rows[0].action_ledger.sha256,ledger.sha256);
});

test('原生动作账拒绝伪造结案、输入漂移、身份冲突及路径替换',t=>{
  const {root,add,run}=batch(t);
  function link(path) {
    renameSync(path,path+'.old');
    symlinkSync(path+'.old',path);
  }
  for (const edit of [
    a=>a.save('receipt',{...a.request,status:'succeeded',exit_code:1}),
    a=>a.save('receipt',{...a.request,status:'succeeded',exit_code:0,extra:true}),
    a=>a.save('claim',{...a.request,key:'other'}),
    a=>a.save('claim',{...a.request,task_id:randomUUID()}),
    a=>a.save('claim',{...a.request,scope:'0'.repeat(64)}),
    a=>a.save('diagnostic',{kind:'exit',exit_code:1}),
    a=>rmSync(join(a.path,'claim.json')),
    (_,j)=>writeFileSync(j.input,'{}'),
    a=>link(join(a.path,'receipt.json')),
    (_,j)=>link(j.input),
    (_,j)=>link(j.workspace),
    a=>link(a.path)
  ]) {
    const e=add('first','completed'),j=job(root,e),a=j.claim('secret');
    a.success();
    assert.equal(run([e],true).rows[0].action_ledger.succeeded,1);
    edit(a,j);
    run([e]);
  }
});

test('冻结清单逐单绑定动作账，动作目录消失、新增或混用未冻结项都不接受',t=>{
  const {root,add,run}=batch(t);
  const a=add(),b=add(),j=job(root,a),k=job(root,b);
  const action=j.claim('secret');
  const report=run([a,b],true);
  const pinned=[{...a,action_ledger_sha256:report.rows[0].action_ledger.sha256},{...b,action_ledger_sha256:null}];
  assert.deepEqual(run(pinned,true),report);
  run([pinned[0],b]);
  run([a,pinned[1]]);
  rmSync(action.path,{recursive:true});
  run(pinned);
  k.claim('extra');
  run([pinned[1]]);
});

test('诊断不得在超时或信号中混入退出码',t=>{
  const {root,add,run}=batch(t);
  const e=add(),action=job(root,e).claim('secret');
  for(const event of [{kind:'timeout'},{kind:'signal',signal:'SIGTERM'},{kind:'spawn_error'}]){
    action.save('diagnostic',event);
    run([e],true);
    action.save('diagnostic',{...event,exit_code:0});
    run([e]);
  }
});

test('恢复初筛只读，必须绑定结算与全账，禁止借用另一行或同一原件',t=>{
  const {root,add,settle}=batch(t);
  const entry={...add(),action_ledger_sha256:null};
  const run=(entries,...args)=>{
    for (const [name,data] of Object.entries({entries,ledger:[settle(entry,'blocked')],proof:{},origin:{}}))
      writeFileSync(join(root,name),JSON.stringify(data));
    const res=spawnSync(process.execPath,[join(import.meta.dirname,'../scripts/history.mjs'),root,'entries','ledger','--recovery',...args],{cwd:root,encoding:'utf8'});
    return JSON.parse(res.stdout);
  };
  const result=run([entry]);
  assert.equal(result.status,'report');
  assert.equal(result.applied,false);
  assert.equal(result.rows[0].recovery.status,'hold');
  assert.equal(result.rows[0].recovery.retry_allowed,false);
  const {action_ledger_sha256,...unpinned}=entry;
  assert.equal(run([unpinned]).status,'invalid');
  for (const args of [['1','proof','origin'],['0','proof','proof'],['0'],['00','proof','origin']])
    assert.equal(run([entry],...args).status,'invalid');
});

test('103 只交评分且被结算拦下，指出缺失活动，不把缺回执当成未执行',t=>{
  const {add,run,settle} = batch(t);
  const entry = add({key:'douyin_comment_scoring'},'completed','scoring',(result,manifest)=>{
    manifest.run.contract.activities = [{key:'scoring'},{key:'mark_leads'}];
    result.agent_process.run_review.issues = [];
  });
  const {rows} = run([entry],true,[settle(entry,'blocked')]);
  assert.deepEqual(rows[0].unverified_activities,['mark_leads']);
  assert.equal(rows[0].follow_up,'reconcile_settlement');
});

test('历史复盘区分未决动作、收尾缺件和旧协议，不能凭无记录重发',t=>{
  const {add,run} = batch(t);
  const rows=run([add('old','completed'),add({key:'first'},'needs_review','cleanup')],true).rows;
  assert.equal(rows[0].unverified_activities,null);
  assert.deepEqual(rows[1].unverified_activities,['preflight','cleanup']);
  assert.equal(rows[1].follow_up,'check_cleanup');
});

test('恢复成功的活动保留原复盘序号，交 002 提取方法，不改结算或未恢复统计',t=>{
  const {add,run,settle}=batch(t);
  const done=add({key:'first'},'completed','preflight',r=>{
    r.workflow_result.deliveries.push({activity_key:'cleanup',outputs:{done:true}});
    const recovered=r.agent_process.run_review.issues[2];
    r.agent_process.run_review.issues=[{...recovered,activity_id:null},recovered,recovered];
  });
  const partial=add({key:'second'},'needs_review','preflight');
  const report=run([done,partial],true,[settle(done,'completed'),settle(partial,'blocked')]);
  assert.deepEqual(report.management['002'],[0,1]);
  assert.deepEqual(report.rows[0].recovered_issues,[
    {activity_id:null,category:'agent',issue_index:0},
    {activity_id:'preflight',category:'agent',issue_index:1},
    {activity_id:'preflight',category:'agent',issue_index:2}
  ]);
  assert.deepEqual(report.rows[0].issues,[]);
  assert.equal(report.rows[0].follow_up,'compare_only');
  assert.deepEqual(report.workflows[0].control_issues,[]);
  assert.deepEqual(report.rows[1].issues,[{activity_id:'preflight',category:'skill'}]);
  assert.deepEqual(report.rows[1].recovered_issues,[{activity_id:'preflight',category:'agent',issue_index:2}]);
  assert.equal(report.rows[1].follow_up,'read_originals');
  assert.deepEqual(report.cross_workflow,[]);
});
