"""在已核实的任务独立克隆中回收原 PR 分支。"""
import json
import re
import subprocess
from urllib.parse import urlencode


def remote_oid(ship, git, ref):
    response = ship.command(git + ['ls-remote', '--refs', 'origin', ref])
    if not response:
        return None
    fields = response.split('\t')
    if len(fields) != 2 or fields[1] != ref or not ship.REVISION.fullmatch(fields[0]):
        raise ValueError('无法确认远端精确引用')
    return fields[0]


def retire_registered_remote(ship, git, snapshot, branch, default_branch, payload):
    repo, head, merge = snapshot['repo'], snapshot['head_sha'], snapshot['merge_sha']
    ref, default_ref = 'refs/heads/' + branch, 'refs/heads/' + default_branch
    if (branch == default_branch or payload.get('base_ref') != default_ref or payload.get('base_repo') != repo):
        raise ValueError('远端分支未绑定到原任务与默认分支')
    permitted = {f'https://github.com/{repo}', f'https://github.com/{repo}.git', f'git@github.com:{repo}.git'}
    for flags in ([], ['--push']):
        if ship.command(git + ['remote', 'get-url', *flags, '--all', 'origin']) not in permitted:
            raise ValueError('远端读写地址与原仓不符')
    transport = git + ['-c','http.followRedirects=false','-c','remote.origin.mirror=false']
    api = ['gh','api','--hostname','github.com']
    endpoint = 'repos/' + repo
    default_tip = remote_oid(ship, transport, default_ref)
    if not default_tip:
        raise ValueError('默认分支无法读回')
    if default_tip != merge:
        compare = json.loads(ship.command(api + [f'{endpoint}/compare/{merge}...{default_tip}']))
        if compare.get('status') != 'ahead' or (compare.get('merge_base_commit') or {}).get('sha') != merge:
            raise ValueError('默认分支未包含已验合并提交')

    tip = remote_oid(ship, transport, ref)
    if tip is None:
        return
    if tip != head:
        raise ValueError('远端候选已改变')
    protection = json.loads(ship.command(api + [f'{endpoint}/branches/{branch}']))
    if (protection.get('name') != branch or (protection.get('commit') or {}).get('sha') != head
            or protection.get('protected') is not False):
        raise ValueError('分支保护或当前候选未确认')
    queries = [f'{endpoint}/rules/branches/{branch}']
    for field, value in [('head',repo.split('/')[0] + ':' + branch), ('base',branch)]:
        queries.append(endpoint + '/pulls?' + urlencode({'state':'open',field:value,'per_page':100}))
    for query in queries:
        pages = json.loads(ship.command(api + ['--paginate','--slurp',query]))
        if not isinstance(pages,list) or not pages or any(page != [] for page in pages):
            raise ValueError('分支受规则保护、被开放 PR 使用或无法核实')
    ship.command(transport + ['push','--no-follow-tags','--recurse-submodules=no',
                              f'--force-with-lease={ref}:{head}','origin',':' + ref])
    if remote_oid(ship, transport, ref) is not None:
        raise ValueError('删除后未确认远端分支缺席')


def retire_managed_branch(ship, task, snapshot, pr, directory, default_branch, *, remote_only=False):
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
    already_retired = not current and not ref_value
    if already_retired and not remote_only:
        return True
    if not already_retired and (current not in ('', branch) or ref_value != head):
        return False
    git_dir = directory / '.git'
    if any((git_dir / state).exists() for state in ('rebase-apply', 'rebase-merge', 'sequencer',
                                                   'MERGE_HEAD', 'CHERRY_PICK_HEAD', 'REVERT_HEAD', 'BISECT_START')):
        return False

    commit = json.loads(ship.command(['gh', 'api', f'repos/{repo}/git/commits/{merge}']))
    tree = ship.command(git + ['rev-parse', f'{head}^{{tree}}'])
    if commit.get('sha') != merge or (commit.get('tree') or {}).get('sha') != tree:
        return False
    if remote_only:
        retire_registered_remote(ship, git, snapshot, branch, default_branch, payload)
        return True
    if already_retired:
        return True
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
