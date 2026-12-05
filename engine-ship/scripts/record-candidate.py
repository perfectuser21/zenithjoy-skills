#!/usr/bin/env python3
"""只记录同一PR/head的候选交付；PR终态留给watchdog。"""
import argparse
import datetime
import hashlib
import json
import os
import tempfile
from pathlib import Path
import re
import subprocess
import sys
import urllib.error
import urllib.parse
import urllib.request
import uuid


SKILL_VERSION = '17.4.1'
TOONFLOW_REPO = 'perfectuser21/zenithjoy-toonflow'
CANDIDATE_DISPATCH = {
    'perfectuser21/zenithjoy-workspace': ('Workspace', 'poteto-workspace-candidate-ready-v1'),
    TOONFLOW_REPO: ('Toonflow', 'poteto-toonflow-candidate-ready-v1'),
}
SELECTION_KEY = 'coding_pathway_selection'
SELECTION_FIELDS = {'playbook': 'play', 'source_revision': 'upstream_sha', 'acceptance': 'dod'}
STAGE_KEY = 'coding_pathway_stage_verification'
FULL_KEY = 'coding_pathway_verification'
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


class CandidateWakeUnknown(Unknown):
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
    claim_required = claimed_by is not None or ((original_executor or 'executor' in selection)
                                                and actor != released_claim_actor)
    if claim_required and claimed_by != actor:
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


def verification_identity(task_id, selection, candidate):
    if candidate.get('actor') != selection['actor']:
        raise Unknown('候选执行者与冻结选择不符')
    return {'task_id': task_id, 'actor': candidate['actor'], 'playbook': selection['playbook'],
            'source_revision': selection['source_revision'], 'head_sha': candidate['head_sha'],
            'pr_url': candidate['pr_url']}


def bound_evidence(report, criteria):
    bindings = report.get('dod_evidence')
    if not isinstance(bindings, dict) or not bindings.keys() <= set(criteria):
        raise Unknown('证据必须使用原 DoD 的验收原文作为键')
    artifacts = {item['sha256'].lower(): item for item in report['evidence']
                 if not item['path'].startswith('https://')}
    evidence = []
    for criterion in criteria:
        if criterion not in bindings:
            continue
        digest = bindings[criterion]
        if not isinstance(digest, str) or digest.lower() not in artifacts:
            raise Unknown('DoD 必须绑定已读回校验的本地验收产物')
        artifact = artifacts[digest.lower()]
        evidence.append({'criterion': criterion, 'ref': artifact['path'], 'sha256': digest.lower()})
    return evidence


def verification_receipt(task_id, selection, candidate, evidence):
    covered = {item['criterion'] for item in evidence}
    return {**verification_identity(task_id, selection, candidate), 'stage': 'candidate',
            'verdict': 'recorded', 'evidence': evidence,
            'pending_criteria': [criterion for criterion in selection['acceptance'] if criterion not in covered]}


def coding_verification(stage):
    if stage['pending_criteria']:
        raise Unknown('完整凭证必须覆盖原任务的每项 DoD')
    return {**{key: stage[key] for key in (
        'task_id', 'actor', 'playbook', 'source_revision', 'head_sha', 'pr_url', 'evidence')},
        'verdict': 'pass'}


def receipt_evidence(task_id, selection, candidate, receipt, *, staged=False):
    """Match persisted evidence against the original DoD and candidate snapshot."""
    if candidate.get('actor') != selection['actor']:
        return None
    if not isinstance(receipt, dict) or any(receipt.get(key) != value for key, value
            in verification_identity(task_id, selection, candidate).items()):
        return None
    evidence = receipt.get('evidence')
    if not isinstance(evidence, list):
        return None
    artifacts = {(item['path'], item['sha256'].lower()) for item in candidate.get('evidence', [])
                 if evidence_item(item) and Path(item['path']).is_absolute()}
    for item in evidence:
        if (not isinstance(item, dict) or not has_text(item.get('criterion'))
                or not has_text(item.get('ref')) or not has_text(item.get('sha256'))
                or (item['ref'], item['sha256']) not in artifacts):
            return None
    covered = [item['criterion'] for item in evidence]
    acceptance = selection['acceptance']
    if staged:
        if (receipt.get('stage') != 'candidate' or receipt.get('verdict') != 'recorded'
                or covered != [criterion for criterion in acceptance if criterion in covered]
                or receipt.get('pending_criteria') != [criterion for criterion in acceptance if criterion not in covered]):
            return None
    elif receipt.get('verdict') != 'pass' or covered != acceptance:
        return None
    return evidence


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


def candidate_evidence(existing, additional):
    combined = list(existing)
    for item in additional:
        if item not in combined:
            combined.append(item)
    return combined


def merge_bindings(criteria, existing, additional):
    by_criterion = {item['criterion']: item for item in additional}
    by_criterion.update({item['criterion']: item for item in existing})
    return [by_criterion[criterion] for criterion in criteria if criterion in by_criterion]


def toonflow_dispatch_allowed(task, pr):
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


def wake_product_candidate(candidate, product, event_type):
    repo = candidate['repo']
    body = {
        'event_type': event_type,
        'client_payload': {'repo': repo,
                           'pr': candidate['pr_number'], 'head': candidate['head_sha']},
    }
    try:
        dispatched = subprocess.run(
            ['gh', 'api', '--hostname', 'github.com', '--method', 'POST',
             f'repos/{repo}/dispatches', '--input', '-'],
            input=json.dumps(body), capture_output=True, text=True, timeout=10,
        )
    except (OSError, subprocess.SubprocessError):
        raise CandidateWakeUnknown(product) from None
    if dispatched.returncode:
        raise CandidateWakeUnknown(product)


def main():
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
    if (re.findall(r'^task_id:\s*(.+?)\s*$', mode_text, re.M) != [args.task_id]
            or re.findall(r'^step_4_ship:\s*(.+?)\s*$', mode_text, re.M) not in (['pending'], ['done'])):
        raise Unknown('dev-mode的Task或ship候选阶段身份不符')
    request = brain_client(args.brain_url)
    if command(['git', 'rev-parse', 'HEAD']) != args.head or command(['git', 'status', '--porcelain']):
        raise Unknown('当前Git候选HEAD不符或工作树未提交')
    fields = 'number,url,headRefOid,state'
    if args.repo == TOONFLOW_REPO:
        fields += ',headRefName,baseRefName'
    pr = json.loads(command(['gh', 'pr', 'view', args.pr, '--repo', args.repo, '--json', fields]))
    url = 'https://github.com/' + args.repo + '/pull/' + args.pr
    if (not isinstance(pr, dict) or type(pr.get('number')) is not int
            or pr['number'] != int(args.pr) or pr.get('url') != url
            or pr.get('headRefOid') != args.head or pr.get('state') != 'OPEN'):
        raise Unknown('PR身份/head不符或不是OPEN；由watchdog验终态')
    before = request(args.task_id)
    selection = task_context(before, args.task_id, args.repo, args.actor)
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
    if existing and existing.get('head_sha') == args.head and existing.get('pr_url') == url:
        candidate['evidence'] = candidate_evidence(existing['evidence'], report['evidence'])
    result_patch = {'ship_candidate': candidate}
    if selection is not None:
        criteria = selection['acceptance']
        additions = bound_evidence(report, criteria)
        old_stage = previous.get(STAGE_KEY)
        known = receipt_evidence(args.task_id, selection, candidate, old_stage, staged=True)
        if (known is None and isinstance(old_stage, dict) and old_stage.get('head_sha') == args.head
                and old_stage.get('pr_url') == url):
            raise Unknown('已有阶段凭证与同HEAD候选不符')
        evidence = merge_bindings(criteria, known or [], additions)
        stage = verification_receipt(args.task_id, selection, candidate, evidence)
        # A complete receipt can accompany the existing stage without rewriting
        # its pending items. Partial updates may add bindings to the same stage.
        result_patch[STAGE_KEY] = old_stage if known is not None and not stage['pending_criteria'] else stage
        if not stage['pending_criteria'] and receipt_evidence(
                args.task_id, selection, candidate, previous.get(FULL_KEY)) is None:
            result_patch[FULL_KEY] = coding_verification(stage)
    elif 'dod_evidence' in report:
        raise Unknown('验收证据缺少原任务的 Poteto PLAY')
    request(args.task_id, {'result': result_patch})
    after = request(args.task_id)
    task_context(after, args.task_id, args.repo, args.actor)
    if (after.get('status') != 'in_progress'
            or not isinstance(after.get('result'), dict)
            or any(after['result'].get(key) != value for key, value in result_patch.items())
            or after['result'].get(SELECTION_KEY) != previous.get(SELECTION_KEY)
            or (FULL_KEY not in result_patch and after['result'].get(FULL_KEY) != previous.get(FULL_KEY))):
        raise Unknown('候选回执读回不一致，不能报告交付')
    dispatch = CANDIDATE_DISPATCH.get(args.repo)
    if args.repo == TOONFLOW_REPO and not toonflow_dispatch_allowed(after, pr):
        dispatch = None
    if selection is not None and (dispatch or args.repo == 'perfectuser21/cecelia'):
        saved = after['result']
        staged = receipt_evidence(args.task_id, selection, candidate, saved.get(STAGE_KEY), staged=True)
        full = receipt_evidence(args.task_id, selection, candidate, saved.get(FULL_KEY))
        if (staged or full) and dispatch:
            wake_product_candidate(saved['ship_candidate'], *dispatch)
        elif staged or full:
            refresh = subprocess.run(
                ['gh', 'workflow', 'run', 'poteto-merge-gate.yml', '--repo', args.repo,
                 '--ref', 'main', '-f', f'pr_number={args.pr}'],
                capture_output=True, text=True, timeout=10,
            )
            if refresh.returncode:
                raise Unknown('Poteto 合并核验触发未得到 GitHub 确认')
    if mode.read_bytes() != mode_bytes:
        raise Unknown('dev-mode并发改变，未标候选done')
    updated = re.sub(r'^step_4_ship:\s*pending[ \t]*$', 'step_4_ship: done', mode_text, flags=re.M)
    if updated != mode_text:
        temporary = None
        try:
            with tempfile.NamedTemporaryFile(mode='w', encoding='utf-8', dir=mode.parent,
                    prefix='.ship-candidate-', delete=False) as stream:
                temporary = Path(stream.name)
                stream.write(updated)
            os.chmod(temporary, mode.stat().st_mode & 0o777)
            os.replace(temporary, mode)
        finally:
            if temporary is not None:
                temporary.unlink(missing_ok=True)
    print('CANDIDATE_RECORDED: Task事实与证据已读回；尚未合并，继续watchdog')


if __name__ == '__main__':
    try:
        main()
    except CandidateWakeUnknown as error:
        print(f'SHIP_UNKNOWN: {error} 候选通知未确认。已保留候选回执，可按同一 PR 和 HEAD 重新交付。', file=sys.stderr)
        sys.exit(12)
    except (Unknown, OSError, ValueError, TypeError, subprocess.SubprocessError, urllib.error.URLError):
        # 不输出原HTTP body/子进程输出/事实正文，以免把敏感上下文带进日志。
        print('SHIP_UNKNOWN: 候选交付未确认；保留工作树和Task进行中，交watchdog核对', file=sys.stderr)
        sys.exit(12)
