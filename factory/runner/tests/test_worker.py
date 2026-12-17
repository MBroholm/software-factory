"""US1 disposable Git + fake execution/transport journeys. No live tasks."""
import copy
import json
import subprocess
import tempfile
import unittest
import uuid
from pathlib import Path
from support import payload, outcome, Clock, GitHub, ASGIClient
from test_verification import policy
from factory_runner.contracts import attempt_uuid, digest
from factory_runner.ledger import Ledger, Conflict
from factory_runner.git import CandidateRepository
from factory_runner.verification import Policy, VerificationService
from factory.executor.task_files import export_bundle


class Execution:
    def __init__(self,root,ledger):
        self.root=root;self.ledger=ledger;self.deployment=str(uuid.uuid4());self.report_events=[
            {'id':'test.one','outcome':'passed'},{'id':'test.two','outcome':'passed'}]
        self.agent_result=outcome();self.mutate_source=False;self.on_suite=None;self.empty=False
        self.inputs=[];self.fail_before_agent=False

    def reference(self,attempt,stage):
        return {'job_id':str(uuid.uuid4()),'deployment_id':self.deployment,'attempt_id':attempt,
                'generation':self.ledger.slot()['generation'],'stage':stage,'configuration_hash':'e'*64}

    def proof(self,ref):
        return {'backend':'docker-v1','execution':ref,'daemon_id':'fixture','daemon_session':'session',
                'container_id':'f'*64,'descendants_terminated':True,
                'inspection':{'sha256':'1'*64,'running':False,'finished_at':'2026-11-29T20:00:00Z','exit_code':0,'oom_killed':False},
                'evidence_path':'normal','supervisor_receipt':{'job_id':ref['job_id'],'configuration_hash':ref['configuration_hash'],'sha256':'2'*64,'descendants_terminated':True}}

    def run_agent(self,p,attempt,*,deadline,on_registered,cancelled,input_bundle,input_receipt):
        self.inputs.append(copy.deepcopy(input_receipt['manifest']))
        ref=self.reference(attempt,'agent');on_registered(ref)
        task=self.root/('task-'+str(uuid.uuid4()));task.mkdir()
        if not self.empty:(task/'code.py').write_text('print(1)\n')
        bundle,receipt=export_bundle(task)
        proof=self.proof(ref)
        return {'result':copy.deepcopy(self.agent_result),'execution':ref,'stopped_proof':proof,
                'artifact_id':str(uuid.uuid4()),'snapshot_hash':'3'*64,'receipt':receipt,'bundle':bundle}

    def execute_verification(self,candidate,suite,limits,*,deadline,on_registered=None):
        ref=self.reference(candidate['attempt_id'],'verification')
        if on_registered:on_registered(ref)
        if self.on_suite:self.on_suite()
        return {'execution':ref,'stopped_proof':self.proof(ref),'argv':suite['argv'],'cwd':suite['cwd'],
                'started_at':self.ledger.clock(),'ended_at':self.ledger.clock(),'exit_code':0,'signal':None,'timeout':False,
                'report':json.dumps({'version':1,'events':self.report_events}).encode(),'output_hash':'3'*64,'log_id':str(uuid.uuid4()),
                'source_before':candidate['content_hash'],'source_after':'d'*64 if self.mutate_source else candidate['content_hash'],
                'image':suite['image'],'environment':'fake executor, not Docker enforcement'}


class Push:
    def __init__(self):self.calls=[];self.unknown=False
    def push_candidate(self,p,candidate,dispatch):
        with dispatch() as allowed:
            if not allowed:return None
            self.calls.append(candidate['candidate_sha'])
        if self.unknown:raise OSError('ack lost')
        return candidate['candidate_sha']


class FactoryJourney(unittest.TestCase):
    def setUp(self):
        from factory_runner.worker import Worker
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.root=Path(self.tmp.name)
        repo=self.root/'repo';subprocess.run(['git','init','--bare',str(repo)],check=True,capture_output=True)
        self.candidates=CandidateRepository(repo);self.clock=Clock();self.ledger=Ledger(self.root/'db',self.clock)
        self.p=payload();self.p['contract_version']=2;self.p['base_sha']=self.candidates.empty_base();self.id=attempt_uuid(self.p)
        self.execution=Execution(self.root,self.ledger);self.push=Push();self.github=GitHub(self.p)
        self.policy=Policy.from_mapping(policy());self.verifier=VerificationService(self.ledger,self.execution,self.clock)
        self.worker=Worker(self.ledger,self.github,self.candidates,self.execution,self.verifier,self.policy,self.push)

    def run_attempt(self):
        self.ledger.reserve(self.id,self.p)
        self.ledger.accept(self.id,{'generation':1,'building':{'issue_number':1,'state':'Building','source_digest':self.p['source']['source_digest'],'marker_comment_id':77}})
        self.worker.dispatch(self.id);self.worker.run(self.id)
        return self.ledger.get(self.id)

    def test_verified_exact_candidate_and_positive_runner_counts(self):
        a=self.run_attempt();r=a['result']
        self.assertEqual(r['outcome'],'done');self.assertEqual(r['protocol_version'],2)
        self.assertEqual(r['verification']['candidate_sha'],r['pushed_sha'])
        self.assertEqual(self.push.calls,[r['pushed_sha']])
        self.assertEqual(r['runner_checks']['suites'][0]['counts']['passed'],2)
        with self.assertRaises(Conflict):self.worker.run(self.id)

    def test_large_candidate_reaches_verification_without_duplicate_manifest_evidence(self):
        from factory_runner.contracts import canonical
        original_run = self.execution.run_agent
        def large_output(*args, **kwargs):
            packet = original_run(*args, **kwargs)
            task = self.root/'large-agent-output';task.mkdir()
            folder=task/('x'*90);folder.mkdir()
            for i in range(450):
                (folder/(str(i).zfill(4)+'-'+'y'*85+'.py')).write_text('pass\n')
            packet['bundle'],packet['receipt'] = export_bundle(task)
            return packet
        self.execution.run_agent = large_output
        result = self.run_attempt()['result']
        self.assertEqual(result['outcome'],'done',result['stuck_reason'])
        self.assertEqual(self.push.calls,[result['pushed_sha']])
        record = self.ledger.evidence_history('candidate',self.id)[0]['body']
        baseline = self.ledger.evidence_history('baseline',record['baseline_evidence_identity'])[0]['body']
        self.assertEqual(record['baseline_content_hash'],digest(baseline['manifest']))
        self.assertEqual(record['content_hash'],digest(record['manifest']))
        self.assertNotIn('baseline_manifest',record);self.assertNotIn('import_receipt',record)
        self.assertNotIn('manifest',record['import_receipt_metadata'])
        self.assertLess(len(canonical(record).encode()),256*1024)
        duplicated = {**record,'baseline_manifest':baseline['manifest'],
                      'import_receipt':{**record['import_receipt_metadata'],'manifest':record['manifest']}}
        self.assertGreater(len(canonical(duplicated).encode()),256*1024)
        with self.assertRaisesRegex(ValueError,'factory evidence too large'):
            self.ledger.append_evidence('candidate','oversized-fixture',duplicated)
        with self.ledger.tx() as c:
            from factory_runner.effects import require_verification
            verified = require_verification(c,self.ledger.get(self.id),result['pushed_sha'])
        self.assertEqual(verified['verdict'],'passed')

    def test_candidate_evidence_refuses_conflicting_import_manifest(self):
        from factory_runner.worker import candidate_evidence
        candidate = {'manifest':[{'path':'expected'}],'baseline_manifest':[],
                     'import_receipt':{'manifest':[{'path':'different'}]}}
        with self.assertRaisesRegex(ValueError,'candidate/import manifest mismatch'):
            candidate_evidence(candidate,'fixture-baseline')

    def test_source_change_or_cancellation_during_import_prevents_model_launch(self):
        for change in ('source','cancellation'):
            with self.subTest(change=change):
                self.setUp()
                def import_source(payload,candidates):
                    if change=='source':self.github.valid=False
                    else:self.ledger.cancel(self.id,{'reason':'closed during import','closure_reference':'fixture:closed'})
                self.push.fetch_base=import_source
                result=self.run_attempt()['result']
                self.assertEqual(result['outcome'],'stuck')
                self.assertTrue(result['not_dispatched'])
                self.assertEqual(self.execution.inputs,[])
                self.assertEqual(self.push.calls,[])

    def test_no_diff_zero_tests_skips_fabricated_report_and_mutation_are_stuck(self):
        for problem in ('no-diff','zero','skipped','unapproved-skip','insufficient','mutation'):
            with self.subTest(problem=problem):
                self.setUp()
                if problem=='no-diff':self.execution.empty=True
                elif problem=='zero':self.execution.report_events=[]
                elif problem=='skipped':self.execution.report_events=[{'id':'test.optional','outcome':'skipped'}]
                elif problem=='unapproved-skip':self.execution.report_events.append({'id':'not.approved','outcome':'skipped'})
                elif problem=='insufficient':self.execution.report_events=[{'id':'test.one','outcome':'passed'},{'id':'test.optional','outcome':'skipped'}]
                else:self.execution.mutate_source=True
                a=self.run_attempt();self.assertEqual(a['result']['outcome'],'stuck');self.assertEqual(self.push.calls,[])

    def test_approved_mixed_skip_can_pass(self):
        self.execution.report_events.append({'id':'test.optional','outcome':'skipped'})
        self.assertEqual(self.run_attempt()['result']['outcome'],'done')

    def test_cancellation_during_verification_prevents_push(self):
        self.execution.on_suite=lambda:self.ledger.cancel(self.id,{'reason':'closed','closure_reference':'issue:1:closed'})
        a=self.run_attempt();self.assertTrue(a['result']['cancelled']);self.assertEqual(self.push.calls,[])

    def test_unknown_push_holds_and_is_never_repeated(self):
        self.push.unknown=True;a=self.run_attempt()
        self.assertEqual(len(self.push.calls),1);self.assertEqual(self.ledger.slot()['hold_reason'],'unknown effect: push')
        with self.assertRaises(Conflict):self.worker.run(self.id)

    def test_question_retains_partial_work_without_claiming_verification(self):
        self.execution.agent_result={**outcome(),'outcome':'question','question':{'text':'Which format?','context':'Approved format only.'}}
        a=self.run_attempt();self.assertEqual(a['result']['outcome'],'question')
        self.assertIsNone(a['result']['verification']);self.assertEqual(self.push.calls,[])
        self.assertIsNotNone(a['result']['manifest'])

    def test_api_version_gates_and_recovery_reads(self):
        from factory_runner.api import create_app
        client=ASGIClient(create_app(self.ledger,'x'*32,'test/fixture',7,{'test'},
                                    self.worker.dispatch,ready=lambda:True))
        headers={'Authorization':'Bearer '+'x'*32}
        def req(method,path,body=None):return client.request(method,path,json=body,headers=headers)
        self.assertEqual(req('PUT',f'/v2/attempts/{self.id}/reservation',{**self.p,'contract_version':99}).status_code,422)
        self.assertEqual(req('PUT',f'/v2/attempts/{self.id}/reservation',self.p).status_code,201)
        self.assertEqual(req('GET',f'/v2/attempts/{self.id}').status_code,200)
        self.assertEqual(req('GET','/v2/health').json()['execution_backend'],'docker-v1')
        start={'generation':1,'building':{'issue_number':1,'state':'Building',
                'source_digest':self.p['source']['source_digest'],'marker_comment_id':77}}
        self.assertEqual(req('POST',f'/v2/attempts/{self.id}/start',start).status_code,202)
        self.assertEqual(req('POST',f'/v2/attempts/{self.id}/recover-start',start).status_code,200)

    def test_missing_all_job_proof_and_forged_verification_cannot_release(self):
        a=self.run_attempt();r=a['result']
        release={'generation':1,'stopped_proof':r['stopped_proof'],'stopped_proofs':r['stopped_proofs'],
                 'publication':{'state':'Your QA','pr_number':3}}
        for kind,content,external in [('pr',{'body':'review'},{'number':3,'sha':r['pushed_sha']}),
                                      ('state',{'state':'Your QA'},{'state':'Your QA','issue_number':1})]:
            self.ledger.effect(self.id,kind,{'phase':'intent','content':content,'external':None})
            self.ledger.effect(self.id,kind,{'phase':'confirmed','content':content,'external':external})
        with self.assertRaises(Conflict):self.ledger.release(self.id,{**release,'stopped_proofs':r['stopped_proofs'][:1]})
        self.ledger.release(self.id,release)
        self.assertIsNone(self.ledger.slot()['attempt_id'])

    def test_flagged_is_additive_and_must_be_read_back_before_qa(self):
        from factory_runner.effects import WARNING
        base_task=self.root/'baseline';base_task.mkdir();(base_task/'tests').mkdir();(base_task/'tests/test_old.py').write_text('old\n')
        bundle,receipt=export_bundle(base_task)
        self.p['base_sha']=self.candidates.candidate(self.p['base_sha'],bundle,receipt,
            attempt='baseline-fixture',repository='test/fixture',issue=1,predecessor=None)['candidate_sha']
        self.github=GitHub(self.p);self.worker.github=self.github
        a=self.run_attempt();r=a['result'];self.assertTrue(r['flagged'])
        with self.assertRaises(Conflict):self.ledger.effect(self.id,'state',{'phase':'intent','content':{'state':'Your QA'},'external':None})
        content={'label':'Flagged','body':WARNING,'marker':r['verification']['verification_id']}
        self.ledger.effect(self.id,'flagged',{'phase':'intent','content':content,'external':None})
        self.ledger.effect(self.id,'flagged',{'phase':'unknown','content':content,'external':None})
        self.assertEqual(self.ledger.slot()['hold_reason'],'unknown effect: flagged')
        replay=self.ledger.effect(self.id,'flagged',{'phase':'intent','content':content,'external':None})
        self.assertEqual(next(e for e in replay['effects'] if e['kind']=='flagged')['status'],'unknown')
        self.ledger.effect(self.id,'flagged',{'phase':'confirmed','content':content,'external':{'issue_number':1,'label':'Flagged'}})
        self.assertIsNone(self.ledger.slot()['hold_reason'])
        self.ledger.effect(self.id,'state',{'phase':'intent','content':{'state':'Your QA'},'external':None})

    def test_question_answer_keeps_original_baseline_and_partial_fingerprint(self):
        from factory_runner.questions import question_body, answer_claim
        self.execution.agent_result={**outcome(),'outcome':'question','question':{'text':'Which format?','context':'Approved format only.'}}
        a=self.run_attempt();body=question_body(a)
        self.assertIn('factory:question:v3',body)
        for kind,content,external in [('comment',{'body':body},{'comment_id':80}),
                                      ('state',{'state':'Waiting for you'},{'state':'Waiting for you','issue_number':1})]:
            self.ledger.effect(self.id,kind,{'phase':'intent','content':content,'external':None})
            self.ledger.effect(self.id,kind,{'phase':'confirmed','content':content,'external':external})
        self.ledger.release(self.id,{'generation':1,'stopped_proof':a['result']['stopped_proof'],
            'stopped_proofs':a['result']['stopped_proofs'],'publication':{'state':'Waiting for you'}})
        question={'id':80,'body':body,'user':{'id':7},'created_at':'2026-11-29T12:00:00Z','updated_at':'2026-11-29T12:00:00Z'}
        answer={'id':90,'body':f'answer {self.id}-q1: Use JSON.\nscope: unchanged','user':{'id':7},
                'created_at':'2026-11-29T13:00:00Z','updated_at':'2026-11-29T13:00:00Z'}
        self.ledger.claim_answer(self.id,answer_claim(a,[question,answer],7))
        p=self.ledger.continuation_payload(self.id,'2026-11-29T14:00:00Z',101);next_id=attempt_uuid(p)
        self.ledger.reserve(next_id,p);self.ledger.accept(next_id,{'generation':2,'building':{'issue_number':1,'state':'Building',
            'source_digest':p['source']['source_digest'],'marker_comment_id':110}})
        self.worker.github=GitHub(p);self.execution.agent_result=outcome()
        self.worker.dispatch(next_id);self.worker.run(next_id)
        result=self.ledger.get(next_id)['result'];self.assertEqual(result['outcome'],'done')
        self.assertEqual(self.execution.inputs[1][0]['path'],'code.py')
        baseline=self.ledger.evidence_history('baseline','test/fixture:1:42')
        self.assertEqual(len(baseline),1);self.assertEqual(baseline[0]['body']['manifest'],[])

    def test_source_changed_after_verification_prevents_push(self):
        self.execution.on_suite=lambda:setattr(self.github,'valid',False)
        a=self.run_attempt();self.assertEqual(a['result']['outcome'],'stuck');self.assertEqual(self.push.calls,[])

    def test_cancel_before_launch_has_no_fabricated_stop_proof(self):
        self.ledger.reserve(self.id,self.p)
        self.ledger.accept(self.id,{'generation':1,'building':{'issue_number':1,'state':'Building',
            'source_digest':self.p['source']['source_digest'],'marker_comment_id':77}})
        self.worker.dispatch(self.id);self.ledger.cancel(self.id,{'reason':'closed','closure_reference':'issue:1:closed'})
        self.worker.run(self.id);a=self.ledger.get(self.id);r=a['result']
        self.assertTrue(r['not_dispatched']);self.assertEqual(r['stopped_proofs'],[]);self.assertIsNone(r['stopped_proof'])
        self.assertEqual(a['status'],'terminal');self.assertEqual(self.execution.inputs,[])
        content={'state':'Done'}
        self.ledger.effect(self.id,'closure_state',{'phase':'intent','content':content,'external':None})
        self.ledger.effect(self.id,'closure_state',{'phase':'confirmed','content':content,'external':{'state':'Done','issue_number':1}})
        self.ledger.release(self.id,{'generation':1,'stopped_proof':None,'stopped_proofs':[],'publication':{'state':'Done'}})
        self.assertEqual(self.ledger.get(self.id)['phase'],'released')

    def test_unsuccessful_agent_does_not_verify(self):
        original=self.execution.proof
        def unsuccessful(ref):
            proof=original(ref);proof['inspection']['exit_code']=1;return proof
        self.execution.proof=unsuccessful
        a=self.run_attempt();self.assertEqual(a['result']['outcome'],'stuck');self.assertEqual(self.push.calls,[])
        self.assertIsNone(a['result']['verification'])
