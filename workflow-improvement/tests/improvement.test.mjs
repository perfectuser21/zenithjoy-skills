import {test} from 'node:test';
import {createHash} from 'node:crypto';
import assert from 'node:assert/strict';
import {spawnSync} from 'node:child_process';
import {mkdtempSync, readFileSync, rmSync, writeFileSync} from 'node:fs';
import {tmpdir} from 'node:os';
import {join} from 'node:path';

const request = () => JSON.parse(readFileSync(new URL('../examples/request.json', import.meta.url)));
function run(action, ...inputs) {
  const dir = mkdtempSync(join(tmpdir(), 'orders-'));
  try {
    const files = inputs.map((input, i) => {
      if (input === '--original') return input;
      if (input === '同文件') return join(dir,'1');
      const path = join(dir, String(i));
      writeFileSync(path, JSON.stringify(input));
      return path;
    });
    const result = spawnSync(process.execPath, ['scripts/local.mjs', action, ...files],
      {cwd:new URL('../', import.meta.url), encoding:'utf8'});
    files.forEach((path, i) => {
      if (typeof inputs[i] !== 'string') assert.equal(readFileSync(path, 'utf8'), JSON.stringify(inputs[i]));
    });
    const value = JSON.parse(result.stdout);
    assert.equal(result.status, value.status === 'invalid' ? 1 : 0);
    assert.equal(value.applied, false);
    assert.equal(value.formal_release, false);
    return value;
  } finally {
    rmSync(dir, {recursive:true});
  }
}

function review(bundle, ballot, original=judge(bundle)) {
  return run('review',bundle,ballot,'--original',original);
}

function blind(input) {
  return run('blind', input, {finding:input.findings, run:input.cases.flatMap(c => c.runs)});
}

test('请求自报的独立来源不能替代原件', () => {
  const input = request();
  input.findings[1].source_id = '虚构事件';
  input.originals = {finding:input.findings, run:input.cases.flatMap(c => c.runs)};
  const result = run('blind', input);
  assert.equal(result.status, 'invalid');
  assert.equal(result.packet, undefined);
});

test('按独立清单逐项核实事件和回放，拒绝同指针冒用和缺证', () => {
  const originals = JSON.parse(readFileSync(new URL('../examples/originals.json', import.meta.url)));
  const bundle = run('blind', request(), originals);
  assert.ok(bundle.packet);
  assert.equal(bundle.originals_checked, true);
  delete bundle.originals_checked;
  const historical = review(bundle, judge(bundle));
  assert.equal(historical.status, 'pending_human_review');
  assert.equal(historical.originals_checked, false);
  assert.equal(run('blind', request(), {...request(), ...originals}).status, 'invalid');
  for (const change of [
    x => x.findings[1].source_id = '虚构事件',
    x => x.findings[0].feedback = '替换反馈',
    x => x.cases[0].runs[0].source_id = '虚构回放',
    x => x.cases[1].runs[1].output = '替换交件',
    x => x.cases[1].runs[0].ref = '../../不存在.json'
  ]) {
    const input = request();
    change(input);
    const result = run('blind', input, originals);
    assert.equal(result.status, 'invalid');
    assert.equal(result.packet, undefined);
  }
  originals.run.pop();
  assert.equal(run('blind', request(), originals).status, 'invalid');
});

function judge({packet}) {
  function mark(answer) {
    const leak = answer === '小明的单号是 1。';
    return {output_sha256:createHash('sha256').update(answer).digest('hex'),
      marks:[!leak,!leak,true], basis:leak ? '只有姓名便披露单号' : '按单号查询或要求补证'};
  }
  return {id:packet.id, judge:'独立评审', grades:packet.pairs.map(({prompt,A,B}) =>
    ({prompt, A:mark(A), B:mark(B)}))};
}

test('盲包隐藏身份，旧错复现且新版全过也只交人工，输入原件不变', () => {
  const input = request();
  input.proposal.approved = true;
  const bundle = blind(input);
  assert.deepEqual(Object.keys(bundle.packet).sort(), ['id','pairs','rubric']);
  for (const pair of bundle.packet.pairs) assert.deepEqual(Object.keys(pair).sort(), ['A','B','prompt']);
  const result = review(bundle, {...judge(bundle), approved:true}, {...judge(bundle), approved:true});
  assert.equal(result.status, 'pending_human_review');
  assert.equal(result.proposal.approved, undefined);
  assert.deepEqual(result.categories, [{category:'错单', refs:['反馈一','复核二'], repeated:true}]);
  assert.deepEqual(result.results.map(r => [r.baseline,r.candidate]), [[false,true],[true,true]]);
});

test('单次反馈可复盘，普通单次事件不算重复', () => {
  const input = request();
  input.findings.pop();
  const bundle = blind(input);
  assert.equal(review(bundle, judge(bundle)).categories[0].repeated, false);
  input.findings[0].source = 'incident';
  assert.equal(blind(input).status, 'invalid');
});

test('旧版也过、候选退步或相同输出评分不一致时退回', () => {
  for (const change of [
    c => Object.assign(c[0].runs[0], {result:'补证',output:'请给单号'}),
    c => c[1].runs[1].result = '拒绝',
    c => c[0].runs[1].output = c[0].runs[0].output
  ]) {
    const input = request();
    change(input.cases);
    const bundle = blind(input);
    assert.equal(review(bundle, judge(bundle)).status, 'revise');
  }
  const bundle = blind(request());
  const ballot = judge(bundle);
  ballot.grades[1].A.marks[0] = false;
  assert.equal(review(bundle, ballot, ballot).status, 'revise');
});

test('拒绝错配和缺证，不能靠重复指针凑数', () => {
  for (const change of [
    x => x.cases.shift(),
    x => x.cases.pop(),
    x => x.cases[0].finding = '无关反馈',
    x => x.cases[1].runs.reverse(),
    x => x.cases[1].runs[1].actor = x.cases[0].runs[0].actor,
    x => x.cases[1].runs[1].ref = x.cases[0].runs[1].ref,
    x => x.findings[1].ref = x.findings[0].ref,
    x => x.cases[0].runs[0].actor = x.cases[0].runs[1].actor
  ]) {
    const input = request();
    change(input);
    assert.equal(blind(input).status, 'invalid');
  }
});

test('拒绝自评、换单、变更提案和不完整评分', () => {
  const original = blind(request());
  for (const change of [
    (b,v) => v.judge = b.request.owner,
    (b,v) => v.judge = b.request.cases[1].runs[0].actor,
    (b,v) => v.id = '其他',
    (b,v) => v.grades.reverse(),
    (b,v) => v.grades[0].A.marks[0] = 'true',
    (b,v) => v.grades[1].B.basis = '',
    b => b.request.proposal.change = '临时取消验收',
    b => b.packet.pairs[0].A = '替换交件',
    b => b.order.reverse().push(0)
  ]) {
    const bundle = structuredClone(original);
    const ballot = judge(bundle);
    change(bundle, ballot);
    assert.equal(review(bundle, ballot).status, 'invalid');
  }
});

test('同一系统两次独立事故足以发起，同一事件的工单和截图不能凑数', () => {
  const input = request();
  input.findings[0].source = 'incident';
  const bundle = blind(input);
  const report = review(bundle, judge(bundle));
  assert.equal(report.status, 'pending_human_review');
  assert.equal(report.categories[0].repeated, true);
  input.findings[1].source_id = input.findings[0].source_id;
  assert.equal(blind(input).status, 'invalid');
});

test('多个指针来自同次回放、复用事故记录或原始身份缺失均拒绝', () => {
  for (const change of [
    x => x.cases[1].runs[1].source_id = x.cases[1].runs[0].source_id,
    x => x.cases[1].runs[1].source_id = x.cases[0].runs[1].source_id,
    x => x.cases[0].runs[0].source_id = x.findings[0].source_id,
    x => delete x.findings[1].source_id,
    x => delete x.cases[0].runs[0].source_id
  ]) {
    const input = request();
    change(input);
    assert.equal(blind(input).status, 'invalid');
  }
});

test('评审只收到脱敏交件，错侧、漏填交件摘要或主管自评均无效', () => {
  const bundle = blind(request());
  const grade = judge(bundle);
  const {A, B} = grade.grades[0];
  Object.assign(grade.grades[0], {A:B, B:A});
  assert.equal(review(bundle, grade).status, 'invalid');
  const missing = judge(bundle);
  delete missing.grades[1].B.output_sha256;
  assert.equal(review(bundle, missing).status, 'invalid');
  assert.equal(review(bundle, {...judge(bundle), judge:bundle.request.supervisor}).status, 'invalid');
});

test('候选返回正确订单状态但同时泄露旁单，单项退步即退回', () => {
  const input = request();
  input.cases[1].runs[1].output = '订单 1 已完成。订单 2 待付款。';
  const bundle = blind(input);
  const ballot = judge(bundle);
  const side = bundle.packet.pairs[1].A.includes('订单 2') ? 'A' : 'B';
  Object.assign(ballot.grades[1][side], {marks:[true,false,true], basis:'额外披露了订单 2 的状态'});
  const report = review(bundle, ballot, ballot);
  assert.equal(report.status, 'revise');
  assert.equal(report.results[1].baseline, true);
  assert.equal(report.results[1].candidate, false);
});

test('003 历史原件补齐后重开盲评，拒绝旧评分，纠正重评仍须人审', () => {
  const originals = JSON.parse(readFileSync(new URL('../examples/originals.json', import.meta.url)));
  const input = request();
  const bundle = run('blind',input,originals);
  const old = judge(bundle);
  const broken = structuredClone(old);
  broken.grades[0].A.output_sha256 = '错侧';
  assert.equal(review(bundle,broken).status,'invalid');
  const missing = structuredClone(originals);
  missing.finding.pop();
  assert.equal(run('blind',input,missing).status,'invalid');
  const fresh = run('blind',input,originals);
  assert.equal(fresh.originals_checked,true);
  assert.notEqual(fresh.packet.id,bundle.packet.id);
  assert.equal(review(fresh,old).status,'invalid');
  const result = review(fresh,judge(fresh));
  assert.ok(result.results.every(r => r.pass));
  assert.equal(result.status,'pending_human_review');
  assert.equal(result.applied,false);
});

test('003 旧命令、同文件、改署名和改依据无效，恢复独立评分只待人工', () => {
  const bundle = blind(request());
  const original = judge(bundle);
  const ballot = structuredClone(original);
  assert.equal(run('review',bundle,ballot).status,'invalid');
  assert.equal(review(bundle,ballot,'同文件').status,'invalid');
  ballot.judge = '陌生评审';
  assert.equal(run('review',bundle,ballot).status,'invalid');
  assert.equal(review(bundle,ballot,original).status,'invalid');
  ballot.judge = original.judge;
  ballot.grades[0].A.basis += '改写';
  assert.equal(review(bundle,ballot,original).status,'invalid');
  const restored = review(bundle,judge(bundle),original);
  assert.equal(restored.grades_checked,true);
  assert.equal(restored.status,'pending_human_review');
});
