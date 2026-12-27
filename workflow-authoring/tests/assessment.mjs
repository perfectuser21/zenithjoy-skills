export function sample(kind,pin,at,fields={}) {
  const plan = {id:'研发单',batch:'隔离批次',kind,target:kind==='Workflow'?'102':'102.collection',scope:'只读评论',contract:'合同/1',
    input_sha256:'e'.repeat(64),workflows:['102'],purpose:'behavior',owner:'维护人',environment:'isolated',max_age_ms:600000,...fields};
  const packets = [null,...plan.workflows].map(workflow_id=>{
    const key = pin.version+'/'+(workflow_id ?? 'object');
    const ids = {id:plan.id,object_id:plan.target,phase:pin.version,run_id:key};
    const output = {plan,pin,workflow_id,grade_ref:key+'/grade',results:{normal:true,wrong:true,missing:true,unseen:true}};
    const record = (actor,offset)=>({...ids,actor,source:actor,ref:key+'/'+actor,at:at+offset,side_effects:[]});
    return {order:{...record('主管',0),via:'核验者',max_age_ms:plan.max_age_ms,semantic:false,expected:output},
      delivery:{...record('评审',1),output},readback:{...record('核验者',2),output}};
  });
  return {plan,pin,packets};
}

export function verifierExport(assessment) {
  const packets = [...(assessment.packets ?? []),...(assessment.baseline?.packets ?? [])];
  const grades = packets.map(({delivery:{run_id,actor,output:{grade_ref,results}}})=>
    ({run_id,actor,grade_ref,results}));
  return {assessment:structuredClone(assessment),grades:structuredClone(grades)};
}
