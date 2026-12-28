import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {createHash} from 'node:crypto';

const root = new URL('../../',import.meta.url);
const read = path => readFileSync(new URL(path,root),'utf8');
const catalog = JSON.parse(read('distribution/catalog.json')).profiles.zenithjoy.files;
function released(path) {
  const [file] = catalog.filter(row=>row.path===path);
  const body = read(file.source);
  assert.equal(createHash('sha256').update(body).digest('hex'),file.sha256);
  return body;
}

const plans = {
  '101':['preflight:read','collect_videos:write:end','cleanup:read:end'],
  '102':['preflight:read','dedup:write:end','qualification:cost:end','collection:write:end','cleanup:read:end'],
  '103':['scoring:write:end','mark_leads:write:end'],
  '104':['preflight:read','send_dm:send:end','write_back:write:end','cleanup:read:end'],
  '104-readonly':['preflight:read:end','cleanup:read:end'],
  '105':['review:read:end']
};

for (const [id,plan] of Object.entries(plans)) {
  test(id+' 分发索引按合同调用共享核验，拒绝错单、缺证、错版和额外副作用',async()=>{
    const prefix = 'services/phone-adb-controller/skills/douyin-leadgen-'+id+'/';
    const body = released(prefix+'SKILL.md');
    const {verification:v,activities,workflow_key} = JSON.parse(released(prefix+'references/activity-methods.json'));
    assert.equal(v?.key,'verification');
    assert.equal(v.skill,'workflow-verification');
    assert.equal(v.entry,'workflow-verification/scripts/local.mjs#runActivity');
    assert.doesNotMatch(body,/等效独立核验/);
    assert.deepEqual(v.steps.map(s=>s.key),activities.map(a=>a.activity_ref.split('.').at(-1)));
    assert.deepEqual(v.steps.map(s=>s.key+':'+s.action+(s.end?':end':'')),plan);
    const [file,method] = v.entry.split('#');
    const verify = (await import(new URL(file,root)))[method];
    for (const {key,action,end} of v.steps) {
      const stages = action==='read'?[]:['before'];
      if (end) stages.push('end');
      for (const stage of stages) {
        const ids = {id,object_id:workflow_key,phase:key+'/'+stage,run_id:id+'/回放',at:Date.now(),side_effects:[]};
        const output = {key,action,stage,version:body.match(/^  version: (.+)$/m)[1]};
        const packet = {
          order:{...ids,actor:'原单',source:'需求',ref:'O',expected:output,via:'快照',max_age_ms:60000,semantic:false},
          delivery:{...ids,actor:'执行者',source:'交件',ref:'D',output},
          readback:{...ids,actor:'观察者',source:'快照',ref:'R',output}
        };
        const run = change => verify({order:'O',delivery:'D',readback:'R',review:''},
          async role=>role==='readback'?change:packet[role]);
        const r = packet.readback;
        assert.equal((await run(r)).verdict,'PASS');
        assert.equal((await run(undefined)).verdict,'UNKNOWN');
        for (const edit of [{id:'其他单'},{output:{...output,version:'历史版'}},{side_effects:['额外发送']}]) {
          assert.equal((await run({...r,...edit})).verdict,'FAIL');
        }
      }
    }
  });
}
