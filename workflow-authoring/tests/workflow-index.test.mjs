import {test} from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync, readdirSync, mkdtempSync, mkdirSync, rmSync, symlinkSync, writeFileSync} from 'node:fs';
import {tmpdir} from 'node:os';
import {join} from 'node:path';
import {fileURLToPath} from 'node:url';
import {execFileSync, spawnSync} from 'node:child_process';

const root = new URL('../../', import.meta.url);
const registrations = new URL('distribution/workflows/', root);
const read = url => readFileSync(url, 'utf8');
const indexes = readdirSync(registrations).filter(f => f.endsWith('.json')).map(file => {
  const doc = JSON.parse(read(new URL(file, registrations)));
  return new URL('business-skills/zenithjoy/' +
    doc.implementation.foundation_registration.workflow_agent.workflow_skill, root);
});

test('001 逐一检查实际分发的主编排，不在主正文实施脚本探针或设备动作', () => {
  assert.ok(indexes.length);
  execFileSync(process.execPath, ['workflow-authoring/scripts/workflow-index.mjs',
    ...indexes.map(url => fileURLToPath(url))], {cwd:root, stdio:'inherit'});
});

import {inspectIndex} from '../scripts/workflow-index.mjs';

test('交件与核验属于主编排，设备操作和脚本实现应退回活动', () => {
  const flow = '交件缺证时原线程补证，核验通过后交接。\n```json\n{"agent_recovery":{}}\n```';
  assert.deepEqual(inspectIndex(flow).issues, []);
  for (const line of ['用 process.execPath 探测解释器', '双帧核实后单击安全区',
    'adb shell input tap 42 24', '```sh\nset -eCu\n```']) {
    assert.equal(inspectIndex(flow+'\n'+line).issues[0].line, 5);
  }
});

test('从安装链接启动也必须真正检查正文并返回结果', t => {
  const dir = mkdtempSync(join(tmpdir(),'index-link-'));
  t.after(() => rmSync(dir,{recursive:true,force:true}));
  const skill = join(dir,'workflow-authoring');
  symlinkSync(fileURLToPath(new URL('workflow-authoring/',root)),skill,'dir');
  const input = join(dir,'SKILL.md');
  for (const [line,status] of [['核实交件后推进',0],['执行 process.execPath 探针',1]]) {
    writeFileSync(input,line);
    const result = spawnSync(process.execPath,[join(skill,'scripts/workflow-index.mjs'),input],{encoding:'utf8'});
    assert.equal(result.status,status,result.stderr);
    assert.equal(JSON.parse(result.stdout).issues.length,status);
  }
});

test('不能用回执代码标签把整段实现塞进主流程',()=>{
  const body='## 收尾\n```python workflow-receipt\nprint(1)\n```';
  assert.equal(inspectIndex(body).issues[0]?.line,2);
});

test('主文的按需资料须能从同版目录读取，不能用无关同名文件补齐', t=>{
  const dir = mkdtempSync(join(tmpdir(),'index-reference-'));
  t.after(()=>rmSync(dir,{recursive:true,force:true}));
  mkdirSync(join(dir,'example'));
  const file = join(dir,'example','SKILL.md');
  const text = '---\nmetadata:\n  support_files:\n    - skills/example/references/proof.md\n---\n[验收](references/proof.md)';
  const run = () => spawnSync(process.execPath,['workflow-authoring/scripts/workflow-index.mjs',file],{cwd:root,encoding:'utf8'});
  writeFileSync(file,text);
  assert.equal(run().status,1);
  mkdirSync(join(dir,'example','references'));
  writeFileSync(join(dir,'example','references','proof.md'),'验收原件');
  assert.equal(run().status,0);
  writeFileSync(file,text.replace('example/references','elsewhere/references'));
  assert.equal(run().status,1);
});

test('001 用实载档案列出空结果会跳过的核验依赖，正常空批和只需收尾的分支无缺口', t => {
  const dir = mkdtempSync(join(tmpdir(),'branch-'));
  t.after(()=>rmSync(dir,{force:true,recursive:true}));
  const run = (empty, scope) => {
    const activities = ['scan','consume','release'].map((key,i)=>({key,order:i+1,
      runtime:{phase:i===2?'finalize':'source',on_status:{empty}}}));
    const file=join(dir,'manifest.json');
    writeFileSync(file,JSON.stringify({run:{contract:{workflow:'sample',activities}},
      profile:{verification_plan:{instances:[{key:'end',after:'release',scope}]}}}));
    return JSON.parse(execFileSync(process.execPath,
      ['workflow-authoring/scripts/workflow-index.mjs','--branches',file],{cwd:root}));
  };
  assert.deepEqual(run('stop',['scan','consume','release']).empty_stops,
    [{after:'scan',missing:['consume'],instances:['end']}]);
  assert.deepEqual(run('next',['scan','consume','release']).empty_stops,[]);
  assert.deepEqual(run('stop',['scan','release']).empty_stops,[]);
});

test('已核空集仍需下游核销时，发布档案允许继续且保留终验', () => {
  const doc=JSON.parse(read(new URL('douyin_comment_scoring.json',registrations)));
  const agent=doc.implementation.foundation_registration;
  const index=JSON.parse(read(new URL('business-skills/zenithjoy/'+
    agent.workflow_agent.workflow_skill.replace('SKILL.md','references/activity-methods.json'),root)));
  assert.deepEqual(index.verification.instances.at(-1).scope,['scoring','mark_leads']);
  assert.equal(agent.on_status.empty,'next');
});
