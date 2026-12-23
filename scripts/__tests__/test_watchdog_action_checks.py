"""Only complete native evidence may substitute for restricted Checks details."""

import json
from pathlib import Path
import sys
import unittest

from test_watchdog_empty_checks import BASE, HEAD, REPO, Observations

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'engine-pr-watchdog/scripts'))


class ActionFixture(Observations):
    def __init__(self, state='OPEN'):
        super().__init__(state)
        self.branch['protected'] = self.branch['protection']['enabled'] = True
        self.branch['protection']['required_status_checks'] = {
            'checks': [{'context': 'ci-passed', 'app_id': None}],
            'contexts': ['ci-passed'],
        }
        self.classic['required_status_checks'] = self.branch['protection']['required_status_checks']
        self.counts = {'totalCount': 1, 'checkRunCount': 1, 'statusContextCount': 0}
        self.rollup = {'state': 'SUCCESS', 'contexts': self.counts}
        self.pull['commits']['nodes'][0]['commit']['statusCheckRollup'] = self.rollup
        self.workflow = {
            'id': 41,
            'run_attempt': 1,
            'name': 'CI',
            'head_sha': HEAD,
            'head_branch': 'cp-owner',
            'event': 'pull_request',
            'status': 'completed',
            'conclusion': 'success',
            'repository': {'full_name': REPO},
            'head_repository': {'full_name': REPO},
            'workflow_id': 8,
            'path': '.github/workflows/ci.yml',
            'check_suite_id': 91,
            'pull_requests': [],
            'referenced_workflows': [],
        }
        self.job = {
            'id': 51,
            'run_id': 41,
            'run_attempt': 1,
            'name': 'ci-passed',
            'head_sha': HEAD,
            'status': 'completed',
            'conclusion': 'success',
            'check_run_url': f'https://api.github.com/repos/{REPO}/check-runs/51',
        }
        self.workflow_source = {'id': 8, 'state': 'active', 'path': '.github/workflows/ci.yml'}
        self.pulls = [
            [
                {
                    'number': 7,
                    'head': {'ref': 'cp-owner', 'sha': HEAD, 'repo': {'full_name': REPO}},
                    'base': {'ref': 'release/one', 'sha': BASE, 'repo': {'full_name': REPO}},
                }
            ]
        ]
        self.source_tree = 'f' * 40
        self.head_tree = 'f' * 40
        self.runs = [self.workflow]
        self.jobs = [self.job]
        self.statuses = []

    def command(self, argv):
        endpoint = argv[-1]
        if endpoint == 'apps/github-actions':
            return json.dumps({'id': 15368, 'slug': 'github-actions', 'owner': {'login': 'github'}})
        if '/actions/workflows/' in endpoint:
            return json.dumps(self.workflow_source)
        if '/contents/' in endpoint:
            return json.dumps(
                {
                    'type': 'file',
                    'path': '.github/workflows/ci.yml',
                    'sha': self.head_tree if endpoint.endswith(HEAD) else self.source_tree,
                }
            )
        if '/pulls?' in endpoint:
            return json.dumps(self.pulls)
        if '/actions/runs?' in endpoint:
            return json.dumps([{'total_count': len(self.runs), 'workflow_runs': self.runs}])
        if '/attempts/' in endpoint and '/jobs' in endpoint:
            return json.dumps([{'total_count': len(self.jobs), 'jobs': self.jobs}])
        if '/status?' in endpoint:
            return json.dumps([{'sha': HEAD, 'total_count': len(self.statuses), 'statuses': self.statuses}])
        return super().command(argv)


class ActionProofTest(unittest.TestCase):
    def ready(self, f):
        from registered_check_policy import actions_prove_checks

        return actions_prove_checks(f.command, REPO, f.pr)

    def test_open_and_merged_exact_coverage(self):
        for state in ('OPEN', 'MERGED'):
            with self.subTest(state=state):
                self.assertTrue(self.ready(ActionFixture(state)))

    def test_native_checks_need_a_success_and_no_failed_or_unknown_checks(self):
        from registered_check_policy import native_checks_pass

        passed = {'__typename': 'CheckRun', 'status': 'COMPLETED', 'conclusion': 'SUCCESS'}
        skipped = dict(passed, conclusion='SKIPPED')
        status = {'__typename': 'StatusContext', 'state': 'SUCCESS'}
        self.assertTrue(native_checks_pass([passed, skipped]))
        self.assertTrue(native_checks_pass([status]))
        for checks in (None, [], [skipped], [dict(passed, conclusion='NEUTRAL')], [passed, None],
                       [passed, dict(status, state='FAILURE')], [passed, dict(passed, status='IN_PROGRESS')],
                       [status, dict(passed, conclusion='FAILURE')], [passed, {}]):
            with self.subTest(checks=checks):
                self.assertFalse(native_checks_pass(checks))

    def test_custom_status_has_no_exemption_when_checks_are_restricted(self):
        f = ActionFixture()
        f.statuses = [{'context': 'poteto/independent-e2e-v1', 'state': 'success'}]
        f.counts.update(totalCount=2, statusContextCount=1)
        self.assertFalse(self.ready(f))

    def test_uncertain_or_different_sources_wait(self):
        for problem in (
            'hidden',
            'failed',
            'foreign',
            'old',
            'retry',
            'foreign-app',
            'no-job',
            'wrong-job',
            'duplicate',
            'status',
            'wrong-workflow',
            'candidate-workflow',
            'wrong-pull',
            'ambiguous-pull',
            'unverified-reusable',
            'missing-required',
            'review',
            'stale-base',
            'untrusted-rule',
            'count-type',
            'unknown-aggregate',
        ):
            with self.subTest(problem=problem):
                f = ActionFixture()
                if problem == 'hidden':
                    f.counts.update(totalCount=2, checkRunCount=2)
                elif problem == 'failed':
                    f.rollup['state'] = 'FAILURE'
                elif problem == 'foreign':
                    f.workflow['head_repository']['full_name'] = 'other/fork'
                elif problem == 'old':
                    f.job['head_sha'] = BASE
                elif problem == 'retry':
                    f.job['run_attempt'] = 2
                elif problem == 'foreign-app':
                    f.classic['required_status_checks']['checks'][0]['app_id'] = 500
                elif problem == 'no-job':
                    f.jobs = []
                elif problem == 'wrong-job':
                    f.job['name'] = 'other'
                elif problem == 'duplicate':
                    f.jobs = [f.job, f.job]
                elif problem == 'wrong-workflow':
                    f.workflow_source['path'] = '.github/workflows/other.yml'
                elif problem == 'candidate-workflow':
                    f.head_tree = BASE
                elif problem == 'wrong-pull':
                    f.pulls[0][0]['number'] = 8
                elif problem == 'ambiguous-pull':
                    f.pulls[0] *= 2
                elif problem == 'unverified-reusable':
                    f.workflow['referenced_workflows'] = [{'path': 'third/party'}]
                elif problem == 'status':
                    f.statuses = [{'context': 'third-party', 'state': 'success'}]
                    f.counts.update(totalCount=2, statusContextCount=1)
                elif problem == 'missing-required':
                    f.classic['required_status_checks']['contexts'].append('external')
                elif problem == 'review':
                    f.pull['reviewDecision'] = 'CHANGES_REQUESTED'
                elif problem == 'stale-base':
                    f.branch['commit']['sha'] = HEAD
                elif problem == 'untrusted-rule':
                    f.rules = [[{'type': 'workflows', 'ruleset_id': 12}]]
                elif problem == 'count-type':
                    f.counts['checkRunCount'] = True
                elif problem == 'unknown-aggregate':
                    del f.rollup['state']
                self.assertFalse(self.ready(f))


if __name__ == '__main__':
    unittest.main()
