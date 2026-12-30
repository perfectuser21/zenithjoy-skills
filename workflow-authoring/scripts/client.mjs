#!/usr/bin/env node
import { createHash } from 'node:crypto';
import { readFile } from 'node:fs/promises';
import { pathToFileURL } from 'node:url';
import { isDeepStrictEqual as equal } from 'node:util';

function requireSupportedBase(request) {
  if (request.operation === 'update' && (typeof request.expected_version !== 'string'
    || !/^(0|[1-9]\d*)(\.(0|[1-9]\d*)){2}$/.test(request.expected_version))) {
    throw new Error('Brain 更新要求三段原始版本，保留隔离候选');
  }
}

const sha = value => createHash('sha256').update(JSON.stringify(value)).digest('hex');
const owner = request => 'workflow-authoring:'+sha(request.request_key).slice(0,24);
const UUID = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i;
function taskId(id) { if (typeof id !== 'string' || !UUID.test(id)) throw new Error('任务ID必须为UUID'); return id; }

export function createAuthoringClient({ fetch = globalThis.fetch,
  base = process.env.CECELIA_API_BASE_URL || 'http://localhost:5221/api/brain',
  token = process.env.CECELIA_INTERNAL_TOKEN } = {}) {
  async function call(path, method = 'GET', data) {
    const response = await fetch(`${base.replace(/\/$/, '')}${path}`, {
      method, redirect:'error', headers: { 'Content-Type':'application/json', ...(token ? {Authorization:`Bearer ${token}`} : {}) },
      ...(data === undefined ? {} : { body:JSON.stringify(data) }), signal:AbortSignal.timeout(30000),
    });
    const result = await response.json();
    if (!response.ok) throw new Error(`HTTP ${response.status}: ${result.message || result.error?.message || result.error || '请求失败'}`);
    return result;
  }
  const status = id => call(`/workflow-authoring/runs/${taskId(id)}`);
  const plan = id => call(`/workflow-authoring/runs/${taskId(id)}/assembly-plan`);
  async function advance(id) {
    const state = await status(id);
    const {request,stage} = state;
    if (self(state,state.outputs?.compose?.definition)) throw new Error('原生登记禁止自动推进');
    requireSupportedBase(request);
    requireProtocol(request);
    if (!['build','verify','register','completed'].includes(stage)) throw new Error('须先完成组装并读回阶段');
    return call(`/workflow-authoring/runs/${taskId(id)}/advance`,'POST',{});
  }
  function requireProtocol(request) {
    if (request.execution_protocol !== 'workflow-authoring-execution-v1' || request.assembly_mode !== true
      || request.registration_protocol !== 'definition-freeze-v1' || !request.validation_input
      || typeof request.validation_input !== 'object' || Array.isArray(request.validation_input)) {
      throw new Error('缺显式冻结、装配、执行协议或试跑输入');
    }
  }
  async function start(request, existingTaskId) {
    requireSupportedBase(request);
    if (request.execution_protocol !== undefined) requireProtocol(request);
    if (!/^[A-Za-z0-9_.:-]{1,128}$/.test(request.request_key || '')) throw new Error('request_key必须是本次请求的稳定唯一标识');
    if (!request.goal?.trim() || !['create','update'].includes(request.operation)) throw new Error('缺少目标或创建/更新意图');
    const claimer = owner(request);
    const created = existingTaskId ? {id:taskId(existingTaskId)} : await call('/tasks','POST', {
      title:`创建或更新流程：${request.goal.slice(0,100)} [${request.request_key}]`, description:request.goal,
      task_type:'research', trigger_source:'user', source_id:`workflow-authoring:${request.request_key}`,
      payload:{workflow_authoring:true,source:'workflow-authoring',mode:'headed'},
    });
    const id = taskId(created.task?.id || created.id);
    const row = await task(id);
    if (row.payload?.workflow_authoring !== true) throw new Error('现有任务不属于工作流管理流程');
    if (row.status === 'completed') return {task_id:id,state:await status(id)};
    if (row.claimed_by && row.claimed_by !== claimer) throw new Error('该任务已被其他执行者认领，保持原有所有权');
    if (!row.claimed_by) await call(`/tasks/${id}/claim`,'POST',{claimer});
    if (row.status === 'queued') await call(`/tasks/${id}`,'PATCH',{status:'in_progress'});
    const state = await call(`/workflow-authoring/runs/${id}/init`,'POST',request);
    return {task_id:id,state};
  }
  const task = async id => {
    const result = await call('/tasks/'+taskId(id));
    return result.task || result;
  };
  const self = (state,d) => d?.key === 'workflow_authoring'
    || d?.runtime?.entrypoint === 'Codex:workflow-authoring'
    || state.catalog?.workflows?.some(w => w.key === 'workflow_authoring' && w.id === state.request.workflow_id);
  async function native(id,state) {
    const {selfUpdate} = await import('./self-update.mjs');
    return selfUpdate(state,await task(id),id,owner(state.request));
  }
  async function selfUpdate(id) {
    const state = await status(id);
    if (state.stage !== 'compose') throw new Error('须在 compose 阶段生成新定义');
    return native(id,state);
  }
  async function validate(id,state,validationId) {
    if (id === taskId(validationId) || state.outputs.build.implementation_task_ids.includes(validationId))
      throw new Error('禁止自签');
    const {independent} = await import('./self-update.mjs');
    independent(state,validationId,await task(validationId),owner(state.request),id);
  }
  async function submit(id, stage, output) {
    output = JSON.parse(JSON.stringify(output));
    const state = await status(id), submission_id = `${stage}-${sha(output)}`;
    requireSupportedBase(state.request);
    const d = output.definition;
    if (output.formal_release === false || d?.formal_release === false || d?.baseline
      || d?.activities?.some(a => Object.hasOwn(a,'fingerprint'))) throw new Error('禁止提交隔离结果');
    const old = state.receipts.find(r=>r.submission_id===submission_id);
    if (old) return {state,receipt:old,replayed:true};
    if (state.stage !== stage) throw new Error('阶段不符，先查原回执');
    if (stage !== 'compose' && d !== undefined) throw new Error('定义只能在 compose 提交');
    if (['compose','build','verify','register'].includes(stage) && self(state,d ?? state.outputs?.compose?.definition)) {
      const expected = await native(id,state);
      if (stage === 'compose' && !equal(output,expected)) throw new Error('仅允许原生登记定义');
      if (stage === 'verify') {
        if (!equal(output,{validation_task_id:output.validation_task_id})) throw new Error('只接受独立验收任务 ID');
        await validate(id,state,output.validation_task_id);
      }
      if (stage === 'register') {
        if (!equal(output,{})) throw new Error('登记只接受空对象');
        await validate(id,state,state.outputs.verify.validation_task_id);
      }
    } else if ([d,...(d?.activities ?? [])].some(a => a && [a.mutation_intent,a.side_effects,a.action]
      .some(v => v !== undefined && !['none','read'].includes(v)))) throw new Error('禁止提交隔离结果');
    return call(`/workflow-authoring/runs/${taskId(id)}/submit`,'POST',{
      stage,revision:state.revision,submission_id,output,
    });
  }
  async function finish(id) {
    const state = await status(id), receipt = state.outputs?.register;
    if (state.stage !== 'completed' || receipt?.readback_verified !== true) throw new Error('正式登记和回读尚未完成，不能收尾');
    if (self(state,state.outputs?.compose?.definition)) {
      const {definition:d} = await native(id,state);
      await validate(id,state,state.outputs.verify.validation_task_id);
      const {workflows} = await call('/workflows?capability_id='+encodeURIComponent(d.capability_id));
      const rows = workflows.filter(w=>w.id===receipt.workflow_id);
      const [live] = rows;
      const {digest} = await import('../../activity-authoring/scripts/definition.mjs');
      if (rows.length!==1 || live.key!==d.key || live.version!==d.version || live.status!=='active'
        || (state.request.registration_protocol && (live.current_definition_version_id!==receipt.current_definition_version_id
          || live.source_repo!==d.source.repo || live.source_path!==d.source.ref))
        || live.capability_id!==d.capability_id || live.activities?.length!==d.activities.length
        || !d.activities.every((a,i)=>{
          const row=live.activities[i];
          const contract={...a,workflow_authoring:{source:d.source,runtime:d.runtime,workflow_key:d.key}};
          return row.id===receipt.activity_ids[i] && row.status==='active' && row.sequence_no===i+1
            && row.activity_key===d.key+'.'+a.key && equal(row.contract,contract) && row.contract_sha256===digest(contract);
        })) throw new Error('当前目录与登记的版本、顺序、合同或来源不符，保留原单核查');
    }
    return call(`/tasks/${taskId(id)}`,'PATCH',{status:'completed',result:{
      summary:`工作流 ${receipt.key} ${receipt.version} 已登记并回读`,actor:state.request.actor,
      evidence:[`workflows:${receipt.workflow_id}`,`definition:${receipt.definition_sha256}`],
      handoff:{schema_version:1,task_id:id,title:state.request.goal,verdict:'PASS',
        done:['六骨干活动完成；工作流及活动真实落库并回读'],not_done:[],next_steps:[],
        data_sources:[`GET /api/brain/workflow-authoring/runs/${id}`],created_at:new Date().toISOString()},
    }});
  }
  return {start,status,plan,advance,selfUpdate,submit,finish};
}

export async function main(args) {
  const [command,...rest] = args, options = {};
  for(let i=0;i<rest.length;i+=2) {
    if (!rest[i]?.startsWith('--') || rest[i+1]===undefined) throw new Error('参数格式为 --名称 值');
    options[rest[i].slice(2)] = rest[i+1];
  }
  const client = createAuthoringClient();
  const input = async name => JSON.parse(await readFile(options[name], 'utf8'));
  if(command==='start') return client.start(await input('request'),options['task-id']);
  if(command==='status') return client.status(options['task-id']);
  if(command==='plan') return client.plan(options['task-id']);
  if(command==='advance') return client.advance(options['task-id']);
  if(command==='self-update') return client.selfUpdate(options['task-id']);
  if(command==='submit') return client.submit(options['task-id'],options.stage,await input('output'));
  if(command==='finish') return client.finish(options['task-id']);
  throw new Error('命令：plan/advance/self-update --task-id ID；start --request 文件；status --task-id ID；submit --task-id ID --stage 阶段 --output 文件；finish --task-id ID');
}
const entry = process.argv[1] && pathToFileURL(process.argv[1]).href;
if (import.meta.main ?? (entry && (import.meta.url === entry || import.meta.url === import.meta.resolve(entry)))) {
  main(process.argv.slice(2)).then(result=>process.stdout.write(`${JSON.stringify(result)}\n`))
    .catch(error=>{process.stderr.write(`${error.message}\n`);process.exitCode=1;});
}
