"""Verify the GitHub policy, PR identity and task scope for a registered candidate."""
import json
import re
import subprocess
import uuid
from urllib.parse import quote, unquote

EMPTY_FIELDS = 'contexts(first:1) { totalCount nodes { __typename } }'
ACTION_FIELDS = 'state contexts { totalCount checkRunCount statusContextCount }'
QUERY = """query($owner:String!,$name:String!,$number:Int!,$endCursor:String) {
  repository(owner:$owner,name:$name) { nameWithOwner pullRequest(number:$number) {
    number url state merged isDraft isCrossRepository autoMergeRequest { enabledAt }
    headRefName headRefOid baseRefName baseRefOid mergeable mergeStateStatus reviewDecision
    mergeCommit { oid tree { oid } parents(first:2) { nodes { oid } } }
    commits(last:1) { nodes { commit { oid tree { oid } statusCheckRollup { ROLLUP_FIELDS } } } }
    reviewThreads(first:100,after:$endCursor) { nodes { id isResolved } pageInfo { hasNextPage endCursor } }
  } }
}"""
SHA=re.compile('[0-9a-f]{40}')
NON_CI_RULES={'creation','update','deletion','non_fast_forward','required_linear_history',
              'required_signatures','pull_request','commit_message_pattern','commit_author_email_pattern',
              'committer_email_pattern','branch_name_pattern','file_path_restriction','max_file_size',
              'file_extension_restriction','max_file_path_length'}


def require(value):
    if not value:
        raise ValueError('GitHub 规则或候选无法确认')


def pages(value):
    require(isinstance(value,list) and value and all(isinstance(page,list) for page in value))
    return [row for page in value for row in page]


def empty_status_config(config):
    return isinstance(config,dict) and config.get('contexts')==[] and config.get('checks')==[]


def observe(command,repo,pr,*,actions=False):
    def gh(*args):
        return json.loads(command(['gh','api',*args]))
    branch=pr['baseRefName']
    endpoint=f'repos/{repo}/branches/{quote(branch,safe="")}'
    branch_info=gh(endpoint)
    require(branch_info['name']==branch and type(branch_info['protected']) is bool)
    tip=branch_info['commit']['sha']
    require(SHA.fullmatch(tip))
    protection=branch_info['protection']
    require(protection['enabled'] is branch_info['protected'])
    if actions:
        from registered_action_checks import required_contexts, verify_actions
        required=required_contexts(protection['required_status_checks'])
    else:
        require(empty_status_config(protection['required_status_checks']))
    classic=None
    if branch_info['protected']:
        classic=gh(endpoint+'/protection')
        require(unquote(classic['url'])==f'https://api.github.com/repos/{repo}/branches/{branch}/protection'
                and type(classic['enforce_admins']['enabled']) is bool)
        if actions:
            require(required==required_contexts(classic.get('required_status_checks')))
        else:
            require('required_status_checks' not in classic or empty_status_config(classic['required_status_checks']))
    else:
        require(protection['required_status_checks']['enforcement_level']=='off')
    listed=pages(gh('--paginate','--slurp',f'repos/{repo}/rulesets?includes_parents=true'))
    for item in listed:
        require(type(item['id']) is int and isinstance(item['updated_at'],str)
                and item['enforcement'] in ('active','evaluate','disabled'))
    rules=pages(gh('--paginate','--slurp',f'repos/{repo}/rules/branches/{quote(branch,safe="")}'))
    active_ids={item['id'] for item in listed if item['enforcement']=='active'}
    for rule in rules:
        require(rule['ruleset_id'] in active_ids)
        if actions and rule['type']=='required_status_checks':
            required.update(required_contexts(rule['parameters'],ruleset=True))
        else:
            require(rule['type'] in NON_CI_RULES)
    owner,name=repo.split('/')
    query=QUERY.replace('ROLLUP_FIELDS', ACTION_FIELDS if actions else EMPTY_FIELDS)
    graph=gh('graphql','--paginate','--slurp','-f','query='+query,'-f','owner='+owner,
             '-f','name='+name,'-F','number='+str(pr['number']))
    require(isinstance(graph,list) and graph)
    current=None
    seen=set()
    for i,page in enumerate(graph):
        require(not page.get('errors') and page['data']['repository']['nameWithOwner']==repo)
        row=dict(page['data']['repository']['pullRequest'])
        threads=row.pop('reviewThreads')
        require(isinstance(threads['nodes'],list) and threads['pageInfo']['hasNextPage'] is (i<len(graph)-1))
        for thread in threads['nodes']:
            require(thread['isResolved'] is True and isinstance(thread['id'],str) and thread['id'] and thread['id'] not in seen)
            seen.add(thread['id'])
        require(current is None or row==current)
        current=row
    require(all(current[k]==pr[k] for k in ('number','url','state','headRefName','headRefOid','baseRefName','baseRefOid')))
    require(current['isDraft'] is False and current['isCrossRepository'] is False and current['autoMergeRequest'] is None
            and current['reviewDecision'] in (None,'','APPROVED'))
    reviews=(classic or {}).get('required_pull_request_reviews') or {}
    review_rules=[r['parameters'] for r in rules if r['type']=='pull_request']
    if any(r.get('required_approving_review_count',0)>0 or r.get('require_code_owner_review') or
           r.get('require_code_owner_reviews') or r.get('require_last_push_approval') for r in [reviews,*review_rules]):
        require(current['reviewDecision']=='APPROVED')
    commit,=current['commits']['nodes']
    commit=commit['commit']
    require(commit['oid']==pr['headRefOid'] and SHA.fullmatch(commit['tree']['oid']))
    rollup=commit['statusCheckRollup']
    action_evidence=None
    if actions:
        action_evidence=verify_actions(gh,repo,pr,rollup,required)
    elif rollup is not None:
        contexts=rollup['contexts']
        require(type(contexts['totalCount']) is int and contexts['totalCount']==0
                and contexts['nodes']==[])
    if pr['state']=='OPEN':
        require(current['merged'] is False and current['mergeable']=='MERGEABLE' and current['mergeStateStatus']=='CLEAN'
                and current['mergeCommit'] is None and tip==pr['baseRefOid'])
    else:
        merge=current['mergeCommit']
        require(pr['state']=='MERGED' and current['merged'] is True and merge['oid']==pr['mergeCommit']['oid']
                and merge['parents']['nodes'][0]['oid']==pr['baseRefOid'] and merge['tree']['oid']==commit['tree']['oid'])
        if tip!=merge['oid']:
            compare=gh(f'repos/{repo}/compare/{merge["oid"]}...{tip}')
            require(compare['status']=='ahead' and compare['merge_base_commit']['sha']==merge['oid'])
    return branch_info,classic,listed,rules,current,seen,action_evidence


def no_required_checks(command,repo,pr):
    try:
        return observe(command,repo,pr)==observe(command,repo,pr)
    except (OSError,subprocess.SubprocessError,ValueError,TypeError,KeyError,IndexError,AttributeError):
        return False


def actions_prove_checks(command,repo,pr):
    try:
        return observe(command,repo,pr,actions=True)==observe(command,repo,pr,actions=True)
    except (OSError,subprocess.SubprocessError,ValueError,TypeError,KeyError,IndexError,AttributeError):
        return False


def is_registered_coding(task):
    return (task.get('task_type') == 'codex_dev'
            and (task.get('payload') or {}).get('registered_coding') is True)


def is_uuid(value):
    try:
        return isinstance(value, str) and str(uuid.UUID(value)) == value
    except (AttributeError, TypeError, ValueError):
        return False


def registered_scope_matches(ship, task, identity):
    payload = task.get('payload') or {}
    candidate = (task.get('result') or {}).get('ship_candidate')
    run_id = payload.get('current_run_id')
    return (is_registered_coding(task) and is_uuid(run_id) and isinstance(candidate, dict)
            and candidate.get('task_id') == task['id'] and candidate.get('current_run_id') == run_id
            and payload.get('base_repo') == identity['repo']
            and all(candidate.get(key) == value for key, value in identity.items()))


def registered_pr_ready(ship, task, identity, pr):
    checks = pr.get('statusCheckRollup')
    restricted = pr.get('_registered_checks_restricted') is True
    payload = task.get('payload') or {}
    if (not registered_scope_matches(ship, task, identity)
            or not isinstance(pr.get('baseRefName'), str) or not pr['baseRefName']
            or not isinstance(pr.get('headRefName'), str) or not pr['headRefName']
            or payload.get('base_ref') != 'refs/heads/' + pr['baseRefName']
            or payload.get('branch') != pr['headRefName']
            or not isinstance(pr.get('baseRefOid'), str) or not SHA.fullmatch(pr['baseRefOid'])
            or pr['baseRefOid'] != payload.get('base_sha')
            or pr.get('reviewDecision') not in (None, '', 'APPROVED')
            or (not restricted and not isinstance(checks, list))):
        return False
    if restricted or checks == []:
        try:
            verify=actions_prove_checks if restricted else no_required_checks
            return verify(ship.command,identity['repo'],pr)
        except ship.Unknown:
            return False
    return native_checks_pass(checks)


def native_checks_pass(checks):
    if not isinstance(checks, list):
        return False
    passed = False
    for check in checks:
        if not isinstance(check, dict):
            return False
        if check.get('__typename') == 'CheckRun':
            if (check.get('status') != 'COMPLETED'
                    or check.get('conclusion') not in ('SUCCESS', 'NEUTRAL', 'SKIPPED')):
                return False
            passed |= check['conclusion'] == 'SUCCESS'
        elif check.get('__typename') == 'StatusContext':
            if check.get('state') != 'SUCCESS':
                return False
            context = check.get('context', '')
            if not isinstance(context, str):
                return False
            passed |= not context.startswith('poteto/')
        else:
            return False
    return passed
