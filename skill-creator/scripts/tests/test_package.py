import contextlib
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
from zipfile import ZipFile

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
try:
    import yaml
except ModuleNotFoundError:
    from types import SimpleNamespace
    yaml = SimpleNamespace(safe_load=json.loads, YAMLError=ValueError)

with patch.dict(sys.modules, yaml=yaml):
    from scripts.package_skill import package_skill


class Packaging(unittest.TestCase):
    def check_body(self, body, valid):
        with tempfile.TemporaryDirectory() as tmp, contextlib.redirect_stdout(io.StringIO()) as log:
            skill = Path(tmp) / 'demo'
            skill.mkdir()
            if './scripts/run.py' in body:
                (skill / 'scripts').mkdir()
                (skill / 'scripts/run.py').write_text('print(1)')
            header = json.dumps(dict(name='demo', description='整理'))
            (skill / 'SKILL.md').write_text(f'---\n{header}\n---\n{body}')
            result = package_skill(skill, tmp)
            archive = Path(tmp) / 'demo.skill'
            self.assertEqual(bool(result), valid, log.getvalue())
            self.assertEqual(archive.exists(), valid)
            if valid:
                with ZipFile(archive) as package:
                    self.assertIn('demo/SKILL.md', package.namelist())
                    if './scripts/run.py' in body:
                        self.assertIn('demo/scripts/run.py', package.namelist())

    def test_unfinished(self):
        for body in ('   ', '# demo\n## Procedure\n1. Describe the verified steps.\n## Resources',
                     '[TODO: fill this]', '先读取输入。\n- TODO：补交付步骤',
                     '运行 [工具](scripts/missing.py)', '执行 `python3 ./scripts/missing.py`',
                     '运行以下命令\n```bash\npython scripts/missing.py\n```'):
            with self.subTest(body=body):
                self.check_body(body, False)

    def test_ready(self):
        for body in ('去掉首尾空格。', '执行 [工具](./scripts/run.py#start)',
                     '示例\n```\n[TODO: example]\n```', '查找 `[TODO: fill]` 标记。',
                     '见 [外部](https://example.org/scripts/run.sh) 或 `../other/scripts/run.sh`。'):
            with self.subTest(body=body):
                self.check_body(body, True)
