import {readFileSync} from 'node:fs';

const text = value => typeof value === 'string' && value.trim() !== '' && value.trim() === value;
const fields = (row, keys) => keys.every(key => text(row?.[key]));
const matches = (a, b, keys) => keys.every(key => a[key] === b[key]);
const pin = ['entry','version','revision'];
const binding = [...pin,'skill','workflow_id','activity_id'];
const modes = ['script','visual','ai','tool','mixed','orchestration'];
const self = {
  'workflow-authoring':'orchestration',
  'activity-authoring':'mixed',
  'workflow-improvement':'mixed'
};

function audit(data, checkSelf) {
  const gaps = [];
  function rows(key, id) {
    const input = data?.[key];
    if (!Array.isArray(input) || !input.length) {
      gaps.push(key+':缺清单');
      return [];
    }
    const seen = new Set();
    return input.filter((row,i) => {
      if (!text(row?.[id])) {
        gaps.push(key+'['+i+']:缺'+id);
        return false;
      }
      if (seen.has(row[id])) gaps.push(row[id]+':重复'+key);
      seen.add(row[id]);
      return true;
    });
  }
  if (data?.schema !== 1 || !fields(data?.sources,['registry','triggers','runs'])) gaps.push('缺格式或来源');
  const skills = rows('skills','id');
  const registry = rows('registry','skill');
  const triggers = rows('triggers','id');
  const runs = rows('runs','trigger');
  if (checkSelf) {
    for (const [id,mode] of Object.entries(self)) {
      const skill = skills.find(s => s.id === id);
      if (skill?.mode !== mode || skill.script !== 'package' || skill.role !== 'default' || skill.family !== id || skill.entry !== id+'/SKILL.md') gaps.push(id+':自检标签');
    }
  }
  for (const family of new Set(skills.map(s => s.family))) {
    const active = skills.filter(s => s.family === family && s.role !== 'retired');
    if (active.length && active.filter(s => s.role === 'default').length !== 1) gaps.push(family+':默认版本不唯一');
  }
  for (const s of skills) {
    const gap = reason => gaps.push(s.id+':'+reason);
    if (!fields(s,['family','responsibility','exclude','error','recovery'])) gap('职责或恢复');
    if (!modes.includes(s.mode) || !['package','shared','none'].includes(s.script)
      || (s.mode === 'script' && s.script === 'none')) gap('执行标签');
    if (!fields(s,pin) || !/^[a-f0-9]{40}$/.test(s.revision)) gap('入口或固定版本');
    if (s.role === 'default' ? s.scope !== undefined : (!['experiment','candidate','retired'].includes(s.role) || !text(s.scope))) gap('角色或范围');
    for (const key of ['normal','wrong','missing','boundary','exception','recovery']) {
      const value = s.eval?.[key];
      if (!text(value) && !(['boundary','exception','recovery'].includes(key) && text(value?.na))) gap('eval.'+key);
    }
    const reg = registry.find(r => r.skill === s.id);
    if (!reg || !fields(reg,binding) || !matches(reg,s,[...pin,'family','role','scope'])) gap('登记不符');
    const entries = triggers.filter(t => t.skill === s.id);
    if (s.script === 'none' && entries.some(t => t.kind === 'script_run')) gap('无脚本却触发脚本');
    if (s.role === 'default' && entries.length !== 1) gap('默认入口不唯一');
    if (s.role === 'retired' && entries.length) gap('退役仍触发');
    if (s.role !== 'retired' && !entries.length) gap('缺入口及实测');
  }
  for (const reg of registry) {
    if (!skills.some(s => s.id === reg.skill)) gaps.push(reg.skill+':缺标签');
  }
  for (const t of triggers) {
    const gap = reason => gaps.push(t.id+':'+reason);
    const reg = registry.find(r => r.skill === t.skill);
    if (!reg || !fields(t,binding) || !matches(t,reg,[...binding,'scope'])
      || !['script_run','workflow_run','activity_run'].includes(t.kind)) gap('无人管理');
    const run = runs.find(r => r.trigger === t.id);
    if (!run) {
      gap('缺回执');
      continue;
    }
    if (runs.some(r => r !== run && r.ref === run.ref)) gap('重复回执');
    if (!matches(run,t,[...binding,'scope','kind'])) gap('运行偏差');
    if (t.kind === 'script_run') {
      const receipt = run.activity_receipt;
      if (!fields(receipt,['ref','run','workflow_id','activity_id']) || receipt.run !== run.ref
        || !matches(receipt,run,['workflow_id','activity_id'])
        || [run.ref,run.readback].includes(receipt.ref)) gap('活动回执');
    }
    if (!fields(run,['actor','reader','ref','readback']) || run.actor === run.reader || run.ref === run.readback) gap('独立读回');
    if (!['isolated','production'].includes(run.environment) || run.status !== 'passed') gap('实测');
  }
  for (const run of runs) {
    if (!triggers.some(t => t.id === run.trigger)) gaps.push(run.trigger+':未知触发');
  }
  return gaps;
}

const [file, option, ...extra] = process.argv.slice(2);
let gaps;
try {
  const data = JSON.parse(readFileSync(file === '-' ? 0 : file, 'utf8'));
  gaps = audit(data, option === '--self');
  if (extra.length || (option !== undefined && option !== '--self')) gaps.push('未知参数');
} catch {
  gaps = ['无法读取 JSON'];
}
console.log(JSON.stringify({gaps, formal_release:false}));
process.exitCode = gaps.length ? 1 : 0;
