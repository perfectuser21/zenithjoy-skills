"""执行真实 Skill Step1/3a；仅隔离 gh 与副作用边界，不复制判断逻辑。"""
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]


class WatchdogDiscoveryTest(unittest.TestCase):
    def run_block(self, step, response='[]', exit_code=0, repo='owned/fixture', pr='1', diagnostic_head='a'*40):
        text = (ROOT / 'engine-pr-watchdog/SKILL.md').read_text()
        section = text.split('## Step 1:')[1].split('## Step 2:')[0] if step == 1 else text.split('### 3a.')[1].split('### 3b.')[0]
        block = section.split('```bash\n')[1].split('```')[0]
        with tempfile.TemporaryDirectory(prefix='watchdog-discovery-') as tmp:
            base = Path(tmp)
            gh = base / 'gh'
            gh.write_text('''#!/usr/bin/env python3
import json, os, pathlib, sys
p=pathlib.Path(os.environ['FIXTURE_DIR']); args=sys.argv[1:]
with (p/'calls').open('a') as f: f.write(json.dumps(args)+'\\n')
if args[:2]==['pr','view']:
    print(json.dumps({'number': 1, 'url': 'https://github.com/owned/fixture/pull/1',
                      'headRefOid': os.environ['DIAGNOSTIC_HEAD']}))
    sys.exit(0)
if args[:2]==['pr','checks']:
    fields=args[args.index('--json')+1].split(',')
    if any(x not in ['bucket','link','name','state'] for x in fields):
        print('Unknown JSON field',file=sys.stderr); sys.exit(1)
    print(os.environ['RESPONSE']); sys.exit(int(os.environ['API_EXIT']))
if args[:2]==['run','view']:
    if args[2:3]!=['42']: sys.exit(1)
    print('owned failure log'); sys.exit(0)
sys.exit(99)
''')
            gh.chmod(0o755)
            for name in ('git', 'curl'):
                p = base / name
                p.write_text('#!/bin/sh\necho forbidden >> "$FIXTURE_DIR/forbidden"\nexit 99\n')
                p.chmod(0o755)
            env = {**os.environ, 'PATH': str(base)+':'+os.environ['PATH'],
                   'FIXTURE_DIR': str(base), 'RESPONSE': response, 'API_EXIT': str(exit_code),
                   'PR_NUMBER': pr, 'REPO': repo, 'EXPECTED_HEAD': 'a'*40, 'DIAGNOSTIC_HEAD': diagnostic_head}
            result = subprocess.run(['bash', '-c', block], env=env, cwd=base,
                                    capture_output=True, text=True, timeout=5)
            calls = [json.loads(x) for x in (base/'calls').read_text().splitlines()] if (base/'calls').exists() else []
            self.assertFalse((base/'forbidden').exists())
            self.assertFalse(any(c[:2] in (['pr','merge'], ['api','PATCH']) for c in calls))
            return result, calls

    def test_missing_or_invalid_target_fails_before_gh(self):
        for repo, pr in [('', '1'), ('owned/fixture', ''), ('bad repo', '1'), ('owned/fixture', '--all')]:
            with self.subTest(repo=repo, pr=pr):
                result, calls = self.run_block(1, repo=repo, pr=pr)
                self.assertEqual(result.returncode, 12, result.stderr)
                self.assertEqual(calls, [])

    def test_explicit_pr_never_discovers_other_prs(self):
        result, calls = self.run_block(1)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(calls, [])

    def test_real_failure_diagnostic_uses_supported_fields_and_action_run(self):
        r, calls = self.run_block(3, '[{"bucket":"fail","link":"https://github.com/owned/fixture/actions/runs/42/job/99"}]', 1)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn('owned failure log', r.stdout)
        self.assertTrue(any(c[:3]==['run','view','42'] for c in calls))

    def test_failure_diagnostic_rejects_changed_head_before_logs(self):
        result, calls = self.run_block(3, diagnostic_head='b'*40)
        self.assertEqual(result.returncode, 12, result.stderr)
        self.assertEqual([c[:2] for c in calls], [['pr', 'view']])

    def test_failure_diagnostic_rejects_unknown_or_foreign_run(self):
        for response in ['', 'not json', '[]', '[{"bucket":"pass","link":"https://github.com/owned/fixture/actions/runs/42"}]',
                         '[{"bucket":"fail","link":"https://github.com/other/repo/actions/runs/42"}]']:
            r, calls = self.run_block(3, response)
            self.assertEqual(r.returncode, 12, r.stderr)
            self.assertFalse(any(c[:2]==['run','view'] for c in calls))


if __name__ == '__main__':
    unittest.main()
