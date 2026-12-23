"""从同一个物理 Git 工作树重放候选交付，用隔离的 HTTP Brain 观察冻结与读回。"""
import copy
import hashlib
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import threading
import time
import unittest


ROOT = Path(__file__).resolve().parents[2]
TASK = '22222222-2222-4222-8222-222222222222'
REPO = 'perfectuser21/zenithjoy-workspace'
ACTOR = 'headed:fixture'
STAGE = 'coding_pathway_stage_verification'
FULL = 'coding_pathway_verification'


class CandidateReplayTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        base = Path(self.tmp.name)
        self.repo = base / 'repo'
        self.repo.mkdir()
        self.git('init', '-q', '-b', 'cp-receipt-fixture')
        (self.repo / '.gitignore').write_text('.dev-mode\n')
        self.git('add', '.gitignore')
        self.commit()
        self.marker = self.repo / '.dev-mode'
        self.marker.write_text(f'task_id: {TASK}\nstep_4_ship: pending\n')
        self.facts = base / 'facts.json'
        self.a = self.artifact(base / 'a.json')
        self.b = self.artifact(base / 'b.json')
        self.report = {'facts': ['已验证候选'], 'evidence': [self.a, self.b], 'dod_evidence': {'一': self.a['sha256']}}
        self.task = {'id': TASK, 'status': 'in_progress', 'claimed_by': ACTOR,
                     'payload': {'repo': REPO}, 'task_type': 'dev',
                     'result': {'coding_pathway_selection': {'playbook': 'bug-fix', 'source_revision': 'a' * 40,
                                 'actor': ACTOR, 'acceptance': ['一', '二'], 'intent': '验收同一个冻结的候选'}}}
        gh = base / 'gh'
        gh.write_text("""#!/usr/bin/env python3
import json,os,subprocess,sys
if sys.argv[1:3]==['pr','view']:
    print(json.dumps({'number':7,'url':'https://github.com/perfectuser21/zenithjoy-workspace/pull/7',
        'headRefOid':subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip(),'state':'OPEN'}))
elif sys.argv[1]=='api':
    with open(os.environ['FIXTURE_WAKE'],'a') as log: log.write(json.dumps(json.load(sys.stdin))+'\\n')
else: sys.exit(1)
""")
        gh.chmod(0o755)
        self.wake = base / 'wake'
        self.env = {**os.environ, 'PATH': str(base) + os.pathsep + os.environ['PATH'], 'FIXTURE_WAKE': str(self.wake)}
        self.trace = []
        self.delay = 0
        self.mismatch = False
        case = self

        class Brain(BaseHTTPRequestHandler):
            def reply(self, row):
                self.send_response(200)
                self.end_headers()
                self.wfile.write(json.dumps(row).encode())

            def do_GET(self):
                case.trace.append('GET')
                row = copy.deepcopy(case.task)
                if case.mismatch and len(case.trace) == 2:
                    row['result']['ship_candidate']['head_sha'] = 'f' * 40
                time.sleep(case.delay)
                self.reply(row)

            def do_PATCH(self):
                case.trace.append('PATCH')
                body = json.loads(self.rfile.read(int(self.headers['Content-Length'])))
                case.task['result'].update(body['result'])
                self.reply(case.task)

            def log_message(self, *_args):
                pass

        self.server = ThreadingHTTPServer(('127.0.0.1', 0), Brain)
        self.addCleanup(self.server.server_close)
        self.addCleanup(self.server.shutdown)
        threading.Thread(target=self.server.serve_forever, daemon=True).start()

    def git(self, *args):
        return subprocess.check_output(['git', '-c', 'user.name=Fixture', '-c', 'user.email=fixture@example.invalid',
            '-c', 'commit.gpgsign=false', *args], cwd=self.repo, text=True,
            env={**os.environ, 'GIT_CONFIG_GLOBAL': os.devnull, 'GIT_CONFIG_NOSYSTEM': '1'}).strip()

    def commit(self):
        self.git('commit', '--allow-empty', '-qm', 'fixture')

    def artifact(self, path):
        path.write_text(path.name)
        return {'path': str(path), 'sha256': hashlib.sha256(path.read_bytes()).hexdigest(),
                'command': 'verify', 'result': 'pass'}

    def process(self):
        self.facts.write_text(json.dumps(self.report))
        skill = ROOT / 'engine-ship'
        return subprocess.Popen([sys.executable, '-I', str(skill / 'scripts/record-candidate.py'),
            '--loaded-skill', str(skill / 'SKILL.md'), '--task-id', TASK, '--repo', REPO, '--pr', '7',
            '--head', self.git('rev-parse', 'HEAD'), '--actor', ACTOR, '--dev-mode', str(self.marker),
            '--facts-file', str(self.facts), '--brain-url', f'http://127.0.0.1:{self.server.server_port}'],
            cwd=self.repo, env=self.env, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)

    def finish(self, process, code=0):
        out, err = process.communicate(timeout=10)
        self.assertEqual(process.returncode, code, out + err)
        return copy.deepcopy(self.task['result'].get('ship_candidate'))

    def test_append_independent_review_after_all_self_tests_without_rebinding(self):
        self.report['dod_evidence']['二'] = self.b['sha256']
        before = self.finish(self.process())
        review = self.artifact(self.facts.parent / 'review')
        review.update(verifier='independent', head_sha=before['head_sha'], result='PASS')
        self.report = {'facts': ['独立验证通过'], 'evidence': [review], 'dod_evidence': {}}
        after = self.finish(self.process())
        self.assertEqual(after['dod_evidence'], before['dod_evidence'])
        self.assertEqual(after['evidence'], [self.a, self.b, review])
        self.assertEqual(after['facts'], ['已验证候选', '独立验证通过'])

    def test_independent_verdict_and_run_belong_to_the_current_candidate(self):
        run = '33333333-3333-4333-8333-333333333333'
        self.task['payload']['current_run_id'] = run
        self.a.update(verifier='reviewer', head_sha=self.git('rev-parse', 'HEAD'), result='PASS+NOTES')
        candidate = self.finish(self.process())
        self.assertEqual(candidate['current_run_id'], run)
        self.assertEqual(candidate['evidence'][0], self.a)
        self.task['payload']['current_run_id'] = TASK
        self.finish(self.process(), 12)
        self.assertEqual(self.trace.count('PATCH'), 1)

    def test_declared_verifier_requires_a_different_actor_exact_head_and_local_artifact(self):
        for verifier, head, path in [(ACTOR, self.git('rev-parse', 'HEAD'), self.a['path']),
                                     ('reviewer', 'f'*40, self.a['path']),
                                     ('reviewer', self.git('rev-parse', 'HEAD'), 'https://example.invalid/proof')]:
            self.b.update(verifier=verifier, head_sha=head, path=path)
            self.finish(self.process(), 12)
        self.assertNotIn('PATCH', self.trace)

    def test_missing_claim_cannot_write_candidate(self):
        self.task['claimed_by'] = None
        self.finish(self.process(), 12)
        self.assertNotIn('PATCH', self.trace)

    def test_concurrent_first_delivery_and_binding_retry(self):
        self.delay = .09
        first, second = self.process(), self.process()
        self.finish(first)
        self.finish(second)
        self.assertEqual(self.trace, ['GET', 'PATCH', 'GET', 'GET', 'GET'])
        before = copy.deepcopy(self.task['result'])
        self.finish(self.process())
        self.assertEqual(self.task['result'], before)
        self.assertEqual(self.trace.count('PATCH'), 1)
        self.assertFalse(self.wake.exists())

    def test_material_changes_refreeze_and_new_head_has_its_own_binding(self):
        original = self.finish(self.process())
        self.report['facts'].append('补充事实')
        changed = self.finish(self.process())
        self.assertNotEqual(changed['recorded_at'], original['recorded_at'])
        self.report['dod_evidence']['二'] = self.b['sha256']
        complete = self.finish(self.process())
        self.assertNotEqual(complete['recorded_at'], changed['recorded_at'])
        self.assertEqual(complete['dod_evidence'], self.report['dod_evidence'])
        self.assertEqual(self.finish(self.process()), complete)
        self.report['evidence'].append(self.artifact(self.facts.parent / 'extra'))
        added = self.finish(self.process())
        self.assertNotEqual(added['recorded_at'], complete['recorded_at'])
        self.commit()
        self.report['dod_evidence'].pop('二')
        new = self.finish(self.process())
        self.assertNotEqual(new['recorded_at'], added['recorded_at'])
        self.assertEqual(new['dod_evidence'], {'一': self.a['sha256']})
        self.assertNotIn(STAGE, self.task['result'])
        self.assertNotIn(FULL, self.task['result'])

    def test_different_binding_or_actor_cannot_reuse_binding(self):
        original = self.finish(self.process())
        self.report['dod_evidence']['一'] = self.b['sha256']
        self.finish(self.process(), 12)
        self.assertEqual(self.task['result']['ship_candidate'], original)
        self.task['claimed_by'] = 'another'
        self.finish(self.process(), 12)
        self.assertEqual(self.trace.count('PATCH'), 1)

    def test_replay_readback_drift_stops_without_notification(self):
        self.finish(self.process())
        self.trace.clear()
        self.mismatch = True
        self.finish(self.process(), 12)
        self.assertEqual(self.trace, ['GET', 'GET'])
        self.assertFalse(self.wake.exists())


if __name__ == '__main__':
    unittest.main()
