import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { resolve } from 'node:path';
import { pathToFileURL } from 'node:url';

const { validWorkflowResult } = await import(pathToFileURL(resolve(process.argv[2])));
const run = {
  task_id: 'T', run_id: 'R',
  contract: { workflow: 'douyin_inbox_review', goal: '只读回访', activities: [{ key: 'review' }] },
};
const workflow = readFileSync(new URL(
  '../../../../business-skills/zenithjoy/services/phone-adb-controller/skills/douyin-leadgen-105/SKILL.md',
  import.meta.url,
), 'utf8');
const examples = workflow.match(/```jsonl\n([\s\S]*?)\n```/);
assert.ok(examples, '缺少 105 回执样例');
const receipts = examples[1].split('\n').map(line => JSON.parse(line));
assert.deepEqual(receipts.map(r => r.status), ['completed', 'failed', 'needs_review', 'needs_review']);
for (const receipt of receipts) {
  assert.equal(validWorkflowResult(receipt, run), true, receipt.summary);
  assert.ok(Array.isArray(receipt.deliveries));
}

const [success] = receipts;
const [review] = success.deliveries;
assert.equal(review.activity_key, 'review');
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
