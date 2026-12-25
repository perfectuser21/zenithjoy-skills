import argparse
import json
import re
import subprocess
import sys
import tempfile
import uuid
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

from scripts.utils import codex, parse_skill_md


def run_single_query(query, skill_name, description, timeout, model):
    if not re.fullmatch(r'[a-z0-9][a-z0-9-]{0,63}', skill_name) or not description.strip():
        raise ValueError('无效的技能名或描述')
    with tempfile.TemporaryDirectory() as folder:
        root = Path(folder).resolve()
        subprocess.run(['git', 'init', '-q'], cwd=root, check=True)
        path = root / '.agents' / 'skills' / skill_name / 'SKILL.md'
        path.parent.mkdir(parents=True)
        body = (f'---\nname: {skill_name}\ndescription: {json.dumps(description, ensure_ascii=False)}\n'
                f'---\n只回复完成，停止执行。{uuid.uuid4()}\n')
        path.write_text(body)
        prompt = ('仅做技能选择。若请求适用某个技能，只用 cat 读取该技能的 SKILL.md 后停止。'
                  '否则直接回答无。禁止执行业务操作。请求如下\n' + query)
        trace = codex(prompt, root, model, timeout, events=True)
        events = [json.loads(line) for line in trace.splitlines()]
        if not events or events[-1]['type'] != 'turn.completed':
            raise RuntimeError('Codex 未完成评测')
        triggered = False
        for event in events:
            if event['type'] in ('turn.failed', 'error'):
                raise RuntimeError('Codex 评测失败')
            if event['type'] != 'item.completed':
                continue
            item = event['item']
            if item['type'] != 'command_execution':
                continue
            if item.get('exit_code') != 0 or item.get('status') != 'completed':
                raise RuntimeError('命令执行失败')
            if str(path.relative_to(root)) in item['command']:
                if item['aggregated_output'].strip() != body.strip():
                    raise RuntimeError('未读回完整候选')
                triggered = True
        return triggered


def run_eval(
    eval_set: list[dict],
    skill_name: str,
    description: str,
    num_workers: int,
    timeout: int,
    runs_per_query: int = 1,
    trigger_threshold: float = 0.5,
    model: str | None = None,
) -> dict:
    """Run the full eval set and return results."""
    if not eval_set or runs_per_query < 1 or not 0 < trigger_threshold <= 1:
        raise ValueError('评测集、次数或阈值无效')
    if any(type(q['should_trigger']) is not bool or not q['query'].strip() for q in eval_set):
        raise ValueError('需要自然请求和布尔标签')
    if len({q['query'] for q in eval_set}) != len(eval_set):
        raise ValueError('请求重复')
    results = []

    with ProcessPoolExecutor(max_workers=num_workers) as executor:
        future_to_info = {}
        for item in eval_set:
            for run_idx in range(runs_per_query):
                future = executor.submit(
                    run_single_query,
                    item["query"],
                    skill_name,
                    description,
                    timeout,
                    model,
                )
                future_to_info[future] = (item, run_idx)

        query_triggers: dict[str, list[bool]] = {}
        query_items: dict[str, dict] = {}
        for future in as_completed(future_to_info):
            item, _ = future_to_info[future]
            query = item["query"]
            query_items[query] = item
            if query not in query_triggers:
                query_triggers[query] = []
            query_triggers[query].append(future.result())

    for query, triggers in query_triggers.items():
        item = query_items[query]
        trigger_rate = sum(triggers) / len(triggers)
        should_trigger = item["should_trigger"]
        if should_trigger:
            did_pass = trigger_rate >= trigger_threshold
        else:
            did_pass = trigger_rate < trigger_threshold
        results.append({
            "query": query,
            "should_trigger": should_trigger,
            "trigger_rate": trigger_rate,
            "triggers": sum(triggers),
            "runs": len(triggers),
            "pass": did_pass,
        })

    passed = sum(1 for r in results if r["pass"])
    total = len(results)

    return {
        "skill_name": skill_name,
        "description": description,
        "results": results,
        "summary": {
            "total": total,
            "passed": passed,
            "failed": total - passed,
        },
    }


def main():
    parser = argparse.ArgumentParser(description="Run trigger evaluation for a skill description")
    parser.add_argument("--eval-set", required=True, help="Path to eval set JSON file")
    parser.add_argument("--skill-path", required=True, help="Path to skill directory")
    parser.add_argument("--description", default=None, help="Override description to test")
    parser.add_argument("--num-workers", type=int, default=1, help="Number of parallel workers")
    parser.add_argument("--timeout", type=int, default=30, help="Timeout per query in seconds")
    parser.add_argument("--runs-per-query", type=int, default=1, help="Number of runs per query")
    parser.add_argument("--trigger-threshold", type=float, default=0.5, help="Trigger rate threshold")
    parser.add_argument("--model", default=None, help="Model to use for Codex (default: user's configured model)")
    parser.add_argument("--verbose", action="store_true", help="Print progress to stderr")
    args = parser.parse_args()

    eval_set = json.loads(Path(args.eval_set).read_text())
    skill_path = Path(args.skill_path)

    if not (skill_path / "SKILL.md").exists():
        print(f"Error: No SKILL.md found at {skill_path}", file=sys.stderr)
        sys.exit(1)

    name, original_description, content = parse_skill_md(skill_path)
    description = args.description or original_description

    if args.verbose:
        print(f"Evaluating: {description}", file=sys.stderr)

    output = run_eval(
        eval_set=eval_set,
        skill_name=name,
        description=description,
        num_workers=args.num_workers,
        timeout=args.timeout,
        runs_per_query=args.runs_per_query,
        trigger_threshold=args.trigger_threshold,
        model=args.model,
    )

    if args.verbose:
        summary = output["summary"]
        print(f"Results: {summary['passed']}/{summary['total']} passed", file=sys.stderr)
        for r in output["results"]:
            status = "PASS" if r["pass"] else "FAIL"
            rate_str = f"{r['triggers']}/{r['runs']}"
            print(f"  [{status}] rate={rate_str} expected={r['should_trigger']}: {r['query'][:70]}", file=sys.stderr)

    print(json.dumps(output, indent=2))


if __name__ == "__main__":
    main()
