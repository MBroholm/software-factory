"""Controller restart/all-job proof recovery; fake executor, no task execution."""
import copy
from contextlib import nullcontext
from pathlib import Path
import tempfile
import unittest
import uuid
from support import payload,Clock
from factory_runner.contracts import attempt_uuid
from factory_runner.ledger import Ledger,Conflict
from factory_runner.services import DockerServices,Dispatch
from factory_runner.reconciler import Reconciler


class Client:
    def __init__(self):self.values={};self.calls=[]
    def bounded(self,deadline):return nullcontext()
    def status(self,ref,*,deadline):
        self.calls.append(('status',ref['job_id']));return copy.deepcopy(self.values[ref['job_id']])
    def stop(self,ref,reason,*,deadline):self.calls.append(('stop',ref['job_id']));return self.status(ref,deadline=deadline)


class DockerRecovery(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory();self.addCleanup(tmp.cleanup);self.clock=Clock();self.ledger=Ledger(Path(tmp.name)/'ledger',self.clock)
        self.p=payload();self.p['contract_version']=2;self.id=attempt_uuid(self.p)
        self.ledger.reserve(self.id,self.p);self.ledger.accept(self.id,{'generation':1,'building':{'issue_number':1,'state':'Building','source_digest':self.p['source']['source_digest'],'marker_comment_id':77}})
        self.client=Client();self.live=False;self.services=DockerServices(self.ledger,self.client,active=lambda id:self.live)
        self.reconciler=Reconciler(self.ledger,self.services)
    def register(self,stage='agent'):
        if self.ledger.get(self.id)['status']=='accepted':self.ledger.claim_dispatch(self.id);self.ledger.claim_worker(self.id)
        ref={'job_id':str(uuid.uuid4()),'attempt_id':self.id,'deployment_id':str(uuid.uuid4()),'generation':1,'stage':stage,'configuration_hash':'a'*64}
        # Same deployment for all jobs of an attempt.
        refs=self.ledger.get(self.id)['executions']
        if refs:ref['deployment_id']=refs[0]['deployment_id']
        self.ledger.phase(self.id,'agent_running' if stage=='agent' else 'verifying',execution=ref)
        self.client.values[ref['job_id']]={'execution':ref,'state':'running'}
        return ref
    def stopped(self,ref,abnormal=False):
        proof={'backend':'docker-v1','execution':ref,'daemon_id':'fixture','daemon_session':'fixture', 'container_id':'b'*64,
            'descendants_terminated':True,'inspection':{'sha256':'c'*64,'running':False,'finished_at':'2026-11-30T00:00:00Z','exit_code':137 if abnormal else 0,'oom_killed':abnormal},'evidence_path':'abnormal' if abnormal else 'normal'}
        receipt={'job_id':ref['job_id'],'configuration_hash':ref['configuration_hash'],'sha256':'d'*64}
        if abnormal:receipt.update(container_id='b'*64,inspection_hash='c'*64,namespace_terminated=True)
        else:receipt.update(descendants_terminated=True)
        proof['executor_recovery_receipt' if abnormal else 'supervisor_receipt']=receipt
        self.client.values[ref['job_id']]={'execution':ref,'state':'stopped','stopped_proof':proof}
        return proof
    def test_restart_collects_all_job_proofs_and_never_certifies_success(self):
        agent=self.register();verifier=self.register('verification');self.stopped(agent);self.stopped(verifier,True)
        self.assertTrue(self.reconciler.reconcile(self.id))
        result=self.ledger.get(self.id)['result']
        self.assertEqual(result['outcome'],'stuck');self.assertEqual(len(result['stopped_proofs']),2)
        self.assertNotIn('unit_name',result['stopped_proof']);self.assertIsNone(result['pushed_sha'])
        calls=list(self.client.calls);self.assertTrue(self.reconciler.reconcile(self.id));self.assertEqual(calls,self.client.calls)
    def test_missing_or_foreign_proof_retains_hold_and_does_not_finish(self):
        ref=self.register();self.client.values[ref['job_id']].update(state='stopped',stopped_proof=None)
        self.assertFalse(self.reconciler.reconcile(self.id));self.assertIsNone(self.ledger.get(self.id)['result'])
        proof=self.stopped(ref);proof['execution']={**ref,'configuration_hash':'f'*64}
        self.assertFalse(self.reconciler.reconcile(self.id));self.assertIsNone(self.ledger.get(self.id)['result'])
    def test_live_worker_is_not_replaced_between_agent_and_verifier(self):
        self.live=True;ref=self.register();self.stopped(ref)
        self.assertTrue(self.reconciler.reconcile(self.id));self.assertIsNone(self.ledger.get(self.id)['result'])
    def test_cancellation_requests_exact_stop_and_preserves_incomplete_ownership(self):
        self.live=True;ref=self.register();self.ledger.cancel(self.id,{'reason':'closed','closure_reference':'issue:1:closed'})
        self.assertFalse(self.reconciler.reconcile(self.id));self.assertIn(('stop',ref['job_id']),self.client.calls)
        self.stopped(ref);self.live=False;self.assertTrue(self.reconciler.reconcile(self.id));self.assertTrue(self.ledger.get(self.id)['result']['cancelled'])
    def test_cancelled_unclaimed_attempt_uses_typed_not_dispatched_without_host_fields(self):
        self.ledger.cancel(self.id,{'reason':'closed','closure_reference':'issue:1:closed'})
        self.assertTrue(self.reconciler.reconcile(self.id));r=self.ledger.get(self.id)['result']
        self.assertTrue(r['not_dispatched']);self.assertEqual(r['stopped_proofs'],[]);self.assertIsNone(r['stopped_proof'])
    def test_dispatch_claim_is_once_only_and_scheduling_is_separate(self):
        ledger=self.ledger;calls=[]
        class Worker:
            def dispatch(self,id):ledger.claim_dispatch(id)
            def run(self,id):calls.append(id)
        queued=[]
        dispatch=Dispatch(Worker(),submit=lambda fn,id:queued.append((fn,id)))
        dispatch.dispatch(self.id);self.assertTrue(dispatch.active(self.id));self.assertEqual(calls,[])
        with self.assertRaises(Conflict):dispatch.dispatch(self.id)
        fn,id=queued.pop();fn(id);self.assertEqual(calls,[self.id]);self.assertFalse(dispatch.active(self.id))

    def test_late_all_job_proof_appends_recovery_without_changing_stuck_outcome(self):
        from factory_runner.results import build_result,stuck
        ref=self.register()
        result=build_result(stuck('Interrupted'),self.id,None,None,None,[],False,False,None,source=self.p['source'])
        self.ledger.finish(self.id,result);self.ledger.hold(self.id,'factory execution ownership or stopped proof unknown')
        self.stopped(ref,True);self.assertTrue(self.reconciler.reconcile(self.id))
        recovered=self.ledger.get(self.id)['result'];self.assertEqual(recovered['outcome'],'stuck')
        self.assertIsNone(recovered['verification']);self.assertIsNone(recovered['pushed_sha'])
        self.assertEqual(len(self.ledger.evidence_history('stop_recovery',self.id)),1)
        self.assertTrue(self.reconciler.reconcile(self.id));self.assertEqual(len(self.ledger.evidence_history('stop_recovery',self.id)),1)
    def test_unknown_effect_hold_is_not_cleared_by_valid_stop_proof(self):
        ref=self.register();self.stopped(ref);self.ledger.hold(self.id,'unknown effect: push')
        self.assertFalse(self.reconciler.reconcile(self.id));self.assertEqual(self.ledger.slot()['hold_reason'],'unknown effect: push')

    def test_terminal_result_docker_hold_requires_original_job_readback(self):
        ref=self.register();self.stopped(ref)
        self.assertTrue(self.reconciler.reconcile(self.id))
        original=copy.deepcopy(self.ledger.get(self.id)['result'])
        self.ledger.hold(self.id,'Docker reconciliation: exact ownership/termination unresolved')
        self.client.values[ref['job_id']]['stopped_proof']=None
        self.assertFalse(self.reconciler.reconcile(self.id))
        self.assertIsNotNone(self.ledger.slot()['hold_reason'])
        self.stopped(ref)
        self.assertTrue(self.reconciler.reconcile(self.id))
        self.assertIsNone(self.ledger.slot()['hold_reason'])
        self.assertEqual(self.ledger.get(self.id)['result'],original)

    def test_terminal_result_unknown_effect_hold_survives_stop_readback(self):
        ref=self.register();self.stopped(ref)
        self.assertTrue(self.reconciler.reconcile(self.id))
        self.ledger.hold(self.id,'unknown effect: push')
        self.assertFalse(self.reconciler.reconcile(self.id))
        self.assertEqual(self.ledger.slot()['hold_reason'],'unknown effect: push')

    def test_factory_runner_graph_starts_paused_and_has_no_host_coding_adapter(self):
        from types import SimpleNamespace
        from support import ASGIClient
        from test_verification import policy
        from factory_runner.verification import Policy
        from factory_runner.worker import Runner
        from factory_runner.codex import DockerCodex
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder);path=root/'policy.json';path.write_text(__import__('json').dumps(policy()));path.chmod(0o600)
            credentials={}
            for role in ('orchestrator_bearer','github_orchestrator','github_git'):
                value=root/role;value.write_text(role+'x'*40);value.chmod(0o600);credentials[role]=value
            cfg=SimpleNamespace(paths={'ledger':root/'db','policy':path,'work':root/'work','candidates':root/'candidates'},
                repository='test/fixture',owner_id=7,target_kind='isolated-test',deployment_id=str(uuid.uuid4()),
                policy_hash=Policy.from_mapping(policy()).policy_hash,execution_config='/run/factory-execution/executor.json',credentials=credentials)
            runner=Runner(cfg,github=object(),transport=object(),client=self.client,candidates=object(),ready=lambda:True,submit=lambda *a:None)
            self.addCleanup(runner.close);self.assertIsInstance(runner.execution,DockerCodex)
            with self.assertRaises(Conflict):Runner(cfg,github=object(),transport=object(),client=self.client,candidates=object(),submit=lambda *a:None)
            response=ASGIClient(runner.app).request('GET','/v2/health',headers={'Authorization':'Bearer '+credentials['orchestrator_bearer'].read_text()})
            self.assertEqual(response.status_code,503)
            self.assertFalse(hasattr(runner.execution,'run'))
