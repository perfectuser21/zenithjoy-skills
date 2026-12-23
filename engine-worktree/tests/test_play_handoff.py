import subprocess
import unittest
from pathlib import Path


SKILL = Path(__file__).resolve().parents[1] / 'SKILL.md'


class PlayHandoffTest(unittest.TestCase):
    def test_worktree_hands_control_back_to_the_selected_play(self):
        body = SKILL.read_text(encoding='utf-8')
        handoff = body.split('## 完成标志', 1)[1]

        self.assertNotIn('Skill({"skill":"superpowers:brainstorming"})', handoff)
        self.assertIn('result.coding_pathway_selection', handoff)
        self.assertIn('dev/pstack.lock.json', handoff)
        self.assertIn('同一条 Brain Task', handoff)
        self.assertIn('下一项尚未验收的步骤', handoff)
        self.assertIn('claim', handoff)
        self.assertNotIn('DevGate', body)
        self.assertNotIn('必须补锚', body)
        self.assertNotIn('GP_ANCHOR=', body.split('```bash', 1)[1].split('```', 1)[0])
        self.assertIn('执行权', body)
        self.assertIn('分支保护', body)
        self.assertIn('真实授权', handoff)

    def test_worktree_checks_are_preserved(self):
        body = SKILL.read_text(encoding='utf-8')

        for required in (
            '目标仓要求',
            'GP_ANCHOR',
            'cp-*',
            'scripts/dev/worktree/worktree-manage.sh init-or-check',
            'worktrees',
            'owner_session',
        ):
            with self.subTest(required=required):
                self.assertIn(required, body)

    def test_worktree_creation_and_branch_guard(self):
        test = SKILL.parents[1] / 'dev/scripts/__tests__/worktree-manage-gp-anchor.test.sh'
        subprocess.run(['bash', test], check=True)


if __name__ == '__main__':
    unittest.main()
