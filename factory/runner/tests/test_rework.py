"""QA returns retain approved feedback and verified ancestry; no external services."""
import copy
import json
from types import SimpleNamespace
import unittest
import support
from factory_runner.contracts import attempt_uuid,digest,validate
from factory_runner.ledger import Conflict
from factory_runner.github import GitHub
from factory_runner.rework import verify_feedback
import test_worker as fixtures


class ReviewReturn(unittest.TestCase):
    def setUp(self):
        self.fixture=fixtures.FactoryJourney('test_verified_exact_candidate_and_positive_runner_counts')
        self.fixture.setUp();self.addCleanup(self.fixture.doCleanups)
        f=self.fixture;self.ledger=f.ledger;self.previous=f.run_attempt();r=self.previous['result'];self.owner=f.p['owner_author_id']
        for kind,content,external in [('pr',{'body':'Original PR description','title':'Original title','head':f.p['branch'],'base':'main'},{'number':3,'sha':r['pushed_sha']}),('comment',{'body':'Original result'},{'comment_id':80}),('state',{'state':'Your QA'},{'state':'Your QA','issue_number':f.p['issue_number']})]:
            self.ledger.effect(f.id,kind,{'phase':'intent','content':content,'external':None})
            self.ledger.effect(f.id,kind,{'phase':'confirmed','content':content,'external':external})
        self.ledger.release(f.id,{'generation':1,'stopped_proof':r['stopped_proof'],'stopped_proofs':r['stopped_proofs'],'publication':{'state':'Your QA','pr_number':3}})
        self.previous=self.ledger.get(f.id);p=copy.deepcopy(f.p)
        self.comment={'id':300,'body':'Please handle the empty value.','created_at':'2026-12-01T10:01:00Z','updated_at':'2026-12-01T10:01:00Z','user':{'id':self.owner}}
        qa={'id':100,'event':'labeled','label':{'name':'Your QA'},'actor':{'id':self.owner},'created_at':'2026-12-01T10:00:00Z'}
        approved={'id':101,'event':'labeled','label':{'name':'Approved'},'actor':{'id':self.owner},'created_at':'2026-12-01T10:02:00Z'}
        self.events=[qa,approved]
        captured={k:self.comment[k] for k in ('id','body','created_at','updated_at')};captured['body_sha256']=digest(captured['body'])
        p.update(predecessor=f.id,manifest=r['manifest'],history=[],review={'pr_number':3,'pr_body':'Original PR description','pr_title':'Original title','head_sha':r['pushed_sha'],'qa_event_id':100,'qa_entered_at':qa['created_at'],'approval_event_id':101,'approved_at':approved['created_at'],'feedback':[captured]})
        p['authorization']={'id':f'rework:{f.id}:101','kind':'rework','initial_approval_event':f.p['authorization']['initial_approval_event'],'approval_event':101,'approved_entered_at':approved['created_at'],'references':[f.p['authorization']['initial_approval_event'],101]}
        p['discussion'].append({k:captured[k] for k in ('id','body','body_sha256')});self.p=p

    def test_return_is_new_attempt_once_and_reuses_original_branch_and_snapshot(self):
        verify_feedback(self.p,[self.comment],self.events,self.owner)
        status,a=self.ledger.reserve(attempt_uuid(self.p),self.p);self.assertEqual(status,201)
        self.assertEqual(a['payload']['manifest']['head_sha'],self.previous['result']['pushed_sha'])
        self.assertEqual(a['payload']['branch'],self.previous['payload']['branch'])
        self.assertEqual(self.ledger.reserve(attempt_uuid(self.p),self.p)[0],200)
        self.assertEqual(self.ledger.get(self.previous['id'])['status'],'released')
        changed=copy.deepcopy(self.p);changed['review']['feedback'][0]['body']='changed'
        with self.assertRaises(ValueError):validate('reservation',changed)

    def test_api_reservation_replay_returns_original_without_old_head_recheck(self):
        from support import ASGIClient
        from factory_runner.api import create_app
        calls=[]
        source=SimpleNamespace(deadline=None,verify=lambda *a,**kw:calls.append('source'),verify_review_head=lambda p:calls.append('head'))
        client=ASGIClient(create_app(self.ledger,'fixture-key-for-rework-tests-only',self.p['repository'],self.owner,{self.p['model_config']},ready=lambda:True,github=source))
        lookup='/v2/issues/'+str(self.p['issue_number'])+'/qa-predecessor'
        headers={'Authorization':'Bearer fixture-key-for-rework-tests-only'}
        self.assertEqual(client.request('GET',lookup,headers=headers).json()['attempt']['id'],self.previous['id'])
        self.assertIsNone(client.request('GET','/v2/issues/999/qa-predecessor',headers=headers).json()['attempt'])
        path='/v2/attempts/'+attempt_uuid(self.p)+'/reservation';headers={'Authorization':'Bearer fixture-key-for-rework-tests-only'}
        self.assertEqual(client.request('PUT',path,json=self.p,headers=headers).status_code,201)
        source.verify_review_head=lambda p:(_ for _ in ()).throw(ValueError('head has since changed'))
        self.assertEqual(client.request('PUT',path,json=self.p,headers=headers).status_code,200)
        self.assertIsNone(client.request('GET',lookup,headers=headers).json()['attempt'])
        self.assertEqual(calls,['source','head'])
        self.assertIsNone(source.deadline)

    def test_foreign_head_manifest_source_pr_or_missing_feedback_cannot_reserve(self):
        mutations=[lambda p:p['review'].update(head_sha='a'*40),lambda p:p['review'].update(pr_number=4),lambda p:p['review'].update(pr_body='changed'),lambda p:p['manifest'].update(head_sha='b'*40),lambda p:p.update(base_sha='c'*40),lambda p:p.update(discussion=[])]
        for mutate in mutations:
            p=copy.deepcopy(self.p);mutate(p)
            with self.subTest(p=p['review']),self.assertRaises((Conflict,ValueError)):
                self.ledger.reserve(attempt_uuid(p),p)
        self.assertIsNone(self.ledger.slot()['attempt_id'])

    def test_feedback_edits_deletions_other_authors_and_wrong_return_state_refuse(self):
        for comments in ([],[{**self.comment,'body':'edited'}],[{**self.comment,'user':{'id':self.owner+1}}],[{**self.comment,'updated_at':'2026-12-01T10:03:00Z'}]):
            with self.assertRaises(ValueError):verify_feedback(self.p,comments,self.events,self.owner)
        events=copy.deepcopy(self.events);events[0]['label']['name']='Done'
        with self.assertRaises(ValueError):verify_feedback(self.p,[self.comment],events,self.owner)

    def test_pr_closed_merged_edited_or_independently_pushed_refuses(self):
        p=self.p;pr={'state':'open','merged':False,'user':{'id':self.owner},'body':p['review']['pr_body'],'title':p['review']['pr_title'],'head':{'sha':p['review']['head_sha'],'ref':p['branch'],'repo':{'full_name':p['repository']}},'base':{'ref':'main','repo':{'full_name':p['repository']}}}
        client=GitHub(SimpleNamespace(owner_id=self.owner),read=lambda _:pr)
        client.verify_review_head(p)
        for key,value in [('state','closed'),('merged',True),('body','edited')]:
            old=pr[key];pr[key]=value
            with self.assertRaises(ValueError):client.verify_review_head(p)
            pr[key]=old
        pr['head']['sha']='d'*40
        with self.assertRaises(ValueError):client.verify_review_head(p)
