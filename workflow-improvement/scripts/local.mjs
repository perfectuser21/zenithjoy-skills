import {createHash, randomInt, randomUUID} from 'node:crypto';
import {isDeepStrictEqual as equal} from 'node:util';
import {readFileSync} from 'node:fs';

const check = (ok, message) => { if (!ok) throw new Error(message); };
const text = s => typeof s === 'string' && s.length > 0 && s === s.trim();
const unique = items => items.every(text) && new Set(items).size === items.length;
const sha256 = value => createHash('sha256').update(value).digest('hex');
const digest = value => sha256(JSON.stringify(value));

function issueGroup({supervisor, owner, target, base, findings}, category) {
  check([supervisor, owner, target, base, category].every(text), '缺归属、版本或类别');
  check(Array.isArray(findings) && findings.length && findings.every(f =>
    text(f.category) && text(f.feedback) && ['user','incident'].includes(f.source)), '缺反馈或事件');
  check(unique(findings.map(f => f.ref)) && unique(findings.map(f => f.source_id)), '原件或来源缺失或重复');
  const group = findings.filter(f => f.category === category);
  check(group.some(f => f.source === 'user') || group.length >= 2, '单次事件不足以发起改进');
  return group;
}

function handoff(request, group, {route, scope, retest} = request) {
  const {supervisor, owner, target, base, findings} = request;
  const category = group[0].category;
  check(group.length === findings.length && group.every(f => f.target === target && f.base === base),
    '交接须对应同类、同目标和同版本原件');
  check(['001','002'].includes(route) && text(scope) && text(retest), '缺修订去向、范围或复验条件');
  const sources = group.map(({ref, source_id}) => ({ref, source_id}));
  return {supervisor, owner, target, base, category, sources, route, scope, retest,
    status:'pending_development', originals_checked:true, applied:false, formal_release:false};
}

function prepare(request, order, nonce) {
  const {base, revision, findings, proposal, rubric, cases} = request;
  check(unique([base, revision]), '版本不独立');
  check([proposal.change, proposal.reason, proposal.rollback].every(text) &&
    ['architecture','type','lint','test','docs'].includes(proposal.level), '修订提案不完整');
  const group = issueGroup(request, proposal.category);
  if (request.handoff !== undefined) {
    check(equal(request.handoff, handoff(request, group, request.handoff)), '交接与当前反馈或归属不符');
  }
  check(Array.isArray(rubric) && rubric.length >= 3 && rubric.length <= 6 && unique(rubric), '须有三至六项独立标准');
  check(Array.isArray(cases) && unique(cases.map(c => c.prompt)) &&
    cases.some(c => c.kind === 'regression') && cases.some(c => c.kind === 'counterexample'), '须有不同的历史反例与回归样本');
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
  check(text(judge) && ![supervisor, owner, ...cases.flatMap(c => c.runs.map(r => r.actor))].includes(judge), '评审须独立');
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
    return {kind, finding, source_id:findings.find(f => f.ref === finding)?.source_id,
      refs:runs.map(r => r.ref), run_ids:runs.map(r => r.source_id), baseline, candidate,
      pass:consistent && candidate && (kind === 'regression' ? baseline : !baseline)};
  });
  const categories = [...new Set(findings.map(f => f.category))].map(category => {
    const refs = findings.filter(f => f.category === category).map(f => f.ref);
    return {category, refs, repeated:refs.length >= 2};
  });
  const {category, change, reason, level, rollback} = proposal;
  return {id, supervisor, owner, judge, target:request.target, base:request.base, revision:request.revision,
    handoff:request.handoff, categories, proposal:{category, change, reason, level, rollback}, results,
    status:results.every(r => r.pass) ? 'pending_human_review' : 'revise'};
}

try {
  const [action, ...paths] = process.argv.slice(2);
  const blind = action === 'blind';
  const {originalsMatch, originalPath} = await import('../../workflow-verification/scripts/originals.mjs');
  const file = action === 'review' && originalPath(paths);
  check(['handoff','blind','review'].includes(action) && paths.length === 2,
    '用法为 handoff 或 blind 请求.json 独立原件.json 或 review 私有包.json 评分.json --original 评分原件.json');
  const [input, evidence] = paths.map(p => JSON.parse(readFileSync(p, 'utf8')));
  let report;
  if (action === 'review') {
    check(file && equal(evidence, JSON.parse(readFileSync(file,'utf8'))), '缺独立评分原件或评分与原件不符');
    report = {...review(input, evidence), grades_checked:true};
  } else {
    const {handoff:archive, ...originals} = evidence;
    const claims = {finding:input.findings};
    if (blind) claims.run = input.cases.flatMap(c => c.runs);
    check(equal(archive, blind ? input.handoff : undefined), '交接与独立归档不符');
    check(originalsMatch(originals, claims), '缺独立原件或事件、回放与原件不符');
    report = blind ? prepare(input, input.cases.map(() => randomInt(2)), randomUUID())
      : handoff(input, issueGroup(input, input.findings[0]?.category));
  }
  console.log(JSON.stringify({...report, originals_checked:action !== 'review', applied:false, formal_release:false}));
} catch (error) {
  console.log(JSON.stringify({status:'invalid', applied:false, formal_release:false,
    reason:error.constructor === Error ? error.message : '请检查文件和 JSON 结构'}));
  process.exitCode = 1;
}
