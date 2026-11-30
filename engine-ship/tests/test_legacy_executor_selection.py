import copy, importlib.util, json, pathlib, unittest
ROOT=pathlib.Path(__file__).resolve().parents[2]
def module(path,name):
 s=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
ship=module(ROOT/'engine-ship/scripts/record-candidate.py','ship_legacy')
terminal=module(ROOT/'engine-pr-watchdog/scripts/record-terminal.py','terminal_legacy')
class LegacySelection(unittest.TestCase):
 def setUp(self):self.task=json.loads((ROOT/'engine-ship/tests/fixtures/legacy-executor-selection.json').read_text())
 def test_actual_frozen_schema_is_read_only_for_both_helpers(self):
  before=copy.deepcopy(self.task)
  raw=before['result']['coding_pathway_selection']
  for helper in [ship,terminal.same_release(str(ROOT/'engine-pr-watchdog/SKILL.md'))[0]]:
   self.assertEqual(helper.coding_selection(self.task),{
    'playbook':raw['playbook'],'source_revision':raw['source_revision'],'acceptance':raw['acceptance'],
    'actor':raw['executor']['actor'],'intent':raw['intent'],
   })
   helper.task_context(self.task,self.task['id'],'perfectuser21/zenithjoy-toonflow',self.task['claimed_by'])
  self.assertEqual(self.task,before)
 def test_conflicts_and_claim_mismatch_rejected(self):
  for mode in ['conflict','empty-top','wrong-claim','wrong-candidate','missing-claim','changed-dod','null-executor','invalid-executor','changed-title']:
   t=copy.deepcopy(self.task);s=t['result']['coding_pathway_selection'];actor=t['claimed_by']
   if mode=='conflict':s['actor']='wrong'
   if mode=='empty-top':s['actor']=''
   if mode=='wrong-claim':t['claimed_by']='wrong'
   if mode=='wrong-candidate':actor='wrong'
   if mode=='missing-claim':t['claimed_by']=None
   if mode in ('null-executor','invalid-executor'):s['actor']=actor;s['executor']=None if mode=='null-executor' else []
   if mode=='changed-dod':s['acceptance']=s['acceptance'][:-1]
   if mode=='changed-title':s['play']='Feature'
   with self.subTest(mode=mode),self.assertRaises(ship.Unknown):
    ship.coding_selection(t);ship.task_context(t,t['id'],'perfectuser21/zenithjoy-toonflow',actor)

 def test_legacy_fields_require_complete_unambiguous_layouts(self):
  for mode in ('legacy','matching','partial','mixed','conflicting-play','conflicting-revision',
               'conflicting-dod','invalid-dod','changed-dod','wrong-actor','wrong-claim','wrong-repo'):
   with self.subTest(mode=mode):
    task=copy.deepcopy(self.task)
    task['payload']={'repo':'zenithjoy-toonflow'}
    original=task['result']['coding_pathway_selection']
    actor=task['claimed_by']
    repo='perfectuser21/zenithjoy-toonflow'
    fields={'playbook':'play','source_revision':'upstream_sha','acceptance':'dod'}
    legacy={lower:original[key] for key,lower in fields.items()}
    if mode not in ('matching','partial') and not mode.startswith('conflicting'):
     for key in fields:original.pop(key)
    original.update(legacy if mode!='partial' else {'play':legacy['play']})
    if mode=='mixed':original['source_revision']=original.pop('upstream_sha')
    if mode=='conflicting-play':original['play']='bug-fix' if original['play']!='bug-fix' else 'feature'
    if mode=='conflicting-revision':original['upstream_sha']='0'*40
    if mode=='conflicting-dod':original['dod']=['不同验收']
    if mode=='invalid-dod':original['dod']=['重复','重复']
    if mode=='changed-dod':original['dod']=original['dod'][:-1]
    if mode=='wrong-actor':actor='another:executor'
    if mode=='wrong-claim':task['claimed_by']='another:claim'
    if mode=='wrong-repo':repo='other/repo'
    before=copy.deepcopy(task)
    if mode in ('legacy','matching'):
     ship.task_context(task,task['id'],repo,actor)
     selection=ship.coding_selection(task)
     self.assertEqual({key:selection[key] for key in fields},
                      {key:legacy[lower] for key,lower in fields.items()})
    else:
     with self.assertRaises(ship.Unknown):
      ship.task_context(task,task['id'],repo,actor)
    self.assertEqual(task,before)
if __name__=='__main__':unittest.main()
