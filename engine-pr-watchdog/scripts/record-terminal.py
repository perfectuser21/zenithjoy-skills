#!/usr/bin/env python3
"""Verify the original candidate against GitHub before recording its terminal state."""
import argparse
import datetime
import importlib.util
import json
from pathlib import Path
import re
import subprocess
import sys
import urllib.error
import uuid


SKILL_VERSION = '3.5.4'


class Unknown(Exception):
    pass


def same_release(loaded):
    path = Path(loaded)
    if not path.is_absolute():
        raise Unknown('需要本次加载Skill的绝对路径')
    skill = path.resolve(strict=True)
    helper = skill.parent / 'scripts/record-terminal.py'
    parts = skill.read_text(encoding='utf-8').split('---', 2)
    if (skill.name != 'SKILL.md' or skill.parent.name != 'engine-pr-watchdog'
            or helper.resolve(strict=True) != helper or helper != Path(__file__).resolve(strict=True)
            or len(parts) != 3 or parts[0].strip()
            or re.findall(r'^name:\s*(.+?)\s*$', parts[1], re.M) != ['engine-pr-watchdog']
            or re.findall(r'^version:\s*(.+?)\s*$', parts[1], re.M) != [SKILL_VERSION]):
        raise Unknown('watchdog技能身份或版本不符')
    ship_skill = skill.parent.parent / 'engine-ship/SKILL.md'
    ship_helper = ship_skill.parent / 'scripts/record-candidate.py'
    if (ship_skill.resolve(strict=True) != ship_skill
            or ship_helper.resolve(strict=True) != ship_helper or not ship_helper.is_file()):
        raise Unknown('同release的engine-ship helper路径无效')
    spec = importlib.util.spec_from_file_location('engine_ship_candidate', ship_helper)
    module = importlib.util.module_from_spec(spec)
    sys.dont_write_bytecode = True
    spec.loader.exec_module(module)
    if getattr(module, 'STAGE_KEY', None) != 'coding_pathway_stage_verification':
        raise Unknown('同release的engine-ship helper不支持阶段凭证')
    return module, ship_skill


def marker(worktree, dev_mode):
    directory, path = Path(worktree), Path(dev_mode)
    if not directory.is_absolute() or not path.is_absolute() or path.is_symlink():
        raise Unknown('需要工作树和原Task标记的真实绝对路径')
    directory = directory.resolve(strict=True)
    if (path.resolve(strict=True).parent != directory or not path.is_file()
            or not re.fullmatch(r'\.dev-mode(?:\.[A-Za-z0-9_.-]+)?', path.name)):
        raise Unknown('Task标记不属于当前工作树')
    rows = re.findall(r'^task_id:[ \t]*(\S+)[ \t]*$', path.read_text(encoding='utf-8'), re.M)
    if len(rows) != 1 or str(uuid.UUID(rows[0])) != rows[0]:
        raise Unknown('原Task标记缺失或无效')
    return rows[0], directory


def verify_pr(ship, args, directory):
    if not ship.REPO.fullmatch(args.repo) or not ship.PR_NUMBER.fullmatch(args.pr):
        raise Unknown('需要明确仓库和PR号')
    pr = json.loads(ship.command(['gh', 'pr', 'view', args.pr, '--repo', args.repo,
        '--json', 'number,url,headRefOid,state,mergeCommit']))
    url = f'https://github.com/{args.repo}/pull/{args.pr}'
    if (not isinstance(pr, dict) or type(pr.get('number')) is not int or pr['number'] != int(args.pr)
            or pr.get('url') != url or pr.get('state') not in ('MERGED', 'CLOSED')
            or not isinstance(pr.get('headRefOid'), str) or not ship.REVISION.fullmatch(pr['headRefOid'])
            or ship.command(['git', '-C', str(directory), 'rev-parse', 'HEAD']) != pr['headRefOid']):
        raise Unknown('GitHub终态身份、PR head或工作树HEAD不符')
    commit = pr.get('mergeCommit')
    if pr['state'] == 'MERGED':
        if (not isinstance(commit, dict) or not isinstance(commit.get('oid'), str)
                or not ship.REVISION.fullmatch(commit['oid'])):
            raise Unknown('GitHub合并提交身份无效')
    elif commit is not None:
        raise Unknown('GitHub关闭状态与合并提交矛盾')
    return {'repo': args.repo, 'pr_number': int(args.pr), 'pr_url': url,
            'head_sha': pr['headRefOid']}, pr['state'], commit['oid'] if commit is not None else None


def read_candidate(ship, request, task_id, identity):
    task = request(task_id)
    result = task.get('result')
    candidate = result.get('ship_candidate') if isinstance(result, dict) else None
    expected = {**identity, 'task_id': task_id, 'schema_version': 1,
                'stage': 'candidate', 'pr_state': 'OPEN', 'merged': False}
    if (not isinstance(candidate, dict) or not ship.has_text(candidate.get('actor'))
            or not isinstance(candidate.get('evidence'), list)
            or any(candidate.get(key) != value for key, value in expected.items())
            or type(candidate.get('pr_number')) is not int
            or type(candidate.get('schema_version')) is not int or candidate.get('merged') is not False):
        raise Unknown('原Task候选与GitHub终态不匹配')
    ship.task_context(task, task_id, identity['repo'], candidate['actor'])
    return task, result, candidate


def record_full_proof(ship, request, task_id, identity, result, candidate, selection, stage_evidence, path):
    report = ship.facts_report(path)
    criteria = selection['acceptance']
    evidence = ship.merge_bindings(criteria, stage_evidence, ship.bound_evidence(report, criteria))
    proof = ship.coding_verification(ship.verification_receipt(task_id, selection, candidate, evidence))
    updated = {**candidate,
        'evidence': ship.candidate_evidence(candidate['evidence'], report['evidence'])}
    patch = {'ship_candidate': updated, ship.FULL_KEY: proof}
    request(task_id, {'result': patch})
    task, saved, saved_candidate = read_candidate(ship, request, task_id, identity)
    if (task.get('status') != 'in_progress' or saved_candidate != updated
            or saved.get(ship.FULL_KEY) != proof or ship.coding_selection(task) != selection
            or saved.get(ship.STAGE_KEY) != result.get(ship.STAGE_KEY)
            or ship.receipt_evidence(task_id, selection, saved_candidate, proof) is None):
        raise Unknown('完整验收凭证读回不一致')
    return saved, saved_candidate


def handoff(task_id, state, url):
    merged = state == 'MERGED'
    return {
        'schema_version': 1, 'task_id': task_id, 'initiative_id': None, 'journey_id': None,
        'title': 'PR 终态验真', 'verdict': 'PASS' if merged else 'FAIL',
        'done': ['已独立回读 PR 终态: ' + state],
        'not_done': [] if merged else ['PR 已关闭且未合并，未完成代码交付'],
        'next_steps': [{'kind': 'note', 'title': '完成，无下一步' if merged else 'PR 关闭未合并'}],
        'data_sources': [url], 'decision_refs': [], 'artifacts': {'pr_urls': [url], 'docs': []},
        'created_at': datetime.datetime.now(datetime.timezone.utc).isoformat(),
    }


def record_terminal(args, ship):
    task_id, directory = marker(args.worktree, args.dev_mode)
    identity, state, merge_sha = verify_pr(ship, args, directory)
    request = ship.brain_client(args.brain_url)
    task, result, candidate = read_candidate(ship, request, task_id, identity)
    selection = ship.coding_selection(task) if state == 'MERGED' else None
    complete = False
    pending = []
    if selection is not None:
        stored_stage = result.get(ship.STAGE_KEY)
        stage_evidence = ship.receipt_evidence(task_id, selection, candidate, stored_stage, staged=True)
        proof = result.get(ship.FULL_KEY)
        complete = ship.receipt_evidence(task_id, selection, candidate, proof) is not None
        if not complete and args.facts_file and task.get('status') == 'in_progress':
            result, candidate = record_full_proof(ship, request, task_id, identity, result,
                candidate, selection, stage_evidence or [], args.facts_file)
            complete = True
        if not complete:
            pending = stored_stage['pending_criteria'] if stage_evidence is not None else selection['acceptance']
    elif state == 'MERGED':
        pending = ['缺少原Task的 Poteto PLAY 和完整验收凭证']

    snapshot = {**identity, 'schema_version': 1, 'task_id': task_id, 'actor': candidate['actor'],
                'pr_state': state, 'merge_sha': merge_sha, 'pending_criteria': pending}
    target_status = 'completed' if complete else 'failed' if state == 'CLOSED' else 'in_progress'
    outcome = {'completed': 'MERGED_COMPLETED', 'failed': 'CLOSED_FAILED',
               'in_progress': 'MERGED_PENDING'}[target_status]
    if task.get('status') != 'in_progress':
        verdict = 'PASS' if complete else 'FAIL'
        saved_handoff = result.get('handoff')
        if (target_status == 'in_progress' or task.get('status') != target_status
                or result.get('ship_terminal') != snapshot or not isinstance(saved_handoff, dict)
                or saved_handoff.get('task_id') != task_id or saved_handoff.get('verdict') != verdict):
            raise Unknown('Task已离开运行状态且终态回执不符')
    elif target_status != 'in_progress' or result.get('ship_terminal') != snapshot:
        result_patch = {'ship_terminal': snapshot}
        patch = {'result': result_patch}
        if target_status != 'in_progress':
            merged = state == 'MERGED'
            result_patch.update({'actor': 'engine-pr-watchdog', 'merged': merged, 'closed': not merged,
                'pr_state': state, 'pr_url': identity['pr_url'],
                'handoff': handoff(task_id, state, identity['pr_url'])})
            patch['status'] = target_status
        request(task_id, patch)
        after, readback, current_candidate = read_candidate(ship, request, task_id, identity)
        unchanged_fields = ('coding_pathway_selection', ship.STAGE_KEY, ship.FULL_KEY)
        if (after.get('status') != target_status or current_candidate != candidate
                or any(readback.get(key) != value for key, value in result_patch.items())
                or any(readback.get(key) != result.get(key) for key in unchanged_fields)):
            raise Unknown('PR终态回执读回不一致')
    if target_status != 'in_progress' and (
            marker(args.worktree, args.dev_mode) != (task_id, directory)
            or ship.command(['git', '-C', str(directory), 'rev-parse', 'HEAD']) != identity['head_sha']):
        raise Unknown('读回后工作树身份已变化，未清理')
    return outcome


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('loaded-skill', 'repo', 'pr', 'worktree', 'dev-mode'):
        parser.add_argument('--' + name, required=True)
    parser.add_argument('--brain-url', default='http://localhost:5221')
    parser.add_argument('--facts-file')
    args = parser.parse_args()
    ship, ship_skill = same_release(args.loaded_skill)
    try:
        ship.loaded_source(str(ship_skill))
        print(record_terminal(args, ship))
    except ship.Unknown as error:
        raise Unknown from error


if __name__ == '__main__':
    try:
        main()
    except (Unknown, OSError, ValueError, TypeError, subprocess.SubprocessError, urllib.error.URLError):
        print('CI_UNKNOWN: PR终态或原Task回执未确认，保留工作树', file=sys.stderr)
        sys.exit(12)
