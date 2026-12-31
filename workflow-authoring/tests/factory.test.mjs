import test from 'node:test';
import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {spawnSync} from 'node:child_process';
import {mkdtempSync,readFileSync,realpathSync,rmSync,symlinkSync,writeFileSync} from 'node:fs';
import {tmpdir} from 'node:os';
import {join} from 'node:path';
import {sample,anchor,trusted} from './assessment.mjs';
import {comparison,execution,fixedSegment} from './metering.mjs';

const old = {entry:'collection',version:'1',revision:'a'.repeat(40)};
const next = {...old,version:'2',revision:'b'.repeat(40)};
const target = '102.collection';
const at = Date.now()-30000;

function cli(t) {
  const dir = mkdtempSync(join(tmpdir(),'工厂 #'));
  t.after(()=>rmSync(dir,{recursive:true,force:true}));
  for (const name of ['workflow-authoring','workflow-improvement','workflow-verification','activity-authoring'])
    symlinkSync(join(import.meta.dirname,'../..',name),join(dir,name),'dir');
  return (command,request,code=0,source,pin,args=source?['--original','trusted']:[])=>{
    const env = {HOME:dir};
    const argv = ['--preserve-symlinks-main','workflow-authoring/scripts/factory.mjs',command];
    if (request!==undefined) {
      writeFileSync(join(dir,'request'),typeof request==='string'?request:JSON.stringify(request));
      argv.push('request');
    }
    if (source) {
      const bytes = JSON.stringify(trusted(source));
      writeFileSync(join(dir,'trusted'),bytes);
      if (source.plan) env.CECELIA_REQUIREMENTS_SHA256 = anchor(source);
      env.CECELIA_VERIFIER_SHA256 = pin ?? createHash('sha256').update(bytes).digest('hex');
    }
    const result = spawnSync(process.execPath,[...argv,...args],{cwd:dir,env,encoding:'utf8'});
    assert.equal(result.status,code,result.stderr+result.stdout);
    return JSON.parse(result.stdout);
  };
}

test('七个研发入口共用场景表和工厂，单次交件核验不选路',()=>{
  const entries = ['workflow-authoring','activity-authoring','skill-creator','workflow-improvement',
    'skill-evaluator','workflow-verification','run-verify'];
  for (const name of entries) {
    const entry = new URL(`../../${name}/SKILL.md`,import.meta.url);
    const body = readFileSync(entry,'utf8');
    const link = body.match(/\[研发场景\]\(([^/:\s][^)]*#研发场景)\)/);
    assert.ok(link,name);
    const guide = new URL(link[1],entry);
    assert.equal(guide.href,new URL('../cycle.md#研发场景',import.meta.url).href,name);
    assert.doesNotMatch(body,/^\s*\|.*\|\s*(?:选路|01[–-]04 create)\s*\|/m,name);
    if (name==='workflow-verification' || name==='run-verify')
      assert.match(body,/核验一次交件[^。\n]*不启动研发/,name);
    const section = readFileSync(guide,'utf8').split(/^## 研发场景$/m)[1]?.split(/^## /m)[0];
    assert.match(section,/单次交件核验[^。\n]*不走研发/,name);
    const command = section?.match(/^node (\S*factory\.mjs) list$/m);
    assert.ok(command,name);
    assert.equal(realpathSync(new URL(command[1],guide)),realpathSync(new URL('../scripts/factory.mjs',import.meta.url)),name);
  }
});

test('独立逐项核对 34 个场景与可执行计划',t=>{
  const cliRun = cli(t);
  const list = cliRun('list');
  const groups = [
    ['create','创建'],['evaluate','评估'],['improve','优化'],['improve','故障修复'],
    ['deliver','发布或回滚'],['govern','退役']
  ];
  const expected = [
    ...groups.flatMap(([flow,name])=>['Workflow','Activity','Skill','Script'].map(kind=>[flow,name,kind])),
    ['monitor','定期质量巡检'],['monitor','失败案例'],['monitor','成功案例'],['govern','重复能力'],
    ['monitor','成本分析'],['monitor','脚本复用'],['govern','闲置清理'],['improve','用户纠正反馈'],
    ['evaluate','跨版本回归'],['evaluate','共享变更影响']
  ];
  assert.equal(list.length,34);
  for (const [i,[flow,name,kind=null]] of expected.entries()) {
    const scene = String(i+1).padStart(2,'0');
    const row = list[i];
    assert.deepEqual([row.scene,row.flow,row.kind],[scene,flow,kind]);
    assert.ok(row.name.includes(name));
    if (['create','improve'].includes(flow)) assert.equal(row.endpoint,'按原单授权继续');
    assert.ok(row.steps.length>1 && [...row.steps,row.endpoint,row.failure,row.version].every(v=>typeof v==='string' && v.trim()));
    const request = {scene,target,...(flow==='deliver' && {direction:i%2?'publish':'rollback'})};
    assert.deepEqual(cliRun('plan',request),{...row,...request});
  }
});

test('拒绝缺项、多义场景、多余字段、错误方向和不适用参数',t=>{
  const run = cli(t);
  const request = {scene:'06',target};
  for (const bad of [null,{},...['6','00','35',6,['06'],'004'].map(scene=>({scene,target})),
    {...request,target:' '},{...request,kind:'Activity'},{...request,data:{}},{...request,direction:'publish'},
    {scene:'17',target},{scene:'17',target,direction:'both'},
    '{"scene":"05","sc\\u0065ne":"06","target":"对象"}']) {
    assert.equal(run('plan',bad,1).status,'invalid');
  }
  assert.equal(run('run',request,1).status,'invalid');
  assert.equal(run('list',request,1).status,'invalid');
  assert.equal(run('run',{scene:'25',target,data:{}},1,{}).status,'invalid');
});

test('创建、评估、优化沿用真实 001、002、003 和独立评分摘要',t=>{
  const run = cli(t);
  const data = sample('Activity',old,at);
  const created = {...data,change:{pin:old,ref:'隔离稿',at:at-1}};
  const create = run('run',{scene:'02',target,data:created},0,created);
  assert.equal(create.status,'verified');
  assert.equal(create.owner_action,'continue_if_authorized');
  const req = {scene:'06',target,data};
  const evaluation = run('run',req,0,data);
  assert.equal(evaluation.status,'evaluated');
  assert.equal(evaluation.owner_action,'report');
  assert.equal(run('run',{...req,authorized:true},1,data).status,'invalid');
  assert.equal(run('run',{...req,scene:'10'},0,data).status,'ready_for_revision');
  assert.equal(run('run',req,1).status,'invalid');
  assert.match(run('run',req,1,data,'0'.repeat(64)).reason,/摘要/);
  assert.match(run('run',req,1,sample('Script',old,at)).reason,/原件/);
  for (const bad of [{...req,scene:'07'},{...req,target:'其他'},{...req,scene:'02'},{...req,data:created}])
    assert.equal(run('run',bad,1,bad.data).status,'invalid');
});

test('故障与用户纠正原件不可互换，共享变更须有使用方',t=>{
  const run = cli(t);
  for (const [scene,source,wrong] of [['14','incident','32'],['32','user','14']]) {
    const feedback = {target,base:old.version,ref:'反馈原件',source_id:'来源编号',source,feedback:'输出错误'};
    const data = sample('Activity',old,at,{feedback});
    assert.equal(run('run',{scene,target,data},source==='user'?1:0,data).status,source==='user'?'invalid':'ready_for_revision');
    assert.equal(run('run',{scene:wrong,target,data},1,data).status,'invalid');
    for (const key of ['ref','target','base']) {
      const missing = structuredClone(data);
      delete missing.plan.feedback[key];
      assert.equal(run('run',{scene,target,data:missing},1,missing).status,'invalid');
    }
  }
  for (const workflows of [[],['102']]) {
    const data = sample('Activity',old,at,{workflows});
    const result = run('run',{scene:'34',target,data},workflows.length?0:1,data);
    assert.equal(result.status,workflows.length?'evaluated':'invalid');
  }
});

test('跨版本复核只读，保留缺陷和失效状态',t=>{
  const run = cli(t);
  const before = sample('Activity',old,at);
  const receipt = run('run',{scene:'06',target,data:before},0,before);
  assert.equal(run('run',{scene:'33',target,data:before},1,before).status,'invalid');
  const changed = Date.now();
  const data = sample('Activity',next,changed+1);
  data.baseline = {...before,receipt};
  data.change = {at:changed,ref:'隔离修订',pin:next};
  const request = {scene:'33',target,data};
  const report = run('run',request,0,data);
  assert.equal(report.before,receipt.evidence);
  assert.equal(report.status,'evaluated');
  assert.equal(report.owner_action,'report');
  assert.equal(report.applied,false);
  assert.equal(report.formal_release,false);
  data.packets[0].readback.output.results.normal = false;
  const findings = run('run',request,1,data);
  assert.equal(findings.status,'findings');
  assert.equal(findings.owner_action,'report');
  receipt.evidence = '失效';
  assert.equal(run('run',request,1,data).status,'invalid');
});

function handoff(t,request,context,original_goal) {
  const dir = mkdtempSync(join(tmpdir(),'交接'));
  t.after(()=>rmSync(dir,{recursive:true,force:true}));
  writeFileSync(join(dir,'order'),JSON.stringify(request));
  writeFileSync(join(dir,'archive'),JSON.stringify({finding:request.findings,context,original_goal}));
  const ticket = spawnSync(process.execPath,[join(import.meta.dirname,'../../workflow-improvement/scripts/local.mjs'),
    'handoff','order','archive'],{cwd:dir,encoding:'utf8'});
  assert.equal(ticket.status,0,ticket.stdout+ticket.stderr);
  return JSON.parse(ticket.stdout);
}

test('003 普通首例留痕后按原修复单复测，缺 004 退修，修复通过也不投产',t=>{
  const run = cli(t);
  const request = {scene:'13',target:'102'};
  const feedback = {target:request.target,base:old.version,category:'取链缺证',source:'incident',
    ref:'核验原件',source_id:'事件一',feedback:'进入分享面板后才发现缺少取链依据'};

  const ticket = handoff(t,{target:request.target,base:old.version,owner:'维护人',supervisor:'监督者',findings:[feedback]});
  assert.equal(ticket.status,'recorded');
  assert.equal(ticket.owner_action,'check_original_goal');
  assert.deepEqual(ticket.sources,[{ref:feedback.ref,source_id:feedback.source_id}]);

  const goal = {...request,task_id:'62de1710-58d4-40d6-8130-c44ae9ad32ec',owner:'维护人',base:old.version};
  const bound = handoff(t,{target:request.target,base:old.version,owner:goal.owner,supervisor:'监督者',
    findings:[feedback],original_goal:goal},undefined,structuredClone(goal));
  assert.equal(bound.status,'resume_original_plan');
  assert.equal(bound.owner_action,'revise_and_retest');
  const {scene,target,task_id,owner} = bound.original_goal;
  const fields = {id:task_id,owner,feedback:bound.feedback,scope:'在领设备前核对取链依据'};
  const initial = sample('Workflow',old,at,fields);
  initial.packets[1].readback.output.results.wrong = false;
  const receipt = run('run',{scene,target,data:initial},0,initial);
  assert.equal(receipt.status,'ready_for_revision');
  assert.deepEqual(receipt.findings,[{workflow_id:request.target,key:'wrong'}]);
  function revise(pin,time,ref) {
    return {...sample('Workflow',pin,time+1,fields),baseline:{...initial,receipt},change:{pin,at:time,ref}};
  }
  const swapped = revise(next,receipt.at+1,'改用普通优化');
  assert.equal(run('run',{...request,scene:'09',data:swapped},1,swapped).status,'invalid');
  let result = receipt;
  const tried = [];
  while (result.owner_action==='revise_and_retest') {
    assert.ok(tried.length<2,'同一缺口未消除');
    const retry = result.retry;
    assert.deepEqual(retry,request);
    const pin = tried.length ? {...next,version:'3',revision:'c'.repeat(40)} : next;
    const attempt = revise(pin,result.at+1,'修订'+pin.version);
    if (!tried.length) delete attempt.packets[1].readback.output.verification_trace;
    result = run('run',{...retry,data:attempt},tried.length ? 0 : 1,attempt);
    tried.push(result.status);
    if (tried.length===1) assert.deepEqual(result.findings,[{workflow_id:request.target,key:'verification_trace'}]);
  }
  assert.deepEqual(tried,['findings','verified']);
  assert.equal(result.retry,undefined);
  assert.equal(result.before,receipt.evidence);
  assert.deepEqual(result.plan.feedback,feedback);
  assert.equal(result.status,'verified');
  assert.equal(result.owner_action,'continue_if_authorized');
  assert.equal(result.applied,false);
  assert.equal(result.formal_release,false);
});

test('用户纠正可沿用原交接，反馈必须能在交接中找到同一来源',t=>{
  const run = cli(t);
  const context = {target,base:old.version,workflow_id:'662a3820-72d9-4141-ac6c-dce67dfc7864',expected_version:'1.0.0'};
  const feedback = {target,base:old.version,category:'错单',source:'user',ref:'独立反馈',source_id:'事件一',feedback:'录音错误'};
  const findings = [feedback];
  const request = {target,base:old.version,owner:'维护人',supervisor:'监督者',scope:'录音',retest:'录音正确',
    route:'001',decision:{actor:'主理人',basis:'工作流偏离',first:'workflow',context},findings};
  const data = sample('Workflow',old,at,{target,scope:request.scope,workflows:[context.workflow_id],
    feedback,handoff:handoff(t,request,context)});
  const input = {scene:'32',target,data};
  assert.equal(run('run',input,0,data).status,'ready_for_revision');
  feedback.target = '其他目标';
  assert.equal(run('run',input,1,data).status,'invalid');
  feedback.target = target;
  feedback.source_id = '事件二';
  assert.equal(run('run',input,1,data).status,'invalid');
});

test('用户纠正交接可只读评估，不能凭单版评估进入发布核验',async t=>{
  const {release}=await import('./release.mjs');
  const run=cli(t);
  const endpoint='isolated/runner';
  const assessment=release('662a3820-72d9-4141-ac6c-dce67dfc7864',at,endpoint,'Workflow');
  const {plan,pin:{version:base}}=assessment;
  const {target,owner,scope}=plan;
  const context={target,base,workflow_id:target,expected_version:base};
  const feedback={target,base,category:'错单',source:'user',ref:'反馈',source_id:'纠正单',feedback:'合并错误'};
  plan.handoff=handoff(t,{target,base,owner,scope,supervisor:'监督者',retest:'不再错单',route:'001',
    decision:{actor:'主理人',basis:'工作流偏离',first:'workflow',context},findings:[feedback]},context);
  const observed={target,endpoint,version:base,ref:'snapshot'};
  const data={assessment,from:'0.9.0',to:base,endpoint,observed};
  for (const value of [feedback,undefined]) {
    plan.feedback=value;
    assert.equal(run('run',{scene:'05',target,data:assessment},0,assessment).status,'evaluated');
    const result=run('run',{scene:'17',target,data,direction:'publish'},1,assessment);
    assert.equal(result.status,'needs_evidence');
    assert.ok(result.missing.includes('assessment.baseline'));
  }
});

test('四类对象逐项运行创建、评估、优化与故障修复',t=>{
  const run = cli(t);
  for (const [i,kind] of ['Workflow','Activity','Skill','Script'].entries()) {
    for (const [offset,status] of [[1,'verified'],[5,'evaluated'],[9,'ready_for_revision'],[13,'ready_for_revision']]) {
      const scene = String(i+offset).padStart(2,'0');
      const fields = offset===13 ? {feedback:{target:kind==='Workflow'?'102':target,base:old.version,source:'incident',ref:'原件',source_id:'故障单',feedback:'未识别'}} : {};
      const data = sample(kind,old,at,fields);
      if (offset===1) data.change = {pin:old,ref:'隔离稿',at:at-1};
      assert.equal(run('run',{scene,target:data.plan.target,data},0,data).status,status,scene);
    }
  }
});

test('11 在原计划复评 Skill，行为通过不派发登记或发布',t=>{
  const run = cli(t);
  const fields = {target:'订单整理',workflows:['订单归档'],scope:'澄清触发说明'};
  const request = {scene:'11',target:fields.target};
  const initial = sample('Skill',old,at,fields);
  const receipt = run('run',{...request,data:initial},0,initial);
  assert.equal(receipt.status,'ready_for_revision');
  assert.deepEqual(receipt.retry,request);
  const changed = receipt.at+1;
  const data = {...sample('Skill',next,changed+1,fields),baseline:{...initial,receipt},
    change:{pin:next,at:changed,ref:'说明修订'}};
  const result = run('run',{...receipt.retry,data},0,data);
  assert.equal(result.status,'verified');
  assert.equal(result.verified_scope,'behavior');
  assert.equal(result.before,receipt.evidence);
  assert.equal(result.delivery,undefined);
  assert.equal(result.formal_release,false);
  assert.equal(result.applied,false);
  const endpoint = '隔离端';
  const observed = {target:fields.target,endpoint,version:next.version,ref:'目标端读回'};
  const publish = run('run',{scene:'19',target:fields.target,direction:'publish',
    data:{from:old.version,to:next.version,endpoint,observed,assessment:data}},1,data);
  assert.deepEqual(publish.missing,['assessment']);
  assert.equal(publish.owner_action,'repair_evidence_and_recheck');
  assert.equal(publish.formal_release,false);
});

const goal = {token_reduction_pct:95};
const order = {scene:'10',target:'read',goal};

test('003 冻结整单降本目标，拒绝歧义和不适用场景',t=>{
  const run = cli(t);
  assert.deepEqual(run('plan',order).goal,goal);
  for (const bad of [null,{}, {...goal,other:1}, ...[0,100,95.1,'95'].map(token_reduction_pct=>({token_reduction_pct}))])
    assert.equal(run('plan',{...order,goal:bad},1).status,'invalid');
  assert.equal(run('plan',{...order,scene:'06'},1).status,'invalid');
});

test('003 行为通过只覆盖行为，不能替代整单降本，缺独立原件指明补证动作',t=>{
  const run = cli(t);
  const initial = sample('Activity',old,at,{target:'read'});
  const request = {scene:'10',target:'read'};
  const receipt = run('run',{...request,data:initial},0,initial);
  const changed = receipt.at+1;
  const data = {...sample('Activity',next,changed+1,{target:'read'}),
    baseline:{...initial,receipt},change:{pin:next,ref:'修订',at:changed}};
  const result = run('run',{...request,data},0,data);
  assert.equal(result.status,'verified');
  assert.equal(result.verified_scope,'behavior');
  for (const source of [data,undefined]) {
    const rejected = run('run',{...order,data},1,source);
    assert.equal(rejected.status,'invalid');
    assert.equal(rejected.owner_action,'repair_evidence_and_recheck');
  }
});

function measured(pin,time,input) {
  const inventory = JSON.parse(readFileSync(new URL('./audit.json',import.meta.url)));
  const row = inventory.runs[0];
  row.environment = 'isolated';
  row.trigger = inventory.triggers[0].id = 'run/'+pin.version;
  row.ref = row.activity_receipt.run = row.trigger+'/run';
  row.readback = row.trigger+'/readback';
  row.activity_receipt.ref = row.trigger+'/activity';
  const cost = comparison(row);
  cost.orders[1].charges[0].input = input;
  Object.assign(cost,{kind:'Activity',target:'read',candidate_pin:pin});
  if (pin===next) cost.baseline_pin = old;
  const log = execution(cost);
  fixedSegment(cost,log);
  const data = sample('Activity',pin,time,{target:'read',workflows:['collect'],purpose:'cost',
    batch:cost.workload,contract:cost.quality,...goal});
  return {...data,inventory:{...inventory,costs:[cost],execution:[log]}};
}

test('003 删目标、改低目标、缺整单账或替换原件均须补证复验',t=>{
  const run = cli(t);
  const data = measured(old,at,10);
  const missing = {...data,inventory:undefined};
  const lowered = {token_reduction_pct:90};
  const altered = structuredClone(data);
  Object.assign(altered.plan,lowered);
  Object.assign(altered.inventory.costs[0],lowered);
  Object.assign(altered.inventory.execution[0],lowered);
  for (const [request,source] of [[{...order,goal:undefined,data},data],[{...order,goal:lowered,data},data],
    [{...order,data:missing},missing],[{...order,data:altered},altered],[{...order,goal:lowered,data:altered},data],
    [{...order,data},undefined]]) {
    const rejected = run('run',request,1,source);
    assert.equal(rejected.status,'invalid');
    assert.equal(rejected.owner_action,'repair_evidence_and_recheck');
  }
});

test('003 整单降本未达标退修复验，恰达 95% 才按授权接续',t=>{
  const run = cli(t);
  const initial = measured(old,at,10);
  const receipt = run('run',{...order,data:initial},0,initial);
  assert.equal(receipt.status,'ready_for_revision');
  const changed = receipt.at+1;
  for (const input of [2,1]) {
    const data = {...measured(next,changed+1,input),baseline:{...initial,receipt},change:{pin:next,ref:'修订',at:changed}};
    const result = run('run',{...order,data},input-1,data);
    if (input===2) {
      assert.equal(result.status,'findings');
      assert.deepEqual(result.retry,order);
      assert.deepEqual(result.findings,[{workflow_id:'collect',key:'token_reduction'}]);
      assert.equal(result.owner_action,'revise_and_retest');
    } else {
      assert.equal(result.status,'verified');
      assert.equal(result.verified_scope,'cost');
      assert.deepEqual(result.goal,goal);
      assert.equal(result.costs[0].reduction_bps,'9500');
      assert.equal(result.owner_action,'continue_if_authorized');
    }
  }
});

test('003 保留发布范围内的整单目标，不能改低指标或退回行为评估', async t=>{
  const {release}=await import('./release.mjs');
  const run=cli(t);
  const data=release('101',Date.now()-30000,'isolated/runner','Workflow');
  const request={scene:'09',target:'101',goal,data};
  const before=run('run',request,0,data);
  assert.equal(before.status,'ready_for_revision');
  assert.deepEqual(before.retry.goal,goal);
  for(const value of [undefined,{token_reduction_pct:90}])
    assert.equal(run('run',{...request,goal:value},1,data).status,'invalid');
});
