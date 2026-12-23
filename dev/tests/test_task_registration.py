"""实际dev示例Bash→本人HTTP；验证调用方提供路由身份，不触生产账本。"""
import http.server
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile
import threading
import unittest
import uuid

ROOT = Path(__file__).resolve().parents[2]
TASK = '11111111-1111-4111-8111-111111111111'


class TaskRegistrationTest(unittest.TestCase):
    def execute_example(self, task_type, mode="ok"):
        body = (ROOT / 'dev/SKILL.md').read_text().split('---', 2)[2]
        candidates = [block for block in re.findall(r'```bash\n(.*?)```', body, re.S)
                      if 'POST localhost:5221/api/brain/tasks' in block
                      and '\\"task_type\\": \\"' + task_type + '\\"' in block]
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
                if mode == 'leased':
                    env['DEV_CLAIM_JSON'] = json.dumps({'claimer': 'headed:test-owner', 'lease_seconds': 14400})
                    env['TMPDIR'] = str(fixture)
                    block += '\nprintf "%s" "$WATCHDOG_CLAIM_RECEIPT" > lease-path'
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
        if mode in ('git-error', 'missing-branch', 'fake-sha', 'wrong-repo'):
            self.assertNotEqual(result.returncode, 0, '错误Git/缺分支/假SHA必须在发请求前拒绝')
            self.assertEqual(trace, [], '无可信路由身份不能POST或claim')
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
        self.assertEqual(payload['branch'], 'cp-owned-registration')
        self.assertEqual(payload['base_sha'], head)
        self.assertTrue(payload['repo_hint']); self.assertTrue(payload['map_scope_hint'])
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

    def test_current_headed_example_preserves_manual_string_and_immediate_claim(self):
        trace = self.execute_example('dev')
        self.assertEqual(len(trace), 2)
        self.assertEqual(trace[0]['body']['payload']['headed_manual'], 'true')
        self.assertNotEqual(trace[0]['response_id'], TASK, '回执使用新随机id，不能由预填常量凑绿')
        self.assertEqual(trace[1]['path'], '/api/brain/tasks/' + trace[0]['response_id'] + '/claim')
        self.assertEqual(trace[1]['body']['claimer'], 'interactive-dev-skill')

    def test_leased_owner_retains_only_the_actual_claim_response(self):
        trace = self.execute_example('dev', 'leased')
        self.assertEqual(trace[1]['body'], {'claimer':'headed:test-owner', 'lease_seconds':14400})

    def test_full_delivery_leases_only_for_new_supervisors(self):
        for mode in ('full', 'managed', 'supervised'):
            claim = self.execute_example('dev', mode)[1]['body']
            if mode == 'full':
                self.assertEqual(claim['lease_seconds'], 3600)
                self.assertEqual(claim['on_lease_expire'], 'requeue')
            else:
                self.assertNotIn('lease_seconds', claim)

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


class CodingPathwayTest(unittest.TestCase):
    def test_routine_prepprd_uses_existing_authorization(self):
        body = SKILL.read_text().split('---', 2)[2]
        gate = body.split('## PrepPRD（三种格式', 1)[1].split('### 步骤 0', 1)[0]
        self.assertIn('已有授权覆盖', gate)
        self.assertIn('无需再确认', gate)
        for reason in ('用户明确要求先过目', '实质产品取舍', '超出授权范围', '不可逆操作'):
            self.assertIn(reason, gate)
        self.assertNotIn('PrepPRD 是唯一的人工确认点', body)
        self.assertNotIn('用户确认 PrepPRD（说', body)
        self.assertNotIn('→用户确认PrepPRD→', body)
        self.assertNotIn('用户对补全版说', body)
        self.assertNotIn('所有交互点 → Research Subagent 代答', body)
        self.assertNotIn('Golden Path 确认后', body)
        self.assertIn('执行者自选的依据记在任务里', body)
        self.assertIn('用户实际拍板修法、改动方向或功能方向时', body)

    def test_selects_one_versioned_poteto_play_before_execution(self):
        source = SKILL.read_text()
        entry = source.split('## 第零步 Phase 1', 1)[1].split('## 第零步 Phase 2', 1)[0]
        self.assertIn('Intent', entry)
        self.assertIn('DoD', entry)
        self.assertIn('coding_pathway_selection', entry)
        self.assertIn("dev/pstack.lock.json", entry)
        self.assertIn("read-poteto-play.sh --revision", entry)
        for play in ('bug-fix', 'feature', 'refactoring'):
            self.assertIn(play, entry)
        self.assertNotIn('systematic-debugging →', source)
        self.assertRegex(entry, re.compile(r'恢复.*同一.*PLAY'))

    def test_only_known_tasks_claim_before_intake(self):
        body = SKILL.read_text().split('---', 2)[2]
        claim = body.index('## 第零步 Phase 0')
        intake = body.index('## 第零步 Phase 1')
        self.assertIn('## Phase 2.6：任务归位', body, '范围明确后才处理归属')
        placement = body.index('## Phase 2.6：任务归位')
        self.assertLess(claim, intake)
        self.assertLess(intake, placement)
        self.assertNotIn('## 第零步 Phase -1', body)
        framed = body[intake:placement]
        self.assertIn('用户原话', framed)
        self.assertIn('对话上下文', framed)
        for invocation in ('investigation', '--skill sharpen', 'prototype', '--skill figure-it-out'):
            self.assertIn(invocation, framed)
        self.assertNotIn('POST localhost:5221/api/brain/projects', body[:placement])
        self.assertIn('suggestion=create', body[placement:])
        self.assertIn('单项工作', body[placement:])

    def test_selected_play_controls_all_paths_without_shadow_workflow(self):
        body = SKILL.read_text().split('---', 2)[2]
        for legacy in ('GAN 对抗', 'Research Subagent', 'superpowers:', 'brainstorming',
                       'subagent-driven-development', 'writing-plans', 'Challenger sub-agent'):
            self.assertFalse(legacy in body, f'当前入口仍含旧流程 {legacy}')
        feature_path = body.split('## 第零步 Phase 1', 1)[1]
        for legacy in ('三条执行路径', '路径 A', '路径 B', '路径 C', 'Harness Pipeline', 'new-task.mjs'):
            self.assertNotIn(legacy, SKILL.read_text(), legacy)
        self.assertFalse((SKILL.parent / 'steps/autonomous-research-proxy.md').exists())
        self.assertNotIn('superpowers', (ROOT / 'engine-worktree/SKILL.md').read_text().lower())

    def test_claimed_owner_activates_before_freezing_the_play(self):
        body = SKILL.read_text()
        self.assertLess(body.index('单独 PATCH'), body.index('result.coding_pathway_selection'))
        self.assertIn('in_progress', body.split('单独 PATCH')[1].split('result.coding_pathway_selection')[0])
        self.assertFalse((SKILL.parent / 'references/harness-bridge.md').exists())
        self.assertNotIn('harness-mode', (SKILL.parent / 'feature.yaml').read_text())

    def test_direct_entry_preserves_intent_and_delivery(self):
        entry, delivery = SKILL.read_text().split('## PrepPRD 落地', 1)
        for phrase in ('已知文件', '用户可观察的结果', '只读调查', '已登记的 PLAY'):
            self.assertIn(phrase, entry, phrase)
        for phase in ('autopilot-full', 'opening-a-pr', 'babysit', 'shipping', '原任务执行者'):
            self.assertIn(phase, delivery, phase)
        feature_path = entry + delivery
        self.assertIn('figure-it-out', feature_path)
        self.assertIn('feature', feature_path)
        for governance in ('engine-worktree', 'engine-ship', 'engine-pr-watchdog', 'handoff'):
            self.assertIn(governance, feature_path)

    def test_prepprd_and_shipping_follow_the_repository_runtime(self):
        source = SKILL.read_text()
        prep_and_ship = source.split('## PrepPRD 落地', 1)[1].split('## 哨兵', 1)[0]
        for phrase in ('Cecelia 调用 `engine-worktree`', 'Workspace 和 Toonflow',
                       '已有受管隔离工作目录', 'scripts/watch-pr', '--status-only', '--queued-stack',
                       '--match-head-commit', '独立验证', 'ship_candidate', '目标分支'):
            self.assertIn(phrase, prep_and_ship)

        for skill in ('dev', 'engine-ship', 'engine-pr-watchdog'):
            body = (SKILL.parent.parent / skill / 'SKILL.md').read_text().split('---', 2)[2]
            for old in ('coding_pathway_stage_verification', 'coding_pathway_verification',
                        '独立验签', '独立签名', 'poteto-merge-gate', 'candidate-ready-v1'):
                self.assertNotIn(old, body, f'{skill} 仍要求 {old}')
        self.assertIn('Workspace 的交付', prep_and_ship)
        workspace = prep_and_ship.split('Workspace 的交付', 1)[1].split('Toonflow 经', 1)[0]
        self.assertIn('原任务执行者', workspace)
        self.assertIn('gh pr merge', workspace)
        self.assertIn('--match-head-commit "$EXPECTED_HEAD"', workspace)

    def test_refuses_invalid_upstream_play_identifier(self):
        command = ['bash', str(SKILL.parent / 'scripts/read-poteto-play.sh'), '../bug-fix']
        result = subprocess.run(command, capture_output=True, text=True, timeout=3)
        self.assertEqual(result.returncode, 2)
        self.assertIn('无效的 Poteto PLAY', result.stderr)


if __name__ == '__main__': unittest.main()
