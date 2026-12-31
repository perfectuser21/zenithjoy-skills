import {createHash, randomInt, randomUUID} from 'node:crypto';
import {isDeepStrictEqual as equal} from 'node:util';
import {draft, digest as stableDigest, uuid, version} from '../../activity-authoring/scripts/definition.mjs';
import {makePlan} from '../../workflow-authoring/scripts/factory.mjs';
import {verify} from '../../workflow-verification/scripts/local.mjs';
import {existsSync,realpathSync,readFileSync} from 'node:fs';

const check = (ok, message) => { if (!ok) throw new Error(message); };
const text = s => typeof s === 'string' && s.length > 0 && s === s.trim();
const unique = items => items.every(text) && new Set(items).size === items.length;
const sha256 = value => createHash('sha256').update(value).digest('hex');
const digest = value => sha256(JSON.stringify(value));

function issueGroup({supervisor, owner, target, base, findings}, category) {
  check([supervisor, owner, target, base, category].every(text), '缺归属、版本或类别');
  check(Array.isArray(findings) && findings.length && findings.every(f =>
    text(f.category) && text(f.feedback) && ['user','incident'].includes(f.source)), '缺反馈或事件');
  const historical = findings.every(f => !Object.hasOwn(f,'target') && !Object.hasOwn(f,'base'));
  check(historical || findings.every(f => f.target === target && f.base === base), '反馈对象或基线不符');
  check(unique(findings.map(f => f.ref)) && unique(findings.map(f => f.source_id)), '原件或来源缺失或重复');
  const group = findings.filter(f => f.category === category);
  check(group.length, '缺同类反馈');
  check(group.every(f => f.severity === undefined || f.severity === 'normal'
    || (f.severity === 'serious' && text(f.impact))), '严重事件须有影响原件');
  return group;
}

function eligible(group) {
  return group.length >= 2 || group[0]?.source === 'user';
}

function develop(ticket, decision) {
  const {actor, basis, first, context, spec} = decision;
  const {target, base, workflow_id, expected_version} = context;
  check(text(actor) && text(basis) && target === ticket.target && base === ticket.base &&
    uuid(workflow_id) && version(expected_version), '缺主 Agent 判断或流程基线不符');
  check(first === (ticket.route === '001' ? 'workflow' : 'activity'), '首次偏离与修订去向不符');
  const sources = [...ticket.sources].sort((a,b) => a.ref < b.ref ? -1 : 1);
  const request_key = '003.' + stableDigest({context,sources,first});
  const trace = JSON.stringify({request_key,target,base,sources,scope:ticket.scope,retest:ticket.retest});
  const result = {...ticket,decision,request_key};
  if (first === 'workflow') {
    check(spec === undefined, '流程修订不附活动草稿');
    return {...result,request:{operation:'update',actor:ticket.owner,workflow_id,expected_version,
      request_key,goal:ticket.scope + ' ' + trace}};
  }
  check(spec?.operation === 'update' && spec.key === context.activity_key &&
    spec.previous?.version === context.activity_version && text(spec.goal), '活动基线不符');
  const request = {...spec,goal:spec.goal + ' ' + trace};
  return {...result,request,draft:draft(request)};
}

function resumeOriginalPlan(ticket, original_goal, finding) {
  const {target,base,owner} = ticket;
  const {task_id,scene} = original_goal;
  check(uuid(task_id) && equal(original_goal,{task_id,scene,target,base,owner}), '原目标缺任务号、字段或归属版本不符');
  const plan = makePlan({scene,target},false);
  check(['create','improve'].includes(plan.flow) && plan.kind, '原计划须是创建、优化或故障修复');
  return {...ticket,status:'resume_original_plan',owner_action:'revise_and_retest',original_goal,feedback:finding};
}

function handoff(request, group, {route, scope, retest, decision}, batch) {
  const {supervisor, owner, target, base, findings} = request;
  const category = group[0].category;
  check(group.length === findings.length && group.every(f => f.target === target && f.base === base),
    '交接须对应同类、同目标和同版本原件');
  if (request.original_goal !== undefined) group = batch;

  const sources = group.map(({ref, source_id}) => ({ref, source_id}));
  const ticket = {supervisor,owner,target,base,category,sources,originals_checked:true,applied:false,formal_release:false};
  if (request.original_goal !== undefined) {
    check(route === undefined && decision === undefined &&
      group.every(f => f.source === 'incident' && f.severity !== 'serious'),
      '原目标续修只接受无新派发的普通事件');
    return resumeOriginalPlan(ticket,request.original_goal,group[0]);
  }
  if (!eligible(group)) {
    const serious = group[0].severity === 'serious';
    if (decision === undefined && (serious || route === undefined)) return {...ticket,status:serious ? 'pending_review' : 'recorded'};
    check(serious && decision, '普通首例只留痕');
  }
  check(['001','002'].includes(route) && text(scope) && text(retest), '缺修订去向、范围或复验条件');
  const pending = {...ticket,route,scope,retest,status:'pending_development'};
  return decision === undefined ? pending : develop(pending,decision);
}

function checkReplay(request, runs, originals) {
  const {handoff, target, owner, supervisor} = request;
  const actors = [owner,supervisor,handoff.decision.actor,handoff.decision.spec?.author,...runs.map(r=>r.actor)];
  check(Array.isArray(originals) && originals.length === runs.length,
    '缺逐次独立读回');
  const refs = request.findings.map(f=>f.ref);
  for (const [i,run] of runs.entries()) {
    const {order,delivery,readback} = run.verification;
    const result = verify(run.verification,Date.now(),originals[i]);
    check(result.verdict === 'PASS' && !actors.includes(readback.actor) &&
      (!run.verification.review || !actors.includes(run.verification.review.actor)) &&
      order.id === handoff.request_key && order.run_id === run.source_id &&
      order.object_id === target && order.phase === run.version &&
      delivery.actor === run.actor && delivery.ref === run.ref &&
      equal(delivery.output,{finding:run.finding,result:run.result,output:run.output}),
      '004 原件、身份或回放错配');
    refs.push(...result.refs);
    const {cost_micro,elapsed_ms,currency,pricing,script,receipt} = run.measurement;
    check(Number.isSafeInteger(cost_micro) && cost_micro >= 0 && Number.isSafeInteger(elapsed_ms) &&
      elapsed_ms > 0 && text(currency) && text(pricing) && currency === runs[0].measurement.currency &&
      pricing === runs[0].measurement.pricing, '缺同口径成本或耗时');
    if (script !== null || receipt !== null) {
      check(text(script) && text(receipt), '缺脚本版本或调用回执');
      refs.push(receipt);
    }
  }
  check(unique(refs), '反馈、核验和脚本调用须有独立原件');
}

function prepare(request, order, nonce) {
  const {base, revision, findings, proposal, rubric, cases} = request;
  check(unique([base, revision]), '版本不独立');
  check([proposal.change, proposal.reason, proposal.rollback].every(text) &&
    ['architecture','type','lint','test','docs'].includes(proposal.level), '修订提案不完整');
  const group = issueGroup(request, proposal.category);
  check(eligible(group) || request.handoff?.decision && request.handoff.status === 'pending_development',
    '单次事件缺复核交接');
  if (request.handoff !== undefined) {
    check(equal(request.handoff, handoff(request, group, request.handoff)), '交接与当前反馈或归属不符');
  }
  check(Array.isArray(rubric) && rubric.length >= 3 && rubric.length <= 6 && unique(rubric), '须有三至六项独立标准');
  check(Array.isArray(cases) && unique(cases.map(c => c.prompt)), '须有不同的样例输入');
  const covered = new Set(cases.filter(c => c.kind === 'counterexample').map(c => c.finding));
  const missing = findings.flatMap((f,i) =>
    f.target === request.target && f.category === proposal.category && !covered.has(f.ref) ? [i+1] : []);
  check(!missing.length, '缺少反例，原件序号 ' + missing.join('、'));
  check(covered.size && cases.some(c => c.kind === 'regression'), '须有不同的历史反例与回归样本');
  check(text(nonce) && Array.isArray(order) && order.length === cases.length && order.every(n => n === 0 || n === 1), '盲序无效');
  const evidence = [...findings];
  const pairs = cases.map(({kind, finding, prompt, expected, runs}, i) => {
    check(['regression','counterexample'].includes(kind), '样例类型无效');
    if (request.handoff || kind === 'counterexample' || finding !== undefined) {
      check(group.some(f => f.ref === finding), '样例须关联同类原件');
    }
    check(text(expected) && Array.isArray(runs) && runs.length === 2 &&
      unique(runs.map(r => r.actor)) && runs.every(r => text(r.output) && text(r.result)), '缺少独立的旧新回放');
    check(runs[0].version === base && runs[1].version === revision, '回放版本错配');
    if (request.handoff || runs.some(r => r.finding !== undefined)) {
      check(request.handoff && runs.every(r => r.finding === finding), '缺交接或回放与原反馈不符');
    }
    evidence.push(...runs);
    return {prompt, A: runs[order[i]].output, B: runs[1-order[i]].output};
  });
  check(unique(evidence.map(item => item.ref)), '原件指针缺失或重复');
  check(unique(evidence.map(item => item.source_id)), '事件或回放来源缺失或重复');
  const oldActors = new Set(cases.map(c => c.runs[0].actor));
  check(!cases.some(c => oldActors.has(c.runs[1].actor)), '旧新执行者不能交叉');
  return {request, order, nonce, packet:{id:digest([nonce, request, order]), rubric, pairs}};
}

function review({request, order, nonce, packet}, {id, judge, grades}) {
  const clean = prepare(request, order, nonce);
  check(id === clean.packet.id && digest(packet) === digest(clean.packet), '盲评包已变化或评分错配');
  const {supervisor, owner, cases, proposal, rubric, findings} = request;
  check(text(judge) && ![supervisor, owner, request.handoff?.decision?.actor, request.handoff?.decision?.spec?.author, ...cases.flatMap(c => c.runs.map(r => r.actor))].includes(judge), '评审须独立');
  check(Array.isArray(grades) && grades.length === cases.length, '缺盲评分');
  const results = cases.map(({prompt, kind, finding, expected, runs}, i) => {
    const grade = grades[i];
    check(grade.prompt === prompt, '评分样本错配');
    const scores = ['A','B'].map(label => {
      const {marks, basis, output_sha256} = grade[label];
      check(output_sha256 === sha256(packet.pairs[i][label]), '评分交件错配');
      check(text(basis) && Array.isArray(marks) && marks.length === rubric.length &&
        marks.every(m => typeof m === 'boolean'), '须逐项打分并注明依据');
      return marks.every(Boolean);
    });
    const [old, next] = runs;
    const baseline = old.result === expected && scores[order[i]];
    const candidate = next.result === expected && scores[1-order[i]];
    const consistent = old.output !== next.output || (old.result === next.result &&
      digest(grade.A.marks) === digest(grade.B.marks));
    const comparison = request.handoff?.decision && runs.map(r=>({...r.measurement,readback:r.verification.readback.ref}));
    const cheaper = !comparison || comparison[1].cost_micro < comparison[0].cost_micro;
    return {kind, finding, comparison, source_id:findings.find(f => f.ref === finding)?.source_id,
      refs:runs.map(r => r.ref), run_ids:runs.map(r => r.source_id), baseline, candidate,
      pass:cheaper && consistent && candidate && (kind === 'regression' ? baseline : !baseline)};
  });
  const categories = [...new Set(findings.map(f => f.category))].map(category => {
    const refs = findings.filter(f => f.category === category).map(f => f.ref);
    return {category, refs, repeated:refs.length >= 2};
  });
  const {category, change, reason, level, rollback} = proposal;
  return {id, supervisor, owner, judge, target:request.target, base:request.base, revision:request.revision,
    handoff:request.handoff, categories, proposal:{category, change, reason, level, rollback}, results,
    status:results.every(r => r.pass) ? 'verified' : 'revise'};
}

export function checkTicket(h) {
  const {decision,request_key,request,draft:activity,...ticket} = h;
  check([h.supervisor,h.category,h.retest].every(text) && h.sources.length &&
    unique(h.sources.map(s=>s.ref)) && unique(h.sources.map(s=>s.source_id)) &&
    equal(develop(ticket,decision),h),'交接缺来源或与研发请求不一致');
}

export function recheckReview(change,original) {
  const compact = change.bundle === undefined && change.grades === undefined;
  const {bundle,grades} = compact ? original : change;
  const report = change.review;
  const runs = request=>request.cases.flatMap(c=>c.runs);
  const readbacks = compact ? original.readbacks : runs(original.bundle.request).map(r=>r.verification.readback);
  checkReplay(bundle.request,runs(bundle.request),readbacks);
  const result = review(bundle,grades);
  if (!compact && result.status==='verified' && report.status==='pending_human_review') result.status = report.status;
  check(equal(report,{...result,grades_checked:true,originals_checked:false,applied:false,formal_release:false}),
    '盲评与评分原件不符');
}

if (import.meta.main ?? (process.argv[1] && existsSync(process.argv[1]) && realpathSync(process.argv[1]) === realpathSync(import.meta.filename))) try {
  const [action, ...paths] = process.argv.slice(2);
  const blind = action === 'blind';
  const {originalsMatch, originalPath} = await import('../../workflow-verification/scripts/originals.mjs');
  const file = (blind || action === 'review') && originalPath(paths);
  check(action === 'review' ? file && [1,2].includes(paths.length) : (blind || action === 'handoff') && paths.length === 2,
    '用法为 handoff 或 blind 请求.json 独立原件.json [--original 读回.json] 或 review 私有包.json [评分.json] --original 评分原件.json');
  const [input, evidence] = paths.map(p => JSON.parse(readFileSync(p, 'utf8')));
  let report;
  if (action === 'review') {
    const grades = JSON.parse(readFileSync(file,'utf8'));
    check(evidence === undefined || equal(evidence, grades), '评分与独立原件不符');
    report = {...review(input, grades), grades_checked:true};
  } else {
    const {handoff:archive, context, original_goal, ...originals} = evidence;
    check(equal(original_goal,input.original_goal) && (!blind || original_goal === undefined), '原目标与独立原件不符');
    check(equal(context, blind ? undefined : input.decision?.context), '独立目录与目标基线不符');
    const claims = {finding:input.findings};
    if (blind) claims.run = input.cases.flatMap(c => c.runs);
    check(equal(archive, blind ? input.handoff : undefined), '交接与独立归档不符');
    check(originalsMatch(originals, claims), '缺独立原件或事件、回放与原件不符');
    const category = blind ? input.proposal.category : input.findings[0]?.category;
    const refs = new Set(input.findings.map(f => f.ref));
    const batch = originals.finding.filter(f => f.target === input.target && f.base === input.base && f.category === category);
    check(batch.every(f => refs.has(f.ref)), '须列全同批同目标同版本的同类事件');
    if (blind && input.handoff?.decision) {
      check(file, '缺 004 独立读回文件');
      checkReplay(input,claims.run,JSON.parse(readFileSync(file,'utf8')));
    } else if (blind) {
      check(!file && !claims.run.some(r=>r.verification || r.measurement), '新回放须有结构化交接');
    }
    report = blind ? prepare(input, input.cases.map(() => randomInt(2)), randomUUID())
      : handoff(input, issueGroup(input, category), input, batch);
  }
  if (action === 'handoff' && report.status === 'recorded') report.owner_action = 'check_original_goal';
  console.log(JSON.stringify({...report, originals_checked:action !== 'review', applied:false, formal_release:false}));
} catch (error) {
  console.log(JSON.stringify({status:'invalid', applied:false, formal_release:false,
    reason:error.constructor === Error ? error.message : '请检查文件和 JSON 结构'}));
  process.exitCode = 1;
}
