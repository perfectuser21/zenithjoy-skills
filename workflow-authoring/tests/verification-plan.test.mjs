import test from 'node:test';
import assert from 'node:assert/strict';
import {compose} from '../scripts/compose.mjs';
import {simulate} from '../scripts/local.mjs';
import {example} from './example.mjs';
import {effectExample} from './effects.mjs';
import {fixture} from './local.mjs';

test('001 从实际合同推导核验位置，普通只读仅查终点，保持登记定义不变', () => {
  const end = {key:'upper',stage:'end'};
  for (const action of ['read','write','cost','send']) {
    const {state,plan,packages} = action === 'read' ? example() : effectExample(action);
    const result = compose(state,plan,packages);
    assert.deepEqual(result.verification_plan,action === 'read' ? [end] : [{key:'trim',stage:'before'},end]);
    assert.equal(Object.hasOwn(result.definition,'verification_plan'),false);
  }
});

test('001 并行分支各自保留终点，末步写入同时有动作前与终点核验', async () => {
  const input = fixture();
  input.plan.steps.reverse();
  const result = await simulate(input);
  assert.equal(result.verdict,'PASS');
  assert.deepEqual(new Set(result.verification_plan),new Set([
    {key:'build',stage:'before'}, {key:'save',stage:'before'},
    {key:'audit',stage:'end'}, {key:'save',stage:'end'}
  ]));
});
