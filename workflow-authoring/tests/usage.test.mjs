import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {audit} from '../scripts/audit.mjs';
import {comparison,execution,fixedSegment} from './metering.mjs';

function check(edit,strict=false) {
  const data = JSON.parse(readFileSync(new URL('./audit.json',import.meta.url)));
  const run = data.runs[0];
  run.environment = 'isolated';
  const plan = comparison(run);
  const log = execution(plan);
  if (strict) fixedSegment(plan,log);
  edit(plan,log);
  data.costs = [plan];
  data.execution = [log];
  return audit(data,false,structuredClone(data.costs),[],structuredClone(data.execution),[]);
}

const zero = {input:0,cache_write:0,cache_read:0,output:0};

test('旧单与整段单逐单核实主 Agent 非零用量，子调用不能替代主调用',()=>{
  for (const strict of [false,true]) {
    for (const i of [0,1,2,3,4]) {
      const gaps = check((plan,log)=>{
        const {charges} = plan.orders[i];
        for (const row of charges) if (row.agent === 'main') Object.assign(row,zero);
        if (strict) log.usage[i].charges = structuredClone(charges);
      },strict);
      assert.ok(gaps.some(gap=>gap.endsWith('缺主 Agent 实际用量')),String(i));
    }
  }
});

test('保留零消耗失败记录，整单主 Agent 重试有实际用量即可',()=>{
  assert.deepEqual(check(plan=>Object.assign(plan.orders[1].charges[0],zero)),[]);
});

test('四项单价和计费明细之外的收费项不能漏算',()=>{
  for (const edit of [
    plan=>{ for (const row of [plan,...plan.orders]) row.rates.tool = 10; },
    plan=>plan.orders[1].charges[0].tool_fee = 100
  ]) assert.ok(check(edit).length,String(edit));
});

test('执行端记录的子身份与重试次数须同账单相符',()=>{
  for (const edit of [
    (plan,log)=>{
      log.orders[0].children = ['child'];
      plan.orders[1].children = [];
      plan.orders[1].charges.splice(1,1);
    },
    (_,log)=>log.orders[0].children = ['other'],
    (_,log)=>log.orders[0].retries = 2
  ]) assert.ok(check(edit).length,String(edit));
  assert.deepEqual(check((_,log)=>Object.assign(log.orders[0],{children:['child'],retries:1})),[]);
});
