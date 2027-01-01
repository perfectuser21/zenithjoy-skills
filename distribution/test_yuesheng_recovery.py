from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
import hashlib
import json
import os
import shutil
import subprocess
import tempfile
import unittest
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import patch

import yuesheng_recovery as bridge


def encoded(value):
    return json.dumps(value).encode()


class RecoveryTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.state = self.root / 'state'
        self.state.mkdir()
        self.runs = self.root / 'runs'
        self.runs.mkdir()
        self.command = ['/opt/homebrew/bin/codex', 'exec', '-o', '回执.txt', '原调度规则']
        self.vid = '7721234567890123456'
        self.run = str(uuid.uuid4())
        self.task = str(uuid.uuid4())
        binding = dict(task_id=self.task, run_id=self.run, definition_sha256='a'*64, runtime_revision='b'*64)
        business = dict(source_mode='tenant_record', comment_limit=1, scope=dict(
            video_ids=[self.vid], qualification_input=dict(video_id=self.vid),
            collection_scope=dict(kind='task_sample', target=1)))
        self.manifest = dict(run=dict(**binding, input=dict(binding_key='yuesheng_cloud_5045', business=business),
                                      contract=dict(workflow='douyin_video_processing', activities=[dict(key='cleanup')]),
                                      deadline_ms=1))
        self.result = dict(**binding, workflow_id='commander-foundation:'+self.run, status='needs_review',receipts=[])
        (self.runs / self.run).mkdir()
        self.pin()
        (self.state/'settlements.json').write_bytes(encoded([dict(task_id=self.task, run_id=self.run, status='blocked')]))
        self.now = datetime.now(timezone(timedelta(hours=8)))
        self.sample = dict(source='hangzhou-v1', videos=[dict(video_id=self.vid,task='101',run='101',keyword='不可泄露')],
                           pending=[],acquisition_ready=True,company=dict(paused=False),verified=0)
        self.snapshot()
        for mock in [patch.object(bridge,'read_task',side_effect=TimeoutError),
                     patch.object(bridge,'AGENT_CATALOG',self.root/'catalog.json',create=True),
                     patch.object(bridge,'SCORING_CONTRACT',self.root/'contract.json',create=True),
                     patch.object(bridge,'NODE',shutil.which('node')),patch.object(bridge,'RUNS',self.runs),
                     patch.object(Path,'cwd',return_value=self.root)]:
            mock.start()
            self.addCleanup(mock.stop)

    def pin(self):
        entry = dict(run_id=self.run,action_ledger_sha256=None)
        for k, obj in [('manifest',self.manifest),('result',self.result)]:
            data=encoded(obj)
            (self.runs/self.run/(k+'.json')).write_bytes(data)
            entry[k+'_sha256']=hashlib.sha256(data).hexdigest()
        (self.state/'pinned.json').write_bytes(encoded([entry]))

    def snapshot(self, delay=0, stamp=None):
        stamp=stamp or (self.now-timedelta(minutes=delay)).isoformat()
        day=stamp[:10]
        self.sample.update(at=stamp,day=day)
        assignment=dict(tenant='yuesheng-trial',department='sales',day=day,sample_at=stamp,
                        assignment_id=f'悦升获客/{day}/{stamp}',decision='delegate',target=100,verified=0,gap=100)
        (self.root/'企业经理交接.json').write_bytes(encoded(assignment))
        (self.root/'经营读回.jsonl').write_text('{}\n'+json.dumps(self.sample,indent=2)+'\n')

    def test_discovery_once_requires_current_inventory_and_verified_runs(self):
        day = self.sample['day']
        videos = [str(int(self.vid)+i) for i in range(6)]
        self.sample['videos'] = [dict(video_id=vid) for vid in videos]
        self.sample['pending'] = [
            dict(id=str(uuid.uuid4()), task=str(uuid.uuid4()), harvest_batch=str(uuid.uuid4()), video_id=vid)
            for vid in videos[:2]]
        rows = [dict(video_id=vid, decision='no_repeat' if i < 2 else 'hold',
                     reason='pending_comment' if i < 2 else 'hold', checks=['deadline'])
                for i, vid in enumerate(videos)]
        scores = [dict(video_id=vid, decision='hold', checks=['deadline', check],
                       runs=dict(collection=status, scoring='blocked'))
                  for vid, check, status in zip(videos, ['model_binding', 'profile_evidence'], ['completed', 'blocked'])]
        result = dict(status='checked', retry_allowed=False, sample_at=self.sample['at'], rows=rows,
                      scoring=dict(status='checked', rows=scores), scoring_model='matched')
        permit = self.state/'discovery-once.json'
        used = self.state/f'discovery-{day}.used'

        def attempt():
            return bridge.discovery_once(self.state, self.sample, result)

        self.assertIs(attempt(), False)
        grant = dict(day=day, inventory_sha256=bridge.inventory_digest(self.sample))
        yesterday = (self.now-timedelta(days=1)).date().isoformat()
        permit.write_bytes(encoded(dict(grant, day=yesterday)))
        self.assertIs(attempt(), False)
        self.assertFalse(used.exists())
        permit.write_bytes(encoded(grant))
        self.assertFalse(attempt())
        self.assertFalse(used.exists())
        self.assertEqual(result['discovery_blocker'],'link_authorization')
        ref, page, release = [str(uuid.uuid4()) for _ in range(3)]
        folder = self.root/'managed'/'tenant'/'issued'
        folder.mkdir(mode=0o700,parents=True)
        location = patch.object(bridge,'LINK_ROOT',folder,create=True)
        location.start()
        self.addCleanup(location.stop)
        link = dict(decision_ref=ref,native_copy=True,native_paste=True,method='HEAD',
                    entry_hosts=['v.douyin.com'],redirect_hosts=['v.douyin.com','www.douyin.com','www.iesdouyin.com'],max_hops=2)
        pool = dict(target_new=1,max_screens=3)
        business = dict(keyword='办公',max_attempts=20,search_filters=dict(pool=pool),link_check=link)
        scope = dict(binding_key='yuesheng_cloud_5045',line='yuesheng',business=business)
        dispatch = dict(workflow_key='douyin_video_discovery',notion_zh_page_id=page,release_id=release)
        verification = dict(decision_ref=ref,decision=ref,single_use=True,revoked=False,single_dispatch=dispatch,
            notion_zh_page_id=page,authorized_at=(self.now-timedelta(minutes=1)).isoformat(),
            expires_at=(self.now+timedelta(hours=1)).isoformat())
        evidence = folder/(ref+'.json')

        def issue():
            body = encoded(dict(scope=scope,verification=verification))
            evidence.write_bytes(body)
            evidence.chmod(0o600)
            grant.update(decision_ref=ref,authorization_sha256=hashlib.sha256(body).hexdigest())
            permit.write_bytes(encoded(grant))

        for target,changes in [(verification,dict(revoked=True)),(verification,dict(run_id=str(uuid.uuid4()))),
            (verification,dict(expires_at=self.now.isoformat())),(scope,dict(line='other')),
            (link,dict(native_copy=1)),(link,dict(method='GET')),(link,dict(max_hops=3)),
            (pool,dict(max_screens=30)),(business,dict(max_attempts=60)),(pool,dict(target_new=2))]:
            with self.subTest(changes=changes), patch.dict(target,changes):
                issue()
                self.assertFalse(attempt())
                self.assertFalse(used.exists())
        issue()
        evidence.write_bytes(evidence.read_bytes()+b' ')
        self.assertFalse(attempt())
        issue()
        for section, field in [('videos', 'video_id'), ('pending', 'id'), ('pending', 'task'),
                               ('pending', 'harvest_batch'), ('pending', 'video_id')]:
            with self.subTest(section=section, field=field):
                changed = deepcopy(self.sample)
                changed[section][0][field] = str(int(self.vid)+10) if field=='video_id' else str(uuid.uuid4())
                self.assertNotEqual(bridge.inventory_digest(changed), grant['inventory_sha256'])
                self.assertIs(bridge.discovery_once(self.state, changed, result), False)
                self.assertFalse(used.exists())

        for target, changes in [
            (result, dict(status='unavailable')), (result, dict(retry_allowed=True)),
            (result, dict(scoring_model='mismatch')), (result, dict(rows=rows[:-1])),
            (rows[0], dict(decision='hold')), (rows[-1], dict(decision='unlisted')),
            (result['scoring'], dict(status='unavailable')), (result['scoring'], dict(rows=scores[:1])),
            (scores[0], dict(decision='review')), (scores[0], dict(checks=['deadline'])),
            (scores[1], dict(checks=['profile_evidence'])), (scores[1], dict(runs={})),
            (scores[0]['runs'], dict(collection='unavailable')), (scores[1]['runs'], dict(scoring='unavailable')),
        ]:
            with self.subTest(changes=changes), patch.dict(target, changes):
                self.assertIs(attempt(), False)
                self.assertFalse(used.exists())

        with ThreadPoolExecutor(max_workers=4) as pool:
            attempts = [pool.submit(attempt) for _ in range(4)]
        self.assertCountEqual([item.result() for item in attempts], [True, False, False, False])
        self.assertTrue(used.is_file())
        permit.write_bytes(encoded(grant))
        self.assertIs(attempt(), False)

    def dispatch(self):
        with patch.object(os,'execv') as execute:
            bridge.main([str(self.state),*self.command])
            cmd,argv=execute.call_args.args
            self.assertEqual(cmd,self.command[0])
            self.assertEqual(argv[:-1],self.command[:-1])
            self.assertIn(self.command[-1],argv[-1])
            self.assertIn('禁止',argv[-1])
            self.assertNotIn('不可泄露',argv[-1])
            self.assertNotIn(self.task,argv[-1])
            path=self.state/'last.json'
            self.assertEqual(path.stat().st_mode & 0o777,0o600)
            state=json.loads(path.read_bytes())
            self.assertNotIn('private-agent-instructions', argv[-1])
            self.assertNotIn('private-agent-instructions', json.dumps(state))
            self.assertFalse(state['retry_allowed'])
            self.assertIn(state['status'],argv[-1])
            return state

    def test_current_scoring_model_is_independent_of_collection(self):
        workflow = 'douyin_comment_scoring'
        model = dict(provider='codex', model='gpt-6.1-terra')
        scoring = dict(key='scoring', model=[model])
        contract = dict(contract_key=workflow, brain_workflow_key=workflow, activities=[scoring, dict(key='mark_leads')])
        agent = dict(model=model['model'], instructions='private-agent-instructions')
        binding = dict(agent='operator', activities=dict(scoring='operator'))
        catalog = dict(schema_version=1, default='operator', agents=dict(operator=agent), workflows={workflow:binding})

        def check(expected):
            result = self.dispatch()
            self.assertEqual(result['status'], 'checked')
            self.assertEqual(result['rows'][0]['decision'], 'hold')
            self.assertIn('deadline', result['rows'][0]['checks'])
            self.assertEqual(result.get('scoring_model'), expected)

        def duplicate_model(data):
            return encoded(data).replace(b'"model":', b'"model": "other", "model":')

        bridge.SCORING_CONTRACT.write_bytes(encoded(contract))
        with self.subTest(case='missing catalog'):
            check('unavailable')
        mismatch = dict(catalog, agents=dict(operator=dict(agent, model='gpt-6.2-sol')))
        implicit = dict(catalog, workflows={workflow:dict(binding, activities={})})
        for case, data, expected in [
            ('same model', encoded(catalog), 'matched'),
            ('different model', encoded(mismatch), 'mismatch'),
            ('duplicate catalog key', duplicate_model(catalog), 'unavailable'),
            ('implicit role', encoded(implicit), 'unavailable'),
            ('unknown schema', encoded(dict(catalog, schema_version=2)), 'unavailable'),
        ]:
            with self.subTest(case=case):
                bridge.AGENT_CATALOG.write_bytes(data)
                check(expected)

        bridge.AGENT_CATALOG.write_bytes(encoded(catalog))
        with self.subTest(case='duplicate contract key'):
            bridge.SCORING_CONTRACT.write_bytes(duplicate_model(contract))
            check('unavailable')
        for case, changes in [
            ('wrong contract', dict(contract_key='other')),
            ('wrong workflow', dict(brain_workflow_key='other')),
            ('missing activity', dict(activities=[])),
            ('two scoring activities', dict(activities=[scoring, scoring])),
            ('two models', dict(activities=[dict(scoring, model=[model, model])])),
            ('other provider', dict(activities=[dict(scoring, model=[dict(model, provider='other')])])),
        ]:
            with self.subTest(case=case):
                bridge.SCORING_CONTRACT.write_bytes(encoded(dict(contract, **changes)))
                check('unavailable')

    def test_scoring_matches_one_comment_and_its_exact_upstream(self):
        comment, run, task = [str(uuid.uuid4()) for _ in range(3)]
        binding = dict(run_id=run, task_id=task, definition_sha256='a'*64, runtime_revision='b'*64)
        scope = dict(input_mode='committed_partial_ids', comment_ids=[comment],
                     source_tasks={comment:self.task}, sources={comment:self.run})
        manifest = dict(run=dict(**binding, deadline_ms=1,
            input=dict(binding_key='yuesheng_cloud_5045', business=dict(scope=scope)),
            contract=dict(workflow='douyin_comment_scoring', activities=[dict(key='scoring')])))
        review = dict(run_id=run, task_id=task, issues=[
            dict(activity_id='scoring', category='workflow', recovered=False, lesson='不可泄露')])
        result = dict(**binding, workflow_id='commander-foundation:'+run, status='needs_review',
                      receipts=[], agent_process=dict(run_review=review))
        folder = self.runs/run
        folder.mkdir()
        entry = dict(run_id=run, action_ledger_sha256=None)
        for key, obj in [('manifest',manifest),('result',result)]:
            (folder/(key+'.json')).write_bytes(encoded(obj))
            entry[key+'_sha256'] = hashlib.sha256(encoded(obj)).hexdigest()
        (self.state/'scoring-pinned.json').write_bytes(encoded([entry]))
        (self.state/'scoring-settlements.json').write_bytes(encoded([dict(task_id=task,run_id=run,status='blocked')]))
        item = dict(id=comment, task=self.task, harvest_batch=self.run, video_id=self.vid)
        self.sample['pending'] = [item]
        self.snapshot()
        def original(record):
            fields = {k:record[k] for k in ('task_id','run_id')}
            reconciliation = dict(run_id=record['run_id'], definition_sha256=record['definition_sha256'],
                                  dbos_workflow_id=record['workflow_id'], status='blocked')
            return dict(id=record['task_id'],status='blocked',result=dict(
                foundation_runner=fields,foundation_reconciliation=reconciliation,
                foundation_result=dict(**fields,status=record['status'],receipts=[])))

        tasks = {self.task:original(self.result), task:original(result)}
        with patch.object(bridge,'read_task',side_effect=tasks.__getitem__,create=True):
            score = self.dispatch()['scoring']
            self.assertEqual(score['rows'][0].get('runs'),dict(collection='blocked',scoring='blocked'))
            for key, field, value in [
                ('foundation_reconciliation','definition_sha256','c'*64),
                ('foundation_reconciliation','status','completed'),
                ('foundation_reconciliation','dbos_workflow_id','unrelated'),
                ('foundation_runner','run_id',self.run),
                ('foundation_result','task_id',self.task),
                ('foundation_result','receipts',[{}]),
            ]:
                tasks[task]['result'][key][field] = value
                row = self.dispatch()['scoring']['rows'][0]
                self.assertEqual(row['runs'], dict(collection='blocked',scoring='unavailable'))
                self.assertEqual(row['decision'],'hold')
                tasks[task] = original(result)
        with patch.object(bridge,'read_task',side_effect=TimeoutError,create=True):
            row = self.dispatch()['scoring']['rows'][0]
            self.assertEqual(row['runs'],dict(collection='unavailable',scoring='unavailable'))
            self.assertEqual(row['decision'],'hold')
        self.assertEqual(score['status'], 'checked')
        self.assertEqual(score['rows'][0]['decision'], 'hold')
        self.assertIn('model_binding', score['rows'][0]['checks'])
        self.assertNotIn(comment, json.dumps(score))
        for field in item:
            self.sample['pending'] = [dict(item, **{field:str(uuid.uuid4())})]
            self.snapshot()
            self.assertEqual(self.dispatch()['scoring']['rows'], [])
        self.sample['pending'] = [item,item]
        self.snapshot()
        self.assertEqual(self.dispatch()['scoring']['status'], 'unavailable')
        self.sample['pending'] = [item]
        self.snapshot()
        (folder/'result.json').write_text('{}')
        actual = self.dispatch()
        self.assertEqual(actual['scoring'], dict(status='unavailable',rows=[]))
        self.assertEqual(actual['rows'][0]['decision'],'no_repeat')

    def test_sample_timestamp_precision_and_exact_handoff(self):
        class Clock(datetime):
            @classmethod
            def now(cls, tz=None):
                return cls(2027, 1, 1, 11, 19, tzinfo=tz)

        prefix = '2027-01-01T11:15:07'
        with patch.object(bridge, 'datetime', Clock):
            for fraction in ['', '.5', '.58', '.582', '.5823', '.58230', '.582300']:
                with self.subTest(fraction=fraction):
                    self.snapshot(stamp=prefix + fraction + '+08:00')
                    self.assertEqual(self.dispatch()['status'], 'checked')
            handoff = self.root/'企业经理交接.json'
            handoff.write_text(handoff.read_text().replace('.582300', '.5823'))
            self.assertEqual(self.dispatch()['status'], 'unavailable')
            for suffix in ['.5823000+08:00', '.+08:00', '+0800', '+07:00', '']:
                with self.subTest(suffix=suffix):
                    self.snapshot(stamp=prefix + suffix)
                    self.assertEqual(self.dispatch()['status'], 'unavailable')

    def test_current_blockers_and_mismatched_handoff(self):
        self.assertIn('deadline',self.dispatch()['rows'][0]['checks'])
        handoff=self.root/'企业经理交接.json'
        data=json.loads(handoff.read_bytes())
        data['tenant']='other'
        handoff.write_bytes(encoded(data))
        self.assertEqual(self.dispatch()['status'],'unavailable')
        self.sample['videos'].append(dict(video_id=self.vid))
        self.snapshot()
        self.assertEqual(self.dispatch()['status'],'unavailable')

    def test_ledger_changed_during_read(self):
        original=subprocess.run
        def change(*a,**kw):
            result=original(*a,**kw)
            (self.state/'settlements.json').write_text('[]')
            return result
        with patch.object(subprocess,'run',side_effect=change):
            self.assertEqual(self.dispatch()['status'],'unavailable')

    def test_runtime_and_exact_batch(self):
        self.sample['videos'].append(dict(video_id='7721234567890123457'))
        self.sample['pending']=[dict(task=self.task,harvest_batch='other',video_id=self.vid,id=str(uuid.uuid4()))]
        self.snapshot()
        self.assertEqual([r['decision'] for r in self.dispatch()['rows']],['hold','unlisted'])
        self.sample['pending'][0]['harvest_batch']=self.run
        self.snapshot()
        self.assertEqual(self.dispatch()['rows'][0]['decision'],'no_repeat')
        self.sample['pending'][0]['task']='101'
        self.snapshot()
        self.assertEqual(self.dispatch()['rows'][0]['decision'],'hold')

    def test_invalid_snapshot_and_timeout_do_not_reuse_last(self):
        self.assertEqual(self.dispatch()['status'],'checked')
        self.snapshot(21)
        self.assertEqual(self.dispatch()['status'],'unavailable')
        self.snapshot()
        with patch.object(subprocess,'run',side_effect=subprocess.TimeoutExpired('node',3)):
            self.assertEqual(self.dispatch()['status'],'unavailable')
        with (self.root/'经营读回.jsonl').open('a') as f:
            f.write('{"partial":')
        self.assertEqual(self.dispatch()['status'],'unavailable')

    def test_cross_tenant_wrong_run_or_changed_manifest(self):
        file=self.runs/self.run/'manifest.json'
        file.write_bytes(file.read_bytes()+b' ')
        self.assertEqual(self.dispatch()['status'],'unavailable')
        self.manifest['run']['input']['binding_key']='another'
        self.pin()
        self.assertEqual(self.dispatch()['status'],'unavailable')
        self.manifest['run']['input']['binding_key']='yuesheng_cloud_5045'
        self.manifest['run']['input']['business']['scope']['video_ids'].append(self.vid)
        self.pin()
        self.assertEqual(self.dispatch()['status'],'unavailable')


if __name__ == '__main__':
    unittest.main()
