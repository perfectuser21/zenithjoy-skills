import {digest} from '../../activity-authoring/scripts/definition.mjs';
import {sample as assessment} from './assessment.mjs';
import {comparison,execution,fixedSegment} from './metering.mjs';
import {readFileSync} from 'node:fs';

export function release(workflow_id='101',now=Date.now()-30000,endpoint='isolated/runner',kind='Script') {
  const inventory = JSON.parse(readFileSync(new URL('./audit.json',import.meta.url)));
  const row = inventory.runs[0];
  row.environment = 'isolated';
  for (const record of [row,row.activity_receipt,inventory.registry[0],inventory.triggers[0]]) {
    record.workflow_id = workflow_id;
  }
  const meter = comparison(row);
  const activities = {
    '101':['collect_videos','cleanup'],
    '104':['preflight','cleanup'],
    '105':['sample_capture','review']
  }[workflow_id] ?? ['read','deliver'];
  const operations = {
    '101':['resolve_short_link'],
    '104':['record_read','action_reservation_read'],
    '105':['capture_adb_original']
  }[workflow_id] ?? ['read'];
  const window = workflow_id==='105' ? {start:now-60000,end:now-1000} : null;
  const roles = Object.fromEntries(activities.map(key=>[key,'general']));
  const requirement = {endpoint,operations,roles,window,consumer:'ledger/finish',terminal:'accepted'};
  const data = assessment(kind,{entry:row.entry,version:row.version,revision:row.revision},now,{
    target:kind==='Workflow'?workflow_id:row.entry,workflows:[workflow_id],purpose:'release',batch:meter.workload,contract:meter.quality,
    release:{[workflow_id]:requirement}
  });
  Object.assign(meter,{target:data.plan.target,kind,candidate_pin:data.pin});
  const log = execution(meter);
  activities.forEach((key,i)=>log.activities[i].key=meter.opportunities[i].key=key);
  fixedSegment(meter,log);
  data.plan.token_reduction_pct=meter.token_reduction_pct;
  data.inventory = {...inventory,costs:[meter],execution:[log]};
  const {order,readback} = data.packets[1];
  const receipt = {ref:'ledger/receipt',run_id:order.run_id,status:'completed',goal_met:true,output:[],reason:'empty'};
  readback.output.installation = {
    endpoint,ref:'installed/run',at:now,run_id:order.run_id,workflow_id,pin:data.pin,
    input_sha256:data.plan.input_sha256,environment:'isolated',source:'installed',
    operations:Object.fromEntries(operations.map(name=>[name,{granted:true,ref:'broker/'+name,valid_until:now+600000}])),
    bindings:structuredClone(log.bindings),
    window:window && {...window,valid_until:now+600000},
    closeout:{consumer:requirement.consumer,receipt,readback:{ref:'ledger/read',receipt_sha256:digest(receipt),status:'accepted',goal_met:true}}
  };
  return data;
}
