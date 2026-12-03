"""Evidence validation only; these tests do not establish host isolation."""
import copy
import tempfile
from pathlib import Path
import sys
from types import SimpleNamespace
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[3]))
from factory.executor.preflight import CHECKS,Preflight,package_identity


class AdmissionEvidence(unittest.TestCase):
    def setUp(self):
        self.config={k:k for k in ('deployment_id','daemon_id','daemon_session',
            'engine_socket','storage_root','gateway_container_id','gateway_port',
            'profiles','launch_policies')}
        temporary=tempfile.TemporaryDirectory();self.addCleanup(temporary.cleanup)
        self.config['storage_root']=temporary.name
        self.engine=SimpleNamespace(registry=SimpleNamespace(boot_id='boot'),identity=lambda:None)
        self.evidence={'version':1,'collection_id':'fixture-collection','package_hash':package_identity(self.config),
            'boot_id':'boot','checked_at':100,'expires_at':200,
            'checks':{k:{'passed':True,'receipt_hash':'a'*64} for k in CHECKS}}
        self.collection={'id':'fixture-collection','state':'confirmed','started_at':90,'boot_id':'boot',
            'package_hash':package_identity(self.config),'receipt_hashes':{k:'a'*64 for k in CHECKS}}
        self.gate=Preflight(self.config,self.engine,lambda:self.evidence,clock=lambda:150,collection_reader=lambda:self.collection)

    def test_complete_current_evidence(self):self.assertTrue(self.gate.check())

    def qualified(self):
        import uuid
        from factory.executor.registry import Registry
        from factory.executor.readiness import qualify
        self.now=150
        tmp=tempfile.TemporaryDirectory();self.addCleanup(tmp.cleanup)
        registry=Registry(Path(tmp.name)/'state',str(uuid.uuid4()),'daemon','session',clock=lambda:self.now,boot_id='boot')
        self.engine.registry=registry;self.config['deployment_id']=registry.deployment_id
        self.config['admission_enabled']=False
        self.evidence['package_hash']=self.collection['package_hash']=package_identity(self.config)
        self.gate.clock=lambda:self.now
        runtime=SimpleNamespace(config=self.config,registry=registry,preflight=self.gate,
            jobs=SimpleNamespace(reconcile_all=lambda:{'ready':True}))
        qualify(runtime)
        return runtime

    def test_owner_qualification_retains_timestamps_but_allows_same_boot_package(self):
        self.qualified();original=copy.deepcopy(self.evidence);self.now=10000
        self.assertTrue(self.gate.check());self.assertEqual(original,self.evidence)
        from factory.executor.registry import Held
        with self.assertRaises(Held):self.gate.check(require_fresh=True)
        self.evidence['checks']['kernel_quota']['receipt_hash']='b'*64
        self.assertFalse(self.gate.ready())

    def test_qualification_cannot_accept_expired_evidence_or_open_admission(self):
        from factory.executor.readiness import qualify
        from factory.executor.registry import Held
        runtime=self.qualified();self.now=10000
        with self.assertRaises(Held):qualify(runtime)
        self.config['admission_enabled']=True
        with self.assertRaises(Held):qualify(runtime)

    def test_qualified_package_still_rejects_reboot_daemon_gateway_and_profile_changes(self):
        self.qualified();self.now=10000
        self.engine.registry.boot_id='changed';self.assertFalse(self.gate.ready())
        self.engine.registry.boot_id='boot';self.assertTrue(self.gate.check())
        self.engine.network=SimpleNamespace(verify_gateway=lambda id:False)
        self.assertFalse(self.gate.ready());del self.engine.network
        self.config['profiles']='changed';self.assertFalse(self.gate.ready())

    def test_every_check_is_required_and_only_positive_boolean_passes(self):
        original=copy.deepcopy(self.evidence)
        for key in CHECKS:
            for value in (None,False,1,'true'):
                self.evidence=copy.deepcopy(original)
                if value is None:del self.evidence['checks'][key]
                else:self.evidence['checks'][key]['passed']=value
                self.assertFalse(self.gate.ready(),(key,value))

    def test_expiry_clock_and_identity_changes_close_admission(self):
        for field,value in (('checked_at',151),('expires_at',150),
                ('expires_at',401),('checked_at',float('nan')),
                ('boot_id','reboot'),('package_hash','b'*64),('version',True)):
            old=copy.deepcopy(self.evidence);self.evidence[field]=value
            self.assertFalse(self.gate.ready(),field);self.evidence=old
        self.config['profiles']='changed';self.assertFalse(self.gate.ready())

    def test_missing_evidence_and_live_identity_loss_close_admission(self):
        self.evidence=None;self.assertFalse(self.gate.ready())
        def unavailable():raise OSError('daemon unavailable')
        self.engine.identity=unavailable;self.assertFalse(self.gate.ready())

    def test_gateway_loss_or_replacement_closes_even_fresh_evidence(self):
        self.engine.network=SimpleNamespace(verify_gateway=lambda id:id==self.config['gateway_container_id'])
        self.assertTrue(self.gate.check())
        self.engine.network.verify_gateway=lambda id:False
        self.assertFalse(self.gate.ready())
