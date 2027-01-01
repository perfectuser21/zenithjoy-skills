import {createHash} from 'node:crypto';
import {closeSync,constants,fstatSync,lstatSync,openSync,readdirSync,readFileSync,realpathSync} from 'node:fs';
import {constants as os} from 'node:os';
import {join} from 'node:path';

const sha = bytes => createHash('sha256').update(bytes).digest('hex');
const digest = value => typeof value === 'string' && /^[0-9a-f]{64}$/.test(value);
const privateMode = stat => stat.uid === process.getuid() && !(stat.mode & 0o077);
const prefix = '.native-action-';

function check(ok) {
  if (!ok) throw new Error('原生动作账不完整或身份冲突');
}

function directory(path) {
  const stat = lstatSync(path,{throwIfNoEntry:false});
  if (!stat) return false;
  check(stat.isDirectory());
  return true;
}

function bytes(path,limit=4096) {
  check(realpathSync(path) === path);
  const fd = openSync(path,constants.O_RDONLY | constants.O_NONBLOCK | constants.O_NOFOLLOW);
  try {
    const stat = fstatSync(fd);
    check(stat.isFile() && stat.size <= limit && stat.nlink === 1 && privateMode(stat));
    return readFileSync(fd);
  } finally {
    closeSync(fd);
  }
}

function diagnostic(raw) {
  if (!raw) return {diagnostic:'missing'};
  const {kind,exit_code,signal} = JSON.parse(raw);
  const event = kind === 'exit' ? {kind,exit_code} : kind === 'signal' ? {kind,signal} : {kind};
  check(raw.equals(Buffer.from(JSON.stringify(event))));
  if (kind === 'exit') {
    check(Number.isSafeInteger(exit_code) && exit_code !== 0);
    return {diagnostic:kind,exit_code};
  }
  if (kind === 'signal') check(typeof signal === 'string' && (signal === 'unknown' || Object.hasOwn(os.signals,signal)));
  else check(kind === 'timeout' || kind === 'spawn_error');
  return {diagnostic:kind};
}

// 与宿主 native-action/v1 一样，成功回执必须逐字节对应同一次认领。脚本退出不证明业务结果。
export function actionLedger(dir,{task_id,run_id}) {
  const agent = join(realpathSync(dir),'workflow-agent');
  const workspace = join(agent,'workspace');
  if (!directory(agent) || !directory(workspace)) return null;
  const names = readdirSync(workspace).filter(name=>name.startsWith(prefix)).sort();
  if (!names.length) return null;
  const input = bytes(join(agent,'frozen','workflow-run-input.json'),4*1024*1024);
  const frozen = JSON.parse(input);
  check(frozen.task_id === task_id && frozen.run_id === run_id);
  const scope = sha(JSON.stringify([workspace,sha(input)]));
  const pending = [];
  const hashes = names.map(name=>{
    const path = join(workspace,name);
    const stat = lstatSync(path);
    check(stat.isDirectory() && privateMode(stat));
    const claim = bytes(join(path,'claim.json'));
    const {key,script_sha256,invocation_sha256} = JSON.parse(claim);
    check(typeof key === 'string' && /^[a-zA-Z0-9][a-zA-Z0-9_.:-]{0,127}$/.test(key) &&
      name === prefix+sha(key) && digest(script_sha256) && digest(invocation_sha256));
    const request = {protocol:'native-action/v1',task_id,run_id,scope,key,script_sha256,invocation_sha256};
    check(claim.equals(Buffer.from(JSON.stringify(request))));
    const files = readdirSync(path);
    const claim_sha256 = sha(claim);
    if (files.includes('receipt.json')) {
      const receipt = bytes(join(path,'receipt.json'));
      check(!files.includes('diagnostic.json') &&
        receipt.equals(Buffer.from(JSON.stringify({...request,status:'succeeded',exit_code:0}))));
      return [claim_sha256,sha(receipt),null];
    }
    const raw = files.includes('diagnostic.json') ? bytes(join(path,'diagnostic.json')) : null;
    pending.push({claim_sha256,...diagnostic(raw)});
    return [claim_sha256,null,raw && sha(raw)];
  });
  return {claimed:names.length,succeeded:names.length-pending.length,pending,sha256:sha(JSON.stringify(hashes))};
}
