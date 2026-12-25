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
