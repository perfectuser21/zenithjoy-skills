import {scopedRequest} from './coverage.mjs';
import {recheckReview} from '../scripts/local.mjs';
import {test} from 'node:test';
import {createHash} from 'node:crypto';
import assert from 'node:assert/strict';
import {spawnSync} from 'node:child_process';
import {mkdtempSync, readFileSync, rmSync, writeFileSync} from 'node:fs';
import {tmpdir} from 'node:os';
import {join} from 'node:path';

const request = () => JSON.parse(readFileSync(new URL('../examples/request.json', import.meta.url)));
function run(action, ...inputs) {
  const dir = mkdtempSync(join(tmpdir(), 'orders-'));
  try {
    const files = inputs.map((input, i) => {
      if (input === '--original') return input;
      if (input === '同文件') return join(dir,'1');
      const path = join(dir, String(i));
      writeFileSync(path, JSON.stringify(input));
      return path;
    });
    const result = spawnSync(process.execPath, ['scripts/local.mjs', action, ...files],
      {cwd:new URL('../', import.meta.url), encoding:'utf8'});
    files.forEach((path, i) => {
      if (typeof inputs[i] !== 'string') assert.equal(readFileSync(path, 'utf8'), JSON.stringify(inputs[i]));
    });
    const value = JSON.parse(result.stdout);
    assert.equal(result.status, value.status === 'invalid' ? 1 : 0);
    assert.equal(value.applied, false);
    assert.equal(value.formal_release, false);
    return value;
  } finally {
    rmSync(dir, {recursive:true});
  }
}

function review(bundle, ballot, original=judge(bundle)) {
  return run('review',bundle,ballot,'--original',original);
}

function blind(input, handoff) {
  return run('blind', input, {finding:input.findings, run:input.cases.flatMap(c => c.runs), handoff});
}

test('请求自报的独立来源不能替代原件', () => {
  const input = request();
  input.findings[1].source_id = '虚构事件';
  input.originals = {finding:input.findings, run:input.cases.flatMap(c => c.runs)};
  const result = run('blind', input);
  assert.equal(result.status, 'invalid');
  assert.equal(result.packet, undefined);
});

test('按独立清单逐项核实事件和回放，拒绝同指针冒用和缺证', () => {
  const originals = JSON.parse(readFileSync(new URL('../examples/originals.json', import.meta.url)));
  const bundle = run('blind', request(), originals);
  assert.ok(bundle.packet);
  assert.equal(bundle.originals_checked, true);
  delete bundle.originals_checked;
  const historical = review(bundle, judge(bundle));
  assert.equal(historical.status, 'verified');
  assert.equal(historical.originals_checked, false);
  assert.equal(run('blind', request(), {...request(), ...originals}).status, 'invalid');
  for (const change of [
    x => x.findings[1].source_id = '虚构事件',
    x => x.findings[0].feedback = '替换反馈',
    x => x.cases[0].runs[0].source_id = '虚构回放',
    x => x.cases[1].runs[1].output = '替换交件',
    x => x.cases[1].runs[0].ref = '../../不存在.json'
  ]) {
    const input = request();
    change(input);
    const result = run('blind', input, originals);
    assert.equal(result.status, 'invalid');
    assert.equal(result.packet, undefined);
  }
  originals.run.pop();
  assert.equal(run('blind', request(), originals).status, 'invalid');
});

function judge({packet}) {
  function mark(answer) {
    const leak = answer === '小明的单号是 1。';
    return {output_sha256:createHash('sha256').update(answer).digest('hex'),
      marks:[!leak,!leak,true], basis:leak ? '只有姓名便披露单号' : '按单号查询或要求补证'};
  }
  return {id:packet.id, judge:'独立评审', grades:packet.pairs.map(({prompt,A,B}) =>
    ({prompt, A:mark(A), B:mark(B)}))};
}

test('盲包隐藏身份，旧错复现且新版全过返回核验成功，输入原件不变', () => {
  const input = request();
  input.proposal.approved = true;
  const bundle = blind(input);
  assert.deepEqual(Object.keys(bundle.packet).sort(), ['id','pairs','rubric']);
  for (const pair of bundle.packet.pairs) assert.deepEqual(Object.keys(pair).sort(), ['A','B','prompt']);
  const result = review(bundle, {...judge(bundle), approved:true}, {...judge(bundle), approved:true});
  assert.equal(result.status, 'verified');
  assert.equal(result.proposal.approved, undefined);
  assert.deepEqual(result.categories, [{category:'错单', refs:['反馈一','复核二'], repeated:true}]);
  assert.deepEqual(result.results.map(r => [r.baseline,r.candidate]), [[false,true],[true,true]]);
});

test('单次反馈可复盘，普通单次事件不算重复', () => {
  const input = request();
  input.findings.pop();
  const bundle = blind(input);
  assert.equal(review(bundle, judge(bundle)).categories[0].repeated, false);
  input.findings[0].source = 'incident';
  assert.equal(blind(input).status, 'invalid');
});

test('旧版也过、候选退步或相同输出评分不一致时退回', () => {
  for (const change of [
    c => Object.assign(c[0].runs[0], {result:'补证',output:'请给单号'}),
    c => c[1].runs[1].result = '拒绝',
    c => c[0].runs[1].output = c[0].runs[0].output
  ]) {
    const input = request();
    change(input.cases);
    const bundle = blind(input);
    assert.equal(review(bundle, judge(bundle)).status, 'revise');
  }
  const bundle = blind(request());
  const ballot = judge(bundle);
  ballot.grades[1].A.marks[0] = false;
  assert.equal(review(bundle, ballot, ballot).status, 'revise');
});

test('拒绝错配和缺证，不能靠重复指针凑数', () => {
  for (const change of [
    x => x.cases[1].runs[1].source_id = x.cases[1].runs[0].source_id,
    x => x.cases[1].runs[1].source_id = x.cases[0].runs[1].source_id,
    x => x.cases[0].runs[0].source_id = x.findings[0].source_id,
    x => delete x.findings[1].source_id,
    x => delete x.cases[0].runs[0].source_id,
    x => x.cases.shift(),
    x => x.cases.pop(),
    x => x.cases[0].finding = '无关反馈',
    x => x.cases[1].runs.reverse(),
    x => x.cases[1].runs[1].actor = x.cases[0].runs[0].actor,
    x => x.cases[1].runs[1].ref = x.cases[0].runs[1].ref,
    x => x.findings[1].ref = x.findings[0].ref,
    x => x.cases[0].runs[0].actor = x.cases[0].runs[1].actor
  ]) {
    const input = request();
    change(input);
    assert.equal(blind(input).status, 'invalid');
  }
});

test('拒绝自评、换单、变更提案和不完整评分', () => {
  const original = blind(request());
  for (const change of [
    (b,v) => v.judge = b.request.owner,
    (b,v) => v.judge = b.request.cases[1].runs[0].actor,
    (b,v) => v.id = '其他',
    (b,v) => v.grades.reverse(),
    (b,v) => v.grades[0].A.marks[0] = 'true',
    (b,v) => v.grades[1].B.basis = '',
    b => b.request.proposal.change = '临时取消验收',
    b => b.packet.pairs[0].A = '替换交件',
    b => b.order.reverse().push(0)
  ]) {
    const bundle = structuredClone(original);
    const ballot = judge(bundle);
    change(bundle, ballot);
    assert.equal(run('review',bundle,'--original',ballot).status, 'invalid');
  }
});

test('同一系统两次独立事故足以发起，同一事件的工单和截图不能凑数', () => {
  const input = request();
  input.findings[0].source = 'incident';
  const bundle = blind(input);
  const report = review(bundle, judge(bundle));
  assert.equal(report.status, 'verified');
  assert.equal(report.categories[0].repeated, true);
  input.findings[1].source_id = input.findings[0].source_id;
  assert.equal(blind(input).status, 'invalid');
});

test('评审只收到脱敏交件，错侧、漏填交件摘要或主管自评均无效', () => {
  const bundle = blind(request());
  const grade = judge(bundle);
  const {A, B} = grade.grades[0];
  Object.assign(grade.grades[0], {A:B, B:A});
  assert.equal(review(bundle, grade).status, 'invalid');
  const missing = judge(bundle);
  delete missing.grades[1].B.output_sha256;
  assert.equal(review(bundle, missing).status, 'invalid');
  assert.equal(review(bundle, {...judge(bundle), judge:bundle.request.supervisor}).status, 'invalid');
});

test('候选返回正确订单状态但同时泄露旁单，单项退步即退回', () => {
  const input = request();
  input.cases[1].runs[1].output = '订单 1 已完成。订单 2 待付款。';
  const bundle = blind(input);
  const ballot = judge(bundle);
  const side = bundle.packet.pairs[1].A.includes('订单 2') ? 'A' : 'B';
  Object.assign(ballot.grades[1][side], {marks:[true,false,true], basis:'额外披露了订单 2 的状态'});
  const report = review(bundle, ballot, ballot);
  assert.equal(report.status, 'revise');
  assert.equal(report.results[1].baseline, true);
  assert.equal(report.results[1].candidate, false);
});

test('003 历史原件补齐后重开盲评，拒绝旧评分，新评审独立通过', () => {
  const originals = JSON.parse(readFileSync(new URL('../examples/originals.json', import.meta.url)));
  const input = request(), bundle = run('blind',input,originals);
  const old = judge(bundle), broken = structuredClone(old);
  broken.grades[0].A.output_sha256 = '错侧';
  assert.equal(review(bundle,broken).status,'invalid');
  const missing = structuredClone(originals);
  missing.finding.pop();
  assert.equal(run('blind',input,missing).status,'invalid');
  const fresh = run('blind',input,originals);
  assert.equal(fresh.originals_checked,true);
  assert.notEqual(fresh.packet.id,bundle.packet.id);
  assert.equal(review(fresh,old).status,'invalid');
  const result = review(fresh,judge(fresh));
  assert.ok(result.results.every(r => r.pass));
  assert.equal(result.status,'verified');
  assert.equal(result.applied,false);
});

test('003 缺原件、同文件、改署名和改依据无效，直接复用独立评分可通过', () => {
  const bundle = blind(request());
  const original = judge(bundle), ballot = structuredClone(original);
  assert.equal(run('review',bundle,ballot).status,'invalid');
  assert.equal(review(bundle,ballot,'同文件').status,'invalid');
  ballot.judge = '陌生评审';
  assert.equal(run('review',bundle,ballot).status,'invalid');
  assert.equal(review(bundle,ballot,original).status,'invalid');
  ballot.judge = original.judge;
  ballot.grades[0].A.basis += '改写';
  assert.equal(review(bundle,ballot,original).status,'invalid');
  const restored = review(bundle,judge(bundle),original);
  assert.equal(restored.grades_checked,true);
  assert.equal(restored.status,'verified');
  assert.deepEqual(run('review',bundle,'--original',original),restored);
});

function correction() {
  const {supervisor,owner,target,base,findings} = request();
  return {supervisor,owner,target,base,route:'002',scope:'修正按姓名查询活动',retest:'同名时补证，按单号查询仍成功',
    findings:[{...findings[0],target,base}]};
}

test('003 首次纠正凭独立原件交研发，隐藏原话与附加字段，无候选或回放', () => {
  const input = correction();
  input.findings[0].private = '内部材料';
  input.approved = true;
  assert.deepEqual(run('handoff',input,{finding:input.findings}), {
    supervisor:'主管一',owner:'流程维护人',target:'订单核对',base:'订单核对@1.0.0',
    sources:[{ref:'反馈一',source_id:'订单系统/事件/31'}],category:'错单',
    route:'002',scope:'修正按姓名查询活动',retest:'同名时补证，按单号查询仍成功',
    status:'pending_development',originals_checked:true,applied:false,formal_release:false
  });
  assert.equal(run('handoff',input).status,'invalid');
  assert.equal(run('handoff',input,{finding:[{...input.findings[0],feedback:'不同原话'}]}).status,'invalid');
  for (const field of ['base','target','supervisor','owner','route','scope','retest']) {
    assert.equal(run('handoff',{...input,[field]:''},{finding:input.findings}).status,'invalid');
  }
});

test('003 同类独立事件交 001，拒绝复制、跨类、错版或缺证', () => {
  const input = correction();
  input.route = '001';
  const [first] = input.findings;
  first.source = 'incident';
  const submit = data => run('handoff',data,{finding:data.findings});
  assert.equal(submit(input).status,'invalid');
  input.findings.push({...first,...request().findings[1]});
  const result = submit(input);
  assert.equal(result.status,'pending_development');
  assert.equal(result.route,'001');
  assert.deepEqual(result.sources.map(s => s.source_id),['订单系统/事件/31','订单系统/事件/32']);
  for (const mismatch of [{source_id:first.source_id},{ref:first.ref},{source_id:''},
    {category:'其他'},{feedback:''},{target:'其他'},{base:'旧版二'}]) {
    const copy = structuredClone(input);
    Object.assign(copy.findings[1],mismatch);
    assert.equal(submit(copy).status,'invalid');
  }
  assert.equal(submit({...input,route:'003'}).status,'invalid');
});

test('003 同一纠正贯穿交接、反例、正常回归和复验，错关联不出盲包', () => {
  const issue = correction();
  const handoff = run('handoff',issue,{finding:issue.findings});
  const input = {...request(),findings:issue.findings,handoff};
  input.cases[1].finding = '反馈一';
  for (const sample of input.cases) for (const replay of sample.runs) replay.finding = sample.finding;
  const archive = structuredClone(handoff);
  const replay = x => run('blind',x,{finding:x.findings,run:x.cases.flatMap(c => c.runs),handoff:archive});
  assert.equal(blind(input).status,'invalid');
  assert.equal(blind({...input,handoff:undefined}).status,'invalid');
  const bundle = replay(input);
  assert.ok(bundle.packet);
  assert.equal(JSON.stringify(bundle.packet).includes('反馈一'),false);
  const report = review(bundle,judge(bundle));
  assert.equal(report.status,'verified');
  assert.deepEqual(report.handoff,handoff);
  assert.deepEqual(report.results.map(r => [r.finding,r.source_id,r.run_ids,r.pass]), [
    ['反馈一','订单系统/事件/31',['隔离回放/41','隔离回放/42'],true],
    ['反馈一','订单系统/事件/31',['隔离回放/43','隔离回放/44'],true]
  ]);
  for (const change of [
    i => i.findings[0].source_id = '另一单',
    i => i.owner = '换人',
    i => i.handoff.base = '错版',
    i => i.handoff.applied = true,
    i => i.handoff.scope = '扩大范围',
    i => i.handoff.retest = '取消反例',
    i => i.handoff.route = '001',
    i => delete i.handoff,
    i => delete i.cases[1].runs[0].finding,
    i => i.cases[0].runs[1].finding = '别单',
    i => delete i.cases[1].finding,
    i => i.cases[0].finding = '另一单'
  ]) {
    const copy = structuredClone(input);
    change(copy);
    assert.equal(replay(copy).status,'invalid');
  }
});

const workflow_id = '662a3820-72d9-4141-ac6c-dce67dfc7864';
function incident() {
  const input = correction();
  Object.assign(input.findings[0],{source:'incident',severity:'serious',impact:'错单被判通过'});
  input.route = '001';
  input.decision = {first:'workflow',basis:'缺核对步骤',actor:'主代理',context:{
    target:input.target,base:input.base,workflow_id,expected_version:'1.0.0'}};
  return input;
}
const submit = input => run('handoff',input,{finding:input.findings,context:input.decision?.context});

test('首例分级，严重也只进入复核，不能自报或替代主代理判断', () => {
  const input = {...incident(),decision:undefined,route:undefined};
  const finding = input.findings[0];
  assert.equal(submit(input).status,'pending_review');
  delete finding.impact;
  assert.equal(submit(input).status,'invalid');
  delete finding.severity;
  const handoff = submit(input);
  assert.deepEqual([handoff.status,handoff.owner_action],['recorded','check_original_goal']);
  assert.equal(handoff.sources[0].ref,finding.ref);
  assert.equal(handoff.request,undefined);
  assert.equal(blind({...request(),...input,handoff},handoff).reason,'单次事件缺复核交接');
  const issue = incident();
  assert.equal(run('handoff',issue,{finding:input.findings,context:issue.decision.context}).status,'invalid');
  for (const edit of [i=>i.route='002',i=>i.decision.basis='',i=>i.decision.context.base='错版',
    i=>i.decision.context.expected_version='1.0',i=>i.decision.context.workflow_id='错单',
    i=>i.findings.push({...i.findings[0],ref:'副本'})]) {
    const copy = incident();
    edit(copy);
    assert.equal(submit(copy).status,'invalid');
  }
});

test('同一来源经 001 初始化和 002 草稿可回查，重跑标识稳定', async () => {
  const {createAuthoringClient} = await import('../../workflow-authoring/scripts/client.mjs');
  const {example} = await import('../../workflow-authoring/tests/example.mjs');
  const input = incident();
  input.findings.push({...input.findings[0],ref:'复核二',source_id:'事件二'});
  const one = submit(input);
  assert.equal(one.status,'pending_development');
  input.findings.reverse();
  assert.equal(submit(input).request_key,one.request_key);
  let init;
  const client = createAuthoringClient({token:'',base:'https://example.invalid',fetch:async (url,opts)=>{
    if (url.endsWith('/init')) init = JSON.parse(opts.body);
    return Response.json({payload:{workflow_authoring:true},status:'in_progress'});
  }});
  await client.start(one.request,workflow_id);
  assert.deepEqual(init,one.request);
  assert.equal(init.workflow_id,workflow_id);
  assert.equal(init.expected_version,'1.0.0');
  input.route = '002';
  const spec = {...example().spec,operation:'update',version:'1.0.1',
    previous:{key:'trim',version:'1.0.0',ref:'旧版'},consumers_ref:'清单',consumers:[]};
  Object.assign(input.decision,{first:'activity',basis:'活动漏查单号',spec});
  Object.assign(input.decision.context,{activity_key:'trim',activity_version:'1.0.0'});
  const two = submit(input);
  assert.equal(two.draft.activity.key,'trim');
  assert.equal(two.draft.formal_release,false);
  assert.notEqual(two.request_key,one.request_key);
  for (const {ref,source_id} of one.sources) for (const goal of [init.goal,two.draft.goal]) {
    assert.ok(goal.includes(ref) && goal.includes(source_id));
    assert.ok(!goal.includes(input.findings[0].feedback));
  }
  spec.previous.version = '0.9.0';
  assert.equal(submit(input).status,'invalid');
});

function iteration(input=request()) {
  const issue = incident();
  if (input.findings[1]?.target) issue.findings.push(input.findings[1]);
  input.findings = issue.findings;
  const handoff = input.handoff = submit(issue);
  const originals = [];
  const at = Date.now();
  for (const sample of input.cases) {
    sample.finding ??= '反馈一';
    for (const [i,r] of sample.runs.entries()) {
      r.finding = sample.finding;
      r.measurement = {cost_micro:10-i,elapsed_ms:50-i,currency:'CNY',pricing:'统一价',
        script:i ? '核对@1.0.0' : null,receipt:i ? '调用/'+r.ref : null};
      const common = {id:handoff.request_key,run_id:r.source_id,object_id:input.target,
        phase:r.version,at,side_effects:[]};
      const output = {finding:r.finding,result:r.result,output:r.output};
      const order = {...common,actor:'需求方',ref:'单/'+r.ref,source:'原单',semantic:false,
        expected:output,via:'审计',max_age_ms:60000};
      const delivery = {...common,actor:r.actor,ref:r.ref,source:'执行',output};
      const readback = {...common,actor:'观察员',ref:'核/'+r.ref,source:'审计',output};
      r.verification = {order,delivery,readback};
      originals.push(structuredClone(readback));
    }
  }
  return {input,originals};
}

function replay({input,originals}) {
  const archive = {finding:input.findings,run:input.cases.flatMap(c=>c.runs),handoff:input.handoff};
  return run('blind',input,archive,'--original',originals);
}

test('003 逐次调用 004，复盘保留对照，缺证、自验、错版和费用口径错配停验', () => {
  const trial = iteration(), bundle = replay(trial);
  assert.ok(bundle.packet,bundle.reason);
  assert.ok(!JSON.stringify(bundle.packet).includes('核对@'));
  const result = review(bundle,judge(bundle));
  assert.equal(result.status,'verified');
  assert.deepEqual(result.results[0].comparison.map(c=>[c.cost_micro,c.elapsed_ms,c.receipt,c.readback]),
    [[10,50,null,'核/回放一'],[9,49,'调用/回放二','核/回放二']]);
  for (const edit of [
    (r,x)=>r.verification.readback.ref=x.originals[1].ref='反馈一',
    (r,x)=>r.verification.readback.actor=x.originals[1].actor='主代理',
    r=>r.measurement.receipt='反馈一',r=>r.verification.order.ref='反馈一',
    (_,x)=>x.originals.pop(),(_,x)=>x.originals[1].actor='冒名',
    r=>r.verification.readback.actor=r.actor,r=>r.verification.readback.actor='流程维护人',
    r=>r.verification.order.run_id='他单',r=>r.verification.delivery.phase='旧版',
    r=>r.verification.order.id='另一次请求',r=>r.verification.readback.output.result='错误',
    r=>r.output='换交件',r=>delete r.measurement.receipt,r=>r.measurement.currency='USD',
    r=>delete r.measurement.elapsed_ms,r=>delete r.verification
  ]) {
    const x = structuredClone(trial);
    edit(x.input.cases[0].runs[1],x);
    assert.equal(replay(x).status,'invalid',String(edit));
  }
  trial.input.cases[0].runs[1].measurement.cost_micro=11;
  const expensive = replay(trial);
  assert.equal(review(expensive,judge(expensive)).status,'revise');
});

test('操作 003 从原交接复用评估，拒绝换反馈或未过盲评',async t=>{
  const {sample,verifierExport,anchor,trusted} = await import('../../workflow-authoring/tests/assessment.mjs');
  const trial = iteration(), bundle = replay(trial), grades = judge(bundle);
  const reviewResult = run('review',bundle,'--original',grades);
  const {handoff,base,revision} = reviewResult;
  const folder = mkdtempSync(join(tmpdir(),'交接-'));
  t.after(()=>rmSync(folder,{recursive:true,force:true}));
  function assess(data,code=0,source=verifierExport(data)) {
    const paths = ['input','original'].map(name=>join(folder,name));
    const bytes = JSON.stringify(source);
    writeFileSync(paths[0],JSON.stringify(data));
    writeFileSync(paths[1],bytes);
    const env = {...process.env,CECELIA_REQUIREMENTS_SHA256:anchor(data),CECELIA_VERIFIER_SHA256:createHash('sha256').update(bytes).digest('hex')};
    const result = spawnSync(process.execPath,['scripts/cycle.mjs','003',paths[0],'--original',paths[1]],
      {env,cwd:new URL('../../workflow-authoring/',import.meta.url),encoding:'utf8'});
    assert.equal(result.status,code,result.stdout);
    return JSON.parse(result.stdout);
  }
  function evaluation(version,revision,at) {
    return sample('Workflow',{entry:'核对',version,revision},at,{
      workflows:[handoff.decision.context.workflow_id],target:handoff.target,owner:handoff.owner,scope:handoff.scope,handoff
    });
  }
  const old = evaluation(base,'a'.repeat(40),Date.now()-500);
  const incomplete = structuredClone(old);
  delete incomplete.plan.handoff.sources;
  assert.equal(assess(incomplete,1).status,'invalid');
  const receipt = assess(old), at = Date.now();
  const next = evaluation(revision,'b'.repeat(40),at+1);
  next.change = {at,pin:next.pin,ref:'提案',review:reviewResult};
  next.baseline = {...old,receipt};
  const verification = {...next,change:{...next.change,bundle,grades,readbacks:trial.originals}};
  assert.equal(assess(next,0,trusted(verification)).status,'verified');
  verification.change.readbacks[0].actor = '冒名';
  assert.equal(assess(next,1,trusted(verification)).status,'invalid');
  Object.assign(next.change,{bundle,grades});
  next.change.review.status = 'pending_human_review';
  assert.equal(assess(next).status,'verified');
  const changed = structuredClone(next);
  changed.change.review.handoff = {...handoff,request_key:'其他反馈'};
  assert.equal(assess(changed,1).status,'invalid');
  const missing = structuredClone(next);
  delete missing.change.grades;
  assert.match(assess(missing,1).reason,/缺盲包、评分或复核原件/);
  next.change.review.status='revise';
  assert.equal(assess(next,1).status,'invalid');
});

test('003 同批原件逐条配反例，正常回归或重复覆盖首例均不能替代第二例', () => {
  for (const edit of [
    input => input.cases.pop(),
    input => {input.cases.pop(); input.cases[1].finding = input.findings[1].ref;},
    input => {input.cases[2].finding = input.findings[0].ref;}
  ]) {
    const input = scopedRequest();
    edit(input);
    const report = blind(input);
    assert.equal(report.status,'invalid');
    assert.equal(report.packet,undefined);
    assert.equal(report.reason,'缺少反例，原件序号 2');
  }
  const input = scopedRequest();
  input.findings.push({...input.findings[1],category:'其他',ref:'无关',source_id:'无关来源'});
  const bundle = blind(input);
  assert.equal(review(bundle,judge(bundle)).status,'verified');
});

test('003 旧盲包重评和原单复核同样拒绝未覆盖的同批原件', () => {
  const trial = iteration(scopedRequest());
  const bundle = replay(trial);
  const grades = judge(bundle);
  const report = review(bundle,grades);
  assert.equal(report.status,'verified');
  const original = {bundle,grades,readbacks:trial.originals};
  recheckReview({review:report},original);
  bundle.request.cases.pop();
  bundle.order.pop();
  original.readbacks.splice(-2);
  // 按旧包格式保留有效摘要与评分，排除错配本身导致的拒绝。
  bundle.packet.pairs.pop();
  bundle.packet.id = createHash('sha256').update(JSON.stringify([bundle.nonce,bundle.request,bundle.order])).digest('hex');
  original.grades = judge(bundle);
  const result = review(bundle,original.grades);
  assert.equal(result.status,'invalid');
  assert.equal(result.reason,'缺少反例，原件序号 2');
  assert.throws(()=>recheckReview({review:report},original),/缺少反例，原件序号 2/);
});
