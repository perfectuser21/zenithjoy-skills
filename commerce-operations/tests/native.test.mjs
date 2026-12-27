import test from 'node:test';
import assert from 'node:assert/strict';
import {mkdtempSync, mkdirSync, writeFileSync, rmSync, symlinkSync, linkSync} from 'node:fs';
import {tmpdir} from 'node:os';
import {join} from 'node:path';
import {randomUUID} from 'node:crypto';
import {verifyWorkflowDelivery} from '../scripts/verify-native.mjs';

const recovered = {activity_id:null,category:'workflow',recovered:true,lesson:'首次读回缺项，补齐后重新比对一致'};
const suggestion = '交件前逐项比对快照字段，用缺项样例复测';

function fixture(t) {
  const runDir = mkdtempSync(join(tmpdir(), 'audit-'));
  t.after(() => rmSync(runDir, {recursive:true, force:true}));
  const root = join(runDir, 'workflow-agent');
  const workspace = join(root, 'workspace');
  mkdirSync(workspace, {recursive:true});
  const ids = {task_id:randomUUID(), run_id:randomUUID()};
  const before = {at:'2026-04-03T09:30:00+08:00', pages:3, total:24, unique:23, pending:4, rejected:1};
  const after = {at:'2026-04-03T10:00:00+08:00', pages:4, total:32, unique:30, pending:1, rejected:2};
  const data = {parent_task_id:randomUUID(), account:'0042', plan:'0890', question:'audit_change', before, after};
  const run = {...ids, input:{label:JSON.stringify(data)}};
  const delta = {pages:1,total:8,unique:7,pending:-3,rejected:1};
  const limits = {pending_review:1, unproven:['item_review','removal','addition','vacancy']};
  const names = ['scope','compare','verification','handoff','inbox'];
  const result = {...ids,status:'completed',summary:'aggregate_only',evidence:names.map(name=>({ref:name+'.json'}))};
  const files = {
    scope:{...ids,...data}, compare:{...ids,delta}, verification:{...ids,...limits},
    handoff:{...ids,parent_task_id:data.parent_task_id,ref:'inbox.json'},
    inbox:{...ids,...data,delta,...limits,mode:'audit_only'},
    'run-review':{...ids,goal_met:true,issues:[],suggestion:'暂无建议'},
    'workflow-result':result
  };
  const write = (name,value) => writeFileSync(join(workspace,name+'.json'),JSON.stringify(value));
  for (const [name,value] of Object.entries(files)) write(name,value);
  const thread_id = randomUUID();
  writeFileSync(join(root,'thread.json'),JSON.stringify({...ids,thread_id}));
  const events = [{type:'thread.started',thread_id},
    ...Array.from({length:8},(_,id)=>({type:'item.completed',thread_id,item:{type:'mcpToolCall',id:String(id)}})),
    {type:'turn.completed',thread_id}];
  const log = () => writeFileSync(join(root,'native.jsonl'),events.map(e=>JSON.stringify(e)).join('\n'));
  log();
  return {runDir,run,result,data,files,write,workspace,events,log,verify:()=>verifyWorkflowDelivery({run,runDir,result})};
}

test('不同页数、前导零和负变化，读回五份原件', async t => {
  const f = fixture(t);
  assert.deepEqual(await f.verify(), {verified:true,evidence:f.result.evidence});
});

test('即使同步伪造原件也不能改变冻结结论',async t=>{
  const f=fixture(t);
  for(const [name,value] of Object.entries(f.files)){
    for(const patch of [{task_id:randomUUID()},{run_id:randomUUID()},{publish:true}]){
      f.write(name,{...value,...patch});
      assert.deepEqual(await f.verify(),{verified:false},name);
    }
    f.write(name,value);
  }
  f.files.compare.delta.pending=0;
  for(const name of ['compare','inbox']) f.write(name,f.files[name]);
  assert.equal((await f.verify()).verified,false);
});

test('输入不完整、越界、异日或包含指令',async t=>{
  const f=fixture(t);
  for(const patch of [{pages:0},{total:29},{pending:29},{unique:30.5},{rejected:undefined},
    {at:'2026-04-04T10:00:00+08:00'},{at:f.data.before.at},{at:'2026-04-03T11:00:00Z'}]){
    const data={...f.data,after:{...f.data.after,...patch}};
    f.run.input.label=JSON.stringify(data);
    for(const name of ['scope','inbox']) f.write(name,{...f.files[name],...data});
    assert.equal((await f.verify()).verified,false);
  }
  for(const label of ['{',f.data,JSON.stringify({...f.data,question:'publish'}),JSON.stringify({...f.data,plan:890})]){
    f.run.input.label=label;
    assert.equal((await f.verify()).verified,false);
  }
});

test('拒绝漏报、子线程和错误终点',async t=>{
  const f=fixture(t);
  f.result.summary='published';
  f.write('workflow-result',f.result);
  assert.equal((await f.verify()).verified,false);
  f.result.summary='aggregate_only';
  f.write('workflow-result',f.result);
  f.events.splice(1,0,{type:'item.completed',thread_id:f.events[0].thread_id,item:{type:'collab_tool_call'}});
  f.log();
  assert.equal((await f.verify()).verified,false);
  f.events.splice(1,2);
  f.log();
  assert.equal((await f.verify()).verified,false);
  f.events.unshift({type:'thread.started',thread_id:randomUUID()});
  f.log();
  assert.equal((await f.verify()).verified,false);
});

test('拒绝缺件、链接及重复键',async t=>{
  const f=fixture(t);
  const file=join(f.workspace,'scope.json');
  const source=join(f.workspace,'copy');
  writeFileSync(source,JSON.stringify(f.files.scope));
  rmSync(file);
  assert.equal((await f.verify()).verified,false);
  for(const link of [linkSync,symlinkSync]){
    link(source,file);
    assert.equal((await f.verify()).verified,false);
    rmSync(file);
  }
  writeFileSync(file,'{"plan":"9999",'+JSON.stringify(f.files.scope).slice(1));
  assert.equal((await f.verify()).verified,false);
});

test('主机注入与身份、交件边界',async t=>{
  const f=fixture(t);
  f.run.input.run_tag=f.run.run_id;
  f.run.input.__run_insights={sample_size:2};
  f.run.contract={activities:['scope','compare','verification','handoff'].map(key=>({key}))};
  assert.equal((await f.verify()).verified,true);
  f.run.input.run_tag=randomUUID();
  assert.equal((await f.verify()).verified,false);
  f.run.input.run_tag=f.run.run_id;
  f.write('verification',{...f.files.verification,unproven:[]});
  assert.equal((await f.verify()).verified,false);
  f.write('verification',f.files.verification);
  f.write('inbox',{...f.files.inbox,parent_task_id:randomUUID()});
  assert.equal((await f.verify()).verified,false);
  f.write('inbox',f.files.inbox);
  f.result.evidence.pop();
  f.write('workflow-result',f.result);
  assert.equal((await f.verify()).verified,false);
});

const brain = process.env.COMMERCE_BRAIN_SOURCE;
test('宿主离线加载与复盘、回执校验',{skip:!brain},async t=>{
  const {createHash}=await import('node:crypto');
  const {readFileSync,realpathSync}=await import('node:fs');
  const {fileURLToPath}=await import('node:url');
  const {runWorkflowVerifier}=await import(join(brain,'scripts/commander-workflow/workflow-verifier.mjs'));
  const {readWorkflowResult,readRunReview}=await import(join(brain,'scripts/commander-workflow/workflow-result.mjs'));
  const {validWorkflowResult}=await import(join(brain,'src/workflow-foundation/workflow-result.js'));
  const {runDir,run,result,files,write}=fixture(t);
  Object.assign(files['run-review'],{issues:[recovered],suggestion});
  write('run-review',files['run-review']);
  run.input.run_tag=run.run_id;
  run.contract={activities:['scope','compare','verification','handoff'].map(key=>({key}))};
  assert.deepEqual(readWorkflowResult(runDir),result);
  assert.deepEqual(readRunReview(runDir,run),files['run-review']);
  assert.ok(validWorkflowResult(result,run));
  const cwd=realpathSync(fileURLToPath(new URL('../',import.meta.url)));
  const entry='scripts/verify-native.mjs';
  const sha=createHash('sha256').update(readFileSync(join(cwd,entry))).digest('hex');
  const checked=await runWorkflowVerifier({entry,profile:{cwd,files:{[entry]:sha}},run,runDir,result,deadlineMs:Date.now()+10000});
  assert.deepEqual(checked,{verified:true,evidence:result.evidence});
});

test('同量快照只显示待核增加，不能推出改审或空位',async t=>{
  const f=fixture(t);
  const counts={pages:50,total:498,unique:498,rejected:21};
  Object.assign(f.data.before,counts,{pending:0});
  Object.assign(f.data.after,counts,{pending:10});
  f.run.input.label=JSON.stringify(f.data);
  Object.assign(f.files.compare.delta,{pages:0,total:0,unique:0,pending:10,rejected:0});
  f.files.verification.pending_review=f.files.inbox.pending_review=10;
  for(const name of ['scope','compare','verification','inbox']) f.write(name,f.files[name]);
  assert.equal((await f.verify()).verified,true);
  for(const name of ['verification','inbox']) f.write(name,{...f.files[name],pending_review:0});
  assert.equal((await f.verify()).verified,false);
});

test('成功交件允许真实建议和已恢复问题，仍须核实原件',async t=>{
  const f=fixture(t);
  const review={...f.files['run-review'],suggestion};
  for(const issues of [[],[recovered],[{...recovered,activity_id:'compare'}]]){
    f.write('run-review',{...review,issues});
    assert.deepEqual(await f.verify(),{verified:true,evidence:f.result.evidence});
  }
  f.write('compare',{...f.files.compare,delta:{}});
  assert.equal((await f.verify()).verified,false);
});

test('复盘逐项检查宿主边界，拒绝未恢复、未达成和不安全文本',async t=>{
  const f=fixture(t);
  const issues=['platform','agent','workflow','skill','infrastructure','provider','data','unknown']
    .map(category=>({...recovered,category,lesson:'字'.repeat(240)}));
  const review={...f.files['run-review'],issues,suggestion:'字'.repeat(480)};
  f.write('run-review',review);
  assert.equal((await f.verify()).verified,true);
  for(const patch of [
    {goal_met:false},{goal_met:null},{goal_met:1},{issues:null},{issues:[...issues,recovered]},
    ...['','  ',42,'字'.repeat(481),'两\n行','https://example.org','账号：测试'].map(suggestion=>({suggestion})),
    ...[{recovered:false},{recovered:1},{category:'other'},{activity_id:'inbox'},{extra:true},
      {lesson:''},{lesson:'字'.repeat(241)},{lesson:'/tmp/log'},{lesson:'1234567890'}]
      .map(change=>({issues:[recovered,{...recovered,...change}]}))
  ]){
    f.write('run-review',{...review,...patch});
    assert.equal((await f.verify()).verified,false,JSON.stringify(patch));
  }
});

test('同一线程允许首尾会话快照，仍须完整核对唯一的一轮执行', async t => {
  const f = fixture(t);
  const [start, ...calls] = f.events;
  const end = calls.pop();
  const snapshot = {type:'session.snapshot', thread_id:start.thread_id};
  const goal = {type:'goal.updated', thread_id:start.thread_id};
  const check = async (events, expected) => {
    f.events.splice(0, f.events.length, ...events);
    f.log();
    assert.equal((await f.verify()).verified, expected);
  };
  await check([snapshot,start,goal,snapshot,...calls,snapshot,end,snapshot], true);
  const normal = [start,...calls,end];
  for (const events of [
    [{...snapshot,thread_id:randomUUID()},...normal],
    [...normal,{...snapshot,thread_id:randomUUID()}],
    [goal,...normal], [...normal,calls[0],snapshot],
    [start,...normal], [...normal,end], [start,...calls,snapshot],
    [snapshot,...calls,end], [snapshot], [start,...calls.slice(1),end,snapshot],
    [start,...calls,calls[0],end], [start,...calls,{...calls[0],item:{type:'webSearch'}},end],
  ]) await check(events, false);
});
