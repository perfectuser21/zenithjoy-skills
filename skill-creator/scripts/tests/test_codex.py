import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]


class CodexEval(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name)
        cli = self.home / 'codex'
        cli.write_text("""#!/usr/bin/env python3
import json, os, pathlib, sys
if sys.argv[1:] == ['login','status']:
    print(os.environ.get('FIXTURE_LOGIN','Logged in using ChatGPT'))
    sys.exit()
assert sys.argv[1]=='exec' and '--ignore-user-config' in sys.argv and 'read-only' in sys.argv
assert 'OPENAI_API_KEY' not in os.environ
assert os.environ.get('CODEX_HOME','') == os.environ['EXPECTED_HOME']
prompt = sys.stdin.read()
if '--json' not in sys.argv:
    print('<new_description>改进后的描述</new_description>')
    sys.exit()
path = pathlib.Path('.agents/skills/zj-skill-creator/SKILL.md')
body = path.read_text()
def event(**item):
    print(json.dumps(dict(type='item.completed',item=item)))
event(type='agent_message', text='已读取 '+str(path)+body)
if '正例' in prompt:
    event(type='command_execution',command='cat '+str(path),aggregated_output=body,status='completed',exit_code=0)
if '断线' not in prompt:
    print(json.dumps({'type':'turn.completed'}))
""")
        cli.chmod(0o700)
        self.env = dict(os.environ, HOME=str(self.home), CODEX_HOME=str(self.home/'custom-profile'),
                        OPENAI_API_KEY='unused')
        self.env['PATH'] = str(self.home)+os.pathsep+str(Path(sys.executable).parent)+os.pathsep+os.defpath

    def evaluate(self, cases, *extra):
        self.env['EXPECTED_HOME'] = self.env.get('CODEX_HOME','')
        data = self.home / 'queries.json'
        data.write_text(json.dumps([dict(query=q,should_trigger=y) for q,y in cases]))
        return subprocess.run([sys.executable,'-m','scripts.run_loop','--holdout','0','--num-workers','1',
            '--runs-per-query','1','--model','fixture','--skill-path','.', '--report','none',
            '--eval-set',str(data),*extra], cwd=ROOT,env=self.env,capture_output=True,text=True)

    def test_read_and_self_report(self):
        r = self.evaluate([('正例',True),('自报',False)],'--max-iterations','1')
        self.assertEqual(r.returncode,0,r.stderr)
        self.assertEqual(json.loads(r.stdout)['best_score'],'2/2')

    def test_incomplete_is_not_negative(self):
        self.assertNotEqual(self.evaluate([('断线',False)]).returncode,0)

    def test_default_home_and_api_login(self):
        del self.env['CODEX_HOME']
        result = self.evaluate([('正例',True)],'--max-iterations','1')
        self.assertEqual(result.returncode,0,result.stderr)
        self.env['FIXTURE_LOGIN'] = 'Logged in using an API key'
        self.assertNotEqual(self.evaluate([('正例',True)]).returncode,0)

    def test_iteration(self):
        r = self.evaluate([('自报',True)],'--max-iterations','2')
        self.assertEqual(r.returncode,0,r.stderr)
        self.assertEqual(json.loads(r.stdout)['history'][1]['description'],'改进后的描述')
