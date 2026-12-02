"""Private quiescence read remains available with ordinary admission closed."""
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
import uuid
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'runner/tests'))
from factory.executor.api import create_app
from factory.executor.registry import Registry
from factory.runner.tests.support import ASGIClient


class RecoveryBoundary(unittest.TestCase):
    def setUp(self):
        temporary=tempfile.TemporaryDirectory();self.addCleanup(temporary.cleanup)
        self.registry=Registry(Path(temporary.name)/'state',str(uuid.uuid4()),'daemon','session')
        self.inventory={'ready':True};self.jobs=[]
        self.registry.all=lambda:self.jobs
        app=create_app(self.registry,SimpleNamespace(reconcile_all=lambda:self.inventory),'x'*32,ready=lambda:False)
        self.client=ASGIClient(app);self.headers={'Authorization':'Bearer '+'x'*32}
    def test_quiescence_is_independent_of_admission_and_contains_no_task_content(self):
        value=self.client.request('GET','/v1/recovery',headers=self.headers)
        self.assertEqual(value.status_code,200);self.assertTrue(value.json()['quiescent'])
        self.assertEqual(set(value.json()),{'deployment_id','daemon_id','daemon_session','inventory_verified','quiescent','known_job_count'})
        self.assertEqual(self.client.request('GET','/v1/readiness',headers=self.headers).status_code,409)
    def test_unknown_inventory_running_or_missing_proof_cannot_claim_quiescence(self):
        for job in ({'state':'running'},{'state':'unknown'},{'state':'stopped'},{'state':'stopped','stopped_proof':{'descendants_terminated':True},'output_hold':True}):
            self.jobs[:]=[job]
            self.assertFalse(self.client.request('GET','/v1/recovery',headers=self.headers).json()['quiescent'])
        self.jobs.clear();self.inventory['ready']=False
        self.assertFalse(self.client.request('GET','/v1/recovery',headers=self.headers).json()['quiescent'])
