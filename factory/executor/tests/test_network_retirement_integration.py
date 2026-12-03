"""Cleanup runs after output acknowledgement and can retry observation independently."""
from types import SimpleNamespace
import unittest
from unittest.mock import patch
import test_storage as fixture
from factory.executor.jobs import Jobs


class Retirement(unittest.TestCase):
    def setUp(self):
        f=fixture.StorageContracts('test_snapshot_is_stopped_only_and_preserves_original_source_identity')
        f.setUp();self.addCleanup(f.doCleanups);self.f=f
        f.prepare();job=f.stopped();artifact=f.storage.snapshot(job)
        self.job=f.registry.get(f.ref['job_id']);self.calls=[]
        def retire(job):self.calls.append('network');raise TimeoutError('cleanup acknowledgement lost')
        self.engine=SimpleNamespace(identity=lambda:('fixture-daemon','fixture-session'),storage=f.storage,
            inspect=lambda id:{'id':id,'execution':f.ref,'running':False},finalize_security=lambda job:None,
            finalize_output=lambda job:self.fail('existing immutable output must not be rewritten'),retire_network=retire)
        self.jobs=Jobs(f.registry,self.engine)

    def returned(self,*args):
        self.calls.append('workspace')
        with self.f.registry.transaction() as c:
            c.execute('INSERT INTO events(kind,identity,body) VALUES(?,?,?)',('workspace_returned',self.f.ref['job_id'],'{}'))

    def test_ack_keeps_valid_workspace_result_when_network_cleanup_is_pending(self):
        result=self.job['result'];artifact=self.f.registry.artifact(result['output_artifact_id'],self.f.ref)
        with patch('factory.executor.retention.return_workspace',self.returned):
            response=self.jobs.acknowledge_output(self.f.ref['job_id'],self.f.ref,result['output_artifact_id'],artifact['metadata']['bundle_sha256'])
        self.assertTrue(response['workspace_returned']);self.assertFalse(response['network_retired'])
        self.assertEqual(self.calls,['workspace','network'])
        self.assertEqual(self.f.registry.get(self.f.ref['job_id'])['stopped_proof'],self.job['stopped_proof'])

    def test_stopped_output_observation_only_attempts_cleanup_after_return(self):
        self.assertEqual(self.jobs._outputs(self.job),self.job);self.assertEqual(self.calls,[])
        self.returned()
        self.assertEqual(self.jobs._outputs(self.job),self.job)
        self.engine.retire_network=lambda job:self.calls.append('readback-completed') or True
        self.assertEqual(self.jobs._outputs(self.job),self.job)
        self.assertEqual(self.calls,['workspace','network','readback-completed'])
