import {pathToFileURL} from 'node:url';
import {effectSpec,evidence as packet} from './effects.mjs';
import {example} from './example.mjs';
import {simulate} from '../scripts/local.mjs';

export function fixture() {
  const {spec} = example();
  const steps = [], packets = {}, goals = {}, records = {}, events = [];
  function add(key, needs, action, source, target) {
    const sources = {text:source};
    let contract = {...spec,readback:'独立台账',key,name:key,goal:key,sources,retry_if:'查询确认未执行且仍获授权'};
    if (action !== 'read') {
      contract = effectSpec(contract,action);
      const output = {text:target ?? 'ab'};
      packets[key] = packet(contract,'demo',{text:'ab'},output,output,'执行者');
    }
    steps.push({contract,needs,action,actor:'执行者',origin:'操作记录'});
    function evidence(phase,text) {
      const tag = key + '/' + phase;
      goals[tag] = {actor:'需求方',source:'业务单',ref:'目标/'+tag,target:{text},via:'独立台账'};
      records[tag] = {actor:'复核人',source:'独立台账',ref:'快照/'+tag,id:'demo',tag,value:{text}};
    }
    if (action !== 'read') evidence(action,'ab');
    if (target) evidence('end',target);
  }
  add('trim',[],'read','$input.text');
  add('audit',[],'read','$input.text',' ab ');
  add('build',['trim'],'cost','$activity.trim.text');
  add('save',['build'],'write','$activity.build.text','AB');
  const plan = {steps,ends:['audit','save']};
  const order = {id:'demo',source:'输入库',input:{text:' ab ',enabled:true},goals,packets};
  const run = async (key,{text}) => {
    events.push('开始/'+key);
    await new Promise(resolve => setImmediate(resolve));
    events.push('结束/'+key);
    const output = {text:key === 'trim' ? text.trim() : text};
    return {output,ref:'交件/'+key,actor:'执行者'};
  };
  const observe = async tag => {
    events.push('核对/'+tag);
    return records[tag];
  };
  const readbacks = Object.fromEntries(Object.entries(packets).map(([k,p]) => [k,structuredClone(p.readback)]));
  return {plan,order,run,observe,events,records,readbacks};
}

const entry = process.argv[1] && pathToFileURL(process.argv[1]).href;
if (import.meta.main ?? (entry && (import.meta.url === entry || import.meta.url === import.meta.resolve(entry)))) {
  const result = await simulate(fixture());
  console.log(JSON.stringify(result));
  if (result.verdict !== 'PASS') process.exitCode = 1;
}
