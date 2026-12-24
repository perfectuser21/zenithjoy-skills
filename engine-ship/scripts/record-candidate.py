#!/usr/bin/env python3
"""只记录同一PR/head的候选交付。"""
import argparse
import datetime
import hashlib
import json
import runpy
from pathlib import Path
import re
import subprocess
import sys
import urllib.error
import urllib.parse
import urllib.request
import uuid


SKILL_VERSION = '19.2.0'
TOONFLOW_REPO = 'perfectuser21/zenithjoy-toonflow'
SELECTION_KEY = 'coding_pathway_selection'
SELECTION_FIELDS = {'playbook': 'play', 'source_revision': 'upstream_sha', 'acceptance': 'dod'}
REVISION = re.compile(r'[0-9a-f]{40}')
DIGEST = re.compile(r'[0-9a-f]{64}')
POTETO_WHITESPACE = (
    ' \t\n\v\f\r\u00a0\u1680\u2000\u2001\u2002\u2003\u2004\u2005'
    '\u2006\u2007\u2008\u2009\u200a\u2028\u2029\u202f\u205f\u3000\ufeff'
)
REPO = re.compile(r'[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+')
PR_NUMBER = re.compile(r'[1-9][0-9]*')


class Unknown(Exception):
    pass


class InvalidReport(Unknown):
    pass


def loaded_source(value):
    loaded = Path(value)
    if not loaded.is_absolute():
        raise Unknown('需要实际加载Skill的绝对路径')
    skill = loaded.resolve(strict=True)
    helper = skill.parent / 'scripts/record-candidate.py'
    if (skill.name != 'SKILL.md' or skill.parent.name != 'engine-ship'
            or helper.resolve(strict=True) != Path(__file__).resolve(strict=True)
            or helper.resolve(strict=True) != helper):
        raise Unknown('不是本次加载Skill的同physical release helper')
    parts = skill.read_text(encoding='utf-8').split('---', 2)
    if (len(parts) != 3 or parts[0].strip()
            or re.findall(r'^name:\s*(.+?)\s*$', parts[1], re.M) != ['engine-ship']
            or re.findall(r'^version:\s*(.+?)\s*$', parts[1], re.M) != [SKILL_VERSION]):
        raise Unknown('实际Skill身份或版本不符')


def command(args):
    result = subprocess.run(args, capture_output=True, text=True, timeout=10)
    if result.returncode:
        raise Unknown('只读命令失败，不能确认候选身份')
    return result.stdout.strip()


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *_args):
        raise Unknown('Brain请求不接受重定向')


def brain_client(base):
    url = urllib.parse.urlsplit(base)
    if (url.scheme != 'http' or url.hostname not in ('localhost', '127.0.0.1')
            or not url.port or url.username or url.password or url.path not in ('', '/')
            or url.query or url.fragment):
        raise Unknown('Brain地址必须是本机明确端口的API根地址')
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), NoRedirect())
    def request(task_id, body=None):
        req = urllib.request.Request(base.rstrip('/') + '/api/brain/tasks/' + task_id,
            data=None if body is None else json.dumps(body, ensure_ascii=False).encode(),
            headers={'Content-Type': 'application/json'}, method='GET' if body is None else 'PATCH')
        with opener.open(req, timeout=5) as response:
            if response.status != 200:
                raise Unknown('Brain未返回确认响应')
            raw = response.read(2 * 1024 * 1024 + 1)
            if len(raw) > 2 * 1024 * 1024:
                raise Unknown('Brain响应超过边界')
            value = json.loads(raw)
            if not isinstance(value, dict):
                raise Unknown('Brain响应身份缺失')
            return value
    return request


def has_text(value):
    return isinstance(value, str) and bool(value.strip())


def evidence_item(item):
    required = {'path', 'sha256', 'command', 'result'}
    return (isinstance(item, dict) and required.issubset(item)
            and all(has_text(item[key]) for key in required)
            and DIGEST.fullmatch(item['sha256'].lower()) is not None)


def validate_evidence(items):
    for item in items:
        if not evidence_item(item):
            raise Unknown('证据必须有location/hash/真实command与result')
        location = item['path']
        if location.startswith('https://'):
            url = urllib.parse.urlsplit(location)
            if (not url.hostname or url.username or url.password
                    or (url.port is not None and url.port < 1)
                    or any(c.isspace() for c in location)):
                raise Unknown('HTTPS证据引用结构无效')
            # 只确认引用结构；不下载、不声称URL的远端产物或业务效果已经验收。
            continue
        artifact = Path(location)
        if not artifact.is_absolute() or not artifact.is_file():
            raise Unknown('本地证据必须是存在的绝对文件路径')
        digest = hashlib.sha256()
        with artifact.open('rb') as stream:
            for chunk in iter(lambda: stream.read(1024 * 1024), b''):
                digest.update(chunk)
        if digest.hexdigest() != item['sha256'].lower():
            raise Unknown('本地产物实际SHA256不符')


def distinct_keys(pairs):
    value = dict(pairs)
    if len(value) != len(pairs):
        raise Unknown('证据JSON有重复键')
    return value


def facts_report(value):
    path = Path(value)
    if not path.is_absolute():
        raise Unknown('事实证据文件必须绝对路径')
    report = json.loads(path.read_text(encoding='utf-8'), object_pairs_hook=distinct_keys)
    if (not isinstance(report, dict)
            or set(report) not in ({'facts', 'evidence'}, {'facts', 'evidence', 'dod_evidence'})
            or not isinstance(report['facts'], list) or not report['facts']
            or not all(map(has_text, report['facts']))
            or not isinstance(report['evidence'], list) or not report['evidence']):
        raise Unknown('必须提供具体事实与证据引用')
    validate_evidence(report['evidence'])
    return report


def selection_actor(selection):
    nested = selection.get('executor')
    actor = selection.get('actor') if 'actor' in selection else (nested.get('actor') if isinstance(nested, dict) else None)
    if (not has_text(actor) or ('executor' in selection and
            (not isinstance(nested, dict) or nested.get('actor') != actor))):
        raise Unknown('冻结选择的执行者身份无效或冲突')
    return actor


def has_poteto_text(value):
    return isinstance(value, str) and bool(value.strip(POTETO_WHITESPACE))


def coding_selection(task, *, released_claim_actor=None):
    selection = (task.get('result') or {}).get(SELECTION_KEY)
    if selection is None:
        return None
    if not isinstance(selection, dict):
        raise Unknown('原任务的 Poteto PLAY 无效')
    original_executor = 'original_executor' in selection
    canonical = SELECTION_FIELDS.keys() & selection.keys()
    legacy = SELECTION_FIELDS.values() & selection.keys()
    complete_canonical = len(canonical) == len(SELECTION_FIELDS)
    complete_legacy = len(legacy) == len(SELECTION_FIELDS)
    matching_aliases = complete_canonical and complete_legacy and all(
        selection[key] == selection[alias] for key, alias in SELECTION_FIELDS.items())
    historical_title = (complete_canonical and legacy == {'play'} and 'DoD' in selection
                        and 'executor' in selection and selection['play'] == 'Bug fix'
                        and selection['playbook'] == 'bug-fix')
    historical_feature = (complete_canonical and legacy == {'play', 'upstream_sha'}
                          and 'DoD' in selection and 'executor' in selection and 'actor' in selection
                          and selection['play'] == selection['playbook'] == 'feature'
                          and isinstance(selection['upstream_sha'], str)
                          and REVISION.fullmatch(selection['upstream_sha']) is not None)
    if original_executor:
        actor = selection['original_executor']
        playbook_digest = selection.get('playbook_sha256')
        if (not complete_canonical or legacy != {'play', 'upstream_sha'}
                or selection.keys() & {'actor', 'executor', 'DoD'}
                or selection['play'] != 'feature' or selection['playbook'] != 'feature'
                or not isinstance(selection['upstream_sha'], str) or not REVISION.fullmatch(selection['upstream_sha'])
                or not isinstance(playbook_digest, str) or not DIGEST.fullmatch(playbook_digest)
                or not has_poteto_text(actor)):
            raise Unknown('历史冻结执行者及其选择字段无效或冲突')
    else:
        actor = selection_actor(selection)
        if not (complete_canonical and (not legacy or matching_aliases or historical_title or historical_feature)
                or complete_legacy and not canonical):
            raise Unknown('原任务的 Poteto PLAY、版本或 DoD 无效')

    claimed_by = task.get('claimed_by')
    if claimed_by != actor and not (claimed_by is None and actor == released_claim_actor):
        raise Unknown('冻结执行者与当前claim不符')

    fields = {key: selection[key if canonical else alias] for key, alias in SELECTION_FIELDS.items()}
    playbook, revision, criteria = fields['playbook'], fields['source_revision'], fields['acceptance']
    has_selection_text = has_poteto_text if original_executor else has_text
    if (not isinstance(playbook, str) or not re.fullmatch(r'[a-z][a-z0-9-]{0,63}', playbook)
            or not isinstance(revision, str) or not REVISION.fullmatch(revision)
            or not has_selection_text(selection.get('intent'))
            or not isinstance(criteria, list) or not criteria
            or not all(map(has_selection_text, criteria)) or len(set(criteria)) != len(criteria)
            or ('DoD' in selection and selection['DoD'] != criteria)):
        raise Unknown('原任务的 Poteto PLAY、版本或 DoD 无效')
    return {**fields, 'acceptance': list(criteria), 'actor': actor, 'intent': selection['intent']}


def bindings(report, criteria):
    values = report.get('dod_evidence')
    if not isinstance(values, dict) or not values.keys() <= set(criteria):
        raise InvalidReport('请用 dod_evidence 将原验收项原文绑定到对应证据摘要')
    local = {item['sha256'].lower() for item in report['evidence'] if Path(item['path']).is_absolute()}
    if any(not isinstance(value, str) or value.lower() not in local for value in values.values()):
        raise Unknown('DoD 必须绑定已读回校验的本地验收产物')
    return {key: value.lower() for key, value in values.items()}


def report_links(candidate, covered):
    if 'dod_report_link' in candidate:
        if 'dod_report_links' in candidate:
            raise InvalidReport('独立报告补证字段互斥')
        links = [candidate['dod_report_link']]
    elif 'dod_report_links' in candidate:
        links = candidate['dod_report_links']
        if not isinstance(links, list) or not links:
            raise InvalidReport('独立报告补证必须为非空数组')
    else:
        return set()
    fields = {'criterion', 'original_sha256', 'report_sha256', 'verifier', 'head_sha', 'base_sha'}
    associations = {}
    for link in links:
        if (not isinstance(link, dict) or set(link) != fields or not all(map(has_text, link.values()))
                or covered.get(link['criterion']) != link['original_sha256']
                or link['head_sha'] != candidate['head_sha']):
            raise InvalidReport('独立报告补证与原绑定或候选不符')
        criterion = link['criterion']
        if criterion in associations or link['report_sha256'].lower() in covered.values():
            raise InvalidReport('验收项重复补证或报告已直接绑定')
        associations[criterion] = (link['report_sha256'], link['verifier'], link['base_sha'])
    return set(associations.values())


def candidate_pending(candidate, selection, pr_base=None):
    if candidate.get('actor') != selection['actor'] or not REVISION.fullmatch(candidate.get('head_sha') or ''):
        raise Unknown('候选执行者或提交无效')
    items = candidate.get('evidence')
    if not isinstance(items, list) or not items or not all(map(evidence_item, items)):
        raise Unknown('候选证据无效')
    criteria = selection['acceptance']
    covered = bindings(candidate, criteria)
    linked = report_links(candidate, covered)
    reports = set()
    failures = {item['sha256'].lower() for item in items
                if item['result'].strip().upper() in ('FAIL', 'FAILED', 'FAILURE', 'ERROR')}
    pending = [criterion for criterion in criteria
               if criterion not in covered or covered[criterion] in failures]
    independent = False
    failed = False
    for item in items:
        if not item.keys() & {'verifier', 'head_sha', 'base_sha'}:
            continue
        if (not has_text(item.get('verifier')) or item['verifier'].strip() == selection['actor'].strip()
                or item.get('head_sha') != candidate['head_sha'] or not Path(item['path']).is_absolute()):
            raise InvalidReport('独立验证者、候选提交或本地证据不符')
        if linked and ('base_sha' not in item or (independent and 'dod_report_link' in candidate)):
            raise InvalidReport('补证须对照同一基线，单条补证仅接受一份报告')
        if 'base_sha' in item:
            base = item['base_sha']
            if (not isinstance(base, str) or not REVISION.fullmatch(base) or base == candidate['head_sha']
                    or (pr_base is not None and base != pr_base) or item['result'] not in ('PASS', 'PASS+NOTES')):
                raise InvalidReport('独立报告必须对照当前 PR 的不同基线并通过验收')
            pr_base = base
            key = (item['sha256'].lower(), item['verifier'], base)
            if key[0] not in covered.values() and key not in linked:
                raise InvalidReport('带基线的独立报告未绑定实际验收项，请在冻结前用 dod_evidence 关联报告摘要')
            reports.add(key)
        if item['result'].strip().upper() not in ('PASS', 'PASS+NOTES'):
            failed = True
        independent = True
    if linked and (failures or pending):
        raise InvalidReport('补证候选存在失败或未绑定的验收项')
    if not linked <= reports:
        raise InvalidReport('独立报告补证没有对应的本地报告')
    if failed:
        pending.append('候选独立验证未通过')
    elif not independent:
        pending.append('缺少当前候选的独立验证')
    return pending


def update_candidate(candidate, selection, report, pr_base):
    candidate_pending(candidate, selection, pr_base)
    existing = candidate['dod_evidence']
    additional = bindings(report, selection['acceptance'])
    if any(key in existing and existing[key].lower() != digest for key, digest in additional.items()):
        raise Unknown('同一候选的已验收判据与本次绑定冲突')
    updated = {**candidate, 'facts': append_unique(candidate['facts'], report['facts']),
               'dod_evidence': {**existing, **additional},
               'evidence': append_unique(candidate['evidence'], report['evidence'])}
    if candidate.keys() & {'dod_report_link', 'dod_report_links'} and updated != candidate:
        raise InvalidReport('仅可读回 Brain 已确认的补证候选')
    candidate_pending(updated, selection, pr_base)
    return updated


def task_context(task, task_id, repo, actor, *, terminal_status=None):
    if (task.get('id') != task_id or not isinstance(task.get('result'), (dict, type(None)))
            or not isinstance(task.get('payload'), (dict, type(None)))):
        raise Unknown('原Task身份无法确认')
    claimed_by = task.get('claimed_by')
    if claimed_by is not None and claimed_by != actor:
        raise Unknown('候选执行者与原Task归属不符')
    claim_released = terminal_status in ('completed', 'failed') and task.get('status') == terminal_status
    selection = coding_selection(task, released_claim_actor=actor if claim_released else None)
    if selection is not None and selection['actor'] != actor:
        raise Unknown('候选执行者与冻结选择不符')
    task_repo = (task.get('payload') or {}).get('repo')
    if task_repo is not None and task_repo not in (repo, repo.split('/')[1]):
        raise Unknown('候选仓库与原Task仓库不符')
    return selection


def append_unique(existing, additional):
    combined = list(existing)
    for item in additional:
        if item not in combined:
            combined.append(item)
    return combined


def toonflow_scope_matches(task, pr):
    payload = task.get('payload') or {}
    branch = payload.get('branch')
    base = payload.get('base_sha')
    return (task.get('task_type') == 'codex_dev'
            and payload.get('repo') == 'zenithjoy-toonflow'
            and payload.get('base_repo') == TOONFLOW_REPO
            and payload.get('base_ref') == 'refs/heads/master'
            and payload.get('map_scope') == ['toonflow_managed_coding']
            and isinstance(branch, str) and re.fullmatch(r'cp-[a-z0-9][a-z0-9_-]{0,119}', branch) is not None
            and isinstance(base, str) and REVISION.fullmatch(base) is not None
            and pr.get('headRefName') == branch and pr.get('baseRefName') == 'master')


def marker_fields(text):
    fields = {}
    if re.search(r'\r(?!\n)|[\x00\v\f\x1c-\x1e\x85\u2028\u2029]', text):
        raise Unknown('标记含不支持的分隔符')
    for line in text.splitlines():
        if not re.match(r'^[\s\ufeff]*(task_id|branch|step_4_ship)\b', line, re.I):
            continue
        match = re.fullmatch(r'(task_id|branch|step_4_ship):[ \t]*(\S+)[ \t]*', line)
        if not match or match[1] in fields:
            raise Unknown('标记字段重复或格式错误')
        fields[match[1]] = match[2]
    task_id = fields.get('task_id', '')
    branch = fields.get('branch')
    stage = fields.get('step_4_ship')
    if (str(uuid.UUID(task_id)) != task_id or stage not in (None, 'pending', 'done')
            or (stage is None and not branch)):
        raise Unknown('任务、分支或旧阶段无效')
    return task_id, branch, stage


def check_branch(task, selection, branch, repo, strict):
    payload = task.get('payload') or {}
    if branch and 'branch' in payload and payload['branch'] != branch:
        raise Unknown('任务分支不符')
    if strict:
        original = payload.get('repo')
        if not selection or not original or payload.get('branch') != branch:
            raise Unknown('缺少同仓同分支的冻结任务')
        if '/' not in original:
            original = payload.get('base_repo', 'perfectuser21/' + original)
        if original != repo or payload.get('base_repo', original) != repo:
            raise Unknown('原单仓库归属不符')


def check_checkout(directory, mode, branch, repo, pr, *, retired=False):
    if (mode.name not in ('.dev-mode', '.dev-mode.' + branch)
            or pr.get('headRefName') != branch or pr.get('isCrossRepository') is not False):
        raise Unknown('标记与同仓 PR 分支不符')
    git = ['git', '-C', str(directory)]
    origin = command([*git, 'remote', 'get-url', 'origin'])
    current = command([*git, 'branch', '--show-current'])
    if retired and not current:
        ref = command([*git, 'for-each-ref', '--format=%(objectname) %(symref)', 'refs/heads/' + branch])
        if ref not in ('', pr['headRefOid']):
            raise Unknown('已分离的任务分支发生变化')
    elif current != branch:
        raise Unknown('当前分支不符')
    if (origin not in {prefix + repo + suffix for prefix in
            ('https://github.com/', 'git@github.com:', 'ssh://git@github.com/') for suffix in ('', '.git')}
            or Path(command([*git, 'rev-parse', '--show-toplevel'])).resolve() != directory.resolve()
            or command([*git, 'rev-parse', 'HEAD']) != pr['headRefOid']):
        raise Unknown('工作树与候选仓库、分支或提交不符')


def main(retry):
    parser = argparse.ArgumentParser(description=__doc__)
    for field in ('loaded-skill', 'task-id', 'repo', 'pr', 'head', 'actor', 'facts-file', 'dev-mode'):
        parser.add_argument('--' + field, required=True)
    parser.add_argument('--brain-url', default='http://localhost:5221')
    args = parser.parse_args()
    loaded_source(args.loaded_skill)
    if str(uuid.UUID(args.task_id)) != args.task_id:
        raise Unknown('Task UUID不规范')
    if not REPO.fullmatch(args.repo):
        raise Unknown('repo必须明确owner/repo')
    if not PR_NUMBER.fullmatch(args.pr) or not REVISION.fullmatch(args.head):
        raise Unknown('需要真实PR号及完整Git HEAD')
    if not args.actor.strip() or len(args.actor) > 200:
        raise Unknown('缺执行者actor')
    report = facts_report(args.facts_file)
    supplied_mode = Path(args.dev_mode)
    if not supplied_mode.is_absolute() or supplied_mode.is_symlink():
        raise Unknown('dev-mode必须是本仓绝对路径且不是文件软链')
    mode = supplied_mode.resolve(strict=True)
    if (not mode.is_file()
            or mode.parent != Path.cwd().resolve()
            or not re.fullmatch(r'\.dev-mode(?:\.[A-Za-z0-9_.-]+)?', mode.name)):
        raise Unknown('需要本候选工作树真实dev-mode文件')
    mode_bytes = mode.read_bytes()
    mode_text = mode_bytes.decode('utf-8')
    task_id, branch, stage = marker_fields(mode_text)
    if task_id != args.task_id:
        raise Unknown('标记不属于原任务')
    request = brain_client(args.brain_url)
    if command(['git', 'rev-parse', 'HEAD']) != args.head or command(['git', 'status', '--porcelain']):
        raise Unknown('当前Git候选HEAD不符或工作树未提交')
    fields = 'number,url,headRefOid,state,baseRefOid'
    if branch:
        fields += ',headRefName,isCrossRepository'
    pr = json.loads(command(['gh', 'pr', 'view', args.pr, '--repo', args.repo, '--json', fields]))
    url = 'https://github.com/' + args.repo + '/pull/' + args.pr
    if (not isinstance(pr, dict) or type(pr.get('number')) is not int
            or pr['number'] != int(args.pr) or pr.get('url') != url
            or pr.get('headRefOid') != args.head or pr.get('state') != 'OPEN'):
        raise Unknown('PR身份/head不符或不是OPEN；核对实际终态')
    if branch:
        check_checkout(Path.cwd(), mode, branch, args.repo, pr)
    before = request(args.task_id)
    selection = task_context(before, args.task_id, args.repo, args.actor)
    check_branch(before, selection, branch, args.repo, stage is None)
    if before.get('status') != 'in_progress':
        raise Unknown('Task身份/进行中状态无法确认')
    previous = before.get('result') or {}
    existing = previous.get('ship_candidate')
    candidate_identity = {'task_id': args.task_id, 'repo': args.repo, 'actor': args.actor}
    if existing is not None and (not isinstance(existing, dict)
            or any(existing.get(key) != value for key, value in candidate_identity.items())
            or not isinstance(existing.get('evidence'), list)):
        raise Unknown('已有候选与原Task身份不符')
    candidate = {'schema_version': 1, 'stage': 'candidate', 'actor': args.actor,
        'task_id': args.task_id, 'repo': args.repo, 'pr_url': url, 'pr_number': int(args.pr),
        'head_sha': args.head, 'pr_state': 'OPEN', 'merged': False,
        'facts': report['facts'], 'evidence': report['evidence'],
        'recorded_at': datetime.datetime.now(datetime.timezone.utc).isoformat()}
    if stage is None:
        candidate['branch'] = branch
    if existing and 'branch' in existing and existing['branch'] != candidate.get('branch'):
        raise Unknown('原候选分支不能更换或省略')
    run_id = (before.get('payload') or {}).get('current_run_id')
    if run_id is not None:
        candidate['current_run_id'] = run_id
    if existing and existing.get('head_sha') == args.head and existing.get('pr_url') == url:
        if existing.get('current_run_id') != run_id:
            raise Unknown('原候选执行身份变化')
        if not isinstance(existing.get('facts'), list) or not all(map(has_text, existing['facts'])):
            raise Unknown('原候选事实无效')
        candidate['facts'] = existing['facts']
        candidate['evidence'] = existing['evidence']
        for field in ('dod_evidence', 'dod_report_link', 'dod_report_links'):
            if field in existing:
                candidate[field] = existing[field]
        if selection is not None:
            candidate.setdefault('dod_evidence', {})
    if selection is not None:
        pr_base = pr.get('baseRefOid') or ''
        if 'dod_evidence' in candidate:
            candidate = update_candidate(candidate, selection, report, pr_base)
        else:
            candidate['dod_evidence'] = bindings(report, selection['acceptance'])
            candidate_pending(candidate, selection, pr_base)
    elif 'dod_evidence' in report or any('base_sha' in item for item in report['evidence']):
        raise Unknown('验收证据缺少原任务的 Poteto PLAY')
    else:
        candidate['facts'] = append_unique(candidate['facts'], report['facts'])
        candidate['evidence'] = append_unique(candidate['evidence'], report['evidence'])
    result_patch = {'ship_candidate': candidate}
    if mode.is_symlink() or mode.read_bytes() != mode_bytes:
        raise Unknown('登记前标记发生变化')
    if not retry['reuse_candidate'](previous, result_patch):
        request(args.task_id, {'result': result_patch})
    after = request(args.task_id)
    task_context(after, args.task_id, args.repo, args.actor)
    if (after.get('status') != 'in_progress'
            or not isinstance(after.get('result'), dict)
            or any(after['result'].get(key) != value for key, value in result_patch.items())
            or after['result'].get(SELECTION_KEY) != previous.get(SELECTION_KEY)
            or (after.get('payload') or {}).get('current_run_id') != run_id):
        raise Unknown('候选回执读回不一致，不能报告交付')
    check_branch(after, selection, branch, args.repo, stage is None)
    if branch:
        check_checkout(Path.cwd(), mode, branch, args.repo, pr)
    retry['complete_marker'](mode, mode_bytes, mode_text)
    print('CANDIDATE_RECORDED: Task事实与证据已读回；尚未合并')


if __name__ == '__main__':
    try:
        helper = Path(__file__).resolve(strict=True).with_name('candidate_retry.py')
        if helper.resolve(strict=True) != helper:
            raise Unknown('候选依赖须来自同一物理发行')
        retry = runpy.run_path(str(helper))
        with retry['worktree_lock']():
            main(retry)
    except InvalidReport as error:
        print(f'SHIP_UNKNOWN: {error}', file=sys.stderr)
        sys.exit(12)
    except (Unknown, OSError, ValueError, TypeError, subprocess.SubprocessError, urllib.error.URLError):
        # 不输出原HTTP body/子进程输出/事实正文，以免把敏感上下文带进日志。
        print('SHIP_UNKNOWN: 候选交付未确认；保留工作树和Task进行中', file=sys.stderr)
        sys.exit(12)
