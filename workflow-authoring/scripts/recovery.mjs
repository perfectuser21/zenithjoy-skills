import {object,uuid} from '../../activity-authoring/scripts/definition.mjs';
import {verify} from '../../workflow-verification/scripts/local.mjs';

const steps = new Set(['preflight','dedup','qualification','collection','cleanup']);
const budgetFields = ['max_capture_sessions','capture_max_seconds','max_asr_calls','asr_max_request_seconds','max_judge_primary_calls'];
const required = ['no_inflight','collection_incomplete','terminated','failed','video_returned','local_returned','central_returned','no_pending',
  'no_successor','history_complete','authority_valid','limits_enforced','first_recovery'];
const count = n => Number.isSafeInteger(n) && n>=0;
const digest = s => typeof s==='string' && /^[0-9a-f]{64}$/.test(s);

function remainingBudget(coverage,target,{used,limits,qualification}) {
  if (!count(limits?.comment_limit) || limits.comment_limit < target) return null;
  const remaining = {comment_limit:target};
  for (const key of budgetFields) {
    const cap=coverage?.[key], spent=used?.[key], limit=limits[key];
    if (!count(cap) || !count(spent) || !count(limit) || spent>cap) return null;
    if (qualification==='matched') {
      remaining[key]=0;
      continue;
    }
    remaining[key]=Math.min(cap-spent,limit);
    if (!remaining[key]) return null;
  }
  if (qualification==='pending' && (used.max_asr_calls || used.asr_max_request_seconds || used.max_judge_primary_calls)) return null;
  return remaining;
}

function checkedOutput(packet,original,now,run,entry,row,video) {
  if (!packet || !original || !count(now) || !now) return;
  const {order,readback}=packet;
  if (order?.id!==run.task_id || order.run_id!==run.run_id || order.object_id!==video ||
      order.phase!=='recovery' || order.side_effects?.length!==0) return;
  if (verify(packet,now,original).verdict!=='PASS') return;
  const output=readback.output;
  if (!run.input.binding_key || output.binding_key!==run.input.binding_key || entry.run_id!==run.run_id ||
      !digest(entry.manifest_sha256) || !digest(entry.result_sha256) ||
      (entry.action_ledger_sha256!==null && !digest(entry.action_ledger_sha256)) ||
      entry.action_ledger_sha256!==(row.action_ledger?.sha256??null) ||
      ['manifest_sha256','result_sha256','action_ledger_sha256'].some(key=>entry[key]!==output[key])) return;
  return output;
}

// 分类只说明需要核对的证据，不能从复盘文本认定根因或重新评分。
function scoringChecks(scope,row,deliveries) {
  const id=scope?.comment_ids?.[0];
  const mapped=map=>object(map) && Object.keys(map).length===1 && Object.hasOwn(map,id) && uuid(map[id]);
  if (scope?.input_mode!=='committed_partial_ids' || !Array.isArray(scope.comment_ids) || scope.comment_ids.length!==1 ||
      !uuid(id) || !mapped(scope.source_tasks) || !mapped(scope.sources)) return ['scope'];
  if (row.state!=='needs_review' || row.settlement!=='blocked' || row.mismatch!==false) return ['settlement'];
  if (deliveries.length) return ['check_delivered_steps'];
  const issues=Array.isArray(row.issues) ? row.issues : [];
  const open=new Set(issues.filter(i=>i?.activity_id==='scoring' && i.recovered!==true).map(i=>i.category));
  const checks=[];
  if (open.has('workflow')) checks.push('model_binding');
  if (open.has('data')) checks.push('profile_evidence');
  return checks.length ? checks : ['evidence'];
}

// 未核实原链时不提供可用额度，复核建议永远不能充当执行许可。
export function assessRecovery({run,entry,row,deliveries,packet,original,now}) {
  const delivered_steps=deliveries.filter(d=>steps.has(d.activity_key) && Object.keys(d.outputs).length).map(d=>d.activity_key);
  const reasons=[];
  const decision=(status,remaining=null)=>({status,reasons,delivered_steps,remaining,retry_allowed:false,formal_release:false});
  const business=run.input?.business, scope=business?.scope;
  const checkExecution=()=>{
    if (row.action_ledger?.pending.length) reasons.push('pending_action');
    if (!count(run.deadline_ms) || !count(now) || now>=run.deadline_ms) reasons.push('deadline');
  };
  if (row.workflow==='douyin_comment_scoring') {
    checkExecution();
    reasons.push(...scoringChecks(scope,row,deliveries));
    return decision('hold');
  }
  const video=scope?.video_ids?.[0], sample=scope?.collection_scope, qualification=scope?.qualification_input;
  if (row.workflow!=='douyin_video_processing' || business?.source_mode!=='tenant_record' || !Array.isArray(scope?.video_ids) || scope.video_ids.length!==1 ||
      typeof video!=='string' || !/^[0-9]{16,24}$/.test(video) || qualification?.video_id!==video ||
      sample?.kind!=='task_sample' || !count(sample.target) || sample.target<1 || sample.target!==business.comment_limit) {
    reasons.push('scope');
    return decision('hold');
  }
  checkExecution();
  if (row.mismatch!==false || !['blocked','failed','completed'].includes(row.settlement)) reasons.push('settlement');
  const output=checkedOutput(packet,original,now,run,entry,row,video);
  if (!output) reasons.push('evidence');
  if (deliveries.some(d=>d.activity_key==='collection' && Array.isArray(d.outputs.Comment) && d.outputs.Comment.length) ||
      (row.state==='completed' && row.settlement==='completed') ||
      (count(output?.committed) && output.committed>0) || (count(output?.verified) && output.verified>=sample.target)) {
    reasons.push('already_delivered');
    return decision('no_repeat');
  }
  if (!output) return decision('hold');
  if (output.committed!==0 || output.verified!==0) reasons.push('unconfirmed_writes');
  const matched=output.qualification==='matched';
  if (!matched && output.qualification!=='pending') reasons.push('qualification');
  if (!count(output.authorization_valid_until_ms) || output.authorization_valid_until_ms<=now) reasons.push('authorization_expired');
  if (!matched && delivered_steps.some(step=>step==='qualification'||step==='collection')) reasons.push('check_delivered_steps');
  const branch=matched?['reuse_enforced','transcript_valid','policy_valid']:['asr_not_submitted','not_billed','fault_cleared'];
  for (const key of [...required,...branch]) if (output.checks?.[key]!==true) reasons.push(key);
  const remaining=remainingBudget(qualification.coverage,sample.target,output);
  if (!remaining) reasons.push('budget');
  return reasons.length ? decision('hold') : decision('review',remaining);
}
