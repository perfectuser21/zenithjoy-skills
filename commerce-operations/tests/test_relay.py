import contextlib
from datetime import datetime, timezone
import hashlib
import io
import json
from pathlib import Path
import shlex
import shutil
import subprocess
import tempfile
import unittest
from unittest.mock import patch
import uuid
import runpy
import sys

ENTRY = Path(__file__).resolve().parents[1] / 'scripts/relay.py'


class Relay(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.config = self.root / 'config.json'
        self.state = self.root / 'state'
        self.batch = self.state / 'slot1'
        self.data = dict(project_id=str(uuid.uuid4()), parent_task_id=str(uuid.uuid4()),
                         host='fixture', state=str(self.state), snapshot=str(self.root/'200'),
                         sandbox=str(self.root/'trial'), scope=['scan', 'sandbox'])
        self.config.write_text(json.dumps(self.data))
        self.tasks = {}
        self.models = []
        self.start = ['start', '--batch', 'slot1', '--config', str(self.config)]
        self.drop = False

    def request(self, method, path, body=None, headers=None):
        if method == 'GET':
            self.reply = self.tasks[path.split('/')[-1]]
            return
        self.assertEqual((method, path), ('POST', '/api/brain/tasks'))
        task = json.loads(body)
        self.assertEqual(task['task_type'], 'script_run')
        self.assertEqual(task['project_id'], self.data['project_id'])
        self.assertEqual(task['payload']['host'], 'fixture')
        self.assertEqual(task['payload']['cwd'], str(ENTRY.parent))
        self.assertNotIn('UNTRUSTED', task['payload']['cmd'])
        key = str(uuid.uuid4())
        self.reply = self.tasks[key] = dict(task, id=key)
        if self.drop:
            raise TimeoutError()

    def model(self, args, **kwargs):
        if args[0] != 'codex':
            return self.real(args, **kwargs)
        for flag in ['--no-subagents', 'read-only', 'gpt-6.2-sol', '--output-schema']:
            self.assertIn(flag, args)
        self.models.append(kwargs['input'])
        Path(args[args.index('-o')+1]).write_text(json.dumps(self.answer))
        return subprocess.CompletedProcess(args, 0)

    def invoke(self, args, answer=None):
        self.answer = answer if answer is not None else dict(suggestion='核实', reason='UNTRUSTED')
        self.real = subprocess.run
        with patch('http.client.HTTPConnection') as conn, patch('subprocess.run', self.model), \
                patch.object(sys, 'argv', [str(ENTRY), *args]), patch.object(sys, 'stdin', io.StringIO('UNTRUSTED')), \
                contextlib.redirect_stdout(io.StringIO()):
            client = conn.return_value
            client.request.side_effect = self.request
            response = client.getresponse.return_value
            response.status = 200
            response.read.side_effect = lambda: json.dumps(self.reply).encode()
            runpy.run_path(str(ENTRY), run_name='__main__')

    def worker(self):
        return shlex.split(self.reply['payload']['cmd'])[4:]

    def test_handoff(self):
        self.invoke(self.start)
        scan = self.worker()
        self.invoke(self.start)
        self.invoke(scan)
        review = self.worker()
        self.invoke(review)
        self.invoke(scan)
        first, second = self.tasks.values()
        self.assertEqual(first['parent_task_id'], self.data['parent_task_id'])
        self.assertEqual(second['parent_task_id'], first['id'])
        self.assertNotEqual(first['source_id'], second['source_id'])
        self.assertEqual(len(self.models), 3)
        self.assertIn('待核', (self.batch/'inbox.json').read_text())

    def test_registration(self):
        root = Path(self.data['snapshot'])
        root.mkdir()
        data = dict(at=datetime.now(timezone.utc).isoformat(), ok=True, coverage='registration_only',
                    accounts=1, plans=2, changed=[], missing=['UNTRUSTED'], pending=[])
        (root/'latest.json').write_text(json.dumps(data))
        self.invoke(self.start)
        self.assertIn('registration_only', self.models[-1])
        data['at'] = '2001-01-01T00:00:00+00:00'
        (root/'latest.json').write_text(json.dumps(data))
        self.invoke(self.worker())
        self.assertIn('过期待核', self.models[-1])
        self.invoke(self.worker())
        inbox = json.loads((self.batch/'inbox.json').read_text())
        self.assertEqual(inbox['facts'], inbox['previous']['facts'])
        self.assertNotIn('plans', inbox['facts'])
        self.invoke([a if a != 'slot1' else 'slot2' for a in self.start])
        self.assertNotIn('registration_only', self.models[-1])
        self.assertEqual(len(self.tasks), 3)
        self.config.write_text(json.dumps(dict(self.data, host='other')))
        with self.assertRaises(SystemExit):
            self.invoke(self.worker())
        self.assertEqual(len(self.tasks), 3)

    def test_partial_before_review(self):
        root = Path(self.data['snapshot'])
        root.mkdir()
        data = dict(at=datetime.now(timezone.utc).isoformat(), ok=True, coverage='registration_only',
                    accounts=2, plans=4, changed=[], missing=[], pending=[])
        (root/'latest.json').write_text(json.dumps(data))
        self.invoke(self.start)
        self.invoke(self.worker())
        (root/'partial.json').write_text('{}')
        self.invoke(self.worker())
        inbox = json.loads((self.batch/'inbox.json').read_text())
        self.assertEqual(inbox['facts']['coverage'], 'unknown')
        self.assertNotIn('accounts', inbox['facts'])

    def test_scope(self):
        self.config.write_text(json.dumps(dict(self.data, scope=['scan'])))
        with self.assertRaises(SystemExit):
            self.invoke(self.start + ['--sandbox'])
        self.assertFalse(self.models)
        self.assertFalse(self.tasks)

    def test_unknown(self):
        self.drop = True
        for _ in range(2):
            with self.assertRaises(SystemExit):
                self.invoke(self.start)
        self.assertEqual(len(self.tasks), 1)
        self.invoke(self.start + ['--reconcile', self.reply['id']])
        self.assertEqual(len(self.tasks), 1)

    def test_fail_closed(self):
        with self.assertRaises(SystemExit):
            self.invoke(self.start, {})
        with self.assertRaises(SystemExit):
            self.invoke(self.start + ['--sandbox'])
        with self.assertRaises(SystemExit):
            self.invoke(['start', '--batch', '../bad', '--config', str(self.config)])
        self.assertFalse(self.tasks)

    @unittest.skipUnless(shutil.which('ffmpeg') and shutil.which('ffprobe'), '需要 FFmpeg')
    def test_render(self):
        raw = self.root/'trial/raw'
        raw.mkdir(parents=True)
        groups = []
        for i in range(6):
            subprocess.run(['ffmpeg', '-v', 'error', '-f', 'lavfi', '-i',
                            f'color=c=0x{i+1}04050:s=96x96:d=2', '-f', 'lavfi', '-i',
                            'sine=frequency=1000:duration=2:sample_rate=48000',
                            '-af', 'volume=5dB', '-c:v', 'libx264', str(raw/f'{i}.mp4')], check=True)
            if i % 2:
                groups.append(dict(position=1, pair=[dict(clips=[str(i-1)]), dict(clips=[str(i)])]))
        (raw.parent/'groups.json').write_text(json.dumps(groups))
        self.invoke(self.start + ['--sandbox'])
        self.invoke(self.worker())
        review = self.worker()
        out = self.batch/'archive'
        manifest = json.loads((out/'manifest.json').read_text())
        self.assertEqual(len(manifest), 6)
        for item in manifest:
            self.assertEqual(hashlib.sha256((out/item['file']).read_bytes()).hexdigest(), item['sha256'])
        clip = out/'003.mp4'
        original = clip.read_bytes()
        clip.write_bytes(b'changed')
        with self.assertRaises(SystemExit):
            self.invoke(review)
        self.assertFalse((self.batch/'inbox.json').exists())
        clip.write_bytes(original)
        self.invoke(review)
        self.assertTrue((self.batch/'inbox.json').exists())
        self.assertEqual(len(self.tasks), 2)
