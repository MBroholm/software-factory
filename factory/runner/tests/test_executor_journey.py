"""Full runner/worker/local Docker/storage graph with a synthetic Engine only."""
import copy
import json
from pathlib import Path
import sys
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[3]))
import test_worker as journey
from factory.executor.registry import Registry
from factory.executor.jobs import Jobs
from factory.executor.storage import Storage
from factory.executor.identity import digest
from factory_runner.execution import LocalExecution,StageExecution
from factory_runner.codex import DockerCodex
from support import outcome


class ExecutorJourney(unittest.TestCase):
    def setUp(self):
        # Capacity is a synthetic dependency here, just like the quota adapter.
        # Do not require the verifier's bounded /tmp to expose host free space.
        from types import SimpleNamespace
        from unittest.mock import patch
        capacity=patch('os.statvfs',return_value=SimpleNamespace(f_bavail=4*1024**3,f_frsize=1))
        capacity.start();self.addCleanup(capacity.stop)
        f=journey.FactoryJourney('test_verified_exact_candidate_and_positive_runner_counts');f.setUp();self.addCleanup(f.doCleanups);self.f=f
        registry=Registry(f.root/'executor',f.execution.deployment,'fixture','session',clock=f.clock)
        storage_root=f.root/'storage';storage_root.mkdir(mode=0o700)
        class Quotas:
            def allocate(self,job,limit):
                workspace=job['registration']['configuration']['workspace_id']
                (storage_root/registry.deployment_id/workspace).mkdir(mode=0o700,parents=True)
                return {'workspace_id':workspace,'job_id':job['execution']['job_id'],'bytes':limit,'enforced':True,'receipt_hash':'a'*64}
        def resolve(job,profile,context):
            resolved={'command':['/usr/local/bin/python'],'environment':{}}
            if job['execution']['stage']=='verification':
                suite=context['suite'];resolved['suite_metadata']={'argv':suite['argv'],'cwd':suite['cwd'],'image':suite['image']}
            return resolved
        storage=Storage(registry,storage_root,Quotas(),resolve_context=resolve,payload_owner=lambda p:None,
            network_policy=lambda job:{'version':1,'gateway_ipv4':'172.31.2.3','gateway_port':8080},
            capability_context=lambda job,deadline:{'FACTORY_JOB_CAPABILITY':'a'*43})
        fixture=self
        class Engine:
            def __init__(self):self.containers={};self.launches=[]
            def identity(self):return ('fixture','session')
            def create(self,job):
                limits=f.policy.data['limits'];stage=job['execution']['stage']
                image=f.policy.data['agent_image'] if stage=='agent' else f.policy.data['suites'][0]['image']
                profile={**{k:limits[k] for k in ('cpu','memory_mb','pids','scratch_bytes','output_bytes')},'task_bytes':1048576,
                    'image':image,'stage':stage,'policy_id':job['registration']['configuration']['policy_id']}
                storage.prepare(job,profile)
                id=digest(job['execution']);self.containers[id]={'id':id,'execution':job['execution'],'running':False,'started':False}
                self.launches.append(job['execution']);return id
            def start(self,id):
                value=self.containers[id];job=registry.get(value['execution']['job_id']);root=storage.workspace(job)
                stage=job['execution']['stage']
                if stage=='agent':
                    (root/'task/code.py').write_text('print(1)\n');(root/'output/agent-result.json').write_text(json.dumps(fixture.agent_result))
                else:(root/'output/results.json').write_text(json.dumps({'version':1,'events':f.execution.report_events}))
                abnormal=fixture.abnormal and stage=='verification';proof=f.execution.proof(job['execution'])
                proof['container_id']=id
                if abnormal:
                    proof.update(evidence_path='abnormal');proof['inspection'].update(exit_code=137,oom_killed=True)
                    proof.pop('supervisor_receipt');proof['executor_recovery_receipt']={'job_id':job['execution']['job_id'],
                        'configuration_hash':job['execution']['configuration_hash'],'container_id':id,
                        'inspection_hash':proof['inspection']['sha256'],'namespace_terminated':True,'sha256':'b'*64}
                else:
                    control=json.loads((root/'control/job.json').read_text())
                    receipt={'context_hash':digest(control),'exit_code':0,'payload_exit_code':0,'started_at':f.clock(),
                        'finished_at':f.clock(),'reason':'completed','output_sha256':'c'*64}
                    path=root/'receipts/supervisor.json';path.write_text(json.dumps(receipt));path.chmod(0o600)
                value.update(started=True,proof=proof)
            def discover(self,ref):return [copy.deepcopy(v) for v in self.containers.values() if v['execution']==ref]
            def inspect(self,id):return copy.deepcopy(self.containers[id])
            def stopped_proof(self,job,inspection):return inspection['proof']
            def finalize_output(self,job):storage.snapshot(job)
        self.agent_result=outcome();self.abnormal=False;self.engine=Engine();jobs=Jobs(registry,self.engine)
        from types import SimpleNamespace
        runtime=SimpleNamespace(registry=registry,jobs=jobs,require_admission=lambda:None)
        client=LocalExecution(runtime,clock=f.clock)
        execution=DockerCodex(StageExecution(client,f.ledger,f.candidates,f.policy,registry.deployment_id,sleep=lambda n:None))
        f.worker.execution=execution;f.verifier.executor=execution
    def test_real_adapter_graph_verifies_exact_stopped_snapshot_before_push(self):
        result=self.f.run_attempt()['result']
        self.assertEqual(result['outcome'],'done');self.assertEqual(len(self.engine.launches),2)
        self.assertEqual(result['runner_checks']['suites'][0]['counts']['passed'],2)
        self.assertEqual(len(result['stopped_proofs']),2);self.assertEqual(self.f.push.calls,[result['pushed_sha']])
    def test_abnormal_verifier_without_supervisor_receipt_is_stuck_never_pushed(self):
        self.abnormal=True;result=self.f.run_attempt()['result']
        self.assertEqual(result['outcome'],'stuck');self.assertEqual(self.f.push.calls,[])
        self.assertEqual(len(result['stopped_proofs']),2)
        self.assertEqual(result['stopped_proofs'][-1]['evidence_path'],'abnormal')

    def test_question_keeps_partial_files_without_verification_or_push(self):
        self.agent_result={**outcome('question'),'question':{'text':'Which format?','context':'Approved format only.'}}
        attempt=self.f.run_attempt();result=attempt['result']
        self.assertEqual(result['outcome'],'question')
        self.assertEqual(len(self.engine.launches),1)
        self.assertEqual(self.f.push.calls,[])
        self.assertIsNotNone(result['manifest'])
        self.assertIsNone(result.get('runner_checks'))

    def test_failed_real_report_blocks_push_despite_agent_done_claim(self):
        self.f.execution.report_events=[{'id':'test.failure','outcome':'failed'}]
        result=self.f.run_attempt()['result']
        self.assertEqual(result['outcome'],'stuck')
        self.assertEqual(self.f.push.calls,[])
        self.assertEqual(len(self.engine.launches),2)
