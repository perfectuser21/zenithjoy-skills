"""Run the real watchdog commands against isolated GitHub and Brain fixtures."""
from datetime import datetime, timedelta, timezone
import hashlib
import http.server
import json
import os
import re
from pathlib import Path
import shlex
import subprocess
import tempfile
import threading
import unittest

ROOT = Path(__file__).resolve().parents[2]
SKILL = ROOT / 'engine-pr-watchdog/SKILL.md'
TASK = '15931ded-fb89-4954-a841-699503755420'
RUN = '4928ffee-0806-4d02-9c89-313596ad3abe'
HEAD, BASE = 'a' * 40, 'b' * 40
REPO = 'perfectuser21/zenithjoy-toonflow'
URL = f'https://github.com/{REPO}/pull/7'
BRANCH = 'cp-toonflow-managed'


class ToonflowWatchdogTest(unittest.TestCase):
    def run_watchdog(self, mode, *, step=2, expected_head=HEAD, lease_kind=None, repeat_wait=False):
        with tempfile.TemporaryDirectory(prefix='toonflow-watchdog-') as temp:
            directory = Path(temp)
            task = {
                'id': TASK, 'status': 'in_progress', 'task_type': 'codex_dev', 'claimed_by': 'agent',
                'payload': {'repo': 'zenithjoy-toonflow', 'base_repo': REPO, 'base_ref': 'refs/heads/master',
                            'map_scope': ['toonflow_managed_coding'], 'branch': BRANCH, 'base_sha': BASE,
                            'current_run_id': RUN},
                'result': {'coding_pathway_selection': {'actor': 'agent', 'playbook': 'bug-fix',
                            'source_revision': BASE, 'intent': 'fix', 'acceptance': ['verified']}},
            }
            candidate = {'task_id': TASK, 'repo': REPO, 'pr_number': 7, 'pr_url': URL, 'head_sha': HEAD,
                         'actor': 'agent', 'schema_version': 1, 'stage': 'candidate', 'pr_state': 'OPEN',
                         'merged': False, 'evidence': []}
            task['result']['ship_candidate'] = candidate
            if mode.startswith('legacy'):
                task['task_type'] = 'dev'
                task['payload']['map_scope'] = ['canvas_materials']
            if mode == 'bad-scope':
                task['payload']['map_scope'].append('canvas_materials')
            if mode == 'bad-task':
                task['id'] = RUN
            if mode in ('bad-candidate', 'legacy-other-candidate'):
                candidate['head_sha'] = BASE
            if mode in ('signed', 'signed-merged', 'signed-merged-pending', 'stale-seal', 'green-then-merged', 'stale-terminal-readback'):
                task['result']['independent_e2e'] = {'signature': 'opaque-test-signature'}
                task['result']['toonflow_coding_qa_verified'] = {
                    'task_id': TASK, 'repo': REPO, 'pr_url': URL, 'base': BASE, 'head': HEAD,
                    'run_id': BASE if mode == 'stale-seal' else RUN, 'signature': 'opaque-test-signature'}
            terminal = mode in ('signed-merged', 'unsigned-merged', 'signed-merged-pending', 'stale-seal', 'stale-terminal-readback')
            check = {'__typename': 'CheckRun', 'name': 'Toonflow PR regression', 'workflowName': 'Server build', 'status': 'COMPLETED',
                     'conclusion': 'FAILURE' if mode.startswith('ci-failed') else 'SUCCESS'}
            checks = [check]
            if mode in ('signed', 'signed-merged', 'signed-merged-pending', 'stale-seal', 'stale-terminal-readback'):
                checks.append({'__typename': 'StatusContext', 'context': 'poteto/independent-e2e-v1', 'state': 'SUCCESS'})
            if mode == 'qa-failed':
                checks.append({'__typename': 'StatusContext', 'context': 'poteto/independent-e2e-v1', 'state': 'FAILURE'})
            pr = {'number': 7, 'url': URL, 'state': 'MERGED' if terminal else 'OPEN', 'headRefOid': HEAD,
                  'headRefName': BRANCH, 'baseRefName': 'master', 'baseRefOid': BASE, 'isCrossRepository': False, 'isDraft': False,
                  'autoMergeRequest': {} if mode == 'reserved' else None,
                  'mergeCommit': {'oid': 'c' * 40} if terminal else None, 'mergeStateStatus': 'CLEAN',
                  'statusCheckRollup': checks}
            (directory / 'pr.json').write_text(json.dumps(pr))
            if mode == 'green-then-merged':
                independent = {'__typename': 'StatusContext', 'context': 'poteto/independent-e2e-v1', 'state': 'SUCCESS'}
                (directory / 'after-sleep.json').write_text(json.dumps({
                    **pr, 'state': 'MERGED', 'mergeCommit': {'oid': 'c' * 40}, 'statusCheckRollup': [*checks, independent]}))
            if step == 5 and mode != 'signed-merged-pending':
                artifact = directory / 'proof.log'
                artifact.write_text('fixture DoD passed\n')
                path = str(artifact)
                evidence = {'path': path, 'sha256': hashlib.sha256(artifact.read_bytes()).hexdigest(),
                            'command': 'verify', 'result': 'ok'}
                candidate['evidence'].append(evidence)
                task['result']['coding_pathway_verification'] = {
                    'task_id': TASK, 'actor': 'agent', 'playbook': 'bug-fix', 'source_revision': BASE,
                    'head_sha': HEAD, 'pr_url': URL, 'verdict': 'pass',
                    'evidence': [{'criterion': 'verified', 'ref': path, 'sha256': evidence['sha256']}]}

            receipt = directory / 'claim.json'
            epoch = (datetime.now(timezone.utc) - timedelta(seconds=45)).replace(microsecond=123456)
            if lease_kind:
                task.update({'executor_kind': lease_kind, 'claimed_at': epoch.isoformat(timespec='milliseconds')})
                receipt.write_text(json.dumps({'id': TASK, 'claimed_by': 'agent', 'executor_kind': lease_kind,
                    'claim_epoch': epoch.isoformat(), 'lease_seconds': 60, 'lease_until': (epoch + timedelta(seconds=60)).isoformat()}))
                receipt.chmod(0o600)
            (directory / '.dev-mode').write_text(f'task_id: {TASK}\nbranch: {BRANCH}\nstep_4_ship: done\n')
            calls = directory / 'calls'
            for name, code in {
                'sleep': '''echo sleep >> "$FIXTURE_DIR/calls"
if [[ "$REPEAT_WAIT" == 1 ]]; then exit 0; fi
if [[ -f "$FIXTURE_DIR/after-sleep.json" ]]; then
  mv "$FIXTURE_DIR/after-sleep.json" "$FIXTURE_DIR/pr.json"
  exit 0
fi
exit 88
''',
                'git': 'echo "git $*" >> "$FIXTURE_DIR/calls"\nprintf "%s\\n" "' + HEAD + '"\n',
                'gh': '''echo "$*" >> "$FIXTURE_DIR/calls"
if [[ "$1 $2" == "pr view" ]]; then
  cat "$FIXTURE_DIR/pr.json"
fi
''',
            }.items():
                tool = directory / name
                tool.write_text('#!/bin/bash\n' + code)
                tool.chmod(0o755)
            requests = []

            class Brain(http.server.BaseHTTPRequestHandler):
                def log_message(self, *_args):
                    pass

                def do_GET(self):
                    requests.append(('GET', self.path))
                    self.send_response(200)
                    self.end_headers()
                    self.wfile.write(json.dumps(task).encode())

                def do_POST(self):
                    body = json.loads(self.rfile.read(int(self.headers['Content-Length'])))
                    requests.append(('POST', self.path, body))
                    if self.path != f'/api/brain/tasks/{TASK}/heartbeat' or body != {'claimer': 'agent', 'claim_epoch': epoch.isoformat()}:
                        self.send_error(409)
                        return
                    until = datetime.now(timezone.utc) + timedelta(seconds=60)
                    self.send_response(200)
                    self.end_headers()
                    self.wfile.write(json.dumps({'ok': True, 'lease_seconds': 60, 'lease_until': until.isoformat(),
                                                 'heartbeat_count': 1}).encode())

                def do_PATCH(self):
                    requests.append(('PATCH', self.path))
                    update = json.loads(self.rfile.read(int(self.headers['Content-Length'])))
                    task['result'].update(update['result'])
                    task['status'] = update.get('status', task['status'])
                    if task['status'] in ('completed', 'failed'):
                        task['claimed_by'] = None
                    if mode == 'stale-terminal-readback':
                        task['result']['ship_terminal']['merge_sha'] = BASE
                    self.send_response(200)
                    self.end_headers()
                    self.wfile.write(json.dumps(task).encode())

            server = http.server.ThreadingHTTPServer(('127.0.0.1', 0), Brain)
            thread = threading.Thread(target=server.serve_forever, daemon=True)
            thread.start()
            try:
                commands = SKILL.read_text().split(f'## Step {step}:', 1)[1].split('```bash\n', 1)[1].split('```', 1)[0]
                values = {'LOADED_SKILL_MD': str(SKILL), 'REPO': REPO, 'PR_NUMBER': '7',
                          'WORKTREE_PATH': str(directory), 'DEV_MODE_FILE': str(directory / '.dev-mode'),
                          'BRAIN_URL': f'http://127.0.0.1:{server.server_port}', 'WATCHDOG_FACTS_FILE': '',
                          'EXPECTED_HEAD': expected_head}
                assignments = '\n'.join(f'{k}={shlex.quote(v)}' for k, v in values.items())
                if step == 2:
                    for key, value in values.items():
                        if key != 'BRAIN_URL':
                            commands = re.sub(r'^' + key + r'=.*$', key + '=' + shlex.quote(value), commands, flags=re.M)
                result = subprocess.run(['bash', '-c', assignments + '\n' + commands], cwd=directory,
                    env={**os.environ, 'PATH': str(directory) + os.pathsep + os.environ['PATH'],
                         'FIXTURE_DIR': str(directory), 'BRAIN_API_URL': values['BRAIN_URL'], 'PYTHONDONTWRITEBYTECODE': '1',
                         'WATCHDOG_MODE': 'drive', 'WATCHDOG_PHASE': 'terminal',
                         'WATCHDOG_CLAIM_RECEIPT': str(receipt) if lease_kind else '', 'REPEAT_WAIT': '1' if repeat_wait else ''},
                    capture_output=True, text=True, timeout=18)
            finally:
                server.shutdown()
                server.server_close()
                thread.join()
            observed_calls = calls.read_text() if calls.exists() else ''
            return result, observed_calls, requests

    def test_waits_on_green_checks_and_even_after_signed_success(self):
        for mode in ('green', 'signed'):
            with self.subTest(mode=mode):
                result, calls, requests = self.run_watchdog(mode)
                self.assertIn('sleep', calls)
                self.assertNotIn('pr merge', calls)
                self.assertNotEqual(result.returncode, 0)
                self.assertEqual(requests, [('GET', f'/api/brain/tasks/{TASK}')])

    def test_headed_terminal_drive_returns_to_owner_after_ten_observations(self):
        result, calls, requests = self.run_watchdog('green', lease_kind='headed-session', repeat_wait=True)
        self.assertEqual(result.returncode, 14, result.stderr)
        self.assertEqual(result.stderr.count('TOONFLOW_WAITING_SIGNATURE'), 10)
        self.assertEqual(calls.splitlines().count('sleep'), 9)
        self.assertEqual(len([r for r in requests if r[0] == 'POST']), 1)

    def test_terminal_and_disputed_candidates_do_not_renew(self):
        for mode, expected in [('signed-merged', 0), ('bad-candidate', 12), ('qa-failed', 12)]:
            with self.subTest(mode=mode):
                result, _, requests = self.run_watchdog(mode, lease_kind='headed-session')
                self.assertEqual(result.returncode, expected, result.stderr)
                self.assertFalse(any(r[0] == 'POST' for r in requests))

    def test_external_worker_keeps_dedicated_polling_without_renewal(self):
        result, calls, requests = self.run_watchdog('signed', lease_kind='external')
        self.assertEqual(result.returncode, 88, result.stderr)
        self.assertIn('sleep', calls)
        self.assertFalse(any(r[0] == 'POST' for r in requests))

    def test_terminal_requires_same_task_seal(self):
        for mode, expected in [('signed-merged', 0), ('unsigned-merged', 12), ('stale-seal', 12)]:
            with self.subTest(mode=mode):
                result, calls, requests = self.run_watchdog(mode)
                self.assertEqual(result.returncode, expected, result.stderr)
                self.assertNotIn('pr merge', calls)
                self.assertEqual(requests, [('GET', f'/api/brain/tasks/{TASK}')])

    def test_no_local_merge_on_failure_or_unknown_identity(self):
        for mode, expected in [('ci-failed', 10), ('bad-candidate', 12), ('bad-task', 12),
                               ('bad-scope', 12), ('reserved', 12), ('legacy-other-candidate', 12)]:
            with self.subTest(mode=mode):
                result, calls, _ = self.run_watchdog(mode)
                self.assertEqual(result.returncode, expected, result.stderr)
                self.assertNotIn('pr merge', calls)

    def test_legacy_task_observes_without_arming_merge(self):
        result, calls, _ = self.run_watchdog('legacy')
        self.assertNotIn('pr merge', calls)
        self.assertIn('sleep', calls)
        self.assertNotEqual(result.returncode, 0)
        self.assertNotIn('TOONFLOW', result.stderr)

    def test_polls_until_exact_signed_merge(self):
        result, calls, requests = self.run_watchdog('green-then-merged')
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn('TOONFLOW_WAITING_SIGNATURE', result.stderr)
        self.assertIn('sleep', calls)
        self.assertNotIn('pr merge', calls)
        self.assertEqual(requests, [('GET', f'/api/brain/tasks/{TASK}')] * 2)

    def test_terminal_write_is_read_back_before_cleanup(self):
        task_path = f'/api/brain/tasks/{TASK}'
        result, calls, requests = self.run_watchdog('signed-merged', step=5)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn('MERGED_COMPLETED', result.stdout)
        self.assertIn('worktree remove', calls)
        self.assertEqual(requests, [('GET', task_path), ('PATCH', task_path), ('GET', task_path)])
        for mode in ('unsigned-merged', 'stale-terminal-readback'):
            with self.subTest(mode=mode):
                result, calls, requests = self.run_watchdog(mode, step=5)
                self.assertEqual(result.returncode, 12, result.stderr)
                self.assertNotIn('worktree remove', calls)
                if mode == 'unsigned-merged':
                    self.assertEqual(requests, [('GET', task_path)])

    def test_merged_task_remains_pending_with_incomplete_dod(self):
        result, calls, requests = self.run_watchdog('signed-merged-pending', step=5)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn('仍有待验收项目', result.stdout)
        self.assertNotIn('worktree remove', calls)
        task_path = f'/api/brain/tasks/{TASK}'
        self.assertEqual(requests, [('GET', task_path), ('PATCH', task_path), ('GET', task_path)])

    def test_ci_failure_keeps_owner_worktree_and_task(self):
        result, calls, requests = self.run_watchdog('ci-failed')
        self.assertEqual(result.returncode, 10, result.stderr)
        self.assertNotIn('git push', calls)
        self.assertNotIn('pr merge', calls)
        self.assertEqual(requests, [('GET', f'/api/brain/tasks/{TASK}')])

    def test_terminal_observer_rejects_expected_head_drift(self):
        result, calls, requests = self.run_watchdog('signed-merged', expected_head=BASE)
        self.assertEqual(result.returncode, 12, result.stderr)
        self.assertNotIn('worktree remove', calls)
        self.assertEqual(requests, [('GET', f'/api/brain/tasks/{TASK}')])


    def test_terminal_observer_reports_independent_qa_failure(self):
        result, calls, requests = self.run_watchdog('qa-failed')
        self.assertEqual(result.returncode, 12, result.stderr)
        self.assertIn('TOONFLOW_QA_FAILED', result.stderr)
        self.assertNotIn('pr merge', calls)
        self.assertEqual(requests, [('GET', f'/api/brain/tasks/{TASK}')])
