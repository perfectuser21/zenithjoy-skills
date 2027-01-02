import {test} from 'node:test';
import assert from 'node:assert/strict';
import {createHash,randomUUID} from 'node:crypto';
import {execFileSync} from 'node:child_process';
import {createAuthoringClient,main} from '../scripts/client.mjs';
import {selfDefinition} from '../scripts/self-definition.mjs';
import {digest} from '../../activity-authoring/scripts/definition.mjs';

const stages = ['intake','reuse','compose','build','verify','register'];
function fixture(previous) {
  const id = randomUUID(), workflow_id = previous?.workflow_id ?? randomUUID();
  const capabilityId = previous?.capability_id ?? randomUUID(), skillId = previous?.runtime.skill_id ?? randomUUID();
  const old = previous ?? selfDefinition({capabilityId,skillId,revision:'76dabe3cf693a1af118136fb3801f954a66795ac'});
  const activities = old.activities.map((a,i) => {
    const contract = {...a,workflow_authoring:{source:old.source,runtime:old.runtime,workflow_key:old.key}};
    return {id:previous?.activity_ids[i] ?? randomUUID(),workflow_id,name:a.name,activity_key:old.key+'.'+a.key,executor_kind:'agent',
      status:'active',contract,contract_sha256:digest(contract)};
  });
  const catalog = {activities,skills:[{id:skillId,status:'active',name:'workflow-authoring',location:'workflow-authoring/SKILL.md'}],
    workflows:[{id:workflow_id,key:old.key,name:old.name,version:old.version,capability_id:capabilityId,status:'active'}]};
  const request = {actor:'管理者',goal:'更新入口',operation:'update',request_key:id,workflow_id,expected_version:old.version};
  const state = {schema_version:1,request,stage:'intake',revision:0,outputs:{},receipts:[]};
  const task = {id,status:'in_progress',payload:{workflow_authoring:true,source:'workflow-authoring',mode:'headed'},
    claimed_by:'workflow-authoring:'+createHash('sha256').update(JSON.stringify(request.request_key)).digest('hex').slice(0,24),result:{workflow_authoring:state}};
  const validation = {id:randomUUID(),status:'completed',result:{workflow_validation:{
    actor:'核验人',activity_keys:[...stages],verdict:'PASS',evidence_refs:['独立运行/1']}}};
  const writes = [], live = {};
  const fetch = async (url,{method,body}) => {
    const path = new URL(url).pathname.split('/').slice(-2).join('/');
    const reply = data => ({ok:true,json:async () => structuredClone(data)});
    if (method === 'GET') {
      if (path.endsWith('/workflows')) {
        assert.equal(new URL(url).searchParams.get('capability_id'),capabilityId);
        const d=structuredClone(state.outputs.compose.definition);
        const rows=d.activities.map((a,i)=>{
          const contract={...a,workflow_authoring:{source:d.source,runtime:d.runtime,workflow_key:d.key}};
          return {id:activities[i].id,sequence_no:i+1,status:'active',activity_key:d.key+'.'+a.key,contract,contract_sha256:digest(contract)};
        });
        live.edit?.(rows);
        return reply({workflows:[{...catalog.workflows[0],version:d.version,activities:rows,...live.frozen}]});
      }
      if (path === 'tasks/'+id) return reply(task);
      if (path === 'tasks/'+validation.id) return reply(validation);
      assert.equal(path,'runs/'+id);
      return reply(state);
    }
    const input = JSON.parse(body);
    writes.push(input);
    if (method === 'PATCH') {
      assert.equal(path,'tasks/'+id);
      return reply(input);
    }
    assert.equal(path,id+'/submit');
    assert.equal(method,'POST');
    const {stage,revision,output,submission_id} = input;
    assert.equal(stage,state.stage);
    assert.equal(revision,state.revision);
    if (stage === 'intake') state.catalog = catalog;
    if (stage === 'compose') {
      output.definition_sha256 = digest(output.definition);
      validation.result.workflow_validation.definition_sha256 = output.definition_sha256;
    }
    if (stage === 'verify') output.validation = structuredClone(validation.result.workflow_validation);
    if (stage === 'register') {
      assert.deepEqual(output,{});
      Object.assign(output,{task_id:id,workflow_id,key:old.key,version:state.outputs.compose.definition.version,activity_ids:activities.map(a => a.id),
        runtime:state.outputs.compose.definition.runtime,definition_sha256:state.outputs.compose.definition_sha256,readback_verified:true});
      if (request.registration_protocol) {
        const {source} = state.outputs.compose.definition;
        live.frozen = {source_repo:source.repo,source_path:source.ref,current_definition_version_id:randomUUID()};
        Object.assign(output,{registration_protocol:request.registration_protocol,current_definition_version_id:live.frozen.current_definition_version_id});
      }
    }
    state.outputs[stage] = output;
    state.receipts.push({stage,revision:++state.revision,output,submission_id,actor:request.actor});
    state.stage = stages[state.revision] ?? 'completed';
    if (stage === 'register') throw new Error('登记后断线');
    return reply({state});
  };
  const client = createAuthoringClient({token:'',fetch});
  const submit = (stage,data) => client.submit(id,stage,data);
  async function intakeAndReuse() {
    await submit('intake',{goal:request.goal,inputs:['原单'],outputs:['回执'],acceptance:['核对入口'],capability_id:capabilityId});
    const candidate = (kind,id,decision) => ({kind,id,decision,reason:'保留身份'});
    await submit('reuse',{search_terms:[old.key],candidates:[candidate('workflow',workflow_id,'adapt'),
      candidate('skill',skillId,'reuse'),...activities.map(a => candidate('activity',a.id,'adapt'))]});
  }
  async function prepare() {
    await intakeAndReuse();
    return client.selfUpdate(id);
  }
  return {id,client,state,task,validation,prepare,submit,writes,intakeAndReuse,fetch,live};
}

test('001 六阶段只登记一次，重复提交及断线读回，错序不收尾，恢复后交接',async () => {
  const {id,client,state,validation,prepare,submit,writes} = fixture();
  const output = await prepare(), d = output.definition;
  assert.deepEqual(d.activities.map(a => a.key),stages);
  assert.deepEqual(d.activities.map(a => a.mutation_intent),['none','none','none','none','none','write']);
  assert.equal(d.activities.at(-1).action,'brain.workflow-authoring.register');
  assert.equal(d.runtime.entrypoint,'Codex:workflow-authoring');
  assert.equal(d.source.revision,execFileSync('git',['rev-parse','HEAD'],{encoding:'utf8'}).trim());
  assert.equal(d.channel,'internal');
  assert.equal(d.form,'openclaw_skill');
  assert.equal(d.version,'1.1.0');
  for (const a of d.activities) {
    assert.deepEqual(Object.keys(a.input_mapping),a.input_schema.required);
    assert.ok(a.output_schema.required.length && a.boundary && a.failure && a.idempotency && a.readback && a.retry_if);
  }
  await submit('compose',output);
  assert.equal((await submit('compose',output)).replayed,true);
  await submit('build',{implementation_task_ids:[randomUUID()],reuse_only:false,evidence_refs:['开发回执']});
  await assert.rejects(submit('register',{}),/阶段/);
  await assert.rejects(submit('verify',{validation_task_id:id}),/自签/);
  const verify = () => submit('verify',{validation_task_id:validation.id});
  const original = structuredClone(validation);
  for (const bad of [{actor:'管理者'},{activity_keys:['intake']},{evidence_refs:[]},{definition_sha256:'错版'},{verdict:'FAIL'}]) {
    validation.result.workflow_validation = {...original.result.workflow_validation,...bad};
    await assert.rejects(verify,/独立/);
  }
  Object.assign(validation,original);
  await verify();
  await assert.rejects(submit('register',{send:true}),/空对象/);
  validation.status = 'pending';
  await assert.rejects(submit('register',{}),/独立/);
  validation.status = 'completed';
  await assert.rejects(submit('register',{}),/登记后断线/);
  assert.equal((await submit('register',{})).replayed,true);
  state.outputs.register.activity_ids.reverse();
  await assert.rejects(client.finish(id),/读回/);
  assert.deepEqual(writes.map(w => w.stage),stages);
  state.outputs.register.activity_ids.reverse();
  assert.equal((await client.finish(id)).result.handoff.verdict,'PASS');
});

test('001 拒绝隔离包、冒名、改版、插入动作、额外字段和来源漂移，零追加写入',async () => {
  const f = fixture();
  const output = await f.prepare();
  for (const change of [
    x => x.formal_release=false, x => x.definition.formal_release=false, x => x.definition.baseline={},
    x => x.definition.key='other', x => x.definition.source.revision='a'.repeat(40),
    x => x.definition.runtime.entrypoint='其他', x => x.definition.version='1.2.0',
    x => x.definition.activities.reverse(), x => x.definition.activities.pop(),
    x => x.definition.activities.push({action:'send'}), x => x.definition.activities[1].side_effects='cost',
    x => x.definition.activities[0].implementation.ref='外部', x => x.definition.activities[0].fingerprint='',
    x => x.definition.activities[5].action='write', x => delete x.definition.activities[5].mutation_intent,
    x => x.definition.activities[5].authorization_ref='自签', x => x.definition.activities[5].extra={send:true},
  ]) {
    const changed = structuredClone(output);
    change(changed);
    await assert.rejects(f.submit('compose',changed),/隔离|原生/);
  }
  assert.equal(f.writes.length,2);
  for (const change of [
    x => x.task.claimed_by='他人',x => x.task.payload.source='外部',x => x.task.id=randomUUID(),
    x => x.state.request.operation='create',x => x.state.request.workflow_id=randomUUID(),
    x => x.state.request.expected_version='1.0.1',x => x.state.receipts[0].actor='其他',
    x => x.state.catalog.workflows.push(x.state.catalog.workflows[0]),x => x.state.catalog.skills[0].status='planned',
    x => x.state.catalog.activities[0].contract.implementation.ref='伪造',x => x.state.outputs.reuse.candidates.pop()
  ]) {
    const x = fixture();
    const candidate = await x.prepare();
    change(x);
    await assert.rejects(x.submit('compose',candidate));
    assert.equal(x.writes.length,2);
  }
});

test('001 普通只读仍可提交，外部写入、发送、计费和伪装原生动作均无请求',async () => {
  const state = {stage:'compose',request:{operation:'create'},receipts:[],revision:2};
  const writes = [], live = {};
  const client = createAuthoringClient({token:'',fetch:async (_,options) => {
    if (options.method !== 'GET') writes.push(options.body);
    return {ok:true,json:async () => state};
  }});
  const id = randomUUID();
  const submit = a => client.submit(id,'compose',{definition:{key:'other',activities:[a]}});
  for (const a of [{mutation_intent:'write'},{side_effects:'send'},{action:'cost'},
    {key:'register',action:'brain.workflow-authoring.register',mutation_intent:'write'}]) {
    await assert.rejects(submit(a),/隔离/);
  }
  assert.equal(writes.length,0);
  await submit({mutation_intent:'none'});
  assert.equal(writes.length,1);
});

test('001 CLI 连续升级保留身份，每单冻结后换客户端续跑，错版读回不能结单',async t => {
  let previous;
  for (const version of ['1.1.0','1.1.1','1.1.2']) {
    const f = fixture(previous);
    await f.intakeAndReuse();
    const mock = t.mock.method(globalThis,'fetch',f.fetch);
    const output = await main(['self-update','--task-id',f.id]);
    mock.mock.restore();
    const d = output.definition;
    assert.equal(d.version,version);
    assert.deepEqual(d.activities.map(a => a.key),stages);
    assert.ok(d.activities.every(a => a.implementation.version === version && a.implementation.revision === d.source.revision));
    assert.ok(d.activities.at(-1).authorization_ref.endsWith(f.id));
    if (previous) {
      assert.deepEqual(d.runtime,previous.runtime);
      assert.deepEqual(d.activities.map(a => a.acceptance),previous.activities.map(a => a.acceptance));
      await assert.rejects(f.submit('compose',{definition:{...d,version:previous.version}}),/原生/);
    }
    await f.submit('compose',output);
    const resumed = createAuthoringClient({token:'',fetch:f.fetch});
    const submit = (stage,data) => resumed.submit(f.id,stage,data);
    assert.equal((await submit('compose',output)).replayed,true);
    await submit('build',{implementation_task_ids:[randomUUID()],reuse_only:false,evidence_refs:['开发回执']});
    await submit('verify',{validation_task_id:f.validation.id});
    await assert.rejects(submit('register',{}),/登记后断线/);
    const receipt = f.state.outputs.register;
    receipt.version = f.state.request.expected_version;
    await assert.rejects(resumed.finish(f.id),/读回/);
    assert.deepEqual(f.writes.map(w => w.stage),stages);
    receipt.version = version;
    f.live.edit=rows=>{rows[1].contract.implementation.revision='a'.repeat(40);rows[1].contract_sha256=digest(rows[1].contract)};
    await assert.rejects(resumed.finish(f.id),/目录/);
    f.live.edit=rows=>rows.pop();
    await assert.rejects(resumed.finish(f.id),/目录/);
    delete f.live.edit;
    const finished = await resumed.finish(f.id);
    assert.ok(finished.result.summary.includes(version));
    if (previous) {
      assert.equal(receipt.workflow_id,previous.workflow_id);
      assert.deepEqual(receipt.activity_ids,previous.activity_ids);
    }
    previous = {...d,workflow_id:receipt.workflow_id,activity_ids:receipt.activity_ids};
  }
});

test('001 已升级目录即使重算合同摘要，合同、来源、授权和版本漂移仍拒绝',async () => {
  const first = fixture();
  const {definition} = await first.prepare();
  const previous = {...definition,workflow_id:first.state.request.workflow_id,
    activity_ids:first.state.catalog.activities.map(a => a.id)};
  for (const [index,change] of [
    [0,c => c.boundary='允许写入'],
    [1,c => c.workflow_authoring.source.revision='b'.repeat(40)],
    [2,c => c.implementation.version='1.0.0'],
    [3,c => c.implementation.revision='c'.repeat(40)],
    [4,c => c.input_schema.required.pop()],
    [5,c => c.authorization_ref='自签'],
    [5,c => c.action='send'],
  ]) {
    const f = fixture(structuredClone(previous));
    await f.intakeAndReuse();
    const row = f.state.catalog.activities[index];
    change(row.contract);
    row.contract_sha256 = digest(row.contract);
    await assert.rejects(f.client.selfUpdate(f.id),/合同|来源|授权|版本/);
    assert.deepEqual(f.writes.map(w => w.stage),['intake','reuse']);
  }
  const f = fixture(previous);
  await f.intakeAndReuse();
  f.state.request.expected_version='1.1.1';
  await assert.rejects(f.client.selfUpdate(f.id),/目录|版本/);
  assert.equal(f.writes.length,2);
});

const frozenPatch = 18;
const frozenVersion = '1.1.' + frozenPatch;

async function freezeFixture() {
  const workflow_id = '64eaa1f6-0d66-4778-95b9-75730710f82b';
  const activity_ids = [
    '668ad098-b33e-4c61-94c1-abbe15517ba2','9f510166-10ae-4bad-9a84-7ae49479577a',
    '0e5cdf6c-0055-4a89-acd6-1ef27161bef3','1c4e911d-c571-4bbc-b18e-35b11932844b',
    '2bc3eaea-518a-48f4-b46b-b99a08a1544c','b8f4af5e-1b46-47a3-aa08-5e7595224e68',
  ];
  let previous = selfDefinition({capabilityId:'e6f803f2-8c48-4cce-a7a1-5b1bda5e9c29',
    skillId:'aeeeea3b-826a-4947-9d00-ca5396fdd810',revision:'76dabe3cf693a1af118136fb3801f954a66795ac'});
  for (let patch = 0; patch < frozenPatch; patch++) {
    const version = '1.1.' + patch;
    previous = (await fixture({...previous,workflow_id,activity_ids}).prepare()).definition;
    assert.equal(previous.version,version);
  }
  const f = fixture({...previous,workflow_id,activity_ids});
  f.state.request.registration_protocol = 'definition-freeze-v1';
  f.validation.result.workflow_validation.authoring_task_id = f.id;
  return f;
}

test('001 同一提交的两张冻结单不能共用另一单的验收签名',async () => {
  const first = await freezeFixture(), second = await freezeFixture();
  for (const f of [first,second]) {
    await f.submit('compose',await f.prepare());
    await f.submit('build',{implementation_task_ids:[],reuse_only:true,evidence_refs:['原生实现']});
  }
  assert.notEqual(first.id,second.id);
  assert.equal(first.state.outputs.compose.definition_sha256,second.state.outputs.compose.definition_sha256);
  const verify = {validation_task_id:first.validation.id};
  await first.submit('verify',verify);
  Object.assign(second.validation,structuredClone(first.validation));
  await assert.rejects(second.submit('verify',verify),/独立/);
  delete second.validation.result.workflow_validation.authoring_task_id;
  await assert.rejects(second.submit('verify',verify),/独立/);
  assert.equal(second.writes.length,4);
});

test(`001 原生冻结从原六活动升到 ${frozenVersion}，登记断线恢复须读回同一冻结版本`,async () => {
  const f = await freezeFixture();
  const {definition:d} = await f.prepare();
  const revision = execFileSync('git',['rev-parse','HEAD'],{encoding:'utf8'}).trim();
  const {source,...doc} = d;
  assert.deepEqual(source,{repo:'perfectuser21/zenithjoy-skills',ref:'workflow-authoring/workflow.json',revision});
  assert.deepEqual(doc,JSON.parse(execFileSync('git',['show',revision+':'+source.ref])));
  assert.equal(d.version,frozenVersion);
  assert.equal(d.workflow_id,f.state.request.workflow_id);
  assert.deepEqual(d.activities.map(a=>a.activity_id),f.state.catalog.activities.map(a=>a.id));
  assert.deepEqual(d.activities.map(a=>a.key),stages);
  assert.deepEqual(d.activities.map(a=>a.mutation_intent),['none','none','none','none','none','write']);
  assert.equal(d.activities.at(-1).action,'brain.workflow-authoring.register');
  assert.ok(!JSON.stringify(d).includes(f.id));
  for (const {implementation:i} of d.activities) {
    assert.equal(i.path,'workflow-authoring/SKILL.md');
    assert.equal(i.revision,'contract');
    assert.equal(i.version,d.version);
  }
  const changed = structuredClone(d);
  changed.activities.at(-1).mutation_intent = 'none';
  await assert.rejects(f.submit('compose',{definition:changed}),/原生/);
  await f.submit('compose',{definition:d});
  await f.submit('build',{implementation_task_ids:[],reuse_only:true,evidence_refs:['原生实现']});
  await assert.rejects(f.submit('verify',{validation_task_id:f.id}),/自签/);
  await f.submit('verify',{validation_task_id:f.validation.id});
  await assert.rejects(f.submit('register',{}),/登记后断线/);
  assert.equal((await f.submit('register',{})).replayed,true);
  const receipt = f.state.outputs.register;
  const frozen = structuredClone(receipt);
  for (const bad of [{registration_protocol:null},{current_definition_version_id:null},{current_definition_version_id:randomUUID()}]) {
    Object.assign(receipt,bad);
    await assert.rejects(f.client.finish(f.id),/读回|目录/);
    Object.assign(receipt,frozen);
  }
  assert.deepEqual(f.writes.map(w=>w.stage),stages);
  assert.equal((await f.client.finish(f.id)).result.handoff.verdict,'PASS');
});
