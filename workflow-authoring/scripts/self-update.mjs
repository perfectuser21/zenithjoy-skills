import {execFileSync} from 'node:child_process';
import {readFileSync} from 'node:fs';
import {isDeepStrictEqual as equal} from 'node:util';
import {selfDefinition} from './self-definition.mjs';
import {digest, requireValue as check, uuid, text, version as validVersion} from '../../activity-authoring/scripts/definition.mjs';

const skill = 'workflow-authoring';
const repo = 'perfectuser21/zenithjoy-skills';
const ref = skill+'/SKILL.md';
const workflowFile = skill+'/workflow.json';
const freezeProtocol = 'definition-freeze-v1';
const authorizationPrefix = '仅原单授权及独立验收回执，本次升版依据 ';
const stages = {
  intake:['request boundary','intake','只确认目标和权限，缺条件停在原单'],
  reuse:['intake registry triggers runs','catalog conflicts','只盘点目录、触发和运行，版本冲突停止'],
  compose:['catalog conflicts contracts execution_labels','definition definition_sha256','只冻结有序定义，禁止夹带执行或发布'],
  build:['definition definition_sha256 implementation_tasks','implementation tests','核对入口和已完成实施任务，Skill 与专用脚本由 00 系列补齐，仅通用程序走 /dev'],
  verify:['implementation tests definition_sha256 independent_runs','validation audit','只采信独立整链验收，缺证或自签停止'],
  register:['validation audit definition_sha256 baseline','registration readback','仅由 Brain 按原授权事务登记，版本冲突停止'],
};
const keys = Object.keys(stages);
const fields = list => list.split(' ').map(k => k === 'definition_sha256' ? k : k+'_ref');
const schema = required => ({type:'object',required,additionalProperties:false,
  properties:Object.fromEntries(required.map(k => [k,{type:'string',minLength:1}]))});

const git = (...args) => execFileSync('git',args,{encoding:'utf8'});
function sourceRevision(frozen) {
  const revision = git('rev-parse','HEAD').trim();
  check(['https://github.com/'+repo,'git@github.com:'+repo].includes(git('remote','get-url','origin').trim().replace(/\.git$/,'')), '须在技能中心仓根目录核对来源');
  const files = [ref,'activity-authoring/scripts/definition.mjs','activity-authoring/scripts/activity.mjs',
    ...['client','audit','self-definition','self-update'].map(n => skill+'/scripts/'+n+'.mjs')];
  if (frozen) files.push(workflowFile);
  for (const path of files) {
    check(git('show',revision+':'+path) === readFileSync(new URL('../../'+path,import.meta.url),'utf8'), '运行入口与固定提交不符');
  }
  return revision;
}

function frozenDefinition(base,rows,version,revision) {
  const doc = JSON.parse(git('show',revision+':'+workflowFile));
  const metadata = git('show',revision+':'+ref).split('\n---\n',1)[0].split('\n');
  check(!Object.hasOwn(doc,'source') && doc.workflow_id === rows[0].workflow_id
    && ['key','name','capability_id','channel','form'].every(k => doc[k] === base[k])
    && doc.version === version && metadata.includes('name: '+skill) && metadata.includes('  version: "'+version+'"')
    && equal(doc.runtime,{skill_id:base.runtime.skill_id,entrypoint:'Codex:workflow-authoring'})
    && equal(doc.activities.map(a => a.key),keys), '冻结定义身份、版本或顺序不符');
  for (const a of doc.activities) {
    const row = rows.find(r => r.activity_key === base.key+'.'+a.key);
    const register = a.key === 'register';
    const effect = register ? 'write' : 'none';
    check(row?.id === a.activity_id && row.name === a.name && a.executor_kind === 'agent'
      && equal(a.implementation,{kind:'skill',repo,path:ref,ref:ref+'#'+a.key,skill_id:base.runtime.skill_id,version,revision:'contract'})
      && a.side_effects === effect && a.mutation_intent === effect
      && a.action === (register ? 'brain.workflow-authoring.register' : undefined)
      && a.authorization_ref === (register ? '仅原生管理任务的原单授权及同指纹独立验收回执' : undefined),
    '冻结活动身份、来源或授权不符 '+a.key);
  }
  return {...doc,source:{repo,ref:workflowFile,revision}};
}

function previousDefinition(base,rows,version,id,frozen) {
  const registration = rows.find(r => r.activity_key === base.key+'.register')?.contract;
  const revision = registration?.workflow_authoring?.source?.revision;
  check(text(revision) && /^[a-f0-9]{40}$/.test(revision), '上代来源不符');
  if (registration.workflow_authoring.source.ref === workflowFile) {
    check(frozen,'已冻结的原生流程须沿用冻结协议');
    return frozenDefinition(base,rows,version,revision);
  }
  const previousId = registration?.authorization_ref?.slice(authorizationPrefix.length);
  check(uuid(previousId)
    && previousId.toLowerCase() !== id.toLowerCase(), '上代来源或登记授权不符');
  return nativeDefinition(base,version,revision,previousId);
}

function nativeDefinition(base,version,revision,id) {
  const source = {repo,ref,revision};
  const links = {};
  const activities = base.activities.map(a => {
    const [inputs,outputs,currentBoundary] = stages[a.key];
    const boundary = a.key==='build' && BigInt(version.split('.')[2])<=10n
      ? '只查入口和已完成开发任务，缺实现走 /dev' : currentBoundary;
    const input_mapping = Object.fromEntries(fields(inputs).map(k => [k,links[k] ?? '$input.'+k]));
    for (const k of fields(outputs)) links[k] = '$activity.'+a.key+'.'+k;
    return {...a,implementation:{...a.implementation,repo,path:ref,ref:ref+'#'+a.key,revision:source.revision,version},
      acceptance:[...a.acceptance,'核实同单原件、执行标签、固定版本及独立读回'],
      execution_label:{mode:'orchestration',script:'package'},input_mapping,
      input_schema:schema(fields(inputs)),output_schema:schema(fields(outputs)),boundary,
      idempotency:'按管理原单、阶段及 submission_id 查重',failure:'异常或缺证停止，保留已核交件',
      readback:'按原单查阶段回执和'+outputs,retry_if:'仅确认未执行、条件恢复且授权仍有效时重试',
      ...(a.key === 'register' ? {mutation_intent:'write',side_effects:'write',action:'brain.workflow-authoring.register',
        authorization_ref:authorizationPrefix+id,
        compensation:'保留旧版，回退须另行升版验收'} : {mutation_intent:'none',side_effects:'none'})};
  });
  return {...base,source,version,runtime:{skill_id:base.runtime.skill_id,entrypoint:'Codex:workflow-authoring'},activities};
}

export function selfUpdate(state, task, id, claimer) {
  const {request,outputs,catalog,receipts,stage,revision} = state;
  const {workflow_id,expected_version,actor,request_key} = request;
  const frozen = request.registration_protocol === freezeProtocol;
  check(uuid(id) && task.id === id && task.status === 'in_progress' && task.claimed_by === claimer
    && task.payload?.workflow_authoring === true && task.payload.source === skill && task.payload.mode === 'headed'
    && equal(task.result?.workflow_authoring,state), '管理任务来源、执行权或原单状态不符');
  check(request.operation === 'update' && uuid(workflow_id) && validVersion(expected_version)
    && (expected_version === '1.0.0' || expected_version.startsWith('1.1.'))
    && text(actor) && text(request_key) && /^[A-Za-z0-9_.:-]{1,128}$/.test(request_key)
    && equal(request,{operation:'update',actor,request_key,goal:outputs.intake.goal,workflow_id,expected_version,
      ...(frozen ? {registration_protocol:freezeProtocol} : {})})
    && (outputs.intake.workflow_id ?? workflow_id) === workflow_id, '仅支持原管理流程的同单更新');
  check(state.schema_version === 1 && Number.isInteger(revision) && revision >= 2 && [...keys,'completed'][revision] === stage
    && receipts.length === revision && receipts.every((r,i) => r.stage === keys[i] && r.revision === i+1
      && r.actor === actor && text(r.submission_id) && equal(r.output,outputs[r.stage])), '阶段或原回执不符');

  const workflows = catalog.workflows.filter(w => w.key === 'workflow_authoring' || w.id === workflow_id);
  const [w] = workflows;
  const skills = catalog.skills.filter(s => s.name === skill);
  const skillId = skills[0]?.id;
  check(workflows.length === 1 && w.key === 'workflow_authoring' && w.id === workflow_id && w.status === 'active'
    && w.capability_id === outputs.intake.capability_id && w.version === expected_version
    && skills.length === 1 && skills[0].status === 'active' && text(skills[0].location) && skills[0].location !== 'unverified'
    && catalog.skills.filter(s => s.id === skillId).length === 1, '原流程、能力或技能目录不符');
  const base = selfDefinition({skillId,capabilityId:w.capability_id,revision:'76dabe3cf693a1af118136fb3801f954a66795ac'});
  const rows = catalog.activities.filter(a => a.workflow_id === w.id || a.activity_key?.startsWith(w.key+'.'));
  check(w.name === base.name && rows.length === keys.length && new Set(rows.map(a => a.id)).size === keys.length, '原活动目录不完整');
  const reuse = (kind,id,decision) => {
    const found = outputs.reuse.candidates.filter(c => c.kind === kind && c.id === id);
    check(found.length === 1 && found[0].decision === decision,'复用决定不符');
  };
  reuse('workflow',w.id,'adapt');
  reuse('skill',skillId,'reuse');
  const legacy = expected_version === base.version;
  const old = legacy ? base : previousDefinition(base,rows,expected_version,id,frozen);
  for (const a of old.activities) {
    const row = rows.find(r => r.activity_key === w.key+'.'+a.key);
    const contract = {...a,workflow_authoring:{workflow_key:w.key,source:old.source,runtime:old.runtime}};
    check(uuid(row?.id) && row.workflow_id === w.id && row.status === 'active' && row.name === a.name
      && row.executor_kind === a.executor_kind && equal(row.contract,contract)
      && row.contract_sha256 === digest(contract), '原合同或来源不符 '+a.key);
    reuse('activity',row.id,'adapt');
  }
  const version = legacy ? '1.1.0' : '1.1.'+(BigInt(expected_version.split('.')[2])+1n);
  const sha = sourceRevision(frozen);
  const definition = frozen ? frozenDefinition(base,rows,version,sha) : nativeDefinition(base,version,sha,id);
  if (revision >= 3) check(equal(outputs.compose,{definition,definition_sha256:digest(definition)}),'冻结定义或指纹不符');
  if (stage === 'completed') {
    const r = outputs.register;
    check(r.readback_verified === true && r.task_id === id && r.workflow_id === w.id && r.key === w.key
      && (!frozen || (r.registration_protocol === freezeProtocol && uuid(r.current_definition_version_id)))
      && r.version === version && r.definition_sha256 === digest(definition) && equal(r.runtime,definition.runtime)
      && equal(r.activity_ids,keys.map(k => rows.find(a => a.contract.key === k).id)), '正式登记读回不符');
  }
  return {definition};
}

export function independent(state,id,row,stateOwner,authoringTaskId) {
  const v = row.result?.workflow_validation;
  check(row.id === id && row.status === 'completed' && v?.verdict === 'PASS'
    && (state.request.registration_protocol !== freezeProtocol || (uuid(authoringTaskId) && v.authoring_task_id === authoringTaskId))
    && text(v.actor) && v.actor !== state.request.actor && row.claimed_by !== stateOwner && v.definition_sha256 === state.outputs.compose.definition_sha256
    && Array.isArray(v.activity_keys) && v.activity_keys.length === keys.length && keys.every(k => v.activity_keys.includes(k))
    && Array.isArray(v.evidence_refs) && v.evidence_refs.length && v.evidence_refs.every(text)
    && (!state.outputs.verify || equal(v,state.outputs.verify.validation)), '独立验收不符或缺证');
}
