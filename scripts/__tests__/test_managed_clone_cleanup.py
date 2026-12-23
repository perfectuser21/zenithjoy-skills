"""Exercise watchdog Step 5 in real managed Git repositories."""
import contextlib
import hashlib
import http.server
import json
import os
from pathlib import Path
import shlex
import shutil
import subprocess
import tempfile
import threading
import unittest

ROOT = Path(__file__).resolve().parents[2]
SKILL = ROOT / 'engine-pr-watchdog/SKILL.md'
TASK = '15931ded-fb89-4954-a841-699503755420'
RUN = '4928ffee-0806-4d02-9c89-313596ad3abe'
BRANCH = 'cp-managed-candidate'


def git(repo, *args, check=True):
    return subprocess.run(
        ['git', '-C', str(repo), '-c', 'commit.gpgsign=false', '-c', 'core.hooksPath=/dev/null', *args], check=check, capture_output=True, text=True,
    )


@contextlib.contextmanager
def serve_task(task):
    class Brain(http.server.BaseHTTPRequestHandler):
        def log_message(self, *_args):
            pass

        def send_task(self):
            self.send_response(200)
            self.end_headers()
            self.wfile.write(json.dumps(task).encode())

        def do_GET(self):
            if self.path == f'/api/brain/tasks/{TASK}':
                self.send_task()
            else:
                self.send_error(404)

        def do_PATCH(self):
            patch = json.loads(self.rfile.read(int(self.headers['Content-Length'])))
            task['result'].update(patch['result'])
            task['status'] = patch.get('status', task['status'])
            if task['status'] == 'completed':
                task['claimed_by'] = None
            self.send_task()

    with http.server.ThreadingHTTPServer(('127.0.0.1', 0), Brain) as server:
        worker = threading.Thread(target=server.serve_forever, daemon=True)
        worker.start()
        try:
            yield f'http://127.0.0.1:{server.server_port}'
        finally:
            server.shutdown()
            worker.join()


class ManagedCloneCleanupTest(unittest.TestCase):
    def run_step(self, mode, *, product='workspace', bound=False):
        with tempfile.TemporaryDirectory(prefix='managed-clone-') as temp:
            fixtures = Path(temp).resolve()
            if product == 'registered':
                managed_root = fixtures / 'registered-products'
                managed = managed_root / 'perfectuser21' / 'zenithjoy-skills' / TASK / RUN
            else:
                managed_root = fixtures / f'{product}-managed'
                managed = managed_root / TASK
            managed.mkdir(parents=True, mode=0o700)
            default = 'main' if product == 'workspace' else 'master'
            repo_slug = f'perfectuser21/zenithjoy-{product}'
            if product == 'registered':
                default = 'main'
                repo_slug = 'perfectuser21/zenithjoy-skills'
            source = fixtures / 'source'
            source.mkdir()
            git(source, 'init', '--initial-branch', default)
            git(source, 'config', 'user.email', 'fixture@example.test')
            git(source, 'config', 'user.name', 'Fixture')
            (source / '.gitignore').write_text('.dev-mode.*\n')
            git(source, 'add', '.gitignore')
            git(source, 'commit', '-m', 'Base')
            base = git(source, 'rev-parse', 'HEAD').stdout.strip()
            git(source, 'switch', '-c', BRANCH)
            (source / 'README.md').write_text('accepted evidence\n')
            git(source, 'add', 'README.md')
            git(source, 'commit', '-m', 'Candidate')
            head = git(source, 'rev-parse', 'HEAD').stdout.strip()
            git(source, 'switch', default)
            git(source, 'merge', '--squash', BRANCH)
            if mode == 'wrong-tree':
                (source / 'README.md').write_text('different tree\n')
                git(source, 'add', 'README.md')
            git(source, 'commit', '-m', 'Squash accepted changes')
            merge = git(source, 'rev-parse', 'HEAD').stdout.strip()
            if mode == 'remote-default-advanced':
                git(source,'commit','--allow-empty','-m','Next change on default')
            if mode == 'remote-default-rewritten':
                git(source,'reset','--hard',base)
            default_tip=git(source,'rev-parse','HEAD').stdout.strip()
            repository = managed / 'repository'
            if mode == 'linked':
                git(source, 'remote', 'add', 'origin', f'https://github.com/{repo_slug}.git')
                git(source, 'worktree', 'add', str(repository), BRANCH)
            else:
                git(source, 'clone', '--no-local', '--single-branch', '--branch', default, '.', str(repository))
                git(repository, 'fetch', str(source), BRANCH)
                git(repository, 'switch', '-c', BRANCH, 'FETCH_HEAD')
            git(repository, 'remote', 'set-url', 'origin', f'https://github.com/{repo_slug}.git')
            marker = repository / f'.dev-mode.{BRANCH}'
            marker.write_text(f'task_id: {TASK}\n')
            if mode == 'dirty':
                (repository / 'keep.txt').write_text('untracked user work\n')
            elif mode == 'another-worktree':
                git(repository, 'worktree', 'add', '--detach', str(fixtures / 'other'), head)
            elif mode == 'symbolic-branch':
                git(repository, 'switch', '--detach', head)
                git(repository, 'branch', 'cp-keep-user-branch', head)
                git(repository, 'symbolic-ref', f'refs/heads/{BRANCH}', 'refs/heads/cp-keep-user-branch')
            elif mode == 'different-local-branch':
                git(repository, 'switch', '-c', 'cp-different-local-branch')
            path = str(repository / 'README.md')
            evidence = {'path': path, 'sha256': hashlib.sha256(Path(path).read_bytes()).hexdigest(),
                        'command': 'verify', 'result': 'PASS', 'verifier': 'reviewer', 'head_sha': head}
            url = f'https://github.com/{repo_slug}/pull/7'
            candidate = {'task_id': TASK, 'repo': repo_slug, 'pr_number': 7, 'pr_url': url, 'head_sha': head,
                         'actor': 'agent', 'schema_version': 1, 'stage': 'candidate',
                         'pr_state': 'OPEN', 'merged': False, 'evidence': [evidence],
                         'current_run_id': RUN, 'dod_evidence': {'checked': evidence['sha256']}}
            if bound:
                marker.write_text(f'task_id: {TASK}\nbranch: {BRANCH}\n')
                candidate['branch'] = BRANCH
            scope = ['skill_acceptance'] if product == 'workspace' else ['toonflow_managed_coding']
            task = {
                'id': TASK, 'status': 'in_progress', 'task_type': 'codex_dev', 'claimed_by': 'agent',
                'payload': {'repo': repo_slug.split('/')[1], 'base_repo': repo_slug, 'branch': BRANCH,
                            'work_kind': 'coding_mutation', 'base_ref': f'refs/heads/{default}',
                            'map_scope': scope, 'base_sha': base, 'current_run_id': RUN},
                'result': {
                    'ship_candidate': candidate,
                    'coding_pathway_selection': {'actor': 'agent', 'playbook': 'bug-fix',
                                                 'source_revision': base, 'intent': 'fix', 'acceptance': ['checked']},
                },
            }
            if mode == 'pending':
                candidate['dod_evidence'] = {}
            if mode == 'wrong-task-branch':
                task['payload']['branch'] = 'cp-unrelated'
            checks = [{'__typename': 'CheckRun', 'name': 'Toonflow PR regression', 'workflowName': 'Server build',
                       'status': 'COMPLETED', 'conclusion': 'SUCCESS'}]
            if product == 'registered':
                task['payload']['registered_coding'] = True
            if mode.endswith('no-verifier'):
                del evidence['verifier'], evidence['head_sha']
            if mode == 'wrong-run':
                task['payload']['current_run_id'] = '00000000-0000-4000-8000-000000000001'
            if mode == 'wrong-repo':
                task['payload']['base_repo'] = 'perfectuser21/unrelated'
            pr = {'number': 7, 'url': url, 'state': 'MERGED', 'headRefOid': head, 'mergeCommit': {'oid': merge},
                  'headRefName': BRANCH, 'baseRefName': default, 'baseRefOid': base,
                  'isCrossRepository': mode == 'cross-repo', 'isDraft': False, 'autoMergeRequest': None,
                  'reviewDecision': '' if product == 'registered' else 'APPROVED',
                  'statusCheckRollup': checks}
            if mode == 'registered-unapproved':
                pr['reviewDecision'] = 'REVIEW_REQUIRED'
            if mode in ('registered-ci-failed', 'workspace-ci-failed'):
                checks[0]['conclusion'] = 'FAILURE'
            if mode == 'wrong-baseline':
                pr['baseRefOid'] = 'c' * 40
            if mode.startswith('no-checks'):
                pr['statusCheckRollup']=[]
                tree=git(source,'rev-parse',f'{merge}^{{tree}}').stdout.strip()
                pull={**pr,'merged':True,'mergeable':'UNKNOWN','mergeStateStatus':'UNKNOWN',
                      'reviewThreads':{'nodes':[],'pageInfo':{'hasNextPage':False}},
                      'commits':{'nodes':[{'commit':{'oid':head,'tree':{'oid':tree},'statusCheckRollup':None}}]},
                      'mergeCommit':{'oid':merge,'tree':{'oid':tree},'parents':{'nodes':[{'oid':base}]}}}
                if mode.startswith('no-checks-open'):
                    pr.update(state='OPEN',mergeable='MERGEABLE',mergeStateStatus='CLEAN',mergeCommit=None)
                    pull.update(state='OPEN',merged=False,mergeable='MERGEABLE',mergeStateStatus='CLEAN',mergeCommit=None)
                if '-actions-' in mode:
                    from test_watchdog_action_checks import ActionFixture
                    from test_watchdog_empty_checks import HEAD, BASE, REPO
                    action=ActionFixture(pr['state'])
                    def materialize(value):
                        return json.loads(json.dumps(value).replace(REPO,repo_slug).replace(HEAD,head)
                            .replace(BASE,base).replace('release%2Fone',default).replace('release/one',default).replace('cp-owner',BRANCH))
                    if mode.endswith('missing'):
                        action.job['name']='optional'
                    (fixtures/'restricted').touch()
                    del pr['statusCheckRollup']
                    pull['commits']['nodes'][0]['commit']['statusCheckRollup']=action.rollup
                    def write_response(label,value):
                        (fixtures/(label+'.json')).write_text(json.dumps(materialize(value)))
                    write_response('classic', action.classic)
                    write_response('workflow',action.workflow_source)
                    write_response('app',{'id':15368,'slug':'github-actions','owner':{'login':'github'}})
                    write_response('blob',{'type':'file','path':action.workflow['path'],'sha':action.source_tree})
                    write_response('pulls',action.pulls)
                    write_response('runs',[{'total_count':1,'workflow_runs':action.runs}])
                    write_response('jobs',[{'total_count':1,'jobs':action.jobs}])
                    write_response('statuses',[{'sha':head,'total_count':0,'statuses':[]}])
                (fixtures/'graph.json').write_text(json.dumps([{'data':{'repository':{
                    'nameWithOwner':repo_slug,'pullRequest':pull}}}]))
                (fixtures/'branch.json').write_text(json.dumps({'name':default,'commit':{'sha':base if pr['state']=='OPEN' else merge},'protected':False,
                    'protection':{'enabled':False,'required_status_checks':{'enforcement_level':'off','checks':[],'contexts':[]}}}))
                if '-actions-' in mode:
                    branch=json.loads((fixtures/'branch.json').read_text())
                    branch.update(protected=True,protection=materialize(action.branch['protection']))
                    (fixtures/'branch.json').write_text(json.dumps(branch))
            if mode.startswith('workspace-open'):
                pr.update(state='OPEN', mergeCommit=None)
                if mode.endswith('reserved'):
                    pr['autoMergeRequest'] = {}
                if mode.endswith('drift'):
                    pr['baseRefOid'] = 'c' * 40
                if mode.endswith('run'):
                    candidate['current_run_id'] = 'different'
                if mode.endswith('revalidated'):
                    task['payload']['base_sha'] = 'c' * 40
                    evidence['base_sha'] = base
            (fixtures / 'pr.json').write_text(json.dumps(pr))
            (fixtures / 'merge.json').write_text(json.dumps(
                {'sha': merge, 'tree': {'sha': git(source, 'rev-parse', f'{merge}^{{tree}}').stdout.strip()}}))
            gh = fixtures / 'gh'
            gh.write_text(
                '#!/bin/bash\n'
                'case "${!#}" in\n'
                '  "repos/$FIXTURE_REPO/compare/$FIXTURE_MERGE...$FIXTURE_TIP") cat "$FIXTURE_DIR/compare.json"; exit;;\n'
                '  "repos/$FIXTURE_REPO/branches/$FIXTURE_BRANCH") cat "$FIXTURE_DIR/candidate-branch.json"; exit;;\n'
                '  "repos/$FIXTURE_REPO/rules/branches/$FIXTURE_BRANCH") [[ "$FIXTURE_MODE" == remote-rules ]] && echo "[[{}]]" || echo "[[]]"; exit;;\n'
                '  "repos/$FIXTURE_REPO/pulls?state=open&head="*) [[ "$FIXTURE_MODE" == remote-shared-head ]] && echo "[[{}]]" || echo "[[]]"; exit;;\n'
                '  "repos/$FIXTURE_REPO/pulls?state=open&base="*) [[ "$FIXTURE_MODE" == remote-unknown ]] && exit 1; [[ "$FIXTURE_MODE" == remote-shared-base ]] && echo "[[{}]]" || echo "[[]]"; exit;;\n'
                'esac\n'
                'if [[ -f "$FIXTURE_DIR/restricted" ]]; then\n'
                '  if [[ "$1 $2" == "pr view" && "$*" == *statusCheckRollup* ]]; then exit 1; fi\n'
                '  case "${!#}" in\n'
                '    */check-runs[?]*) printf "HTTP/2.0 403 Forbidden\\nX-Accepted-Github-Permissions: checks=read\\n\\n"; '
                'echo \'{"message":"Resource not accessible by personal access token"}\'; exit 1;;\n'
                '    apps/github-actions) data=app;; */actions/workflows/*) data=workflow;; */contents/*) data=blob;;\n'
                '    */pulls[?]*) data=pulls;; */actions/runs[?]*) data=runs;; */attempts/*/jobs[?]*) data=jobs;;\n'
                '    */status[?]*) data=statuses;; */branches/*/protection) data=classic;;\n'
                '  esac\n'
                '  if [[ -n "$data" ]]; then cat "$FIXTURE_DIR/$data.json"; exit; fi\n'
                'fi\n'
                'if [[ "$1 $2" == "pr view" && "$3" == 7 && "$4" == "--repo" && "$5" == "$FIXTURE_REPO" ]]; then\n'
                '  cat "$FIXTURE_DIR/pr.json"\n'
                'elif [[ "${!#}" == "repos/$FIXTURE_REPO/rulesets?includes_parents=true" ]]; then echo "[[]]"\n'
                'elif [[ "$1 $2" == "api graphql" ]]; then cat "$FIXTURE_DIR/graph.json"\n'
                'elif [[ "${!#}" == "repos/$FIXTURE_REPO/rules/branches/$FIXTURE_DEFAULT" ]]; then echo "[[]]"\n'
                'elif [[ "${!#}" == "repos/$FIXTURE_REPO/branches/$FIXTURE_DEFAULT" ]]; then cat "$FIXTURE_DIR/branch.json"\n'
                'elif [[ "$1" == api && "$2" == "repos/$FIXTURE_REPO" ]]; then\n'
                '  printf "{\\"default_branch\\":\\"%s\\"}" "$FIXTURE_DEFAULT"\n'
                'elif [[ "$1" == api && "$2" == "repos/$FIXTURE_REPO/git/commits/$FIXTURE_MERGE" ]]; then\n'
                '  cat "$FIXTURE_DIR/merge.json"\n'
                'else\n  exit 23\nfi\n')
            gh.chmod(0o755)
            if mode == 'race-checkout':
                wrapper = fixtures / 'git'
                actual_git = shlex.quote(shutil.which('git'))
                wrapper.write_text(
                    '#!/bin/bash\n'
                    f'if [[ "$3" == update-ref ]]; then {actual_git} "$1" "$2" -c core.hooksPath=/dev/null switch {BRANCH} >&2; fi\n'
                    f'exec {actual_git} "$@"\n')
                wrapper.chmod(0o755)
            if product == 'registered':
                remote = fixtures / 'remote.git'
                git(source, 'clone', '--bare', '--no-local', '.', str(remote))
                if mode in ('remote-moved', 'remote-absent'):
                    if mode == 'remote-moved':
                        git(remote, 'update-ref', f'refs/heads/{BRANCH}', merge)
                    else:
                        git(remote, 'update-ref', '-d', f'refs/heads/{BRANCH}', head)
                if mode == 'remote-pushurl':
                    git(repository, 'config', 'remote.origin.pushurl', 'https://github.com/other/example.git')
                if mode == 'remote-rewrite':
                    git(repository, 'config', 'url.https://github.com/other/example.git.pushInsteadOf',
                        f'https://github.com/{repo_slug}.git')
                # 将已验证的 GitHub 传输边界接到本地 bare 仓；实际 ref 通告、push CAS 与读回均由 Git 执行。
                wrapper = fixtures / 'git'
                actual = shutil.which('git')
                wrapper.write_text("""#!/usr/bin/env python3
import os, subprocess, sys
from pathlib import Path
args=sys.argv[1:]
real=os.environ['FIXTURE_GIT']
root=Path(os.environ['FIXTURE_DIR'])
mode=os.environ['FIXTURE_MODE']
if 'ls-remote' in args or 'push' in args:
    if 'origin' not in args: sys.exit(77)
    args[args.index('origin')]=str(root/'remote.git')
    if 'push' in args:
        (root/'pushes').open('a').write('push\\n')
        if mode=='remote-race':
            subprocess.run([real,'-C',str(root/'remote.git'),'update-ref','refs/heads/'+os.environ['FIXTURE_BRANCH'],os.environ['FIXTURE_MERGE']],check=True)
        if mode=='remote-failure':sys.exit(75)
        if mode=='remote-ack-lost':
            subprocess.run([real,*args],check=True)
            sys.exit(75)
    elif mode=='remote-readback' and (root/'pushes').exists() and not (root/'readback-failed').exists():
        (root/'readback-failed').touch()
        sys.exit(75)
os.execv(real,[real,*args])
""")
                wrapper.chmod(0o755)
                metadata = {'name':BRANCH,'commit':{'sha':head},'protected':mode=='remote-protected'}
                (fixtures/'candidate-branch.json').write_text(json.dumps(metadata))
                included=git(source,'merge-base','--is-ancestor',merge,default_tip,check=False).returncode==0
                (fixtures/'compare.json').write_text(json.dumps({'status':'ahead' if included else 'behind',
                    'merge_base_commit':{'sha':git(source,'merge-base',merge,default_tip).stdout.strip()}}))
            shell = SKILL.read_text().split('## Step 5:', 1)[1].split('```bash\n', 1)[1].split('```', 1)[0]
            with serve_task(task) as brain:
                fields = {'WORKTREE_PATH': repository, 'DEV_MODE_FILE': marker, 'LOADED_SKILL_MD': SKILL,
                          'BRAIN_URL': brain, 'REPO': repo_slug, 'PR_NUMBER': '7'}
                assignments = '\n'.join(f'{k}={shlex.quote(str(v))}' for k, v in fields.items())
                env = {**os.environ, 'PATH': f'{fixtures}{os.pathsep}{os.environ["PATH"]}',
                       'FIXTURE_DIR': str(fixtures), 'FIXTURE_REPO': repo_slug, 'FIXTURE_MERGE': merge,
                       'FIXTURE_DEFAULT': 'develop' if mode == 'wrong-default' else default,
                       'WORKTREE_BASE':str(managed_root if mode=='registered-aggregate' else fixtures if mode=='registered-wrong-root' else managed),
                       'FIXTURE_BRANCH':BRANCH,'FIXTURE_TIP':default_tip,'FIXTURE_MODE':mode,'FIXTURE_GIT':shutil.which('git'),
                       'GIT_ALLOW_PROTOCOL':'file','WATCHDOG_FACTS_FILE': ''}
                if mode.startswith(('no-checks-open', 'workspace-open')):
                    flag = ('--observe-workspace' if product == 'workspace' else
                            '--observe-registered-actions' if '-actions-' in mode else '--observe-registered-empty')
                    result = subprocess.run(['python3', SKILL.parent/'scripts/record-terminal.py',
                        '--loaded-skill', SKILL, '--worktree', repository, '--dev-mode', marker, '--repo', repo_slug,
                        '--pr', '7', '--expected-head', head, '--brain-url', brain, flag],
                        cwd=fixtures, env=env, text=True, capture_output=True, timeout=8)
                    if product == 'workspace':
                        valid = mode.endswith(('ready', 'revalidated'))
                        self.assertEqual(result.returncode, 0 if valid else 12, result.stderr)
                        if valid:
                            self.assertEqual(json.loads(result.stdout)['head_sha'], head)
                    else:
                        self.assertEqual(result.returncode, 0, result.stderr)
                        if '-actions-' in mode:
                            self.assertIs(json.loads(result.stdout)['_registered_actions_verified'], not mode.endswith('missing'))
                        else:
                            self.assertEqual(result.stdout.strip(), 'READY')
                    self.assertEqual(task['status'],'in_progress')
                    return
                result = subprocess.run(['bash', '-c', assignments + '\n' + shell], cwd=fixtures,
                                        env=env, text=True, capture_output=True, timeout=8)
                if mode in ('remote-readback','remote-ack-lost'):
                    self.assertEqual(result.returncode,12,result.stderr)
                    self.assertEqual(task['status'],'in_progress')
                    self.assertNotIn('handoff',task['result'])
                    self.assertTrue(task['result']['ship_terminal']['pending_criteria'])
                    self.assertEqual(git(repository,'rev-parse',f'refs/heads/{BRANCH}').stdout.strip(),head)
                if mode in ('repeat','remote-readback','remote-ack-lost'):
                    if mode == 'repeat':
                        self.assertEqual(result.returncode, 0, result.stderr)
                        if bound == 'interrupted':
                            git(repository, 'branch', BRANCH, head)
                    result = subprocess.run(['bash', '-c', assignments + '\n' + shell], cwd=fixtures,
                                            env=env, text=True, capture_output=True, timeout=8)
            retained = mode in ('remote-moved','remote-race','remote-protected','remote-rules','remote-shared-head',
                                'remote-shared-base','remote-failure','remote-unknown','remote-pushurl','remote-rewrite','remote-default-rewritten')
            retained = retained or (product == 'registered' and mode in ('wrong-repo','wrong-default','wrong-run','registered-wrong-root'))
            retained = retained or (product == 'workspace' and mode in ('wrong-task-branch', 'cross-repo'))
            self.assertEqual(result.returncode,12 if retained else 0,result.stderr)
            if product == 'registered':
                retired = mode in ('no-checks-actions-ready','no-checks-ready','clean','repeat','remote-absent','remote-readback','remote-ack-lost','remote-default-advanced','registered-aggregate')
                seen = git(remote,'show-ref','--verify',f'refs/heads/{BRANCH}',check=False)
                self.assertEqual(seen.returncode != 0, retired, result.stderr)
                if not retired:
                    self.assertEqual(seen.stdout.split()[0],merge if mode in ('remote-race','remote-moved') else head)
                self.assertEqual(git(remote,'rev-parse',f'refs/heads/{default}').stdout.strip(),default_tip)
                pushes=fixtures/'pushes'
                self.assertEqual(len(pushes.read_text().splitlines()) if pushes.exists() else 0,
                                 int((retired and mode!='remote-absent') or mode in ('remote-failure','remote-race')))
            waiting = mode in ('no-checks-actions-missing', 'no-checks-no-verifier', 'pending', 'registered-no-verifier',
                               'registered-unapproved', 'registered-ci-failed', 'workspace-ci-failed', 'wrong-baseline')
            waiting = waiting or (product == 'registered' and mode == 'wrong-task-branch')
            self.assertEqual(task['status'], 'in_progress' if waiting or retained else 'completed')
            if mode == 'linked':
                self.assertFalse(repository.exists())
                return
            self.assertEqual(Path(path).read_text(), 'accepted evidence\n')
            self.assertEqual(git(repository, 'rev-parse', '--verify', 'HEAD', check=False).stdout.strip(), head)
            self.assertEqual(git(repository, 'show-ref', '--verify', f'refs/heads/{default}').returncode, 0)
            candidate_present = git(repository, 'show-ref', '--verify', f'refs/heads/{BRANCH}',
                                    check=False).returncode == 0
            self.assertEqual(candidate_present, mode not in ('no-checks-actions-ready', 'no-checks-ready', 'clean', 'repeat','remote-absent','remote-readback','remote-ack-lost','remote-default-advanced','registered-aggregate'), result.stdout + result.stderr)
            if mode == 'symbolic-branch':
                self.assertEqual(git(repository, 'rev-parse', 'cp-keep-user-branch').stdout.strip(), head)

    def test_completed_exact_squash_retires_the_branch_and_preserves_the_checkout(self):
        for product in ('workspace', 'toonflow', 'registered'):
            with self.subTest(product=product):
                self.run_step('clean', product=product)

    def test_registered_remote_is_retired_idempotently_and_uncertainty_is_recoverable(self):
        for mode in ('registered-aggregate','registered-wrong-root','repeat','remote-absent','remote-moved','remote-race','remote-protected','remote-rules',
                     'remote-shared-head','remote-shared-base','remote-pushurl','remote-rewrite','remote-failure',
                     'remote-unknown','remote-readback','remote-ack-lost','remote-default-advanced','remote-default-rewritten'):
            with self.subTest(mode=mode):
                self.run_step(mode,product='registered')

    def test_replaying_cleanup_keeps_the_verified_checkout(self):
        self.run_step('repeat')
        self.run_step('repeat', bound=True)
        self.run_step('repeat', bound='interrupted')
        self.run_step('repeat', product='registered', bound=True)

    def test_ambiguous_or_incomplete_cleanup_leaves_the_local_branch(self):
        for mode in ('workspace-ci-failed', 'pending', 'wrong-tree', 'dirty', 'another-worktree', 'cross-repo',
                     'different-local-branch', 'wrong-task-branch', 'symbolic-branch'):
            with self.subTest(mode=mode):
                self.run_step(mode)

    def test_concurrent_checkout_keeps_the_current_branch(self):
        self.run_step('race-checkout')

    def test_associated_git_worktree_keeps_its_existing_cleanup(self):
        self.run_step('linked')

    def test_workspace_open_candidate_protection(self):
        for case in ('ready', 'revalidated', 'drift', 'reserved', 'run'):
            with self.subTest(case=case):
                self.run_step('workspace-open-' + case, product='workspace')

    def test_registered_empty_checks_finish_only_with_independent_verification(self):
        self.run_step('no-checks-ready',product='registered')
        self.run_step('no-checks-no-verifier',product='registered')
        for mode in ('no-checks-open-ready','no-checks-open-no-verifier'):
            with self.subTest(mode=mode):self.run_step(mode,product='registered')

    def test_restricted_checks_run_through_babysit_and_shipping(self):
        for mode in ('no-checks-actions-ready', 'no-checks-actions-missing', 'no-checks-open-actions-ready',
                     'no-checks-open-actions-no-verifier', 'no-checks-open-actions-missing'):
            with self.subTest(mode=mode):
                self.run_step(mode,product='registered')

    def test_registered_checkout_keeps_unverified_or_unrelated_branches(self):
        for mode in ('registered-no-verifier', 'registered-unapproved', 'registered-ci-failed',
                     'wrong-baseline', 'wrong-run', 'wrong-repo', 'wrong-default', 'wrong-task-branch'):
            with self.subTest(mode=mode):
                self.run_step(mode, product='registered')


if __name__ == '__main__':
    unittest.main()
