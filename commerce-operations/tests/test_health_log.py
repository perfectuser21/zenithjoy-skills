import json
from pathlib import Path
import sys
import tempfile
import unittest
from uuid import UUID
from datetime import datetime, timedelta, timezone

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'scripts'))
import health_log as log
import test_brain_check


class Health(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.folder = Path(temp.name).resolve()
        self.at = datetime(2026, 12, 29, 1, tzinfo=timezone(timedelta(hours=8)))

    def put(self, i, status='业务阻断', scope='SECRET', reason='same', name='check'):
        return log.record(self.folder, str(UUID(int=i)), name, status,
                          int(status == '业务阻断'), scope, [{'market':[reason]}, {}], self.at+timedelta(hours=i))

    def test_transitions(self):
        self.put(1)
        self.put(2)
        self.put(2)
        self.put(3, reason='new')
        self.put(4, '已核')
        self.put(5)
        self.put(6, scope='other')
        self.put(8)
        self.put(9, '待核', name='review')
        text = (self.folder/'2026-12-29.md').read_text()
        for fragment in ('8 单','执行失败 6','已核 1','待核 1','首次或变化 5','重复 1','恢复 1','市场'):
            self.assertIn(fragment, text)
        self.assertNotIn('SECRET', ''.join(f.read_text() for f in self.folder.iterdir()))
        self.assertEqual((self.folder/'2026-12-29.md').stat().st_mode & 0o777, 0o600)

    def test_retry_and_midnight(self):
        self.put(1, '待核', name='live')
        self.put(1, '已核', name='live')
        self.put(23)
        self.assertIn('已核 1', (self.folder/'2026-12-29.md').read_text())
        self.assertIn('1 单', (self.folder/'2026-12-30.md').read_text())

    def test_untrusted_storage(self):
        alias = self.folder/'outside'
        alias.symlink_to(self.folder, target_is_directory=True)
        self.folder = alias
        with self.assertRaises(ValueError):
            self.put(1)

    def test_real_command(self):
        t = test_brain_check.BrainCheck()
        t.setUp()
        self.addCleanup(t.doCleanups)
        folder = t.file.parent.parent/'health'
        folder.mkdir(mode=0o700, parents=True)
        row = t.invoke()
        self.assertEqual(row['exit'], 1)
        self.assertEqual(row['status'], '业务阻断')
        self.assertIn('执行失败 1', next(folder.glob('*.md')).read_text())
        self.assertEqual(json.loads(t.file.read_text()), t.manual)
        folder.chmod(0o755)
        again = t.invoke()
        self.assertEqual(again['health_log'], '汇总待核')
        self.assertEqual(again['exit'], 1)
