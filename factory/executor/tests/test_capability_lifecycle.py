"""Real private capability files, fake provider and synthetic job proofs."""
from pathlib import Path
import json
import sys
import tempfile
import time
import unittest
import uuid
sys.path.insert(0,str(Path(__file__).resolve().parents[3]))
from factory.executor.capabilities import CapabilityStore,JobCapabilities
from factory.executor.registry import Registry,Held
from factory.executor.identity import configuration_hash
from factory.gateway.config import Config,Credentials
from factory.gateway.app import Gateway,Denied
from test_jobs import reference
import test_jobs as fixtures


class LifecycleContracts(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory();self.addCleanup(tmp.cleanup);self.root=Path(tmp.name)
        self.deployment=str(uuid.uuid4());self.now=time.time();self.mono=100.
        self.registry=Registry(self.root/'state',self.deployment,'daemon','session',clock=lambda:self.now,monotonic=lambda:self.mono)
        self.ref=reference(self.deployment)
        cfg={'image_id':'agent','policy_id':'reviewed','input_artifact_id':str(uuid.uuid4()),'workspace_id':str(uuid.uuid4()),'context_ref':'b'*64}
        deadline=self.now+100;self.ref['configuration_hash']=configuration_hash(self.ref,cfg,deadline)
        self.job=self.registry.register({'contract_version':1,'execution':self.ref,'configuration':cfg,'deadline':deadline})
        self.store=CapabilityStore(self.root/'caps',self.deployment,clock=lambda:self.now,monotonic=lambda:self.mono,boot_id=self.registry.boot_id)
        self.lifecycle=JobCapabilities(self.registry,self.store)
        self.gateway=Gateway(Config(self.deployment,self.root/'caps',self.root/'auth'),Credentials('synthetic-secret','synthetic-account'),
            clock=lambda:self.now,monotonic=lambda:self.mono,boot_id=self.registry.boot_id)
    def issue(self):return self.lifecycle.prepare(self.job,self.now+30)['FACTORY_JOB_CAPABILITY']
    def stopped(self):
        self.registry.transition(self.ref['job_id'],'created',container_id='a'*64)
        evidence=fixtures.JobContracts.proof(self,'a'*64);evidence.update(daemon_id='daemon',daemon_session='session')
        return self.registry.transition(self.ref['job_id'],'stopped',container_id='a'*64,proof=evidence)
    def test_issuance_is_stage_bound_once_only_and_never_in_public_job_or_events(self):
        token=self.issue();_,record=self.gateway.capability(token)
        self.assertEqual(record['deadline'],self.now+30)
        self.assertEqual(record['execution'],self.ref)
        self.assertNotIn(token,json.dumps(self.registry.get(self.ref['job_id'])))
        with self.registry.transaction() as db:rows=db.execute('SELECT body FROM events').fetchall()
        self.assertNotIn(token,repr(rows))
        reopened=JobCapabilities(self.registry,self.store)
        with self.assertRaises(ValueError):reopened.prepare(self.job,self.now+30)
    def test_stage_expiry_and_monotonic_original_budget_cannot_be_extended(self):
        token=self.issue();self.mono+=31
        with self.assertRaises(Denied):self.gateway.capability(token)
    def test_revocation_requires_stopped_proof_and_survives_repeated_recovery(self):
        token=self.issue()
        with self.assertRaises(Held):self.lifecycle.revoke_stopped(self.job)
        stopped=self.stopped();self.lifecycle.revoke_stopped(stopped)
        with self.assertRaises(Denied):self.gateway.capability(token)
        JobCapabilities(self.registry,self.store).revoke_stopped(stopped)
        with self.registry.transaction() as db:
            self.assertEqual(db.execute("SELECT count(*) FROM events WHERE kind='capability_retired'").fetchone()[0],1)
    def test_never_issued_job_retires_but_partial_index_is_not_ignored(self):
        stopped=self.stopped();self.lifecycle.revoke_stopped(stopped)
        (self.store.root/'jobs'/self.ref['job_id']).write_text('{')
        with self.assertRaises(ValueError):self.lifecycle.revoke_stopped(stopped)

    def test_stopped_recovery_cuts_off_an_already_open_gateway_stream(self):
        token=self.issue();lifecycle=self.lifecycle;stopped=self.stopped()
        class Reply:
            status=200;content_type='text/event-stream';closed=False
            def chunks(self):
                yield b'data: first\n\n'
                lifecycle.revoke_stopped(stopped)
                yield b'data: forbidden-after-stop\n\n'
            def close(self):self.closed=True
        reply=Reply()
        class Transport:
            def open(self,*args):return reply
        self.gateway.transport=Transport()
        body={'model':'gpt-6.1-sol','reasoning':{'effort':'low'},'input':[], 'stream':True,'store':False}
        stream=self.gateway.open('POST','/v1/responses',{'authorization':'Bearer '+token,'content-type':'application/json'},json.dumps(body).encode())
        delivered=[]
        with self.assertRaises(Denied):
            for chunk in stream.chunks():delivered.append(chunk)
        self.assertTrue(reply.closed);self.assertNotIn(b'forbidden-after-stop',b''.join(delivered))
