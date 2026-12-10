"""GitHub policy observations for an independently verified registered candidate."""
import importlib.util
import json
from pathlib import Path
import subprocess
import unittest

ROOT=Path(__file__).resolve().parents[2]
MODULE=ROOT/'engine-pr-watchdog/scripts/registered_check_policy.py'
REPO='example/project'
BRANCH='release/one'
BASE='a'*40
HEAD='b'*40
MERGE='c'*40
TREE='d'*40

class Observations:
    def __init__(self, state='OPEN'):
        self.pr={'state':state,'number':7,'url':f'https://github.com/{REPO}/pull/7',
                 'headRefOid':HEAD,'headRefName':'cp-owner','baseRefOid':BASE,'baseRefName':BRANCH,
                 'mergeCommit':{'oid':MERGE} if state=='MERGED' else None}
        self.pull={**self.pr,'merged':state=='MERGED','isDraft':False,'isCrossRepository':False,
                   'autoMergeRequest':None,'mergeable':'MERGEABLE','mergeStateStatus':'CLEAN','reviewDecision':None,
                   'reviewThreads':{'nodes':[],'pageInfo':{'hasNextPage':False}},
                   'commits':{'nodes':[{'commit':{'oid':HEAD,'tree':{'oid':TREE},'statusCheckRollup':None}}]}}
        if state=='MERGED':
            self.pull.update(mergeable='UNKNOWN',mergeStateStatus='UNKNOWN',
                mergeCommit={'oid':MERGE,'tree':{'oid':TREE},'parents':{'nodes':[{'oid':BASE}]}})
        self.branch={'name':BRANCH,'commit':{'sha':MERGE if state=='MERGED' else BASE},'protected':False,
                     'protection':{'enabled':False,'required_status_checks':{'contexts':[],'checks':[],'enforcement_level':'off'}}}
        self.classic={'url':f'https://api.github.com/repos/{REPO}/branches/release%2Fone/protection',
                      'enforce_admins':{'enabled':True}}
        self.rules=[[]]
        self.calls=[]
    def command(self, argv):
        self.calls.append(argv)
        if 'graphql' in argv:
            return json.dumps([{'data':{'repository':{'nameWithOwner':REPO,'pullRequest':self.pull}}}])
        endpoint=argv[-1]
        if endpoint.endswith('/branches/release%2Fone/protection'):return json.dumps(self.classic)
        if '/rulesets?' in endpoint:return '[[]]'
        if '/rules/branches/' in endpoint:return json.dumps(self.rules)
        if endpoint.endswith('/branches/release%2Fone'):return json.dumps(self.branch)
        raise AssertionError(argv)

class EmptyChecksTest(unittest.TestCase):
    def ready(self,s):
        spec=importlib.util.spec_from_file_location('registered_check_policy',MODULE)
        mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
        return mod.no_required_checks(s.command,REPO,s.pr)
    def test_verified_open_and_merged(self):
        for state in ('OPEN','MERGED'):
            for classic in (False,True):
                with self.subTest(state=state,classic=classic):
                    s=Observations(state);s.branch['protected']=s.branch['protection']['enabled']=classic
                    self.assertTrue(self.ready(s))
    def test_only_signed_status_cannot_replace_dashboard_ci(self):
        s=Observations()
        signed={'__typename':'StatusContext','context':'poteto/independent-e2e-v1','state':'SUCCESS'}
        s.pull['commits']['nodes'][0]['commit']['statusCheckRollup']={'contexts':{'nodes':[signed],'totalCount':1}}
        self.assertTrue(self.ready(s))
        s.branch['protection']['required_status_checks']={'contexts':['ci-passed'],'checks':[{'context':'ci-passed'}]}
        self.assertFalse(self.ready(s))

    def test_missing_required_checks_and_unresolved_reviews(self):
        for issue in ('organization','classic','thread','head','base','merge','review','graph','unrecognized','drift','failed','partial'):
            with self.subTest(issue=issue):
                s=Observations('MERGED' if issue=='merge' else 'OPEN')
                if issue=='organization':s.rules.append([{'type':'required_status_checks','ruleset_source_type':'Organization'}])
                if issue=='classic':
                    s.branch['protected']=s.branch['protection']['enabled']=True
                    s.classic['required_status_checks']={'contexts':['ci-passed'],'checks':[]}
                if issue=='thread':s.pull['reviewThreads']['nodes']=[{'id':'1','isResolved':False}]
                if issue=='head':s.pull['headRefOid']=BASE
                if issue=='base':s.branch['commit']['sha']=HEAD
                if issue=='merge':s.pull['mergeCommit']['parents']['nodes']=[{'oid':HEAD}]
                if issue=='review':s.pull['reviewDecision']='CHANGES_REQUESTED'
                if issue=='graph':s.pull['mergeable']='UNKNOWN'
                if issue=='unrecognized':s.rules=[[{'type':'new_rule'}]]
                if issue=='drift':
                    original=s.command
                    def drift(argv):
                        if len(s.calls)>2:s.branch['protection']['observation']='changed'
                        return original(argv)
                    s.command=drift
                if issue=='failed':s.command=lambda argv: (_ for _ in ()).throw(subprocess.CalledProcessError(1,argv))
                if issue=='partial':del s.pull['reviewDecision']
                self.assertFalse(self.ready(s))
if __name__=='__main__':unittest.main()
