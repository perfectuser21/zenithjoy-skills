import { checkpoints } from '../../workflow-verification/scripts/trace.mjs';
import {isDeepStrictEqual as equal} from 'node:util';
import {contractFields} from '../../activity-authoring/scripts/contract.mjs';
import {object} from '../../activity-authoring/scripts/definition.mjs';
import {check, digest, draft, fields, key as validKey, text, requireValue} from '../../activity-authoring/scripts/activity.mjs';

function prepare({steps,ends}, input) {
  const nodes = new Map(), shared = new Map();
  for (const step of steps) {
    const {contract,needs,action,origin} = step;
    const explicit = Object.hasOwn(step,'activity_key');
    const key = explicit ? step.key : contract.key;
    const sources = explicit ? step.input_mapping : contract.sources;
    if (explicit) {
      requireValue(validKey(key) && step.activity_key === contract.key && contract.operation === 'reuse'
        && action === 'read' && object(sources), '实例须映射冻结的只读活动');
    }
    if (contract.operation === 'reuse') {
      const id = contract.shared?.id;
      requireValue(!shared.has(id) || equal(shared.get(id),contract), '共享活动合同冲突');
      shared.set(id,contract);
      if (explicit) requireValue(digest(draft({...contract,operation:'create'}).activity) === contract.shared.sha256,
        '共享活动摘要不符');
    }
    requireValue(!nodes.has(key) && Array.isArray(needs) && new Set(needs).size === needs.length
      && action === (contract.side_effects === 'none' ? 'read' : contract.side_effects) && text(origin) && text(step.actor), '活动重复或缺依赖、来源、动作类型');
    nodes.set(key,{...step,key,sources,valid:contractFields(contract)});
  }
  const paths = new Set(Object.keys(input).map(k => '$input.' + k));
  const used = new Set();
  const state = new Map();
  function visit(key) {
    const node = nodes.get(key);
    requireValue(node && state.get(key) !== 'visiting', '未知或循环依赖 ' + key);
    if (state.get(key) === 'ready') return;
    state.set(key,'visiting');
    const {contract,needs,when,sources} = node;
    const available = new Set(paths);
    for (const parent of needs) {
      used.add(parent);
      visit(parent);
      for (const field of fields(nodes.get(parent).contract.outputs)) available.add('$activity.'+parent+'.'+field);
    }
    requireValue(equal(Object.keys(sources).sort(),fields(contract.inputs))
      && Object.values(sources).every(path => available.has(path)), '输入未连到直接依赖 ' + key);
    if (when !== undefined) requireValue(available.has(when?.path) && typeof when.equals === 'boolean','条件无效');
    state.set(key,'ready');
  }
  for (const key of nodes.keys()) visit(key);
  requireValue(Array.isArray(ends) && ends.length && new Set(ends).size === ends.length
    && ends.every(k => nodes.has(k)) && [...nodes.keys()].every(k => used.has(k) || ends.includes(k)), '须覆盖全部终点');
  return nodes;
}

export async function simulate({plan,order,run,observe,readbacks}) {
  const {order:{id,input,goals,source,packets},readbacks:originalsByStep} = structuredClone({order,readbacks});
  requireValue(!order.anomaly && text(id) && text(source) && input && typeof input === 'object' && !Array.isArray(input), '缺原单');
  const graph = structuredClone(plan);
  const nodes = prepare(graph,input);
  const values = new Map(Object.entries(input).map(([k,v]) => ['$input.'+k,v]));
  const origins = new Set([source,...graph.steps.flatMap(n => [n.origin,n.contract.destination])]);
  const actors = new Set(graph.steps.flatMap(n => [n.contract.author,n.actor]));
  const jobs = new Map();
  const keys = new Set();
  const originals = new Set();

  function execute(key) {
    if (!jobs.has(key)) jobs.set(key,step(key));
    return jobs.get(key);
  }

  async function step(key) {
    const {contract,needs,action,when,valid,sources,activity_key} = nodes.get(key);
    const refs = [];
    const report = (status,next) => ({key,status,next,refs});
    const parents = await Promise.all(needs.map(execute));
    if (parents.some(p => !['PASS','SKIP'].includes(p.status))) return report('BLOCKED','停止');
    if (parents.some(p => p.status === 'SKIP')) return report('SKIP','上游跳过');
    if (when) {
      const flag = values.get(when.path);
      if (typeof flag !== 'boolean') return report('FAIL','修正条件');
      if (flag !== when.equals) return report('SKIP','条件不符');
    }
    const args = Object.fromEntries(Object.entries(sources).map(([k,path]) => [k,values.get(path)]));
    if (!valid('inputs',args)) return report('FAIL','修正输入');

    function keep(ref) {
      if (!text(ref) || originals.has(ref)) return false;
      originals.add(ref);
      refs.push(ref);
      return true;
    }
    async function verify(phase,value) {
      const tag = key+'/'+phase;
      const goal = goals?.[tag];
      if (!keep(goal?.ref) || !text(goal.actor) || actors.has(goal.actor)
        || !text(goal.source) || origins.has(goal.source) || goal.via !== contract.readback
        || origins.has(goal.via) || goal.via === goal.source
        || !goal.target || !Object.keys(goal.target).length || Array.isArray(goal.target)
        || typeof goal.target !== 'object') return report('UNKNOWN','补采独立目标');
      const record = structuredClone(await observe(tag,id));
      if (!keep(record?.ref) || record.id !== id || record.tag !== tag || record.source !== goal.via
        || !text(record.actor) || actors.has(record.actor) || record.actor === goal.actor
        || !valid(phase === 'end' ? 'outputs' : 'inputs',record.value)) return report('UNKNOWN','补采独立证据');
      if (record.anomaly || goal.anomaly || !equal(record.value,value)
        || Object.entries(goal.target).some(([k,v]) => !Object.hasOwn(value,k) || !equal(value[k],v))) {
        return report('FAIL','停止并核对差异');
      }
    }

    try {
      let delivery;
      if (action === 'read') {
        delivery = structuredClone(await run(key,structuredClone(args)));
        if (!keep(delivery?.ref) || (activity_key && delivery.instance_key !== key)) return report('UNKNOWN','先查交件');
        if (delivery.side_effects !== undefined && !equal(delivery.side_effects,[])) return report('FAIL','只读活动越界');
      } else {
        const issue = await verify(action,args);
        if (issue) return issue;
        const packet = packets?.[key];
        if (!packet?.order) return report('UNKNOWN','先查原件，禁止重发');
        const result = check(contract,packet,originalsByStep?.[key]);
        if (!result.refs.every(keep)) return report('UNKNOWN','核实重复原件');
        if (result.reverify) return report(result.verdict,'先查原件，禁止重发');
        const {order,readback,review} = packet;
        if (order.id !== id || !equal(order.input,args) || keys.has(order.idempotency_key)
          || [order,readback,review].some(r => actors.has(r.actor) || origins.has(r.source))) {
          return report('FAIL','核对原单、来源和幂等键');
        }
        keys.add(order.idempotency_key);
        delivery = packet.delivery;
      }
      if (delivery.actor !== nodes.get(key).actor) return report('UNKNOWN','先查交件');
      if (delivery.anomaly || !valid('outputs',delivery.output)) return report('FAIL','核实重试条件');
      if (activity_key === 'verification') {
        const {verdict,refs:evidence} = delivery.output;
        if (verdict !== 'PASS') return report(verdict === 'FAIL' ? 'FAIL' : 'UNKNOWN','停止依赖，核对原件');
        const expected = [args.order,args.delivery,args.readback];
        if (args.review !== '') expected.push(args.review);
        if (!expected.every(text) || new Set(expected).size !== expected.length
          || !equal(evidence,expected) || !keep(args.readback)) return report('UNKNOWN','核对实例读回原件');
      }
      if (graph.ends.includes(key)) {
        const issue = await verify('end',delivery.output);
        if (issue) return issue;
      }
      for (const [k,v] of Object.entries(delivery.output)) values.set('$activity.'+key+'.'+k,v);
      return report('PASS','保留交件');
    } catch {
      return report('UNKNOWN','先查原件，禁止重发');
    }
  }

  const results = await Promise.all([...nodes.keys()].map(execute));
  const completed = results.some(r => graph.ends.includes(r.key) && r.status === 'PASS');
  const failed = results.some(r => !['PASS','SKIP'].includes(r.status));
  const verdict = completed ? (failed ? 'PARTIAL' : 'PASS') : failed ? 'STOP' : 'SKIP';
  const steps = [...nodes.values()].map(({key,action,activity_key}) => ({
    key,action,end:activity_key === 'verification' || graph.ends.includes(key)
  }));
  return {id,verdict,results,verification_plan:checkpoints(steps,true),formal_release:false,retry_allowed:false};
}
