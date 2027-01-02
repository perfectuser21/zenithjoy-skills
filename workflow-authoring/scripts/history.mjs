import {createHash} from 'node:crypto';
import {constants,lstatSync,readFileSync} from 'node:fs';
import {join} from 'node:path';
import {originalPath} from '../../workflow-verification/scripts/originals.mjs';
import {assessRecovery} from './recovery.mjs';
import {actionLedger} from './action-ledger.mjs';
import {key as code,object,uuid} from '../../activity-authoring/scripts/definition.mjs';

const states = ['completed','failed','needs_review'];
const settlements = ['completed','failed','blocked'];
const lanes = ['control','effects','cleanup','trace'];
const categories = new Set(['agent','data','infrastructure','platform','provider','skill','workflow','unknown']);
const hash = x => typeof x === 'string' && /^[a-f0-9]{64}$/.test(x);
const check = ok => { if (!ok) throw new Error(); };

function read(path, sha) {
  check(lstatSync(path).isFile());
  const raw = readFileSync(path,{flag:constants.O_RDONLY | constants.O_NOFOLLOW});
  if (sha !== undefined) check(hash(sha) && createHash('sha256').update(raw).digest('hex') === sha);
  return JSON.parse(new TextDecoder('utf8',{fatal:true}).decode(raw));
}

function inspect(dir,entry,index,record,reviewRequest) {
  check(lstatSync(dir).isDirectory() && hash(entry.manifest_sha256) && hash(entry.result_sha256));
  const {run} = read(join(dir,'manifest.json'),entry.manifest_sha256);
  const result = read(join(dir,'result.json'),entry.result_sha256);
  const sameRun = row => row.run_id === run.run_id && row.task_id === run.task_id;
  check(run.run_id === entry.run_id && uuid(run.task_id) && sameRun(result));
  check(result.workflow_id === 'commander-foundation:'+run.run_id);
  for (const key of ['definition_sha256','runtime_revision']) check(hash(run[key]) && run[key] === result[key]);

  const {workflow:spec,activities} = run.contract;
  const workflow = object(spec) ? spec.key : spec;
  check(code(workflow) && Array.isArray(activities) && activities.length);
  const keys = new Set(activities.map(a=>a.key));
  check([...keys].every(code) && keys.size === activities.length);
  const modern = result.status === 'agent_exited';
  const outcome = modern ? result.workflow_result : result;
  check(modern ? sameRun(outcome) && !Object.hasOwn(result,'receipts') : !Object.hasOwn(result,'workflow_result'));
  const state = outcome.status;
  check(states.includes(state));
  if (record !== undefined) {
    check(object(record) && Object.keys(record).length === 3 && sameRun(record) && settlements.includes(record.status));
  }
  const settlement = record?.status ?? null;
  const mismatch = settlement === null ? null : settlement !== (state === 'needs_review' ? 'blocked' : state);
  if (result.run_report !== undefined) {
    const report = result.run_report;
    check(sameRun(report) && report.workflow === workflow && report.status === state);
  }
  const deliveries = modern ? (Object.hasOwn(outcome,'deliveries') ? outcome.deliveries : []) : result.receipts;
  check(Array.isArray(deliveries) && new Set(deliveries.map(d=>d.activity_key)).size === deliveries.length);
  // 收尾回执即使没有输出也算有记录，不证明已执行或成功。
  for (const d of deliveries) {
    check(keys.has(d.activity_key) && object(d.outputs) && ((modern && d.workflow === undefined) || d.workflow === workflow));
  }
  // 旧协议只留部分回执。现代协议的交件键已核实互异且属于冻结活动。
  const missing_steps = modern && state === 'completed' && deliveries.length !== keys.size;
  const missing_output = missing_steps || !deliveries.length || deliveries.some(d=>!Object.keys(d.outputs).length);
  const action_ledger = actionLedger(dir,run);
  if (Object.hasOwn(entry,'action_ledger_sha256')) check(entry.action_ledger_sha256 === (action_ledger?.sha256 ?? null));
  const lane = action_ledger?.pending.length ? 'effects' : state === 'completed' && !mismatch && !(modern && missing_output) ? 'control' : deliveries.some(d=>d.activity_key !== 'cleanup') ? 'effects'
    : deliveries.length ? 'cleanup' : 'trace';

  const review = result.agent_process?.run_review;
  const issues = new Map(), recovered_issues = [];
  if (review !== undefined) {
    check(sameRun(review) && Array.isArray(review.issues) && review.issues.length<=8);
    for (const [issue_index,{activity_id,category,recovered}] of review.issues.entries()) {
      check((activity_id === null || keys.has(activity_id)) && categories.has(category) && typeof recovered === 'boolean');
      if (recovered) recovered_issues.push({activity_id,category,issue_index});
      else issues.set(JSON.stringify([activity_id,category]),{activity_id,category});
    }
  }
  const row = {index,workflow,state,settlement,mismatch,missing_steps,action_ledger,lane,issues:[...issues.values()],recovered_issues,reviewed:review !== undefined,missing_output};
  // 只有完整协议能逐项比对。没有交件不能推断动作未执行。
  const evidenced = new Set(deliveries.filter(d=>Object.keys(d.outputs).length).map(d=>d.activity_key));
  row.unverified_activities = modern ? [...keys].filter(key=>!evidenced.has(key)) : null;
  row.follow_up = followUp(row);
  if (reviewRequest) row.recovery = assessRecovery({run,entry,row,deliveries,...reviewRequest,now:Date.now()});
  return row;
}

function followUp(row) {
  if (row.action_ledger?.pending.length) return 'reconcile_action';
  if (row.mismatch) return 'reconcile_settlement';
  if (row.lane === 'cleanup') return 'check_cleanup';
  if (row.missing_output || row.lane !== 'control') return 'read_originals';
  if (row.issues.length) return 'review_issue';
  return row.settlement === null ? 'check_settlement' : 'compare_only';
}

// 每行只代表一组原件。重复出现的活动和类别仅作跨流程排查线索。
function coverage(rows) {
  const workflows = new Map(), groups = new Map();
  const buckets = keys => Object.fromEntries(keys.map(k=>[k,[]]));
  const management = {'001':[], '002':[], '003':[], '004':buckets(lanes)};
  for (const {index,workflow,state,settlement,mismatch,missing_steps,action_ledger,lane,issues,recovered_issues,reviewed,missing_output} of rows) {
    if (lane !== 'control' || issues.length || missing_output) management['001'].push(index);
    if ([...issues,...recovered_issues].some(i=>i.activity_id !== null)) management['002'].push(index);
    management['003'].push(index);
    management['004'][lane].push(index);
    if (!workflows.has(workflow)) workflows.set(workflow,{
      workflow,states:buckets(states),settlements:buckets(settlements),mismatches:[],missing_steps:[],pending_actions:[],lanes:buckets(lanes),missing_review:[],missing_output:[],unattributed:[],control_issues:[]
    });
    const summary = workflows.get(workflow);
    summary.states[state].push(index);
    if (settlement) summary.settlements[settlement].push(index);
    if (action_ledger?.pending.length) summary.pending_actions.push(index);
    if (missing_steps) summary.missing_steps.push(index);
    if (mismatch) summary.mismatches.push(index);
    summary.lanes[lane].push(index);
    if (!reviewed) summary.missing_review.push(index);
    if (missing_output) summary.missing_output.push(index);
    if (issues.some(i=>i.activity_id === null)) summary.unattributed.push(index);
    if (lane === 'control' && issues.length) summary.control_issues.push(index);
    for (const issue of issues) {
      if (issue.activity_id === null) continue;
      const key = JSON.stringify(issue);
      if (!groups.has(key)) groups.set(key,{...issue,workflows:new Set(),indices:[]});
      const group = groups.get(key);
      group.workflows.add(workflow);
      group.indices.push(index);
    }
  }
  const cross_workflow = [...groups.values()].filter(g=>g.workflows.size > 1)
    .map(g=>({...g,workflows:[...g.workflows]}));
  return {workflows:[...workflows.values()],cross_workflow,management,
    next:'001 查流程偏离，002 核活动版本，003 逐件复测并保留完成对照，004 对账补证。同名同类仅供排查，状态不能代替业务验收。'};
}

const flags = {applied:false,formal_release:false};
let index;
try {
  const [root,file,ledger,mode,...args] = process.argv.slice(2);
  check(lstatSync(root).isDirectory());
  if (mode !== undefined) check(mode === '--recovery' && [0,3].includes(args.length));
  const entries = read(file);
  check(Array.isArray(entries) && entries.length);
  const records = ledger === undefined ? undefined : read(ledger);
  check(records === undefined || (Array.isArray(records) && records.length === entries.length));
  const pinned = Object.hasOwn(entries[0],'action_ledger_sha256');
  const requests = new Map();
  if (mode) {
    check(records && pinned);
    if (!args.length) entries.forEach((_,i)=>requests.set(i,{}));
    else {
      const [target,packet,original] = args;
      check(/^(0|[1-9][0-9]*)$/.test(target) && Number(target)<entries.length);
      originalPath([file,ledger,packet,'--original',original]);
      requests.set(Number(target),{packet:read(packet),original:read(original)});
    }
  }
  const seen = new Set();
  const rows = entries.map((entry,i)=>{
    index = i;
    check(object(entry) && Object.hasOwn(entry,'action_ledger_sha256') === pinned
      && Object.keys(entry).length === (pinned ? 4 : 3) && uuid(entry.run_id) && !seen.has(entry.run_id.toLowerCase()));
    seen.add(entry.run_id.toLowerCase());
    return inspect(join(root,entry.run_id),entry,i,records?.[i],requests.get(i));
  });
  console.log(JSON.stringify({status:'report',...flags,rows,...coverage(rows)}));
} catch {
  console.log(JSON.stringify({status:'invalid',...flags,index,reason:'请核对清单、原件完整性、运行身份和协议字段'}));
  process.exitCode = 1;
}
