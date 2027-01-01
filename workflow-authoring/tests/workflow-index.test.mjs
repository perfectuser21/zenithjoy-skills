import {test} from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync, readdirSync} from 'node:fs';
import {execFileSync} from 'node:child_process';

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
    ...indexes.map(url => url.pathname)], {cwd:root, stdio:'inherit'});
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
