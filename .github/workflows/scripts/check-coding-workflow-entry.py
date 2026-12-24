#!/usr/bin/env python3
"""当前 /dev 有头交付入口与已退役自动编排的边界合同。"""
import json
from pathlib import Path
import re
import sys

from archived_skill_source import resolve_skill_source

ROOT = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parents[3]


def requests(text):
    # /dev 的双引号 shell 模板转回 JSON；仅检查点火示例，不匹配历史叙述。
    text = text.replace('\\"', '"')
    return [json.loads(value) for value in re.findall(r"(?:-d|--data(?:-raw)?)\s+[\"']\s*(\{.*?\})\s*[\"']", text, re.S)]


failures = []


def check(name, run):
    try:
        run()
        print(f"✅ {name}")
    except (AssertionError, IndexError, ValueError) as error:
        failures.append(name)
        print(f"❌ {name}: {error}")


def current_dev():
    text = (ROOT / 'dev/SKILL.md').read_text().split('---', 2)[2]
    blocks = re.findall(r'(?m)^[ \t]*(```|~~~)[ \t]*([\w-]*)[^\n]*\n(.*?)^[ \t]*\1[ \t]*$', text, re.S)
    assert '三条执行路径' not in text
    for field in ('codex_dev', 'coding_pathway_selection', 'source_revision', 'playbook',
                  'intent', 'acceptance', 'actor', 'ship_candidate'):
        assert re.search(rf'\b{field}\b', text, re.ASCII), f'缺少原单字段 {field}'
    assert re.search(r'read-poteto-play\.sh\s+--mode\b', text), '缺少 Poteto Mode 读取命令'

    headed = []
    for _, language, block in blocks:
        assert 'coding_workflow' not in block and 'coding-workflow/new-task.mjs' not in block, '当前命令仍调用退役自主编码'
        if language not in ('bash', 'sh', 'shell'):
            continue
        commands = re.sub(r'(?m)^[ \t]*#.*$', '', block).replace('\\\n', ' ')
        if re.search(r'\bcurl\b.*/api/brain/tasks(?:[\s"\']|$)', commands):
            headed.extend((row, commands) for row in requests(commands) if row.get('task_type') == 'dev')
    assert len(headed) == 1, '须有唯一的有头建单命令'
    task, commands = headed[0]
    assert re.search(r'\bcurl\b.*/api/brain/tasks/\$\{?\w+\}?/claim\b', commands), '缺少原单认领命令'
    payload = task.get('payload')
    assert isinstance(payload, dict) and payload.get('headed_manual') == 'true', '有头任务须设置 headed_manual'


check('dev：有头接力与普通编码Agent入口', current_dev)
# line-strategist 已归档，仅作为历史保留，不再要求新入口复活旧runner。


def retired(name):
    text = resolve_skill_source(ROOT, name + '/SKILL.md').read_text()
    front, body = text[4:].split('\n---\n', 1)
    description = re.search(r'description:\s*[|>]?\s*\n?\s*(.*)', front).group(1)
    assert description.startswith('【已废弃'), 'description 首行缺废弃标注'
    first = body.strip().splitlines()[0]
    assert first.startswith('> **已废弃') and 'coding_workflow' in first


for name in ('harness-controller', 'harness-planner', 'harness-contract-proposer',
             'harness-contract-reviewer', 'harness-generator', 'harness-evaluator', 'harness-report'):
    check(f'{name}：入口停止点火', lambda name=name: retired(name))

sys.exit(bool(failures))
