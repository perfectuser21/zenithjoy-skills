import {checkTicket,recheckReview} from '../../workflow-improvement/scripts/local.mjs';
import {createHash} from 'node:crypto';
import {readFileSync} from 'node:fs';
import {isDeepStrictEqual as equal} from 'node:util';
import {digest,object,requireValue as check,text} from '../../activity-authoring/scripts/definition.mjs';
import {traceRefs} from '../../workflow-verification/scripts/trace.mjs';
import {verify} from '../../workflow-verification/scripts/local.mjs';
import {originalPath} from '../../workflow-verification/scripts/originals.mjs';
import {audit} from './audit.mjs';

const authors = new Map([
  ['Workflow','workflow-authoring'],['Activity','activity-authoring'],
  ['Skill','zj-skill-creator'],['Script','dev']
]);
const time = n => Number.isSafeInteger(n) && n > 0;
const unique = values => values.every(text) && new Set(values).size === values.length;

function accounting({plan,pin,inventory},original,base,used,findings) {
  const costs = [], metrics = [];
  if (plan.purpose==='behavior') {
    check(inventory === undefined && plan.token_reduction_pct === undefined,'有成本清单须启用审计');
    return {costs,metrics};
  }
  check(inventory && ['registration','cost','release'].includes(plan.purpose),'缺整单成本清单或验收范围');
  for (const run of inventory.runs) {
    check(![run.ref,run.readback,run.activity_receipt?.ref].some(ref=>text(ref) && used.has(ref)),'两版共用运行原件');
  }
  const gaps = audit(inventory,false,original.inventory.costs,costs,original.inventory.execution,metrics,used,findings);
  check(!gaps.length,gaps.join('、'));
  check(plan.workflows.length && costs.length === plan.workflows.length && metrics.length === costs.length,
    '缺整单成本与执行原件');
  for (const id of plan.workflows) {
    const row = inventory.costs.find(c=>c.workflow_id===id);
    check(row && row.token_reduction_pct===plan.token_reduction_pct && row.workload===plan.batch && row.quality===plan.contract &&
      row.target===plan.target && row.kind===plan.kind && equal(row.candidate_pin,pin) &&
      (!base || equal(row.baseline_pin,base)),'整单成本与对象、口径或版本不符');
    if (plan.kind==='Script') {
      check(['entry','version','revision'].every(k=>row.script[k]===pin[k] &&
        (!base || row.baseline[k]===base[k])),'脚本成本版本不符');
    }
  }
  return {costs,metrics};
}

function installedRoles(roles,bindings,log) {
  if (!object(roles) || !text(bindings?.default) || !object(bindings.workflows)
    || !Array.isArray(log?.activities) || Object.keys(roles).length!==log.activities.length) return false;
  const key = log.workflow_key;
  const binding = Object.hasOwn(bindings.workflows,key) ? bindings.workflows[key] : {};
  if (!object(binding) || (binding.agent!==undefined && !text(binding.agent))) return false;
  const overrides = binding.activities===undefined ? {} : binding.activities;
  return object(overrides) && Object.keys(overrides).every(k=>Object.hasOwn(roles,k)) &&
    log.activities.every(({key},i)=>{
      const role = Object.hasOwn(overrides,key) ? overrides[key] : binding.agent ?? bindings.default;
      return text(role) && roles[key]===role && log.orders.every(o=>o.steps[i].agent===role);
    });
}

function coversWindow(window,grant,order,delivery) {
  if (window===null) return grant===null;
  return object(window) && time(window.start) && time(window.end)
    && window.start<window.end && window.end<=order.at
    && grant?.start===window.start && grant.end===window.end
    && time(grant.valid_until) && grant.valid_until>=delivery.at;
}

function checkInstallation({order,delivery,readback},inventory,now,refs,findings) {
  const {plan,pin,workflow_id,installation:actual} = readback.output;
  const required = plan.release?.[workflow_id];
  const gap = key=>findings.push({workflow_id,key});
  if (!object(plan.release) || !equal(Object.keys(plan.release).sort(),[...plan.workflows].sort())
    || !object(required) || !object(actual) || !text(actual.ref)
    || !text(required.endpoint) || actual.endpoint!==required.endpoint || actual.source!=='installed'
    || actual.environment!==plan.environment || actual.workflow_id!==workflow_id || actual.run_id!==order.run_id
    || !equal(actual.pin,pin) || actual.input_sha256!==plan.input_sha256
    || !time(actual.at) || actual.at<order.at || actual.at>delivery.at || now-actual.at>plan.max_age_ms) {
    return gap('installation');
  }
  refs.push(actual.ref);
  const {operations,roles,window,consumer,terminal} = required;
  if (!Array.isArray(operations) || !operations.length || !unique(operations)
    || !object(actual.operations) || !operations.every(key=>text(actual.operations[key]))) gap('operations');
  const log = inventory.execution.find(e=>e.workflow_id===workflow_id);
  if (!installedRoles(roles,actual.bindings,log)) gap('bindings');
  if (!coversWindow(window,actual.window,order,delivery)) gap('window');
  const close = actual.closeout;
  if (!text(consumer) || close?.consumer!==consumer || terminal!=='accepted'
    || !object(close.receipt) || close.receipt.run_id!==order.run_id || Object.keys(close.receipt).length<2
    || !text(close.readback?.ref) || close.readback.status!==terminal
    || close.readback.receipt_sha256!==digest(close.receipt)) gap('closeout');
  else refs.push(close.readback.ref);
}

function evaluate(data,original,now,used,base) {
  check(Object.keys(data).every(k=>['plan','pin','packets','inventory'].includes(k)),'评估包含未知字段');
  const {plan,pin,packets} = data;
  check(Object.keys(plan).every(k=>k==='release' ? plan.purpose==='release' : ['id','batch','kind','target','scope','contract','owner','input_sha256',
    'environment','max_age_ms','workflows','purpose','feedback','handoff','token_reduction_pct'].includes(k)),'计划包含未知字段');
  check(authors.has(plan.kind) && [plan.id,plan.batch,plan.target,plan.scope,plan.contract,plan.owner,pin.entry,pin.version].every(text)
    && text(plan.input_sha256) && /^[a-f0-9]{64}$/.test(plan.input_sha256)
    && text(pin.revision) && /^[a-f0-9]{40}$/.test(pin.revision)
    && plan.environment==='isolated' && time(plan.max_age_ms),'冻结计划或版本不完整');
  check(Array.isArray(plan.workflows) && unique(plan.workflows)
    && (plan.kind!=='Workflow' || plan.workflows.includes(plan.handoff?.decision?.context?.workflow_id ?? plan.target))
    && Array.isArray(packets) && packets.length===plan.workflows.length+1,'缺对象或受影响整单');
  if (plan.handoff!==undefined) {
    const h = plan.handoff;
    checkTicket(h);
    check(h.status==='pending_development' && h.originals_checked===true && h.applied===false &&
      h.formal_release===false && text(h.request_key) && h.target===plan.target && h.owner===plan.owner &&
      h.scope===plan.scope && ['Workflow','Activity'].includes(plan.kind) &&
      h.route===(plan.kind==='Workflow'?'001':'002') &&
      plan.workflows.includes(h.decision.context.workflow_id) && h.base===(base ?? pin).version,'原交接不符');
  }
  const refs = [], runs = [], findings = [], criteria = [];
  for (const [i,workflow_id] of [null,...plan.workflows].entries()) {
    const packet = packets[i];
    const {order,readback} = packet;
    const result = verify(packet,now,original.packets[i].readback);
    check(result.verdict==='PASS',result.verdict+' '+[...result.missing,...result.differences].join('、'));
    const output = readback.output;
    check(![readback.actor,packet.delivery.actor,packet.review?.actor].includes(plan.owner),'作者不能自验');
    check(order.id===plan.id && order.object_id===plan.target && order.phase===pin.version
      && order.max_age_ms===plan.max_age_ms && !order.side_effects.length
      && equal(output.plan,plan) && equal(output.pin,pin) && output.workflow_id===workflow_id,'错单、错版或回归范围不符');
    if (workflow_id!==null) {
      if (plan.purpose==='release') checkInstallation(packet,data.inventory,now,refs,findings);
      const evidence = traceRefs(packet,original.packets[i].readback.output.verification_trace,now);
      if (evidence) refs.push(...evidence);
      else findings.push({workflow_id,key:'verification_trace'});
    }
    const marks = output.results;
    check(object(marks) && ['normal','wrong','missing','unseen'].every(k=>Object.hasOwn(marks,k))
      && Object.values(marks).every(v=>typeof v==='boolean'),'缺独立评分');
    criteria.push(Object.keys(marks).sort());
    for (const [key,pass] of Object.entries(marks)) if (!pass) findings.push({workflow_id,key});
    refs.push(...result.refs,output.grade_ref);
    runs.push(order.run_id);
  }
  check(unique(refs) && unique(runs),'缺失或复用原件');
  return {plan,pin,refs,runs,criteria,findings,...accounting(data,original,base,used,findings),evidence:digest(data)};
}

function compareCosts(current,baseline,report) {
  for (const row of current.inventory.costs) {
    const old = baseline.inventory.costs.find(c=>c.workflow_id===row.workflow_id);
    check(['model','pricing','rates','workload','quality','environment'].every(k=>equal(row[k],old[k])),'改版前后计价或负载不符');
    const before = baseline.receipt.costs.find(c=>c.trigger===old.trigger);
    const after = report.costs.find(c=>c.trigger===row.trigger);
    if (BigInt(after.reuse)*BigInt(before.repeats)>=BigInt(before.reuse)*BigInt(after.repeats))
      report.findings.push({workflow_id:row.workflow_id,key:'reuse_cost'});
    const score = c=>Math.min(...c.orders.filter(o=>o.phase==='reuse').map(o=>o.score));
    if (score(row)<score(old)) report.findings.push({workflow_id:row.workflow_id,key:'reuse_quality'});
  }
}

function ownerAction(op,status) {
  if (op!=='001' && op!=='003') return 'report';
  if (status==='invalid') return 'repair_evidence_and_recheck';
  if (status==='verified') return 'continue_if_authorized';
  return 'revise_and_retest';
}

function verifierAssessment(path,data) {
  const bytes = readFileSync(path);
  check(createHash('sha256').update(bytes).digest('hex')===process.env.CECELIA_VERIFIER_SHA256,
    '缺核验者独立提供的原件摘要或摘要不符');
  const source = JSON.parse(bytes.toString('utf8'));
  if (object(source) && Object.hasOwn(source,'verification')) {
    const {verification} = source;
    check(Object.keys(source).length===1 && object(verification),'独立核验原件格式不符');
    let expected = verification;
    if (verification.plan?.handoff && verification.change) {
      const {bundle,grades,readbacks,...change} = verification.change;
      check(object(bundle) && object(grades) && Array.isArray(readbacks),'缺盲包、评分或独立读回');
      expected = {...verification,change};
    }
    check(equal(data,expected),'独立原件不符');
    return verification;
  }
  check(object(source) && Object.keys(source).length===2 && object(source.assessment)
    && Array.isArray(source.grades) && source.grades.length,'缺独立评估包或评分原件');
  const {assessment,grades} = source;
  const index = new Map();
  for (const grade of grades) {
    check(text(grade?.run_id) && !index.has(grade.run_id),'评分运行缺失或重复');
    index.set(grade.run_id,grade);
  }
  for (const {order,delivery,readback} of [...assessment.packets,...(assessment.baseline?.packets ?? [])]) {
    const {grade_ref,results} = readback.output;
    check(equal(index.get(order.run_id),{run_id:order.run_id,actor:delivery.actor,grade_ref,results}),
      '缺评分原件或运行、评分人、引用、结果不符');
    index.delete(order.run_id);
  }
  check(!index.size,'多余评分原件');
  check(equal(data,assessment),'独立原件不符');
  if (assessment.plan?.handoff && assessment.change) {
    const {bundle,grades,readbacks} = assessment.change;
    check(object(bundle) && object(grades) && readbacks===undefined,'缺盲包、评分或复核原件');
  }
  return assessment;
}

function cycle(op,data,original,now) {
  check(['001','002','003'].includes(op),'操作无效');
  const used = new Set();
  const {change,baseline,...current} = data;
  const author = authors.get(current.plan.kind);
  const before = op==='003' && change===undefined;
  if (op==='001') check(change,'缺创建原件');
  if (op==='002') check(change===undefined,'只读评估不能提交变更');
  check((op==='003' && !before) === (baseline!==undefined),'阶段或基线缺失');
  if (change!==undefined) {
    check(Object.keys(change).every(k=>['ref','pin','at'].includes(k) ||
      (current.plan.handoff && ['review','bundle','grades'].includes(k))),'修订包含未知字段');
    check(text(change.ref) && equal(change.pin,current.pin) && time(change.at) && current.packets.every(p=>p.order.at>change.at),'须先完成隔离修订再评估');
  }
  if (current.plan.handoff && change) {
    check(object(change.review),'缺盲包、评分或复核原件');
    recheckReview(change,original.change);
    const review = change.review;
    check(baseline && equal(review.handoff,current.plan.handoff) && review.target===current.plan.target &&
      review.base===baseline.pin.version && review.revision===current.pin.version && review.grades_checked===true &&
      ['verified','pending_human_review'].includes(review.status) && review.applied===false && review.formal_release===false &&
      Array.isArray(review.results) && review.results.length && review.results.every(r=>r.pass===true),'缺对应交接的盲评原件');
  }
  if (baseline!==undefined) {
    check(object(baseline),'缺基线包');
    const {receipt,...old} = baseline;
    const {status,at,owner_action,...reported} = receipt;
    const sourceOp = status==='ready_for_revision' ? '003' : '002';
    check(owner_action===undefined || owner_action===ownerAction(sourceOp,status),'基线回执动作不符');
    check(time(at) && at<change.at &&
      old.packets.every(p=>p.readback.at<=at) && equal(old.plan,current.plan)
      && old.pin.version!==current.pin.version && old.pin.revision!==current.pin.revision,'须先评估同对象原版');
    const prior = evaluate(old,original.baseline,now,used);
    check((status==='ready_for_revision' || status===(prior.findings.length?'findings':'evaluated')) &&
      equal(reported,{...prior,author,applied:false,formal_release:false}),'基线回执不符');
  }
  const report = evaluate(current,original,now,used,baseline?.pin);
  if (baseline) {
    if (current.inventory) compareCosts(current,baseline,report);
    check(equal(report.criteria,baseline.receipt.criteria),'两版评分项不一致');
    check(unique([...report.refs,...baseline.receipt.refs]) && unique([...report.runs,...baseline.receipt.runs]),'两版共用原件');
  }
  const status = before ? 'ready_for_revision' : report.findings.length ? 'findings'
    : op==='002' ? 'evaluated' : 'verified';
  return {...report,author,status,at:now,...(change && {change:{ref:change.ref,at:change.at,pin:change.pin,review:change.review}}),...(baseline && {before:baseline.receipt.evidence})};
}

const [op,...args] = process.argv.slice(2);
const read = path=>JSON.parse(readFileSync(path,'utf8'));
let result;
try {
  const original = originalPath(args);
  check(original && args.length===1,'须独立提供 --original');
  const data = read(args[0]);
  result = cycle(op,data,verifierAssessment(original,data),Date.now());
} catch (error) {
  result = {status:'invalid',reason:error.constructor===Error ? error.message : '请检查原件文件和字段结构'};
}
console.log(JSON.stringify({...result,owner_action:ownerAction(op,result.status),applied:false,formal_release:false}));
if (['invalid','findings'].includes(result.status)) process.exitCode = 1;
