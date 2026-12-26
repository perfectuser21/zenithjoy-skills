from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[3]
PACKAGES = ('workflow-authoring', 'activity-authoring', 'workflow-improvement', 'workflow-verification')


class ManagementInstall(unittest.TestCase):
    def test_development_entry(self):
        for package in PACKAGES:
            guide = (ROOT / package / 'SKILL.md').read_text()
            self.assertIn('$zj-skill-creator', guide)
        self.assertIn('通用核验', (ROOT / 'workflow-authoring/eval.md').read_text())

    def test_one_acceptance_path(self):
        target = ROOT / 'workflow-verification/SKILL.md'
        rules = target.read_text().split('## 回执复用\n')[1].split('\n## ')[0]
        for package in (*PACKAGES[:3], 'skill-creator', 'skill-evaluator'):
            with self.subTest(package=package):
                guide = (ROOT / package / 'SKILL.md').read_text()
                self.assertIn('(../workflow-verification/SKILL.md#回执复用)', guide)
        for field in ('原单', '批次', '对象', '阶段', '授权范围', '独立', '评分', '未见', 'FAIL', 'UNKNOWN'):
            self.assertIn(field, rules)

    def test_evaluation_scope(self):
        creator = (ROOT / 'skill-creator/SKILL.md').read_text()
        self.assertNotIn('管理技能按[四项本地评测]', creator)
        evaluator = (ROOT / 'skill-evaluator/SKILL.md').read_text().split('## 流程研发验收')[1].split('## 外部来件')[0]
        rules = (ROOT / 'workflow-verification/SKILL.md').read_text().split('## 回执复用')[1].split('## 取证')[0]
        for field in ('只改文案', '正式登记', '投产评估', '未降本', '实际输入摘要', '实际实现版本'):
            self.assertIn(field, rules)
        self.assertNotIn('仅成本优化或投产评估', evaluator)
        self.assertIn('scriptable', evaluator)
        self.assertIn('不适用', evaluator)
        activity = (ROOT / 'activity-authoring/SKILL.md').read_text()
        self.assertNotIn('均重新执行第 1 至 3 步，再验整链', activity)

    def test_cross_package_entries(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for package in PACKAGES:
                shutil.copytree(ROOT / package, root / package)

            def exercise(missing, *args, cwd=root):
                dependency = root / missing
                for installed in (True, False, True):
                    if not installed:
                        dependency.rename(root / 'absent')
                    result = subprocess.run(['node', *args], cwd=cwd, capture_output=True, text=True)
                    if installed:
                        self.assertEqual(result.returncode, 0, result.stderr + result.stdout)
                    else:
                        self.assertNotEqual(result.returncode, 0, args)
                        (root / 'absent').rename(dependency)

            exercise('activity-authoring', '--test', root / 'workflow-authoring/tests/self-update.test.mjs', cwd=ROOT)
            exercise('workflow-verification', '--input-type=module', '-e',
                     "import {example} from './workflow-authoring/tests/example.mjs'; example()")
            exercise('workflow-verification', 'workflow-improvement/scripts/local.mjs', 'blind',
                     'workflow-improvement/examples/request.json', 'workflow-improvement/examples/originals.json')
            exercise('activity-authoring', 'workflow-verification/scripts/local.mjs', 'definition',
                     '12345678-1234-1234-1234-123456789abc', 'a'*40, '设计者', '目录/1')
