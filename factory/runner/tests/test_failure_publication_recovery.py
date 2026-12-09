"""Recover only a pending failure journal that never acquired broker write intent."""
import copy
import runpy
import unittest
import uuid
import test_not_started_recovery as fixture
import test_worker as execution_fixture
from factory_runner.ledger import Conflict

MODULE=runpy.run_path('factory/scripts/recover-failure-publication.py')
recover=MODULE['recover']


class PendingFailure(unittest.TestCase):
    @classmethod
    def setUpClass(cls):fixture.Recovery.setUpClass()

    def setUp(self):
        f=fixture.Recovery('test_readonly_and_explicit_recovery_publish_failure_preserving_original_registration')
        f.setUp();self.addCleanup(f.doCleanups);self.f=f
        proof=execution_fixture.Execution.proof(None,f.ref);proof['inspection']['exit_code']=1
        f.ledger.confirm_stopped(f.id,[proof])
        # Fixture now has exact all-job stopped evidence, so no uncertain stop remains.
        with f.ledger.tx() as c:c.execute('UPDATE reservation SET hold_reason=NULL WHERE attempt_id=?',(f.id,))
        self.job={'execution':f.ref,'state':'stopped','stopped_proof':proof,'result':{'output_artifact_id':str(uuid.uuid4())}}
        f.client.status=lambda ref,deadline:copy.deepcopy(self.job)
        a=f.ledger.get(f.id)
        plan=MODULE['failure_plan'](f.policy,f.policy._snapshot(23),a)
        f.ledger.effect(f.id,'comment',{'phase':'intent','content':{'body':plan['body']},'external':None})
        self.meta={'workflows':[{'active':False,'activeVersionId':None} for _ in range(4)],'writers':[],
                   'failed':{'id':239,'status':'error','workflowId':'collect-fixture'},'collect_workflow_id':'collect-fixture',
                   'rows':[{'key':'global','busy':0,'execution_id':'refine-previous','issue_number':99}]}
        self.before=f.ledger.get(f.id)

    def call(self,apply=False):
        f=self.f
        return recover(f.ledger,f.client,f.policy,f.broker,self.meta,f.id,'239','Owner reviewed unissued failure intent',apply)

    def test_exact_unissued_pending_body_is_published_once_and_slot_released(self):
        f=self.f
        self.assertFalse(self.call()['applied']);self.assertEqual(f.ledger.get(f.id),self.before)
        report=self.call(True)
        self.assertTrue(report['slot_released'])
        a=f.ledger.get(f.id)
        self.assertEqual(a['status'],'released')
        self.assertEqual(a['result'],self.before['result'])
        self.assertEqual(a['executions'],self.before['executions'])
        self.assertEqual(a['release_evidence']['stopped_proofs'],a['result']['stopped_proofs'])
        self.assertEqual(len(f.world.writes),3)
        self.assertEqual([l['name'] for l in f.world.issue['labels']],['Stuck'])
        with self.assertRaises(Conflict):self.call(True)
        self.assertEqual(len(f.world.writes),3)

    def test_any_prior_broker_failure_intent_is_refused_even_without_a_receipt(self):
        f=self.f
        request={'operation':'post_comment','arguments':{'purpose':'failure'},'effect':{'attempt_id':f.id}}
        with f.ledger.tx() as c:f.policy._event(c,'broker_intent',str(uuid.uuid4()),{'request':request})
        with self.assertRaisesRegex(Conflict,'broker intent already exists'):self.call(True)
        self.assertEqual(f.world.writes,[])
        self.assertEqual(f.ledger.get(f.id),self.before)

    def test_active_writer_guard_change_output_hold_or_proof_change_is_refused(self):
        for change in ('active','writer','guard','execution','output','proof'):
            with self.subTest(change=change):
                meta=copy.deepcopy(self.meta);job=copy.deepcopy(self.job)
                if change=='active':self.meta['workflows'][0]['active']=True
                if change=='writer':self.meta['writers']=[{'id':240}]
                if change=='guard':self.meta['rows'][0]['busy']=1
                if change=='execution':self.meta['failed']['workflowId']='reserve-fixture'
                if change=='output':self.job['output_hold']=True
                if change=='proof':self.job['stopped_proof']['inspection']['sha256']='0'*64
                with self.assertRaises(Conflict):self.call(True)
                self.assertEqual(self.f.world.writes,[])
                self.assertEqual(self.f.ledger.get(self.f.id),self.before)
                self.meta=meta;self.job=job

    def test_lost_post_response_keeps_original_request_and_never_automatically_reposts(self):
        f=self.f;original=f.world.request
        def lost(method,path,body=None):
            value=original(method,path,body)
            if method=='POST' and path.endswith('/comments'):raise TimeoutError('Lost response')
            return value
        f.world.request=lost
        with self.assertRaises(Conflict):self.call(True)
        self.assertEqual(f.ledger.slot()['attempt_id'],f.id)
        self.assertEqual(len(f.world.writes),1)
        with self.assertRaises(Conflict):self.call(True)
        self.assertEqual(len(f.world.writes),1)
