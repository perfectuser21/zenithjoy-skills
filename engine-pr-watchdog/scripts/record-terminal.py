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


SKILL_VERSION = '6.0.1'
WORKSPACE_REPO = 'perfectuser21/zenithjoy-workspace'
PRODUCT_CHECKOUTS = {
    WORKSPACE_REPO: ('workspace-managed', 'main'),
    'perfectuser21/zenithjoy-toonflow': ('toonflow-managed', 'master'),
}
PR_DETAILS = 'isCrossRepository,isDraft,headRefName,baseRefName,baseRefOid,reviewDecision,statusCheckRollup'
# The ordinary legacy handoff types below are non-coding in Brain's task-type
# registry. Unrecognized types still require explicit completion evidence.
LEGACY_NON_CODING = ('research', 'talk', 'data', 'qa', 'audit', 'review',
                     'explore', 'knowledge', 'code_review', 'pr_review')
NON_CODING_WORK_KINDS = (None, 'research', 'coding_review', 'operations')


class Unknown(Exception):
    pass


class ToonflowCIFailed(Exception):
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
    if getattr(module, 'SKILL_VERSION', None) != '19.1.0':
        raise Unknown('同发行的 engine-ship 版本不符')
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


def verify_pr(ship, args, directory, *, allow_open=False, registered=False):
    if not ship.REPO.fullmatch(args.repo) or not ship.PR_NUMBER.fullmatch(args.pr):
        raise Unknown('需要明确仓库和PR号')
    fields = 'number,url,headRefOid,state,mergeCommit,' + PR_DETAILS
    if args.repo == ship.TOONFLOW_REPO or args.observe_workspace:
        fields += ',autoMergeRequest'
    command=['gh','pr','view',args.pr,'--repo',args.repo,'--json']
    if registered:
        fields+=',mergeable,mergeStateStatus,autoMergeRequest'
    try:
        pr=json.loads(ship.command([*command,fields]))
    except ship.Unknown:
        if not registered:
            raise
        from registered_action_checks import checks_access_denied
        pr=json.loads(ship.command([*command,fields.replace(',statusCheckRollup','')]))
        if not checks_access_denied(args.repo,pr['headRefOid']):
            raise Unknown('Checks 明细的权限状态无法确认')
        pr['_registered_checks_restricted']=True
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
    if candidate.get('current_run_id') != (task.get('payload') or {}).get('current_run_id'):
        raise Unknown('候选与当前运行不一致')
    return task, result, candidate, selection


def is_managed_toonflow(task):
    scope = (task.get('payload') or {}).get('map_scope')
    return task.get('task_type') == 'codex_dev' or (isinstance(scope, list) and 'toonflow_managed_coding' in scope)


def toonflow_checks(pr):
    checks = pr.get('statusCheckRollup')
    if not isinstance(checks, list) or any(not isinstance(check, dict) for check in checks):
        raise Unknown('Toonflow 检查读回异常')
    regression = [check for check in checks if check.get('__typename') == 'CheckRun'
                  and check.get('name') == 'Toonflow PR regression' and check.get('workflowName') == 'Server build']
    if len(regression) > 1:
        raise Unknown('Toonflow 回归检查来源不唯一')
    return regression[0] if regression else {}


def assert_toonflow_pr(ship, task, pr):
    from registered_check_policy import is_uuid
    if (not ship.toonflow_scope_matches(task, pr)
            or not is_uuid(task['payload'].get('current_run_id')) or pr.get('isCrossRepository') is not False
            or pr.get('isDraft') is not False or 'autoMergeRequest' not in pr
            or pr['autoMergeRequest'] is not None):
        raise Unknown('Toonflow 原任务范围、同仓 PR 或自动合并预约不匹配')


def assert_toonflow_merge(task, pr):
    from registered_check_policy import native_checks_pass
    regression = toonflow_checks(pr)
    if (pr.get('baseRefOid') != task['payload']['base_sha']
            or (regression.get('status'), regression.get('conclusion')) != ('COMPLETED', 'SUCCESS')
            or not native_checks_pass(pr['statusCheckRollup'])):
        raise Unknown('Toonflow 原候选基线或原生回归证据不符')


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
        assert_toonflow_merge(task, pr)
        return 'TOONFLOW_TERMINAL'
    if state == 'CLOSED':
        return 'TOONFLOW_TERMINAL'
    if task.get('status') != 'in_progress' or pr.get('baseRefOid') != task['payload']['base_sha']:
        raise Unknown('Toonflow 原任务状态或 master 基线变化')
    regression = toonflow_checks(pr)
    if regression.get('status') == 'COMPLETED':
        if regression.get('conclusion') in ('FAILURE', 'CANCELLED', 'TIMED_OUT', 'ACTION_REQUIRED', 'STARTUP_FAILURE', 'STALE'):
            raise ToonflowCIFailed
        if regression.get('conclusion') != 'SUCCESS':
            raise Unknown('Toonflow PR regression 无通过证据')
    else:
        return 'TOONFLOW_WAITING_CI'
    return 'TOONFLOW_WAITING_MERGE'


def append_acceptance(ship, request, task_id, identity, result, candidate, selection, path):
    updated = ship.update_candidate(candidate, selection, ship.facts_report(path))
    request(task_id, {'result': {'ship_candidate': updated}})
    task, saved, saved_candidate, _ = read_candidate(ship, request, task_id, identity,
                                                    terminal_status='completed')
    if (task.get('status') not in ('in_progress', 'completed') or saved_candidate != updated
            or saved.get(ship.SELECTION_KEY) != result.get(ship.SELECTION_KEY)):
        raise Unknown('合并后业务验收读回不一致')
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
        from registered_check_policy import is_registered_coding, is_uuid
        parts = repo.split('/')
        valid = (is_registered_coding(task) and len(parts) == 2
                 and is_uuid(run_id)
                 and len(directory.parents) > 4 and root.resolve() in (directory.parent, directory.parents[4])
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


def verified_base(payload, candidate):
    """按当前提交的独立对照记录核对基线，保留原始建单版本。"""
    original = payload.get('base_sha')
    if not isinstance(original, str) or not re.fullmatch('[0-9a-f]{40}', original):
        return None
    hashes = (candidate.get('dod_evidence') or {}).values()
    for item in reversed(candidate.get('evidence') or []):
        if 'base_sha' not in item:
            continue
        base = item['base_sha']
        if (isinstance(base, str) and re.fullmatch('[0-9a-f]{40}', base)
                and item.get('head_sha') == candidate.get('head_sha') and base != candidate.get('head_sha')
                and item.get('verifier','').strip() not in ('',candidate['actor'].strip())
                and item.get('result') in ('PASS','PASS+NOTES') and item.get('sha256') in hashes
                and Path(item.get('path','')).is_absolute()):
            return base
        return None
    return original


def record_terminal(args, ship):
    from registered_check_policy import is_registered_coding, native_checks_pass, registered_pr_ready, registered_scope_matches
    task_id, directory = marker(args.worktree, args.dev_mode)
    request = ship.brain_client(args.brain_url)
    task=request(task_id)
    identity, state, merge_sha, pr = verify_pr(ship,args,directory,registered=is_registered_coding(task))
    terminal_status = 'completed' if state == 'MERGED' else 'failed'
    task, result, candidate, selection = read_candidate(ship, request, task_id, identity,
                                                       terminal_status=terminal_status,task=task)
    if 'branch' in candidate:
        mode = Path(args.dev_mode)
        marker_bytes = mode.read_bytes()
        bound_id, branch, stage = ship.marker_fields(marker_bytes.decode('utf-8'))
        if bound_id != task_id or stage is not None or branch != candidate['branch']:
            raise Unknown('原候选标记不符')
        ship.check_branch(task, selection, branch, args.repo, True)
        saved = result.get('ship_terminal')
        retired = (state == 'MERGED' and task.get('status') == 'completed'
                   and task.get('task_type') == 'codex_dev' and isinstance(saved, dict)
                   and saved.get('merge_sha') == merge_sha and saved.get('head_sha') == identity['head_sha']
                   and managed_clone_root(args.repo, task, task_id, directory))
        ship.check_checkout(directory, mode, branch, args.repo, pr, retired=retired)
    managed_toonflow = args.repo == ship.TOONFLOW_REPO and is_managed_toonflow(task)
    registered = is_registered_coding(task)
    if managed_toonflow:
        assert_toonflow_pr(ship, task, pr)
        if state == 'MERGED':
            assert_toonflow_merge(task, pr)
    complete, pending = False, []
    if state == 'MERGED' and selection is not None:
        pending = ship.candidate_pending(candidate, selection)
        if pending and args.facts_file and task.get('status') == 'in_progress':
            if managed_toonflow:
                raise Unknown('Toonflow 合并后验收须使用 Brain 支持的后置接口')
            task, result, candidate = append_acceptance(ship, request, task_id, identity, result,
                                                        candidate, selection, args.facts_file)
            pending = ship.candidate_pending(candidate, selection)
        if args.repo == WORKSPACE_REPO:
            payload = task.get('payload') or {}
            if (pr.get('baseRefName') != 'main' or pr.get('isCrossRepository') is not False
                    or not payload.get('branch') or payload['branch'] != pr.get('headRefName')
                    or not pr.get('baseRefOid') or verified_base(payload, candidate) != pr.get('baseRefOid')):
                raise Unknown('Workspace 原候选分支或基线不符')
        if registered:
            if not registered_scope_matches(ship, task, identity):
                raise Unknown('登记仓原任务运行范围不符')
            if not registered_pr_ready(ship, task, identity, pr):
                pending.append('登记仓原候选的基线、CI 或审查尚未就绪')
        elif (pr.get('reviewDecision') not in (None, '', 'APPROVED')
              or not native_checks_pass(pr.get('statusCheckRollup'))):
            pending.append('当前候选的原生 CI 或审查尚未就绪')
        complete = not pending
    elif state == 'MERGED':
        complete = (task.get('task_type') in LEGACY_NON_CODING
            and task.get('work_kind') in NON_CODING_WORK_KINDS
            and (task.get('payload') or {}).get('work_kind') in NON_CODING_WORK_KINDS)
        if not complete:
            pending = ['缺少原任务的 P-Stack 剧本和验收证据']

    snapshot = {**identity, 'schema_version': 1, 'task_id': task_id, 'actor': candidate['actor'],
                'pr_state': state, 'merge_sha': merge_sha, 'pending_criteria': pending}
    cleanup_pending = False
    registered_area = (directory.name == 'repository' and len(directory.parents) > 4
                       and directory.parents[4].name == 'registered-products')
    if complete and registered and registered_area:
        # 先核对原单仍接受这份已验收的终态，再操作远端；本地分支在 completed 读回后回收。
        terminal_patch(task, result, snapshot, 'completed')
        latest, latest_result, saved, _ = read_candidate(ship, request, task_id, identity, terminal_status='completed')
        if (latest.get('status') != task.get('status') or saved != candidate or latest.get('payload') != task.get('payload')
                or any(latest_result.get(k) != result.get(k) for k in (ship.SELECTION_KEY, 'ship_terminal', 'handoff'))
                or not registered_scope_matches(ship,latest,identity)):
            raise Unknown('原任务归属或候选在收尾前变化')
        from managed_branch import retire_managed_branch
        try:
            cleanup_pending = (not managed_clone_root(args.repo, latest, task_id, directory)
                or not retire_managed_branch(ship, latest, snapshot, pr, directory,
                                             github_default_branch(ship,args.repo), remote_only=True))
        except (ship.Unknown, OSError, ValueError, AttributeError, subprocess.SubprocessError):
            cleanup_pending = True
        if cleanup_pending:
            if latest['status'] == 'completed':
                raise Unknown('已结单的登记仓远端收尾仍待复核')
            complete = False
            snapshot['pending_criteria'] = ['登记仓任务分支的远端回收仍待读回，保留原工作树']
    target_status = 'completed' if complete else 'failed' if state == 'CLOSED' else 'in_progress'
    outcome = {'completed': 'MERGED_COMPLETED', 'failed': 'CLOSED_FAILED',
               'in_progress': 'MERGED_PENDING'}[target_status]
    if 'branch' in candidate and (mode.is_symlink() or mode.read_bytes() != marker_bytes):
        raise Unknown('终态写入前标记发生变化')
    patch = terminal_patch(task, result, snapshot, target_status)
    result_patch = patch['result']
    if result_patch:
        request(task_id, patch)
        after, readback, current_candidate, _ = read_candidate(ship, request, task_id, identity,
                                                              terminal_status=target_status)
        unchanged_fields = (ship.SELECTION_KEY, 'handoff')
        if (after.get('status') != target_status or current_candidate != candidate
                or any(readback.get(key) != value for key, value in result_patch.items())
                or any(readback.get(key) != result.get(key) for key in unchanged_fields if key not in result_patch)):
            raise Unknown('PR终态回执读回不一致')
    if cleanup_pending:
        print('登记仓远端分支回收待复核；原单仍在进行中，保留现场，可重跑 Step 5', file=sys.stderr)
        raise Unknown('登记仓远端分支回收待复核')
    if target_status != 'in_progress' and (
            marker(args.worktree, args.dev_mode) != (task_id, directory)
            or ship.command(['git', '-C', str(directory), 'rev-parse', 'HEAD']) != identity['head_sha']):
        raise Unknown('读回后工作树身份已变化，未清理')
    if outcome == 'MERGED_COMPLETED':
        try:
            if managed_clone_root(args.repo, task, task_id, directory):
                default_branch = github_default_branch(ship, args.repo)
                from managed_branch import retire_managed_branch
                retired = retire_managed_branch(ship, task, snapshot, pr, directory, default_branch)
                print('受管本地开发分支已回收，保留验收副本' if retired else '受管本地分支回收条件未满足，保留现场',
                      file=sys.stderr)
        except (ship.Unknown, OSError, ValueError, AttributeError, subprocess.SubprocessError):
            if registered:
                print('登记仓分支回收未确认；保留现场，核对原候选后可重跑 Step 5', file=sys.stderr)
                raise Unknown('登记仓分支回收待复核') from None
            print('受管本地分支回收未确认，保留验收副本', file=sys.stderr)
    return outcome


def observe_workspace(args, ship):
    task_id, directory = marker(args.worktree, args.dev_mode)
    request = ship.brain_client(args.brain_url)
    identity, state, _, pr = verify_pr(ship, args, directory, allow_open=True)
    task, _, candidate, _ = read_candidate(ship, request, task_id, identity, terminal_status=None)
    payload = task['payload']
    if (args.repo != WORKSPACE_REPO or state != 'OPEN' or task['status'] != 'in_progress'
            or identity['head_sha'] != args.expected_head or task.get('claimed_by') != candidate['actor']
            or pr.get('baseRefName') != 'main' or pr.get('isCrossRepository') is not False
            or pr.get('isDraft') is not False or pr['autoMergeRequest'] is not None
            or not payload.get('branch') or payload['branch'] != pr.get('headRefName')
            or not pr.get('baseRefOid') or pr['baseRefOid'] == args.expected_head
            or verified_base(payload, candidate) != pr['baseRefOid']):
        raise Unknown('Workspace 原任务或候选发生变化')
    return json.dumps(identity)


def observe_registered(args, ship):
    from registered_check_policy import is_registered_coding, registered_pr_ready
    task_id, directory = marker(args.worktree, args.dev_mode)
    request = ship.brain_client(args.brain_url)
    task = request(task_id)
    if not is_registered_coding(task):
        if args.observe_registered_actions:
            raise Unknown('当前认领任务未取得登记仓交付授权')
        return 'LEGACY'
    identity, state, _, pr = verify_pr(ship, args, directory, allow_open=True, registered=args.observe_registered_actions)
    if task['status'] != 'in_progress' or identity['head_sha'] != args.expected_head:
        raise Unknown('登记仓候选或任务状态已变化')
    read_candidate(ship, request, task_id, identity, terminal_status=None, task=task)
    if args.observe_registered_actions:
        if state == 'OPEN' and pr.get('_registered_checks_restricted'):
            pr['_registered_actions_verified'] = registered_pr_ready(ship, task, identity, pr)
        return json.dumps(pr)
    if state != 'OPEN' or pr.get('statusCheckRollup') != []:
        return 'WAIT'
    return 'READY' if registered_pr_ready(ship, task, identity, pr) else 'WAIT'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('loaded-skill', 'repo', 'pr', 'worktree', 'dev-mode'):
        parser.add_argument('--' + name, required=True)
    parser.add_argument('--brain-url', default='http://localhost:5221')
    parser.add_argument('--facts-file')
    observations = parser.add_mutually_exclusive_group()
    for name in ('observe-workspace', 'observe-toonflow', 'observe-registered-empty', 'observe-registered-actions'):
        observations.add_argument('--' + name, action='store_true')
    parser.add_argument('--expected-head')
    args = parser.parse_args()
    ship, ship_skill = same_release(args.loaded_skill)
    try:
        ship.loaded_source(str(ship_skill))
        if args.observe_workspace:
            print(observe_workspace(args, ship))
        elif args.observe_registered_actions or args.observe_registered_empty:
            print(observe_registered(args, ship))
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
    except (Unknown, OSError, ValueError, TypeError, subprocess.SubprocessError, urllib.error.URLError):
        print('CI_UNKNOWN: PR终态或原Task回执未确认，保留工作树', file=sys.stderr)
        sys.exit(12)
