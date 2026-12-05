import unittest
from pathlib import Path


SKILL = Path(__file__).resolve().parents[1] / 'SKILL.md'


class PlayHandoffTest(unittest.TestCase):
    def test_worktree_hands_control_back_to_the_selected_play(self):
        body = SKILL.read_text(encoding='utf-8')
        handoff = body.split('## 完成标志', 1)[1]

        self.assertNotIn('Skill({"skill":"superpowers:brainstorming"})', handoff)
        self.assertIn('result.coding_pathway_selection', handoff)
        self.assertIn('2f87c854fe3e2fcda44ca86b46ede35aad3c46b7', handoff)
        self.assertIn('同一条 Brain Task', handoff)
        self.assertIn('下一项尚未验收的步骤', handoff)
        self.assertIn('claim', handoff)
        self.assertIn('DevGate', handoff)
        self.assertIn('真实授权', handoff)

    def test_worktree_checks_are_preserved(self):
        body = SKILL.read_text(encoding='utf-8')

        for required in (
            'GP_ANCHOR=',
            'scripts/dev/worktree/worktree-manage.sh init-or-check',
            'worktrees',
            'owner_session',
        ):
            with self.subTest(required=required):
                self.assertIn(required, body)


if __name__ == '__main__':
    unittest.main()
