"""Run the shipped watchdog block on disposable Git worktrees."""
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
import uuid


class OwnerReturn(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.home = home = Path(temp.name).resolve()
        source = Path(__file__).resolve().parents[2] / 'engine-pr-watchdog/SKILL.md'
        skill = home / 'engine-pr-watchdog/SKILL.md'
        helper = skill.parent / 'scripts/record-terminal.py'
        helper.parent.mkdir(parents=True)
        helper.write_text("import os\nprint(os.environ['OUTCOME'])\n")
        skill.write_bytes(source.read_bytes())
        self.script = skill.read_text().split('## Step 5:', 1)[1].split('```bash\n', 1)[1].split('```', 1)[0]
        self.repo = repo = home / 'repo'
        self.tree = tree = home / 'worktrees/cecelia/cp-check'
        repo.mkdir()
        self.git('init', '-q', '-b', 'cp-base')
        self.git('remote', 'add', 'origin', 'https://github.com/perfectuser21/cecelia.git')
        self.entry = Path('scripts/dev/worktree/worktree-manage.sh')
        (repo / self.entry).parent.mkdir(parents=True)
        (repo / self.entry).write_text(
            'set -eu\n[ "$1" = return-owner ] && [ "$PWD" = "$HOME" ] || exit 90\n'
            'echo "$1" > "$HOME/called"\n[ "$RESULT" != error ] || exit 42\n'
            'echo "{\\"status\\":\\"$RESULT\\"}"\n')
        (repo / '.gitignore').write_text('.dev-mode.*\nnode_modules/\n')
        self.git('add', '.')
        self.git('-c', 'user.email=test@example.org', '-c', 'user.name=test', 'commit', '-qm', 'fixture')
        self.git('worktree', 'add', '-qb', tree.name, str(tree))
        marker = tree / '.dev-mode.cp-check'
        task = str(uuid.uuid4())
        marker.write_text(f'dev\ntask_id: {task}\n')
        protected = tree / 'node_modules/preserve'
        protected.parent.mkdir()
        protected.write_text('original')
        (home / 'outside').symlink_to(protected)
        self.env = dict(HOME=str(home), PATH=os.environ['PATH'], CECELIA_TASK_ID=task,
                        CECELIA_REPO='cecelia', CECELIA_BASE_SHA='a'*40, CODEX_THREAD_ID=str(uuid.uuid4()),
                        CECELIA_ROUTING_RECEIPT_ID=str(uuid.uuid4()), WATCHDOG_CLAIM_RECEIPT=str(home / 'claim'),
                        OUTCOME='MERGED_COMPLETED', RESULT='protected', PR_NUMBER='42',
                        EXPECTED_HEAD=self.git('rev-parse', 'HEAD'), DEV_MODE_FILE=str(marker),
                        REPO='perfectuser21/cecelia', LOADED_SKILL_MD=str(skill), WORKTREE_PATH=str(tree))

    def git(self, *args):
        return subprocess.check_output(['git', *args], cwd=self.repo, text=True).strip()

    def execute(self, **changes):
        result = subprocess.run(['bash', '-euo', 'pipefail', '-s'], cwd=self.tree,
                                env={**self.env, **changes}, input=self.script,
                                capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        return result.stdout

    def kept(self, called):
        self.assertTrue(self.tree.is_dir(), 'Cecelia 工作树被直接删除')
        self.assertEqual((self.home / 'outside').read_text(), 'original')
        self.assertEqual((self.home / 'called').exists(), called)

    def test_protected(self):
        output = self.execute(REPO='perfectuser21/Cecelia')
        self.kept(True)
        self.assertIn('protected', output)

    def test_archived(self):
        (self.home / 'outside').unlink()
        output = self.execute(RESULT='archived')
        self.assertTrue(self.tree.is_dir())
        self.assertIn('archived', output)
        self.assertNotIn('worktree 已清理', output)

    def test_error(self):
        output = self.execute(RESULT='error')
        self.kept(True)
        self.assertIn('保留', output)

    def test_no_authority(self):
        for change in [dict(OUTCOME='CLOSED_FAILED'), dict(OUTCOME='MERGED_PENDING'),
                       dict(EXPECTED_HEAD='b'*40), dict(CECELIA_TASK_ID=''), dict(CODEX_THREAD_ID='')]:
            with self.subTest(change=change):
                self.execute(**change)
                self.kept(False)

    def test_missing_or_replaced(self):
        path = self.tree / self.entry
        path.unlink()
        self.execute()
        self.kept(False)
        path.symlink_to(self.repo / self.entry)
        self.execute()
        self.kept(False)
        path.unlink()
        path.write_text((self.repo / self.entry).read_text() + '\n')
        self.execute()
        self.kept(False)

    def test_other_repository(self):
        (self.home / 'outside').unlink()
        self.execute(REPO='perfectuser21/zenithjoy-skills')
        self.assertFalse(self.tree.exists())
        self.assertFalse((self.home / 'called').exists())
