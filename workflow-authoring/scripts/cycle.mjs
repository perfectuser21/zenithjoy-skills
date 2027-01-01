import {checkTicket,recheckReview} from '../../workflow-improvement/scripts/local.mjs';
import {createHash} from 'node:crypto';
import {readFileSync} from 'node:fs';
import {isDeepStrictEqual as equal} from 'node:util';
import {digest,object,requireValue as check,text} from '../../activity-authoring/scripts/definition.mjs';
import {traceRefs} from '../../workflow-verification/scripts/trace.mjs';
import {verify} from '../../workflow-verification/scripts/local.mjs';
import {originalPath} from '../../workflow-verification/scripts/originals.mjs';
import {audit} from './audit.mjs';
import {assessmentOperation} from './factory-ops.mjs';

const authors = new Map([
  ['Workflow','workflow-authoring'],['Activity','activity-authoring'],
  ['Skill','zj-skill-creator'],['Script','zj-skill-creator']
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
  if (!object(roles) || !object(bindings?.workflows) || !object(log?.bindings?.workflows)) return false;
  const {workflow_key:key,activities,orders} = log;
  return bindings.default===log.bindings.default && equal(bindings.workflows[key],log.bindings.workflows[key])
    && Object.keys(roles).length===activities.length
    && activities.every(({key},i)=>orders.every(o=>o.steps[i].agent===roles[key]));
}

function coversWindow(window,grant,order,now) {
  if (window===null) return grant===null;
  return object(window) && Object.keys(window).length===2 && time(window.start) && time(window.end)
    && window.start<window.end && window.end<=order.at
    && object(grant) && Object.keys(grant).length===3 && grant.start===window.start && grant.end===window.end
    && time(grant.valid_until) && grant.valid_until>now;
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
  const only = (value,keys)=>object(value) && Object.keys(value).every(k=>keys.includes(k));
  const grants = object(actual.operations) ? Object.values(actual.operations) : [];
  if (!Array.isArray(operations) || !operations.length || !unique(operations)
    || !object(actual.operations) || !equal(Object.keys(actual.operations).sort(),[...operations].sort())
    || !grants.every(g=>only(g,['granted','ref','valid_until']) && g.granted===true
      && (g.valid_until===undefined || (time(g.valid_until) && g.valid_until>now)))
    || !unique([actual.ref,...grants.map(g=>g.ref)])) gap('operations');
  else refs.push(...grants.map(g=>g.ref));
  const log = inventory.execution.find(e=>e.workflow_id===workflow_id);
  if (!installedRoles(roles,actual.bindings,log)) gap('bindings');
  if (!coversWindow(window,actual.window,order,now)) gap('window');
  const close = actual.closeout;
  const {receipt,readback:observed} = close ?? {};
  const output = receipt?.output;
  const runConflict = object(output) && (output.goal_met===false ||
    (['failed','needs_review'].includes(output.status) &&
      ['deliveries','run_id','goal_met'].some(key=>Object.hasOwn(output,key))));
  if (!text(consumer) || !only(close,['consumer','receipt','readback']) || close.consumer!==consumer || terminal!=='accepted'
    || !only(receipt,['ref','run_id','status','goal_met','output','reason']) || receipt.run_id!==order.run_id
    || receipt.status!=='completed' || receipt.goal_met!==true || runConflict || !(Array.isArray(output) || object(output))
    || receipt.reason!==(Object.keys(output).length ? undefined : 'empty')
    || !only(observed,['ref','receipt_sha256','status','goal_met']) || observed.status!==terminal
    || observed.goal_met!==true || observed.receipt_sha256!==digest(receipt)
    || !unique([...refs,receipt.ref,observed.ref])) gap('closeout');
  else refs.push(receipt.ref,observed.ref);
}

function evaluate(data,original,now,used,requirements,base) {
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
      const evidence = traceRefs(packet,original.packets[i].readback.output.verification_trace,now,requirements.workflows[i-1]);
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
  check(unique(refs) && unique(runs) && refs.every(ref=>!used.has(ref)),'缺失或复用原件');
  for (const ref of refs) used.add(ref);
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
  const {requirements,usage,previous_usage,challenge,challenge_original,replay,...source} = JSON.parse(bytes.toString('utf8'));
  check(replay===undefined || (data.baseline && data.plan.feedback?.source==='incident'),'仅故障改后复评接受回放原件');
  check(object(requirements) && digest(requirements)===process.env.CECELIA_REQUIREMENTS_SHA256,
    '缺原单冻结要求或摘要不符');
  for (const [part,bills] of [[data,usage],[data.baseline,previous_usage]]) {
    if (!part) continue;
    const {plan,pin,inventory} = part;
    check(requirements.plan_sha256===digest(plan) && requirements.entry===pin.entry &&
      equal(requirements.workflows.map(w=>w.id),plan.workflows),'计划、入口或使用方偏离原单原件');
    if (plan.purpose==='behavior') continue;
    const orders = inventory?.costs?.map(({workflow_id,orders})=>({workflow_id,
      orders:orders.map(({ref,children,retries,charges})=>({ref,children,retries,charges}))}));
    check(Array.isArray(bills) && equal(bills,orders),'缺计费端独立流水或主子用量不符');
    for (const {id,actions} of requirements.workflows) {
      const row = inventory.costs.find(c=>c.workflow_id===id);
      if (plan.purpose==='release') check(row?.opportunities.every(s=>!s.scriptable || s.fixed_actions?.length),
        '发布前须核实完整固定动作');
      check(row && Array.isArray(actions) && equal(actions,row.opportunities.map(({key,fixed_actions})=>
        ({key,fixed_actions:fixed_actions??[]}))),'固定动作范围偏离原单');
    }
  }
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
    return {original:verification,requirements,challenge,challenge_original,replay};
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
  return {original:assessment,requirements,challenge,challenge_original,replay};
}

function checkCase(packet,original,{plan,pin},used,now,feedback) {
  check(object(packet) && equal(Object.keys(packet).sort(),['delivery','order','readback'])
    && object(original),'缺独立用例或读回原件');
  const {order,delivery,readback} = packet;
  const result = verify(packet,now,original);
  check(!result.missing.length && result.differences.every(k=>['交件.observation','读回.observation'].includes(k)),
    '用例核验失败 '+[...result.missing,...result.differences].join('、'));
  check(![order.actor,delivery.actor,readback.actor].includes(plan.owner),'作者不能自验用例');
  check(order.id===plan.id && order.object_id===plan.target && order.phase===pin.version
    && order.max_age_ms===plan.max_age_ms && !order.side_effects.length,'用例错单、错版、时限不符或有副作用');
  const {expected} = order;
  const {output} = readback;
  const nonempty = value=>object(value) && Object.keys(value).length>0;
  check(equal(delivery.output,output) && [expected,output].every(row=>equal(row.pin,pin)
    && nonempty(row.input) && nonempty(row.observation) && equal(row.feedback,feedback)
    && Object.keys(row).length===(feedback ? 4 : 3))
    && equal(expected.input,output.input),'用例版本、反馈、输入、观测或交件与读回不符');
  const ids = [order.run_id,...result.refs];
  check(unique(ids) && ids.every(id=>!used.has(id)),'用例复用修订、运行编号或原件');
  for (const id of ids) used.add(id);
  return result;
}

function checkChallenge({challenge,challenge_original,replay,requirements},report,baseline,change,used,now) {
  const {plan}=report;
  for (const id of [change.ref,...report.runs,...baseline.receipt.runs]) used.add(id);
  if (plan.feedback) used.add(plan.feedback.ref);
  function candidate(packet,original,key,feedback) {
    const result=checkCase(packet,original,report,used,now,feedback);
    check(packet.order.at>change.at,'候选用例须在修订后执行');
    report.refs.push(...result.refs);
    report.runs.push(packet.order.run_id);
    if (result.verdict!=='PASS') report.findings.push({workflow_id:null,key});
  }
  candidate(challenge,challenge_original,'challenge');
  report.challenge_input_sha256 = digest(challenge.order.expected.input);
  check(report.challenge_input_sha256!==plan.input_sha256,'挑战不能复用原单输入');
  const {feedback}=plan;
  if (feedback?.source!=='incident') return;
  check(object(replay) && equal(Object.keys(replay).sort(),['after','after_original','before','before_original']),
    '缺原版和候选故障回放原件');
  check(feedback.target===plan.target && feedback.base===baseline.pin.version &&
    [feedback.ref,feedback.source_id,feedback.feedback].every(text),'回放反馈与原单不符');
  const {before,before_original,after,after_original}=replay;
  const prior=checkCase(before,before_original,baseline,used,now,feedback);
  check(before.readback.at<=baseline.receipt.at && prior.verdict==='FAIL','原版未在改前评估时重现故障');
  candidate(after,after_original,'incident_replay',feedback);
  for (const {order:{expected},readback:{output}} of [before,after]) {
    check(digest(expected.input)===plan.input_sha256 && equal(expected.observation,requirements.incident_expected),
      '回放偏离原单冻结输入或预期');
    check(equal(Object.keys(output.observation).sort(),Object.keys(expected.observation).sort()),
      '回放未读回冻结观测项');
  }
  report.replay_before={run_id:before.order.run_id,refs:prior.refs,evidence_sha256:prior.evidence_sha256};
}

function cycle(op,data,proof,now) {
  const {original,requirements,challenge,challenge_original}=proof;
  check(['001','002','003'].includes(op),'操作无效');
  const used = new Set();
  const {change,baseline,...current} = data;
  const author = authors.get(current.plan.kind);
  const before = op==='003' && change===undefined;
  if (op==='001') check(change && assessmentOperation(data)==='001','缺创建原件或误用修订单');
  if (current.plan.feedback?.source==='user') check(current.plan.handoff,'用户纠正缺原交接');
  if (op==='002') check(change===undefined,'只读评估不能提交变更');
  check((op==='003' && !before) === (baseline!==undefined),'阶段或基线缺失');
  if (!baseline) check(challenge===undefined && challenge_original===undefined,'仅改后复评接受挑战原件');
  if (change!==undefined) {
    check(Object.keys(change).every(k=>['ref','pin','at'].includes(k) ||
      (current.plan.handoff && ['review','bundle','grades'].includes(k))),'修订包含未知字段');
    check(text(change.ref) && equal(change.pin,current.pin) && time(change.at) && current.packets.every(p=>p.order.at>change.at),'须先完成隔离修订再评估');
  }
  if (current.plan.handoff && change) {
    check(object(change.review),'缺盲包、评分或复核原件');
    const f = current.plan.feedback;
    if (f) check(original.change.bundle?.request?.findings?.some(row=>
      ['source','source_id','ref','feedback','target','base'].every(key=>row[key]===f[key])),'纠正与盲评来源或内容不符');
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
    const {status,at,owner_action,retry,...reported} = receipt;
    if (retry!==undefined) check(status==='ready_for_revision' && retry?.target===old.plan.target,'退修基线对象不符');
    const sourceOp = status==='ready_for_revision' ? '003' : '002';
    check(owner_action===undefined || owner_action===ownerAction(sourceOp,status),'基线回执动作不符');
    check(time(at) && at<change.at &&
      old.packets.every(p=>p.readback.at<=at) && equal(old.plan,current.plan)
      && old.pin.version!==current.pin.version && old.pin.revision!==current.pin.revision,'须先评估同对象原版');
    const prior = evaluate(old,original.baseline,now,used,requirements);
    const priorAuthor = old.plan.kind==='Script' && reported.author==='dev' ? 'dev' : author;
    check((status==='ready_for_revision' || status===(prior.findings.length?'findings':'evaluated')) &&
      equal(reported,{...prior,author:priorAuthor,applied:false,formal_release:false}),'基线回执不符');
  }
  const report = evaluate(current,original,now,used,requirements,baseline?.pin);
  if (baseline) {
    checkChallenge(proof,report,baseline,change,used,now);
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
