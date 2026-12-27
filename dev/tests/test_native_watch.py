import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]


class NativeWatchTest(unittest.TestCase):
    def test_only_upstream_drives_delivery(self):
        for name in ('dev', 'engine-ship', 'engine-pr-watchdog'):
            body = (ROOT / name / 'SKILL.md').read_text().split('---', 2)[2]
            for old in ('MERGE_READY', 'ci-poll.sh', 'WATCHDOG_PHASE', 'gh pr checks',
                        'DevGate', 'scripts/facts-check.mjs', 'scripts/check-version-sync.sh',
                        'scripts/devgate/check-dod-mapping.cjs'):
                self.assertNotIn(old, body, name)
        for old in ('hooks/watch-pr.sh', 'scripts/ci-poll.sh'):
            self.assertFalse((ROOT / old).exists())
        for retired in ('post-pr-create.sh', 'stop-dev.sh', 'stop-architect.sh', 'verify-step.sh'):
            self.assertFalse((ROOT / 'hooks' / retired).exists())
            for name in ('stop.sh', 'branch-protect.sh', 'bash-guard.sh'):
                self.assertNotIn(retired, (ROOT / 'hooks' / name).read_text())

    def test_branch_guard_only_requires_an_isolated_task_branch(self):
        guard = ROOT / 'hooks/branch-protect.sh'
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            repo, worktree = root / 'repo', root / 'checkout'
            subprocess.run(['git', 'init', '-q', '-b', 'main', repo], check=True)
            git = ['git', '-C', repo, '-c', 'core.hooksPath=/dev/null',
                   '-c', 'user.name=Test', '-c', 'user.email=test@example.invalid']
            subprocess.run([*git, 'commit', '--allow-empty', '--no-gpg-sign', '-qm', 'fixture'], check=True)
            subprocess.run([*git, 'worktree', 'add', '-qb', 'cp-12271736-native', worktree], check=True)
            for directory, expected in ((repo, 2), (worktree, 0)):
                payload = {'tool_name': 'Edit', 'tool_input': {'file_path': str(directory / 'test.py')}}
                result = subprocess.run(['bash', guard], cwd=directory, input=json.dumps(payload),
                                        text=True, capture_output=True)
                self.assertEqual(result.returncode, expected, result.stderr)

    def test_clean_launch_forwards_native_output_and_rejects_corruption(self):
        with tempfile.TemporaryDirectory() as tmp:
            home = Path(tmp)
            dev = home / 'fixed release/dev'
            shutil.copytree(ROOT / 'dev', dev)
            manifest = json.loads((dev / 'pstack.lock.json').read_text())
            files = manifest['watch_pr']
            for path in ('bootstrap.ts', 'bun.lock', 'package.json', 'watch-pr/watch-pr',
                         'watch-pr/cli.ts', 'watch-pr/github.ts', 'watch-pr/types.ts',
                         'watch-pr/policy.ts', 'watch-pr/render.ts'):
                self.assertIn(path, files)
            for name in files:
                files[name] = hashlib.sha256(name.encode()).hexdigest()
            (dev / 'pstack.lock.json').write_text(json.dumps(manifest))
            curl = home / 'curl'
            curl.write_text('#!/bin/bash\nurl="${@: -1}"\nprintf %s "${url#*/scripts/}"\n')
            curl.chmod(0o700)
            bun = home / 'bun'
            bun.write_text("""#!/bin/bash
set -eu
test -x "$1"
cd "$(dirname "$1")/.."
for file in bootstrap.ts package.json bun.lock watch-pr/{cli,github,policy,render,types}.ts; do
  test "$(cat "$file")" = "$file"
done
shift
echo "$@"
exit "$CODE"
""")
            bun.chmod(0o700)
            for flag, code in [('--status-only', 0), ('--timeout 30', 7), ('--queued-stack --stack-prs 7', 0)]:
                args = ['--owner', 'owned', '--repo', 'fixture', '--pr', '7', *flag.split()]
                command = [str(dev / 'scripts/watch-pr'), *args]
                env = dict(os.environ, HOME=tmp, CODE=str(code), PATH=tmp + os.pathsep + os.environ['PATH'])
                result = subprocess.run(command, env=env, capture_output=True, text=True)
                self.assertEqual(result.returncode, code, result.stderr)
                self.assertEqual(result.stdout.strip(), ' '.join(args))
            files['watch-pr/github.ts'] = '0' * 64
            (dev / 'pstack.lock.json').write_text(json.dumps(manifest))
            result = subprocess.run(command, env=env, capture_output=True)
            self.assertNotEqual(result.returncode, 0)
            self.assertFalse(result.stdout)


if __name__ == '__main__':
    unittest.main()
