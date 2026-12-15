"""从真实 Babysit 命令入口观察已领取有头任务的续租请求。"""
import json
import os
import tempfile
import threading
import unittest
from datetime import datetime, timedelta, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from unittest.mock import patch

import test_ci_poll as ci


def stamp(delta=0):
    return (datetime.now(timezone.utc) + timedelta(seconds=delta)).isoformat()


class WatchdogLeaseTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.file = Path(self.tmp.name) / 'claim.json'
        self.repo = 'owned/fixture'
        self.actor = 'headed:owner'
        self.receipt = dict(id=ci.TASK_ID, claimed_by=self.actor, executor_kind='headed-session', lease_seconds=60)
        self.task = ci.workspace_task()
        self.task.update(claimed_by=self.actor, executor_kind='headed-session')
        self.set_claim_age(45)
        self.task['result']['ship_candidate'].update(actor=self.actor, repo=self.repo,
            pr_url=f'https://github.com/{self.repo}/pull/{ci.WORKSPACE_PR}')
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

    def observe(self, snapshots=None, **options):
        if snapshots is None:
            snapshots = [ci.snapshot([ci.check(status='IN_PROGRESS', conclusion=None)]), ci.snapshot()]
        self.file.write_text(json.dumps(self.receipt))
        self.file.chmod(options.pop('receipt_mode', 0o600))
        for row in snapshots:
            row.setdefault('headRefName', 'cp-workspace-actual')
        with patch.dict(os.environ, WATCHDOG_CLAIM_RECEIPT=str(self.file)):
            outcome, _, _ = ci.CiPollTest().run_entry(snapshots, repo=self.repo, watchdog=True,
                task=self.task, brain_url=self.url, timeout=15, **options)
        return outcome

    def test_active_poll_renews_same_epoch_and_returns_original_ready(self):
        result = self.observe()
        self.assertEqual(result.returncode, 13, result.stderr)
        posts = [c for c in self.calls if c[0]=='POST']
        self.assertEqual(posts, [('POST',f'/api/brain/tasks/{ci.TASK_ID}/heartbeat',
                                  {'claimer': self.actor, 'claim_epoch': self.epoch})])
        self.assertEqual(json.loads(self.file.read_text()), self.receipt)

    def test_short_postgres_fraction_renews_with_exact_original_epoch(self):
        epoch = self.epoch.replace('.123456+00', '.12345+00')
        self.receipt['claim_epoch'] = epoch
        result = self.observe()
        self.assertEqual(result.returncode, 13, result.stderr)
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

    def test_read_only_modes_legacy_claim_and_terminal_do_not_write(self):
        for mode in ['check','threads-only']:
            self.observe(mode=mode)
        self.observe(initial_state='MERGED')
        self.receipt.pop('lease_until')
        self.receipt.pop('lease_seconds')
        self.observe()
        self.assertFalse(any(c[0]=='POST' for c in self.calls))

    def test_lost_claim_does_not_resume_or_acquire(self):
        self.reject = True
        result = self.observe()
        self.assertEqual(result.returncode, 14, result.stderr)
        self.assertEqual(json.loads(result.stdout)['status'], 'LEASE_LOST')
        self.assertEqual([c[1] for c in self.calls if c[0]=='POST'],
                         [f'/api/brain/tasks/{ci.TASK_ID}/heartbeat'])

    def test_mismatched_candidate_and_expired_lease_never_post(self):
        self.task['result']['ship_candidate']['head_sha']='d'*40
        self.observe()
        self.task['result']['ship_candidate']['head_sha']=ci.HEAD
        self.set_claim_age(62)
        result=self.observe()
        self.assertEqual(result.returncode,14,result.stderr)
        self.assertFalse(any(c[0]=='POST' for c in self.calls))

    def test_changed_owner_or_epoch_never_renews(self):
        for field, value in [('claimed_by', 'headed:successor'), ('claimed_at', '2026-01-01T10:12:13.124Z'),
                             ('status', 'queued'), ('executor_kind', 'external-worker')]:
            previous = self.task[field]
            self.task[field] = value
            with self.subTest(field=field):
                result = self.observe()
                self.assertEqual(json.loads(result.stdout)['status'], 'LEASE_LOST', result.stderr)
            self.task[field] = previous
        self.assertFalse(any(c[0] == 'POST' for c in self.calls))

    def test_changed_pr_head_and_stopped_owner_leave_no_background_renewal(self):
        result = self.observe([dict(ci.snapshot(), headRefOid='c'*40)])
        self.assertEqual(result.returncode, 12, result.stderr)
        self.assertFalse(self.calls)
        result = self.observe([ci.snapshot([ci.check(status='IN_PROGRESS', conclusion=None)])], sleep_exit=71)
        self.assertEqual(result.returncode, 71, result.stderr)
        self.assertEqual(len([c for c in self.calls if c[0]=='POST']), 1)
        saved = json.loads(Path(str(self.file)+'.heartbeat').read_text())
        self.assertEqual(saved['claim_epoch'], self.epoch)
        self.assertGreater(saved['lease_until'], self.receipt['lease_until'])

    def test_previously_renewed_receipt_survives_original_deadline(self):
        self.set_claim_age(90)
        # 第一次截止时间已过，模拟同一代领取先前由 Brain 确认的续租回执。
        file = Path(str(self.file) + '.heartbeat')
        file.write_text(json.dumps({'id': ci.TASK_ID, 'claim_epoch': self.epoch, 'claimed_by': self.actor,
                                    'lease_seconds': 60, 'confirmed_at': stamp(-32), 'lease_until': stamp(28)}))
        file.chmod(0o600)
        self.calls.clear()
        result = self.observe()
        self.assertEqual(result.returncode,13,result.stderr)
        self.assertEqual(len([c for c in self.calls if c[0]=='POST']), 1)
        # 重用同名文件的旧续约结果不能延长新一代领取。
        self.receipt['claim_epoch'] = self.epoch.replace('123456', '123499')
        self.calls.clear()
        result = self.observe()
        self.assertEqual(json.loads(result.stdout)['status'], 'LEASE_LOST', result.stderr)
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

    def test_unchanged_pending_returns_to_owner(self):
        result=self.observe([ci.snapshot([ci.check(status='IN_PROGRESS', conclusion=None)])])
        self.assertEqual(result.returncode,14,result.stderr)
        self.assertEqual(json.loads(result.stdout)['status'],'PENDING')
        posts=[c for c in self.calls if c[0]=='POST']
        self.assertEqual(len(posts),1)


if __name__ == '__main__':
    unittest.main()
