import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {audit} from '../scripts/audit.mjs';
import {comparison,execution,fixedSegment} from './metering.mjs';

function sample() {
  const data = JSON.parse(readFileSync(new URL('./audit.json',import.meta.url)));
  const run = data.runs[0];
  run.environment = 'isolated';
  const plan = comparison(run);
  const log = execution(plan);
  fixedSegment(plan,log);
  data.costs = [plan];
  data.execution = [log];
  return data;
}

function check(edit=()=>{}) {
  const data = sample();
  const [plan] = data.costs, [log] = data.execution;
  edit(plan,log,log.orders[0].steps[0].call);
  const costs = [], metrics = [];
  const gaps = audit(data,false,structuredClone(data.costs),costs,structuredClone(data.execution),metrics);
  return {gaps,cost:costs[0],metric:metrics[0]};
}

test('冻结整段实调和整单 Token，恰好达标，探索与异常分账',()=>{
  const {gaps,cost,metric} = check();
  assert.deepEqual(gaps,[]);
  assert.deepEqual(metric.fixed_actions,[8,8]);
  assert.deepEqual(cost.tokens,{baseline:'300',reuse:'30',exploration:'15',exception:'15'});
  assert.equal(cost.reduction_bps,'9500');
  assert.equal(cost.token_reduction_pct,95);
});

test('控件树成功但未跑完整段、串单、伪造或漏证均拒绝',()=>{
  for (const edit of [
    (p,l,c)=>c.actions.splice(1), (p,l,c)=>c.actions.reverse(),
    (p,l,c)=>c.actions[0].status='failed', (p,l,c)=>c.actions[1].call='别单',
    (p,l,c)=>c.actions[0].ref=c.ref, (p,l,c)=>c.actions[1].ref=c.actions[0].ref,
    (p,l,c)=>delete c.actions, (p,l,c)=>c.initiator='timer',
    p=>p.opportunities[0].fixed_actions.pop(), (p,l)=>l.activities[0].fixed_actions.pop(),
    (p,l)=>delete l.orders[2].steps[0].recovery.check,
    (p,l)=>l.orders[1].task_id=l.orders[0].task_id,
    (p,l)=>{p.opportunities[0].fixed_actions=l.activities[0].fixed_actions=[]}
  ]) assert.ok(check(edit).gaps.length,String(edit));
});

test('整单费用下降仍须满足原单 Token 目标，少算主子、重试、缓存均拒绝',()=>{
  for (const edit of [
    (p,l)=>delete l.usage, (p,l)=>l.usage.pop(),
    (p,l)=>l.usage[0].charges.pop(), (p,l)=>l.usage[1].charges.splice(1,1),
    (p,l)=>l.token_reduction_pct=96, p=>delete p.token_reduction_pct,
    ...[0,100,95.1,'95',96,undefined].map(n=>(p,l)=>p.token_reduction_pct=l.token_reduction_pct=n),
    ...['input','output','cache_write','cache_read'].map((k,i)=>(p,l)=>{
      p.orders[1].charges[1+i%2][k]++;
      l.usage[1].charges[1+i%2][k]++;
    })
  ]) assert.ok(check(edit).gaps.length,String(edit));
});
