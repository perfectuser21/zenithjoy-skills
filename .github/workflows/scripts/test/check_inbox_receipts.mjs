import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { resolve } from 'node:path';
import { pathToFileURL } from 'node:url';

import { runActivity } from '../../../../workflow-verification/scripts/local.mjs';
const run = {
  task_id: 'T', run_id: 'R',
  contract: { workflow: 'douyin_inbox_review', goal: '只读回访', activities: [{ key: 'review' }] },
};
const main = new URL(
  '../../../../business-skills/zenithjoy/services/phone-adb-controller/skills/douyin-leadgen-105/SKILL.md',
  import.meta.url,
);
assert.ok(readFileSync(main, 'utf8').includes('(references/receipt.md)'));
const receipt = readFileSync(new URL('references/receipt.md', main), 'utf8');
const examples = receipt.match(/```jsonl\n([\s\S]*?)\n```/);
assert.ok(examples, '缺少 105 回执样例');
const receipts = examples[1].split('\n').map(line => JSON.parse(line));
assert.deepEqual(receipts.map(r => r.status), ['completed', 'failed', 'needs_review', 'needs_review']);
const [success] = receipts;
const [review] = success.deliveries;
assert.equal(review.activity_key, 'review');

const expected = {replied:true, consented_lead:false, refused:false, drafted:true,
  attributed:true, coverage_complete:true, watermark_advanced:false, sent:false};
const identity = {id:'T', run_id:'R', object_id:'inbox-1', phase:'review/end', at:Date.now(), side_effects:[]};
const input = {order:'task', delivery:'result', readback:'audit', review:''};
for (const [change, verdict] of [[{},'PASS'], [{sent:true},'FAIL'], [{coverage_complete:false},'FAIL'],
  [{replied:false, drafted:true},'FAIL']]) {
  const originals = {
    order:{...identity, actor:'caller', source:'tasks', ref:'task', expected, via:'observations',
      max_age_ms:60000, semantic:false},
    delivery:{...identity, actor:'worker', source:'outputs', ref:'result', output:{...review.outputs.Run.metrics, ...change}},
    readback:{...identity, actor:'verifier', source:'observations', ref:'audit', output:expected},
  };
  const result = await runActivity(input, role => originals[role]);
  assert.equal(result.verdict, verdict, JSON.stringify(change));
}
if (process.argv[2] === '--metrics') process.exit(0);

const { validWorkflowResult } = await import(pathToFileURL(resolve(process.argv[2])));
for (const receipt of receipts) {
  assert.equal(validWorkflowResult(receipt, run), true, receipt.summary);
  assert.ok(Array.isArray(receipt.deliveries));
}

for (const deliveries of [[], [review, review], [{ ...review, activity_key: 'cleanup' }],
  [{ ...review, outputs: {} }], [{ ...review, evidence: {} }]]) {
  assert.equal(validWorkflowResult({ ...success, deliveries }, run), false);
}

for (const [receipt, extra] of [
  [receipts[2], { cleanup: { confirmed: false } }],
  [receipts[3], { activities: [], goal_met: false, review: {} }],
]) {
  const evidence = receipt.evidence.map(item => item.ref);
  assert.ok(evidence.length);
  assert.equal(validWorkflowResult({ ...receipt, ...extra, evidence }, run), false);
  assert.equal(validWorkflowResult({ ...receipt, ...extra }, run), false);
  assert.equal(validWorkflowResult({ ...receipt, evidence }, run), false);
}
console.log('四份回执通过，两种旧格式及各自单项错误均被拒收');
