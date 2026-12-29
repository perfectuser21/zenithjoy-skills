import {linkSync,lstatSync,mkdirSync,readFileSync,readdirSync,unlinkSync,writeFileSync} from 'node:fs';
import {randomUUID} from 'node:crypto';
import {join,resolve} from 'node:path';
import {isDeepStrictEqual as equal} from 'node:util';
import {digest,requireValue as check,text} from '../../activity-authoring/scripts/definition.mjs';

function entries(dir) {
  const stat = lstatSync(dir);
  check(stat.isDirectory() && stat.uid===process.getuid() && !(stat.mode & 0o022),'须使用当前账号独占写入的原单目录');
  return readdirSync(dir).filter(name=>/^003-\d+\.json$/.test(name));
}

// 同目录硬链接原子发布。并发评估只能提交一份，进程中断不留下阻塞恢复的锁。
function append(dir,index,row) {
  const temp = join(dir,'.003-'+randomUUID());
  writeFileSync(temp,JSON.stringify({row,sha256:digest(row)}),{mode:0o600,flag:'wx',flush:true});
  try {
    linkSync(temp,join(dir,'003-'+index+'.json'));
  } catch (error) {
    if (error.code==='EEXIST') throw new Error('原单已有新回执，请重新读回');
    throw error;
  } finally {
    unlinkSync(temp);
  }
}

function evidence(original) {
  return {original:resolve(original),original_sha256:process.env.CECELIA_VERIFIER_SHA256};
}

export function begin(dir,request,original,run) {
  const {data,...retry} = request;
  check(!Object.hasOwn(data,'baseline') && !Object.hasOwn(data,'change'),'须从改前评估建立恢复点');
  mkdirSync(dir,{recursive:true,mode:0o700});
  check(!entries(dir).length,'原单目录已有恢复点，请用 resume');
  const receipt = run(data);
  if (receipt.status==='ready_for_revision') {
    append(dir,0,{retry,requirements_sha256:process.env.CECELIA_REQUIREMENTS_SHA256,baseline:{...data,receipt},...evidence(original)});
  }
  return receipt;
}

export function recover(dir,id) {
  const count = entries(dir).length;
  check(count && text(id),'缺原单编号或恢复点');
  let baseline,retry,last,previous,requirements_sha256;
  const history = [];
  for (let i=0;i<count;i++) {
    const path = join(dir,'003-'+i+'.json');
    check(lstatSync(path).isFile(),'恢复记录不是普通文件');
    const {row,sha256} = JSON.parse(readFileSync(path,'utf8'));
    check(sha256===digest(row) && row.previous===previous,'恢复记录损坏或顺序不符');
    previous = sha256;
    if (i===0) {
      ({baseline,retry,requirements_sha256} = row);
      last = baseline.receipt;
      const {receipt,...initial} = baseline;
      check(initial.plan.id===id && receipt.evidence===digest(initial) && equal(retry,receipt.retry)
        && receipt.status==='ready_for_revision','原单或基线不符');
    } else {
      check(last.status!=='verified' && row.id===id,'原单不符或已核验');
      last = row.last;
    }
    history.push({original:row.original,original_sha256:row.original_sha256,status:last.status,
      challenge_input_sha256:last.challenge_input_sha256,
      at:last.at,pin:last.pin,runs:last.runs,evidence:last.evidence,refs:last.refs,change_ref:row.change_ref});
  }
  return {id,retry,baseline,last,history,previous,requirements_sha256};
}

// 补证可沿用当前候选。已经独立评出缺陷的每一版都须保留，不能被后续补证遮住。
function checkRevision(history,result) {
  if (result.status==='invalid') return;
  const used = new Set();
  for (const prior of history) {
    if (prior.status!=='findings') continue;
    check(result.change.at>prior.at && result.pin.version!==prior.pin.version &&
      result.pin.revision!==prior.pin.revision,'退修须在上次评估后提交不同版本和修订');
    check(!prior.challenge_input_sha256 || prior.challenge_input_sha256!==result.challenge_input_sha256,
      '退修须另选独立反例，旧例保留作回归');
    for (const ref of [prior.change_ref,...prior.refs,...prior.runs]) used.add(ref);
  }
  check([result.change.ref,...result.refs,...result.runs].every(ref=>!used.has(ref)),
    '退修不能复用历史修订、原件或运行编号');
}

export function resume(dir,state,request,original,run) {
  const {id,baseline,last,previous,history} = state;
  const {data,...retry} = request;
  check(last.status!=='verified','本单已核验，不能重复提交');
  check(equal(retry,state.retry) && equal(data.plan,baseline.plan),'恢复须沿用原单、场景、范围和目标');
  check(data.change && (data.baseline===undefined || equal(data.baseline,baseline)),'缺修订或替换了原基线');
  check(text(state.requirements_sha256) && process.env.CECELIA_REQUIREMENTS_SHA256===state.requirements_sha256,'原单冻结需求摘要不符');
  const result = run({...data,baseline});
  checkRevision(history,result);
  append(dir,history.length,{id,previous,last:result,change_ref:data.change.ref,...evidence(original)});
  return result;
}
