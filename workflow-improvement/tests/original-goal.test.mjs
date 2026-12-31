import {test} from 'node:test';
import assert from 'node:assert/strict';
import {spawnSync} from 'node:child_process';
import {readFileSync,mkdtempSync,rmSync,writeFileSync} from 'node:fs';
import {tmpdir} from 'node:os';
import {join} from 'node:path';

const target = '订单核对', base = '订单核对@1.0.0', owner = '流程维护人';
const event = {source:'incident',source_id:'订单系统/事件/31',ref:'反馈一',feedback:'同名订单误合并',target,base};
const finding = [{...event,category:'错单',severity:'normal'}];
const repeat = {...finding[0],ref:'复发二',source_id:'事件二',feedback:'第二批同名订单仍误合并'};
const goal = {task_id:'662a3820-72d9-4141-ac6c-dce67dfc7864',scene:'13',owner,target,base};

function resume(original_goal,archive,extra={}) {
  const input = {supervisor:'主管一',owner,target,base,findings:finding,original_goal,...extra};
  return run('handoff',input,{finding,original_goal:archive});
}

function run(action,input,originals) {
  const dir = mkdtempSync(join(tmpdir(),'original-goal-'));
  try {
    const files = [input,originals].map((value,i) => {
      const path = join(dir,String(i));
      writeFileSync(path,JSON.stringify(value));
      return path;
    });
    const result = spawnSync(process.execPath,['scripts/local.mjs',action,...files],
      {cwd:new URL('../',import.meta.url),encoding:'utf8'});
    const report = JSON.parse(result.stdout);
    assert.equal(result.status,report.status === 'invalid' ? 1 : 0);
    return report;
  } finally {
    rmSync(dir,{recursive:true});
  }
}

test('普通首例凭同单原目标续修，保留场景和反馈，不新派或授权', () => {
  for (const scene of ['01','02','03','04','09','10','11','12','13','14','15','16']) {
    const original_goal = {...goal,scene};
    assert.deepEqual(resume(original_goal,original_goal),{
      supervisor:'主管一',owner,target,base,category:'错单',original_goal,feedback:finding[0],
      sources:[{ref:event.ref,source_id:event.source_id}],originals_checked:true,
      status:'resume_original_plan',owner_action:'revise_and_retest',applied:false,formal_release:false
    });
  }
});

for (const count of [2,3]) test('同类普通故障累计 '+count+' 条，按独立原件顺序沿首例原单续修', () => {
  const records=[finding[0],repeat,
    {...finding[0],ref:'复发三',source_id:'事件三',feedback:'第三批同名订单仍误合并'}
  ].slice(0,count);
  const other=[{target:'其他对象'},{base:'其他版本'},{category:'其他类型'}].map((patch,i)=>
    ({...finding[0],ref:'其他归档'+i,source_id:'另一事件'+i,...patch}));
  const input={supervisor:'主管一',owner,target,base,findings:[...records].reverse(),original_goal:goal};
  const report=run('handoff',input,{finding:[...other,...records],original_goal:goal});
  assert.equal(report.status,'resume_original_plan');
  assert.deepEqual(report.original_goal,goal);
  assert.deepEqual(report.feedback,finding[0]);
  assert.deepEqual(report.sources,records.map(({ref,source_id})=>({ref,source_id})));
  assert.equal(report.owner_action,'revise_and_retest');
  assert.equal(report.request,undefined);
  assert.equal(report.applied,false);
  assert.equal(report.formal_release,false);
});

const batch = ['A','B','C','D','E'].map(id=>({...finding[0],ref:'归档'+id,source_id:'事件'+id}));
for (const [label,findings,archive] of [
  ['漏报首例',batch.slice(1),batch],
  ['漏报末次复发',batch.slice(0,-1),batch],
  ['只报首例掩盖严重复发',finding,[...finding,{...repeat,severity:'serious',impact:'错单已生效'}]]
]) test('同对象同版同类归档拒绝'+label, () => {
  const input={supervisor:'主管一',owner,target,base,findings,original_goal:goal};
  assert.equal(run('handoff',input,{finding:archive,original_goal:goal}).status,'invalid');
});

for (const omitted of [repeat,{...repeat,severity:'serious',impact:'错单已生效'}]) {
  test('无原单时不能漏报同批复发并按普通首例留痕（'+omitted.severity+'）', () => {
    const input={supervisor:'主管一',owner,target,base,findings:finding};
    const report=run('handoff',input,{finding:[...finding,omitted]});
    assert.equal(report.status,'invalid');
    assert.equal(report.owner_action,undefined);
  });
}

test('无原单完整交接保留请求顺序，不能漏掉同批首例', () => {
  const input={supervisor:'主管一',owner,target,base,findings:[repeat,...finding],
    route:'001',scope:'补订单号核验',retest:'复验同名订单'};
  const other=[{target:'其他对象'},{base:'其他版本'},{category:'其他类别'}].map((patch,i)=>
    ({...repeat,ref:'无关'+i,source_id:'其他来源'+i,...patch}));
  const archive={finding:[...other,...finding,repeat]};
  const report=run('handoff',input,archive);
  assert.equal(report.status,'pending_development');
  assert.deepEqual(report.sources.map(s=>s.ref),[repeat.ref,event.ref]);
  assert.equal(run('handoff',input,{finding:[...batch,...archive.finding]}).status,'invalid');
});

test('盲评缺少同批同类原件时不出盲包，其他版本不影响本批', () => {
  const input=JSON.parse(readFileSync(new URL('../examples/request.json',import.meta.url)));
  for (const f of input.findings) Object.assign(f,{target,base});
  const archive={finding:[...input.findings,{...repeat,base:'其他版本'}],run:input.cases.flatMap(c=>c.runs)};
  assert.ok(run('blind',input,archive).packet);
  archive.finding.at(-1).base=base;
  const report=run('blind',input,archive);
  assert.equal(report.status,'invalid');
  assert.equal(report.packet,undefined);
});

test('续修逐项拒绝用户纠正、严重事件、错版、重复、缺证及另派', () => {
  const submit = (findings,archive=findings,extra={}) => run('handoff',
    {supervisor:'主管一',owner,target,base,findings,original_goal:goal,...extra},
    {finding:archive,original_goal:goal});
  for (const mismatch of [
    {source:'user'},{severity:'serious',impact:'错单已生效'},{base:'其他版本'},
    {target:'其他对象'},{category:'其他类型'},{ref:event.ref},{source_id:event.source_id}
  ]) {
    const records = [finding[0],{...repeat,...mismatch}];
    assert.equal(submit(records).status,'invalid',JSON.stringify(mismatch));
  }
  const records = [finding[0],repeat];
  assert.equal(submit(records,finding).status,'invalid');
  assert.equal(submit(records,[finding[0],{...repeat,feedback:'已修复'}]).status,'invalid');
  for (const extra of [{route:'001'},{decision:{actor:'其他人'}}])
    assert.equal(submit(records,records,extra).status,'invalid');
});

test('原目标缺证、换单或换场景不能回落至普通留痕', () => {
  for (const changed of [undefined,null,{...goal,scene:'14'},{...goal,task_id:'c8ac6c4f-0b07-4e65-9d7e-c9ff2c64e806'}]) {
    assert.equal(resume(changed,goal).status,'invalid');
    assert.equal(resume(goal,changed).status,'invalid');
  }
});

test('拒绝错误归属、额外字段、非研发场景或新派发', () => {
  for (const patch of [{scene:'05'},{scene:'25'},{scene:'32'},{scene:'99'},{scene:13},{task_id:'伪造'},
    {owner:'他人'},{target:'他单'},{base:'错版'},{approved:true},{base:undefined}]) {
    const invalid = {...goal,...patch};
    assert.equal(resume(invalid,invalid).status,'invalid');
  }
  assert.equal(resume(goal,goal,{route:'001'}).status,'invalid');
});

test('盲评逐条核对反馈归属，即使原件与请求一致也拒绝跨对象、跨版和单边缺失', () => {
  const input = JSON.parse(readFileSync(new URL('../examples/request.json',import.meta.url)));
  const originals = {finding:input.findings,run:input.cases.flatMap(c => c.runs)};
  for (const f of input.findings) Object.assign(f,{target:input.target,base:input.base});
  assert.ok(run('blind',input,originals).packet);
  const mixed = structuredClone(input);
  delete mixed.findings[0].target;
  delete mixed.findings[0].base;
  assert.equal(run('blind',mixed,{...originals,finding:mixed.findings}).status,'invalid');
  for (const f of input.findings) {
    for (const key of ['target','base']) {
      for (const value of ['其他来源',undefined]) {
        f[key] = value;
        const result = run('blind',input,originals);
        assert.equal(result.status,'invalid');
        assert.equal(result.packet,undefined);
      }
      f[key] = input[key];
    }
  }
});
