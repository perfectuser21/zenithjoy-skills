import test from 'node:test';
import assert from 'node:assert/strict';
import {check,digest,draft} from '../../activity-authoring/scripts/activity.mjs';
import {example} from './example.mjs';
import {effectSpec,evidence} from './effects.mjs';

const criteria=['仅操作指定记录','核对实际调用回执'];
const first={claim:criteria[0],basis:'独立记录/1',result:'pass'};
const second={claim:criteria[1],basis:'实调回执/2',result:'pass'};

function assess(effect,assertions,acceptance=criteria,semantic=true) {
  const sample=example();
  const spec={...(effect?effectSpec(sample.spec,'write'):sample.spec),acceptance,semantic};
  const {id,input,expected}=sample.packet.order;
  const packet=effect ? evidence(spec,id,input,expected,expected,'执行者') : sample.packet;
  if (!effect) {
    const {fingerprint}=draft(spec);
    for (const record of Object.values(packet)) record.fingerprint=fingerprint;
    if (semantic) packet.judgment={id,fingerprint,actor:'复核人',ref:'复核/1',verdict:'PASS',evidence_sha256:digest(packet)};
  }
  if (assertions!==undefined) (packet.review ?? packet.judgment).assertions=assertions;
  return check(spec,packet,structuredClone(packet.readback)).verdict;
}

test('单项只读总评不得覆盖明示的失败、冲突或未知',()=>{
  const read=assertion=>assess(false,[{...first,...assertion}],['只处理目标记录']);
  assert.equal(read({}),'PASS');
  assert.equal(read({result:'fail'}),'FAIL');
  assert.equal(read({conflict:true}),'FAIL');
  assert.notEqual(read({result:'unknown'}),'PASS');
});

for (const effect of [false,true]) {
  const mode=effect?'写入':'只读';
  test(mode+'语义断言漏掉实调核验、重复或错配条件均须补证',()=>{
    for (const assertions of [[first],undefined,[first,{...first,basis:'另一记录'}],
      [first,{...second,claim:'无关项'}],[first,{...second,basis:''}],
      [first,{...second,acceptance_index:0}],[first,{...second,acceptance_index:2}],
      [first,{...second,acceptance_index:'1'}]]) {
      assert.equal(assess(effect,assertions),'UNKNOWN',JSON.stringify(assertions) ?? '缺逐条断言');
    }
  });
  test(mode+'语义断言按原条件或冻结索引对齐，明确冲突优先',()=>{
    assert.equal(assess(effect,[second,first]),'PASS');
    assert.equal(assess(effect,[first,{...second,claim:'已核实脚本版本与调用',acceptance_index:1}]),'PASS');
    assert.equal(assess(effect,[{...first,result:'fail'}]),'FAIL');
    assert.equal(assess(effect,[first,{...second,conflict:true}]),'FAIL');
  });
  test(mode+'保留单条语义旧件和多条非语义验收',()=>{
    assert.equal(assess(effect,undefined,['只处理目标记录']),'PASS');
    assert.equal(assess(effect,undefined,criteria,false),'PASS');
  });
}

for (const mode of ['合同要求','原单要求','可选']) {
  test('只读活动拒绝'+mode+'的语义判断明示副作用',()=>{
    const {spec,packet}=example();
    spec.semantic=mode==='合同要求';
    packet.order.semantic=mode==='原单要求';
    const {fingerprint}=draft(spec);
    for (const record of Object.values(packet)) record.fingerprint=fingerprint;
    packet.judgment={id:packet.order.id,fingerprint,actor:'复核人',ref:'复核/1',
      verdict:'PASS',evidence_sha256:digest(packet)};
    assert.equal(check(spec,packet).verdict,'PASS');
    packet.judgment.side_effects=[];
    assert.equal(check(spec,packet).verdict,'PASS');
    for (const effect of ['write','cost','send']) {
      packet.judgment.side_effects=[effect];
      const result=check(spec,packet);
      assert.equal(result.verdict,'FAIL',effect);
      assert.deepEqual(result.differences,['只读活动出现副作用']);
      assert.equal(result.reverify,true);
    }
  });
}
