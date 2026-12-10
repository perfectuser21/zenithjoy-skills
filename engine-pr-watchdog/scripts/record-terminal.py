#!/usr/bin/env python3
"""Verify the original candidate against GitHub before recording its terminal state."""
import argparse
import datetime
import importlib.util
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import urllib.error
import uuid


SKILL_VERSION = '4.0.3'
WORKSPACE_REPO = 'perfectuser21/zenithjoy-workspace'
PRODUCT_CHECKOUTS = {
    WORKSPACE_REPO: ('workspace-managed', 'main'),
    'perfectuser21/zenithjoy-toonflow': ('toonflow-managed', 'master'),
}
PR_DETAILS = 'isCrossRepository,isDraft,headRefName,baseRefName,baseRefOid,reviewDecision,statusCheckRollup'
TOONFLOW_DETAILS = 'autoMergeRequest'
TOONFLOW_SCOPE = 'toonflow_managed_coding'
INDEPENDENT_CONTEXT = 'poteto/independent-e2e-v1'
# The ordinary legacy handoff types below are non-coding in Brain's task-type
# registry. Unrecognized types still require explicit completion evidence.
LEGACY_NON_CODING = ('research', 'talk', 'data', 'qa', 'audit', 'review',
                     'explore', 'knowledge', 'code_review', 'pr_review')
NON_CODING_WORK_KINDS = (None, 'research', 'coding_review', 'operations')


class Unknown(Exception):
    pass


class ToonflowCIFailed(Exception):
    pass


class ToonflowQAFailed(Exception):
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


def verify_pr(ship, args, directory, *, allow_open=False):
    if not ship.REPO.fullmatch(args.repo) or not ship.PR_NUMBER.fullmatch(args.pr):
        raise Unknown('需要明确仓库和PR号')
    fields = 'number,url,headRefOid,state,mergeCommit,' + PR_DETAILS
    if args.repo == ship.TOONFLOW_REPO:
        fields += ',' + TOONFLOW_DETAILS
    pr = json.loads(ship.command(['gh', 'pr', 'view', args.pr, '--repo', args.repo, '--json', fields]))
    url = f'https://github.com/{args.repo}/pull/{args.pr}'
    states = ('OPEN', 'MERGED', 'CLOSED') if allow_open else ('MERGED', 'CLOSED')
    if (not isinstance(pr, dict) or type(pr.get('number')) is not int or pr['number'] != int(args.pr)
            or pr.get('url') != url or pr.get('state') not in states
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
            'head_sha': pr['headRefOid']}, pr['state'], commit['oid'] if commit is not None else None, pr


def read_candidate(ship, request, task_id, identity, *, terminal_status, task=None):
    if task is None:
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
    selection = ship.task_context(task, task_id, identity['repo'], candidate['actor'],
                                  terminal_status=terminal_status)
    return task, result, candidate, selection


def is_managed_toonflow(task):
    scope = (task.get('payload') or {}).get('map_scope')
    return task.get('task_type') == 'codex_dev' or (isinstance(scope, list) and TOONFLOW_SCOPE in scope)


def toonflow_checks(pr):
    checks = pr.get('statusCheckRollup')
    if not isinstance(checks, list) or any(not isinstance(check, dict) for check in checks):
        raise Unknown('Toonflow 检查读回异常')
    regression = [check for check in checks if check.get('__typename') == 'CheckRun'
                  and check.get('name') == 'Toonflow PR regression' and check.get('workflowName') == 'Server build']
    signatures = [check for check in checks if check.get('context') == INDEPENDENT_CONTEXT]
    if len(regression) > 1 or len(signatures) > 1 or (signatures and signatures[0].get('__typename') != 'StatusContext'):
        raise Unknown('Toonflow 检查来源不唯一')
    return (regression[0] if regression else {}, signatures[0].get('state') if signatures else None)


def toonflow_seal_matches(ship, task, identity):
    result = task['result']
    payload = task['payload']
    seal, proof = result.get('toonflow_coding_qa_verified'), result.get('independent_e2e')
    signature = proof.get('signature') if isinstance(proof, dict) else None
    run_id = payload.get('current_run_id')
    if not ship.has_text(signature) or not isinstance(run_id, str) or str(uuid.UUID(run_id)) != run_id:
        return False
    expected = {'task_id': task['id'], 'repo': identity['repo'], 'pr_url': identity['pr_url'],
                'base': payload['base_sha'], 'head': identity['head_sha'], 'run_id': run_id, 'signature': signature}
    return isinstance(seal, dict) and all(seal.get(key) == value for key, value in expected.items())


def is_registered_coding(task):
    return (task.get('task_type') == 'codex_dev'
            and (task.get('payload') or {}).get('registered_coding') is True)


def is_uuid(value):
    try:
        return isinstance(value, str) and str(uuid.UUID(value)) == value
    except (AttributeError, TypeError, ValueError):
        return False


def registered_seal_matches(ship, task, identity):
    result = task.get('result') or {}
    payload = task.get('payload') or {}
    seal, proof = result.get('registered_coding_qa_verified'), result.get('independent_e2e')
    signature = proof.get('signature') if isinstance(proof, dict) else None
    run_id = payload.get('current_run_id')
    if not ship.has_text(signature) or not is_uuid(run_id):
        return False
    expected = {'task_id': task['id'], 'repo': identity['repo'], 'pr_url': identity['pr_url'],
                'base': payload.get('base_sha'), 'head': identity['head_sha'],
                'run_id': run_id, 'signature': signature}
    return isinstance(seal, dict) and all(seal.get(key) == value for key, value in expected.items())


def registered_pr_ready(ship, task, identity, pr):
    checks = pr.get('statusCheckRollup')
    if (pr.get('baseRefOid') != (task.get('payload') or {}).get('base_sha')
            or pr.get('reviewDecision') not in (None, '', 'APPROVED')
            or not isinstance(checks, list)):
        return False
    from registered_check_policy import no_required_checks, only_qa_context
    if only_qa_context(checks):
        payload=task['payload']
        if (not is_registered_coding(task) or not registered_seal_matches(ship,task,identity)
                or payload.get('base_repo')!=identity['repo'] or payload.get('base_ref')!='refs/heads/'+pr['baseRefName']
                or payload.get('branch')!=pr['headRefName']):
            return False
        try:
            return no_required_checks(ship.command,identity['repo'],pr)
        except ship.Unknown:
            return False
    for check in checks:
        if not isinstance(check, dict):
            return False
        if check.get('__typename') == 'CheckRun':
            if (check.get('status') != 'COMPLETED'
                    or check.get('conclusion') not in ('SUCCESS', 'NEUTRAL', 'SKIPPED')):
                return False
        elif check.get('__typename') == 'StatusContext':
            if check.get('state') != 'SUCCESS':
                return False
        else:
            return False
    return True


def assert_toonflow_pr(ship, task, pr):
    if (not ship.toonflow_dispatch_allowed(task, pr) or pr.get('isCrossRepository') is not False
            or pr.get('isDraft') is not False or 'autoMergeRequest' not in pr
            or pr['autoMergeRequest'] is not None):
        raise Unknown('Toonflow 原任务范围、同仓 PR 或自动合并预约不匹配')


def assert_toonflow_merge(ship, task, identity, pr):
    regression, signature = toonflow_checks(pr)
    if (signature != 'SUCCESS' or not toonflow_seal_matches(ship, task, identity)
            or (regression.get('status'), regression.get('conclusion')) != ('COMPLETED', 'SUCCESS')):
        raise Unknown('Toonflow 合并终态缺少同一原候选的独立验签或回归证据')


def observe_toonflow(args, ship):
    if args.repo != ship.TOONFLOW_REPO or not ship.PR_NUMBER.fullmatch(args.pr):
        raise Unknown('Toonflow 观察需要精确仓库与 PR')
    task_id, directory = marker(args.worktree, args.dev_mode)
    request = ship.brain_client(args.brain_url)
    task = request(task_id)
    if task.get('id') != task_id or not isinstance(task.get('payload'), (dict, type(None))):
        raise Unknown('Toonflow 原任务身份无法确认')
    identity, state, _, pr = verify_pr(ship, args, directory, allow_open=True)
    if args.expected_head and identity['head_sha'] != args.expected_head:
        raise Unknown('Toonflow 观察的 HEAD 与预期候选不符')
    status = {'MERGED': 'completed', 'CLOSED': 'failed'}.get(state)
    task, _, _, _ = read_candidate(ship, request, task_id, identity, terminal_status=status, task=task)
    if not is_managed_toonflow(task):
        return 'LEGACY'
    assert_toonflow_pr(ship, task, pr)
    if state == 'MERGED':
        assert_toonflow_merge(ship, task, identity, pr)
        return 'TOONFLOW_TERMINAL'
    if state == 'CLOSED':
        return 'TOONFLOW_TERMINAL'
    if task.get('status') != 'in_progress' or pr.get('baseRefOid') != task['payload']['base_sha']:
        raise Unknown('Toonflow 原任务状态或 master 基线变化')
    regression, signature = toonflow_checks(pr)
    if regression.get('status') == 'COMPLETED':
        if regression.get('conclusion') in ('FAILURE', 'CANCELLED', 'TIMED_OUT', 'ACTION_REQUIRED', 'STARTUP_FAILURE', 'STALE'):
            raise ToonflowCIFailed
        if regression.get('conclusion') != 'SUCCESS':
            raise Unknown('Toonflow PR regression 无通过证据')
    else:
        return 'TOONFLOW_WAITING_CI'
    if signature in ('FAILURE', 'ERROR'):
        raise ToonflowQAFailed
    if signature != 'SUCCESS' or not toonflow_seal_matches(ship, task, identity):
        return 'TOONFLOW_WAITING_SIGNATURE'
    return 'TOONFLOW_WAITING_MERGE'


def record_full_proof(ship, request, task_id, identity, result, candidate, selection, stage_evidence, path):
    report = ship.facts_report(path)
    criteria = selection['acceptance']
    evidence = ship.merge_bindings(criteria, stage_evidence, ship.bound_evidence(report, criteria))
    proof = ship.coding_verification(ship.verification_receipt(task_id, selection, candidate, evidence))
    updated = {**candidate,
        'evidence': ship.candidate_evidence(candidate['evidence'], report['evidence'])}
    patch = {'ship_candidate': updated, ship.FULL_KEY: proof}
    request(task_id, {'result': patch})
    task, saved, saved_candidate, _ = read_candidate(ship, request, task_id, identity,
                                                    terminal_status='completed')
    if (task.get('status') not in ('in_progress', 'completed') or saved_candidate != updated
            or saved.get(ship.FULL_KEY) != proof or saved.get(ship.SELECTION_KEY) != result.get(ship.SELECTION_KEY)
            or saved.get(ship.STAGE_KEY) != result.get(ship.STAGE_KEY)
            or ship.receipt_evidence(task_id, selection, saved_candidate, proof) is None):
        raise Unknown('完整验收凭证读回不一致')
    return task, saved, saved_candidate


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


def terminal_patch(task, result, snapshot, target_status):
    saved_terminal = result.get('ship_terminal')
    if saved_terminal is not None and (not isinstance(saved_terminal, dict)
            or any(saved_terminal.get(key) != value for key, value in snapshot.items()
                   if key != 'pending_criteria')):
        raise Unknown('已有终态回执与原候选身份不符')
    fields = {'ship_terminal': snapshot} if saved_terminal != snapshot else {}
    patch = {'result': fields}
    status = task.get('status')
    task_id, state, url = snapshot['task_id'], snapshot['pr_state'], snapshot['pr_url']
    if status == 'in_progress':
        if target_status != 'in_progress':
            merged = state == 'MERGED'
            fields.update({'actor': 'engine-pr-watchdog', 'merged': merged, 'closed': not merged,
                'pr_state': state, 'pr_url': url, 'handoff': handoff(task_id, state, url)})
            patch['status'] = target_status
        return patch
    if status != target_status:
        raise Unknown('Task已离开运行状态且终态不符')
    saved_handoff = result.get('handoff')
    if target_status == 'failed' and (saved_terminal != snapshot or saved_handoff is None):
        raise Unknown('原失败Task缺少确认的终态回执')
    if saved_handoff is None:
        fields['handoff'] = handoff(task_id, state, url)
    else:
        verdict = 'PASS' if target_status == 'completed' else 'FAIL'
        if (not isinstance(saved_handoff, dict) or saved_handoff.get('schema_version') != 1
                or saved_handoff.get('task_id') != task_id or saved_handoff.get('verdict') != verdict):
            raise Unknown('原Task已保存的handoff与确认的终态不符')
        artifacts = saved_handoff.get('artifacts')
        urls = artifacts.get('pr_urls') if isinstance(artifacts, dict) else None
        if urls is not None and (not isinstance(urls, list) or (urls and url not in urls)):
            raise Unknown('原Task已保存的handoff与本PR不符')
    return patch


def managed_clone_root(repo, task, task_id, directory):
    product = PRODUCT_CHECKOUTS.get(repo)
    root = Path(os.environ.get('WORKTREE_BASE', ''))
    git_dir = directory / '.git'
    payload = task.get('payload') or {}
    if not root.is_absolute() or directory.name != 'repository' or git_dir.is_symlink() or not git_dir.is_dir():
        return None
    if product is not None:
        valid = (root.resolve() == directory.parent and directory.parent.name == task_id
                 and directory.parent.parent.name == product[0])
    else:
        run_id = payload.get('current_run_id')
        parts = repo.split('/')
        valid = (is_registered_coding(task) and len(parts) == 2
                 and is_uuid(run_id)
                 and root.resolve() == directory.parents[4]
                 and directory.parent.name == run_id and directory.parents[1].name == task_id
                 and directory.parents[2].name == parts[1] and directory.parents[3].name == parts[0]
                 and directory.parents[4].name == 'registered-products')
    owned = (directory.parent, directory, git_dir)
    return True if valid and all(path.stat().st_uid == os.geteuid() for path in owned) else None


def github_default_branch(ship, repo):
    metadata = json.loads(ship.command(['gh', 'api', f'repos/{repo}']))
    branch = metadata.get('default_branch') if isinstance(metadata, dict) else None
    if not isinstance(branch, str) or not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9._/-]{0,254}', branch):
        raise Unknown('GitHub 默认分支无法确认')
    return branch


def retire_managed_branch(ship, task, snapshot, pr, directory, default_branch):
    repo = snapshot['repo']
    payload = task.get('payload') or {}
    branch = payload.get('branch')
    if (task.get('task_type') != 'codex_dev' or payload.get('work_kind') != 'coding_mutation'
            or payload.get('base_repo', payload.get('repo')) not in (repo, repo.split('/')[1], f'https://github.com/{repo}')
            or not isinstance(branch, str) or not re.fullmatch(r'cp-[A-Za-z0-9_-]{1,120}', branch)
            or pr.get('headRefName') != branch or pr.get('baseRefName') != default_branch
            or pr.get('isCrossRepository') is not False or pr.get('isDraft') is not False):
        return False

    git = ['git', '-C', str(directory)]
    origin = ship.command(git + ['config', '--local', '--get-all', 'remote.origin.url'])
    checkouts = [line for line in ship.command(git + ['worktree', 'list', '--porcelain']).splitlines()
                 if line.startswith('worktree ')]
    if (origin not in (f'https://github.com/{repo}', f'https://github.com/{repo}.git', f'git@github.com:{repo}.git')
            or ship.command(git + ['rev-parse', '--show-toplevel']) != str(directory)
            or ship.command(git + ['rev-parse', '--path-format=absolute', '--git-common-dir']) != str(directory / '.git')
            or checkouts != [f'worktree {directory}']
            or ship.command(git + ['status', '--porcelain', '--untracked-files=all'])):
        return False

    head = snapshot['head_sha']
    merge = snapshot['merge_sha']
    ref = f'refs/heads/{branch}'
    current = ship.command(git + ['branch', '--show-current'])
    ref_value = ship.command(git + ['for-each-ref', '--format=%(objectname) %(symref)', ref])
    if not current and not ref_value:
        return True
    if current not in ('', branch) or ref_value != head:
        return False
    git_dir = directory / '.git'
    if any((git_dir / state).exists() for state in ('rebase-apply', 'rebase-merge', 'sequencer',
                                                   'MERGE_HEAD', 'CHERRY_PICK_HEAD', 'REVERT_HEAD', 'BISECT_START')):
        return False

    commit = json.loads(ship.command(['gh', 'api', f'repos/{repo}/git/commits/{merge}']))
    tree = ship.command(git + ['rev-parse', f'{head}^{{tree}}'])
    if commit.get('sha') != merge or (commit.get('tree') or {}).get('sha') != tree:
        return False
    if current:
        subprocess.run(git + ['-c', 'core.hooksPath=/dev/null', 'switch', '--detach', head],
                       check=True, capture_output=True, timeout=10)
    if (ship.command(git + ['branch', '--show-current'])
            or ship.command(git + ['rev-parse', 'HEAD']) != head):
        return False
    transaction = f'option no-deref\nverify HEAD {head}\noption no-deref\ndelete {ref} {head}\n'
    subprocess.run(git + ['update-ref', '--stdin'], input=transaction, text=True,
                   check=True, capture_output=True, timeout=10)
    return not ship.command(git + ['for-each-ref', '--format=%(objectname)', ref])


def record_terminal(args, ship):
    task_id, directory = marker(args.worktree, args.dev_mode)
    identity, state, merge_sha, pr = verify_pr(ship, args, directory)
    request = ship.brain_client(args.brain_url)
    terminal_status = 'completed' if state == 'MERGED' else 'failed'
    task, result, candidate, selection = read_candidate(ship, request, task_id, identity,
                                                       terminal_status=terminal_status)
    managed_toonflow = args.repo == ship.TOONFLOW_REPO and is_managed_toonflow(task)
    registered = is_registered_coding(task)
    if managed_toonflow:
        assert_toonflow_pr(ship, task, pr)
        if state == 'MERGED':
            assert_toonflow_merge(ship, task, identity, pr)
    complete = False
    pending = []
    if state == 'MERGED' and selection is not None:
        stored_stage = result.get(ship.STAGE_KEY)
        stage_evidence = ship.receipt_evidence(task_id, selection, candidate, stored_stage, staged=True)
        proof = result.get(ship.FULL_KEY)
        complete = ship.receipt_evidence(task_id, selection, candidate, proof) is not None
        if registered and (not registered_seal_matches(ship, task, identity)
                           or not registered_pr_ready(ship, task, identity, pr)):
            complete = False
            pending = ['登记仓原候选的独立 QA 签名、本仓 CI 或审查尚未就绪']
        if not complete and args.facts_file and task.get('status') == 'in_progress':
            if managed_toonflow:
                raise Unknown('Toonflow 合并后补证须使用 Brain 支持的后置接口')
            task, result, candidate = record_full_proof(ship, request, task_id, identity, result,
                candidate, selection, stage_evidence or [], args.facts_file)
            complete = (not registered or (registered_seal_matches(ship, task, identity)
                                            and registered_pr_ready(ship, task, identity, pr)))
        if not complete and not pending:
            pending = stored_stage['pending_criteria'] if stage_evidence is not None else selection['acceptance']
    elif state == 'MERGED':
        complete = (task.get('task_type') in LEGACY_NON_CODING
            and task.get('work_kind') in NON_CODING_WORK_KINDS
            and (task.get('payload') or {}).get('work_kind') in NON_CODING_WORK_KINDS)
        if not complete:
            pending = ['缺少原Task的 Poteto PLAY 和完整验收凭证']

    snapshot = {**identity, 'schema_version': 1, 'task_id': task_id, 'actor': candidate['actor'],
                'pr_state': state, 'merge_sha': merge_sha, 'pending_criteria': pending}
    target_status = 'completed' if complete else 'failed' if state == 'CLOSED' else 'in_progress'
    outcome = {'completed': 'MERGED_COMPLETED', 'failed': 'CLOSED_FAILED',
               'in_progress': 'MERGED_PENDING'}[target_status]
    patch = terminal_patch(task, result, snapshot, target_status)
    result_patch = patch['result']
    if result_patch:
        request(task_id, patch)
        after, readback, current_candidate, _ = read_candidate(ship, request, task_id, identity,
                                                              terminal_status=target_status)
        unchanged_fields = (ship.SELECTION_KEY, ship.STAGE_KEY, ship.FULL_KEY, 'handoff')
        if (after.get('status') != target_status or current_candidate != candidate
                or any(readback.get(key) != value for key, value in result_patch.items())
                or any(readback.get(key) != result.get(key) for key in unchanged_fields if key not in result_patch)):
            raise Unknown('PR终态回执读回不一致')
    if target_status != 'in_progress' and (
            marker(args.worktree, args.dev_mode) != (task_id, directory)
            or ship.command(['git', '-C', str(directory), 'rev-parse', 'HEAD']) != identity['head_sha']):
        raise Unknown('读回后工作树身份已变化，未清理')
    if outcome == 'MERGED_COMPLETED':
        try:
            if managed_clone_root(args.repo, task, task_id, directory):
                default_branch = github_default_branch(ship, args.repo)
                retired = retire_managed_branch(ship, task, snapshot, pr, directory, default_branch)
                print('受管本地开发分支已回收，保留验收副本' if retired else '受管本地分支回收条件未满足，保留现场',
                      file=sys.stderr)
        except (ship.Unknown, OSError, ValueError, AttributeError, subprocess.SubprocessError):
            print('受管本地分支回收未确认，保留验收副本', file=sys.stderr)
    return outcome


def observe_empty(args,ship):
    task_id,directory=marker(args.worktree,args.dev_mode)
    request=ship.brain_client(args.brain_url)
    task=request(task_id)
    if not is_registered_coding(task):
        return 'LEGACY'
    from registered_check_policy import only_qa_context
    identity,state,_,pr=verify_pr(ship,args,directory,allow_open=True)
    if (state!='OPEN' or task['status']!='in_progress' or identity['head_sha']!=args.expected_head
            or not only_qa_context(pr.get('statusCheckRollup'))):
        return 'WAIT'
    read_candidate(ship,request,task_id,identity,terminal_status=None,task=task)
    return 'READY' if registered_pr_ready(ship,task,identity,pr) else 'WAIT'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('loaded-skill', 'repo', 'pr', 'worktree', 'dev-mode'):
        parser.add_argument('--' + name, required=True)
    parser.add_argument('--brain-url', default='http://localhost:5221')
    parser.add_argument('--facts-file')
    parser.add_argument('--observe-toonflow', action='store_true')
    parser.add_argument('--observe-registered-empty', action='store_true')
    parser.add_argument('--expected-head')
    args = parser.parse_args()
    ship, ship_skill = same_release(args.loaded_skill)
    try:
        ship.loaded_source(str(ship_skill))
        if args.observe_registered_empty:
            print(observe_empty(args,ship))
        else:
            print(observe_toonflow(args, ship) if args.observe_toonflow else record_terminal(args, ship))
    except ship.Unknown as error:
        raise Unknown from error


if __name__ == '__main__':
    try:
        main()
    except ToonflowCIFailed:
        print('CI_FAILED: Toonflow PR regression 未通过', file=sys.stderr)
        sys.exit(10)
    except ToonflowQAFailed:
        print('TOONFLOW_QA_FAILED: 原候选的独立验签状态失败，保留原任务与工作树', file=sys.stderr)
        sys.exit(12)
    except (Unknown, OSError, ValueError, TypeError, subprocess.SubprocessError, urllib.error.URLError):
        print('CI_UNKNOWN: PR终态或原Task回执未确认，保留工作树', file=sys.stderr)
        sys.exit(12)
