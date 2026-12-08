"""Direct runner-to-Docker job boundary with real registry and fake Engine.

These tests execute no task code and do not establish native container isolation.
"""
from contextlib import nullcontext
import copy
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace
import unittest
import uuid
from support import Clock
sys.path.insert(0,str(Path(__file__).resolve().parents[3]))
from factory.executor.registry import Registry, Held, Conflict
from factory.executor.jobs import Jobs
from factory.executor.tests import test_jobs as fixtures
from factory_runner.execution import LocalExecution, configuration_hash
from factory.executor.task_files import export_bundle


class DockerExecutionBoundary(unittest.TestCase):
    def setUp(self):
        temp=tempfile.TemporaryDirectory();self.addCleanup(temp.cleanup);self.root=Path(temp.name)
        self.clock=Clock();self.deployment=str(uuid.uuid4());self.ready=True
        self.registry=Registry(self.root/'jobs',self.deployment,'fixture-daemon','fixture-session',clock=self.clock)
        self.engine=fixtures.Engine();self.jobs=Jobs(self.registry,self.engine)
        def admit():
            if not self.ready or self.registry.unresolved():raise Held('execution unavailable')
        self.runtime=SimpleNamespace(registry=self.registry,jobs=self.jobs,require_admission=admit,
            transport=SimpleNamespace(bounded=lambda deadline:nullcontext()))
        self.client=LocalExecution(self.runtime,clock=self.clock)
        self.ref=fixtures.reference(self.deployment);self.deadline=self.clock()+1800
        self.config=dict(image_id='agent',policy_id='reviewed',input_artifact_id=str(uuid.uuid4()),
                         workspace_id=str(uuid.uuid4()),context_ref='a'*64)
        self.ref['configuration_hash']=configuration_hash(self.ref,self.config,self.deadline)

    def upload(self):
        task=self.root/'task';task.mkdir();(task/'code.py').write_text('fixture, not executed')
        self.bundle,self.receipt=export_bundle(task)
        return self.client.upload_input(self.ref,self.config['input_artifact_id'],self.bundle,self.receipt,deadline=self.deadline)

    def prepare(self):
        self.upload();return self.client.register(self.ref,self.config,deadline=self.deadline)

    def test_direct_full_input_start_status_and_original_deadline(self):
        self.assertEqual(self.prepare()['state'],'intent')
        self.assertEqual(self.registry.get(self.ref['job_id'])['deadline'],self.deadline)
        self.assertLessEqual(self.registry.get(self.ref['job_id'])['maximum_duration'],1790)
        self.assertEqual(self.client.start(self.ref,deadline=self.deadline)['state'],'running')
        self.client.start(self.ref,deadline=self.deadline)
        self.assertEqual(self.engine.calls,['create','start'])
        self.assertEqual(self.client.status(self.ref,deadline=self.deadline)['execution'],self.ref)

    def test_mutated_reference_deadline_and_general_command_are_refused(self):
        self.prepare()
        with self.assertRaises(ValueError):self.client.start(self.ref,deadline=self.deadline+1)
        other={**self.ref,'attempt_id':str(uuid.uuid4())}
        with self.assertRaises(ValueError):self.client.status(other,deadline=self.deadline)
        config={**self.config,'command':['sh']}
        ref={**self.ref,'configuration_hash':configuration_hash(self.ref,config,self.deadline)}
        with self.assertRaises((ValueError,Conflict)):self.client.register(ref,config,deadline=self.deadline)
        self.assertEqual(self.engine.calls,[])

    def test_readiness_loss_blocks_launch_but_not_status(self):
        self.prepare();self.ready=False
        self.assertEqual(self.client.status(self.ref,deadline=self.deadline)['state'],'intent')
        with self.assertRaises(Held):self.client.start(self.ref,deadline=self.deadline)
        self.assertEqual(self.engine.calls,[])

    def test_foreign_deployment_cannot_stage_input(self):
        self.ref['deployment_id']=str(uuid.uuid4())
        with self.assertRaises(ValueError):self.upload()
        self.assertFalse(self.registry.all())

    def test_unknown_docker_start_is_inspected_without_duplicate_launch(self):
        self.prepare();self.engine.fail='start'
        self.assertEqual(self.client.start(self.ref,deadline=self.deadline)['state'],'unknown')
        restarted=LocalExecution(self.runtime,clock=self.clock)
        self.assertEqual(restarted.status(self.ref,deadline=self.deadline)['state'],'running')
        restarted.start(self.ref,deadline=self.deadline)
        self.assertEqual(self.engine.calls,['create','start'])

    def test_stopped_output_is_bound_to_exact_job_and_content(self):
        self.prepare();status=self.client.start(self.ref,deadline=self.deadline);id=status['container_id']
        case=fixtures.JobContracts();case.ref=self.ref;proof=case.proof(id)
        self.engine.containers[id].update(running=False,proof=proof)
        self.assertEqual(self.client.status(self.ref,deadline=self.deadline)['state'],'stopped')
        output=self.registry.publish_output(self.ref['job_id'],self.bundle,self.receipt)
        artifact=output['metadata']['artifact_id']
        self.assertEqual(self.client.download_output(self.ref,artifact,self.receipt,deadline=self.deadline),self.bundle)
        with self.assertRaises(ValueError):self.client.download_output(self.ref,artifact,{**self.receipt,'bundle_sha256':'0'*64},deadline=self.deadline)

    def test_expired_recovery_budget_prevents_calls_without_changing_deadline(self):
        import time
        self.prepare()
        with self.client.bounded(time.monotonic()-1):
            with self.assertRaises(ValueError):self.client.status(self.ref,deadline=self.deadline)
        self.assertEqual(self.registry.get(self.ref['job_id'])['deadline'],self.deadline)

    def test_corrupt_input_does_not_create_a_job(self):
        self.upload()
        with self.assertRaises(ValueError):
            self.client.upload_input(self.ref,self.config['input_artifact_id'],self.bundle+b'overflow',self.receipt,deadline=self.deadline)
        self.assertEqual(self.registry.all(),[])


if __name__=='__main__':unittest.main()
