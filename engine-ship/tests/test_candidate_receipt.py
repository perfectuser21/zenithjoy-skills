"""执行实际Skill Bash及同release helper；GitHub/git为边界夹具，Brain为本人HTTP。"""
import copy
import http.server
import hashlib
import json
import os
from pathlib import Path
import re
import shlex
import shutil
import subprocess
import tempfile
import threading
import unittest

ROOT = Path(__file__).resolve().parents[2]
TASK = '11111111-1111-4111-8111-111111111111'
HEAD = 'a' * 40
REPO = 'perfectuser21/cecelia'
WORKSPACE = 'perfectuser21/zenithjoy-workspace'
TOONFLOW = 'perfectuser21/zenithjoy-toonflow'
CANDIDATE_EVENTS = {WORKSPACE: 'Workspace', TOONFLOW: 'Toonflow'}
ACTOR = 'codex:owned-review'
URL = 'https://github.com/' + REPO + '/pull/7'
POST_MERGE = '镜像与发布验收'


class CandidateReceiptTest(unittest.TestCase):
    def run_entry(self, mode='ok', *, watchdog=False, legacy_selection=False, rewritten_readback=False,
                  executor_layout=None, bad_identity=None, repo=REPO, retry=False):
        with tempfile.TemporaryDirectory(prefix='engine-ship-owned-') as tmp:
            base = Path(tmp)
            release = base / 'fixed release'
            shutil.copytree(ROOT / 'engine-ship', release / 'engine-ship', ignore=shutil.ignore_patterns('__pycache__'))
            loaded = base / 'installed' / 'engine-ship'
            loaded.parent.mkdir()
            loaded.symlink_to(release / 'engine-ship', target_is_directory=True)
            skill = loaded / 'SKILL.md'
            text = skill.read_text()
            block = re.search(r'```bash\n(# engine-ship candidate receipt\n.*?)```', text, re.S)
            self.assertIsNotNone(block, '真实Skill缺候选回执入口，不能以旧completed回调充交付')
            commands = block.group(1)
            if watchdog:
                shutil.copytree(ROOT / 'engine-pr-watchdog', release / 'engine-pr-watchdog')
                installed_watchdog = loaded.parent / 'engine-pr-watchdog'
                installed_watchdog.symlink_to(release / 'engine-pr-watchdog', target_is_directory=True)
                skill = installed_watchdog / 'SKILL.md'
                step = skill.read_text().split('## Step 5:', 1)[1].split('### Step 5.', 1)[0]
                commands = step.split('```bash\n', 1)[1].split('```', 1)[0]
                if mode == 'watchdog-escaped-ship-helper':
                    outside = base / 'escaped-ship.py'
                    outside.write_text("raise RuntimeError('escaped dependency executed')")
                    helper = release / 'engine-ship/scripts/record-candidate.py'
                    helper.unlink()
                    helper.symlink_to(outside)
            if mode == 'wrong-version':
                (release / 'engine-ship/SKILL.md').write_text(re.sub(r'^version: .*$', 'version: 0.0.0', text, flags=re.M))
            if mode == 'missing-helper':
                (release / 'engine-ship/scripts/record-candidate.py').unlink()
            if mode == 'escaped-helper':
                helper = release / 'engine-ship/scripts/record-candidate.py'
                outside = base / 'wrong.py'
                outside.write_text("print('CANDIDATE_RECORDED: escaped helper')")
                helper.unlink()
                helper.symlink_to(outside)
            mode_file = base / '.dev-mode.cp-owned'
            mode_file.write_text('task_id: '+TASK+'\nstep_4_ship: pending\n')
            if mode == 'marker-wrong-task': mode_file.write_text('task_id: bad\nstep_4_ship: pending\n')
            if mode == 'marker-duplicate': mode_file.write_text('task_id: '+TASK+'\nstep_4_ship: pending\nstep_4_ship: done\n')
            facts = base / 'facts.json'
            artifact = base / 'owned-result.json'
            artifact.write_text('{"passed":true,"tests":2}\n')
            item = {'path':str(artifact),'sha256':hashlib.sha256(artifact.read_bytes()).hexdigest(),
                    'command':'python3 owned-test.py','result':'exit 0; 2 tests passed'}
            if mode == 'junk-evidence': item = {'junk':True}
            if mode == 'missing-location': item.pop('path')
            if mode == 'bad-sha256': item['sha256'] = 'not-a-hash'
            if mode == 'wrong-sha256': item['sha256'] = 'c' * 64
            if mode == 'empty-command': item['command'] = '  '
            if mode == 'empty-result': item['result'] = ''
            if mode == 'missing-artifact': item['path'] = str(base/'not-present.json')
            if mode in ('https-evidence', 'poteto-https-only'): item['path'] = 'https://example.invalid/owned-result.json'
            report = {'facts': ['已修复当前CLI回归'], 'evidence': [item]}
            if mode.startswith('poteto-') and mode != 'poteto-missing-dod':
                report['dod_evidence'] = {'其他验收标准' if mode == 'poteto-wrong-dod' else '原回归通过': item['sha256']}
            if mode == 'poteto-unbound-dod':
                report['dod_evidence']['原回归通过'] = 'f' * 64
            if mode == 'poteto-empty-dod':
                report['dod_evidence'] = {}
            facts.write_text(json.dumps(report))
            if mode == 'poteto-duplicate-binding':
                facts.write_text(facts.read_text().replace('"dod_evidence": {',
                    '"dod_evidence": {' + json.dumps('原回归通过') + ': "' + item['sha256'] + '", '))
            bindir = base / 'bin'
            bindir.mkdir()
            gh = bindir / 'gh'
            gh.write_text("""#!/usr/bin/env python3
import json,os,sys,pathlib
p=pathlib.Path(os.environ['OWNED_FIXTURE']);m=os.environ['OWNED_MODE']
repo=os.environ['OWNED_REPO']
with (p/'calls').open('a') as f:f.write(json.dumps(['gh']+sys.argv[1:])+'\\n')
if sys.argv[1]=='api':
    data=json.load(sys.stdin)
    with (p/'calls').open('a') as f:f.write(json.dumps(data)+'\\n')
    proof=p/'brain-proof-read'
    if not proof.exists():sys.exit(2)
    proof.unlink()
    if m=='poteto-dispatch-rejected' or (m=='poteto-wake-retry' and not (p/'attempted').exists()):
        (p/'attempted').touch()
        print('untrusted fixture diagnostic', file=sys.stderr)
        sys.exit(1)
    sys.exit(0)
if sys.argv[1:3]==['workflow','run']:
    if not (p/'brain-proof-read').exists() or m=='poteto-dispatch-rejected':sys.exit(1)
    sys.exit(0)
if m=='gh-error':sys.exit(1)
if m=='bad-pr-json':print('{broken');sys.exit(0)
if m.startswith('watchdog-'):
    state='CLOSED' if m.startswith('watchdog-closed') else 'MERGED'
    if m=='watchdog-github-unavailable': sys.exit(1)
    if m=='watchdog-still-open': state='OPEN'
    if '--jq' in sys.argv: print(state)
    else: print(json.dumps({'number':7,'url':'https://github.com/perfectuser21/cecelia/pull/7',
          'headRefOid':('c' if m.endswith('wrong-head') else 'a')*40,'state':state,
          'mergeCommit':{'oid':'d'*40} if state=='MERGED' else None}))
    sys.exit(0)
print(json.dumps({'number':7,'url':('https://github.com/other/repo/pull/7' if m=='wrong-repo' else 'https://github.com/'+repo+'/pull/7'),'headRefOid':('c'*40 if m=='wrong-head' else 'a'*40),'state':{'closed':'CLOSED','merged':'MERGED','unknown':'UNKNOWN'}.get(m,'OPEN'),
  'headRefName':'cp-unrelated' if m=='poteto-toonflow-wrong-pr-head' else 'cp-toonflow-test',
  'baseRefName':'main' if m=='poteto-toonflow-wrong-pr-base' else 'master'}))
""")
            gh.chmod(0o755)
            git = bindir / 'git'
            git.write_text("#!/bin/sh\ncase \"$*\" in *'rev-parse HEAD') printf '%s\\n' '"+HEAD+"';; 'status --porcelain') exit 0;; *'worktree remove'*) echo worktree-remove >> \"$OWNED_FIXTURE/calls\";; *) exit 91;; esac\n")
            git.chmod(0o755)
            curl = bindir / 'curl'
            curl.write_text("""#!/usr/bin/env python3
import json, os, pathlib, sys
p=pathlib.Path(os.environ['OWNED_FIXTURE'])
with (p/'calls').open('a') as f:
    f.write('forbidden-curl '+json.dumps(sys.argv[1:])+'\\n')
sys.exit(0)
""")
            curl.chmod(0o755)
            current = {'id': TASK, 'status': 'in_progress', 'claimed_by': ACTOR,
                       'payload': {'repo': repo.split('/')[1]}, 'result': {'unrelated': {'keep': True}}}
            if mode.startswith('poteto-') or watchdog:
                current['task_type'] = 'dev'
                current['result']['coding_pathway_selection'] = {
                    'playbook': 'bug-fix', 'source_revision': 'b' * 40, 'intent': '修复回归',
                    'actor': ACTOR, 'acceptance': ['原回归通过'],
                }
            if repo == TOONFLOW and mode.startswith('poteto-'):
                current['task_type'] = 'codex_dev'
                current['payload'].update({
                    'base_repo': repo, 'base_ref': 'refs/heads/master',
                    'map_scope': ['toonflow_managed_coding'], 'branch': 'cp-toonflow-test', 'base_sha': 'b' * 40,
                })
                if mode == 'poteto-historical-toonflow':
                    current['task_type'] = 'dev'
                    current.pop('payload')
                if mode == 'poteto-toonflow-dev-task':
                    current['task_type'] = 'dev'
                for field, value in {
                    'base_repo': 'other/zenithjoy-toonflow', 'base_ref': 'refs/heads/main',
                    'map_scope': ['toonflow_managed_coding', 'F1'], 'branch': 'feature/toonflow',
                    'base_sha': 'short',
                }.items():
                    if mode == 'poteto-toonflow-wrong-' + field:
                        current['payload'][field] = value
            criteria = current['result'].get('coding_pathway_selection', {}).get('acceptance')
            if mode in ('poteto-partial', 'poteto-preserve-full', 'poteto-full-after-stage', 'poteto-stage-after-empty',
                        'watchdog-pending', 'watchdog-partial-pass', 'watchdog-late-evidence',
                        'watchdog-invalid-late-evidence', 'watchdog-webhook-after-proof'):
                criteria.append(POST_MERGE)
            if mode == 'poteto-duplicate-criterion':
                criteria.append(criteria[0])
            if mode == 'poteto-wrong-owner':
                current['claimed_by'] = 'different-actor'
            if mode == 'poteto-wrong-task-repo':
                current['payload']['repo'] = 'zenithjoy-skills'
            if mode == 'poteto-missing-task-repo':
                current['payload'].pop('repo')
            proof = {'task_id': TASK, 'actor': ACTOR, 'playbook': 'bug-fix',
                     'source_revision': 'b' * 40, 'head_sha': HEAD, 'pr_url': URL,
                     'evidence': [{'criterion': '原回归通过', 'ref': item.get('path'),
                                   'sha256': item.get('sha256')}]}
            if mode == 'poteto-preserve-full':
                original = {**proof, 'verdict': 'pass', 'evidence': [
                    *proof['evidence'], {**proof['evidence'][0], 'criterion': POST_MERGE}
                ]}
                current['result']['coding_pathway_verification'] = original
                current['_expected_full'] = copy.deepcopy(original)
            if mode == 'poteto-full-after-stage':
                current['result']['coding_pathway_stage_verification'] = {
                    **proof, 'stage': 'candidate', 'verdict': 'recorded', 'pending_criteria': [POST_MERGE],
                }
                report['dod_evidence'][POST_MERGE] = item['sha256']
                facts.write_text(json.dumps(report))
            if mode == 'poteto-stage-after-empty':
                current['result']['coding_pathway_stage_verification'] = {
                    **proof, 'stage': 'candidate', 'verdict': 'recorded',
                    'evidence': [], 'pending_criteria': list(criteria),
                }
            if watchdog:
                mode_file.write_text('task_id: '+TASK+'\nstep_4_ship: done\n')
                current['result']['ship_candidate'] = {
                    'schema_version': 1, 'stage': 'candidate', 'task_id': TASK, 'actor': ACTOR,
                    'repo': REPO, 'pr_url': URL, 'pr_number': 7, 'head_sha': HEAD, 'pr_state': 'OPEN',
                    'merged': False, 'facts': report['facts'], 'evidence': report['evidence'],
                }
                if mode in ('watchdog-pending', 'watchdog-partial-pass', 'watchdog-late-evidence',
                            'watchdog-invalid-late-evidence', 'watchdog-webhook-after-proof'):
                    current['result']['coding_pathway_stage_verification'] = {
                        **proof, 'stage': 'candidate', 'verdict': 'recorded', 'pending_criteria': [POST_MERGE],
                    }
                if mode in ('watchdog-complete', 'watchdog-partial-pass', 'watchdog-readback-mismatch',
                            'watchdog-stale-full', 'watchdog-webhook-completed',
                            'watchdog-conflicting-terminal', 'watchdog-conflicting-handoff'):
                    current['result']['coding_pathway_verification'] = {**proof, 'verdict': 'pass'}
                if mode in ('watchdog-webhook-completed', 'watchdog-conflicting-terminal',
                            'watchdog-conflicting-handoff'):
                    current['status'] = 'completed'
                    current['claimed_by'] = None
                    current['result']['handoff'] = {
                        'schema_version': 1, 'task_id': TASK,
                        'verdict': 'FAIL' if mode == 'watchdog-conflicting-handoff' else 'PASS',
                        'title': 'webhook 保留的交接内容', 'artifacts': {'pr_urls': [URL]},
                    }
                if mode == 'watchdog-conflicting-terminal':
                    current['result']['ship_terminal'] = {'head_sha': 'c' * 40}
                if mode == 'watchdog-webhook-after-proof':
                    current['result']['ship_terminal'] = {
                        'schema_version': 1, 'task_id': TASK, 'actor': ACTOR, 'repo': REPO,
                        'pr_url': URL, 'pr_number': 7, 'head_sha': HEAD, 'pr_state': 'MERGED',
                        'merge_sha': 'd' * 40, 'pending_criteria': [POST_MERGE],
                    }
                if mode.startswith('watchdog-no-selection-'):
                    current['result'].pop('coding_pathway_selection')
                    current['task_type'] = mode.removeprefix('watchdog-no-selection-')
                    if current['task_type'] == 'research-coding-intent':
                        current['task_type'] = 'research'
                        current['payload']['work_kind'] = 'coding_mutation'
                    if current['task_type'] == 'missing':
                        current.pop('task_type')
                if mode == 'watchdog-stale-full':
                    current['result']['coding_pathway_verification']['head_sha'] = 'c' * 40
                if mode.endswith('wrong-task'):
                    current['result']['ship_candidate']['task_id'] = '22222222-2222-4222-8222-222222222222'
                if mode in ('watchdog-late-evidence', 'watchdog-invalid-late-evidence',
                            'watchdog-webhook-after-proof'):
                    final_artifact = base / 'owned-publish-receipt.json'
                    final_artifact.write_text('{"readback":"verified mock deployment"}\n')
                    final_item = {'path': str(final_artifact),
                        'sha256': hashlib.sha256(final_artifact.read_bytes()).hexdigest(),
                        'command': 'verify-fixture-deployment', 'result': 'readback verified'}
                    if mode == 'watchdog-invalid-late-evidence':
                        final_artifact.write_text('tampered after hashing')
                    facts.write_text(json.dumps({'facts': ['后置验收真实读回'], 'evidence': [final_item],
                                                 'dod_evidence': {POST_MERGE: final_item['sha256']}}))
            aliases = {'playbook': 'play', 'source_revision': 'upstream_sha', 'acceptance': 'dod'}
            if legacy_selection or executor_layout == 'legacy':
                selection = current['result']['coding_pathway_selection']
                for canonical, legacy in aliases.items():
                    selection[legacy] = selection.pop(canonical)
            if executor_layout in ('legacy', 'historical', 'feature'):
                selection = current['result']['coding_pathway_selection']
                selection['executor'] = {'actor': selection.pop('actor')}
                if executor_layout == 'historical':
                    selection.update({'play': 'Bug fix', 'DoD': list(selection['acceptance'])})
            if executor_layout == 'feature':
                selection['actor'] = ACTOR
                selection.update({'playbook': 'feature', 'play': 'feature', 'DoD': list(selection['acceptance']),
                                  'upstream_sha': 'e' * 40})
                for key in ('coding_pathway_verification', 'coding_pathway_stage_verification'):
                    if key in current['result']:
                        current['result'][key]['playbook'] = 'feature'
            if executor_layout == 'original-executor':
                selection = current['result']['coding_pathway_selection']
                selection.update({'original_executor': selection.pop('actor'), 'playbook': 'feature',
                                  'play': 'feature', 'upstream_sha': 'e' * 40,
                                  'playbook_sha256': 'f' * 64})
                for key in ('coding_pathway_verification', 'coding_pathway_stage_verification'):
                    if key in current['result']:
                        current['result'][key]['playbook'] = 'feature'
                if mode == 'poteto-preserve-full':
                    old_identity = {'pr_url': URL.replace('/7', '/6'), 'head_sha': 'c' * 40}
                    current['result']['ship_candidate'] = {
                        **old_identity, 'schema_version': 1, 'stage': 'candidate', 'task_id': TASK,
                        'actor': ACTOR, 'repo': REPO, 'pr_number': 6, 'pr_state': 'OPEN',
                        'merged': False, 'facts': report['facts'], 'evidence': report['evidence'],
                    }
                    old_full = current['result']['coding_pathway_verification']
                    old_full.update(old_identity)
                    current['_expected_full'] = copy.deepcopy(old_full)
                frozen_mutations = {
                    'missing-original': lambda: selection.pop('original_executor'),
                    'blank-original': lambda: selection.update(original_executor='\ufeff \t'),
                    'conflicting-original': lambda: selection.update(original_executor='wrong:original'),
                    'mixed-actor': lambda: selection.update(actor=ACTOR),
                    'mixed-executor': lambda: selection.update(executor={'actor': ACTOR}),
                    'mixed-DoD': lambda: selection.update(DoD=selection['acceptance']),
                    'mixed-dod': lambda: selection.update(dod=selection['acceptance']),
                    'bad-source': lambda: selection.update(source_revision='wrong:source'),
                    'bad-upstream': lambda: selection.update(upstream_sha='wrong:upstream'),
                    'bad-digest': lambda: selection.update(playbook_sha256='wrong:digest'),
                }
                if bad_identity in frozen_mutations:
                    frozen_mutations[bad_identity]()
            if bad_identity in ('modern-mixed-same', 'modern-mixed-conflict'):
                frozen = current['result']['coding_pathway_selection']
                frozen['original_executor'] = ACTOR if bad_identity == 'modern-mixed-same' else 'wrong:actor'
            if bad_identity == 'wrong-claim':
                current['claimed_by'] = 'other:claim'
            elif bad_identity == 'missing-claim':
                current['claimed_by'] = None
            elif bad_identity == 'candidate-actor':
                current['result']['ship_candidate']['actor'] = 'other:actor'
            elif bad_identity == 'frozen-actor':
                selection['executor']['actor'] = 'other:actor'
            elif bad_identity == 'frozen-dod':
                selection['DoD'] = ['其他验收']
            elif bad_identity == 'candidate-pr':
                current['result']['ship_candidate']['pr_url'] = URL.replace('/7', '/8')
            elif bad_identity == 'candidate-head':
                current['result']['ship_candidate']['head_sha'] = 'c' * 40
            elif bad_identity == 'terminal-status':
                current['status'] = 'failed'
            elif bad_identity == 'missing-full-proof':
                current['result'].pop('coding_pathway_verification')
            trace = []
            class Handler(http.server.BaseHTTPRequestHandler):
                def log_message(self, *_args):
                    pass
                def send_json(self, value, code=200):
                    self.send_response(code)
                    self.send_header('Content-Type', 'application/json')
                    self.end_headers()
                    self.wfile.write(json.dumps(value).encode())
                def do_GET(self):
                    trace.append({'method': 'GET', 'path': self.path})
                    if mode == 'get-error': return self.send_json({'error':'owned unavailable'}, 503)
                    if mode == 'bad-task-json':
                        self.send_response(200); self.end_headers(); self.wfile.write(b'{broken'); return
                    out = copy.deepcopy(current)
                    if rewritten_readback and len(trace) > 1:
                        selection = out['result']['coding_pathway_selection']
                        for canonical, legacy in aliases.items():
                            selection[canonical] = selection.pop(legacy)
                    if mode == 'wrong-task': out['id'] = 'bad'
                    if mode == 'terminal-task': out['status'] = 'completed'
                    if mode in ('readback-mismatch', 'poteto-readback-mismatch') and len(trace) > 1: out['result']['ship_candidate']['head_sha'] = 'c' * 40
                    if mode == 'watchdog-readback-mismatch' and len(trace) > 1:
                        out['result']['ship_terminal']['merge_sha'] = 'c' * 40
                    if len(trace) > 1 and mode != 'poteto-readback-mismatch':
                        (base/'brain-proof-read').touch()
                    self.send_json(out)
                def do_PATCH(self):
                    body = json.loads(self.rfile.read(int(self.headers['Content-Length'])))
                    trace.append({'method': 'PATCH', 'path': self.path, 'body': body})
                    if mode == 'patch-error': return self.send_json({'error': 'fixture rejected'}, 500)
                    current['result'].update(body.get('result', {}))
                    if 'status' in body:
                        current['status'] = body['status']
                        if current['status'] in ('completed', 'completed_no_pr', 'failed'):
                            current['claimed_by'] = None
                    if mode == 'watchdog-webhook-after-proof' and 'coding_pathway_verification' in body['result']:
                        current['status'] = 'completed'
                        current['claimed_by'] = None
                    self.send_json(current)
            server = http.server.ThreadingHTTPServer(('127.0.0.1', 0), Handler)
            thread = threading.Thread(target=server.serve_forever, daemon=True)
            thread.start()
            try:
                replacements = {
                    '<本次实际加载的SKILL.md绝对路径>': str(skill),
                    '<Task UUID>': TASK, '<owner/repo>': repo, '<PR号>': '7',
                    '<当前候选完整HEAD>': HEAD, '<执行者>': 'codex:owned-review',
                    '<事实证据JSON绝对路径>': str(facts),
                    '<本仓.dev-mode绝对路径>': str(mode_file),
                    '<Brain API根地址>': 'http://127.0.0.1:' + str(server.server_port),
                }
                for key, value in replacements.items(): commands = commands.replace(shlex.quote(key), shlex.quote(value))
                if watchdog:
                    commands = ('\n'.join(
                        f'{key}={shlex.quote(value)}' for key, value in {
                            'PR_NUMBER': '7', 'REPO': REPO, 'WORKTREE_PATH': str(base),
                            'DEV_MODE_FILE': str(mode_file), 'LOADED_SKILL_MD': str(skill),
                            'BRAIN_URL': replacements['<Brain API根地址>'],
                            'WATCHDOG_FACTS_FILE': str(facts) if (
                                mode.endswith('late-evidence') or mode == 'watchdog-webhook-after-proof') else '',
                        }.items()) + '\n' + commands)
                poison = base / 'engine-ship/scripts'
                poison.mkdir(parents=True)
                (poison / 'record-candidate.py').write_text("raise Exception('CWD fallback executed')")
                env = {**os.environ, 'PATH': str(bindir)+os.pathsep+os.environ['PATH'], 'OWNED_FIXTURE':str(base), 'OWNED_MODE': mode, 'OWNED_REPO': repo, 'PYTHONDONTWRITEBYTECODE':'1'}
                result = subprocess.run(['bash','-euo','pipefail','-c',commands],cwd=base,env=env,capture_output=True,text=True,timeout=15)
                if retry:
                    self.assertEqual(result.returncode, 12, result.stdout)
                    self.assertIn('step_4_ship: pending', mode_file.read_text())
                    self.assertEqual(current['result']['ship_candidate']['head_sha'], HEAD)
                    result = subprocess.run(['bash','-euo','pipefail','-c',commands],cwd=base,env=env,capture_output=True,text=True,timeout=15)
            finally:
                server.shutdown(); server.server_close(); thread.join()
            current['_owned_marker'] = mode_file.read_text()
            return result, trace, current, (base/'calls').read_text() if (base/'calls').exists() else ''

    def test_trusted_main_refresh_follows_verified_stage_or_full_readback(self):
        for mode in ('poteto-ok', 'poteto-partial'):
            with self.subTest(mode=mode):
                result, _, state, calls = self.run_entry(mode)
                self.assertEqual(result.returncode, 0, result.stderr)
                refresh = ['gh', 'workflow', 'run', 'poteto-merge-gate.yml', '--repo', REPO,
                           '--ref', 'main', '-f', 'pr_number=7']
                self.assertEqual(json.loads(calls.splitlines()[-1]), refresh)
                if mode == 'poteto-partial':
                    self.assertNotIn('coding_pathway_verification', state['result'])

    def test_empty_stage_never_requests_trusted_merge_refresh(self):
        result, _, _, calls = self.run_entry('poteto-empty-dod')
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertNotIn('workflow', calls)

    def test_dispatches_exactly_the_candidate_after_brain_readback(self):
        for repo, product in CANDIDATE_EVENTS.items():
            expected = {'event_type': f'poteto-{product.lower()}-candidate-ready-v1',
                        'client_payload': {'repo': repo, 'pr': 7, 'head': HEAD}}
            for mode in ('poteto-ok', 'poteto-partial'):
                with self.subTest(mode=mode, repo=repo):
                    result, trace, state, calls = self.run_entry(mode, repo=repo)
                    self.assertEqual(result.returncode, 0, result.stderr)
                    self.assertEqual([entry['method'] for entry in trace], ['GET', 'PATCH', 'GET'])
                    self.assertIn('dispatches', calls)
                    argv, payload = map(json.loads, calls.splitlines()[-2:])
                    self.assertEqual(argv, ['gh', 'api', '--hostname', 'github.com', '--method', 'POST',
                                            f'repos/{repo}/dispatches', '--input', '-'])
                    self.assertEqual(payload, expected)
                    self.assertIn('step_4_ship: done', state['_owned_marker'])

    def test_does_not_dispatch_an_empty_or_unconfirmed_candidate(self):
        for repo in CANDIDATE_EVENTS:
            for mode in ('poteto-empty-dod', 'ok', 'poteto-readback-mismatch', 'poteto-wrong-task-repo'):
                with self.subTest(mode=mode, repo=repo):
                    _, _, _, calls = self.run_entry(mode, repo=repo)
                    self.assertNotIn('dispatches', calls)
        for repo in ('perfectuser21/zenithjoy-skills', 'other/zenithjoy-toonflow'):
            with self.subTest(repo=repo):
                _, _, _, calls = self.run_entry('poteto-ok', repo=repo)
                self.assertNotIn('dispatches', calls)

    def test_toonflow_records_without_dispatch_for_legacy_and_nonmatching_managed_identity(self):
        modes = ('poteto-historical-toonflow', 'poteto-missing-task-repo', 'poteto-toonflow-dev-task',
                 'poteto-toonflow-wrong-base_repo', 'poteto-toonflow-wrong-base_ref',
                 'poteto-toonflow-wrong-map_scope', 'poteto-toonflow-wrong-branch', 'poteto-toonflow-wrong-base_sha',
                 'poteto-toonflow-wrong-pr-head', 'poteto-toonflow-wrong-pr-base')
        for mode in modes:
            with self.subTest(mode=mode):
                result, trace, state, calls = self.run_entry(mode, repo=TOONFLOW)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual([entry['method'] for entry in trace], ['GET', 'PATCH', 'GET'])
                self.assertEqual(state['result']['ship_candidate']['repo'], TOONFLOW)
                self.assertIn('step_4_ship: done', state['_owned_marker'])
                self.assertNotIn('dispatches', calls)

    def test_dispatch_rejection_retains_candidate_and_retries_identically(self):
        for repo, product in CANDIDATE_EVENTS.items():
            with self.subTest(repo=repo):
                result, _, state, calls = self.run_entry('poteto-dispatch-rejected', repo=repo)
                self.assertEqual(result.returncode, 12)
                self.assertIn(f'{product} 候选通知未确认', result.stderr)
                self.assertNotIn('untrusted fixture diagnostic', result.stderr)
                self.assertIn('step_4_ship: pending', state['_owned_marker'])
                self.assertEqual(state['result']['ship_candidate']['head_sha'], HEAD)
                self.assertIn('dispatches', calls)
                result, trace, state, calls = self.run_entry('poteto-wake-retry', repo=repo, retry=True)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual([entry['method'] for entry in trace], ['GET', 'PATCH', 'GET', 'GET', 'GET'])
                first, second = [json.loads(line) for line in calls.splitlines() if line.startswith('{')]
                self.assertEqual(first, second)
                self.assertIn('step_4_ship: done', state['_owned_marker'])

    def test_rejected_refresh_preserves_proof_and_pending_marker(self):
        result, _, state, calls = self.run_entry('poteto-dispatch-rejected')
        self.assertEqual(result.returncode, 12)
        self.assertIn('workflow', calls)
        self.assertIn('coding_pathway_stage_verification', state['result'])
        self.assertIn('step_4_ship: pending', state['_owned_marker'])

    def test_mismatched_readback_does_not_request_refresh(self):
        result, _, _, calls = self.run_entry('poteto-readback-mismatch')
        self.assertEqual(result.returncode, 12)
        self.assertNotIn('workflow', calls)

    def test_open_candidate_real_receipt_without_terminal_claim(self):
        r, trace, state, calls = self.run_entry()
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual([x['method'] for x in trace], ['GET','PATCH','GET'])
        body = trace[1]['body']
        self.assertEqual(set(body), {'result'})
        self.assertEqual(set(body['result']), {'ship_candidate'})
        candidate = state['result']['ship_candidate']
        for key,value in {'head_sha':HEAD,'pr_url':'https://github.com/'+REPO+'/pull/7','actor':'codex:owned-review','stage':'candidate','merged':False}.items(): self.assertEqual(candidate[key],value)
        self.assertTrue(candidate['facts']); self.assertTrue(candidate['evidence'])
        self.assertEqual(state['status'],'in_progress')
        self.assertIn('step_4_ship: done',state['_owned_marker'])
        self.assertEqual(state['result']['unrelated'],{'keep':True})
        self.assertNotIn('PASS',json.dumps(candidate))
        self.assertNotIn('forbidden-curl',calls)

    def test_poteto_evidence_is_validated_and_saved_on_the_original_task(self):
        result, trace, state, _ = self.run_entry('poteto-ok')
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual([entry['method'] for entry in trace], ['GET', 'PATCH', 'GET'])
        verification = state['result']['coding_pathway_verification']
        self.assertEqual(verification['task_id'], TASK)
        self.assertEqual(verification['head_sha'], HEAD)
        self.assertEqual(verification['playbook'], 'bug-fix')
        self.assertEqual(verification['source_revision'], 'b' * 40)
        self.assertEqual(verification['verdict'], 'pass')
        self.assertEqual(verification['evidence'][0]['criterion'], '原回归通过')
        self.assertEqual(state['status'], 'in_progress')

    def test_verified_subset_records_pending_criteria_and_invites_merge(self):
        result, trace, state, _ = self.run_entry('poteto-partial')
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual([entry['method'] for entry in trace], ['GET', 'PATCH', 'GET'])
        recorded = state['result']['coding_pathway_stage_verification']
        item = state['result']['ship_candidate']['evidence'][0]
        self.assertEqual(recorded, {'task_id': TASK, 'actor': ACTOR, 'playbook': 'bug-fix',
            'source_revision': 'b' * 40, 'head_sha': HEAD, 'pr_url': URL, 'stage': 'candidate',
            'verdict': 'recorded', 'pending_criteria': [POST_MERGE],
            'evidence': [{'criterion': '原回归通过', 'ref': item['path'], 'sha256': item['sha256']}]})
        self.assertNotIn('coding_pathway_verification', trace[1]['body']['result'])
        self.assertEqual(state['status'], 'in_progress')
        self.assertIn('step_4_ship: done', state['_owned_marker'])

    def test_frozen_legacy_fields_keep_stage_and_terminal_receipts_distinct(self):
        for mode, watchdog in [('poteto-partial', False), ('watchdog-pending', True), ('watchdog-late-evidence', True)]:
            with self.subTest(mode=mode):
                result, trace, state, calls = self.run_entry(mode, watchdog=watchdog, legacy_selection=True)
                self.assertEqual(result.returncode, 0, result.stderr)
                stored = state['result']
                self.assertEqual(stored['coding_pathway_selection'], {
                    'play': 'bug-fix', 'upstream_sha': 'b' * 40, 'actor': ACTOR, 'intent': '修复回归',
                    'dod': ['原回归通过', POST_MERGE],
                })
                for request in trace:
                    if request['method'] == 'PATCH':
                        self.assertNotIn('coding_pathway_selection', request['body']['result'])
                self.assertEqual(stored['coding_pathway_stage_verification']['pending_criteria'], [POST_MERGE])
                if mode == 'watchdog-late-evidence':
                    self.assertEqual(state['status'], 'completed')
                    self.assertEqual(stored['coding_pathway_verification']['playbook'], 'bug-fix')
                    self.assertEqual(stored['coding_pathway_verification']['source_revision'], 'b' * 40)
                    self.assertIn('worktree-remove', calls)
                else:
                    self.assertEqual(state['status'], 'in_progress')
                    self.assertNotIn('coding_pathway_verification', stored)
                    self.assertNotIn('worktree-remove', calls)

    def test_historical_feature_actual_entries_keep_frozen_source_and_receipt_scope(self):
        for mode, watchdog, status in [('poteto-partial', False, 'in_progress'),
                                       ('watchdog-pending', True, 'in_progress'),
                                       ('watchdog-late-evidence', True, 'completed')]:
            with self.subTest(mode=mode):
                result, trace, task, calls = self.run_entry(mode, watchdog=watchdog, executor_layout='feature')
                self.assertEqual(result.returncode, 0, result.stderr)
                selection = task['result']['coding_pathway_selection']
                self.assertEqual(selection['source_revision'], 'b' * 40)
                self.assertEqual(selection['upstream_sha'], 'e' * 40)
                self.assertEqual(selection['DoD'], ['原回归通过', POST_MERGE])
                self.assertEqual(task['status'], status)
                self.assertEqual('worktree-remove' in calls, status == 'completed')
                for event in trace:
                    if event['method'] == 'PATCH':
                        self.assertNotIn('coding_pathway_selection', event['body']['result'])
                proof = task['result']['coding_pathway_stage_verification']
                self.assertEqual(proof['playbook'], 'feature')
                self.assertEqual(proof['source_revision'], 'b' * 40)
                if status == 'in_progress':
                    self.assertNotIn('coding_pathway_verification', task['result'])

    def test_historical_feature_actual_terminal_entry_rejects_wrong_bindings(self):
        for mode, failure in [('watchdog-complete', 'missing-claim'),
                              ('watchdog-webhook-completed', 'wrong-claim'),
                              ('watchdog-webhook-completed', 'candidate-actor'),
                              ('watchdog-webhook-completed', 'frozen-actor'),
                              ('watchdog-webhook-completed', 'frozen-dod'),
                              ('watchdog-webhook-completed', 'candidate-head'),
                              ('watchdog-webhook-completed', 'missing-full-proof')]:
            with self.subTest(failure=failure):
                result, trace, _, calls = self.run_entry(mode, watchdog=True, executor_layout='feature',
                                                         bad_identity=failure)
                self.assertEqual(result.returncode, 12, result.stdout)
                self.assertEqual([event['method'] for event in trace], ['GET'])
                self.assertNotIn('worktree-remove', calls)

    def test_original_executor_uses_current_claim_and_keeps_frozen_source(self):
        for mode, watchdog, status in [('poteto-preserve-full', False, 'in_progress'),
                                       ('watchdog-pending', True, 'in_progress'),
                                       ('watchdog-late-evidence', True, 'completed')]:
            with self.subTest(mode=mode):
                result, trace, task, calls = self.run_entry(
                    mode, watchdog=watchdog, executor_layout='original-executor')
                self.assertEqual(result.returncode, 0, result.stderr)
                stored = task['result']
                self.assertEqual(stored['coding_pathway_selection'], {
                    'intent': '修复回归', 'source_revision': 'b' * 40, 'playbook': 'feature',
                    'original_executor': ACTOR, 'play': 'feature', 'upstream_sha': 'e' * 40,
                    'playbook_sha256': 'f' * 64, 'acceptance': ['原回归通过', POST_MERGE],
                })
                self.assertEqual(task['status'], status)
                self.assertEqual('worktree-remove' in calls, status == 'completed')
                for event in trace:
                    if event['method'] == 'PATCH':
                        self.assertNotIn('coding_pathway_selection', event['body']['result'])
                proof = stored['coding_pathway_stage_verification']
                self.assertEqual((proof['playbook'], proof['source_revision'], proof['actor']),
                                 ('feature', 'b' * 40, ACTOR))
                self.assertEqual((proof['pr_url'], proof['head_sha']), (URL, HEAD))
                if not watchdog:
                    self.assertEqual(stored['coding_pathway_verification'], task['_expected_full'])
                    self.assertNotIn('coding_pathway_verification', trace[1]['body']['result'])
                if status == 'completed':
                    self.assertIsNone(task['claimed_by'])
                    self.assertEqual(stored['coding_pathway_verification']['verdict'], 'pass')

    def test_original_executor_rejects_missing_conflicting_and_mixed_bindings(self):
        for failure in ('missing-original', 'blank-original', 'conflicting-original', 'missing-claim',
                        'wrong-claim', 'mixed-actor', 'mixed-executor', 'mixed-DoD', 'mixed-dod',
                        'bad-source', 'bad-upstream', 'bad-digest'):
            for mode, watchdog in [('poteto-partial', False), ('watchdog-pending', True)]:
                with self.subTest(mode=mode, failure=failure):
                    result, trace, task, calls = self.run_entry(
                        mode, watchdog=watchdog, executor_layout='original-executor', bad_identity=failure)
                    self.assertEqual(result.returncode, 12, result.stderr)
                    self.assertEqual([event['method'] for event in trace], ['GET'])
                    self.assertEqual(task['status'], 'in_progress')
                    self.assertNotIn('worktree-remove', calls)

    def test_modern_selection_rejects_mixed_original_executor(self):
        for failure in ('modern-mixed-same', 'modern-mixed-conflict'):
            with self.subTest(failure=failure):
                for mode, watchdog in [('poteto-partial', False), ('watchdog-pending', True)]:
                    result, trace, _, calls = self.run_entry(mode, watchdog=watchdog, bad_identity=failure)
                    self.assertEqual(result.returncode, 12, result.stderr)
                    self.assertEqual([event['method'] for event in trace], ['GET'])
                    self.assertNotIn('worktree-remove', calls)

    def test_equivalent_rewrite_of_frozen_fields_fails_readback(self):
        for mode, watchdog in [('poteto-partial', False), ('watchdog-late-evidence', True)]:
            with self.subTest(mode=mode):
                result, trace, state, calls = self.run_entry(mode, watchdog=watchdog,
                    legacy_selection=True, rewritten_readback=True)
                self.assertEqual(result.returncode, 12, result.stderr)
                self.assertEqual([entry['method'] for entry in trace], ['GET', 'PATCH', 'GET'])
                self.assertEqual(state['status'], 'in_progress')
                self.assertNotIn('worktree-remove', calls)
                self.assertNotIn('"workflow", "run"', calls)

    def test_partial_candidate_preserves_existing_full_proof(self):
        result, trace, state, _ = self.run_entry('poteto-preserve-full')
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertNotIn('coding_pathway_verification', trace[1]['body']['result'])
        self.assertEqual(state['result']['coding_pathway_verification'], state['_expected_full'])

    def test_explicitly_empty_dod_records_facts_and_all_pending_criteria(self):
        result, trace, state, _ = self.run_entry('poteto-empty-dod')
        self.assertEqual(result.returncode, 0, result.stderr)
        recorded = state['result']['coding_pathway_stage_verification']
        self.assertEqual(recorded['evidence'], [])
        self.assertEqual(recorded['pending_criteria'], ['原回归通过'])
        self.assertNotIn('coding_pathway_verification', trace[1]['body']['result'])

    def test_full_evidence_on_the_same_head_preserves_the_partial_stage(self):
        result, _, state, _ = self.run_entry('poteto-full-after-stage')
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(state['result']['coding_pathway_stage_verification']['pending_criteria'], [POST_MERGE])
        self.assertEqual(state['result']['coding_pathway_verification']['verdict'], 'pass')
        self.assertEqual([row['criterion'] for row in state['result']['coding_pathway_verification']['evidence']],
                         ['原回归通过', POST_MERGE])

    def test_same_head_can_add_first_verified_criterion_to_an_empty_stage(self):
        result, _, state, _ = self.run_entry('poteto-stage-after-empty')
        self.assertEqual(result.returncode, 0, result.stderr)
        recorded = state['result']['coding_pathway_stage_verification']
        self.assertEqual(recorded['pending_criteria'], [POST_MERGE])
        self.assertEqual([row['criterion'] for row in recorded['evidence']], ['原回归通过'])
        self.assertNotIn('coding_pathway_verification', state['result'])

    def test_invalid_or_unverified_dod_cannot_write_a_poteto_receipt(self):
        for mode in ('poteto-missing-dod', 'poteto-wrong-dod', 'poteto-https-only',
                     'poteto-unbound-dod', 'poteto-duplicate-binding', 'poteto-duplicate-criterion',
                     'poteto-wrong-owner', 'poteto-wrong-task-repo'):
            with self.subTest(mode=mode):
                result, trace, _, _ = self.run_entry(mode)
                self.assertNotEqual(result.returncode, 0)
                self.assertFalse(any(entry['method'] == 'PATCH' for entry in trace))

    def test_watchdog_records_merge_and_pending_without_terminal_handoff_or_cleanup(self):
        for mode in ('watchdog-pending', 'watchdog-partial-pass'):
            with self.subTest(mode=mode):
                result, trace, state, calls = self.run_entry(mode, watchdog=True)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual([entry['method'] for entry in trace], ['GET', 'PATCH', 'GET'])
                self.assertNotIn('status', trace[1]['body'])
                self.assertNotIn('handoff', trace[1]['body']['result'])
                self.assertEqual(state['status'], 'in_progress')
                self.assertEqual(state['result']['ship_terminal']['pr_state'], 'MERGED')
                self.assertEqual(state['result']['ship_terminal']['head_sha'], HEAD)
                self.assertIn(POST_MERGE, state['result']['ship_terminal']['pending_criteria'])
                self.assertNotIn('worktree-remove', calls)

    def test_watchdog_requires_the_original_task_and_exact_github_head(self):
        for mode in ('watchdog-wrong-task', 'watchdog-wrong-head', 'watchdog-closed-wrong-task',
                     'watchdog-closed-wrong-head', 'watchdog-still-open',
                     'watchdog-github-unavailable', 'watchdog-invalid-late-evidence'):
            with self.subTest(mode=mode):
                result, trace, _, calls = self.run_entry(mode, watchdog=True)
                self.assertEqual(result.returncode, 12, result.stdout)
                self.assertFalse(any(entry['method'] == 'PATCH' for entry in trace))
                self.assertNotIn('worktree-remove', calls)
                self.assertNotIn('forbidden-curl', calls)

    def test_watchdog_fails_before_external_boundaries_on_escaped_dependency(self):
        result, trace, _, calls = self.run_entry('watchdog-escaped-ship-helper', watchdog=True)
        self.assertEqual(result.returncode, 12, result.stdout)
        self.assertEqual(trace, [])
        self.assertEqual(calls, '')

    def test_watchdog_never_uses_a_full_proof_for_an_earlier_head(self):
        result, trace, state, calls = self.run_entry('watchdog-stale-full', watchdog=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertNotIn('status', trace[1]['body'])
        self.assertEqual(state['status'], 'in_progress')
        self.assertEqual(state['result']['ship_terminal']['pending_criteria'], ['原回归通过'])
        self.assertNotIn('worktree-remove', calls)

    def test_watchdog_never_cleans_before_exact_terminal_readback(self):
        result, trace, _, calls = self.run_entry('watchdog-readback-mismatch', watchdog=True)
        self.assertEqual(result.returncode, 12, result.stdout)
        self.assertEqual([entry['method'] for entry in trace], ['GET', 'PATCH', 'GET'])
        self.assertNotIn('worktree-remove', calls)

    def test_watchdog_records_full_completion_or_closed_failure(self):
        for mode, status, verdict in (('watchdog-complete', 'completed', 'PASS'),
                                      ('watchdog-closed', 'failed', 'FAIL')):
            with self.subTest(mode=mode):
                result, trace, state, calls = self.run_entry(mode, watchdog=True)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual([entry['method'] for entry in trace], ['GET', 'PATCH', 'GET'])
                self.assertEqual(state['status'], status)
                self.assertEqual(state['result']['handoff']['verdict'], verdict)
                self.assertIn('worktree-remove', calls)
                self.assertNotIn('forbidden-curl', calls)

    def test_watchdog_promotes_actual_late_artifact_then_records_completion(self):
        result, trace, state, calls = self.run_entry('watchdog-late-evidence', watchdog=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual([entry['method'] for entry in trace], ['GET', 'PATCH', 'GET', 'PATCH', 'GET'])
        proof_patch = trace[1]['body']
        self.assertEqual(set(proof_patch), {'result'})
        self.assertEqual(set(proof_patch['result']), {'ship_candidate', 'coding_pathway_verification'})
        self.assertEqual(state['result']['ship_candidate']['facts'], ['已修复当前CLI回归'])
        self.assertEqual(len(state['result']['ship_candidate']['evidence']), 2)
        self.assertEqual(state['result']['coding_pathway_stage_verification']['pending_criteria'], [POST_MERGE])
        self.assertEqual([row['criterion'] for row in state['result']['coding_pathway_verification']['evidence']],
                         ['原回归通过', POST_MERGE])
        self.assertEqual(trace[3]['body']['status'], 'completed')
        self.assertIn('worktree-remove', calls)

    def test_watchdog_records_terminal_only_when_webhook_already_completed(self):
        result, trace, state, calls = self.run_entry('watchdog-webhook-completed', watchdog=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual([entry['method'] for entry in trace], ['GET', 'PATCH', 'GET'])
        self.assertEqual(set(trace[1]['body']), {'result'})
        self.assertEqual(set(trace[1]['body']['result']), {'ship_terminal'})
        self.assertEqual(state['result']['handoff']['title'], 'webhook 保留的交接内容')
        self.assertEqual(state['status'], 'completed')
        self.assertIn('worktree-remove', calls)

    def test_watchdog_finishes_if_webhook_completes_after_recording_late_evidence(self):
        result, trace, state, calls = self.run_entry('watchdog-webhook-after-proof', watchdog=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual([entry['method'] for entry in trace], ['GET', 'PATCH', 'GET', 'PATCH', 'GET'])
        self.assertEqual(set(trace[3]['body']), {'result'})
        self.assertEqual(state['result']['ship_terminal']['pending_criteria'], [])
        self.assertEqual(state['result']['handoff']['verdict'], 'PASS')
        self.assertEqual(state['status'], 'completed')
        self.assertIn('worktree-remove', calls)

    def test_watchdog_confirms_frozen_executor_after_terminal_claim_release(self):
        for layout in ('legacy', 'historical'):
            for mode, status, methods in (
                    ('watchdog-complete', 'completed', ['GET', 'PATCH', 'GET']),
                    ('watchdog-webhook-completed', 'completed', ['GET', 'PATCH', 'GET']),
                    ('watchdog-webhook-after-proof', 'completed', ['GET', 'PATCH', 'GET', 'PATCH', 'GET']),
                    ('watchdog-closed', 'failed', ['GET', 'PATCH', 'GET'])):
                with self.subTest(layout=layout, mode=mode):
                    result, trace, task, calls = self.run_entry(mode, watchdog=True, executor_layout=layout)
                    self.assertEqual([request['method'] for request in trace], methods, result.stderr)
                    self.assertIsNone(task['claimed_by'])
                    self.assertEqual(task['status'], status)
                    for event in trace:
                        if event['method'] == 'PATCH':
                            self.assertNotIn('claimed_by', event['body'])
                            self.assertNotIn('coding_pathway_selection', event['body']['result'])
                    self.assertEqual(task['result']['ship_terminal']['actor'], ACTOR)
                    self.assertEqual(task['result']['coding_pathway_selection']['executor']['actor'], ACTOR)
                    self.assertEqual(result.returncode, 0, result.stderr)
                    self.assertIn('worktree-remove', calls)

    def test_watchdog_rejects_unowned_or_unverified_executor_candidate(self):
        for mode, bad_identity in (
                ('watchdog-complete', 'missing-claim'),
                ('watchdog-webhook-completed', 'wrong-claim'),
                ('watchdog-webhook-completed', 'candidate-actor'),
                ('watchdog-webhook-completed', 'frozen-actor'),
                ('watchdog-webhook-completed', 'frozen-dod'),
                ('watchdog-webhook-completed', 'candidate-pr'),
                ('watchdog-webhook-completed', 'candidate-head'),
                ('watchdog-webhook-completed', 'terminal-status'),
                ('watchdog-webhook-completed', 'missing-full-proof')):
            with self.subTest(mode=mode, bad_identity=bad_identity):
                result, trace, _, calls = self.run_entry(mode, watchdog=True, executor_layout='historical',
                                                         bad_identity=bad_identity)
                self.assertEqual(result.returncode, 12, result.stdout)
                self.assertEqual([request['method'] for request in trace], ['GET'])
                self.assertNotIn('worktree-remove', calls)

    def test_watchdog_never_replaces_conflicting_receipts_on_a_completed_task(self):
        for mode in ('watchdog-conflicting-handoff', 'watchdog-conflicting-terminal'):
            with self.subTest(mode=mode):
                result, trace, _, calls = self.run_entry(mode, watchdog=True)
                self.assertEqual(result.returncode, 12, result.stdout)
                self.assertEqual([entry['method'] for entry in trace], ['GET'])
                self.assertNotIn('worktree-remove', calls)

    def test_watchdog_no_selection_completes_only_an_explicit_legacy_non_coding_type(self):
        for kind in ('research', 'dev', 'codex_dev', 'initiative_execute', 'pipeline_rescue',
                     'research-coding-intent', 'missing', 'unregistered'):
            with self.subTest(kind=kind):
                result, trace, state, calls = self.run_entry('watchdog-no-selection-' + kind, watchdog=True)
                self.assertEqual(result.returncode, 0, result.stderr)
                if kind == 'research':
                    self.assertEqual(state['status'], 'completed')
                    self.assertEqual(state['result']['handoff']['verdict'], 'PASS')
                    self.assertIn('worktree-remove', calls)
                else:
                    self.assertEqual(state['status'], 'in_progress')
                    self.assertNotIn('status', trace[1]['body'])
                    self.assertNotIn('worktree-remove', calls)

    def test_unknown_or_terminal_pr_never_writes_candidate(self):
        for mode in ['gh-error','bad-pr-json','wrong-head','wrong-repo','closed','merged','unknown']:
            with self.subTest(mode=mode):
                r,trace,_,_ = self.run_entry(mode)
                self.assertNotEqual(r.returncode,0,r.stdout)
                self.assertFalse(any(x['method']=='PATCH'for x in trace))

    def test_task_identity_or_write_failure_does_not_report_success(self):
        for mode in ['wrong-task','terminal-task','patch-error','readback-mismatch','get-error','bad-task-json','marker-wrong-task','marker-duplicate']:
            with self.subTest(mode=mode):
                r,_,state,_ = self.run_entry(mode)
                self.assertIn('step_4_ship: pending', state['_owned_marker'])
                self.assertNotEqual(r.returncode,0,r.stdout)
                self.assertNotIn('CANDIDATE_RECORDED',r.stdout)

    def test_invalid_release_fails_before_any_external_boundary(self):
        for mode in ['wrong-version','missing-helper','escaped-helper']:
            with self.subTest(mode=mode):
                r,trace,_,calls = self.run_entry(mode)
                self.assertNotEqual(r.returncode,0,r.stdout)
                self.assertEqual(trace,[])
                self.assertEqual(calls,'')

    def test_non_evidence_cannot_become_candidate_done(self):
        for mode in ['junk-evidence','missing-location','bad-sha256','wrong-sha256','empty-command','empty-result','missing-artifact']:
            with self.subTest(mode=mode):
                r,trace,state,calls = self.run_entry(mode)
                self.assertNotEqual(r.returncode,0,r.stdout)
                self.assertEqual(trace,[])
                self.assertEqual(calls,'')
                self.assertIn('step_4_ship: pending',state['_owned_marker'])

    def test_https_reference_is_recorded_without_remote_fetch(self):
        r,trace,state,_ = self.run_entry('https-evidence')
        self.assertEqual(r.returncode,0,r.stderr)
        self.assertEqual(state['result']['ship_candidate']['evidence'][0]['path'],'https://example.invalid/owned-result.json')
        self.assertEqual(len(trace),3)

    def test_legacy_cleanup_no_longer_calls_retired_snapshot(self):
        # 旧公开CLI当前无注册caller；只执行源码2.6段并隔离其旧边界，不运行整个清理器。
        text = (ROOT/'dev/scripts/cleanup.sh').read_text()
        block = text.split('# 2.6 ', 1)[1].split('# 3. ', 1)[0]
        block = '\n'.join(block.splitlines()[1:])
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root/'scripts').mkdir()
            script = root/'scripts/write-current-state.sh'
            script.write_text('#!/bin/sh\necho old-generator-called > "'+str(root/'called')+'"\n')
            env = {**os.environ,'REPO_ROOT':tmp,'WARNINGS':'0','GREEN':'','YELLOW':'','NC':''}
            result = subprocess.run(['bash','-euo','pipefail','-c',block],env=env,capture_output=True,text=True)
            self.assertEqual(result.returncode,0,result.stderr)
            self.assertFalse((root/'called').exists(), '旧cleanup仍执行退休快照生成器')

    def test_legacy_callback_cannot_mark_unmerged_task_completed(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp);binary=p/'curl';binary.write_text('#!/bin/sh\necho called >> "$HOME/calls"\nexit 0\n');binary.chmod(0o755)
            r=subprocess.run(['bash',str(ROOT/'dev/scripts/callback-brain-task.sh'),'--task-id',TASK,'--pr','7','--branch','cp-owned'],env={**os.environ,'PATH':str(p)+os.pathsep+os.environ['PATH'],'HOME':tmp},cwd=tmp,capture_output=True,text=True)
            self.assertNotEqual(r.returncode,0)
            self.assertFalse((p/'calls').exists())

if __name__ == '__main__': unittest.main()
