import json
import subprocess
import sys
import unittest
from unittest.mock import patch

import test_candidate_replay as replay


BRANCH = 'cp-receipt-fixture'
MARKER = f'task_id: {replay.TASK}\nbranch: {BRANCH}\n'
ORIGIN = f'https://github.com/{replay.REPO}.git'


class BranchMarkerTest(unittest.TestCase):
    def setUp(self):
        case = self.case = replay.CandidateReplayTest()
        self.addCleanup(case.doCleanups)
        case.setUp()
        case.git('remote', 'add', 'origin', ORIGIN)
        case.marker = case.repo / ('.dev-mode.' + BRANCH)
        case.marker.write_text(MARKER)
        (case.repo / '.git/info/exclude').write_text('.dev-mode.*\n.dev-lock.*\n')
        self.lock = case.repo / ('.dev-lock.' + BRANCH)
        self.lock.write_text('owner_session: fixture\n')
        case.task['payload']['branch'] = BRANCH
        self.pr = {'number': 7, 'url': f'https://github.com/{replay.REPO}/pull/7',
                   'state': 'OPEN', 'headRefOid': case.git('rev-parse', 'HEAD'),
                   'headRefName': BRANCH, 'isCrossRepository': False}
        (case.repo.parent / 'gh').write_text("""#!/usr/bin/env python3
import json, os, sys
assert sys.argv[1:3] == ['pr','view']
fields = sys.argv[sys.argv.index('--json')+1].split(',')
print(json.dumps({k:v for k,v in json.loads(os.environ['PR']).items() if k in fields}))
""")

    def run_candidate(self, code=0):
        self.case.env['PR'] = json.dumps(self.pr)
        return self.case.finish(self.case.process(), code)

    def test_each_baseline_report_needs_a_binding_before_freeze(self):
        case = self.case
        self.pr['baseRefOid'] = 'b' * 40
        case.b.update(verifier='independent', head_sha=self.pr['headRefOid'],
                      base_sha=self.pr['baseRefOid'], result='PASS+NOTES')
        self.run_candidate(12)
        self.assertNotIn('PATCH', case.trace)
        case.report['dod_evidence']['二'] = case.b['sha256']
        candidate = self.run_candidate()
        self.assertEqual(candidate['dod_evidence'], case.report['dod_evidence'])
        self.assertEqual(self.run_candidate(), candidate)
        self.assertEqual(case.trace.count('PATCH'), 1)

    def test_missing_mapping_explains_how_to_bind_the_report(self):
        case = self.case
        self.pr['baseRefOid'] = 'b' * 40
        case.env['PR'] = json.dumps(self.pr)
        case.report.pop('dod_evidence')
        case.b.update(verifier='independent', head_sha=self.pr['headRefOid'],
                      base_sha=self.pr['baseRefOid'], result='PASS')
        process = case.process()
        _, error = process.communicate(timeout=10)
        self.assertEqual(process.returncode, 12)
        self.assertIn('dod_evidence', error)
        self.assertNotIn('PATCH', case.trace)

    def test_one_good_report_cannot_hide_an_invalid_report(self):
        case = self.case
        head = self.pr['headRefOid']
        self.pr['baseRefOid'] = 'b' * 40
        case.a.update(verifier='independent', head_sha=head, base_sha='b' * 40, result='PASS')
        case.b.update(verifier='other', head_sha=head, base_sha='b' * 40, result='PASS')
        self.run_candidate(12)
        case.report['dod_evidence']['二'] = case.b['sha256']
        for field, value in [('head_sha', 'f'*40), ('verifier', replay.ACTOR), ('verifier', ' '),
                             ('base_sha', head), ('base_sha', 'f'*40), ('base_sha', None), ('result', 'FAIL')]:
            with self.subTest(field=field, value=value), patch.dict(case.a, {field: value}):
                self.run_candidate(12)
        with patch.dict(self.pr, baseRefOid=None):
            self.run_candidate(12)
        self.assertNotIn('PATCH', case.trace)
        self.run_candidate()

    def test_only_brain_can_supply_links_and_replay_keeps_them_intact(self):
        case = self.case
        self.pr['baseRefOid'] = 'b' * 40
        case.b.update(verifier='independent', head_sha=self.pr['headRefOid'],
                      base_sha=self.pr['baseRefOid'], result='PASS')
        link = dict(criterion='一', original_sha256=case.a['sha256'], report_sha256=case.b['sha256'],
                    verifier=case.b['verifier'], head_sha=case.b['head_sha'], base_sha=case.b['base_sha'])
        for field, value in [('dod_report_link', link), ('dod_report_links', [link])]:
            with patch.dict(case.report, {field: value}):
                self.run_candidate(12)
        self.assertEqual(case.trace, [])
        case.report['evidence'] = [case.a]
        case.report['dod_evidence']['二'] = case.a['sha256']
        self.run_candidate()
        saved = case.task['result']['ship_candidate']
        saved['evidence'].append(case.b)
        for field, value in [('dod_report_link', link), ('dod_report_links', [link])]:
            with patch.dict(saved, {field: value}):
                self.assertEqual(self.run_candidate(), saved)
        for changes in [dict(criterion='三'), dict(original_sha256='c'*64), dict(report_sha256='d'*64),
                        dict(verifier='other'), dict(head_sha='a'*40), dict(base_sha='f'*40), dict(extra=True)]:
            with self.subTest(changes=changes), patch.dict(saved, dod_report_link={**link, **changes}):
                self.run_candidate(12)
        for fields in [dict(dod_report_links=[link], dod_report_link=link), dict(dod_report_links=[]),
                       dict(dod_report_links=[link, link]), dict(dod_report_link=None)]:
            with self.subTest(fields=fields), patch.dict(saved, fields):
                self.run_candidate(12)
        self.assertEqual(case.trace.count('PATCH'), 1)

    def test_brain_can_link_one_report_to_two_distinct_originals(self):
        case = self.case
        self.pr['baseRefOid'] = 'b' * 40
        case.report['dod_evidence']['二'] = case.b['sha256']
        self.run_candidate()
        saved = case.task['result']['ship_candidate']
        report = case.artifact(case.facts.parent / 'review')
        report.update(verifier='independent', head_sha=saved['head_sha'],
                      base_sha=self.pr['baseRefOid'], result='PASS')
        saved['evidence'].append(report)
        saved['dod_report_links'] = [
            dict(criterion=name, original_sha256=digest, report_sha256=report['sha256'],
                 verifier=report['verifier'], head_sha=saved['head_sha'], base_sha=report['base_sha'])
            for name, digest in saved['dod_evidence'].items()]
        self.assertEqual(self.run_candidate(), saved)
        self.assertEqual(case.trace.count('PATCH'), 1)

    def test_recover_without_rewriting_marker_or_lock(self):
        case = self.case
        before = case.marker.stat()
        candidate = self.run_candidate()
        self.assertEqual(candidate['head_sha'], self.pr['headRefOid'])
        self.assertEqual(self.run_candidate(), candidate)
        self.assertEqual(case.trace, ['GET', 'PATCH', 'GET', 'GET', 'GET'])
        self.assertEqual(case.marker.read_text(), MARKER)
        self.assertEqual(case.marker.stat().st_mtime_ns, before.st_mtime_ns)
        self.assertEqual(self.lock.read_text(), 'owner_session: fixture\n')

    def test_watchdog_recovers_bound_candidate_and_rejects_branch_switch(self):
        case = self.case
        candidate = self.run_candidate()
        self.assertEqual(candidate['branch'], BRANCH)
        self.pr.update(state='MERGED', mergeCommit={'oid': 'd'*40},
                       baseRefName='main', baseRefOid='b'*40, statusCheckRollup=[])
        case.task['payload']['base_sha'] = self.pr['baseRefOid']
        skill = replay.ROOT / 'engine-pr-watchdog'
        command = [sys.executable, skill / 'scripts/record-terminal.py',
                   '--loaded-skill', skill / 'SKILL.md', '--repo', replay.REPO, '--pr', '7',
                   '--worktree', case.repo, '--dev-mode', case.marker,
                   '--brain-url', f'http://127.0.0.1:{case.server.server_port}']
        case.env['PR'] = json.dumps(self.pr)
        case.git('switch', '-q', '--detach')
        result = subprocess.run(command, env=case.env, capture_output=True, text=True)
        self.assertEqual(result.returncode, 12)
        case.git('switch', '-q', '-c', 'cp-other')
        result = subprocess.run(command, env=case.env, capture_output=True, text=True)
        self.assertEqual(result.returncode, 12)
        self.assertEqual(case.trace.count('PATCH'), 1)
        case.git('switch', '-q', BRANCH)
        result = subprocess.run(command, env=case.env, capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn('MERGED_PENDING', result.stdout)
        self.assertEqual(case.task['result']['ship_terminal']['head_sha'], candidate['head_sha'])
        self.assertEqual(case.marker.read_text(), MARKER)

    def test_legacy_updates_only_pending_and_recovers(self):
        case = self.case
        legacy = f'task_id: {replay.TASK}\nstep_4_ship: pending\ngp_anchor: fixture\n'
        case.marker.write_text(legacy)
        candidate = self.run_candidate()
        self.assertEqual(case.marker.read_text(), legacy.replace('pending', 'done'))
        self.assertEqual(self.run_candidate(), candidate)
        self.assertEqual(case.trace.count('PATCH'), 1)

    def test_invalid_marker_never_writes(self):
        case = self.case
        for marker in [MARKER.splitlines()[0], MARKER.replace(BRANCH, 'cp-other'),
                       MARKER.replace(replay.TASK, 'bad'), MARKER + 'task_id:\n',
                       MARKER + 'branch: ' + BRANCH, MARKER + ' branch: cp-other',
                       MARKER + 'step_4_ship:', MARKER + 'step_4_ship : pending',
                       MARKER + 'step_4_ship: pending\nstep_4_ship: done',
                       MARKER + 'step_4_ship:\npending']:
            with self.subTest(marker=marker):
                case.marker.write_text(marker)
                self.run_candidate(12)
                self.assertEqual(case.marker.read_text(), marker)
        self.assertNotIn('PATCH', case.trace)

    def test_wrong_or_missing_identity_never_writes(self):
        case = self.case
        task = case.task
        for obj, key, wrong in [(self.pr, 'headRefName', 'cp-other'),
                                (self.pr, 'isCrossRepository', True),
                                (self.pr, 'headRefOid', 'f'*40),
                                (task, 'claimed_by', 'other'),
                                (task['payload'], 'branch', 'cp-other'),
                                (task['payload'], 'repo', 'other'),
                                (task['result'], 'coding_pathway_selection', {})]:
            if key == 'coding_pathway_selection':
                binding = case.report.pop('dod_evidence')
            original = obj.pop(key)
            with self.subTest(missing=key):
                self.run_candidate(12)
            obj[key] = wrong
            with self.subTest(wrong=key):
                self.run_candidate(12)
            obj[key] = original
            if key == 'coding_pathway_selection':
                case.report['dod_evidence'] = binding
        case.git('remote', 'set-url', 'origin', 'https://github.com/other/zenithjoy-workspace.git')
        self.run_candidate(12)
        case.git('remote', 'set-url', 'origin', ORIGIN)
        case.git('switch', '-q', '--detach')
        self.run_candidate(12)
        case.git('switch', '-q', '-c', 'cp-other')
        self.run_candidate(12)
        self.assertNotIn('PATCH', case.trace)

    def test_repository_controls_branch_naming(self):
        case = self.case
        branch = 'fix-marker'
        case.git('branch', '-m', branch)
        case.marker.unlink()
        case.marker = case.repo / ('.dev-mode.' + branch)
        case.marker.write_text(MARKER.replace(BRANCH, branch))
        case.task['payload']['branch'] = branch
        self.run_candidate(12)
        self.assertNotIn('PATCH', case.trace)
        self.pr['headRefName'] = branch
        self.assertEqual(self.run_candidate()['branch'], branch)

    def test_short_repo_does_not_authorize_other_owners(self):
        case = self.case
        case.task['payload']['repo'] = 'zenithjoy-workspace'
        with patch.object(replay, 'REPO', 'different-owner/zenithjoy-workspace'):
            case.git('remote', 'set-url', 'origin', f'https://github.com/{replay.REPO}.git')
            self.pr['url'] = f'https://github.com/{replay.REPO}/pull/7'
            self.run_candidate(12)
        self.assertNotIn('PATCH', case.trace)
        case.git('remote', 'set-url', 'origin', ORIGIN)
        self.pr['url'] = f'https://github.com/{replay.REPO}/pull/7'
        self.run_candidate()

    def test_nested_directory_cannot_supply_another_marker(self):
        case = self.case
        case.repo = case.repo / 'sub'
        case.repo.mkdir()
        case.marker = case.repo / case.marker.name
        case.marker.write_text(MARKER)
        self.run_candidate(12)
        self.assertNotIn('PATCH', case.trace)

    def test_readback_detects_concurrent_changes(self):
        case = self.case
        self.run_candidate()
        handler = case.server.RequestHandlerClass
        original = handler.do_GET

        def change_at_readback(request):
            if case.trace == ['GET']:
                case.marker.write_text(MARKER + 'note: changed\n')
            original(request)

        handler.do_GET = change_at_readback
        case.trace.clear()
        self.run_candidate(12)
        self.assertEqual(case.marker.read_text(), MARKER + 'note: changed\n')
        self.assertEqual(case.trace, ['GET', 'GET'])


if __name__ == '__main__':
    unittest.main()
