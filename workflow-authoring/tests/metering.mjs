export function comparison(run) {
  const {trigger,actor,reader,workflow_id,activity_id,skill,entry,version,revision} = run;
  const terms = {workflow_id,workload:'batch/1',quality:'suite/1',model:'model/1',pricing:'rate/1',
    environment:'isolated',rates:{input:2,cache_write:3,cache_read:1,output:4},steps:[activity_id,'deliver']};
  const baseline = {entry:'manual',version:'1',revision:'b'.repeat(40)};
  const script = {entry,version,revision,sha256:'d'.repeat(64)};
  const orders = ['baseline','reuse','reuse','exploration','exception'].map((phase,i) => {
    const ref = trigger+'/order/'+i;
    const charges = ['main','child','main'].map((agent,j) => ({
      order:ref,ref:ref+'/bill/'+j,agent,model:terms.model,attempt:j === 2 ? 2 : 1,
      input:i === 0 ? 10 : 1,cache_write:1,cache_read:2,output:1
    }));
    return {...structuredClone(terms),phase,actor,reader,ref,readback:ref+'/check',scope:'workflow',
      receipts:terms.steps.map(id => ref+'/'+id),status:'passed',score:95,quality_pass:true,charges,children:['child'],retries:1,
      implementation:structuredClone(i ? script : baseline),
      ...(phase === 'reuse' && {skill,entry,version,revision,activity_id,normal:true,reused:true,script_receipt:ref+'/script'})};
  });
  const opportunities = [
    {id:activity_id,key:activity_id,input_sha256:'e'.repeat(64),scriptable:true,reason:'批量',existing:structuredClone(script),tool:script},
    {id:'deliver',key:'deliver',scriptable:false,reason:'需判断',existing:null,tool:null}
  ];
  return {...terms,workflow_key:workflow_id,trigger,reader,opportunities,source:'billing',ref:trigger+'/freeze',baseline,script,orders};
}

export function execution(plan) {
  const orders = plan.orders.filter(o => ['reuse','exception'].includes(o.phase)).map(o => {
    const {ref,actor,reader,readback} = o;
    const normal = o.phase === 'reuse';
    const call = {kind:'run',input_sha256:plan.opportunities[0].input_sha256,loaded_sha256:plan.script.sha256,
      actor,initiator:'agent',decision:ref+'/invoke',ref:o.script_receipt ?? ref+'/script',
      implementation:structuredClone(plan.script),status:normal?'ok':'failed',
      output:ref+'/output',check:ref+'/inspect',verified:normal};
    const recovery = {actor,reason:'输出异常',takeover:ref+'/takeover',effect:'absent',probe:ref+'/probe',
      mode:'visual',action:ref+'/fix',output:ref+'/fixed',check:ref+'/recheck',verified:true};
    return {ref,actor,reader,readback,environment:plan.environment,delivery:'passed',steps:[
      {id:plan.steps[0],agent:'general',receipt:o.receipts[0],call,...(!normal && {recovery})},
      {id:'deliver',agent:'general',receipt:o.receipts[1],manual:'现场决定'}
    ]};
  });
  return {trigger:plan.trigger,freeze:plan.ref,source:'events',orders,workflow_id:plan.workflow_id,
    workflow_key:plan.workflow_key,bindings:{default:'general',workflows:{}},
    activities:plan.opportunities.map(({id,scriptable}) => ({id,key:id,scriptable}))};
}

export function fixedSegment(plan,log) {
  plan.token_reduction_pct = log.token_reduction_pct = 95;
  plan.orders.forEach((order,i) => {
    order.task_id = plan.trigger+'/task/'+i;
    if (!i) for (const charge of order.charges) charge.input = 96;
  });
  log.usage = plan.orders.map(({ref,task_id,charges})=>({ref,task_id,charges:structuredClone(charges)}));
  const actions = ['读取控件树','筛选整屏','按候选去重','交回候选'];
  for (const [i,slot] of plan.opportunities.entries()) {
    slot.fixed_actions = slot.scriptable ? actions : [];
    log.activities[i].fixed_actions = [...slot.fixed_actions];
  }
  for (const event of log.orders) {
    event.task_id = plan.orders.find(o => o.ref === event.ref).task_id;
    const call = event.steps[0].call;
    if (call.verified) call.actions = actions.map(id=>({id,call:call.ref,ref:call.ref+'/'+id,status:'ok'}));
  }
}
