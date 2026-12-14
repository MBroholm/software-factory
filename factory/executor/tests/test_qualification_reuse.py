"""Qualification reuse preserves accepted observations and refuses changed inputs."""
import copy
import json
from pathlib import Path
import runpy
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import Mock,patch

from factory.setup import qualification as Q

class FullPathReached(Exception):pass
import test_preflight as evidence_fixtures


class AcceptedNative(unittest.TestCase):
    def setUp(self):
        fixture=evidence_fixtures.AdmissionEvidence('test_complete_current_evidence')
        fixture.setUp();self.addCleanup(fixture.doCleanups);self.fixture=fixture
        self.runtime=fixture.qualified();fixture.now=10000
        self.runtime.close=Mock();self.runtime.shutdown=Mock(side_effect=AssertionError('no shutdown'))

    def check(self):
        with patch('factory.executor.runtime.load_config',return_value=self.runtime.config),patch('factory.executor.runtime.Runtime',return_value=self.runtime):
            return Q.current()

    def test_owner_accepted_expired_window_reuses_without_new_acceptance_or_timestamps(self):
        original=copy.deepcopy(self.fixture.evidence)
        with self.runtime.registry.transaction() as c:before=c.execute("SELECT count(*) FROM events WHERE kind='native_qualification'").fetchone()[0]
        value=self.check();self.assertTrue(value['reusable']);self.assertEqual(value['checked_at'],100);self.assertEqual(value['qualified_at'],150)
        self.assertEqual(self.fixture.evidence,original);self.runtime.shutdown.assert_not_called()
        with self.runtime.registry.transaction() as c:self.assertEqual(c.execute("SELECT count(*) FROM events WHERE kind='native_qualification'").fetchone()[0],before)

    def test_missing_owner_acceptance_never_reuses_even_fresh_observations(self):
        with patch('factory.executor.readiness.qualify'):
            self.runtime=self.fixture.qualified()
        self.runtime.close=Mock()
        self.assertFalse(self.check()['reusable'])

    def test_changed_boot_profile_or_receipt_refuses(self):
        for change in ('boot','profile','receipt'):
            with self.subTest(change=change):
                boot=self.runtime.registry.boot_id;config=copy.deepcopy(self.fixture.config);evidence=copy.deepcopy(self.fixture.evidence)
                if change=='boot':self.runtime.registry.boot_id='changed'
                if change=='profile':self.fixture.config['profiles']='changed'
                if change=='receipt':self.fixture.evidence['checks']['kernel_quota']['receipt_hash']='b'*64
                self.assertFalse(self.check()['reusable'])
                self.runtime.registry.boot_id=boot;self.fixture.config.clear();self.fixture.config.update(config);self.fixture.evidence.clear();self.fixture.evidence.update(evidence)

    def test_unreconciled_running_or_held_output_jobs_refuse(self):
        for jobs in ([{'state':'running'}],[{'state':'stopped','output_hold':'uncertain'}]):
            with self.subTest(jobs=jobs),patch.object(self.runtime.registry,'all',return_value=jobs):self.assertFalse(self.check()['reusable'])
        self.runtime.jobs.reconcile_all=lambda:{'ready':False}
        self.assertFalse(self.check()['reusable'])


class BoundInputs(unittest.TestCase):
    def setUp(self):
        temp=tempfile.TemporaryDirectory();self.addCleanup(temp.cleanup);self.root=Path(temp.name)
        self.auth=self.root/'owner-auth.json';self.auth.write_text(json.dumps({'auth_mode':'chatgpt','tokens':{'access_token':'synthetic-unused','account_id':'synthetic-account'}}));self.auth.chmod(0o600)
        (self.root/'gateway-private').mkdir(mode=0o700);self.gateway=self.root/'gateway-private/auth.json';self.gateway.write_bytes(self.auth.read_bytes());self.gateway.chmod(0o600)
        self.v={'root':str(self.root),'deployment_id':'fixture','project':'software-factory','repository':'MBroholm/software-factory','operational_imported':True,'control_table_id':'fixture','workflow_ids':{k:k for k in ('refine','reserve','collect','track')},'package':{'inputs_sha256':'a'*64,'images':{'runner':'fixture-image'}}}
        self.native={'reusable':True,'collection_id':'collection','package_hash':'b'*64,'boot_id':'boot','evidence_hash':'c'*64,'checked_at':100,'qualified_at':150}
        self.proof={'passed':True,'deployment':'fixture','sealed':{'collection_id':'collection'}}
        folder=self.root/'native-bootstrap-fixture';folder.mkdir(mode=0o700);self.path=folder/'evidence.json'
        self.store(Q.bind(self.proof,self.v,Q.inputs(self.v,self.auth),Q.inputs(self.v,self.auth),self.native))

    def store(self,value):self.path.write_text(json.dumps(value));self.path.chmod(0o600)

    def test_bound_proof_returns_original_identity_without_changing_proof(self):
        before=self.path.read_bytes();check=Mock(return_value=self.native)
        self.assertEqual(Q.reusable(self.v,self.auth,check),{k:self.native[k] for k in Q.NATIVE_FIELDS})
        self.assertEqual(self.path.read_bytes(),before);check.assert_called_once()

    def test_legacy_or_failed_proof_never_assumes_unchanged_inputs(self):
        for value in (self.proof,{**self.proof,'passed':False}):
            self.store(value);check=Mock(side_effect=AssertionError('no bound proof'))
            self.assertIsNone(Q.reusable(self.v,self.auth,check));check.assert_not_called()

    def test_auth_gateway_and_bootstrap_input_changes_force_full_path(self):
        original=self.path.read_bytes()
        for change in ('owner','gateway','bootstrap'):
            with self.subTest(change=change):
                auth=self.auth.read_bytes();gateway=self.gateway.read_bytes();v=copy.deepcopy(self.v)
                if change=='owner':self.auth.write_text('changed')
                if change=='gateway':self.gateway.write_text('changed')
                if change=='bootstrap':v['package']['inputs_sha256']='d'*64
                self.assertIsNone(Q.reusable(v,self.auth,Mock(return_value=self.native)))
                self.auth.write_bytes(auth);self.gateway.write_bytes(gateway)
        self.assertEqual(self.path.read_bytes(),original)

    def test_current_collection_mismatch_or_refusal_never_uses_old_binding(self):
        for value in ({**self.native,'collection_id':'new'},{**self.native,'evidence_hash':'new'},{'reusable':False}):
            self.assertIsNone(Q.reusable(self.v,self.auth,lambda:value))

    def test_inputs_changed_while_checking_are_refused(self):
        def changed():self.gateway.write_text('changed');return self.native
        self.assertIsNone(Q.reusable(self.v,self.auth,changed))
        with self.assertRaises(ValueError):Q.bind(self.proof,self.v,{'before':1},{'after':2},self.native)

    def invoke(self,*,paused=True,guard=False,full_prefix=None):
        metadata=self.root/'current.json';env=self.root/'owner.env';env.write_text('FACTORY_CHATGPT_AUTH_FILE='+str(self.auth)+'\n');env.chmod(0o600)
        self.v['mapping_env']=str(env);self.v['compose_env']=str(env);metadata.write_text(json.dumps(self.v))
        commands=[]
        def call(argv,**kwargs):
            commands.append(argv)
            if argv[0]!='docker':raise AssertionError(argv)
            if 'n8n' in argv:return json.dumps({'workflows':[{'id':k,'active':False,'activeVersionId':None} for k in self.v['workflow_ids']],'rows':[{'key':'global','busy':int(guard),'execution_id':'','started_at':''}],'writers':[]}).encode()
            if 'inspect' in argv:return json.dumps({'paused':paused,'slot':{'attempt_id':None,'hold_reason':None}}).encode()
            if 'ps' in argv:return b''
            if full_prefix is not None and 'stop' in argv:
                full_prefix.append('stop-runner');return b''
            if full_prefix is not None and 'restart' in argv:
                self.assertIn('--no-deps',argv)  # Compose must not revive the stopped runner.
                full_prefix.append('restart-gateway');raise FullPathReached()
            if 'factory.setup.qualification' in argv:return json.dumps(self.native).encode()
            raise AssertionError('Unexpected full probe/control command: '+str(argv))
        script=Path(__file__).resolve().parents[2]/'scripts/qualify-test.py'
        with patch('factory.setup.deployment.metadata_path',return_value=metadata),patch('sys.argv',[str(script)]),patch('subprocess.check_output',side_effect=call),patch('subprocess.run',return_value=SimpleNamespace(returncode=0)):
            runpy.run_path(str(script),init_globals={'FACTORY_DEPLOYMENT_MODE':'operational'},run_name='__main__')
        return commands

    def test_host_reuse_path_does_not_stop_restart_or_launch_any_container(self):
        before=self.path.read_bytes();commands=self.invoke()
        self.assertFalse(any(any(a in cmd for a in ('run','stop','restart','up','start')) for cmd in commands));self.assertEqual(self.path.read_bytes(),before)
        self.assertTrue(json.loads((self.root/'current.json').read_text())['native_qualified'])

    def test_host_pause_and_guard_requirements_still_precede_reuse(self):
        for paused,guard in ((False,False),(True,True)):
            message='Paused empty unheld runner required' if not paused else 'No active writers and a free guard required'
            with self.subTest(paused=paused,guard=guard),self.assertRaisesRegex(AssertionError,message):self.invoke(paused=paused,guard=guard)

    def test_legacy_full_path_reloads_gateway_before_any_native_probe(self):
        self.store(self.proof)
        folder=self.root/'executor-private';folder.mkdir(mode=0o700)
        config=folder/'executor.json';config.write_text('{"admission_enabled":true}')
        prefix=[]
        with self.assertRaises(FullPathReached):self.invoke(full_prefix=prefix)
        self.assertEqual(prefix,['stop-runner','restart-gateway'])
        self.assertFalse(json.loads(config.read_text())['admission_enabled'])
