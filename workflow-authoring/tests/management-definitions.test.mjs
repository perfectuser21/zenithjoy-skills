import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {test} from 'node:test';
import {definition as verification} from '../../workflow-verification/scripts/local.mjs';

const read = path => readFileSync(new URL('../../' + path, import.meta.url), 'utf8');
const repo = 'perfectuser21/zenithjoy-skills';
const verifierId = 'e59948d1-2c22-4780-afab-5afaa559cd4b';
const workflows = [
  {
    skill:'activity-authoring', id:'ed197d85-d741-4534-9d96-f7c408e90dd7',
    steps:['draft','validate_cases','verification'],
    inputs:['request_ref','inventory_ref','boundary_ref','suite_ref','runs_ref'],
  },
  {
    skill:'workflow-improvement', id:'0c02e4cc-09bf-4485-a422-48997abdade5',
    steps:['reflect','correct','eval'],
    inputs:['feedback_ref','history_ref','inventory_ref','previous_rule_ref','originals_ref','trials_ref','grades_ref','grades_original_ref'],
  },
];

for (const {skill,id,steps,inputs} of workflows) {
  test(skill + ' 固定定义保留原入口、只读权限和逐步交件', () => {
    const d = JSON.parse(read(skill + '/workflow.json'));
    assert.equal(Object.hasOwn(d,'source'),false);
    assert.equal(d.key,skill.replaceAll('-','_'));
    assert.deepEqual(d.runtime,{skill_id:id,entrypoint:'Codex:'+skill,transport:'codex-bridge'});
    assert.deepEqual(d.activities.map(a=>a.key),steps);
    assert.deepEqual(d.input_schema.required.toSorted(),inputs.toSorted());
    assert.equal(d.input_schema.additionalProperties,false);
    const sources = new Map(inputs.map(k=>[k,'$input.'+k]));
    for (const a of d.activities) {
      const shared = a.key === 'verification';
      const path = (shared ? 'workflow-verification' : skill) + '/SKILL.md';
      const version = read(path).split('---')[1].match(/^  version: "([\d.]+)"$/m)?.[1];
      assert.ok(version,path);
      assert.deepEqual(a.implementation,{kind:'skill',skill_id:shared ? verifierId : id,repo,path,ref:path,version,revision:'contract'});
      assert.equal(a.executor_kind,'agent');
      assert.equal(a.mutation_intent,'none');
      assert.equal(a.side_effects,'none');
      assert.notEqual(a.validation?.kind,'schema');
      assert.ok(a.acceptance.length);
      for (const key of a.input_schema.required) {
        assert.ok(sources.has(key),key);
        assert.equal(a.input_mapping[key],sources.get(key));
      }
      for (const key of a.output_schema.required) sources.set(key,'$activity.'+a.key+'.'+key);
    }
    assert.deepEqual(d.output_schema,d.activities.at(-1).output_schema);
    assert.deepEqual(d.output_mapping,Object.fromEntries(d.output_schema.required.map(key=>[key,sources.get(key)])));
  });
}

test('002 保留非空复核指针并按 004 的实际合同交件', () => {
  const d = JSON.parse(read('activity-authoring/workflow.json'));
  const [,cases,check] = d.activities;
  assert.ok(cases.output_schema.required.includes('review'));
  assert.equal(cases.output_schema.properties.review.minLength,1);
  const spec = verification(verifierId,'a'.repeat(40),'测试者','目录样例');
  assert.deepEqual(check.input_schema,spec.inputs);
  assert.deepEqual(check.output_schema,spec.outputs);
  assert.deepEqual(d.output_schema.properties.formal_release.enum,[false]);
});

test('003 仅能提请复核或退修，不能以评估回执批准发布', () => {
  const workflow = JSON.parse(read('workflow-improvement/workflow.json'));
  for (const output of [workflow.output_schema, workflow.activities.at(-1).output_schema]) {
    assert.deepEqual(output.properties.decision_status.enum,['pending_human_review','revise']);
  }
});
