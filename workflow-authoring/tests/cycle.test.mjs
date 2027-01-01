import {release} from './release.mjs';
import {sample as assessment,verifierExport,anchor,trusted} from './assessment.mjs';
import {comparison,execution,fixedSegment} from './metering.mjs';
import {createHash} from 'node:crypto';
import test from 'node:test';
import assert from 'node:assert/strict';
import {spawnSync} from 'node:child_process';
import {cpSync,mkdtempSync,readFileSync,writeFileSync,rmSync} from 'node:fs';
import {tmpdir} from 'node:os';
import {join} from 'node:path';

const now = Date.now()-30000;
const old = {entry:'collection',version:'1',revision:'b'.repeat(40)};
const next = {...old,version:'2',revision:'a'.repeat(40)};

const sample = (kind='Activity',pin=old,at=now)=>assessment(kind,pin,at);

const sha = bytes=>createHash('sha256').update(bytes).digest('hex');

function cli(t) {
  const home = mkdtempSync(join(tmpdir(),'隔离管理 '));
  t.after(()=>rmSync(home,{recursive:true,force:true}));
  for (const name of ['workflow-authoring','workflow-improvement','workflow-verification','activity-authoring']) {
    cpSync(new URL('../../'+name,import.meta.url),join(home,name),{recursive:true});
  }
  return (op,data,source=data,code=0,bytes=JSON.stringify(trusted(source)),pin=sha(bytes))=>{
    writeFileSync(join(home,'data'),JSON.stringify(data));
    writeFileSync(join(home,'original'),bytes);
    const result = spawnSync(process.execPath,['workflow-authoring/scripts/cycle.mjs',op,'data','--original','original'],
      {encoding:'utf8',cwd:home,env:{HOME:home,CECELIA_REQUIREMENTS_SHA256:anchor(data),...(pin && {CECELIA_VERIFIER_SHA256:pin})}});
    assert.equal(result.status,code,result.stderr+result.stdout);
    assert.equal(readFileSync(join(home,'data'),'utf8'),JSON.stringify(data));
    const report = JSON.parse(result.stdout);
    assert.equal(report.applied,false);
    assert.equal(report.formal_release,false);
    return report;
  };
}

for (const kind of ['Workflow','Activity','Skill','Script']) {
  test(kind+' 创建、独立评估、改前复用与改后复评',t=>{
    const run = cli(t);
    const data = sample(kind);
    const created = {...data,change:{ref:'草稿',pin:old,at:now-1}};
    const creation = run('001',created);
    assert.equal(creation.status,'verified');
    if (kind==='Script') assert.equal(creation.author,'zj-skill-creator');
    assert.equal(creation.owner_action,'continue_if_authorized');
    const receipt = run('002',data);
    assert.equal(receipt.status,'evaluated');
    assert.equal(receipt.owner_action,'report');
    delete receipt.owner_action; // 旧版 002 回执
    assert.equal(run('003',data).status,'ready_for_revision');
    const at = Date.now();
    const after = sample(kind,next,at+1);
    after.baseline = {...data,receipt};
    after.change = {ref:'隔离改版',pin:next,at};
    assert.equal(run('003',after).status,'verified');
    if (kind==='Script') {
      const legacy = structuredClone(after);
      legacy.baseline.receipt.author = 'dev';
      assert.equal(run('003',legacy).author,'zj-skill-creator');
    } else {
      const wrong = structuredClone(after);
      wrong.baseline.receipt.author = 'dev';
      assert.match(run('003',wrong,wrong,1).reason,/基线回执不符/);
    }
    for (const edit of [
      x=>x.baseline.receipt.at=x.change.at, x=>x.baseline.receipt.evidence='伪造',
      x=>x.baseline.plan.target='别的对象', x=>x.baseline.pin.version='旧版',
      x=>x.change.at=x.packets[0].order.at, x=>x.packets[0].readback.output.results.extra=true, x=>x.packets[1].readback.output.results.normal=false
    ]) {
      const x = structuredClone(after);
      edit(x);
      run('003',x,x,1);
    }
  });
}

test('只评估则报告，创建和优化由原主继续，失败候选不替换基线',t=>{
  const run = cli(t);
  const data = sample();
  data.packets[0].readback.output.results.unseen=false;
  assert.equal(run('002',data,data,1).owner_action,'report');
  assert.equal(run('002',data,{},1).owner_action,'report');
  const draft = {...data,change:{ref:'草案',pin:old,at:now-1}};
  assert.equal(run('001',draft,draft,1).owner_action,'revise_and_retest');
  const incident = structuredClone(draft);
  incident.packets[0].readback.output.results.unseen=true;
  incident.plan.feedback={source:'incident',source_id:'故障单',ref:'故障原件',feedback:'输出不完整',
    target:incident.plan.target,base:'旧版'};
  assert.equal(run('001',incident,incident,1).status,'invalid');
  assert.equal(run('001',draft,{},1).owner_action,'repair_evidence_and_recheck');
  const receipt = run('003',data);
  assert.equal(receipt.owner_action,'revise_and_retest');
  for (const version of ['2','3','4']) {
    const pin = {...next,version,revision:version.repeat(40)};
    const at = Date.now();
    const candidate = sample('Activity',pin,at+1);
    candidate.baseline = {...data,receipt};
    candidate.change = {ref:'修订/'+version,pin,at};
    const pass = version==='4';
    candidate.packets[1].readback.output.results.unseen=pass;
    const result = run('003',candidate,candidate,pass?0:1);
    assert.equal(result.before,receipt.evidence);
    assert.equal(result.status,pass?'verified':'findings');
    assert.equal(result.owner_action,pass?'continue_if_authorized':'revise_and_retest');
    candidate.baseline.receipt = {...receipt,owner_action:'continue_if_authorized'};
    assert.equal(run('003',candidate,candidate,1).owner_action,'repair_evidence_and_recheck');
  }
});

test('102 评论采集不接受缺证、错版、过期、自验、漏回归或不合规成本',t=>{
  const run = cli(t);
  for (const change of [
    d=>d.packets.pop(), d=>d.pin={...old,version:'3'}, d=>d.packets[0].readback.at=1,
    d=>d.packets[0].readback.actor='评审', d=>d.plan.max_age_ms=10,
    d=>d.plan.purpose='cost', d=>d.plan.owner='评审'
  ]) {
    const d = sample();
    change(d);
    assert.equal(run('002',d,d,1).status,'invalid');
  }
  const d = sample();
  d.packets[1].readback.output.results.unseen=false;
  assert.equal(run('002',d,d,1).status,'findings');
  assert.equal(run('002',d,sample('Script'),1).status,'invalid');
  assert.equal(run('001',d,d,1).status,'invalid');
  const after = {...sample('Activity',next),change:{ref:'跳过基线',pin:next,at:now-1}};
  assert.equal(run('003',after,after,1).status,'invalid');
});

test('复用整单清单复算成本，拒绝挪用、涨价和漏记重试',t=>{
  const run = cli(t);
  const inventory = JSON.parse(readFileSync(new URL('./audit.json',import.meta.url)));
  const row = inventory.runs[0];
  row.environment = 'isolated';
  const meter = comparison(row);
  const data = assessment('Script',{entry:row.entry,version:row.version,revision:row.revision},now,{workflows:[row.workflow_id]});
  Object.assign(data.plan,{purpose:'cost',workflows:[row.workflow_id],batch:meter.workload,contract:meter.quality});
  Object.assign(meter,{target:data.plan.target,kind:'Script',candidate_pin:data.pin});
  data.inventory = {...inventory,costs:[meter],execution:[execution(meter)]};
  assert.equal(run('002',data).costs[0].reuse,'66');
  const missing = structuredClone(data);
  missing.plan.token_reduction_pct = 95;
  assert.match(run('002',missing,missing,1).reason,/整单成本与对象/);
  for (const edit of [m=>m.target='其他脚本',m=>m.orders[1].charges[0].input=1000,m=>m.orders[1].charges.pop()]) {
    const x = structuredClone(data);
    edit(x.inventory.costs[0]);
    assert.equal(run('002',x,x,1).status,'invalid');
  }
});

test('独立活动可直接评估，旧版真实失败允许进入提案，未修复不推进',t=>{
  const run = cli(t);
  const data = assessment('Activity',old,now,{workflows:[]});
  data.packets[0].readback.output.results.wrong=false;
  const receipt = run('002',data,data,1);
  assert.deepEqual(receipt.findings,[{workflow_id:null,key:'wrong'}]);
  const at = Date.now();
  const after = assessment('Activity',next,at+1,{workflows:[]});
  after.baseline = {...data,receipt};
  after.change = {ref:'修订',pin:next,at};
  assert.equal(run('003',after).status,'verified');
  after.packets[0].readback.output.results.wrong=false;
  assert.equal(run('003',after,after,1).status,'findings');
});

test('优化按旧版实跑均价比较，拒绝跨版复用流水',t=>{
  const run = cli(t);
  function measured(pin,at,trigger,input) {
    const inventory = JSON.parse(readFileSync(new URL('./audit.json',import.meta.url)));
    const row = inventory.runs[0];
    row.environment='isolated';
    row.trigger=inventory.triggers[0].id=trigger;
    row.ref=row.activity_receipt.run=trigger+'/run';
    row.readback=trigger+'/readback';
    row.activity_receipt.ref=trigger+'/activity';
    const meter=comparison(row);
    meter.orders[1].charges[0].input=input;
    const data=assessment('Activity',pin,at,{target:'read',workflows:['collect'],purpose:'cost',
      batch:meter.workload,contract:meter.quality});
    Object.assign(meter,{target:'read',kind:'Activity',candidate_pin:pin});
    if (pin===next) meter.baseline_pin=old;
    data.inventory={...inventory,costs:[meter],execution:[execution(meter)]};
    return data;
  }
  function targeted(pin,at,trigger,input) {
    const d=measured(pin,at,trigger,input);
    d.plan.token_reduction_pct=95;
    fixedSegment(d.inventory.costs[0],d.inventory.execution[0]);
    return d;
  }
  const original=targeted(old,now,'before',10);
  const before=run('003',original);
  assert.equal(before.status,'ready_for_revision');
  assert.deepEqual(before.findings,[{workflow_id:'collect',key:'token_reduction'}]);
  const changed=Date.now();
  for (const input of [2,1]) {
    const candidate=targeted(next,changed+1,'revised',input);
    candidate.change={ref:'改版',pin:next,at:changed};
    candidate.baseline={...original,receipt:before};
    const checked=run('003',candidate,candidate,input-1);
    if (input===2) assert.equal(checked.owner_action,'revise_and_retest');
    else assert.equal(checked.status,'verified');
  }
  const data=measured(old,now,'old',10);
  const receipt=run('003',data);
  const at=Date.now();
  for (const [trigger,input,code] of [['new',1,0],['old',1,1],['new',10,1],['new',30,1]]) {
    const after=measured(next,at+1,trigger,input);
    after.change={ref:'改版',pin:next,at};
    after.baseline={...data,receipt};
    const result=run('003',after,after,code);
    if (trigger==='old') assert.equal(result.owner_action,'repair_evidence_and_recheck');
    else if (code) {
      assert.equal(result.status,'findings');
      assert.deepEqual(result.findings,[{workflow_id:'collect',key:'reuse_cost'}]);
      assert.equal(result.owner_action,'revise_and_retest');
    } else assert.equal(result.status,'verified');
    if (!code) {
      for (const edit of [
        i=>i.costs[0].orders[1].charges[0].ref=data.inventory.costs[0].orders[4].charges[0].ref,
        i=>i.execution[0].orders[0].steps[0].call.output=data.inventory.execution[0].orders[0].steps[0].call.output
      ]) {
        const copy=structuredClone(after);
        edit(copy.inventory);
        assert.equal(run('003',copy,copy,1).status,'invalid');
      }
    }
  }
});

test('两个评估包一起改为通过，也不能替换核验者固定的失败评分',t=>{
  const run = cli(t);
  const draft = assessment('Activity',old,now,{workflows:['102','103']});
  draft.change={ref:'隔离创建',pin:old,at:now-1};
  draft.packets[2].delivery.output.results.unseen=false;
  const original = verifierExport(draft);
  const pin = sha(JSON.stringify(original));
  draft.packets[2].readback.output.results.unseen=true;
  original.assessment.packets[2].readback.output.results.unseen=true;
  const rejected = (bytes,hash)=>assert.equal(run('001',draft,null,1,bytes,hash).status,'invalid');
  rejected(JSON.stringify(original.assessment),pin);
  rejected(JSON.stringify(original),pin);
  rejected(JSON.stringify(original));
  original.grades[2].results.unseen=true;
  rejected(JSON.stringify(original),pin);
});

test('摘要绑定原始字节，评分原件逐次唯一对应，不依赖排列顺序',t=>{
  const run = cli(t);
  const data = sample();
  const source = verifierExport(data);
  source.grades.reverse();
  const bytes = JSON.stringify(source,null,2)+'\n';
  assert.equal(run('002',data,null,0,bytes).status,'evaluated');
  for (const pin of [null,'0'.repeat(64),sha(JSON.stringify(source))]) {
    assert.equal(run('002',data,null,1,bytes,pin).status,'invalid');
  }
  for (const edit of [
    x=>delete x.grades, x=>x.grades=[], x=>x.grades.pop(),
    x=>x.grades[1]=x.grades[0], x=>x.grades.push({...x.grades[0],run_id:'其他运行'}),
    x=>x.grades[0].actor='冒名', x=>x.grades[0].run_id='其他运行',
    x=>x.grades[0].grade_ref='其他原件', x=>x.grades[0].results={},
    x=>x.grades[0].results.wrong=false, x=>x.grades[0].results.extra=true,
    x=>x.grades[0].id='其他任务', x=>x.grades[0].phase='其他版本'
  ]) {
    const copy = structuredClone(source);
    edit(copy);
    assert.equal(run('002',data,null,1,JSON.stringify(copy)).status,'invalid');
  }
  assert.equal(run('002',data,null,1,JSON.stringify(data)).status,'invalid');
});

test('旧 003 回执仍须逐个核对基线的对象和多工作流评分',t=>{
  const run = cli(t);
  const fields = {workflows:['102','103']};
  const data = assessment('Activity',old,now,fields);
  const receipt = run('003',data);
  delete receipt.owner_action;
  const at = Date.now();
  const candidate = assessment('Activity',next,at+1,fields);
  candidate.change = {ref:'修订',pin:next,at};
  candidate.baseline = {...data,receipt};
  const source = verifierExport(candidate);
  assert.equal(run('003',candidate,null,0,JSON.stringify(source)).status,'verified');
  for (const i of [0,1,2,3,4,5]) {
    const copy = structuredClone(source);
    copy.grades[i].results.normal=false;
    assert.equal(run('003',candidate,null,1,JSON.stringify(copy)).status,'invalid');
  }
});

test('复用 004 原件须绑定摘要和实际评分，拒绝混用旧包或自行授权',t=>{
  const run = cli(t);
  const data = sample();
  data.change = {ref:'创建',pin:old,at:now-1};
  const bytes = JSON.stringify({verification:data});
  const verify = (source,pin)=>run('001',data,null,1,source,pin);
  for (const source of [{verification:data,...verifierExport(data)},{verification:data,grades:[]},
    {assessment:data},{verification:data,authorized:true}]) {
    assert.equal(verify(JSON.stringify(source)).status,'invalid');
  }
  assert.equal(verify(bytes,null).status,'invalid');
  assert.equal(verify(bytes+'\n',sha(bytes)).status,'invalid');
  for (const edit of [
    x=>x.authorized=true, x=>x.change.authorized=true, x=>x.plan.authorized=true,
    x=>delete x.packets[0].readback.output.grade_ref,
    x=>x.packets[1].readback.output.grade_ref=x.packets[0].readback.output.grade_ref,
    x=>x.packets[0].readback.actor=x.plan.owner,
    x=>delete x.packets[0].readback.output.results.wrong
  ]) {
    const x = structuredClone(data);
    edit(x);
    assert.equal(run('001',x,x,1).status,'invalid');
  }
  const failed = structuredClone(data);
  failed.packets[0].readback.output.results.normal = false;
  const original = JSON.stringify(trusted(failed));
  assert.equal(verify(original).status,'invalid');
  assert.equal(run('001',failed,null,1,original).status,'findings');
});

test('评分全绿也不能放行零次 004 调用，缺证可作 003 修订基线',t=>{
  const run = cli(t);
  const data = sample('Workflow');
  delete data.packets[1].readback.output.verification_trace;
  const receipt = run('003',data);
  assert.deepEqual(receipt.findings,[{workflow_id:'102',key:'verification_trace'}]);
  const draft = {...data,change:{ref:'草稿',pin:old,at:now-1}};
  assert.equal(run('001',draft,draft,1).status,'findings');
  assert.equal(run('002',data,data,1).status,'findings');
  const at = Date.now();
  const after = sample('Workflow',next,at+1);
  after.change = {ref:'修订',pin:next,at};
  after.baseline = {...data,receipt};
  assert.equal(run('003',after).status,'verified');
});

test('004 逐点复算动作前与各终点，拒绝空壳、错版、错单、补签与虚报 PASS',async t=>{
  const {runActivity} = await import('../../workflow-verification/scripts/local.mjs');
  const run = cli(t);
  const data = sample('Workflow');
  const trace = d=>d.packets[1].readback.output.verification_trace;
  for (const call of trace(data).calls) {
    const {order,delivery,readback} = call.packet;
    call.result = await runActivity({order:order.ref,delivery:delivery.ref,readback:readback.ref,review:''},
      async role=>call.packet[role]);
    assert.equal(call.result.verdict,'PASS');
  }
  trace(data).calls.reverse();
  assert.equal(run('002',data).status,'evaluated');
  for (const edit of [
    t=>t.calls=[],t=>t.calls.pop(),t=>t.calls.splice(1,1),t=>t.calls.shift(),
    t=>t.calls[1]=t.calls[0],t=>t.steps.pop(),t=>t.steps[1].end=false,
    t=>t.steps[0].action='read',t=>t.calls[2].at=t.steps[0].at,
    t=>t.calls[0].binding.version='0.1.0',t=>t.calls[0].binding.sha256='a'.repeat(64),
    t=>t.calls[0].packet.readback.output={错误:true},t=>t.calls[0].packet.readback.actor='维护人',
    t=>t.calls[0].result.evidence_sha256='0'.repeat(64),t=>t.calls[0].packet.order.id='其他单',
    t=>t.calls[0].packet.order.phase='2',t=>t.calls[0].packet.order.run_id='别的运行'
  ]) {
    const bad = structuredClone(data);
    edit(trace(bad));
    assert.equal(run('002',bad,bad,1).status,'findings',String(edit));
  }
  const reused = structuredClone(data);
  trace(reused).calls[0].packet.order.ref=trace(reused).calls[1].packet.order.ref;
  const call = trace(reused).calls[0];
  call.result = await runActivity({order:call.packet.order.ref,delivery:call.packet.delivery.ref,
    readback:call.packet.readback.ref,review:''},async role=>call.packet[role]);
  assert.equal(run('002',reused,reused,1).status,'invalid');
});

test('发布评估不能凭全绿行为、004 和计量通过未实装的整单',t=>{
  const run = cli(t);
  const data = release();
  delete data.plan.release;
  delete data.packets[1].readback.output.installation;
  const result = run('002',data,data,1);
  assert.deepEqual(result.findings,[{workflow_id:'101',key:'installation'}]);
});

for (const [name,id,key,edit] of [
  ['短链操作没有可用依据','101','operations',x=>x.operations={}],
  ['只读合同混入旧活动','104','bindings',x=>x.bindings.workflows['104']={activities:{send_dm:'operator',write_back:'operator'}}],
  ['独立授权缺采样窗口','105','window',x=>delete x.window],
  ['空输出收尾被消费者拒绝','101','closeout',x=>x.closeout.readback.status='rejected']
]) test('发布回放 '+id+' '+name,t=>{
  const run = cli(t);
  const data = release(id);
  edit(data.packets[1].readback.output.installation);
  const legacy = structuredClone(data);
  delete legacy.plan.release;
  assert.equal(run('002',legacy,legacy,1).status,'findings');
  assert.deepEqual(run('002',data,data,1).findings,[{workflow_id:id,key}]);
});

for (const [id,missing] of [
  ['104','record_read'],['104','action_reservation_read'],['105','capture_adb_original']
]) test('发布回放 '+id+' 缺少 '+missing,t=>{
  const data = release(id);
  delete data.packets[1].readback.output.installation.operations[missing];
  assert.deepEqual(cli(t)('002',data,data,1).findings,[{workflow_id:id,key:'operations'}]);
});

for (const id of ['104','105']) test('发布回放 '+id+' 只交泛读授权',t=>{
  const data = release(id);
  data.packets[1].readback.output.installation.operations={read:{granted:true,ref:'broker/read'}};
  assert.deepEqual(cli(t)('002',data,data,1).findings,[{workflow_id:id,key:'operations'}]);
});

test('发布回放 105 不将终点核验列为业务角色',t=>{
  const {roles} = cli(t)('002',release('105')).plan.release['105'];
  assert.ok(roles.review);
  assert.equal(Object.hasOwn(roles,'verify_final'),false);
});

test('发布实装证据逐单比对，默认角色可补位，核验不授权',t=>{
  const run = cli(t);
  for (const id of ['101','104','105']) {
    const data = release(id);
    if (id==='104') {
      const bindings = data.packets[1].readback.output.installation.bindings;
      bindings.default='operator';
      bindings.workflows[id]={agent:'general',activities:{preflight:'general'}};
      data.inventory.execution[0].bindings=structuredClone(bindings);
    }
    const result = run('002',data);
    assert.equal(result.status,'evaluated');
    assert.equal(result.plan.purpose,'release');
    assert.equal(result.plan.environment,'isolated');
    data.change={ref:'创建',pin:data.pin,at:data.packets[0].order.at-1};
    assert.equal(run('001',data).status,'verified');
    delete data.packets[1].readback.output.installation;
    assert.equal(run('001',data,data,1).status,'findings');
    delete data.change;
    const before = run('003',data);
    assert.equal(before.status,'ready_for_revision');
    assert.deepEqual(before.findings,[{workflow_id:id,key:'installation'}]);
  }
});

test('拒绝模拟、自报、错单错版、过期、错绑、窗口漂移和收尾原件被替换',t=>{
  const run = cli(t);
  for (const [key,edits] of Object.entries({
    installation:[x=>x.source='simulation',x=>x.environment='live',x=>x.ref='',x=>x.at--,
      x=>x.run_id='other',x=>x.workflow_id='101',x=>x.endpoint='other',x=>x.pin={...x.pin,version:'other'},
      x=>x.input_sha256='f'.repeat(64)],
    operations:[x=>x.operations.capture_adb_original=true,x=>x.operations.capture_adb_original=''],
    bindings:[x=>x.bindings.workflows['105']={activities:{read:'operator'}},x=>delete x.bindings],
    window:[x=>x.window.revoked=true,x=>x.window.granted=false,x=>x.window.status='denied',x=>x.window.start++,x=>x.window.end--,x=>x.window.valid_until=x.at-1,x=>x.window.valid_until=x.at+1000],
    closeout:[x=>x.closeout.consumer='other',x=>x.closeout.receipt.output=['other'],
      x=>x.closeout.readback={accepted:true},x=>delete x.closeout]
  })) for (const edit of edits) {
    const data = release('105');
    edit(data.packets[1].readback.output.installation);
    assert.deepEqual(run('002',data,data,1).findings,[{workflow_id:'105',key}],String(edit));
  }
});

test('局部角色一致仍需核对实际默认角色，其他流程不影响本单',t=>{
  const run = cli(t);
  const data = release('104');
  const bindings = data.packets[1].readback.output.installation.bindings;
  bindings.workflows['104']={agent:'general'};
  data.inventory.execution[0].bindings=structuredClone(bindings);
  bindings.workflows['other']={agent:'operator'};
  assert.equal(run('002',data).status,'evaluated');
  bindings.default='operator';
  assert.deepEqual(run('002',data,data,1).findings,[{workflow_id:'104',key:'bindings'}]);
});

test('003 旧题全绿也要有新反例，缺原件补证、实测不符退修',t=>{
  const run=cli(t);
  const base=sample();
  const receipt=run('003',base);
  const at=Date.now();
  const data={...sample('Activity',next,at+1),baseline:{...base,receipt},change:{ref:'候选',pin:next,at}};
  for(const build of [trusted,verifierExport]){
    const assess=(edit,code=1)=>{
      const source=build(data);
      edit(source);
      return run('003',data,null,code,JSON.stringify(source));
    };
    assert.equal(assess(s=>{delete s.challenge;delete s.challenge_original}).status,'invalid');
    assert.equal(assess(s=>{},0).status,'verified');
    for(const edit of [
      s=>delete s.challenge_original,
      s=>s.challenge_original.output.observation={accepted:true},
      s=>s.challenge.delivery.actor=base.plan.owner,
      s=>s.challenge.order.at=at,
      s=>s.challenge.delivery.ref=receipt.refs[0],
      s=>s.challenge.delivery.output.input={age:5},
      s=>s.challenge.delivery.output.pin=old,
      s=>s.challenge.order.side_effects=['发送'],
    ]) assert.equal(assess(edit).status,'invalid');
    const failed=assess(s=>{
      for(const r of [s.challenge.delivery,s.challenge.readback,s.challenge_original])
        r.output.observation={accepted:true};
    });
    assert.equal(failed.status,'findings');
    assert.ok(failed.findings.some(f=>f.key==='challenge'));
    assert.equal(failed.owner_action,'revise_and_retest');
  }
});
