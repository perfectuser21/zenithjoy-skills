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
    inputs:{
      draft:['request_ref','inventory_ref','boundary_ref'],
      validate_cases:['suite_ref','runs_ref','outcomes_ref','order','delivery','readback','review'],
    },
  },
  {
    skill:'workflow-improvement', id:'0c02e4cc-09bf-4485-a422-48997abdade5',
    steps:['reflect','correct','eval'],
    inputs:{
      reflect:['feedback_ref','history_ref','inventory_ref','handoff_ref'],
      correct:['previous_rule_ref','proposal_ref','rollback_ref'],
      eval:['originals_ref','trials_ref','grades_ref','grades_original_ref','readbacks_ref','review_ref'],
    },
  },
];

for (const {skill,id,steps,inputs} of workflows) {
  test(skill + ' 固定定义保留原入口、只读权限和逐步交件', () => {
    const d = JSON.parse(read(skill + '/workflow.json'));
    assert.equal(Object.hasOwn(d,'source'),false);
    assert.equal(d.key,skill.replaceAll('-','_'));
    assert.deepEqual(d.runtime,{skill_id:id,entrypoint:'Codex:'+skill,transport:'codex-bridge'});
    assert.deepEqual(d.activities.map(a=>a.key),steps);
    const fields = Object.values(inputs).flat();
    assert.deepEqual(d.input_schema.required.toSorted(),fields.toSorted());
    assert.equal(d.input_schema.additionalProperties,false);
    const sources = new Map();
    for (const a of d.activities) {
      const shared = a.key === 'verification';
      const path = (shared ? 'workflow-verification' : skill) + '/SKILL.md';
      const version = read(path).split('---')[1].match(/^  version: "([\d.]+)"$/m)?.[1];
      assert.ok(version,path);
      assert.deepEqual(a.implementation,{kind:'skill',skill_id:shared ? verifierId : id,repo,path,ref:path,version,revision:'contract'});
      assert.equal(a.executor_kind,'agent');
      assert.equal(a.mutation_intent,'none');
      assert.equal(a.side_effects,'none');
      assert.deepEqual(a.validation,{kind:'independent'});
      assert.ok(a.acceptance.length);
      for (const field of inputs[a.key] ?? []) {
        const ref = {type:'string',minLength:1};
        assert.deepEqual(d.input_schema.properties[field],ref);
        assert.deepEqual(a.input_schema.properties[field],ref);
        assert.ok(a.input_schema.required.includes(field),a.key+'.'+field);
        sources.set(field,'$input.'+field);
      }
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
  for (const key of spec.inputs.required) {
    assert.equal(check.input_mapping[key],'$activity.validate_cases.'+key);
  }
  assert.deepEqual(d.output_schema.properties.formal_release.enum,[false]);
});

test('003 仅能提请复核或退修，不能以评估回执批准发布', () => {
  const workflow = JSON.parse(read('workflow-improvement/workflow.json'));
  const [,correct,evaluation] = workflow.activities;
  for (const key of ['proposal_ref','rollback_ref']) {
    assert.equal(correct.input_mapping[key],'$input.'+key);
    assert.equal(evaluation.input_mapping[key],'$activity.correct.'+key);
  }
  for (const output of [workflow.output_schema, workflow.activities.at(-1).output_schema]) {
    assert.deepEqual(output.properties.decision_status.enum,['pending_human_review','revise']);
  }
});
