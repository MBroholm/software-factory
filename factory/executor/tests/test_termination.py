"""Independent cgroup termination receipts; synthetic kernel reader only."""
from pathlib import Path
import sys
import tempfile
import time
import unittest
import uuid
sys.path.insert(0,str(Path(__file__).resolve().parents[3]))
from factory.executor.termination import CgroupProbe
from factory.executor.registry import Registry,Held
from factory.executor.identity import configuration_hash
from test_jobs import reference


class Handle:
    def __init__(self):self.populated=1;self.missing=False;self.closed=False
    def read(self):
        if self.missing:raise OSError('removed hierarchy is not evidence')
        return {'populated':self.populated,'raw_sha256':'e'*64}
    def close(self):self.closed=True


class Reader:
    def __init__(self):self.handle=Handle()
    def capture(self,pid,container):
        return {'pid':pid,'start_ticks':123,'cgroup_path':'fixture/docker-'+container+'.scope',
                'cgroup_device':1,'cgroup_inode':2,'events_inode':3},self.handle


class TerminationContracts(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.root=Path(self.tmp.name)
        self.deployment=str(uuid.uuid4());self.registry=Registry(self.root/'state',self.deployment,'fixture-daemon','fixture-session')
        self.ref=reference(self.deployment);config={'image_id':'agent','policy_id':'reviewed','input_artifact_id':str(uuid.uuid4()),
            'workspace_id':str(uuid.uuid4()),'context_ref':'a'*64};deadline=time.time()+100
        self.ref['configuration_hash']=configuration_hash(self.ref,config,deadline)
        self.job=self.registry.register({'contract_version':1,'execution':self.ref,'configuration':config,'deadline':deadline})
        self.job=self.registry.transition(self.ref['job_id'],'created',container_id='d'*64)
        self.reader=Reader();self.probe=CgroupProbe(self.registry,reader=self.reader);self.addCleanup(self.probe.close)
        self.live={'id':'d'*64,'execution':self.ref,'running':True,'raw':{'State':{'Pid':42}}}
        self.dead={**self.live,'running':False,'raw':{'State':{'Pid':0}}}
    def test_capture_binds_kernel_scope_to_exact_registered_container_and_job(self):
        receipt=self.probe.capture(self.job,self.live)
        self.assertTrue(receipt['namespace_held']);self.assertEqual(receipt['container_id'],'d'*64)
        wrong={**self.live,'id':'f'*64}
        with self.assertRaises(Held):self.probe.capture(self.job,wrong)
    def test_parent_exit_or_missing_cgroup_never_proves_descendant_termination(self):
        self.probe.capture(self.job,self.live)
        self.assertIsNone(self.probe.terminated(self.job,self.dead))
        self.reader.handle.missing=True;time.sleep(.05)
        self.assertIsNone(self.probe.terminated(self.job,self.dead))
    def test_observed_empty_hierarchy_produces_durable_independent_receipt(self):
        self.probe.capture(self.job,self.live);self.reader.handle.populated=0
        end=time.monotonic()+1
        while self.probe.terminated(self.job,self.dead) is None and time.monotonic()<end:time.sleep(.01)
        receipt=self.probe.terminated(self.job,self.dead)
        self.assertTrue(receipt['namespace_terminated']);self.assertEqual(receipt['configuration_hash'],self.ref['configuration_hash'])
        self.probe.close();reopened=CgroupProbe(self.registry,reader=Reader());self.addCleanup(reopened.close)
        self.assertEqual(reopened.terminated(self.job,self.dead),receipt)
        self.assertIsNone(reopened.terminated(self.job,self.live))


if __name__=='__main__':unittest.main()
