"""从原单心跳入口观察已领取有头任务的续租请求。"""
import json
import os
import subprocess
import tempfile
import threading
import unittest
from datetime import datetime, timedelta, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
WORKSPACE_PR = 987654321
TASK_ID = '15931ded-fb89-4954-a841-699503755420'
HEAD = 'a' * 40


def stamp(delta=0):
    return (datetime.now(timezone.utc) + timedelta(seconds=delta)).isoformat()


class WatchdogLeaseTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.file = Path(self.tmp.name) / 'claim.json'
        self.repo = 'owned/fixture'
        self.actor = 'headed:owner'
        self.receipt = dict(id=TASK_ID, claimed_by=self.actor, executor_kind='headed-session', lease_seconds=60)
        self.url_pr = f'https://github.com/{self.repo}/pull/{WORKSPACE_PR}'
        candidate = dict(task_id=TASK_ID, actor=self.actor, repo=self.repo, pr_url=self.url_pr,
                         pr_number=WORKSPACE_PR, head_sha=HEAD, pr_state='OPEN', merged=False)
        self.task = dict(id=TASK_ID, status='in_progress', claimed_by=self.actor,
                         executor_kind='headed-session', result={'ship_candidate': candidate})
        self.set_claim_age(45)
        self.calls = []
        self.reject = False
        self.server()

    def set_claim_age(self, seconds):
        instant = (datetime.now(timezone.utc) - timedelta(seconds=seconds)).replace(microsecond=123456)
        self.epoch = instant.strftime('%Y-%m-%d %H:%M:%S.%f+00')
        self.task['claimed_at'] = instant.isoformat(timespec='milliseconds')
        self.receipt.update(claim_epoch=self.epoch, lease_until=(instant + timedelta(seconds=60)).isoformat())

    def server(self):
        outer = self

        class Brain(BaseHTTPRequestHandler):
            def respond(self, code, obj):
                self.send_response(code)
                self.end_headers()
                self.wfile.write(json.dumps(obj).encode())

            def do_GET(self):
                outer.calls.append(('GET', self.path))
                self.respond(200, outer.task)

            def do_POST(self):
                body = json.loads(self.rfile.read(int(self.headers['Content-Length'])))
                outer.calls.append(('POST', self.path, body))
                if outer.reject:
                    self.respond(409, {'error': 'lease_lost'})
                else:
                    self.respond(200, dict(ok=True, lease_until=stamp(60), lease_seconds=60, heartbeat_count=1))

            def log_message(self, *args):
                pass

        http = ThreadingHTTPServer(('127.0.0.1', 0), Brain)
        self.addCleanup(http.server_close)
        thread = threading.Thread(target=http.serve_forever, daemon=True)
        thread.start()
        self.addCleanup(http.shutdown)
        self.url = f'http://127.0.0.1:{http.server_port}'

    def observe(self, head=HEAD, receipt_mode=0o600, state='OPEN'):
        self.file.write_text(json.dumps(self.receipt))
        self.file.chmod(receipt_mode)
        directory = self.file.parent
        marker = directory / '.dev-mode'
        marker.write_text(f'task_id: {TASK_ID}\nbranch: cp-workspace-actual\n')
        gh = directory / 'gh'
        gh.write_text('#!/bin/sh\necho "$PR_FIXTURE"\n')
        gh.chmod(0o700)
        pr = dict(number=WORKSPACE_PR, state=state, headRefOid=head, headRefName='cp-workspace-actual', url=self.url_pr)
        return subprocess.run(['python3', ROOT / 'engine-pr-watchdog/scripts/heartbeat.py', self.file,
            marker, self.repo, str(WORKSPACE_PR), HEAD, self.url], capture_output=True, text=True,
            env=dict(os.environ, PATH=str(directory)+os.pathsep+os.environ['PATH'], PR_FIXTURE=json.dumps(pr)))

    def test_active_owner_renews_same_epoch(self):
        result = self.observe()
        self.assertEqual(result.returncode, 0, result.stderr)
        posts = [c for c in self.calls if c[0]=='POST']
        self.assertEqual(posts, [('POST',f'/api/brain/tasks/{TASK_ID}/heartbeat',
                                  {'claimer': self.actor, 'claim_epoch': self.epoch})])
        self.assertEqual(json.loads(self.file.read_text()), self.receipt)

    def test_short_postgres_fraction_renews_with_exact_original_epoch(self):
        epoch = self.epoch.replace('.123456+00', '.12345+00')
        self.receipt['claim_epoch'] = epoch
        result = self.observe()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual([c[2] for c in self.calls if c[0] == 'POST'],
                         [{'claimer': self.actor, 'claim_epoch': epoch}])
        history = json.loads(Path(str(self.file) + '.heartbeat').read_text())
        self.assertEqual(history['claim_epoch'], epoch)

    def test_invalid_fraction_or_missing_timezone_stops_before_renewal(self):
        for suffix in ('.1234567+00', '.12345', '.+00', '.12x45+00', '.12345+00:70'):
            with self.subTest(suffix=suffix):
                self.receipt['claim_epoch'] = self.epoch.replace('.123456+00', suffix)
                result = self.observe()
                self.assertEqual(result.returncode, 12, result.stderr)
        self.assertFalse(self.calls)

    def test_legacy_claim_and_terminal_do_not_write(self):
        self.observe(state='MERGED')
        self.receipt.pop('lease_until')
        self.receipt.pop('lease_seconds')
        self.observe()
        self.assertFalse(any(c[0]=='POST' for c in self.calls))

    def test_lost_claim_does_not_resume_or_acquire(self):
        self.reject = True
        result = self.observe()
        self.assertEqual(result.returncode, 14, result.stderr)
        self.assertEqual(result.stdout.strip(), 'LOST')
        self.assertEqual([c[1] for c in self.calls if c[0]=='POST'],
                         [f'/api/brain/tasks/{TASK_ID}/heartbeat'])

    def test_mismatched_candidate_and_expired_lease_never_post(self):
        self.task['result']['ship_candidate']['head_sha']='d'*40
        self.observe()
        self.task['result']['ship_candidate']['head_sha']=HEAD
        self.set_claim_age(62)
        result=self.observe()
        self.assertEqual(result.returncode,14,result.stderr)
        self.assertFalse(any(c[0]=='POST' for c in self.calls))

    def test_managed_branch_or_run_drift_never_renews(self):
        self.repo = 'perfectuser21/zenithjoy-toonflow'
        self.url_pr = f'https://github.com/{self.repo}/pull/{WORKSPACE_PR}'
        self.task['result']['ship_candidate'].update(repo=self.repo, pr_url=self.url_pr, current_run_id='one')
        for branch, run in [('cp-different', 'one'), (None, 'one'), ('cp-workspace-actual', 'two')]:
            self.task['payload'] = dict(branch=branch, current_run_id=run)
            result = self.observe()
            self.assertEqual(result.returncode, 14, result.stderr)
        self.assertFalse(any(c[0] == 'POST' for c in self.calls))

    def test_changed_owner_or_epoch_never_renews(self):
        for field, value in [('claimed_by', 'headed:successor'), ('claimed_at', '2026-01-01T10:12:13.124Z'),
                             ('status', 'queued'), ('executor_kind', 'external-worker')]:
            previous = self.task[field]
            self.task[field] = value
            with self.subTest(field=field):
                result = self.observe()
                self.assertEqual(result.stdout.strip(), 'LOST', result.stderr)
            self.task[field] = previous
        self.assertFalse(any(c[0] == 'POST' for c in self.calls))

    def test_changed_pr_head_and_stopped_owner_leave_no_background_renewal(self):
        result = self.observe(head='c'*40)
        self.assertEqual(result.returncode, 12, result.stderr)
        self.assertFalse(self.calls)
        result = self.observe()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(len([c for c in self.calls if c[0]=='POST']), 1)
        saved = json.loads(Path(str(self.file)+'.heartbeat').read_text())
        self.assertEqual(saved['claim_epoch'], self.epoch)
        self.assertGreater(saved['lease_until'], self.receipt['lease_until'])

    def test_previously_renewed_receipt_survives_original_deadline(self):
        self.set_claim_age(90)
        # 第一次截止时间已过，模拟同一代领取先前由 Brain 确认的续租回执。
        file = Path(str(self.file) + '.heartbeat')
        file.write_text(json.dumps({'id': TASK_ID, 'claim_epoch': self.epoch, 'claimed_by': self.actor,
                                    'lease_seconds': 60, 'confirmed_at': stamp(-32), 'lease_until': stamp(28)}))
        file.chmod(0o600)
        self.calls.clear()
        result = self.observe()
        self.assertEqual(result.returncode,0,result.stderr)
        self.assertEqual(len([c for c in self.calls if c[0]=='POST']), 1)
        # 重用同名文件的旧续约结果不能延长新一代领取。
        self.receipt['claim_epoch'] = self.epoch.replace('123456', '123499')
        self.calls.clear()
        result = self.observe()
        self.assertEqual(result.stdout.strip(), 'LOST', result.stderr)
        self.assertFalse(any(c[0]=='POST' for c in self.calls))

    def test_nonprivate_receipt_or_unsafe_directory_does_not_write(self):
        result = self.observe(receipt_mode=0o644)
        self.assertEqual(result.returncode, 12, result.stderr)
        self.file.parent.chmod(0o777)
        try:
            result = self.observe()
            self.assertEqual(result.returncode, 12, result.stderr)
        finally:
            self.file.parent.chmod(0o700)
        if os.geteuid() != 0:
            self.file.parent.chmod(0o500)
            try:
                result = self.observe()
                self.assertEqual(result.returncode, 12, result.stderr)
            finally:
                self.file.parent.chmod(0o700)
        self.assertFalse(self.calls)

    def test_untrusted_work_receipt_and_near_expiry_do_not_write(self):
        self.observe()
        self.calls.clear()
        file = Path(str(self.file) + '.heartbeat')
        file.chmod(0o644)
        result = self.observe()
        self.assertEqual(result.returncode, 12, result.stderr)
        file.chmod(0o600)
        record = json.loads(file.read_text())
        record['lease_until'] = stamp(10000)
        file.write_text(json.dumps(record))
        result = self.observe()
        self.assertEqual(result.returncode, 12, result.stderr)
        file.unlink()
        file.symlink_to(self.file)
        result = self.observe()
        self.assertEqual(result.returncode, 12, result.stderr)
        file.unlink()
        self.set_claim_age(56)
        result = self.observe()
        self.assertEqual(result.returncode, 12, result.stderr)
        self.assertFalse(any(c[0]=='POST' for c in self.calls))

    def test_second_call_does_not_renew_early(self):
        for _ in range(2):
            result = self.observe()
            self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(len([c for c in self.calls if c[0]=='POST']), 1)


if __name__ == '__main__':
    unittest.main()
