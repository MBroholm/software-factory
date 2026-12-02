"""A pre-create denial is not a stopped execution or permission to replay."""
import unittest
from types import MethodType
import test_jobs as fixtures
from factory.executor.engine import Engine as RealEngine
from factory.executor.registry import Held
from factory.executor.identity import canonical

class Prelaunch(unittest.TestCase):
    def setUp(self):
        f=fixtures.JobContracts();f.setUp();self.addCleanup(f.doCleanups);self.f=f
        f.engine.registry=f.registry;f.engine.not_started_proof=MethodType(RealEngine.not_started_proof,f.engine)

    def test_not_ready_does_not_consume_launch_claim(self):
        f=self.f;f.register();f.engine.ready=lambda:False
        with self.assertRaises(Held):f.jobs.start(f.ref['job_id'],f.ref['configuration_hash'])
        self.assertFalse(f.registry.get(f.ref['job_id'])['launch_claimed']);self.assertEqual(f.engine.calls,[])

    def test_definite_no_create_is_terminal_without_stopped_proof_or_relaunch(self):
        f=self.f;f.register()
        with f.registry.transaction() as db:
            job=f.registry._read(db,'jobs',f.ref['job_id']);job.update(state='unknown',launch_claimed=True)
            f.registry._write(db,'jobs',f.ref['job_id'],job,'unknown')
        result=f.jobs.observe(f.ref['job_id'])
        self.assertEqual(result['state'],'not_started');self.assertIsNone(result.get('stopped_proof'))
        self.assertFalse(f.registry.unresolved())
        self.assertEqual(f.jobs.start(f.ref['job_id'],f.ref['configuration_hash'])['state'],'not_started')
        self.assertEqual(f.engine.calls,[])

    def test_missing_container_after_create_intent_stays_unknown(self):
        f=self.f;f.register()
        with f.registry.transaction() as db:
            job=f.registry._read(db,'jobs',f.ref['job_id']);job.update(state='unknown',launch_claimed=True)
            f.registry._write(db,'jobs',f.ref['job_id'],job,'unknown')
            db.execute('INSERT INTO events(kind,identity,body) VALUES(?,?,?)',('launch_profile',f.ref['job_id'],canonical({'immutable_create_intent':True})))
        self.assertEqual(f.jobs.observe(f.ref['job_id'])['state'],'unknown');self.assertTrue(f.registry.unresolved())
