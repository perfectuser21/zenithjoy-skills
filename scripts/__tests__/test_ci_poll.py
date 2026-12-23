"""真实 ci-poll 与 watchdog 命令块回归；仅替换外部 gh/sleep。"""
import json
import re
import os
import shlex
import shutil
from pathlib import Path
import subprocess
import tempfile
import unittest
from test_watchdog_discovery import WatchdogDiscoveryTest
from test_toonflow_watchdog import ToonflowWatchdogTest

ROOT = Path(__file__).resolve().parents[2]
WORKSPACE_REPO = 'perfectuser21/zenithjoy-workspace'
TOONFLOW_REPO = 'perfectuser21/zenithjoy-toonflow'
WORKSPACE_PR = 987654321
TASK_ID = '15931ded-fb89-4954-a841-699503755420'
HEAD = 'a' * 40
BASE = 'b' * 40


def check(status='COMPLETED', conclusion='SUCCESS', name='build'):
    return {'__typename': 'CheckRun', 'name': name, 'status': status, 'conclusion': conclusion}


def snapshot(checks=None, merge='CLEAN'):
    return {'mergeStateStatus': merge, 'statusCheckRollup': [check()] if checks is None else checks}

def workspace_snapshot(**fields):
    checks = [check(name='L3 Code Gate Passed')]
    return {
        **snapshot(checks), 'number': WORKSPACE_PR, 'url': f'https://github.com/{WORKSPACE_REPO}/pull/{WORKSPACE_PR}',
        'state': 'OPEN', 'isDraft': False, 'isCrossRepository': False, 'baseRefName': 'main',
        'baseRefOid': BASE, 'headRefOid': HEAD, 'headRefName': 'cp-workspace-actual',
        'autoMergeRequest': None, **fields,
    }

def workspace_task():
    return {'id': TASK_ID, 'status': 'in_progress', 'task_type': 'codex_dev', 'claimed_by': 'worker',
        'payload': {'branch': 'cp-workspace-actual', 'base_sha': BASE}, 'result': {
            'coding_pathway_selection': {'playbook': 'feature'}, 'ship_candidate': {
                'pr_number': WORKSPACE_PR, 'repo': WORKSPACE_REPO, 'head_sha': HEAD, 'task_id': TASK_ID,
                'actor': 'worker', 'pr_state': 'OPEN', 'merged': False,
                'pr_url': f'https://github.com/{WORKSPACE_REPO}/pull/{WORKSPACE_PR}',
            },
        },
    }


class CiPollTest(unittest.TestCase):
    def run_entry(self, snapshots, *, api_exit=0, watchdog=False, state_exit=0, initial_state="OPEN", release_fixture=False, loaded_path="valid", install_dir=".agents", repo='owned/fixture', task=None, sleep_exit=0, managed=False, mode="drive", phase="babysit", expected_head=HEAD, threads=None, thread_head=HEAD, brain_url="http://localhost:5221", timeout=5):
        with tempfile.TemporaryDirectory(prefix='ci-poll-regression-') as tmp:
            base = Path(tmp)
            bin_dir = base / 'bin'
            bin_dir.mkdir()
            (base / 'fixtures.json').write_text(json.dumps(snapshots))
            (base / 'threads.json').write_text(json.dumps([{'data': {'repository': {'pullRequest': {
                'headRefOid': thread_head, 'reviewThreads': {'nodes': threads or [], 'pageInfo': {'hasNextPage': False}}}
            }}}]))
            (base / 'task.json').write_text(json.dumps(task))
            # gh fixture只交付外部响应；不包含CI成功/失败判断。
            gh = bin_dir / 'gh'
            gh.write_text('''#!/usr/bin/env python3
import json, os, pathlib, sys
p = pathlib.Path(os.environ['FIXTURE_DIR'])
args = sys.argv[1:]
with (p/'calls').open('a') as f: f.write(json.dumps(args)+'\\n')
if args[:2] == ['pr', 'merge']: sys.exit(99)
if args[:2] == ['api', 'graphql']:
    print((p/'threads.json').read_text()); sys.exit(0)
if int(os.environ['API_EXIT']): sys.exit(int(os.environ['API_EXIT']))
counter = p/'count'; n = int(counter.read_text()) if counter.exists() else 0
counter.write_text(str(n+1))
rows = json.loads((p/'fixtures.json').read_text())
row = rows[min(n, len(rows)-1)]
if os.environ['WATCHDOG_TEST'] == '1':
    if int(os.environ['STATE_EXIT']): sys.exit(int(os.environ['STATE_EXIT']))
    if isinstance(row, dict):
        repo, pr = args[args.index('--repo')+1], int(args[2])
        row = {'number': pr, 'url': f'https://github.com/{repo}/pull/{pr}',
               'state': os.environ['INITIAL_STATE'], 'headRefOid': 'a'*40, 'baseRefOid': 'b'*40,
               'headRefName': 'cp-owned', 'baseRefName': 'master' if repo.endswith('/zenithjoy-toonflow') else 'main',
               'mergeable': 'MERGEABLE',
               'reviewDecision': 'APPROVED', 'isDraft': False, 'isCrossRepository': False,
               'autoMergeRequest': None, 'mergeCommit': {'oid': 'c'*40} if os.environ['INITIAL_STATE'] == 'MERGED' else None, **row}
print(row if isinstance(row, str) else json.dumps(row))
''')
            gh.chmod(0o755)
            sleep = bin_dir / 'sleep'
            sleep.write_text('#!/bin/sh\necho sleep >> "$FIXTURE_DIR/sleeps"\nexit "$SLEEP_EXIT"\n')
            sleep.chmod(0o755)
            for name in ('git', 'curl', 'jq'):
                tool = bin_dir / name
                tool.write_text("#!/usr/bin/env python3\nimport os, pathlib, json, sys\np=pathlib.Path(os.environ['FIXTURE_DIR'])\nwith (p/'calls').open('a') as f: f.write(json.dumps(['fixture-'+pathlib.Path(sys.argv[0]).name]+sys.argv[1:])+'\\n')\nprint('{}')\n")
                tool.chmod(0o755)
            if repo == WORKSPACE_REPO and task:
                (bin_dir / 'curl').write_text('''#!/usr/bin/env python3
import pathlib, os, sys, json
root=pathlib.Path(os.environ['FIXTURE_DIR'])
with (root/'calls').open('a') as f: f.write(json.dumps(['fixture-curl']+sys.argv[1:])+'\\n')
body, status = 'task.json', '200'
sys.stdout.write((root/body).read_text() + '\\n' + status)
''')
            marker = 'task_id: ' + TASK_ID + '\nbranch: cp-workspace-actual\n' if task else 'task_id: fixture-task\n'
            if repo != WORKSPACE_REPO or task:
                (base/'dev-mode').write_text(marker)
            home = base / 'home'
            (home / 'perfect21').mkdir(parents=True)
            loaded = ROOT / 'engine-pr-watchdog/SKILL.md'
            cwd = ROOT
            if release_fixture:
                # 两个旧入口都毒化；只有当前加载Skill同release保留真实守卫。
                legacy = home / 'perfect21/zenithjoy-skills'
                (legacy / 'scripts').mkdir(parents=True)
                poison = '#!/bin/sh\necho legacy-runtime >> "$FIXTURE_DIR/poison"\nexit 0\n'
                (legacy / 'scripts/ci-poll.sh').write_text(poison)
                cwd = base / 'poisoned cwd'
                (cwd / 'scripts').mkdir(parents=True)
                (cwd / 'scripts/ci-poll.sh').write_text(poison)
                release = base / 'fixed release with spaces'
                skill = release / 'engine-pr-watchdog'
                skill.mkdir(parents=True)
                shutil.copyfile(ROOT / 'engine-pr-watchdog/SKILL.md', skill / 'SKILL.md')
                (release / 'scripts').mkdir()
                if loaded_path != 'missing_script':
                    shutil.copyfile(ROOT / 'scripts/ci-poll.sh', release / 'scripts/ci-poll.sh')
                installed = home / install_dir / 'skills/engine-pr-watchdog'
                installed.parent.mkdir(parents=True)
                installed.symlink_to(skill, target_is_directory=True)
                loaded = installed / 'SKILL.md'
                if loaded_path == 'relative':
                    loaded = Path('engine-pr-watchdog/SKILL.md')
                elif loaded_path == 'missing_skill':
                    loaded = base / 'missing/engine-pr-watchdog/SKILL.md'
                elif loaded_path == 'other_skill':
                    other = release / 'other-skill'
                    other.mkdir()
                    shutil.copyfile(skill / 'SKILL.md', other / 'SKILL.md')
                    loaded = other / 'SKILL.md'
                elif loaded_path == 'copied_skill_only':
                    installed.unlink()
                    installed.mkdir()
                    shutil.copyfile(skill / 'SKILL.md', installed / 'SKILL.md')
                elif loaded_path in ('stale_skill', 'wrong_identity'):
                    source = (skill / 'SKILL.md').read_text()
                    source = re.sub(r'^version: .+$', 'version: 0.0.0', source, flags=re.M) if loaded_path == 'stale_skill' else source.replace('name: engine-pr-watchdog', 'name: different-skill')
                    (skill / 'SKILL.md').write_text(source)
                elif loaded_path == 'escaped_script':
                    runtime = release / 'scripts/ci-poll.sh'
                    runtime.unlink()
                    runtime.symlink_to(legacy / 'scripts/ci-poll.sh')
            else:
                (home / 'perfect21/zenithjoy-skills').symlink_to(ROOT)
            env = {**os.environ, 'PATH': str(bin_dir) + ':' + os.environ['PATH'],
                   'FIXTURE_DIR': str(base), 'API_EXIT': str(api_exit),
                   'STATE_EXIT': str(state_exit), 'HOME': str(home), 'INITIAL_STATE': initial_state,
                   'WATCHDOG_TEST': '1' if watchdog else '0', 'WATCHDOG_MODE': mode,
                   'WATCHDOG_PHASE': phase, 'SLEEP_EXIT': str(sleep_exit),
                   'BRAIN_API_URL': brain_url,
                   'POTETO_WORKSPACE_MANAGED': '1' if managed else ''}
            command = ['bash', str(ROOT / 'scripts/ci-poll.sh'), '987654321', 'owned/fixture']
            if watchdog:
                text = (ROOT / 'engine-pr-watchdog/SKILL.md').read_text()
                blocks = text.split('```bash\n')
                block = next(b.split('```')[0] for b in blocks[1:] if 'EXPECTED_HEAD=<原候选完整SHA>' in b)
                block = block.replace("LOADED_SKILL_MD='<本次实际加载的SKILL.md绝对路径>'", 'LOADED_SKILL_MD=' + shlex.quote(str(loaded)))
                block = block.replace('PR_NUMBER=<PR号>', 'PR_NUMBER=987654321')
                block = block.replace('REPO=<owner/repo>', 'REPO=' + shlex.quote(repo))
                block = block.replace('WORKTREE_PATH=<worktree路径>', 'WORKTREE_PATH=/unused')
                block = block.replace('DEV_MODE_FILE=<.dev-mode文件路径>', 'DEV_MODE_FILE=' + str(base/'dev-mode'))
                block = block.replace('EXPECTED_HEAD=<原候选完整SHA>', 'EXPECTED_HEAD=' + shlex.quote(expected_head))
                command = ['bash', '-c', block]
            result = subprocess.run(command, cwd=cwd, env=env, text=True, capture_output=True, timeout=timeout)
            calls = [json.loads(x) for x in (base/'calls').read_text().splitlines()] if (base/'calls').exists() else []
            if (base/'poison').exists():
                calls += [['poison-runtime', line] for line in (base/'poison').read_text().splitlines()]
            slept = (base/'sleeps').exists()
            return result, calls, slept

    def assert_unknown(self, value, **kwargs):
        result, calls, _ = self.run_entry([value], **kwargs)
        self.assertEqual(result.returncode, 12, result.stderr)
        self.assertNotIn('CI_GREEN', result.stderr)
        self.assertNotIn('已合并', result.stdout)
        self.assertFalse(any(c[:2] == ['pr', 'merge'] for c in calls))

    def test_loaded_release_beats_poisoned_main_and_cwd(self):
        for installation in ('.agents', '.claude'):
            for value, code, api_exit in [(snapshot(), 12, 1), (snapshot(), 13, 0),
                    (snapshot([check(conclusion='FAILURE')]), 10, 0),
                    (snapshot(merge='BEHIND'), 11, 0)]:
                with self.subTest(installation=installation, code=code):
                    result, calls, _ = self.run_entry([value], watchdog=True, release_fixture=True,
                                                      install_dir=installation, api_exit=api_exit)
                    self.assertEqual(result.returncode, code, result.stderr)
                    self.assertFalse(any(c[0] == 'poison-runtime' for c in calls))
                    self.assertIn('fixed release with spaces/scripts/ci-poll.sh', result.stderr)
                    if code:
                        self.assertFalse(any(c[:2] == ['pr', 'merge'] for c in calls))

    def test_invalid_loaded_skill_or_release_layout_has_no_side_effects(self):
        for mode in ('relative', 'missing_skill', 'other_skill', 'copied_skill_only',
                     'missing_script', 'escaped_script', 'stale_skill', 'wrong_identity'):
            with self.subTest(mode=mode):
                result, calls, _ = self.run_entry([snapshot()], watchdog=True,
                    release_fixture=True, loaded_path=mode)
                self.assertEqual(result.returncode, 12, result.stderr)
                self.assertEqual(calls, [], '错误身份/布局不能执行gh或另一个runtime')

    def test_api_failure_is_unknown(self):
        self.assert_unknown(snapshot(), api_exit=1)

    def test_malformed_and_missing_snapshots_are_unknown(self):
        for value in ['not json', '', {}, {'mergeStateStatus': 'CLEAN'}, snapshot([]),
                      snapshot([{}]), snapshot([check(status='COMPLETED', conclusion=None)]),
                      snapshot([check(status='MYSTERY')]), snapshot(merge='UNKNOWN')]:
            with self.subTest(value=value):
                self.assert_unknown(value)

    def test_failure_and_behind_preserve_exit_contract(self):
        for value, code in [(snapshot([check(conclusion='FAILURE')]), 10),
                            (snapshot([check(conclusion='CANCELLED')]), 10),
                            (snapshot(merge='BEHIND'), 11)]:
            with self.subTest(code=code, value=value):
                result, _, _ = self.run_entry([value])
                self.assertEqual(result.returncode, code, result.stderr)
                self.assertNotIn('CI_GREEN', result.stderr)

    def test_real_green_uses_fields_not_check_name(self):
        result, _, slept = self.run_entry([snapshot([check(name='fail pending regression')])])
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn('CI_GREEN', result.stderr)
        self.assertFalse(slept)

    def test_pending_must_wait_for_actual_green(self):
        for pending in [check(status='QUEUED', conclusion=None),
                        check(status='IN_PROGRESS', conclusion=None),
                        check(status='QUEUED', conclusion=''),
                        check(status='IN_PROGRESS', conclusion=''),
                        {'__typename': 'StatusContext', 'state': 'PENDING', 'context': 'lint'}]:
            with self.subTest(pending=pending):
                result, calls, slept = self.run_entry([snapshot([pending]), snapshot()])
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertTrue(slept, 'pending不得直接报告绿色')
                self.assertGreaterEqual(len(calls), 2)
                self.assertIn('CI_GREEN', result.stderr)

    def test_legacy_status_context_success(self):
        result, _, _ = self.run_entry([snapshot([{'__typename':'StatusContext', 'state':'SUCCESS'}])])
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_watchdog_unknown_must_not_merge(self):
        self.assert_unknown(snapshot(), api_exit=1, watchdog=True)

    def test_workspace_native_ci_reports_exact_candidate_without_extra_requests(self):
        for managed in (True, False):
            with self.subTest(managed=managed):
                result, calls, slept = self.run_entry([workspace_snapshot()], watchdog=True,
                    repo=WORKSPACE_REPO, task=workspace_task(), managed=managed, sleep_exit=12)
                self.assertEqual(result.returncode, 13, result.stderr)
                report = json.loads(result.stdout)
                self.assertEqual((report['status'], report['head_sha'], report['base_sha']),
                                 ('MERGE_READY', HEAD, BASE))
                self.assertEqual([c[-1] for c in calls if c[0] == 'fixture-curl'],
                                 [f'http://localhost:5221/api/brain/tasks/{TASK_ID}'])
                self.assertFalse(slept)
                self.assertFalse(any(c[:2] == ['pr', 'merge'] for c in calls))

    def test_workspace_revalidated_base(self):
        task = workspace_task()
        task['payload']['base_sha'] = '9' * 40
        c = task['result']['ship_candidate']
        c['evidence'] = [dict(verifier='reviewer',result='PASS',base_sha=BASE,head_sha=HEAD,
                              path='/tmp/proof',sha256='a'*64,command='verify')]
        c['dod_evidence'] = {'acceptance':'a'*64}
        result, _, _ = self.run_entry([workspace_snapshot()], watchdog=True,
            repo=WORKSPACE_REPO, task=task, managed=True, sleep_exit=12)
        self.assertEqual(result.returncode, 13, result.stderr)
        for invalid in [dict(verifier='worker'),dict(head_sha=BASE),dict(base_sha='8'*40),
                        dict(result='FAIL'),dict(sha256='b'*64)]:
            with self.subTest(invalid):
                old = c['evidence'][0]
                c['evidence'][0] = {**old,**invalid}
                self.assert_unknown(workspace_snapshot(), watchdog=True,repo=WORKSPACE_REPO,
                                    task=task,managed=True,mode='check')
                c['evidence'][0] = old

    def test_workspace_requires_same_run_and_native_success(self):
        task = workspace_task()
        task['payload']['current_run_id'] = TASK_ID
        task['result']['ship_candidate']['current_run_id'] = '56ce83d8-e74f-4fed-9df9-de4662674531'
        with self.subTest('run'):
            self.assert_unknown(workspace_snapshot(), watchdog=True, repo=WORKSPACE_REPO,
                                task=task, managed=True, mode='check')
        for context in ('poteto/independent-e2e-v1', 'poteto/candidate'):
            with self.subTest(context=context):
                old = {'__typename': 'StatusContext', 'state': 'SUCCESS', 'context': context}
                self.assert_unknown(workspace_snapshot(statusCheckRollup=[old]), watchdog=True,
                                    repo=WORKSPACE_REPO, task=workspace_task(), managed=True, mode='check')

    def test_workspace_mismatched_candidate_does_not_handoff(self):
        for key, value in [('actor', 'other'), ('head_sha', BASE), ('merged', True),
                           ('pr_number', 1), ('task_id', 'other')]:
            task = workspace_task()
            task['result']['ship_candidate'][key] = value
            with self.subTest(key=key):
                self.assert_unknown(workspace_snapshot(), watchdog=True, repo=WORKSPACE_REPO,
                                    task=task, managed=True, mode='check')
        for changes in ({'baseRefOid': 'd'*40}, {'headRefName': 'other'}, {'baseRefName': 'other'}):
            with self.subTest(changes=changes):
                self.assert_unknown(workspace_snapshot(**changes), watchdog=True, repo=WORKSPACE_REPO,
                                    task=workspace_task(), managed=True, mode='check')

    def test_workspace_untracked_pr_reports_to_owner(self):
        result, calls, _ = self.run_entry([workspace_snapshot()], watchdog=True, repo=WORKSPACE_REPO)
        self.assertEqual(result.returncode, 13, result.stderr)
        self.assertFalse(any(c[:2] == ['pr', 'merge'] for c in calls))
        self.assertFalse(any(c[0] == 'fixture-curl' for c in calls))

    def test_workspace_managed_launcher_with_missing_marker_does_not_use_legacy_merge(self):
        self.assert_unknown(workspace_snapshot(), watchdog=True, repo=WORKSPACE_REPO, managed=True)

    def test_workspace_non_coding_task_reports_to_owner(self):
        task = {'id': TASK_ID, 'task_type': 'ops', 'result': {}}
        result, calls, _ = self.run_entry([workspace_snapshot()], watchdog=True,
            repo=WORKSPACE_REPO, task=task)
        self.assertEqual(result.returncode, 13, result.stderr)
        self.assertFalse(any(c[:2] == ['pr', 'merge'] for c in calls))

    def test_workspace_blocked_returns_to_owner(self):
        result, calls, slept = self.run_entry([workspace_snapshot(mergeStateStatus='BLOCKED')],
            watchdog=True, repo=WORKSPACE_REPO, task=workspace_task(), mode='check')
        self.assertEqual(result.returncode, 14, result.stderr)
        self.assertEqual(json.loads(result.stdout)['status'], 'OWNER_APPROVAL')
        self.assertFalse(slept)
        self.assertFalse(any(c[:2] == ['pr', 'merge'] for c in calls))

    def test_workspace_existing_exact_auto_merge_is_reported_even_when_ci_is_pending(self):
        for checks in [[check()], [check(status='IN_PROGRESS', conclusion=None)]]:
            with self.subTest(checks=checks):
                value = workspace_snapshot(autoMergeRequest={'enabledAt': '2026-12-04T00:00:00Z'},
                                           statusCheckRollup=checks)
                result, calls, slept = self.run_entry([value], watchdog=True, repo=WORKSPACE_REPO,
                    task=workspace_task())
                self.assertEqual(result.returncode, 12, result.stderr)
                self.assertIn('已有 GitHub 自动合并预约', result.stderr)
                self.assertFalse(slept)
                self.assertFalse(any(c[:2] == ['pr', 'merge'] for c in calls))

    def test_watchdog_initial_state_api_failure_must_not_claim_merged(self):
        self.assert_unknown(snapshot(), state_exit=1, watchdog=True)

    def test_terminal_github_state_exits_polling_without_requesting_merge_or_cleanup(self):
        # The actual Step 5 task mutation is exercised with a loopback Brain in
        # engine-ship/tests/test_candidate_receipt.py.
        for state in ('MERGED', 'CLOSED'):
            with self.subTest(state=state):
                result, calls, slept = self.run_entry([snapshot()], watchdog=True, initial_state=state)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertFalse(slept)
                self.assertEqual(len(calls), 1)
                self.assertEqual(calls[0][:2], ['pr', 'view'])

    def test_watchdog_green_hands_back_to_owner_without_arming_merge(self):
        result, calls, _ = self.run_entry([snapshot()], watchdog=True)
        self.assertEqual(result.returncode, 13, result.stderr)
        self.assertEqual(json.loads(result.stdout), {'status': 'MERGE_READY', 'repo': 'owned/fixture',
            'pr': WORKSPACE_PR, 'url': f'https://github.com/owned/fixture/pull/{WORKSPACE_PR}',
            'branch': 'cp-owned', 'head_sha': HEAD, 'base_branch': 'main', 'base_sha': BASE,
            'unresolved_threads': []})
        self.assertFalse(any(c[:2] == ['pr', 'merge'] for c in calls))

    def test_conflict_and_behind_take_priority_over_threads_and_ci(self):
        for state, mergeable, expected in [('DIRTY', 'CONFLICTING', 'CONFLICT'), ('BEHIND', 'MERGEABLE', 'BEHIND')]:
            value = {**snapshot([check(conclusion='FAILURE')], merge=state), 'mergeable': mergeable}
            result, calls, slept = self.run_entry([value], watchdog=True)
            self.assertEqual(result.returncode, 11, result.stderr)
            report = json.loads(result.stdout)
            self.assertEqual((report['status'], report['branch']), (expected, 'cp-owned'))
            self.assertIn('漂移', report['next'])
            self.assertFalse(slept)
            self.assertEqual(len(calls), 1)

    def test_review_threads_and_owner_approval_stop_before_merge_ready(self):
        entries = [(snapshot([check(conclusion='FAILURE')]), [{'id': 'thread', 'isResolved': False}], 'REVIEW_REQUIRED'),
                   ({**snapshot(), 'reviewDecision': 'REVIEW_REQUIRED'}, [], 'OWNER_APPROVAL')]
        for value, threads, expected in entries:
            result, calls, _ = self.run_entry([value], watchdog=True, threads=threads)
            self.assertEqual(result.returncode, 14, result.stderr)
            self.assertEqual(json.loads(result.stdout)['status'], expected)
            self.assertFalse(any(c[:2] == ['pr', 'merge'] for c in calls))

    def test_threads_only_and_check_do_not_wait_or_touch_ci_in_threads_mode(self):
        value = snapshot([check(status='QUEUED', conclusion=None)])
        for mode, expected in [('threads-only', 'REVIEW_THREADS'), ('check', 'PENDING')]:
            result, calls, slept = self.run_entry([value], watchdog=True, mode=mode, expected_head='')
            self.assertEqual(result.returncode, 14, result.stderr)
            self.assertEqual(json.loads(result.stdout)['status'], expected)
            fields = calls[0][calls[0].index('--json') + 1]
            self.assertEqual('statusCheckRollup' in fields, mode == 'check')
            self.assertFalse(slept)

    def test_head_drift_or_stale_thread_page_is_unknown(self):
        for kwargs in ({'expected_head': BASE}, {'thread_head': BASE}):
            self.assert_unknown(snapshot(), watchdog=True, **kwargs)

    def test_merge_without_exact_commit_fails_closed(self):
        self.assert_unknown({**snapshot(), 'mergeCommit': None}, watchdog=True, initial_state='MERGED')

    def test_threads_only_cannot_wait_for_terminal(self):
        result, calls, slept = self.run_entry([snapshot()], watchdog=True, mode='threads-only', phase='terminal')
        self.assertEqual(result.returncode, 12, result.stderr)
        self.assertEqual(calls, [])
        self.assertFalse(slept)

    def test_toonflow_observes_regression_other_checks_and_merge_protection(self):
        regression = {**check(name='Toonflow PR regression'), 'workflowName': 'Server build'}
        pending = {'__typename': 'StatusContext', 'context': 'external', 'state': 'PENDING'}
        for checks, merge, code, status in [
            ([regression], 'CLEAN', 13, 'MERGE_READY'),
            ([regression], 'BLOCKED', 14, 'OWNER_APPROVAL'),
            ([regression, pending], 'CLEAN', 14, 'PENDING'),
            ([regression, {**pending, 'state': 'FAILURE'}], 'CLEAN', 10, 'CI_FAILED'),
        ]:
            with self.subTest(status=status):
                result, calls, slept = self.run_entry([snapshot(checks, merge)], watchdog=True,
                    repo=TOONFLOW_REPO, mode='check')
                self.assertEqual(result.returncode, code, result.stderr)
                self.assertEqual(json.loads(result.stdout)['status'], status)
                self.assertFalse(slept)
                self.assertFalse(any(c[:2] == ['pr', 'merge'] for c in calls))

    def test_toonflow_cannot_handoff_without_the_native_regression(self):
        self.assert_unknown(snapshot(), watchdog=True, repo=TOONFLOW_REPO)

    def test_authorized_terminal_observation_is_read_only(self):
        result, calls, slept = self.run_entry([snapshot()], watchdog=True, phase='terminal', sleep_exit=12)
        self.assertEqual(result.returncode, 12, result.stderr)
        self.assertTrue(slept)
        self.assertEqual(len(calls), 1)
        self.assertNotIn('statusCheckRollup', calls[0][-1])


if __name__ == '__main__':
    unittest.main()
