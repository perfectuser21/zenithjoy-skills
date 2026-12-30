import {readFileSync} from 'node:fs';
import assert from 'node:assert/strict';
import {test} from 'node:test';

test('中央管理流程引用的独立核验技能带有独立版本', () => {
  const source=readFileSync(new URL('../../run-verify/SKILL.md',import.meta.url),'utf8');
  const metadata=source.split('\n---\n')[0];
  assert.match(metadata,/^name: run-verify$/m);
  assert.match(metadata,/^metadata:\n  version: "\d+\.\d+\.\d+"$/m);
});
