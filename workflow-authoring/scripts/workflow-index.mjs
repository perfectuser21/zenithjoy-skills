import {existsSync, readFileSync, realpathSync} from 'node:fs';

// 只检查主文。允许合同数据、冻结输入的只读摘要和既有回执解析器。
export function inspectIndex(markdown) {
  const lines = markdown.split(/\r?\n/);
  const issues = [];
  for (const [i,line] of lines.entries()) {
    let reason;
    if (/^\s*(?:`{3,}|~{3,})(?:bash|sh|zsh|python3?|node|javascript|js|ts|powershell)\b/i.test(line)) {
      if (/^\s*```sh\s*$/.test(line) && /^jq -ce .*\.input\.business/.test(lines[i+1])) continue;
      if (/^\s*```python workflow-receipt\s*$/.test(line)) continue;
      reason = '脚本实现移交对应活动';
    } else if (/\b(?:process\.(?:execPath|stdout\.write)|sys\.executable)\b/.test(line)) {
      reason = '解释器探针由执行者核实';
    } else if (/\badb\b.*\bshell\s+input\b|(?:双帧|截图|原图).{0,60}(?:单击|点击|安全内区|安全区)/u.test(line)) {
      reason = '设备动作和定位移交对应活动';
    }
    if (reason) issues.push({line:i+1, reason});
  }
  return {characters:[...markdown].length, issues};
}

if (import.meta.main ?? (process.argv[1] && existsSync(process.argv[1]) && realpathSync(process.argv[1]) === realpathSync(import.meta.filename))) {
  if (!process.argv[2]) throw Error('请提供 Workflow 主 SKILL.md');
  for (const file of process.argv.slice(2)) {
    const result = inspectIndex(readFileSync(file, 'utf8'));
    console.log(JSON.stringify({file,...result}));
    if (result.issues.length) process.exitCode = 1;
  }
}
