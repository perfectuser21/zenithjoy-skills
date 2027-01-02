import {basename, dirname, join} from 'node:path';
import {existsSync, readFileSync, realpathSync, statSync} from 'node:fs';

// 只检查主文。允许合同数据、冻结输入的只读摘要，回执解析器随引用冻结。
export function inspectIndex(markdown, directory) {
  const header = markdown.split(/\r?\n---\r?\n/,1)[0];
  const declared = [...header.matchAll(/^    - (\S+)\s*$/gm)].map(m=>m[1]);
  const lines = markdown.split(/\r?\n/);
  const issues = [];
  for (const [i,line] of lines.entries()) {
    if (directory && /^  support_files:/m.test(header)) {
      for (const [,ref] of line.matchAll(/\]\((references\/[^)#]+)(?:#[^)]*)?\)/g)) {
        const file = join(directory,ref);
        const frozen = declared.some(path=>path.endsWith('/'+basename(directory)+'/'+ref));
        let available = false;
        try {
          const stat = statSync(file);
          available = stat.isFile() && stat.size > 0 && realpathSync(file) === file;
        } catch { /* 缺失与断链都不能提供交接资料 */ }
        if (!frozen || !available || ref.split('/').includes('..')) {
          issues.push({line:i+1, reason:'交接资料缺失或未随本方法冻结 '+ref});
        }
      }
    }
    let reason;
    if (/^\s*(?:`{3,}|~{3,})(?:bash|sh|zsh|python3?|node|javascript|js|ts|powershell)\b/i.test(line)) {
      if (/^\s*```sh\s*$/.test(line) && /^jq -ce .*\.input\.business/.test(lines[i+1])) continue;
      reason = /workflow-receipt/.test(line) ? '回执组装移至工作流按需引用' : '脚本实现移交对应活动';
    } else if (/\b(?:process\.(?:execPath|stdout\.write)|sys\.executable)\b/.test(line)) {
      reason = '解释器探针由执行者核实';
    } else if (/\badb\b.*\bshell\s+input\b|(?:双帧|截图|原图).{0,60}(?:单击|点击|安全内区|安全区)/u.test(line)) {
      reason = '设备动作和定位移交对应活动';
    }
    if (reason) issues.push({line:i+1, reason});
  }
  return {characters:[...markdown].length, issues};
}

function inspectBranches({run:{contract},profile}) {
  const steps = [...contract.activities].sort((a,b)=>a.order-b.order);
  const checks = profile.verification_plan?.instances ?? [];
  const empty_stops = [];
  for (const [i,step] of steps.entries()) {
    const routes = step.runtime?.on_status ?? step.on_status ?? contract.on_status;
    if (routes?.empty !== 'stop') continue;
    const rest = steps.slice(i+1);
    const end = rest.findIndex(a=>a.runtime?.phase==='finalize');
    const skipped = rest.slice(0,end<0 ? rest.length : end).map(a=>a.key);
    const needs = (check,key)=>check.after===key || check.scope?.includes(key);
    const missing = skipped.filter(key=>checks.some(check=>needs(check,key)));
    if (missing.length) empty_stops.push({after:step.key,missing,
      instances:checks.filter(check=>missing.some(key=>needs(check,key))).map(check=>check.key)});
  }
  return {workflow:contract.workflow,empty_stops};
}

if (import.meta.main ?? (process.argv[1] && existsSync(process.argv[1]) && realpathSync(process.argv[1]) === realpathSync(import.meta.filename))) {
  if (process.argv[2]==='--branches') {
    console.log(JSON.stringify(inspectBranches(JSON.parse(readFileSync(process.argv[3],'utf8')))));
    process.exit(0);
  }
  if (!process.argv[2]) throw Error('请提供 Workflow 主 SKILL.md');
  for (const file of process.argv.slice(2)) {
    const result = inspectIndex(readFileSync(file, 'utf8'), dirname(realpathSync(file)));
    console.log(JSON.stringify({file,...result}));
    if (result.issues.length) process.exitCode = 1;
  }
}
