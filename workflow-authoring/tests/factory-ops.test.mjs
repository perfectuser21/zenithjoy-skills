import {createHash} from 'node:crypto';
import {digest} from '../../activity-authoring/scripts/definition.mjs';
import {comparison,execution,fixedSegment} from './metering.mjs';
import {release} from './release.mjs';
import {sample,anchor,trusted} from './assessment.mjs';
import {test} from 'node:test';
import assert from 'node:assert/strict';
import {spawnSync} from 'node:child_process';
import {mkdtempSync,writeFileSync,rmSync} from 'node:fs';
import {tmpdir} from 'node:os';
import {join} from 'node:path';
import {fileURLToPath} from 'node:url';

const entry = fileURLToPath(new URL('../scripts/factory.mjs', import.meta.url));

function run(scene, data, status, direction, target='demo', source, goal, exportOriginal=trusted,proof,state) {
  const dir = mkdtempSync(join(tmpdir(), 'factory-ops-'));
  try {
    const path = join(dir, 'request.json');
    writeFileSync(path, JSON.stringify({scene,target,direction,data,goal}));
    const args = [entry,'run',path], env = {};
    if (state) {
      if (state.id) args.splice(1,2,'resume',state.id,'--state-dir',state.dir,path);
      else args.push('--state-dir',state.dir);
    }
    if (source) {
      const original = join(dir,'original');
      const bytes = JSON.stringify(exportOriginal(source));
      writeFileSync(original,bytes);
      if (source.plan) env.CECELIA_REQUIREMENTS_SHA256 = anchor(source);
      env.CECELIA_VERIFIER_SHA256 = createHash('sha256').update(bytes).digest('hex');
      args.push('--original',original);
    }
    if (proof) {
      const file=join(dir,'proof');
      const raw=JSON.stringify(proof);
      writeFileSync(file,raw);
      env.CECELIA_DELIVERY_SHA256=createHash('sha256').update(raw).digest('hex');
      args.push('--delivery',file);
    }
    const child = spawnSync(process.execPath, args, {encoding:'utf8',env});
    assert.equal(child.stderr, '');
    const result = JSON.parse(child.stdout);
    assert.equal(result.status, status, child.stdout);
    assert.equal(child.status, ['report','advisory','pending_verification','ready_for_revision','evaluated','verified','delivery_verified'].includes(status) ? 0 : 1);
    assert.equal(result.applied, false);
    assert.equal(result.formal_release, false);
    assert.doesNotMatch(child.stdout, /隐私|approved/);
    return result;
  } finally {
    rmSync(dir, {recursive:true,force:true});
  }
}

test('交付两种方向都须匹配实际对象、目标端和版本，仍待 004 独立验收', () => {
  const observed = {target:'demo',endpoint:'dev',version:'v2',ref:'snapshot'};
  const plan = {from:'v1',to:'v2',endpoint:'dev',approved:true,applied:true};
  for (const scene of ['17','18','19','20']) {
    const result = run(scene, {...plan,observed}, 'needs_evidence', 'publish');
    assert.ok(result.missing.includes('assessment'));
    assert.equal(result.evidence.verification, 'workflow-verification');
  }
  const old = {...plan,from:'v2',to:'v1'};
  run('19', {...old,observed:{...observed,version:'v1'}}, 'pending_verification', 'rollback');
  run('19', old, 'needs_evidence', 'rollback');
  run('17', {...plan,observed:{...observed,ref:null}}, 'needs_evidence', 'publish');
  for (const key of ['target','endpoint','version']) {
    const result = run('18', {...plan,observed:{...observed,[key]:'wrong'}}, 'mismatch', 'publish');
    assert.deepEqual(result.evidence.differences, [key]);
  }
  run('20', plan, 'invalid');
  run('20', {...plan,to:'v1'}, 'invalid', 'rollback');
});

function publication() {
  const assessment = release();
  const {target} = assessment.plan;
  const endpoint = 'isolated/runner', to = assessment.pin.version;
  const observed = {target,endpoint,version:to,ref:'snapshot'};
  const data = {from:'0.9.0',to,endpoint,observed,assessment};
  return {target,data,assessment};
}

test('发布只接受同对象、同种类、同版、同端的 002 整单复核，仍须 004', () => {
  const {target,data,assessment} = publication();
  const {observed} = data;
  const result = run('20',data,'pending_verification','publish',target,assessment);
  assert.equal(result.evidence.verification,'workflow-verification');
  assert.deepEqual(result.missing,[]);
  run('20',data,'needs_evidence','publish',target);
  run('20',data,'needs_evidence','publish',target,{...assessment,packets:[]});
  run('19',data,'mismatch','publish',target,assessment);
  run('20',{...data,observed:{...observed,target:'other'}},'mismatch','publish','other',assessment);
  run('20',{...data,to:'2',observed:{...observed,version:'2'}},'mismatch','publish',target,assessment);
  run('20',{...data,endpoint:'other',observed:{...observed,endpoint:'other'}},'mismatch','publish',target,assessment);
  const behavior = sample('Script',assessment.pin,Date.now()-30000,{target});
  const incomplete = release();
  delete incomplete.packets[1].readback.output.installation;
  for (const input of [behavior,incomplete,{status:'evaluated',approved:true}])
    run('20',{...data,assessment:input},'needs_evidence','publish',target,input);
});

test('退役、重复和闲置仅建议，未知依赖不当空清单', () => {
  for (const scene of ['21','22','23','24']) {
    const report = run(scene,{ref:'catalog',dependents:['a','b']},'advisory');
    assert.equal(report.evidence.affected, 2);
  }
  assert.equal(run('21',{ref:'catalog'},'needs_evidence').evidence.affected,null);
  assert.equal(run('22',{ref:'catalog',dependents:[]},'advisory').evidence.affected,0);
  const capabilities = [{id:'A',contract:'x'},{id:'B',contract:'y'},{id:'C',contract:'x'}];
  assert.deepEqual(run('28',{ref:'catalog',capabilities},'advisory').evidence.duplicates,[['A','C']]);
  run('28',{ref:'catalog',capabilities:[{id:'A'}]},'needs_evidence');
  const old = {id:'A',last_used:'2024-02-28',dependents:[]};
  const data = {ref:'log',as_of:'2024-03-01',idle_days:2,
    items:[old,{...old,id:'B',dependents:['a']},{...old,id:'C',last_used:'2024-02-29'}]};
  assert.deepEqual(run('31',data,'advisory').evidence.items.map(x=>x.candidate),[true,false,false]);
  for (const key of ['last_used','dependents']) {
    const result = run('31',{...data,items:[{...old,[key]:null}]},'needs_evidence');
    assert.equal(result.evidence.items[0].candidate,null);
  }
  run('31',{...data,as_of:'2024-02-31'},'invalid');
  run('31',{...data,as_of:'2023-12-31'},'invalid');
});

const success = {id:'隐私1',outcome:'success',code:'隐私A',input_tokens:3,output_tokens:7,
  cost:1.25,script:'隐私脚本',reused:true,log:'隐私'};
const failure = {...success,id:'隐私2',outcome:'failure',code:'隐私B',cost:0.25,reused:false};
const runs = [success,failure,{...failure,id:'隐私3'}];

test('巡检和案例按结果筛选、分组，不回显敏感原件', () => {
  assert.equal(run('25',{runs},'report').evidence.success_rate,1/3);
  assert.deepEqual(run('26',{runs},'report').evidence.groups,[[1,2]]);
  assert.deepEqual(run('27',{runs},'report').evidence.groups,[[0]]);
  for (const scene of ['25','26','27']) {
    run(scene,{runs:[]},'needs_evidence');
    run(scene,{runs:[success,{id:'隐私'}]},'needs_evidence');
  }
  run('26',{runs:[{...failure,code:null}]},'needs_evidence');
  run('25',{runs:[success,success]},'invalid');
  run('25',{runs:[{...success,outcome:'隐私'}]},'invalid');
});

test('26 保留原频次，只按同对象同版本同分类的独立来源给出复核下标', () => {
  const sample = {...failure,target:'隐私资格',base:'隐私版本',source_id:'隐私来源'};
  const rows = [success,sample,
    {...sample,id:'2',base:'隐私旧版',source_id:'2'},
    {...sample,id:'3',target:'隐私采集',source_id:'3'},
    {...sample,id:'4',log:'另一次观察'},
    {...sample,id:'5',source_id:'5'},
    {...sample,id:'6',code:'隐私断线',source_id:'6'}];
  const report = run('26',{runs:rows},'report');
  assert.deepEqual(report.evidence.groups,[[1,2,3,4,5],[6]]);
  assert.deepEqual(report.evidence.incident_groups,[[1,5],[2],[3],[6]]);
  assert.match(report.next,/003/);
  assert.ok(!('incident_groups' in run('26',{runs},'report').evidence));
  assert.ok(!('incident_groups' in run('27',{runs:rows},'report').evidence));
});

test('26 拒绝同一事件的矛盾归属，缺证不提供部分复核组', () => {
  const row = {...failure,target:'隐私对象',base:'隐私基线',source_id:'隐私来源'};
  for (const key of ['target','base','source_id','code']) {
    const partial = {...row,id:'另一次',source_id:'另一个来源',[key]:null};
    const result = run('26',{runs:[row,partial]},'needs_evidence');
    assert.ok(result.missing.includes('runs[1].'+key));
    assert.ok(!('incident_groups' in result.evidence));
    if (key!=='source_id') run('26',{runs:[row,{...row,id:'另一次',[key]:'不同'}]},'invalid');
  }
  run('26',{runs:[row,{...failure,id:'旧格式'}]},'needs_evidence');
  run('26',{runs:[{...row,source_id:[]}]},'invalid');
});

test('失败费用计入每次成功成本，费用和用量独立处理缺证', () => {
  const currency = 'CNY';
  const report = run('29',{runs,currency},'report').evidence;
  assert.equal(report.cost,1.75);
  assert.equal(report.failure_cost,0.5);
  assert.equal(report.cost_per_success,1.75);
  assert.equal(report.total_tokens,30);
  assert.equal(run('29',{runs:[failure],currency},'report').evidence.cost_per_success,null);
  const partial = run('29',{runs:[success,{...failure,cost:null}],currency},'needs_evidence');
  assert.equal(partial.evidence.cost,null);
  assert.equal(partial.evidence.total_tokens,20);
  assert.equal(partial.evidence.cost_per_success,null);
  assert.equal(run('29',{runs},'needs_evidence').evidence.cost,null);
  assert.equal(run('29',{runs:[{...success,input_tokens:null}],currency},'needs_evidence').evidence.total_tokens,null);
  run('29',{runs:[success,{...failure,currency:'USD'}],currency},'invalid');
  run('29',{runs:[{...failure,cost:-1}],currency},'invalid');
});

test('按调用次数计算复用率，缺复用标识不能推出比率', () => {
  const report = run('30',{runs},'report').evidence;
  assert.equal(report.calls,3);
  assert.equal(report.reuse_rate,1/3);
  assert.deepEqual(report.groups,[[0,1,2]]);
  const unknown = run('30',{runs:[{...success,reused:null}]},'needs_evidence');
  assert.equal(unknown.evidence.reuse_rate,null);
  run('30',{runs:[{...success,reused:'false'}]},'invalid');
});

test('四类发布对象共用 002，单据完整才交 004，收尾拒绝时不交付',()=>{
  for (const [index,kind] of ['Workflow','Activity','Skill','Script'].entries()) {
    const scene = String(index+17);
    const endpoint = 'isolated/runner';
    const assessment = release('104',Date.now()-30000,endpoint,kind);
    const {target} = assessment.plan;
    const to = assessment.pin.version;
    const observed = {target,endpoint,version:to,ref:'snapshot'};
    const data = {from:'0.9.0',to,endpoint,observed,assessment};
    run(scene,data,'pending_verification','publish',target,assessment);
    assessment.packets[1].readback.output.installation.closeout.readback.status='rejected';
    run(scene,data,'needs_evidence','publish',target,assessment);
  }
});

for (const [name,edit] of [
  ['裸文本拒绝',ops=>ops.resolve_short_link='未获授权'],
  ['裸引用',ops=>ops.resolve_short_link='broker/grant'],
  ['额外操作',ops=>ops.send_dm={granted:true,ref:'broker/send'}],
  ['明确拒绝',ops=>ops.resolve_short_link={granted:false,ref:'broker/grant'}],
  ['缺授权标记',ops=>ops.resolve_short_link={ref:'broker/grant'}],
  ['授权标记为字符串',ops=>ops.resolve_short_link={granted:'true',ref:'broker/grant'}],
  ['缺引用',ops=>ops.resolve_short_link={granted:true}],
  ['空引用',ops=>ops.resolve_short_link={granted:true,ref:' '}],
  ['操作错位',ops=>{ops.read=ops.resolve_short_link; delete ops.resolve_short_link;}]
]) test('发布拒绝不符合计划的操作依据：'+name,()=>{
  const {target,data,assessment} = publication();
  edit(assessment.packets[1].readback.output.installation.operations);
  run('20',data,'needs_evidence','publish',target,assessment);
});

test('多项授权逐项复核，顺序不限，提交件不能替换原件引用',()=>{
  const {target,data,assessment} = publication();
  assessment.plan.release['101'].operations.unshift('read');
  const ops = assessment.packets[1].readback.output.installation.operations;
  ops.read={granted:true,ref:'broker/read'};
  run('20',data,'pending_verification','publish',target,assessment);
  const original = structuredClone(assessment);
  ops.resolve_short_link.ref='broker/other';
  run('20',data,'needs_evidence','publish',target,original);
  ops.resolve_short_link.granted=false;
  run('20',data,'needs_evidence','publish',target,assessment);
});

test('发布复算 001 创建包，退修保留创建场景，不能剥去变更',()=>{
  const {target,data,assessment} = publication();
  assessment.change={pin:assessment.pin,ref:'创建',at:assessment.packets[0].order.at-1};
  run('04',assessment,'verified',undefined,target,assessment);
  const result=run('20',data,'pending_verification','publish',target,assessment);
  assert.equal(result.evidence.assessment_operation,'001');
  const {change,...stripped}=assessment;
  run('20',{...data,assessment:stripped},'needs_evidence','publish',target,assessment);
  assessment.packets[0].readback.output.results.normal=false;
  const failed=run('20',data,'needs_evidence','publish',target,assessment);
  assert.equal(failed.owner_action,'revise_and_retest');
  assert.deepEqual(failed.retry,{scene:'04',target});
});

test('故障单允许只读评估，不能改签创建单取得发布指令',()=>{
  const {target,data,assessment}=publication();
  assessment.plan.feedback={source:'incident',source_id:'故障单',ref:'故障原件',feedback:'录音提前结束',target,base:data.from};
  assert.equal(run('08',assessment,'evaluated',undefined,target,assessment).owner_action,'report');
  assessment.change={pin:assessment.pin,ref:'假作创建',at:assessment.packets[0].order.at-1};
  const result=run('04',assessment,'invalid',undefined,target,assessment);
  assert.equal(result.delivery,undefined);
});

function revisedRelease(state) {
  const endpoint='isolated/runner';
  const before=release('101',Date.now()-30000,endpoint,'Skill');
  const {plan,pin}=before;
  const {target,token_reduction_pct}=plan;
  const goal={token_reduction_pct};
  plan.feedback={source:'incident',source_id:'故障单',ref:'故障原件',feedback:'未达到目标',target,base:pin.version};
  before.inventory.costs[0].orders[1].charges[0].input=10;
  before.inventory.execution[0].usage[1].charges[0].input=10;
  const receipt=run('15',before,'ready_for_revision',undefined,target,before,goal,trusted,undefined,state);
  const at=receipt.at+1, to='1.1.0';
  const next={entry:pin.entry,version:to,revision:'b'.repeat(40)};
  const after=sample('Skill',next,at+1,plan);
  const installation=structuredClone(before.packets[1].readback.output.installation);
  const {order,readback}=after.packets[1];
  Object.assign(installation,{at:order.at,run_id:order.run_id,pin:next,ref:'新安装'});
  installation.operations.resolve_short_link.ref='新授权';
  const close=installation.closeout;
  Object.assign(close.receipt,{run_id:order.run_id,ref:'新收尾'});
  Object.assign(close.readback,{ref:'新读回',receipt_sha256:digest(close.receipt)});
  readback.output.installation=installation;
  const inventory=structuredClone(before.inventory);
  const row=inventory.runs[0];
  row.trigger=inventory.triggers[0].id='新版';
  row.ref=row.activity_receipt.run='新运行';
  row.activity_receipt.ref='新活动';
  row.readback='运行读回';
  const meter=comparison(row);
  Object.assign(meter,{kind:plan.kind,target,candidate_pin:next,baseline_pin:pin});
  const log=execution(meter);
  meter.opportunities.forEach((slot,i)=>slot.key=log.activities[i].key=inventory.costs[0].opportunities[i].key);
  fixedSegment(meter,log);
  after.inventory={...inventory,costs:[meter],execution:[log]};
  after.change={pin:next,at,ref:'修订'};
  after.baseline={...before,receipt};
  const ready=run('15',after,'verified',undefined,target,after,goal,trusted,undefined,state && {...state,id:plan.id});
  assert.deepEqual(ready.delivery,{scene:'19',direction:'publish',target,task_id:plan.id,
    pin:next,endpoints:[endpoint],action:'publish_and_verify'});
  const observed={target,endpoint,version:to,ref:'snapshot'};
  return {from:pin.version,to,endpoint,observed,assessment:after};
}

test('发布复算 003 修复包，保留基线、独立挑战、原场景和整单目标',()=>{
  const data=revisedRelease();
  const {assessment,observed:{target}}=data;
  const result=run('19',data,'pending_verification','publish',target,assessment);
  assert.equal(result.evidence.assessment_operation,'003');
  for (const field of ['challenge','previous_usage','requirements']) {
    run('19',data,'needs_evidence','publish',target,assessment,undefined,input=>{
      const original=trusted(input);
      delete original[field];
      return original;
    });
  }
  for (const edit of [
    input=>input.baseline.receipt.retry.scene='11',
    input=>input.baseline.receipt.retry.goal.token_reduction_pct=90,
    input=>input.plan.feedback.base='wrong'
  ]) {
    const altered=structuredClone(assessment);
    edit(altered);
    const invalid=run('19',{...data,assessment:altered},'invalid','publish',target,altered);
    assert.equal(invalid.owner_action,'repair_evidence_and_recheck');
  }
  const {baseline,change,...stripped}=assessment;
  for (const input of [stripped,{...stripped,change},{...stripped,baseline}])
    run('19',{...data,assessment:input},'needs_evidence','publish',target,input);
  assessment.packets[0].readback.output.results.normal=false;
  const failed=run('19',data,'needs_evidence','publish',target,assessment);
  assert.equal(failed.owner_action,'revise_and_retest');
  assert.deepEqual(failed.retry,baseline.receipt.retry);
});

test('003 原单恢复直接取复评原件交 004，不能替换候选或复用旧材料',t=>{
  const dir=mkdtempSync(join(tmpdir(),'resume-delivery-'));
  t.after(()=>rmSync(dir,{recursive:true,force:true}));
  const {assessment,...observed}=revisedRelease({dir});
  const {id,target,max_age_ms}=assessment.plan;
  const state={dir,id};
  const expected={target,endpoint:observed.endpoint,from:observed.from,pin:assessment.pin,direction:'publish'};
  const at=Date.now();
  const row=actor=>({actor,id,run_id:'恢复发布',phase:'publish/end',object_id:target,
    at,ref:actor,source:actor,side_effects:['安装']});
  const proof={
    order:{...row('授权'),expected,max_age_ms,semantic:false,via:'snapshot'},
    delivery:{...row('同步'),output:expected},
    readback:{...row('snapshot'),output:expected}
  };
  const verify=(status,data,packet,original=trusted)=>run('19',data,status,'publish',
    target,assessment,undefined,original,packet,state);
  assert.equal(verify('pending_verification',observed).owner_action,'verify_delivery');
  verify('invalid',{...observed,assessment},proof);
  verify('invalid',observed,proof,data=>{
    const source=trusted(data);
    source.challenge.readback.at=source.challenge_original.at=at;
    return source;
  });
  assert.equal(verify('delivery_verified',observed,proof).owner_action,'record_and_close');
});

test('003 复评到 19 发布再到 004 最终读回，只有相同版本可结单',()=>{
  const data=revisedRelease();
  const {assessment,from,endpoint}=data;
  const {pin,plan}=assessment;
  const {target,id,max_age_ms}=plan;
  const expected={target,endpoint,from,pin,direction:'publish'};
  const at=Date.now();
  const record=actor=>({actor,id,run_id:'交付批次',phase:'publish/end',object_id:target,
    at,ref:actor,source:actor,side_effects:['安装']});
  const proof={
    order:{...record('原单'),expected,max_age_ms,semantic:false,via:'snapshot'},
    delivery:{...record('安装方'),output:expected},
    readback:{...record('snapshot'),output:structuredClone(expected)}
  };
  const accept=status=>run('19',data,status,'publish',target,assessment,undefined,trusted,proof);
  const final=accept('delivery_verified');
  assert.equal(final.verification.verdict,'PASS');
  assert.equal(final.owner_action,'record_and_close');
  const {challenge,replay:{before,after}}=trusted(assessment);
  const {receipt}=assessment.baseline;
  for (const ref of [challenge.delivery.ref,receipt.refs[0],assessment.change.ref,before.delivery.ref,after.readback.ref]) {
    const replay=structuredClone(proof);
    replay.delivery.ref=ref;
    run('19',data,'invalid','publish',target,assessment,undefined,trusted,replay);
  }
  for (const run_id of [challenge.order.run_id,receipt.runs[0],before.order.run_id,after.order.run_id]) {
    const replay=structuredClone(proof);
    for (const record of Object.values(replay)) record.run_id=run_id;
    run('19',data,'invalid','publish',target,assessment,undefined,trusted,replay);
  }
  for (const key of ['challenge','after']) {
    const delayed=input=>{
      const source=trusted(input);
      const evidence=key==='challenge' ? source : source.replay;
      evidence[key].readback.at=evidence[key+'_original'].at=at+1;
      return source;
    };
    run('19',data,'pending_verification','publish',target,assessment,undefined,delayed);
    run('19',data,'invalid','publish',target,assessment,undefined,delayed,proof);
  }
  proof.readback.output.pin.revision='0'.repeat(40);
  assert.equal(accept('mismatch').owner_action,'inspect_delivery');
});
