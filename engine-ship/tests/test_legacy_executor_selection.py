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
  for helper in [ship,terminal.same_release(str(ROOT/'engine-pr-watchdog/SKILL.md'))[0]]:
   self.assertEqual(helper.coding_selection(self.task),before['result']['coding_pathway_selection'])
   helper.task_context(self.task,self.task['id'],'perfectuser21/zenithjoy-toonflow',self.task['claimed_by'])
  self.assertEqual(self.task,before)
 def test_conflicts_and_claim_mismatch_rejected(self):
  for mode in ['conflict','empty-top','wrong-claim','wrong-candidate','missing-claim','changed-dod','null-executor','invalid-executor']:
   t=copy.deepcopy(self.task);s=t['result']['coding_pathway_selection'];actor=t['claimed_by']
   if mode=='conflict':s['actor']='wrong'
   if mode=='empty-top':s['actor']=''
   if mode=='wrong-claim':t['claimed_by']='wrong'
   if mode=='wrong-candidate':actor='wrong'
   if mode=='missing-claim':t['claimed_by']=None
   if mode in ('null-executor','invalid-executor'):s['actor']=actor;s['executor']=None if mode=='null-executor' else []
   if mode=='changed-dod':s['acceptance']=s['acceptance'][:-1]
   with self.subTest(mode=mode),self.assertRaises(ship.Unknown):
    ship.coding_selection(t);ship.task_context(t,t['id'],'perfectuser21/zenithjoy-toonflow',actor)
if __name__=='__main__':unittest.main()
