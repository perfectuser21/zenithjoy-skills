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
        self.epoch = '2026-01-01 10:12:13.123456+00'
        self.receipt = dict(id=ci.TASK_ID, claimed_by=self.actor, executor_kind='headed-session',
                            claim_epoch=self.epoch, lease_until=stamp(15), lease_seconds=60)
        self.task = ci.workspace_task()
        self.task.update(claimed_by=self.actor, claimed_at='2026-01-01T10:12:13.123Z', executor_kind='headed-session')
        self.task['result']['ship_candidate'].update(actor=self.actor, repo=self.repo,
            pr_url=f'https://github.com/{self.repo}/pull/{ci.WORKSPACE_PR}')
        self.calls = []
        self.reject = False
        self.server()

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
        self.file.chmod(0o600)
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
        self.receipt['lease_until']=stamp(-1)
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
        self.observe()
        self.receipt['lease_until'] = stamp(-30)
        self.calls.clear()
        result = self.observe()
        self.assertEqual(result.returncode,13,result.stderr)
        self.assertEqual(len([c for c in self.calls if c[0]=='POST']), 1)
        # 重用同名文件的旧续约结果不能延长新一代领取。
        self.receipt['claim_epoch'] = '2026-01-01 10:12:13.123499+00'
        self.calls.clear()
        result = self.observe()
        self.assertEqual(json.loads(result.stdout)['status'], 'LEASE_LOST', result.stderr)
        self.assertFalse(any(c[0]=='POST' for c in self.calls))

    def test_unchanged_pending_returns_to_owner(self):
        result=self.observe([ci.snapshot([ci.check(status='IN_PROGRESS', conclusion=None)])])
        self.assertEqual(result.returncode,14,result.stderr)
        self.assertEqual(json.loads(result.stdout)['status'],'PENDING')
        posts=[c for c in self.calls if c[0]=='POST']
        self.assertEqual(len(posts),1)


if __name__ == '__main__':
    unittest.main()
