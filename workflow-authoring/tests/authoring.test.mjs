import {fileURLToPath} from 'node:url';
import {readdirSync,readFileSync,cpSync,mkdtempSync,rmSync,writeFileSync} from 'node:fs';
import {tmpdir} from 'node:os';
import {join} from 'node:path';
import {spawnSync} from 'node:child_process';
import {effectExample} from './effects.mjs';
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { randomUUID } from 'node:crypto';
import { draft, digest, verify, check } from '../../activity-authoring/scripts/activity.mjs';
import { compose, replay } from '../scripts/compose.mjs';
import { createAuthoringClient } from '../scripts/client.mjs';
import {simulate} from '../scripts/local.mjs';
import {fixture} from './local.mjs';
import { example, sampleOriginals } from './example.mjs';

test('独立活动返回可组装定义，验收不启用', () => {
  const {spec,suite,runs} = example();
  const result = verify(spec,suite,runs);
  assert.equal(result.activity.implementation.skill_id,spec.implementation.skill_id);
  assert.deepEqual(result.results.map(r => r.verdict),['PASS','FAIL','UNKNOWN']);
  assert.equal(result.formal_release,false);
});

test('禁止自签、漏反例、错交件和错版本', () => {
  for (const change of [
    x => x.suite.actor = x.spec.author,
    x => x.suite.cases.pop(),
    x => x.runs.trial.delivery.output = {text:'错'},
    x => x.runs.FAIL.delivery.output = {text:1},
    x => x.spec.dependencies = '第二版',
    x => x.spec.side_effects = 'write',
    x => delete x.spec.sources,
  ]) {
    const x = example();
    change(x);
    assert.throws(() => verify(x.spec,x.suite,x.runs));
  }
});

test('已知错误优先，缺证待核，异常与来源漂移复验', () => {
  const {spec,packet} = example();
  assert.equal(check(spec,packet).verdict,'PASS');
  for (const mutate of [
    p => p.readback.source = '旧快照',
    p => p.readback.output = {text:'AB'},
    p => p.delivery.id = '别单',
    p => p.delivery.anomaly = '凭据过期',
    p => p.readback.actor = p.delivery.actor,
    p => p.readback.ref = p.order.ref,
  ]) {
    const p = structuredClone(packet);
    mutate(p);
    assert.ok(check(spec,p).reverify);
  }
  delete packet.readback;
  assert.equal(check(spec,packet).verdict,'UNKNOWN');
  packet.delivery.output.text = '错';
  assert.equal(check(spec,packet).verdict,'FAIL');
});

test('语义判断绑定三份原件，执行者不能代签', () => {
  const {spec,packet} = example();
  spec.semantic = true;
  const {fingerprint} = draft(spec);
  for (const r of Object.values(packet)) r.fingerprint = fingerprint;
  assert.equal(check(spec,packet).verdict,'UNKNOWN');
  packet.judgment = {id:packet.order.id,fingerprint,actor:'评审',ref:'评审记录',verdict:'PASS',evidence_sha256:digest(packet)};
  assert.equal(check(spec,packet).verdict,'PASS');
  packet.judgment.actor = packet.delivery.actor;
  assert.equal(check(spec,packet).verdict,'UNKNOWN');
  packet.judgment.actor = '评审';
  packet.readback.ref = '替换读回';
  assert.equal(check(spec,packet).verdict,'UNKNOWN');
});

test('升级活动检查使用方和旧版', () => {
  const {spec} = example();
  Object.assign(spec,{operation:'update',previous:{key:spec.key,version:'1.0.0',ref:'旧定义'},version:'1.1.0'});
  assert.throws(() => draft(spec));
  Object.assign(spec,{consumers_ref:'引用清单',consumers:[{workflow:'处理短码',version:'2.0.0',retest:'上下游重跑'}]});
  draft(spec);
  spec.version = '1.0.0';
  assert.throws(() => draft(spec));
});

test('缺口交给活动入口，补齐后检查连线和整链最终结果', () => {
  const {state,plan,packages,trial,originals} = example();
  assert.deepEqual(compose(state,plan,{}).gaps.map(g => g.skill),['activity-authoring','activity-authoring']);
  assert.equal(replay(state,plan,packages,trial,originals).verdict,'PASS');
  trial.readback.output = {text:'错误'};
  assert.equal(replay(state,plan,packages,trial,originals).verdict,'FAIL');
  delete trial.readback;
  assert.equal(replay(state,plan,packages,trial,originals).verdict,'UNKNOWN');
  trial.steps.upper.order.input = {text:'绕过上游'};
  assert.throws(() => replay(state,plan,packages,trial,originals),/上游/);
  plan.output_mapping.text = '$activity.none.text';
  assert.throws(() => compose(state,plan,packages),/连线/);
});

test('共享活动须对照目录、冻结指纹与复用决定', () => {
  const {state,plan,packages,spec,suite,runs} = example();
  const contract = draft(spec).activity;
  const row = {id:randomUUID(),contract_sha256:digest(contract),status:'active',contract};
  state.catalog.activities.push(row);
  spec.operation = 'reuse';
  spec.shared = {id:row.id,version_id:randomUUID(),sha256:row.contract_sha256};
  const {fingerprint} = draft(spec);
  suite.fingerprint = fingerprint;
  for (const c of suite.cases) c.order.fingerprint = fingerprint;
  for (const run of Object.values(runs)) for (const r of Object.values(run)) r.fingerprint = fingerprint;
  assert.throws(() => compose(state,plan,packages),/共享/);
  state.outputs.reuse.candidates.push({kind:'activity',id:row.id,decision:'reuse'});
  const build = () => compose(state,plan,packages);
  assert.throws(build,/共享/);
  const frozen = {id:spec.shared.version_id,activity_id:row.id,contract_sha256:row.contract_sha256,
    payload:{activity_id:row.id,contract:structuredClone(row.contract)}};
  state.catalog.activity_versions = [frozen];
  for (const edit of [
    v => v.id = randomUUID(), v => v.activity_id = randomUUID(),
    v => v.payload.activity_id = randomUUID(), v => v.payload.contract.key = 'other',
    v => v.contract_sha256 = '0'.repeat(64),
  ]) {
    const changed = structuredClone(frozen);
    edit(changed);
    state.catalog.activity_versions = [changed];
    assert.throws(build,/共享/);
  }
  state.catalog.activity_versions = [frozen];
  row.status = 'planned';
  assert.throws(build,/共享/);
  row.status = 'active';
  assert.equal(compose(state,plan,packages).definition.activities[0].reuse_activity_id,row.id);
  row.contract_sha256 = 'b'.repeat(64);
  assert.throws(() => compose(state,plan,packages),/共享/);
});

test('原协议不推进，显式协议只推进一次，测试资格不能正式结单', async () => {
  const id = randomUUID(), calls = [];
  const state = {request:{},stage:'build',receipts:[]};
  const client = createAuthoringClient({token:'',fetch:async (url,opts) => {
    calls.push([opts.method,url.split('/').pop()]);
    return {ok:true,json:async () => opts.method === 'GET' ? state : {status:'awaiting_execution'}};
  }});
  await assert.rejects(client.advance(id));
  await client.plan(id);
  state.request = {assembly_mode:true,registration_protocol:'definition-freeze-v1',
    execution_protocol:'workflow-authoring-execution-v1',validation_input:{text:'a'}};
  assert.equal((await client.advance(id)).status,'awaiting_execution');
  state.stage = 'completed';
  state.outputs = {register:{test_qualification:{status:'verified',formal_release:false}}};
  await assert.rejects(client.finish(id));
  assert.deepEqual(calls,[['GET',id],['GET','assembly-plan'],['GET',id],['POST','advance'],['GET',id]]);
});

test('整链异常和冻结版本漂移不得采信，组装不能附带发布决定', () => {
  const {state,plan,packages,trial,originals} = example();
  const run = () => replay(state,plan,packages,trial,originals);
  trial.order.anomaly = '原单已撤销';
  assert.equal(run().reverify,true);
  delete trial.order.anomaly;
  const {definition} = compose(state,plan,packages);
  state.outputs.compose = {definition,definition_sha256:digest(definition)};
  assert.equal(run().verdict,'PASS');
  state.outputs.compose.definition_sha256 = 'b'.repeat(64);
  assert.throws(run,/冻结/);
  delete state.outputs.compose;
  plan.workflow.formal_release = true;
  assert.throws(run,/发布/);
});

test('原单预期缺失不能掩盖交件与读回之间的矛盾', () => {
  const {spec,packet} = example();
  delete packet.order.expected;
  assert.equal(check(spec,packet).verdict,'UNKNOWN');
  packet.readback.output = {text:'另一份结果'};
  assert.equal(check(spec,packet).verdict,'FAIL');
});

test('业务反例可扩展，不能替代必测样例', () => {
  const {spec,suite,runs} = example();
  for (const [id,verdict] of [['expired','FAIL'],['missing-field','UNKNOWN']]) {
    const {order} = structuredClone(suite.cases[0]);
    const run = structuredClone(runs.trial);
    for (const record of [order,run.delivery,run.readback]) {
      record.id = id;
      record.ref += '/' + id;
    }
    if (id === 'expired') run.delivery.anomaly = '凭据过期';
    else delete run.readback.output;
    suite.cases.push({order,verdict});
    runs[id] = run;
  }
  assert.equal(verify(spec,suite,runs).results.length,5);
  for (const verdict of ['FAIL','UNKNOWN']) {
    const partial = structuredClone(runs);
    delete partial[verdict];
    assert.throws(() => verify(spec,{...suite,cases:suite.cases.filter(c => c.order.id !== verdict)},partial));
  }
});

test('无依赖活动重合，逆序声明仍等上游，按动作核实，摘要不带业务值', async () => {
  const f = fixture();
  f.plan.steps.reverse();
  const result = await simulate(f);
  assert.equal(result.verdict,'PASS');
  assert.equal(result.formal_release,false);
  assert.ok(!JSON.stringify(result).includes('AB'));
  const at = event => {
    assert.ok(f.events.includes(event));
    return f.events.indexOf(event);
  };
  assert.ok(at('开始/trim') < at('结束/audit') && at('开始/audit') < at('结束/trim'));
  assert.ok(at('结束/trim') < at('核对/build/cost'));
  assert.ok(at('核对/build/cost') < at('核对/save/write'));
  assert.ok(at('核对/save/write') < at('核对/save/end'));
  assert.equal(f.events.filter(e => e.startsWith('核对/')).length,4);
});

test('条件未命中跳过依赖链，保留独立终点', async () => {
  const f = fixture();
  f.plan.steps[2].when = {path:'$input.enabled',equals:false};
  const result = await simulate(f);
  assert.deepEqual(result.results.map(r => r.status),['PASS','PASS','SKIP','SKIP']);
  assert.ok(!f.events.some(e => /build|save/.test(e)));
});

test('成本前拦截同源、自验、串单、缺证、目标偏离和错误读回', async () => {
  for (const change of [
    (g,r) => r.source = '操作记录',
    (g,r) => r.actor = '执行者',
    (g,r) => r.id = '另一单',
    (g,r) => r.ref = g.ref,
    (g,r) => delete r.value,
    (g,r) => g.target.text = '错',
    (g,r) => r.value.text = '错',
    (g,r) => g.source = r.source,
    (g,r) => g.source = '输入库',
    (g,r) => g.actor = '设计者',
    (g,r) => g.via = r.source = '操作记录',
  ]) {
    const f = fixture();
    change(f.order.goals['build/cost'],f.records['build/cost']);
    const result = await simulate(f);
    assert.equal(result.verdict,'PARTIAL');
    assert.equal(result.results[1].status,'PASS');
    assert.equal(result.results[3].status,'BLOCKED');
    assert.ok(!f.events.some(e => /开始\/(build|save)/.test(e)));
  }
});

test('缺写前证据不写，缺终点证据或写后断线不重发', async () => {
  for (const phase of ['write','end','disconnect']) {
    const f = fixture();
    delete f.records['save/'+phase];
    if (phase === 'disconnect') delete f.order.packets.save.delivery;
    const result = await simulate(f);
    assert.equal(result.verdict,'PARTIAL');
    assert.equal(result.results.at(-1).status,'UNKNOWN');
    assert.equal(f.events.filter(e => e === '开始/save').length,0);
  }
});

test('普通活动按字段拦错，终点不接受与目标不符的回执', async () => {
  const f = fixture();
  const run = f.run;
  f.run = async (...args) => {
    const d = await run(...args);
    if (args[0] === 'trim') d.output.text = 1;
    return d;
  };
  f.records['audit/end'].value.text = '错';
  const result = await simulate(f);
  assert.equal(result.verdict,'STOP');
  assert.deepEqual(result.results.map(r => r.status),['FAIL','FAIL','BLOCKED','BLOCKED']);
});

test('非法图、缺契约或真实写入在任何动作前拒绝', async () => {
  for (const change of [
    p => p.steps[0].needs.push('save'),
    p => p.steps[2].needs = [],
    p => p.ends.pop(),
    p => Object.assign(p.steps[1],{ready:true,when:{path:'$input.enabled',equals:'true'}}),
    p => delete p.steps[1].contract.retry_if,
    p => p.steps[0].contract.side_effects = 'write',
  ]) {
    const f = fixture();
    change(f.plan);
    await assert.rejects(simulate(f));
    assert.deepEqual(f.events,[]);
  }
});

test('旧版只用补零值比较，隔离候选保留原单，禁止正式提交', async () => {
  const {state,plan,packages} = example();
  const id = randomUUID();
  state.request = {operation:'update',workflow_id:id,expected_version:'1.0'};
  const row = {key:'normalize',id,version:'1.0',capability_id:plan.workflow.capability_id};
  state.catalog.workflows.push(row);
  plan.workflow.version = '1.0.1';
  const build = () => compose(state,plan,packages);
  const result = build();
  assert.deepEqual(result.definition.baseline,{workflow_id:id,expected_version:'1.0'});
  assert.equal(result.formal_release,false);
  assert.equal(row.version,'1.0');
  const calls = [];
  const client = createAuthoringClient({fetch:async (url,opts) => {
    calls.push(opts.method);
    return {ok:true,json:async () => ({...state,receipts:[]})};
  }});
  await assert.rejects(client.submit(id,'compose',result));
  await assert.rejects(client.submit(id,'compose',{definition:result.definition}));
  await assert.rejects(client.start({...state.request,goal:'更新',request_key:'old'}));
  assert.ok(!calls.includes('POST'));
  for (const version of ['1.0.0','0.99.99','1.1','01.1.0']) {
    plan.workflow.version = version;
    assert.throws(build);
  }
  plan.workflow.version = '1.1.0';
  state.request.expected_version = '1.0.0';
  assert.throws(build);
  state.request.expected_version = '1.0';
  state.request.workflow_id = randomUUID();
  assert.throws(build);
  delete state.request.workflow_id;
  delete row.id;
  assert.throws(build);
});

test('更新目标必须唯一，不能借别的能力或伪造身份', () => {
  const {state,plan,packages} = example();
  const id = randomUUID();
  state.request = {operation:'update',workflow_id:id,expected_version:'0.9.0'};
  const row = {key:'normalize',id,version:'0.9.0',capability_id:plan.workflow.capability_id};
  state.catalog.workflows.push(row);
  const build = () => compose(state,plan,packages);
  assert.ok(build().definition);
  state.catalog.workflows.push({...row,id:randomUUID()});
  assert.throws(build);
  state.catalog.workflows.pop();
  row.capability_id = randomUUID();
  assert.throws(build);
});

test('写入、计费和发送只回放原件，整链未知不重放，不得提交', async () => {
  for (const action of ['write','cost','send']) {
    const {state,plan,packages,trial,spec} = effectExample(action);
    const result = compose(state,plan,packages);
    assert.equal(result.formal_release,false);
    assert.equal(result.definition.activities[0].mutation_intent,action);
    assert.equal(result.definition.activities[0].fingerprint,draft(spec).fingerprint);
    trial.order.fingerprint = trial.readback.fingerprint = digest(result.definition);
    const originals = sampleOriginals(trial);
    const run = () => replay(state,plan,packages,trial,originals);
    assert.equal(run().verdict,'PASS');
    assert.equal(run().formal_release,false);
    const calls = [];
    const client = createAuthoringClient({fetch:async (url,opts) => {
      calls.push(opts.method);
      return {ok:true,json:async () => ({...state,receipts:[]})};
    }});
    await assert.rejects(client.submit(randomUUID(),'compose',{definition:result.definition}));
    assert.ok(!calls.includes('POST'));
    delete trial.steps.trim.readback;
    assert.equal(run().verdict,'UNKNOWN');
    assert.equal(run().step,'trim');
    assert.equal(run().retry_allowed,false);
  }
});

test('拒绝降格、同源、缺证、错误作用及重复幂等键', () => {
  const {spec,trial,suite,runs} = effectExample('write');
  const packet = trial.steps.trim;
  for (const edit of [
    p => p.delivery.side_effects = [], p => p.readback.side_effects = ['write','write'],
    p => p.order.side_effects = ['send'], p => p.delivery.idempotency_key = '别单',
    p => delete p.order.idempotency_key, p => p.readback.source = p.delivery.source,
    p => p.review.actor = spec.author, p => p.review.assertions = [],
    p => p.review.verdict = 'fail', p => delete p.review, p => p.order.semantic = false,
    p => p.readback.at += 60000, p => p.delivery.object_id = '另一记录',
  ]) {
    const p = structuredClone(packet);
    edit(p);
    assert.notEqual(check(spec,p,structuredClone(p.readback)).verdict,'PASS');
  }
  for (const field of ['authorization_ref','retry_if','compensation','idempotency']) {
    assert.throws(() => draft({...spec,[field]:''}));
  }
  assert.throws(() => draft({...spec,semantic:null}));
  assert.throws(() => draft({...spec,side_effects:'none'}));
  const clean = example();
  clean.packet.delivery.side_effects = ['write'];
  assert.notEqual(check(clean.spec,clean.packet).verdict,'PASS');
  const last = suite.cases.at(-1).order;
  last.idempotency_key = runs[last.id].delivery.idempotency_key = packet.order.idempotency_key;
  assert.throws(() => verify(spec,suite,runs));
});

test('作用节点不调用执行函数，条件跳过不取证，混用只读声明在启动前失败', async () => {
  const f = fixture();
  assert.equal((await simulate(f)).verdict,'PASS');
  assert.deepEqual(f.events.filter(e => e.startsWith('开始/')).sort(),['开始/audit','开始/trim']);
  for (const action of ['read','cost','write','send']) {
    const bad = fixture();
    const step = bad.plan.steps[2];
    step.action = action;
    if (action !== 'read') step.contract.side_effects = 'none';
    await assert.rejects(simulate(bad));
    assert.deepEqual(bad.events,[]);
  }
  const skip = fixture();
  skip.plan.steps[2].when = {path:'$input.enabled',equals:false};
  delete skip.order.packets;
  assert.equal((await simulate(skip)).verdict,'PASS');
  assert.ok(!skip.events.some(e => /build|save/.test(e)));
});

test('作用节点不得用同一对象同时充当待验读回和独立原件', async () => {
  const f = fixture();
  const {order,delivery,readback,review} = f.order.packets.build;
  f.readbacks.build = readback;
  readback.actor = '换人';
  review.evidence_sha256 = digest({order,delivery,readback});
  const result = await simulate(f);
  assert.equal(result.verdict,'PARTIAL');
  assert.equal(result.retry_allowed,false);
});

test('作用交件缺证、错侧或重复幂等键时保留独立终点，禁止重放', async () => {
  for (const edit of [
    p => delete p.build.readback, p => delete p.build.review,
    p => p.build.delivery.actor = '非指定执行者',
    p => p.build.order.input.text = '绕过上游',
    p => p.save.order.idempotency_key = p.build.order.idempotency_key,
  ]) {
    const f = fixture();
    edit(f.order.packets);
    for (let attempt=0; attempt<2; attempt++) {
      const result = await simulate(f);
      assert.equal(result.verdict,'PARTIAL');
      assert.equal(result.retry_allowed,false);
      assert.equal(result.results[1].status,'PASS');
      assert.notEqual(result.results.at(-1).status,'PASS');
    }
    assert.ok(!f.events.some(e => /开始\/(build|save)/.test(e)));
  }
});

test('串行组装不吞掉条件、依赖或动作冲突，planned 不自动启用', () => {
  for (const patch of [{needs:['upper']},{when:{path:'$input.enabled',equals:true}},{action:'send'}]) {
    const {state,plan,packages} = example();
    Object.assign(plan.steps[0],patch);
    assert.throws(() => compose(state,plan,packages));
  }
  const {state,plan,packages} = effectExample('cost');
  state.catalog.skills[0].status = 'planned';
  assert.throws(() => compose(state,plan,packages));
  assert.equal(state.catalog.skills[0].status,'planned');
});

test('拒绝互相冲突的复用决定和只读作用声明', () => {
  const {state,plan,packages,spec} = example();
  const [chosen] = state.outputs.reuse.candidates;
  state.outputs.reuse.candidates.push({...chosen,decision:'reject'});
  assert.throws(() => compose(state,plan,packages));
  assert.throws(() => draft({...spec,mutation_intent:'write'}));
  assert.throws(() => draft({...spec,side_effects:['none','write']}));
});

test('单装活动入口可草拟和验证只读包，作用缺共享核验时拒绝通过', t => {
  const dir = mkdtempSync(join(tmpdir(),'activity-only-'));
  t.after(() => rmSync(dir,{recursive:true,force:true}));
  cpSync(new URL('../../activity-authoring',import.meta.url),join(dir,'activity-authoring'),{recursive:true});
  function cli(command,...values) {
    const files = values.map((value,i) => {
      const path = join(dir,i+'.json');
      writeFileSync(path,JSON.stringify(value));
      return path;
    });
    const result = spawnSync(process.execPath,['activity-authoring/scripts/activity.mjs',command,...files],
      {cwd:dir,encoding:'utf8'});
    assert.ok(result.stdout,result.stderr);
    return {code:result.status,...JSON.parse(result.stdout)};
  }
  const {spec,suite,runs} = example();
  assert.equal(cli('draft',spec).code,0);
  assert.equal(cli('verify',spec,suite,runs).code,0);
  const effect = effectExample('send');
  const result = cli('check',effect.spec,effect.trial.steps.trim);
  assert.equal(result.code,1);
  assert.equal(result.formal_release,false);
  assert.ok(result.gaps.length);
  cpSync(new URL('../../workflow-verification',import.meta.url),join(dir,'workflow-verification'),{recursive:true});
  const originals = effect.state.catalog.readbacks.trim;
  assert.equal(cli('verify',effect.spec,effect.suite,effect.runs).code,1);
  const verified = cli('verify',effect.spec,effect.suite,effect.runs,originals);
  assert.equal(verified.code,0);
  assert.deepEqual(verified.results.map(r => r.verdict),['PASS','FAIL','UNKNOWN']);
  const packet = effect.trial.steps.trim;
  const original = originals[packet.order.id];
  assert.equal(cli('check',effect.spec,packet).verdict,'UNKNOWN');
  assert.equal(cli('check',effect.spec,packet,original).verdict,'PASS');
  packet.readback.actor = '陌生人';
  packet.review.evidence_sha256 = digest({order:packet.order,delivery:packet.delivery,readback:packet.readback});
  assert.equal(cli('check',effect.spec,packet,original).verdict,'UNKNOWN');
});

test('整链缺独立原件、伪造最终或步骤引用、同指针篡改内容均不放行', () => {
  const {state,plan,packages,trial,originals} = example();
  const run = (packet,records) => replay(state,plan,packages,packet,records);
  const fake = structuredClone(trial);
  fake.steps.trim.readback.ref = '虚构';
  for (const report of [run(trial),run(fake,originals),
    run({...trial,readback:{...trial.readback,ref:'不存在的原件.json'}},originals),
    run({...trial,readback:{...trial.readback,actor:'另一人'}},originals)]) {
    assert.equal(report.verdict,'UNKNOWN');
    assert.equal(report.retry_allowed,false);
  }
});


const snapshot = () => JSON.parse(readFileSync(new URL('./audit.json', import.meta.url)));
function comparison(run) {
  const {trigger,actor,reader,workflow_id,activity_id,skill,entry,version,revision} = run;
  const terms = {workflow_id,workload:'batch/1',quality:'suite/1',model:'model/1',pricing:'rate/1',
    environment:'isolated',rates:{input:2,cache_write:3,cache_read:1,output:4},steps:[activity_id,'deliver']};
  const baseline = {entry:'manual',version:'1',revision:'b'.repeat(40)};
  const script = {entry,version,revision,sha256:'d'.repeat(64)};
  const orders = ['baseline','reuse','reuse','exploration','exception'].map((phase,i) => {
    const ref = trigger+'/order/'+i;
    const charges = ['main','child','main'].map((agent,j) => ({
      order:ref,ref:ref+'/bill/'+j,agent,model:terms.model,attempt:j === 2 ? 2 : 1,
      input:i === 0 ? 10 : 1,cache_write:1,cache_read:2,output:1
    }));
    return {...structuredClone(terms),phase,actor,reader,ref,readback:ref+'/check',scope:'workflow',
      receipts:terms.steps.map(id => ref+'/'+id),status:'passed',score:95,quality_pass:true,charges,children:['child'],retries:1,
      implementation:structuredClone(i ? script : baseline),
      ...(phase === 'reuse' && {skill,entry,version,revision,activity_id,normal:true,reused:true,script_receipt:ref+'/script'})};
  });
  const opportunities = [
    {id:activity_id,key:activity_id,input_sha256:'e'.repeat(64),scriptable:true,reason:'批量',existing:structuredClone(script),tool:script},
    {id:'deliver',key:'deliver',scriptable:false,reason:'需判断',existing:null,tool:null}
  ];
  return {...terms,workflow_key:workflow_id,trigger,reader,opportunities,source:'billing',ref:trigger+'/freeze',baseline,script,orders};
}

function measured(data) {
  data.costs = data.runs.map(comparison);
  data.execution = data.costs.map(execution);
  return data;
}

function audit(data, ...args) {
  if (!data?.costs) return invokeAudit(data,...args);
  const dir = mkdtempSync(join(tmpdir(),'cost-'));
  try {
    const path = join(dir,'original.json');
    writeFileSync(path,JSON.stringify(data.costs));
    const events = join(dir,'events');
    writeFileSync(events,JSON.stringify(data.execution));
    return invokeAudit(data,...args,'--costs',path,'--execution',events);
  } finally {
    rmSync(dir,{recursive:true});
  }
}

function invokeAudit(data, ...args) {
  const result = spawnSync(process.execPath, [
    fileURLToPath(new URL('../scripts/audit.mjs', import.meta.url)), '-', ...args
  ], {input:JSON.stringify(data), encoding:'utf8'});
  const report = JSON.parse(result.stdout);
  assert.equal(result.status, report.gaps.length ? 1 : 0);
  assert.equal(report.formal_release, false);
  return report;
}

test('合法活动脚本须有活动回执，模拟回放仍缺实测', () => {
  const data = measured(snapshot());
  assert.deepEqual(audit(data).gaps, ['daily:实测']);
  data.runs[0].environment = 'isolated';
  assert.deepEqual(audit(data).gaps, []);
  data.runs[0].activity_receipt.run = 'another';
  assert.ok(audit(data).gaps.includes('daily:活动回执'));
  delete data.runs[0].activity_receipt;
  assert.ok(audit(data).gaps.includes('daily:活动回执'));
  for (let i=0; i<5; i++) data.triggers.push({id:'raw'+i,kind:'script_run',workflow_id:'collect'});
  assert.equal(audit(data).gaps.filter(g => g.endsWith(':无人管理')).length, 5);
});

function inventory(items) {
  const data = snapshot();
  for (const key of ['skills','registry','triggers','runs']) {
    data[key] = items.map(([id, role, scope, mode],i) => {
      const row = structuredClone(data[key][0]);
      if (mode) row.entry = id+'/SKILL.md';
      if (key === 'skills') return {...row,id,role,scope,...(mode && {family:id,mode,script:'package'})};
      row.skill = id;
      row.scope = scope;
      if (key === 'registry') return {...row,role,family:mode ? id : '101'};
      if (role === 'retired') return null;
      if (key === 'triggers') return {...row,id:'t'+i};
      return {...row,trigger:'t'+i,ref:'run/'+i,readback:'check/'+i,activity_receipt:{...row.activity_receipt,ref:'step/'+i,run:'run/'+i},environment:'isolated'};
    }).filter(Boolean);
  }
  return measured(data);
}

test('三个 101 同族默认版本冲突，实验、候选与退役须限定范围', () => {
  const main = ['101','default'];
  const conflict = inventory([main,['101-old','default'],['101-copy','default']]);
  assert.deepEqual(audit(conflict).gaps,['101:默认版本不唯一']);
  const data = inventory([main,['101-old','retired','历史存档'],['101-test','experiment','沙箱'],['101-next','candidate','试跑']]);
  assert.deepEqual(audit(data).gaps,[]);
  Object.assign(data.skills[1],{mode:'mixed',script:'none'});
  assert.deepEqual(audit(data).gaps,[]);
  delete data.skills[2].scope;
  delete data.triggers[2].scope;
  data.triggers.push({...data.triggers[0],id:'again'});
  const gaps = audit(data).gaps;
  assert.ok(gaps.includes('101-test:角色或范围'));
  assert.ok(gaps.includes('t3:无人管理'));
  assert.ok(gaps.includes('101:默认入口不唯一'));
});

test('旧包、空清单、错版、同人读回和缺 Eval 均报缺口', () => {
  for (const input of [{},example(),null]) assert.ok(audit(input).gaps.length);
  for (const key of ['skills','registry','triggers','runs']) assert.ok(audit({...snapshot(),[key]:[]}).gaps.includes(key+':缺清单'));
  const data = inventory([['101','default']]);
  const s = data.skills[0];
  s.mode = 'ai';
  data.triggers[0].kind = data.runs[0].kind = 'activity_run';
  delete data.costs; delete data.execution;
  s.script = 'none';
  s.eval.boundary = {na:'不涉及业务阈值'};
  assert.deepEqual(audit(data).gaps,[]);
  delete s.error;
  delete s.eval.wrong;
  s.eval.recovery = {na:' '};
  s.mode = 'script';
  data.registry[0].revision = 'main';
  data.runs[0].version = '1.1.0';
  data.runs[0].reader = data.runs[0].actor;
  const gaps = audit(data).gaps;
  for (const gap of ['101:职责或恢复','101:执行标签','101:eval.wrong','101:eval.recovery','101:登记不符','t0:运行偏差','t0:独立读回']) assert.ok(gaps.includes(gap),gap);
});

test('四项自检要求通用核验按活动运行，三项自检仍可单用', () => {
  const authors = [['workflow-authoring','default',undefined,'orchestration'],
    ['activity-authoring','default',undefined,'mixed'],['workflow-improvement','default',undefined,'mixed']];
  assert.ok(audit(inventory(authors),'--self-all').gaps.includes('workflow-verification:自检标签'));
  const data = inventory([...authors,['workflow-verification','default',undefined,'mixed']]);
  const trigger = data.triggers.at(-1), run = data.runs.at(-1);
  trigger.kind = run.kind = 'activity_run';
  assert.deepEqual(audit(data,'--self-all').gaps,[]);
  trigger.kind = run.kind = 'workflow_run';
  assert.ok(audit(data,'--self-all').gaps.includes('workflow-verification:核验须为活动'));
  trigger.kind = run.kind = 'activity_run';
  data.skills.at(-1).mode = 'orchestration';
  assert.ok(audit(data,'--self-all').gaps.includes('workflow-verification:自检标签'));
});

test('三技能自检要求全部标签和真实入口', () => {
  const data = inventory([['workflow-authoring','default',undefined,'orchestration'],
    ['activity-authoring','default',undefined,'mixed'],['workflow-improvement','default',undefined,'mixed']]);
  assert.deepEqual(audit(data,'--self').gaps,[]);
  data.skills.pop();
  data.skills[0].entry = 'old';
  assert.ok(audit(data,'--self').gaps.includes('workflow-improvement:自检标签'));
  assert.ok(audit(data,'--self').gaps.includes('workflow-authoring:自检标签'));
});

test('002 脚本共享须有活动回执，视觉与 AI 可无脚本，越界触发、缺证及恢复', () => {
  const data = inventory([['处理','default']]);
  assert.deepEqual(audit(data).gaps,[]);
  delete data.runs[0].activity_receipt;
  assert.deepEqual(audit(data).gaps,['t0:活动回执']);
  for (const mode of ['visual','ai']) {
    const s = data.skills[0];
    s.mode = mode;
    delete data.costs; delete data.execution;
    s.script = 'none';
    data.triggers[0].kind = data.runs[0].kind = 'script_run';
    assert.ok(audit(data).gaps.includes('处理:无脚本却触发脚本'));
    data.triggers[0].kind = data.runs[0].kind = 'activity_run';
    data.runs[0].status = 'error';
    assert.deepEqual(audit(data).gaps,['t0:实测']);
    data.runs[0].status = 'passed';
    assert.deepEqual(audit(data).gaps,[]);
  }
});

test('002 实际验收拒绝错读回，缺件待核，异常清除并重新核验后恢复', () => {
  const {spec,suite,runs,packet} = example();
  const original = structuredClone(packet.readback);
  const accept = () => verify(spec,suite,runs);
  packet.readback.output = {text:'旁单'};
  assert.equal(check(spec,packet).verdict,'FAIL');
  assert.throws(accept,/样例结论不符/);
  delete runs.trial.readback;
  assert.equal(check(spec,{order:packet.order,...runs.trial}).verdict,'UNKNOWN');
  assert.throws(accept,/样例结论不符/);
  runs.trial.readback = {...original,anomaly:'断线'};
  assert.throws(accept,/样例结论不符/);
  runs.trial.readback = original;
  assert.deepEqual(accept().results.map(r => r.verdict),['PASS','FAIL','UNKNOWN']);
});

test('可脚本化的清单没有整单费用不能通过', () => {
  const data = snapshot();
  data.runs[0].environment = 'isolated';
  assert.ok(audit(data).gaps.includes('daily:缺整单成本'));
  data.skills[0].mode = 'ai';
  data.skills[0].script = 'none';
  data.skills[0].scriptable = true;
  data.triggers[0].kind = data.runs[0].kind = 'activity_run';
  assert.ok(audit(data).gaps.includes('101-v1:未实现脚本'));
});

test('整单费用含缓存、主子与重试，探索和异常单列，独立文件必需', () => {
  const data = inventory([['101','default']]);
  assert.deepEqual(audit(data),{formal_release:false,gaps:[],metrics:[rates],costs:[
    {trigger:'t0',repeats:2,baseline:'87',reuse:'66',exploration:'33',exception:'33'}
  ]});
  assert.ok(invokeAudit(data).gaps.length);
  const dir = mkdtempSync(join(tmpdir(),'mismatch-'));
  try {
    const path = join(dir,'trusted');
    writeFileSync(path,JSON.stringify(data.costs));
    data.costs[0].orders[1].charges[0].input = 0;
    assert.ok(invokeAudit(data,'--costs',path).gaps.length);
  } finally {
    rmSync(dir,{recursive:true});
  }
});

test('成本不得通过局部省钱、降质、漏账或不可比样本过关', () => {
  for (const change of [
    (o,p) => p.orders.splice(2,1), (o,p) => p.orders.shift(),
    (o,p) => p.source = 'ledger/1', (o,p) => p.reader = 'runner',
    o => o.scope = 'activity', o => o.steps.pop(), o => o.receipts.pop(), o => o.status = 'failed',
    o => o.quality_pass = false, o => o.score--, o => o.normal = false, o => o.reused = false,
    o => delete o.script_receipt, o => o.implementation.revision = 'c'.repeat(40),
    o => o.rates.output++, o => o.charges.pop(), o => o.charges.splice(1,1),
    o => delete o.charges[1].cache_write, o => o.charges[2].output = 29,
    o => o.charges[1].cache_read += 108, o => o.charges[1].input = -1,
    o => o.charges.push(o.charges[0]), (o,p) => o.ref = p.orders[2].ref,
    ...['workload','quality','model','pricing','environment','workflow_id','revision'].map(k => o => o[k] = 'different')
  ]) {
    const data = inventory([['101','default']]);
    const plan = data.costs[0];
    change(plan.orders[1],plan);
    assert.ok(audit(data).gaps.length,String(change));
  }
});

for (const mode of ['mixed','orchestration','tool','ai','visual']) {
  test(mode+' 无脚本时核对适用性，缺账不输出虚假费用', () => {
    const data = snapshot();
    Object.assign(data.skills[0],{mode,script:'none'});
    data.triggers[0].kind = data.runs[0].kind = 'workflow_run';
    data.runs[0].environment = 'isolated';
    const expected = ['mixed','orchestration'].includes(mode) ? ['101-v1:脚本适用性'] : [];
    assert.deepEqual(audit(data).gaps,expected);
    data.skills[0].scriptable = false;
    assert.deepEqual(audit(data).gaps,[]);
    data.skills[0].scriptable = true;
    const report = audit(data);
    assert.ok(report.gaps.includes('101-v1:未实现脚本'));
    assert.deepEqual(report.costs,[]);
  });
}

function splitBilling() {
  const data = inventory([['101','default']]);
  const plan = data.costs[0];
  const terms = {
    model:{main:'A',review:'A',collect:'B'},
    pricing:{version:'v1',currency:'USD',precision:6},
    rates:{A:plan.rates,B:{input:5,cache_write:7,cache_read:6,output:8}}
  };
  Object.assign(plan,terms);
  for (const order of plan.orders) {
    Object.assign(order,structuredClone(terms));
    order.children = ['review','collect'];
    for (const charge of order.charges) charge.model = 'A';
    const child = order.charges[1];
    child.agent = 'review';
    order.charges.push({...child,ref:order.ref+'/collect',agent:'collect',model:'B'});
  }
  return data;
}

test('主子可共享模型，异价子任务按实际模型计入整单', () => {
  assert.deepEqual(audit(splitBilling()),{formal_release:false,gaps:[],metrics:[rates],costs:[
    {trigger:'t0',repeats:2,baseline:'164',reuse:'130',exploration:'65',exception:'65'}
  ]});
});

test('分模型核算拒绝改口径、漏账、重复、降质和按主模型误算的降本', () => {
  for (const change of [
    o => o.model.collect = 'A', o => o.rates.B.output++, o => o.pricing.currency = 'EUR',
    o => o.pricing.precision++, o => o.charges[3].model = 'A',
    o => o.charges[2].model = 'B', o => o.charges.splice(2,1),
    o => { o.children.pop(); o.charges.pop(); },
    o => o.charges.push(o.charges[3]), o => o.score--,
    o => o.charges[3].cache_read += 33,
    (o,p) => { for (const row of [p,...p.orders]) delete row.rates.B.cache_read; },
    (o,p) => { for (const row of [p,...p.orders]) delete row.model.main; },
    (o,p) => { for (const row of [p,...p.orders]) delete row.pricing.currency; }
  ]) {
    const data = splitBilling();
    const plan = data.costs[0];
    change(plan.orders[1],plan);
    assert.ok(audit(data).gaps.length,String(change));
  }
});
function execution(plan) {
  const orders = plan.orders.filter(o => ['reuse','exception'].includes(o.phase)).map(o => {
    const {ref,actor,reader,readback} = o;
    const normal = o.phase === 'reuse';
    const call = {kind:'run',input_sha256:plan.opportunities[0].input_sha256,loaded_sha256:plan.script.sha256,
      actor,initiator:'agent',decision:ref+'/invoke',ref:o.script_receipt ?? ref+'/script',
      implementation:structuredClone(plan.script),status:normal?'ok':'failed',
      output:ref+'/output',check:ref+'/inspect',verified:normal};
    const recovery = {actor,reason:'输出异常',takeover:ref+'/takeover',effect:'absent',probe:ref+'/probe',
      mode:'visual',action:ref+'/fix',output:ref+'/fixed',check:ref+'/recheck',verified:true};
    return {ref,actor,reader,readback,environment:plan.environment,delivery:'passed',steps:[
      {id:plan.steps[0],agent:'general',receipt:o.receipts[0],call,...(!normal && {recovery})},
      {id:'deliver',agent:'general',receipt:o.receipts[1],manual:'现场决定'}
    ]};
  });
  return {trigger:plan.trigger,freeze:plan.ref,source:'events',orders,workflow_id:plan.workflow_id,
    workflow_key:plan.workflow_key,bindings:{default:'general',workflows:{}},
    activities:plan.opportunities.map(({id,scriptable}) => ({id,key:id,scriptable}))};
}

function indexed(number) {
  const data = inventory([[number,'default']]);
  const plan = data.costs[0], log = data.execution[0];
  const path = '../../business-skills/zenithjoy/services/phone-adb-controller/skills/douyin-leadgen-';
  const index = JSON.parse(readFileSync(new URL(path+number+'/references/activity-methods.json',import.meta.url)));
  plan.workflow_key = log.workflow_key = index.workflow_key;
  log.activities = index.activities.map(({activity_ref},i) => {
    const key = activity_ref.split('.').at(-1);
    return {key,id:number === '102' ? (key === 'dedup' ? 'read' : key === 'cleanup' ? 'deliver' : key) : plan.steps[i],
      scriptable:number === '102' ? key !== 'qualification' : i === 0};
  });
  for (const slot of plan.opportunities) slot.key = log.activities.find(a => a.id === slot.id).key;
  log.bindings = JSON.parse(readFileSync(new URL('../../agents/bindings.json',import.meta.url)));
  for (const order of log.orders) for (const step of order.steps) step.agent = 'operator';
  return data;
}

test('104 只读冻结两步，实际四步覆盖不得通过，允许两步和默认角色', () => {
  const data = indexed('104-readonly');
  const log = data.execution[0], binding = log.bindings.workflows[log.workflow_key];
  assert.ok(audit(data).gaps.some(g => g.includes('send_dm')));
  delete binding.activities.send_dm;
  delete binding.activities.write_back;
  assert.deepEqual(audit(data).gaps,[]);
  delete binding.activities;
  assert.ok(audit(data).gaps.length);
  binding.agent = 'operator';
  assert.deepEqual(audit(data).gaps,[]);
  log.bindings = {default:'operator',workflows:{}};
  assert.deepEqual(audit(data).gaps,[]);
  log.activities[0].key = 'other';
  assert.ok(audit(data).gaps.length);
  log.activities[0].key = 'preflight';
  delete log.bindings;
  assert.ok(audit(data).gaps.length);
});

test('102 仅去重与交件未覆盖冻结五步', () => {
  const data = indexed('102');
  const log = data.execution[0];
  assert.ok(audit(data).gaps.some(g => g.includes('整单活动')));
  const plan = data.costs[0];
  const dedup = plan.opportunities[0];
  plan.steps = log.activities.map(a => a.id);
  plan.opportunities = log.activities.map(({id,key,scriptable}) => {
    if (key === 'dedup') return dedup;
    if (!scriptable) return {id,key,scriptable,reason:'语义判定',existing:null,tool:null};
    const tool = {...plan.script,entry:key};
    return {...dedup,id,key,existing:tool,tool};
  });
  for (const order of plan.orders) {
    order.steps = plan.steps;
    order.receipts = order.steps.map(id => order.ref+'/'+id);
  }
  for (const event of log.orders) {
    const [original] = event.steps;
    event.steps = plan.opportunities.map(({id,tool}) => {
      if (id === 'read') return original;
      const receipt = event.ref+'/'+id;
      if (!tool) return {id,receipt,agent:'analyst',manual:'核对语义'};
      const call = {...original.call,implementation:tool,status:'ok',verified:true,
        ref:receipt+'/run',decision:receipt+'/decide',output:receipt+'/output',check:receipt+'/check'};
      return {id,receipt,agent:'operator',call};
    });
  }
  assert.deepEqual(audit(data).gaps,[]);
  assert.deepEqual(audit(data).metrics[0].coverage,[8,8]);
  const collection = log.orders[0].steps[3];
  collection.call.kind = 'show';
  assert.ok(audit(data).gaps.length);
  for (const event of log.orders) {
    delete event.steps[3].call;
    event.steps[3].manual = '手动代替';
  }
  Object.assign(plan.opportunities[3],{tool:null,existing:null,scriptable:false});
  assert.ok(audit(data).gaps.some(g => g.includes('collection')));
});

test('样例或生产流水不能混入隔离整单', () => {
  for (const environment of ['simulation','production',undefined]) {
    const data = inventory([['102','default']]);
    data.execution[0].orders[0].environment = environment;
    assert.ok(audit(data).gaps.length);
  }
});

test('调用须实跑，核对实际输入和实载版本', () => {
  for (const change of [c => c.kind = 'show', c => delete c.kind, c => delete c.input_sha256,
    c => c.input_sha256 = 'b'.repeat(64), c => delete c.loaded_sha256, c => c.loaded_sha256 = 'c'.repeat(64)]) {
    const data = inventory([['102','default']]);
    change(data.execution[0].orders[0].steps[0].call);
    assert.ok(audit(data).gaps.length,String(change));
  }
});

const rates = {trigger:'t0',coverage:[2,2],reuse:[2,2],success:[2,2],recovery:[1,1]};

function repaired() {
  const data = inventory([['101','default']]);
  const plan = data.costs[0], log = data.execution[0];
  const slot = plan.opportunities[0];
  slot.existing = {...slot.tool,version:'0.9.0',revision:'c'.repeat(40)};
  slot.upgrade = {reason:'修复分页',check:'suite/repair'};
  const fault = plan.orders.pop();
  plan.orders.splice(1,0,fault);
  fault.implementation = structuredClone(slot.existing);
  const event = log.orders.pop();
  log.orders.unshift(event);
  const step = event.steps[0];
  step.call.implementation = structuredClone(slot.existing);
  Object.assign(step.recovery,{mode:'rewrite',implementation:structuredClone(slot.tool),verified_at:21});
  for (const [i,order] of plan.orders.entries()) {
    order.task_id = 'task/'+i;
    order.started_at = (i+1)*10;
    const row = log.orders.find(e => e.ref === order.ref);
    if (!row) continue;
    Object.assign(row,{task_id:order.task_id,started_at:order.started_at});
    if (order.phase === 'reuse') row.steps[0].call.repair = step.recovery.check;
  }
  return data;
}

test('修好当次且已有旧版复跑，仍缺修复版后续新单', () => {
  const data = inventory([['101','default']]);
  const fix = data.execution[0].orders[2].steps[0].recovery;
  Object.assign(fix,{mode:'rewrite',implementation:{...data.costs[0].script,version:'next',revision:'d'.repeat(40)}});
  const result = audit(data);
  assert.deepEqual(result.metrics[0].recovery,[1,1]);
  assert.deepEqual(result.metrics[0].repair_reuse,[0,1]);
  assert.ok(result.gaps.length);
});

test('修复版由 Agent 在后续独立整单调用，分开核对恢复和复用', () => {
  const result = audit(repaired());
  assert.deepEqual(result.gaps,[]);
  assert.deepEqual(result.metrics,[{...rates,reuse:[0,2],repair_reuse:[1,1]}]);
  assert.equal(result.costs[0].repeats,2);
});

test('不能冒领同单、早于复验、错版、漏账或用自报抵扣修复版缺证', () => {
  for (const change of [
    (o,e,f) => o.task_id = e.task_id = f.task_id,
    (o,e) => o.started_at = e.started_at = 21,
    (o,e) => delete e.task_id, (o,e) => delete e.steps[0].call.repair,
    (o,e) => e.steps[0].call.initiator = 'timer',
    (o,e,f) => e.steps[0].call.implementation = f.steps[0].call.implementation,
    (o,e,f) => e.steps[0].call.check = f.steps[0].recovery.check,
    (o,e,f) => f.steps[0].recovery.implementation.entry = 'other',
    (o,e,f) => delete f.steps[0].recovery.verified_at,
    (o,e) => e.delivery = 'unknown', o => o.charges.pop(), o => o.score--
  ]) {
    const data = repaired();
    const [fault,first] = data.execution[0].orders;
    change(data.costs[0].orders[2],first,fault);
    const report = audit(data);
    assert.ok(report.gaps.length,String(change));
    assert.equal(report.metrics[0]?.repair_reuse?.[0] ?? 0,0);
  }
});

test('旧账单即使声称复用也不能代替调用和恢复原件', () => {
  const data = inventory([['101','default']]);
  delete data.execution;
  const dir = mkdtempSync(join(tmpdir(),'old-'));
  try {
    const path = join(dir,'cost');
    writeFileSync(path,JSON.stringify(data.costs));
    assert.ok(invokeAudit(data,'--costs',path).gaps.length);
  } finally { rmSync(dir,{recursive:true}); }
});

test('按冻结机会逐单计数，人工步骤不算调用，无适用旧版不算满分', () => {
  const data = inventory([['101','default']]);
  const plan = data.costs[0];
  plan.opportunities[0].existing = null;
  plan.opportunities[1].scriptable = true;
  plan.opportunities[1].existing = plan.script;
  const report = audit(data);
  assert.ok(report.gaps.some(g=>g.includes('deliver')));
  assert.deepEqual(report.metrics,[{...rates,coverage:[2,4],reuse:[0,2]}]);
  plan.opportunities[1].existing = null;
  assert.deepEqual(audit(data).metrics[0].reuse,[0,0]);
  assert.ok(audit(data).gaps.length);
  plan.opportunities[1].scriptable = false;
  assert.deepEqual(audit(data).gaps,[]);
  const event = data.execution[0].orders[0];
  event.delivery = 'unknown';
  assert.deepEqual(audit(data).metrics[0].success,[2,2]);
  assert.ok(audit(data).gaps.length);
  event.steps[0].call.verified = false;
  assert.deepEqual(audit(data).metrics[0].success,[1,2]);
});

test('替换适用版本须有升级依据和独立复验，不算原版复用', () => {
  const data = inventory([['101','default']]);
  const plan = data.costs[0];
  const slot = plan.opportunities[0];
  slot.existing = {...slot.tool,version:'old',revision:'e'.repeat(40)};
  assert.ok(audit(data).gaps.length);
  slot.upgrade = {reason:'旧版不支持分页',check:plan.ref};
  assert.ok(audit(data).gaps.length);
  slot.upgrade.check = 'retest/分页';
  assert.deepEqual(audit(data).gaps,[]);
  assert.deepEqual(audit(data).metrics,[{...rates,reuse:[0,2]}]);
  slot.existing.revision = slot.tool.revision;
  assert.ok(audit(data).gaps.length);
});

test('探索不能标为正常复跑', () => {
  const data = inventory([['101','default']]);
  data.costs[0].orders.find(o=>o.phase==='exploration').normal = true;
  assert.ok(audit(data).gaps.length);
});

test('查证后可视觉接管或仅读回已生效结果', () => {
  for (const mode of ['visual','readback']) {
    const data = inventory([['101','default']]);
    const step = data.execution[0].orders[2].steps[0];
    step.call.status = 'unknown';
    const fix = step.recovery;
    fix.mode = mode;
    delete fix.implementation;
    if (mode === 'readback') fix.effect = 'confirmed';
    assert.deepEqual(audit(data).gaps,[]);
  }
});

test('执行原件不能由清单自证', () => {
  const data = inventory([['101','default']]);
  const dir = mkdtempSync(join(tmpdir(),'execution-'));
  try {
    const costs = join(dir,'costs'), log = join(dir,'execution');
    writeFileSync(costs,JSON.stringify(data.costs));
    writeFileSync(log,JSON.stringify(data.execution));
    const checkLog = () => invokeAudit(data,'--costs',costs,'--execution',log);
    assert.deepEqual(checkLog().gaps,[]);
    data.execution[0].orders[0].steps[0].call.check += '/other';
    assert.ok(checkLog().gaps.length);
  } finally { rmSync(dir,{recursive:true}); }
});

test('拒绝只读源码、重复计数、无人发起、伪成功、盲重试和未验新版', () => {
  for (const change of [
    (s,f,l,p) => delete p.opportunities, (s,f,l,p) => p.opportunities.pop(),
    (s,f,l) => l.source = 'billing', (s,f,l) => l.freeze = 'other',
    (s,f,l) => l.orders.pop(), (s,f,l,p) => {l.orders.pop(); p.orders.pop();},
    (s,f,l) => l.orders[0].steps.push(s), (s,f,l) => l.orders[1].steps[0].call.check = s.call.check,
    s => delete s.call, s => s.call.initiator = 'timer', s => delete s.call.actor,
    s => delete s.call.decision, s => s.call.ref = 'source', s => s.call.implementation.version = 'old',
    s => s.call.status = 'failed', s => s.call.verified = false, s => delete s.call.check,
    s => s.call.check = s.call.output, s => s.receipt = 'other',
    (s,f,l,p) => delete p.orders[4].implementation,
    (s,f,l,p) => p.orders[4].implementation.revision = 'b'.repeat(40),
    (s,f,l) => f.recovery.check = l.source, (s,f,l,p) => f.recovery.output = p.source,
    (s,f) => delete f.recovery, (s,f) => f.recovery.actor = 'script',
    (s,f) => delete f.recovery.probe, (s,f) => f.recovery.effect = 'unknown',
    (s,f) => f.recovery.effect = 'confirmed', (s,f) => f.recovery.verified = false,
    (s,f) => f.recovery.implementation = f.call.implementation,
    (s,f) => f.recovery.check = f.call.check, (s,f) => delete f.recovery.takeover,
    (s,f) => {delete f.recovery; f.call.status = 'ok'; f.call.verified = true;}
  ]) {
    const data = inventory([['101','default']]);
    const log = data.execution[0];
    change(log.orders[0].steps[0],log.orders[2].steps[0],log,data.costs[0]);
    assert.ok(audit(data).gaps.length,String(change));
  }
});

for (const action of ['write','cost','send']) test('002 可观察作用按原件核验 '+action, () => {
  const {spec,state,plan,packages,trial} = effectExample(action,false);
  const packet = trial.steps.trim;
  const assess = p => check(spec,p,structuredClone(p.readback)).verdict;
  assert.equal(assess(packet),'PASS');
  assert.equal(check(spec,packet).verdict,'UNKNOWN');
  assert.equal(check(spec,packet,packet.readback).verdict,'UNKNOWN');
  for (const [edit,want] of [
    [p=>p.delivery.object_id='别的对象','FAIL'],
    [p=>p.readback.output.text='实错','FAIL'],
    [p=>p.order.semantic=true,'UNKNOWN'],
    [p=>delete p.order.semantic,'UNKNOWN'],
    [p=>delete p.readback,'UNKNOWN'],
    [p=>p.readback.at=1,'UNKNOWN'],
    [p=>p.delivery.phase='另一阶段','FAIL'],
    [p=>p.delivery.side_effects=[],'FAIL']
  ]) {
    const p = structuredClone(packet);
    edit(p);
    assert.equal(assess(p),want);
  }
  trial.order.fingerprint = trial.readback.fingerprint = digest(compose(state,plan,packages).definition);
  const originals = sampleOriginals(trial);
  const run = () => replay(state,plan,packages,trial,originals);
  assert.equal(run().verdict,'PASS');
  packet.delivery.object_id = '换对象';
  assert.equal(run().verdict,'FAIL');
  packet.delivery.object_id = packet.order.object_id;
  originals.readback[1] = packet.readback;
  assert.equal(run().verdict,'UNKNOWN');
});

test('只读原单要求语义时不能沿用无判断的样例', () => {
  const {spec,packet} = example();
  packet.order.semantic = true;
  assert.equal(check(spec,packet).verdict,'UNKNOWN');
});

test('独立 compose 与 replay 各验全套，回放同一包不重复 check', t => {
  const dir = mkdtempSync(join(tmpdir(),'verify-calls-'));
  t.after(()=>rmSync(dir,{recursive:true,force:true}));
  const x = example();
  for (const key of ['state','plan','packages','trial','originals']) {
    writeFileSync(join(dir,key),JSON.stringify(x[key]));
  }
  for (const command of ['compose','replay']) {
    const coverage = join(dir,command);
    const args = command === 'compose' ? ['state','plan','packages'] : ['state','plan','packages','trial','originals'];
    const result = spawnSync(process.execPath,[fileURLToPath(new URL('../scripts/compose.mjs',import.meta.url)),command,...args],
      {cwd:dir,encoding:'utf8',env:{...process.env,NODE_V8_COVERAGE:coverage}});
    assert.equal(result.status,0,result.stdout+result.stderr);
    const scripts = JSON.parse(readFileSync(join(coverage,readdirSync(coverage)[0]))).result;
    const calls = scripts.find(s=>s.url.endsWith('/activity-authoring/scripts/activity.mjs'))
      .functions.find(f=>f.functionName==='check').ranges[0].count;
    assert.equal(calls,Object.values(x.packages).reduce((n,p)=>n+p.suite.cases.length,0),command+' 实际调用 '+calls);
  }
});
