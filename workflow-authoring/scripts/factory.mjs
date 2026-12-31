import {isDeepStrictEqual as equal} from 'node:util';
import {createHash} from 'node:crypto';
import {runActivity} from '../../workflow-verification/scripts/local.mjs';
import {spawnSync} from 'node:child_process';
import {existsSync,realpathSync,mkdtempSync,readFileSync,rmSync,writeFileSync} from 'node:fs';
import {tmpdir} from 'node:os';
import {join} from 'node:path';
import {fileURLToPath} from 'node:url';
import {digest,object,text,requireValue as check} from '../../activity-authoring/scripts/definition.mjs';
import {originalPath} from '../../workflow-verification/scripts/originals.mjs';
import {bound,checkpoints} from '../../workflow-verification/scripts/trace.mjs';
import {audit} from './audit.mjs';
import {begin,recover,resume} from './resume.mjs';

const kinds = ['Workflow','Activity','Skill','Script'];
const names = ['工作流','活动','技能','脚本'];
const evaluation = ['冻结对象与范围','独立评估','核验评分与整单'];
const iteration = [...evaluation,'隔离修订','独立复评','对照基线'];
const flows = {
  create:[['检查已有能力','冻结需求','隔离创建',...evaluation],'按原单授权继续','原主补证或退修复评'],
  evaluate:[evaluation,'只读评估报告','报告缺证或差异'],
  improve:[iteration,'按原单授权继续','原主补证或退修复评'],
  deliver:[['核对交付方向','核对版本与授权','核对交付证据'],'交单次核验 004','补证或核查差异'],
  govern:[['盘点依赖','核对影响范围','提出治理建议'],'待负责人决定','补证或核查差异'],
  monitor:[['核对观察范围','汇总原件','报告观察结果'],'只读监控报告','补证或核查差异']
};

function route(id,name,flow,kind,first) {
  const [steps,endpoint,failure] = flows[flow];
  return {scene:String(id).padStart(2,'0'),name,flow,kind,steps:first?[first,...steps]:steps,
    endpoint,failure,version:'1.0.0'};
}

function group(start,verb,flow,first) {
  return kinds.map((kind,i)=>route(start+i,verb+names[i],flow,kind,first));
}

const routes = [
  ...group(1,'创建','create'),
  ...group(5,'评估','evaluate'),
  ...group(9,'优化','improve'),
  ...group(13,'故障修复 · ','improve','核对故障来源'),
  ...group(17,'发布或回滚','deliver'),
  ...group(21,'退役','govern','核对退役对象'),
  route(25,'定期质量巡检','monitor',null,'核对巡检周期'),
  route(26,'失败案例','monitor',null,'核对失败案例'),
  route(27,'成功案例','monitor',null,'核对成功案例'),
  route(28,'重复能力','govern',null,'核对能力重叠'),
  route(29,'成本分析','monitor',null,'核对成本口径'),
  route(30,'脚本复用','monitor',null,'核对脚本调用'),
  route(31,'闲置清理','govern',null,'核对闲置记录'),
  route(32,'用户纠正反馈','improve',null,'核对用户纠正来源'),
  route(33,'跨版本回归','evaluate',null,'冻结旧版与新版'),
  route(34,'共享变更影响','evaluate',null,'核对使用方范围')
];

function readRequest(path,hash) {
  const raw = readFileSync(path,'utf8');
  if (hash!==undefined) check(createHash('sha256').update(raw).digest('hex')===hash,'交付原件摘要不符');
  const request = JSON.parse(raw);
  // JSON.parse 会覆盖重名字段。对已通过语法检查的 JSON 按对象检查解码后的键。
  const stack = [];
  for (const [token] of raw.matchAll(/"(?:[^"\\]|\\.)*"\s*:?|[{}]/g)) {
    if (token==='{') stack.push(new Set());
    else if (token==='}') stack.pop();
    else if (token.endsWith(':')) {
      const key = JSON.parse(token.slice(0,-1));
      check(!stack.at(-1).has(key),'请求字段重名');
      stack.at(-1).add(key);
    }
  }
  return request;
}

export function makePlan(request,run) {
  check(object(request) && text(request.target),'缺目标或请求格式不符');
  const row = routes.find(r=>r.scene===request.scene);
  check(row,'须唯一指定两位场景号 01–34');
  const plan = {...row,target:request.target};
  const fields = ['scene','target'];
  if (request.goal!==undefined) {
    const {goal} = request;
    const pct = goal?.token_reduction_pct;
    check(row.flow==='improve' && object(goal) && Object.keys(goal).length===1 &&
      Number.isInteger(pct) && pct>=1 && pct<=99,'仅优化流程可指定 1–99 的整单 Token 降幅整数');
    fields.push('goal');
    plan.goal = goal;
  }
  if (row.flow==='deliver') {
    check(['publish','rollback'].includes(request.direction),'须选择发布或回滚方向');
    fields.push('direction');
    plan.direction = request.direction;
  }
  if (run) {
    check(object(request.data),'执行须提供数据包');
    fields.push('data');
  }
  check(Object.keys(request).every(k=>fields.includes(k)),'请求含多余或不适用字段');
  return plan;
}

function runCycle({scene,flow,target,kind,goal},data,original) {
  const p = data.plan;
  check(p?.target===target && kinds.includes(p.kind) && (!kind || p.kind===kind),'对象或种类不符');
  if (flow==='improve' && (goal || p.token_reduction_pct!==undefined)) {
    check(goal && ['cost','release'].includes(p.purpose) && p.token_reduction_pct===goal.token_reduction_pct,
      '整单降本须保留原单目标，成本评估计划与目标须一致');
  }
  if (flow==='improve' && p.feedback!==undefined)
    check(scene==='32' || (scene>='13' && scene<='16'),'反馈修订须沿用故障或用户纠正场景');
  if (scene==='32') check(object(p.handoff),'用户纠正须有原交接和修订盲评');
  if (scene==='32' || (scene>='13' && scene<='16')) {
    const f = p.feedback;
    check(f?.source===(scene==='32'?'user':'incident') && [f.ref,f.source_id,f.feedback].every(text) &&
      f.target===target && text(f.base) && f.base===(data.baseline?.pin ?? data.pin).version &&
      (!p.handoff || p.handoff.sources.some(s=>s.ref===f.ref && s.source_id===f.source_id)),
      '缺对应反馈原件或来源不符');
  }
  if (scene==='34') check(Array.isArray(p.workflows) && p.workflows.length,'缺使用方范围');
  const regression = scene==='33';
  const retry = {scene,target,...(goal && {goal})};
  const prior = data.baseline?.receipt?.retry;
  if (prior!==undefined && !regression) check(equal(prior,retry),'退修须沿用原场景、目标和指标');
  if (regression) check(object(data.baseline) && object(data.change),'跨版本回归须有旧版和新版');
  const op = regression ? '003' : {create:'001',evaluate:'002',improve:'003'}[flow];
  const dir = mkdtempSync(join(tmpdir(),'factory-'));
  try {
    const file = join(dir,'assessment');
    writeFileSync(file,JSON.stringify(data),{mode:0o600});
    const script = fileURLToPath(new URL('./cycle.mjs',import.meta.url));
    const child = spawnSync(process.execPath,[script,op,file,'--original',original],
      {encoding:'utf8',maxBuffer:16*1024*1024,env:{CECELIA_VERIFIER_SHA256:process.env.CECELIA_VERIFIER_SHA256,
        CECELIA_REQUIREMENTS_SHA256:process.env.CECELIA_REQUIREMENTS_SHA256}});
    check([0,1].includes(child.status) && child.stdout,'评估入口未返回回执');
    const receipt = JSON.parse(child.stdout);
    if (regression) {
      receipt.owner_action = 'report';
      if (receipt.status==='verified') receipt.status = 'evaluated';
    }
    if (receipt.owner_action==='revise_and_retest') receipt.retry = retry;
    if (receipt.status==='verified') {
      receipt.verified_scope = p.purpose;
      if (goal) receipt.goal = goal;
      if (p.purpose==='release') {
        const endpoints=[...new Set(p.workflows.map(id=>p.release[id].endpoint))];
        receipt.delivery={scene:String(17+kinds.indexOf(p.kind)),target,direction:'publish',
          task_id:p.id,pin:data.pin,endpoints,action:endpoints.length===1?'publish_and_verify':'check_target_scope'};
      }
    }
    process.exitCode = child.status;
    return receipt;
  } finally {
    rmSync(dir,{recursive:true,force:true});
  }
}

// 发布动作仍由原主通过已有发布渠道执行。此处只核对独立取回的实际交付。
async function verifyDelivery(request,result,path,receipt,original) {
  if (result.status!=='pending_verification') {
    result.owner_action ??= result.status==='mismatch' ? 'inspect_delivery' : 'repair_evidence_and_recheck';
    return result;
  }
  if (!path) return {...result,owner_action:'verify_delivery'};
  const hash=process.env.CECELIA_DELIVERY_SHA256;
  check(text(hash),'缺交付核验者提供的原件摘要');
  const packet=readRequest(path,hash);
  const {order,delivery,readback}=packet;
  const {target,direction,data:{assessment,endpoint,from,observed}}=request;
  const {pin,plan,baseline,change}=assessment;
  const refs=new Set([...receipt.refs,...(baseline?.receipt.refs ?? [])]);
  const runs=new Set([...receipt.runs,...(baseline?.receipt.runs ?? [])]);
  // 沿用成本审计收集的引用范围，包括计费流水和脚本调用回执。
  const ledger=new Set();
  for (const {inventory} of [baseline,assessment].filter(Boolean)) {
    check(!audit(inventory,false,inventory.costs,[],inventory.execution,[],ledger,[]).length,'发布审计原件不符');
    for (const {orders} of inventory.costs) for (const {task_id} of orders) runs.add(task_id);
  }
  if (change) refs.add(change.ref);
  // 回执的 at 是复算时间。发布须晚于现场读回，包括独立原件中的挑战和候选回放。
  const evaluations=[...assessment.packets];
  if (baseline) {
    const {challenge,replay}=readRequest(original,process.env.CECELIA_VERIFIER_SHA256);
    evaluations.push(challenge);
    if (replay) {
      evaluations.push(replay.after);
      runs.add(receipt.replay_before.run_id);
      for (const ref of receipt.replay_before.refs) refs.add(ref);
    }
  }
  const expected={target,endpoint,from,pin,direction};
  check(equal(Object.keys(packet).sort(),['delivery','order','readback']) && order?.semantic===false &&
    order.id===plan.id && order.object_id===target && order.phase==='publish/end' &&
    order.max_age_ms===plan.max_age_ms && equal(order.expected,expected) && readback?.ref===observed.ref &&
    evaluations.every(p=>p.readback.at<=order.at) && !runs.has(order.run_id) &&
    !refs.has(order.run_id) && !ledger.has(order.run_id) &&
    Object.values(packet).every(record=>!refs.has(record.ref) && !ledger.has(record.ref) && !runs.has(record.ref)) &&
    order.side_effects?.length>0 && readback.actor!==plan.owner,'交付原件与原单、候选、时序或独立来源不符');
  const verification=await runActivity({order:order.ref,delivery:delivery?.ref,readback:readback.ref,review:''},
    role=>packet[role]);
  const pass=verification.verdict==='PASS';
  if (!pass) process.exitCode=1;
  return {...result,verification,task_id:plan.id,delivery_sha256:hash,
    status:pass?'delivery_verified':verification.verdict==='FAIL'?'mismatch':'needs_evidence',
    owner_action:pass?'record_and_close':'inspect_delivery',
    next:pass?'将实际版本和核验原件记回原单，读回完成状态。':'核查差异或补独立原件，不重放发布。'};
}

async function main([command,...args]) {
  if (command==='freeze' && args.length===1) {
    const input = readRequest(args[0]);
    const {plan,entry,workflows,incident_expected} = input;
    const incident=plan?.feedback?.source==='incident';
    check(!incident || (object(incident_expected) && Object.keys(incident_expected).length),'缺原故障的冻结预期');
    check(Object.keys(input).length===(incident ? 4 : 3) && text(plan?.id) && text(plan.target) && text(entry)
      && Array.isArray(workflows) && equal(plan.workflows,workflows.map(w=>w.id)),'缺原单、入口或使用方');
    for (const {steps,binding} of workflows) {
      check(bound(binding) && Array.isArray(steps) && steps.every(s=>Object.keys(s).length===3),
        '004 绑定或步骤不符');
      checkpoints(steps);
    }
    const requirements = {plan_sha256:digest(plan),entry,workflows,...(incident && {incident_expected})};
    return {requirements,requirements_sha256:digest(requirements)};
  }
  if (command==='list' && !args.length) return routes;
  let publication;
  if (command==='resume' || (command==='run' && args[1]==='--state-dir')) {
    const [key,flag,dir,...rest] = args;
    check(flag==='--state-dir' && text(dir),'须指定 --state-dir 原单专属目录');
    const state = command==='resume' && recover(dir,key);
    if (state && !rest.length) return state;
    const verified = state && state.last.status==='verified';
    const files = state ? (verified && rest[3]==='--delivery' && rest.length===5 ? rest.slice(0,3) : [...rest]) : [key,...rest];
    check(files.length===3,'须提供请求和 --original 独立原件');
    const original = originalPath(files);
    check(original,'须提供 --original 独立原件');
    const request = readRequest(files[0]);
    const plan = makePlan(request,true);
    if (!verified) {
      check(plan.flow==='improve','恢复仅用于 003 修订');
      const assess = data=>runCycle(plan,data,original);
      return state ? resume(dir,state,request,original,assess) : begin(dir,request,original,assess);
    }
    const {last,baseline,history,requirements_sha256} = state;
    const {delivery} = last;
    const {data} = request;
    check(last.verified_scope==='release' && plan.direction==='publish' && delivery?.task_id===key &&
      plan.scene===delivery.scene && plan.target===delivery.target && equal(delivery.endpoints,[data.endpoint]) &&
      data.from===baseline.pin.version && data.to===last.pin.version && equal(delivery.pin,last.pin) &&
      equal(Object.keys(data).sort(),['endpoint','from','observed','to']),'已核验原单仅可按原发布范围补交读回');
    const {original_sha256} = history.at(-1);
    check(text(original_sha256) && original_sha256===process.env.CECELIA_VERIFIER_SHA256 &&
      text(requirements_sha256) && requirements_sha256===process.env.CECELIA_REQUIREMENTS_SHA256,
      '发布须沿用核验原件与冻结需求摘要');
    const source = readRequest(original,original_sha256);
    const assessment = source.verification ?? source.assessment;
    const {change,baseline:prior,...current} = assessment;
    check(digest(source.requirements)===requirements_sha256 && current.plan.id===key &&
      current.plan.purpose==='release' && equal(current.plan,last.plan) && equal(current.pin,last.pin) &&
      equal(prior,baseline) && last.before===baseline.receipt.evidence && digest(current)===last.evidence,
      '发布原件与原单、基线或已核验候选不符');
    if (source.verification && current.plan.handoff) {
      const {bundle,grades,readbacks,...revision} = change;
      assessment.change = revision;
    }
    data.assessment = assessment;
    publication = request;
    command = 'run';
    args = rest;
  }
  const proof=command==='run' && args.length===5 && args[3]==='--delivery' ? args.splice(3)[1] : undefined;
  const run = command==='run';
  check((command==='plan' && args.length===1) ||
    (run && (args.length===1 || (args.length===3 && args[1]==='--original'))),'用法 list | plan 请求 | run 请求 [--original 原件]');
  const request = publication ?? readRequest(args[0]);
  const plan = makePlan(request,run);
  if (!run) return plan;
  if (proof!==undefined) check(text(proof) && plan.direction==='publish','仅发布可附交付原件');
  if (['create','evaluate','improve'].includes(plan.flow)) {
    const original = originalPath(args);
    check(original,'须由核验者独立提供 --original');
    return runCycle(plan,request.data,original);
  }
  check(plan.direction==='publish' || args.length===1,'该场景不接受 --original');
  const {runOperation} = await import('./factory-ops.mjs');
  let assessedReceipt,assessmentOriginal;
  const result = runOperation(request,plan,(assessment,operation)=>{
    const original = originalPath(args);
    if (!original) return;
    const {feedback,token_reduction_pct}=assessment.plan;
    const offset=kinds.indexOf(plan.kind);
    const scene=operation==='001' ? offset+1 : operation==='002' ? offset+5
      : feedback?.source==='user' ? 32 : feedback?.source==='incident' ? offset+13 : offset+9;
    const assessmentRequest={scene:String(scene).padStart(2,'0'),target:plan.target};
    if (operation==='003' && token_reduction_pct!==undefined) assessmentRequest.goal={token_reduction_pct};
    assessmentOriginal=original;
    assessedReceipt=runCycle(makePlan(assessmentRequest,false),assessment,original);
    return assessedReceipt;
  });
  if (!['pending_verification','advisory','report'].includes(result.status)) process.exitCode = 1;
  return plan.direction==='publish' ? verifyDelivery(request,result,proof,assessedReceipt,assessmentOriginal) : result;
}

if (import.meta.main ?? (process.argv[1] && existsSync(process.argv[1]) && realpathSync(process.argv[1]) === realpathSync(import.meta.filename))) try {
  console.log(JSON.stringify(await main(process.argv.slice(2))));
} catch (error) {
  console.log(JSON.stringify({status:'invalid',
    ...(['run','resume'].includes(process.argv[2]) && {owner_action:'repair_evidence_and_recheck'}),
    reason:error.constructor===Error && !error.code
    ? error.message : '请检查输入文件、字段和本地入口',applied:false,formal_release:false}));
  process.exitCode = 1;
}
