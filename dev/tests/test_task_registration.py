"""实际dev示例Bash→本人HTTP；验证调用方提供路由身份，不触生产账本。"""
import http.server
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import threading
import unittest
import uuid

ROOT = Path(__file__).resolve().parents[2]
TASK = '11111111-1111-4111-8111-111111111111'
TITLE = '修复 "Skill" 加载'
GOAL = "让用户的 'Skill' 生效。\n在目标端读回 \"v2\"、C:\\work 和 $(whoami)，验证原故障。"


class TaskRegistrationTest(unittest.TestCase):
    def execute_example(self, task_type, mode="ok"):
        body = (ROOT / 'dev/SKILL.md').read_text().split('---', 2)[2]
        candidates = [block for _, block in re.findall(
            r'(?m)^[ \t]*(```|~~~)[ \t]*(?:bash|sh|shell)\s*\n(.*?)^[ \t]*\1[ \t]*$', body, re.S)
            if re.search(r'localhost:5221/api/brain/tasks(?:[\s"\']|$)', block)]
        self.assertEqual(len(candidates), 1, '必须执行唯一当前建单示例，而非历史changelog')
        trace = []
        created_id = str(uuid.uuid4())
        class Handler(http.server.BaseHTTPRequestHandler):
            def log_message(self, *_args): pass
            def do_POST(self):
                payload = json.loads(self.rfile.read(int(self.headers['Content-Length'])))
                # 边界夹具模拟无目标repo checkout的Brain；不能依赖服务器git fallback。
                is_claim = self.path.endswith('/claim')
                valid = is_claim or (isinstance(payload.get('branch'), str)
                    and payload['branch'].startswith('cp-')
                    and re.fullmatch('[0-9a-f]{40}', payload.get('base_sha', '')))
                code = 200 if valid else 500
                if not is_claim and mode in ('create-error', 'create-forbidden'): code = 500 if mode == 'create-error' else 403
                if is_claim and mode == 'claim-error': code = 500
                trace.append({'path': self.path, 'body': payload, 'status': code, 'response_id': created_id})
                self.send_response(code); self.send_header('Content-Type', 'application/json')
                self.end_headers()
                if not is_claim and mode == 'create-bad-json': self.wfile.write(b'{broken'); return
                response = {'id': created_id} if code == 200 else {'error': 'owned rejected'}
                if not is_claim and mode == 'create-missing-id': response = {}
                if not is_claim and mode == 'create-invalid-id': response = {'id': 'not-a-task'}
                if is_claim and mode == 'leased':
                    response.update(claimed_by=payload['claimer'], claim_epoch='2026-12-10 00:00:00.123456+00',
                                    lease_seconds=payload['lease_seconds'], lease_until='2026-12-10T04:00:00.123Z')
                self.wfile.write(json.dumps(response).encode())
        with tempfile.TemporaryDirectory(prefix='dev-entry-owned-') as tmp:
            fixture = Path(tmp)
            git = ['git', '-c', 'core.hooksPath=/dev/null', '-c', 'commit.gpgsign=false']
            subprocess.run(git + ['init', '-q', '-b', 'cp-owned-registration'], cwd=fixture, check=True)
            subprocess.run(git + ['-c', 'user.name=Owned fixture', '-c', 'user.email=owned@example.invalid',
                'commit', '-q', '--allow-empty', '-m', 'owned routing evidence'], cwd=fixture, check=True)
            head = subprocess.check_output(git + ['rev-parse', 'HEAD'], cwd=fixture, text=True).strip()
            expected_repo = 'perfectuser21/zenithjoy-workspace'
            remote = 'https://github.com/' + ('other/wrong' if mode == 'wrong-repo' else expected_repo)
            subprocess.run(git + ['remote', 'add', 'origin', remote], cwd=fixture, check=True)
            subprocess.run(git + ['update-ref', 'refs/remotes/origin/main', head], cwd=fixture, check=True)
            block = candidates[0]
            if mode == 'child':
                block = block.replace(r'\"parent_task_id\": null', rf'\"parent_task_id\": \"{TASK}\"')
            if mode == 'pr-only':
                payload = re.search(r'`(\{"headed_manual".*?"delivery_scope".*?\})`', body)
                self.assertIsNotNone(payload, '缺少只交付可合并 PR 的建单示例')
                block = block.replace(r'{\"headed_manual\": \"true\"}', payload[1].replace('"', r'\"'))
            replacements = {'<当前cp分支>': '' if mode == 'missing-branch' else 'cp-owned-registration', '<真实origin/main完整SHA>': 'b' * 40 if mode == 'fake-sha' else head,
                            '<真实目标仓绝对路径>': str(fixture), '<目标仓真实开发基准ref或完整SHA>': 'b' * 40 if mode == 'fake-sha' else 'refs/remotes/origin/main',
                            '<id>': TASK, '<格子>': 'skill_distribution'}
            for old, new in replacements.items(): block = block.replace(old, new)
            block = re.sub(r'<[^>]+>', 'owned-value', block)
            server = http.server.ThreadingHTTPServer(('127.0.0.1', 0), Handler)
            thread = threading.Thread(target=server.serve_forever, daemon=True); thread.start()
            try:
                # 唯一改写网络地址：保留源示例正文、真实curl以及实际请求JSON。
                block = block.replace('localhost:5221', 'http://127.0.0.1:' + str(server.server_port))
                env = {**os.environ, 'http_proxy': '', 'https_proxy': '', 'ALL_PROXY': '', 'NO_PROXY': '*'}
                env.update(TASK_TITLE=TITLE, TASK_DESCRIPTION='  ' if mode == 'missing-goal' else GOAL)
                for key in ('DEV_CLAIM_JSON', 'PSTACK_SUPERVISED', 'CODEX_MANAGED_ARGS_FILE'):
                    env.pop(key, None)
                if mode == 'leased':
                    env['DEV_CLAIM_JSON'] = json.dumps({'claimer': 'headed:test-owner', 'lease_seconds': 14400})
                    env['TMPDIR'] = str(fixture)
                    block += '\nprintf "%s" "$DEV_CLAIM_RECEIPT" > lease-path'
                if mode in ('supervised', 'full', 'managed'):
                    env.update(PSTACK_FULL_DELIVERY='1', PSTACK_RUNTIME_CLI=str(SKILL),
                               PSTACK_SUPERVISED='1' if mode == 'supervised' else '0',
                               CODEX_MANAGED_ARGS_FILE='managed' if mode == 'managed' else '')
                if mode == 'git-error':
                    bindir = fixture / 'bin'; bindir.mkdir()
                    fake = bindir / 'git'; fake.write_text('#!/bin/sh\nexit 91\n'); fake.chmod(0o755)
                    env['PATH'] = str(bindir) + os.pathsep + env['PATH']
                result = subprocess.run(['bash', '-euo', 'pipefail', '-c', block], cwd=fixture,
                                        env=env, capture_output=True, text=True, timeout=10)
                if mode == 'leased':
                    self.assertEqual(result.returncode, 0, result.stderr)
                    receipt = Path((fixture / 'lease-path').read_text())
                    self.assertEqual(receipt.parent, fixture.resolve())
                    self.assertEqual(receipt.stat().st_mode & 0o777, 0o600)
                    self.assertEqual(json.loads(receipt.read_text()), {
                        'id': created_id, 'claimed_by':'headed:test-owner', 'lease_seconds':14400,
                        'claim_epoch':'2026-12-10 00:00:00.123456+00', 'lease_until':'2026-12-10T04:00:00.123Z'})
            finally:
                server.shutdown(); server.server_close(); thread.join()
        if mode in ('managed', 'supervised'):
            self.assertEqual(result.returncode, 12)
            self.assertEqual(trace, [], '在途任务不得另行建单或认领')
            return trace
        if mode in ('missing-goal', 'git-error', 'missing-branch', 'fake-sha', 'wrong-repo'):
            self.assertNotEqual(result.returncode, 0, '目标或路由缺失必须在发请求前拒绝')
            self.assertEqual(trace, [], '目标或路由缺失不能POST或claim')
            return trace
        if mode.startswith('create-'):
            self.assertNotEqual(result.returncode, 0, '创建失败/响应未知不可成功收尾')
            self.assertEqual(len(trace), 1, '创建未知不得继续claim旧任务')
            return trace
        if mode == 'claim-error':
            self.assertNotEqual(result.returncode, 0, 'claim HTTP失败不可成功收尾')
            self.assertEqual(len(trace), 2)
            self.assertEqual(trace[1]['path'], '/api/brain/tasks/' + created_id + '/claim')
            return trace
        self.assertEqual(result.returncode, 0, result.stderr)
        create = trace[0]
        self.assertEqual(create['path'], '/api/brain/tasks')
        self.assertEqual(create['status'], 200, '示例缺base/branch会依赖服务器checkout并触发真实已证500')
        payload = create['body']
        self.assertEqual(payload['task_type'], task_type)
        self.assertEqual(payload['branch'], 'cp-owned-registration')
        self.assertEqual(payload['base_sha'], head)
        self.assertTrue(payload['repo_hint']); self.assertTrue(payload['map_scope_hint'])
        self.assertTrue({'prep_prd', 'prd_content', 'sprint_dir'}.isdisjoint(payload))
        self.assertTrue({'prep_prd', 'prd_content', 'sprint_dir'}.isdisjoint(payload['payload']))
        self.assertEqual(payload['mutation_intent'], 'write')
        self.assertEqual(payload['change_kind'], 'capability_change')
        self.assertNotIn('orchestrator', payload)
        self.assertNotIn('orchestrator', payload['payload'])
        self.assertNotIn('harness_runtime', payload['payload'])
        self.assertNotIn('routing_receipt_id', payload['payload'])
        return trace

    def test_retired_workflow_has_no_executable_entry(self):
        body = (ROOT / 'dev/SKILL.md').read_text().split('---', 2)[2]
        blocks = re.findall(r'```(?:bash|json)\n(.*?)```', body, re.S)
        for block in blocks:
            self.assertNotIn('coding-workflow/new-task.mjs', block)
            self.assertNotIn('coding_workflow', block)
        self.assertIn('codex_dev', body)

    def test_goal_and_acceptance_survive_registration(self):
        standalone = self.execute_example('dev')[0]['body']
        self.assertEqual(standalone.get('description'), GOAL)
        self.assertEqual(standalone['title'], TITLE)
        self.assertIsNone(standalone.get('parent_task_id'))
        self.execute_example('dev', 'missing-goal')

    def test_child_keeps_parent_separate_from_project(self):
        child = self.execute_example('dev', 'child')[0]['body']
        self.assertEqual(child.get('parent_task_id'), TASK)
        self.assertIsNone(child['project_id'])
        self.assertEqual(child.get('description'), GOAL)

    def test_current_headed_example_preserves_manual_string_and_immediate_claim(self):
        trace = self.execute_example('dev')
        self.assertEqual(len(trace), 2)
        self.assertEqual(trace[0]['body']['payload'], {'headed_manual': 'true'})
        self.assertNotEqual(trace[0]['response_id'], TASK, '回执使用新随机id，不能由预填常量凑绿')
        self.assertEqual(trace[1]['path'], '/api/brain/tasks/' + trace[0]['response_id'] + '/claim')
        self.assertEqual(trace[1]['body']['claimer'], 'interactive-dev-skill')

    def test_explicit_pr_only_scope_is_part_of_creation(self):
        trace = self.execute_example('dev', 'pr-only')
        self.assertEqual(trace[0]['body']['payload'], {'headed_manual': 'true', 'delivery_scope': 'pr_only'})
        self.assertEqual(len(trace), 2)

    def test_leased_owner_retains_only_the_actual_claim_response(self):
        trace = self.execute_example('dev', 'leased')
        self.assertEqual(trace[1]['body'], {'claimer':'headed:test-owner', 'lease_seconds':14400})

    def test_legacy_delivery_environment_does_not_change_owner_claim(self):
        trace = self.execute_example('dev', 'full')
        self.assertEqual(len(trace), 2)
        self.assertEqual(trace[1]['body'], {'claimer': 'interactive-dev-skill'})

    def test_existing_runs_never_register_a_second_task(self):
        for mode in ('managed', 'supervised'):
            with self.subTest(mode=mode):
                self.execute_example('dev', mode)

    def test_untrusted_routing_context_never_sends_any_request(self):
        for task_type in ('dev',):
            for mode in ('git-error', 'missing-branch', 'fake-sha', 'wrong-repo'):
                with self.subTest(task_type=task_type, mode=mode):
                    self.execute_example(task_type, mode)


    def test_failed_or_unknown_headed_creation_never_claims(self):
        for mode in ('create-error', 'create-forbidden', 'create-bad-json', 'create-missing-id', 'create-invalid-id'):
            with self.subTest(mode=mode): self.execute_example('dev', mode)

    def test_headed_claim_http_failure_is_nonzero(self):
        self.execute_example('dev', 'claim-error')


SKILL = ROOT / 'dev/SKILL.md'


class EntryContractTest(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        (self.root / 'dev').mkdir()
        for skill in (ROOT / '_archive').glob('*/harness-*/SKILL.md'):
            (self.root / skill.parent.name).symlink_to(skill.parent, target_is_directory=True)

    def check_entry(self, body, expected):
        (self.root / 'dev/SKILL.md').write_text(body)
        checker = ROOT / '.github/workflows/scripts/check-coding-workflow-entry.py'
        run = subprocess.run([sys.executable, checker, self.root], capture_output=True, text=True)
        self.assertNotIn('Traceback', run.stderr, run.stderr)
        self.assertEqual(run.returncode, expected, run.stdout + run.stderr)

    def test_entry_accepts_reformatted_instructions(self):
        body = SKILL.read_text()
        self.check_entry(body, 0)
        reformatted = re.sub(r'(?m)^## .*$', '### 操作示例', body)
        reformatted = reformatted.replace('和 `actor`', '和actor').replace('-d "{', '-d " {')
        self.check_entry(reformatted.replace('```bash', '```sh').replace('-d ', '--data  '), 0)

    def test_entry_rejects_missing_contract_even_with_claim_in_prose(self):
        for token in ('/claim', 'read-poteto-play.sh --mode', 'headed_manual', 'codex_dev'):
            with self.subTest(token=token):
                self.check_entry(SKILL.read_text().replace(token, 'missing') + '\n/claim\n', 1)


class CodingPathwayTest(unittest.TestCase):
    def test_direct_play_needs_no_intermediate_document(self):
        sources = [SKILL, SKILL.parent / 'evals/evals.json', SKILL.parent / 'feature.yaml']
        for source in sources:
            with self.subTest(source=source):
                self.assertNotRegex(source.read_text(), r'(?i)prep[-_ ]?prd|sprint_dir|sprints/|判定点登记表|哨兵|第零步|## Phase|路径[ABC]|GAN对抗|step_1_spec|task-card-generation')
        for legacy in ('enrich-decide.sh', 'fetch-task-prd.sh', 'fire-learnings-event.sh', 'check-cleanup.sh'):
            self.assertFalse((SKILL.parent / 'scripts' / legacy).exists())

    def test_play_and_authority_survive_resume(self):
        body = SKILL.read_text()
        for required in ('read-poteto-play.sh --mode', 'read-poteto-play.sh --revision',
                         'dev/pstack.lock.json', '原运行', '固定发行',
                         'actor', '原单', '失权', '只开 PR', '不可逆', '用户原话', '授权范围',
                         '禁止二次启动', '禁止重复认领', '已有受管隔离工作目录'):
            self.assertIn(required, body)
        self.assertIn('in_progress', body.split('单独 PATCH')[1].splitlines()[0])

    def test_selected_play_controls_all_paths_without_shadow_workflow(self):
        body = SKILL.read_text().split('---', 2)[2]
        for legacy in ('PSTACK_RUNTIME', 'PSTACK_FULL_DELIVERY', 'pstack-runtime.mjs',
                       'autonomous-run', 'autopilot-full', 'GAN 对抗', 'Research Subagent', 'superpowers:', 'brainstorming',
                       'subagent-driven-development', 'writing-plans', 'Challenger sub-agent'):
            self.assertFalse(legacy in body, f'当前入口仍含旧流程 {legacy}')
        for legacy in ('三条执行路径', '路径 A', '路径 B', '路径 C', 'Harness Pipeline', 'new-task.mjs'):
            self.assertNotIn(legacy, SKILL.read_text(), legacy)
        self.assertFalse((SKILL.parent / 'references/harness-bridge.md').exists())
        self.assertNotIn('harness-mode', (SKILL.parent / 'feature.yaml').read_text())
        self.assertFalse((SKILL.parent / 'steps/autonomous-research-proxy.md').exists())

    def test_shipping_follows_the_repository_runtime(self):
        delivery = SKILL.read_text()
        for phrase in ('git worktree add', 'babysit', 'shipping', 'scripts/watch-pr',
                       '--status-only', '--queued-stack', '独立验证', 'result.pr_url', '目标分支',
                       'Toonflow', 'Workspace', '不合并、不发布'):
            self.assertIn(phrase, delivery)
        for old in ('coding_pathway_stage_verification', 'coding_pathway_verification',
                    '独立验签', '独立签名', 'poteto-merge-gate', 'candidate-ready-v1',
                    'ship_candidate', 'coding_pathway_selection'):
            self.assertNotIn(old, delivery)

    def test_refuses_invalid_upstream_play_identifier(self):
        command = ['bash', str(SKILL.parent / 'scripts/read-poteto-play.sh'), '../bug-fix']
        result = subprocess.run(command, capture_output=True, text=True, timeout=3)
        self.assertEqual(result.returncode, 2)
        self.assertIn('无效的 Poteto PLAY', result.stderr)


if __name__ == '__main__': unittest.main()
