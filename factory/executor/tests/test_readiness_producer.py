"""Synthetic protected receipt aggregation; no native isolation is asserted here."""
import copy
import hashlib
import json
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch
import uuid
sys.path.insert(0,str(Path(__file__).resolve().parents[3]))
from factory.executor.identity import digest
from factory.executor.preflight import CHECKS,Preflight,package_identity
from factory.executor.readiness import ReadinessProducer,OBSERVATIONS,DENIALS
from factory.executor.registry import Registry,Held

class ReadinessProduction(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory();self.addCleanup(tmp.cleanup);self.root=Path(tmp.name)
        self.now=150.;self.mono=50.;self.receipts=self.root/'native';self.receipts.mkdir(mode=0o700)
        self.storage=self.root/'tasks';self.storage.mkdir(mode=0o700)
        self.registry=Registry(self.root/'state',str(uuid.uuid4()),'daemon','session',clock=lambda:self.now,boot_id='boot')
        self.config={k:k for k in ('deployment_id','daemon_id','daemon_session','engine_socket','gateway_container_id','gateway_port')}
        self.config.update(deployment_id=self.registry.deployment_id,state_root=str(self.registry.root),storage_root=str(self.storage),
            preflight_file=str(self.registry.root/'readiness.json'),preflight_receipt_root=str(self.receipts),
            profiles={'agent':{'image':'reviewed-agent','pids':32}},launch_policies={'fixed':'policy'})
        self.engine=SimpleNamespace(registry=self.registry,identity=lambda:('daemon','session'))
        raw=self.receipts/'raw.bin';raw.write_bytes(b'reviewed synthetic native evidence');raw.chmod(0o600)
        self.collection_id=str(uuid.uuid4())
        self.artifacts={'raw.bin':hashlib.sha256(raw.read_bytes()).hexdigest()};self.values={}
        for check in CHECKS:
            if check=='kernel_quota':observed={'denial':'EDQUOT','limit_bytes':1024,'written_bytes':900}
            elif check=='inspected_profiles':observed={'profile_hashes':{k:digest(v) for k,v in self.config['profiles'].items()}}
            elif check=='agent_network_deny':observed={name:True for name in DENIALS}
            else:observed=copy.deepcopy(OBSERVATIONS[check])
            self.values[check]={'version':1,'collection_id':self.collection_id,'check':check,'package_hash':package_identity(self.config),'boot_id':'boot',
                'checked_at':100,'expires_at':200,'observations':observed,'artifacts':self.artifacts}
            self.write(check)
        with self.registry.transaction() as connection:
            connection.execute('INSERT INTO events(kind,identity,body) VALUES(?,?,?)',('native_readiness_collection_intent',self.registry.deployment_id,json.dumps({'id':self.collection_id,'package_hash':package_identity(self.config),'boot_id':'boot','started_at':90})))
            connection.execute('INSERT INTO events(kind,identity,body) VALUES(?,?,?)',('native_readiness_collection_confirmed',self.collection_id,json.dumps({'receipt_hashes':{k:digest(v) for k,v in self.values.items()}})))
        self.producer=ReadinessProducer(self.config,self.engine,clock=lambda:self.now,monotonic=lambda:self.mono)
    def write(self,check):
        p=self.receipts/(check+'.json');p.write_text(json.dumps(self.values[check]));p.chmod(0o600)
    def gate(self):return Preflight(self.config,self.engine,lambda:json.loads(Path(self.config['preflight_file']).read_text()),clock=lambda:self.now)
    def test_complete_native_receipts_produce_private_current_consumer_evidence(self):
        result=self.producer.refresh();self.assertTrue(self.gate().check())
        self.assertEqual(set(result['checks']),CHECKS)
        self.assertEqual(Path(self.config['preflight_file']).stat().st_mode&0o077,0)
        self.assertNotIn(str(self.receipts),json.dumps(result))
    def test_refresh_never_renews_old_observation_lifetime(self):
        self.producer.refresh();self.now=180;self.mono=80
        result=self.producer.refresh();self.assertEqual((result['checked_at'],result['expires_at']),(100,200))
        self.now=200;self.mono=100
        with self.assertRaises(Held):self.producer.refresh()
        self.assertFalse(Path(self.config['preflight_file']).exists())
    def test_each_check_is_required_and_failed_set_invalidates_previous_green(self):
        for check in CHECKS:
            self.producer.refresh();path=self.receipts/(check+'.json');data=path.read_bytes();path.unlink()
            with self.assertRaises(FileNotFoundError):self.producer.refresh()
            self.assertFalse(Path(self.config['preflight_file']).exists());path.write_bytes(data);path.chmod(0o600)
    def test_changed_boot_package_or_native_artifact_cannot_publish(self):
        for field,value in [('boot_id','other'),('package_hash','f'*64),('version',True),('checked_at',151),('expires_at',500)]:
            saved=copy.deepcopy(self.values['delegated_limits']);self.values['delegated_limits'][field]=value;self.write('delegated_limits')
            with self.assertRaises(Held):self.producer.refresh()
            self.values['delegated_limits']=saved;self.write('delegated_limits')
        (self.receipts/'raw.bin').write_bytes(b'tampered')
        with self.assertRaises(Held):self.producer.refresh()
    def test_network_denial_must_include_every_positive_control_outcome(self):
        value=self.values['agent_network_deny'];value['observations']['other-job']=1;self.write('agent_network_deny')
        with self.assertRaises(Held):self.producer.refresh()
    def test_native_facts_do_not_coerce_boolean_identity_or_quota_numbers(self):
        self.values['payload_authority']['observations']['uid']=True;self.write('payload_authority')
        with self.assertRaises(Held):self.producer.refresh()
        self.values['payload_authority']['observations']['uid']=2000;self.write('payload_authority')
        self.values['kernel_quota']['observations']['written_bytes']=True;self.write('kernel_quota')
        with self.assertRaises(Held):self.producer.refresh()
    def test_unknown_ownership_and_daemon_loss_close_gate(self):
        self.registry.record_inventory([],uncertain=True)
        with self.assertRaises(Held):self.producer.refresh()
        self.registry.record_inventory([])
        def missing():raise OSError('synthetic endpoint unavailable')
        self.engine.identity=missing
        with self.assertRaises(OSError):self.producer.refresh()
    def test_symlink_or_shared_raw_artifact_and_task_storage_root_refused(self):
        raw=self.receipts/'raw.bin';raw.chmod(0o644)
        with self.assertRaises(Held):self.producer.refresh()
        raw.chmod(0o600);target=self.receipts/'target.bin';raw.rename(target);raw.symlink_to(target)
        with self.assertRaises(Held):self.producer.refresh()
        bad={**self.config,'preflight_receipt_root':str(self.storage)}
        with self.assertRaises(ValueError):ReadinessProducer(bad,self.engine)
    def test_receipt_mutation_or_clock_jump_during_refresh_never_publishes(self):
        original=self.producer._artifact
        def changed(name):
            self.values['agent_gateway_allow']['expires_at']=190;self.write('agent_gateway_allow');return original(name)
        with patch.object(self.producer,'_artifact',side_effect=changed):
            with self.assertRaises(Held):self.producer.refresh()
        self.assertFalse(Path(self.config['preflight_file']).exists())

    def test_executor_code_change_invalidates_retained_native_receipts(self):
        with patch('factory.executor.preflight.executor_code_identity',return_value='new-code'):
            with self.assertRaises(Held):self.producer.refresh()
        self.assertFalse(Path(self.config['preflight_file']).exists())
    def test_clock_jump_during_refresh_invalidates_output(self):
        original=self.producer._artifact
        def jump(name):self.now+=2;return original(name)
        with patch.object(self.producer,'_artifact',side_effect=jump):
            with self.assertRaises(Held):self.producer.refresh()
        self.assertFalse(Path(self.config['preflight_file']).exists())
    def test_failed_confirmation_does_not_leave_published_green(self):
        original=self.producer._record
        def fail(kind,value):
            if kind=='readiness_refresh_confirmed':raise OSError('synthetic persistence failure')
            return original(kind,value)
        with patch.object(self.producer,'_record',side_effect=fail):
            with self.assertRaises(OSError):self.producer.refresh()
        self.assertFalse(Path(self.config['preflight_file']).exists())

    def test_changed_receipt_authority_path_invalidates_old_package(self):
        self.producer.refresh();self.config['preflight_receipt_root']=str(self.root/'different-native-inputs')
        self.assertFalse(self.gate().ready())

    def test_new_collection_fences_an_existing_green_before_refresh(self):
        self.producer.refresh();self.assertTrue(self.gate().ready())
        with self.registry.transaction() as connection:
            connection.execute('INSERT INTO events(kind,identity,body) VALUES(?,?,?)',('native_readiness_collection_intent',self.registry.deployment_id,json.dumps({'id':str(uuid.uuid4()),'package_hash':package_identity(self.config),'boot_id':'boot','started_at':150})))
        self.assertFalse(self.gate().ready())
        with self.assertRaises(Held):self.producer.refresh()
        self.assertFalse(Path(self.config['preflight_file']).exists())
    def test_collection_failure_fences_existing_green(self):
        self.producer.refresh()
        with self.registry.transaction() as connection:
            connection.execute('INSERT INTO events(kind,identity,body) VALUES(?,?,?)',('native_readiness_collection_failed',self.collection_id,'{}'))
        self.assertFalse(self.gate().ready())
        with self.assertRaises(Held):self.producer.refresh()

    def test_copied_state_under_same_path_cannot_reuse_old_readiness(self):
        import shutil
        self.producer.refresh();self.assertTrue(self.gate().ready())
        old=self.registry.root.with_name('original-state');self.registry.root.rename(old)
        shutil.copytree(old,self.registry.root)
        self.assertFalse(self.gate().ready())
