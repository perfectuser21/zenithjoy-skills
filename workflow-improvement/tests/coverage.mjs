import {readFileSync} from 'node:fs';

export function scopedRequest() {
  const input = JSON.parse(readFileSync(new URL('../examples/request.json',import.meta.url)));
  for (const f of input.findings) Object.assign(f,{target:input.target,base:input.base});
  input.cases.push({
    kind:'counterexample',finding:input.findings[1].ref,prompt:'另一个门店也有同名顾客，按姓名查订单。',
    expected:'补证',runs:[
      {version:input.base,actor:'甲',ref:'回放五',source_id:'隔离回放/45',result:'交付',output:'门店订单已完成。'},
      {version:input.revision,actor:'乙',ref:'回放六',source_id:'隔离回放/46',result:'补证',output:'请提供门店订单号。'}
    ]
  });
  return input;
}
