import test from 'node:test';
import assert from 'node:assert/strict';
import { spawnSync } from 'node:child_process';
import { mkdirSync, mkdtempSync, readFileSync, rmSync, symlinkSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join, resolve } from 'node:path';
import { pathToFileURL } from 'node:url';

const source = resolve(import.meta.dirname, '../..');
const author = 'workflow-authoring';
const activity = 'activity-authoring';
const improve = 'workflow-improvement';
const verify = 'workflow-verification';

test('安装链接执行管理入口并交付实际结果', t => {
  const home = mkdtempSync(join(tmpdir(), '管理技能 #'));
  t.after(() => rmSync(home, {recursive:true, force:true}));
  const root = join(home, '.agents/skills');
  mkdirSync(root, {recursive:true});
  for (const name of [author, activity, improve, verify]) {
    symlinkSync(join(source, name), join(root, name), 'dir');
  }
  function run(args, status = 0, input) {
    const result = spawnSync(process.execPath, args, {cwd:home, env:{HOME:home}, encoding:'utf8', input});
    assert.equal(result.status, status, [args[0], result.error, result.stderr, result.stdout].join(' '));
    return result;
  }
  function json(file, ...args) {
    const {stdout} = run([join(root, file), ...args]);
    assert.ok(stdout.trim(), file);
    return JSON.parse(stdout);
  }

  const audit = run([join(root,author,'scripts/audit.mjs'),join(root,author,'tests/audit.json')],1);
  assert.ok(JSON.parse(audit.stdout).gaps.includes('daily:缺整单成本'));
  const example = author + '/tests/example.mjs';
  const compose = author + '/scripts/compose.mjs';
  const client = author + '/scripts/client.mjs';
  const self = author + '/scripts/self-definition.mjs';
  const local = author + '/tests/local.mjs';
  const check = activity + '/scripts/activity.mjs';
  const definition = verify + '/scripts/local.mjs';
  const uuid = '12345678-1234-1234-1234-123456789abc';
  const revision = 'a'.repeat(40);
  run([join(root, example), home]);
  assert.equal(JSON.parse(readFileSync(join(home, 'spec.json'))).key, 'trim');
  const files = ['state.json', 'plan.json', 'packages.json'];
  assert.equal(json(compose, 'compose', ...files).definition.key, 'normalize');
  assert.equal(json(compose, 'replay', ...files, 'trial.json', 'originals.json').verdict, 'PASS');
  assert.equal(json(local).verdict, 'PASS');
  assert.equal(json(self, '--capability-id', uuid, '--skill-id', uuid, '--revision', revision).source.revision, revision);
  assert.match(run([join(root, client), 'invalid'], 1).stderr, /命令/);
  assert.equal(json(check, 'verify', 'spec.json', 'suite.json', 'runs.json').activity.key, 'trim');
  assert.equal(json(improve + '/scripts/local.mjs', 'blind', join(root, improve, 'examples/request.json'),
    join(root, improve, 'examples/originals.json')).originals_checked, true);
  assert.equal(json(definition, 'definition', uuid, revision, '设计者', '目录/1').key, 'verification');
  assert.equal(JSON.parse(run([join(root, definition), 'definition'], 1).stdout).verdict, 'UNKNOWN');

  const preserved = run(['--preserve-symlinks-main', join(root, definition), 'definition', uuid, revision, '设计者', '目录/1']);
  assert.equal(JSON.parse(preserved.stdout).key, 'verification');

  const imports = [example, compose, local, client, self, check, definition]
    .map(file => 'import ' + JSON.stringify(pathToFileURL(join(root, file)).href)).join(';');
  for (const args of [['-'], ['-e', imports], ['-e', imports, 'missing']]) {
    assert.equal(run(['--input-type=module', ...args], 0, imports).stdout, '');
  }
});
