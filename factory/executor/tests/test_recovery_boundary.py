"""Private quiescence read remains available with ordinary admission closed."""
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
import uuid
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'runner/tests'))
from factory.executor.runtime import Runtime
from factory.executor.registry import Held
from factory.executor.registry import Registry


class RecoveryBoundary(unittest.TestCase):
    def setUp(self):
        temporary=tempfile.TemporaryDirectory();self.addCleanup(temporary.cleanup)
        self.registry=Registry(Path(temporary.name)/'state',str(uuid.uuid4()),'daemon','session')
        self.inventory={'ready':True};self.jobs=[]
        self.registry.all=lambda:self.jobs
        self.runtime=SimpleNamespace(registry=self.registry,jobs=SimpleNamespace(reconcile_all=lambda:self.inventory),ready=lambda:False)
        self.runtime.require_admission=lambda:Runtime.require_admission(self.runtime)
    def test_quiescence_is_independent_of_admission_and_contains_no_task_content(self):
        value=Runtime.recovery(self.runtime)
        self.assertTrue(value['quiescent'])
        self.assertEqual(set(value),{'deployment_id','daemon_id','daemon_session','inventory_verified','quiescent','known_job_count'})
        with self.assertRaises(Held):Runtime.readiness(self.runtime)
    def test_unknown_inventory_running_or_missing_proof_cannot_claim_quiescence(self):
        for job in ({'state':'running'},{'state':'unknown'},{'state':'stopped'},{'state':'stopped','stopped_proof':{'descendants_terminated':True},'output_hold':True}):
            self.jobs[:]=[job]
            self.assertFalse(Runtime.recovery(self.runtime)['quiescent'])
        self.jobs.clear();self.inventory['ready']=False
        self.assertFalse(Runtime.recovery(self.runtime)['quiescent'])
