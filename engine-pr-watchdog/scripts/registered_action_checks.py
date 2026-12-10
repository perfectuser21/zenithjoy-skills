"""Verify the native Actions jobs and commit statuses counted in GitHub's PR rollup."""

import json
import re
import subprocess
from urllib.parse import quote

GITHUB_ACTIONS = 15368
STATUSES = {'poteto/independent-e2e-v1'}
SHA = re.compile(r'[0-9a-f]{40}')


def require(condition):
    if not condition:
        raise ValueError('原生检查证据不足')


def checks_access_denied(repo, head):
    if not SHA.fullmatch(head) or not re.fullmatch(r'[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+', repo):
        return False
    result = subprocess.run(
        ['gh', 'api', '--include', f'repos/{repo}/commits/{head}/check-runs?per_page=1'],
        capture_output=True,
        text=True,
        timeout=12,
    )
    headers, _, body = result.stdout.partition('\n\n')
    try:
        return (
            result.returncode == 1
            and re.match(r'HTTP/[\d.]+ 403(?: |$)', headers) is not None
            and re.search(r'^x-accepted-github-permissions:\s*checks=read\s*$', headers, re.I | re.M)
            is not None
            and json.loads(body)['message']
            in (
                'Resource not accessible by personal access token',
                'Resource not accessible by integration',
            )
        )
    except (ValueError, KeyError, TypeError):
        return False


def required_contexts(config, *, ruleset=False):
    result = {}
    if config is None:
        return result
    checks = config['required_status_checks' if ruleset else 'checks']
    require(isinstance(checks, list))
    for entry in checks:
        name = entry['context']
        app_key = 'integration_id' if ruleset else 'app_id'
        app = entry.get(app_key) if ruleset else entry[app_key]
        require(isinstance(name, str) and name and name not in result)
        require(app is None or type(app) is int and app in (-1, GITHUB_ACTIONS))
        result[name] = app
    if not ruleset:
        require(isinstance(config['contexts'], list) and set(config['contexts']) == set(result))
    return result


def collection(gh, path, key, revision=None):
    pages = gh('--paginate', '--slurp', path)
    require(isinstance(pages, list) and pages)
    count = pages[0]['total_count']
    require(type(count) is int and count >= 0)
    rows = []
    for page in pages:
        require(page['total_count'] == count and isinstance(page[key], list))
        if revision is not None:
            require(page['sha'] == revision)
        rows.extend(page[key])
    require(len(rows) == count)
    return rows


def workflow_source(gh, repo, pr, run):
    record = gh(f'repos/{repo}/actions/workflows/{run["workflow_id"]}')
    path = run['path']
    require(record['id'] == run['workflow_id'] and record['state'] == 'active' and record['path'] == path)
    approved = pr['baseRefOid'] if pr['state'] == 'OPEN' else pr['mergeCommit']['oid']

    def blob(ref):
        entry = gh(f'repos/{repo}/contents/{quote(path,safe="/")}?ref={ref}')
        require(entry['type'] == 'file' and entry['path'] == path and SHA.fullmatch(entry['sha']))
        return entry['sha']

    source = blob(approved)
    require(blob(pr['headRefOid']) == source and run.get('referenced_workflows') == [])
    linked = run['pull_requests']
    require(isinstance(linked, list))
    if not linked:
        linked_pages = gh(
            '--paginate', '--slurp', f'repos/{repo}/commits/{pr["headRefOid"]}/pulls?per_page=100'
        )
        require(
            isinstance(linked_pages, list)
            and linked_pages
            and all(isinstance(p, list) for p in linked_pages)
        )
        linked = [entry for page in linked_pages for entry in page]
    require(len(linked) == 1 and linked[0]['number'] == pr['number'])
    pull = linked[0]
    for key, ref, sha in [('head', 'headRefName', 'headRefOid'), ('base', 'baseRefName', 'baseRefOid')]:
        part = pull[key]
        require(part['ref'] == pr[ref] and part['sha'] == pr[sha])
        identity = part['repo']
        if 'full_name' in identity:
            require(identity['full_name'] == repo)
        else:
            require(type(identity['id']) is int and identity['id'] == run['repository']['id'])
    return source, record, linked


def verify_actions(gh, repo, pr, rollup, required):
    require(rollup['state'] == 'SUCCESS')
    counts = rollup['contexts']
    check_count, status_count, total = (
        counts[k] for k in ('checkRunCount', 'statusContextCount', 'totalCount')
    )
    require(
        all(type(n) is int and n >= 0 for n in (check_count, status_count, total))
        and check_count > 0
        and check_count + status_count == total
    )
    app = gh('apps/github-actions')
    require(
        app['id'] == GITHUB_ACTIONS
        and app['slug'] == 'github-actions'
        and app['owner']['login'] == 'github'
    )
    head = pr['headRefOid']
    runs = collection(gh, f'repos/{repo}/actions/runs?head_sha={head}&per_page=100', 'workflow_runs')
    statuses = collection(gh, f'repos/{repo}/commits/{head}/status?per_page=100', 'statuses', head)
    require(len(statuses) == status_count and len({s['context'] for s in statuses}) == status_count)
    for status in statuses:
        require(status['context'] in STATUSES and status['state'] == 'success')
    require(
        runs
        and len({r['id'] for r in runs}) == len(runs)
        and len({r['check_suite_id'] for r in runs}) == len(runs)
    )
    jobs, sources = {}, {}
    for run in runs:
        require(
            run['repository']['full_name'] == repo == run['head_repository']['full_name']
            and run['head_sha'] == head
            and run['head_branch'] == pr['headRefName']
            and run['event'] in ('pull_request', 'push')
            and run['status'] == 'completed'
            and run['conclusion'] == 'success'
            and re.fullmatch(r'\.github/workflows/[\w.-]+\.ya?ml', run['path'])
            and all(
                type(run[k]) is int and run[k] > 0
                for k in ('id', 'run_attempt', 'workflow_id', 'check_suite_id')
            )
        )
        rid, attempt = run['id'], run['run_attempt']
        sources[rid] = workflow_source(gh, repo, pr, run)
        attempt_jobs = collection(
            gh, f'repos/{repo}/actions/runs/{rid}/attempts/{attempt}/jobs?per_page=100', 'jobs'
        )
        for job in attempt_jobs:
            jid, name = job['id'], job['name']
            require(
                type(jid) is int
                and jid > 0
                and isinstance(name, str)
                and name
                and name not in jobs
                and job['head_sha'] == head
                and job['run_id'] == rid
                and job['run_attempt'] == attempt
                and job['status'] == 'completed'
                and job['conclusion'] in ('success', 'neutral', 'skipped')
                and job['check_run_url'] == f'https://api.github.com/repos/{repo}/check-runs/{jid}'
            )
            jobs[name] = job
    require(len(jobs) == check_count and len({j['id'] for j in jobs.values()}) == check_count)
    # Only first-party Actions jobs satisfy a required context. Status contexts add evidence only.
    require(set(required) <= jobs.keys() and any(j['conclusion'] == 'success' for j in jobs.values()))
    return runs, jobs, statuses, sources
