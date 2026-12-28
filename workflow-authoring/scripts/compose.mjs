import { checkpoints } from '../../workflow-verification/scripts/trace.mjs';
import { isDeepStrictEqual as equal } from 'node:util';
import { pathToFileURL } from 'node:url';
import { definition as verificationDefinition, fresh, independentReadback } from '../../workflow-verification/scripts/local.mjs';
import { originalsMatch } from '../../workflow-verification/scripts/originals.mjs';
import { check, cli, conforms, digest, fields, key, newer, requireValue, text, uuid, verify, version } from '../../activity-authoring/scripts/activity.mjs';

function connect(mapping, schema, sources) {
  requireValue(equal(Object.keys(mapping).sort(), fields(schema)), '映射须覆盖全部字段');
  for (const [name, path] of Object.entries(mapping)) {
    requireValue(sources.has(path) && equal(sources.get(path),schema.properties[name]), '连线不存在或类型不符 ' + name);
  }
}

export function compose(state, plan, packages) {
  const result = assemble(state,plan,packages);
  if (result.gaps) return result;
  const steps = result.definition.activities.map(({key,activity_key,mutation_intent},index,all) => ({
    key,action:mutation_intent === 'none' ? 'read' : mutation_intent,
    end:activity_key === 'verification' || index === all.length-1
  }));
  return {...result,verification_plan:checkpoints(steps)};
}

function assemble(state,plan,packages,receipts) {
  const {catalog, request, outputs} = state;
  const {workflow, steps, output_mapping} = plan;
  const {runtime, source, capability_id} = workflow;
  requireValue(!Object.hasOwn(workflow,'formal_release') && !Object.hasOwn(workflow,'test_qualification'), '组装不能指定发布或测试资格');
  const active = id => {
    const rows = catalog.skills.filter(s => s.id === id);
    return uuid(id) && rows.length === 1 && rows[0].status === 'active';
  };
  requireValue(outputs.intake.capability_id === capability_id && uuid(capability_id)
    && key(workflow.key) && [workflow.name,workflow.form,workflow.channel,runtime.entrypoint].every(text)
    && active(runtime.skill_id) && ['codex-bridge','openclaw-agent'].includes(runtime.transport)
    && /^[a-f0-9]{40}$/.test(source.revision) && text(source.repo) && text(source.ref), '流程归属、固定来源或运行入口缺失');
  requireValue(!Object.hasOwn(workflow,'baseline') && !Object.hasOwn(plan,'ends'), '不得自带旧基线或串行化依赖图');
  const matches = catalog.workflows.filter(w => w.key === workflow.key || (request.operation === 'update' && w.id === request.workflow_id));
  const [previous] = matches;
  let baseline;
  if (request.operation === 'update') {
    requireValue(matches.length === 1 && previous.key === workflow.key && uuid(previous.id)
      && previous.id === request.workflow_id && previous.version === request.expected_version
      && (previous.capability_id === undefined || previous.capability_id === capability_id)
      && (outputs.intake.workflow_id === undefined || outputs.intake.workflow_id === previous.id), '更新基线不符');
    if (!version(previous.version)) {
      requireValue(text(previous.version) && version(previous.version + '.0'), '旧版格式无效');
      baseline = {workflow_id:previous.id,expected_version:previous.version};
    }
    newer(workflow.version, baseline ? previous.version + '.0' : previous.version);
  } else {
    requireValue(request.operation === 'create' && !previous, '流程已存在，请核对更新目标');
    newer(workflow.version, '0.0.0');
  }
  requireValue(Array.isArray(steps) && steps.length && outputs.reuse, '缺复用决策或活动拆分');
  function reused(kind,id) {
    const choices = outputs.reuse.candidates.filter(c => c.kind === kind && c.id === id);
    return choices.length === 1 && choices[0].decision === 'reuse';
  }
  const gaps = [], activities = [], names = new Set(), verified = new Map();
  const sources = new Map(fields(workflow.input_schema).map(k => ['$input.' + k,workflow.input_schema.properties[k]]));
  for (const step of steps) {
    requireValue(key(step.key) && text(step.goal) && !names.has(step.key), '活动目标缺失或标识重复');
    requireValue(step.needs === undefined && step.when === undefined, '依赖或条件须用隔离图回放');
    names.add(step.key);
    const explicit = Object.hasOwn(step,'activity_key');
    const definitionKey = explicit ? step.activity_key : step.key;
    requireValue(key(definitionKey), '活动定义标识无效');
    const binding = explicit ? {activity_key:definitionKey} : {};
    const pkg = Object.hasOwn(packages,definitionKey) && packages[definitionKey];
    if (!pkg) {
      gaps.push({skill:'activity-authoring',key:step.key,...binding,goal:step.goal,sources:step.input_mapping,
        candidates:catalog.activities.filter(a => a.activity_key?.split('.').at(-1) === definitionKey).map(a => a.id)});
      continue;
    }
    const {spec,suite,runs} = pkg;
    if (!verified.has(definitionKey)) {
      verified.set(definitionKey,verify(spec,suite,runs,catalog.readbacks?.[definitionKey]));
    }
    const {activity,results} = verified.get(definitionKey);
    receipts?.set(step.key,results);
    requireValue(step.action === undefined || step.action === (spec.side_effects === 'none' ? 'read' : spec.side_effects),
      '步骤动作与作用合同不符');
    const impl = activity.implementation;
    requireValue(!explicit || spec.operation === 'reuse', '活动实例须引用已冻结的共享活动');
    requireValue(spec.goal === step.goal && spec.key === definitionKey && active(impl.skill_id)
      && (explicit || (equal(spec.sources,step.input_mapping) && equal(spec.source,source))),
      '活动、来源或实现不符 ' + step.key);
    requireValue(spec.operation === 'reuse' || reused('skill',activity.implementation.skill_id), '缺实现复用决策 ' + step.key);
    if (spec.operation === 'reuse') {
      const rows = catalog.activities.filter(a => a.id === spec.shared.id);
      const versions = catalog.activity_versions?.filter(v => v.id === spec.shared.version_id);
      const [row] = rows, frozen = versions?.[0];
      if (explicit && !equal(spec.source,source)) {
        const origin = frozen?.payload?.source ?? (definitionKey === 'verification'
          ? verificationDefinition(impl.skill_id,impl.revision,spec.author,spec.catalog_ref).source : undefined);
        requireValue(equal(spec.source,origin) && spec.source.repo === impl.repo && spec.source.revision === impl.revision,
          '共享活动来源未冻结 ' + step.key);
      }
      requireValue(rows.length === 1 && row.status === 'active' && row.contract_sha256 === spec.shared.sha256
        && versions?.length === 1 && frozen.activity_id === row.id && frozen.payload?.activity_id === row.id
        && frozen.contract_sha256 === row.contract_sha256 && equal(frozen.payload.contract,row.contract)
        && (row.contract?.side_effects === undefined || row.contract.side_effects === 'none')
        && row.contract?.key === definitionKey && digest(row.contract) === row.contract_sha256
        && reused('activity',row.id)
        && ['implementation','input_schema','output_schema','acceptance','mutation_intent','executor_kind']
          .every(k => equal(row.contract?.[k],activity[k])), '共享活动已改变或缺复用证据');
    }
    activities.push({...activity,key:step.key,...binding,input_mapping:step.input_mapping});
  }
  if (gaps.length) return {gaps,formal_release:false};
  for (const activity of activities) {
    connect(activity.input_mapping,activity.input_schema,sources);
    for (const k of fields(activity.output_schema)) sources.set('$activity.' + activity.key + '.' + k,activity.output_schema.properties[k]);
  }
  for (const path of sources.keys()) if (path.startsWith('$input.')) sources.delete(path);
  connect(output_mapping,workflow.output_schema,sources);
  const definition = {...workflow,activities,output_mapping};
  if (baseline) definition.baseline = baseline;
  if (Object.hasOwn(outputs,'compose')) {
    requireValue(outputs.compose?.definition_sha256 === digest(definition)
      && equal(outputs.compose.definition,definition), '与原单冻结定义不符');
  }
  const isolated = activities.some(a => a.mutation_intent !== 'none');
  if (baseline || isolated) return {definition,formal_release:false};
  return {definition};
}

export function replay(state, plan, packages, trial, originals) {
  return {...inspectTrial(state,plan,packages,trial,originals),formal_release:false,retry_allowed:false};
}

function trialResult({spec,suite,runs},run,original,results) {
  const index = suite.cases.findIndex(c => c.order.id === run.order.id);
  if (results[index]?.verdict === 'PASS'
    && equal(run,{...runs[run.order.id],order:suite.cases[index].order})
    && (spec.side_effects === 'none' || (independentReadback(run,original) && fresh(run,Date.now())))) {
    return results[index];
  }
  return check(spec,run,original);
}

function inspectTrial(state, plan, packages, trial, originals) {
  const receipts = new Map();
  const {definition:d,gaps} = assemble(state,plan,packages,receipts);
  if (gaps) return {gaps};
  const {order,steps,readback} = trial;
  const fingerprint = digest(d);
  requireValue(order.fingerprint === fingerprint && text(order.id) && text(order.actor) && text(order.ref)
    && conforms(order.input,d.input_schema) && conforms(order.expected,d.output_schema), '缺整链原单或版本不符');
  const values = new Map(Object.entries(order.input).map(([k,v]) => ['$input.' + k,v]));
  const project = mapping => Object.fromEntries(Object.entries(mapping).map(([k,v]) => [k,values.get(v)]));
  const keys = new Set(), verificationReadbacks = new Set();
  const refs = [order.ref];
  const records = {order:[order],delivery:[],readback:[readback],review:[]};
  if (order.anomaly || readback?.anomaly) return {verdict:'FAIL',differences:['整链异常'],reverify:true,refs};
  requireValue(Object.keys(steps).length === d.activities.length, '整链活动数量不符');
  for (const activity of d.activities) {
    const run = steps[activity.key];
    const pkg = packages[activity.activity_key ?? activity.key];
    requireValue(Object.hasOwn(steps,activity.key) && order.actor !== pkg.spec.author && run?.order?.actor === order.actor
      && run.order.id === order.id && equal(run.order.input,project(activity.input_mapping)), '上游交件不符 ' + activity.key);
    if (activity.mutation_intent !== 'none') {
      requireValue(!keys.has(run.order.idempotency_key), '整链重复幂等键');
      keys.add(run.order.idempotency_key);
    }
    const original = originals?.readback?.find(r => r?.ref === run.readback?.ref);
    const result = trialResult(pkg,run,original,receipts.get(activity.key));
    if (result.reverify) return {...result,step:activity.key};
    if (activity.activity_key) {
      requireValue([run.order,run.delivery,run.readback,run.judgment].filter(Boolean)
        .every(record => record.instance_key === activity.key), '活动原件实例不符 ' + activity.key);
    }
    requireValue(result.refs.every(ref => !refs.includes(ref)), '活动原件重复');
    refs.push(...result.refs);
    if (activity.activity_key === 'verification') {
      const {verdict,refs:evidence} = run.delivery.output;
      if (verdict !== 'PASS') return {verdict:verdict === 'FAIL' ? 'FAIL' : 'UNKNOWN',step:activity.key,reverify:true,refs};
      const {order,delivery,readback,review} = run.order.input;
      const inputs = [order,delivery,readback];
      if (review !== '') inputs.push(review);
      requireValue(inputs.every(text) && new Set(inputs).size === inputs.length && equal(evidence,inputs),
        '核验原件与实例输入不符 ' + activity.key);
      requireValue(!verificationReadbacks.has(readback), '核验实例重复使用独立读回 ' + activity.key);
      verificationReadbacks.add(readback);
    }
    records.order.push(run.order);
    records.delivery.push(run.delivery);
    records.readback.push(run.readback);
    const review = activity.mutation_intent === 'none' ? run.judgment : run.review;
    if (review) records.review.push(review);
    for (const [k,v] of Object.entries(run.delivery.output)) values.set('$activity.' + activity.key + '.' + k,v);
  }
  if (!equal(project(d.output_mapping),order.expected)) return {verdict:'FAIL',differences:['最终交件'],reverify:true,refs};
  if (!text(readback?.ref) || !text(readback.actor) || !readback.output) return {verdict:'UNKNOWN',reverify:true,refs};
  requireValue(!refs.includes(readback.ref) && !d.activities.some(a =>
    [steps[a.key].delivery.actor,packages[a.activity_key ?? a.key].spec.author].includes(readback.actor))
    && readback.actor !== order.actor && readback.id === order.id && readback.fingerprint === fingerprint
    && text(order.source) && readback.source === order.source, '整链缺独立读回或来源不符');
  const ok = equal(readback.output,order.expected);
  if (ok && !originalsMatch(originals,records)) {
    return {verdict:'UNKNOWN',missing:['与整链及各步骤一致的独立原件'],reverify:true,refs};
  }
  return {verdict:ok?'PASS':'FAIL',reverify:!ok,refs:[...refs,readback.ref],fingerprint,formal_release:false};
}
const entry = process.argv[1] && pathToFileURL(process.argv[1]).href;
if (import.meta.main ?? (entry && (import.meta.url === entry || import.meta.url === import.meta.resolve(entry)))) cli({compose,replay});
