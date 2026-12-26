import { randomUUID } from 'node:crypto';
import { writeFileSync } from 'node:fs';
import { pathToFileURL } from 'node:url';
import { draft, digest } from '../../activity-authoring/scripts/activity.mjs';
import { compose } from '../scripts/compose.mjs';

const schema = {type:'object',properties:{text:{type:'string'}},required:['text'],additionalProperties:false};
export function example(skill = randomUUID(), cap = randomUUID()) {
  const source = {repo:'perfectuser21/cecelia',ref:'contracts/pure.json',revision:'a'.repeat(40)};
  const workflow = {key:'normalize',name:'规范短码',version:'1.0.0',capability_id:cap,channel:'internal',form:'code',
    source,input_schema:schema,output_schema:schema,runtime:{skill_id:skill,entrypoint:'pure',transport:'codex-bridge'}};
  const state = {request:{operation:'create'},catalog:{skills:[{id:skill,status:'active'}],activities:[],workflows:[]},
    outputs:{intake:{capability_id:cap},reuse:{candidates:[{kind:'skill',id:skill,decision:'reuse',reason:'只读处理文本'}]}}};
  const plan = {workflow,steps:[],output_mapping:{text:'$activity.upper.text'}};
  const packages = {}, steps = {};
  const input = {text:' ab '}, expected = {text:'AB'};
  let value = input;
  for (const [key,goal,path,transform,target] of [
    ['trim','去掉两端空白','$input.text',s => s.trim(),'ab'],
    ['upper','转为大写','$activity.trim.text',s => s.toUpperCase(),'AB'],
  ]) {
    const sources = {text:path};
    plan.steps.push({key,goal,input_mapping:sources});
    const spec = {key,name:goal,goal,author:'设计者',version:'1.0.0',operation:'create',catalog_ref:'目录快照',
      decision:'复用纯文本技能',inputs:schema,outputs:schema,sources,source,destination:'结果集',readback:'结果快照',
      failure:'停止',missing:'补快照',idempotency:'同单复查',dependencies:'文本规范第一版',side_effects:'none',
      semantic:false,acceptance:[goal+'，其余字符保持不变'],implementation:{kind:'skill',skill_id:skill,
        repo:source.repo,ref:'skills/pure/SKILL.md',path:'skills/pure/SKILL.md',revision:'contract',version:'1.0.0'}};
    const {fingerprint} = draft(spec);
    const suite = {actor:'业务验收者',goal,ref:'标准/'+key,fingerprint,cases:[]}, runs = {};
    for (const verdict of ['PASS','FAIL','UNKNOWN']) {
      const id = verdict === 'PASS' ? 'trial' : verdict;
      const identity = {id,fingerprint};
      const order = {...identity,actor:suite.actor,ref:key+'/需求/'+id,input:value,expected:{text:target}};
      suite.cases.push({order,verdict});
      const output = {text:transform(value.text)};
      const delivery = {...identity,actor:'执行者',ref:key+'/交件/'+id,destination:'结果集',
        output:verdict === 'FAIL' ? {text:'错误'} : output};
      const readback = {...identity,actor:'观察者',ref:key+'/观察/'+id,source:'结果快照',output};
      runs[id] = verdict === 'UNKNOWN' ? {delivery} : {delivery,readback};
      if (verdict === 'PASS') steps[key] = {order,delivery,readback};
    }
    value = steps[key].delivery.output;
    packages[key] = {spec,suite,runs};
  }
  const {definition} = compose(state,plan,packages);
  const identity = {id:'trial',fingerprint:digest(definition),source:'最终快照'};
  const trial = {order:{...identity,ref:'整链需求',actor:'业务验收者',input,expected},steps,
    readback:{...identity,ref:'整链读回',actor:'观察者',output:value}};
  return {state,plan,packages,trial,originals:sampleOriginals(trial),...packages.trim,packet:steps.trim};
}

export function sampleOriginals({order,steps,readback}) {
  const runs = Object.values(steps);
  return structuredClone({order:[order,...runs.map(r => r.order)],delivery:runs.map(r => r.delivery),
    readback:[readback,...runs.map(r => r.readback)],review:runs.flatMap(r => r.review ? [r.review] : [])});
}
const entry = process.argv[1] && pathToFileURL(process.argv[1]).href;
if (import.meta.main ?? (entry && (import.meta.url === entry || import.meta.url === import.meta.resolve(entry)))) {
  for (const [name,data] of Object.entries(example())) {
    writeFileSync(process.argv[2] + '/' + name + '.json',JSON.stringify(data,null,2),{flag:'wx'});
  }
}
