import { test } from 'node:test';
import assert from 'node:assert/strict';
import { randomUUID } from 'node:crypto';
import { draft, digest, verify, check } from '../../activity-authoring/scripts/activity.mjs';
import { compose, replay } from '../scripts/compose.mjs';
import { createAuthoringClient } from '../scripts/client.mjs';
import { example } from './example.mjs';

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
  const {state,plan,packages,trial} = example();
  assert.deepEqual(compose(state,plan,{}).gaps.map(g => g.skill),['activity-authoring','activity-authoring']);
  assert.equal(replay(state,plan,packages,trial).verdict,'PASS');
  trial.readback.output = {text:'错误'};
  assert.equal(replay(state,plan,packages,trial).verdict,'FAIL');
  delete trial.readback;
  assert.equal(replay(state,plan,packages,trial).verdict,'UNKNOWN');
  trial.steps.upper.order.input = {text:'绕过上游'};
  assert.throws(() => replay(state,plan,packages,trial),/上游/);
  plan.output_mapping.text = '$activity.none.text';
  assert.throws(() => compose(state,plan,packages),/连线/);
});

test('共享活动须对照目录、冻结指纹与复用决定', () => {
  const {state,plan,packages,spec,suite,runs} = example();
  const row = {id:randomUUID(),contract_sha256:'a'.repeat(64),status:'active',contract:draft(spec).activity};
  state.catalog.activities.push(row);
  spec.operation = 'reuse';
  spec.shared = {id:row.id,version_id:randomUUID(),sha256:row.contract_sha256};
  const {fingerprint} = draft(spec);
  suite.fingerprint = fingerprint;
  for (const c of suite.cases) c.order.fingerprint = fingerprint;
  for (const run of Object.values(runs)) for (const r of Object.values(run)) r.fingerprint = fingerprint;
  assert.throws(() => compose(state,plan,packages),/共享/);
  state.outputs.reuse.candidates.push({kind:'activity',id:row.id,decision:'reuse'});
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
  const {state,plan,packages,trial} = example();
  const run = () => replay(state,plan,packages,trial);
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
