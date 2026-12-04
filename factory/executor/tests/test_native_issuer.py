"""Synthetic provenance negatives; probe code is never executed on this host."""
import copy
import json
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch
import uuid
sys.path.insert(0,str(Path(__file__).resolve().parents[3]))
from factory.executor.identity import digest,configuration_hash
from factory.executor.native_issuer import NativeReceiptIssuer,DEFAULT,TESTS
from factory.executor.registry import Registry,Held
from factory.executor.profiles import Profiles
from factory.executor.storage import private_json,write_private
from factory.executor.task_files import export_bundle
from factory.executor.readiness import ReadinessProducer,native_collection

class NativeIssuance(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory();self.addCleanup(tmp.cleanup);self.root=Path(tmp.name)
        self.now=1000.;self.registry=Registry(self.root/'state',str(uuid.uuid4()),'daemon','session',clock=lambda:self.now,monotonic=lambda:100,boot_id='boot')
        self.workspace=self.root/'workspace';self.workspace.mkdir(mode=0o700)
        for name in ('control','receipts'):(self.workspace/name).mkdir(mode=0o700)
        native=self.root/'native';native.mkdir(mode=0o700);storage=self.root/'storage';storage.mkdir(mode=0o700)
        self.profile={'image':'verifier@sha256:'+'a'*64,'stage':'verification','policy_id':'boundary',**DEFAULT,
            'scratch_bytes':1048576,'output_bytes':1048576}
        self.config={'deployment_id':self.registry.deployment_id,'daemon_id':'daemon','daemon_session':'session',
            'engine_socket':'/synthetic/socket','storage_root':str(storage),'state_root':str(self.registry.root),
            'preflight_receipt_root':str(native),'preflight_file':str(self.registry.root/'readiness.json'),
            'gateway_container_id':'b'*64,'gateway_port':8080,'profiles':{'verifier.boundary':self.profile},'launch_policies':{}}
        self.profiles=Profiles(self.registry.deployment_id,storage,self.config['profiles'])
        self.engine=SimpleNamespace(registry=self.registry,identity=lambda:('daemon','session'),inspect=lambda id:self.terminal)
        self.runtime=SimpleNamespace(config=self.config,registry=self.registry,engine=self.engine,profiles=self.profiles,
            storage=SimpleNamespace(workspace=lambda job:self.workspace,supervisor_receipt=lambda job:private_json(self.workspace/'receipts/supervisor.json')))
        self.issuer=NativeReceiptIssuer(self.runtime)
        self.ref={'job_id':str(uuid.uuid4()),'deployment_id':self.registry.deployment_id,'attempt_id':str(uuid.uuid4()),'generation':1,'stage':'verification'}
        self.context={'version':1,'attempt_id':self.ref['attempt_id'],'stage':'verification','image':self.profile['image']}
        cfg={'image_id':'verifier','policy_id':'boundary','workspace_id':str(uuid.uuid4()),'input_artifact_id':str(uuid.uuid4()),'context_ref':digest(self.context)}
        self.ref['configuration_hash']=configuration_hash(self.ref,cfg,1100)
        self.job=self.registry.register({'contract_version':1,'execution':self.ref,'configuration':cfg,'deadline':1100})
        source=Path(__file__).parents[1]/'native_verifier_probe.py';self.source=source.read_bytes()
        original=self.root/'input';(original/'task').mkdir(parents=True)
        (original/'task/test_boundary.py').write_bytes(self.source);(original/'context.json').write_text(json.dumps(self.context))
        data,self.input_receipt=export_bundle(original)
        self.registry.register_artifact({'contract_version':1,'execution':self.ref,'artifact_id':cfg['input_artifact_id'],'direction':'input',**self.input_receipt})
        self.registry.accept_input(cfg['input_artifact_id'],iter([data]));self.registry.claim_start(self.ref['job_id'],self.ref['configuration_hash'])
        self.job=self.registry.transition(self.ref['job_id'],'created',container_id='c'*64)
        quota={'workspace_id':cfg['workspace_id'],'job_id':self.ref['job_id'],'bytes':self.profile['task_bytes'],'enforced':True,'receipt_hash':'d'*64}
        self.control={'command':['/usr/local/bin/python','-I','/opt/factory/harness.py','--start-directory','/workspace','--report','/output/results.json'],'environment':{},'cwd':'/workspace'}
        write_private(self.workspace/'control/job.json',self.control)
        self.prepared={'execution':self.ref,'control_hash':digest(self.control),'profile_hash':digest(self.profile),'quota':quota,'input_receipt_hash':digest(self.input_receipt)}
        self.supervisor={'job_id':self.ref['job_id'],'version':1,'configuration_hash':self.ref['configuration_hash'],'context_hash':digest(self.control),
            'finished_at':1000.,'exit_code':0,'descendants_terminated':True,'reason':'completed'}
        write_private(self.workspace/'receipts/supervisor.json',self.supervisor)
        write_private(self.workspace/'receipts/payload.log',{'probe':'payload-disk','denial':'EDQUOT','written_bytes':65536})
        spec=self.profiles.launch(self.job,quota=quota);raw={'HostConfig':spec['HostConfig'],'State':{'Running':True,'Pid':42}}
        self.preinspection={'execution':self.ref,'container_id':'c'*64,'inspection':raw,'inspection_hash':digest(raw)}
        terminal=copy.deepcopy(raw);terminal['State'].update(Running=False,Pid=0)
        self.terminal={'running':False,'raw':terminal,'inspection_hash':digest(terminal)}
        proof={'backend':'docker-v1','execution':self.ref,'daemon_id':'daemon','daemon_session':'session','container_id':'c'*64,
            'inspection':{'sha256':digest(terminal),'running':False,'finished_at':'2026-12-01T10:00:00Z','exit_code':0,'oom_killed':False},
            'descendants_terminated':True,'evidence_path':'normal','supervisor_receipt':{'job_id':self.ref['job_id'],
                'configuration_hash':self.ref['configuration_hash'],'sha256':digest(self.supervisor),'descendants_terminated':True}}
        self.job=self.registry.transition(self.ref['job_id'],'stopped',proof=proof)
        capture={'execution':self.ref,'container_id':'c'*64,'daemon_id':'daemon','daemon_session':'session','boot_id':'boot'}
        for kind,body in [('stage_prepared',self.prepared),('launch_profile',{'execution':self.ref,'spec':spec}),
            ('pre_execution_inspection',self.preinspection),('quota_lease',{'state':'verified','execution':self.ref,'quota':quota}),
            ('namespace_capture',capture),('namespace_termination',{'execution':self.ref,'capture_hash':digest(capture),'kernel_observation':{'populated':0}})]:self.event(kind,body)
        self.report={'version':1,'events':[{'id':'test_boundary.Boundary.'+name,'outcome':'passed'} for name in sorted(TESTS)]}
        data,receipt=self.output(self.report);self.registry.publish_output(self.ref['job_id'],data,receipt)
    def event(self,kind,body):
        with self.registry.transaction() as connection:connection.execute('INSERT INTO events(kind,identity,body) VALUES(?,?,?)',(kind,self.ref['job_id'],json.dumps(body)))
    def output(self,report,source=None):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder);(root/'task').mkdir();(root/'report').mkdir()
            (root/'task/test_boundary.py').write_bytes(self.source if source is None else source)
            (root/'report/results.json').write_text(json.dumps(report));return export_bundle(root)
    def test_exact_native_job_issues_six_facts_but_cannot_complete_missing_agent_probes(self):
        checks=self.issuer.verifier(self.ref['job_id']);self.assertEqual(len(checks),6)
        self.assertIn('kernel_quota',checks);self.assertIn('inspected_profiles',checks)
        with self.assertRaises(FileNotFoundError):self.issuer.complete()
        with self.assertRaises(Held):ReadinessProducer(self.config,self.engine,clock=lambda:self.now).refresh()
        self.assertFalse(Path(self.config['preflight_file']).exists())
        self.assertEqual(native_collection(self.registry)['state'],'collecting')
    def test_all_passed_names_cannot_hide_changed_source_or_incomplete_counts(self):
        original=self.issuer._snapshot
        cases=[self.output(self.report,b'not the reviewed probe'),self.output({**self.report,'version':True}),
            self.output({**self.report,'events':self.report['events'][:-1]}),
            self.output({**self.report,'events':[{'id':e['id'],'outcome':'skipped'} for e in self.report['events']]})]
        for data,receipt in cases:
            with self.subTest(digest=receipt['bundle_sha256']),patch.object(self.issuer,'_snapshot',side_effect=lambda job,direction:(data,receipt) if direction=='output' else original(job,direction)):
                with self.assertRaises(Held):self.issuer.verifier(self.ref['job_id'])
        self.assertEqual(list(self.issuer.root.glob('*.json')),[])
    def test_wrong_command_profile_and_protected_receipt_refused(self):
        self.control['command']=['/bin/sh'];p=self.workspace/'control/job.json';p.unlink();write_private(p,self.control)
        with self.assertRaises(Held):self.issuer.verifier(self.ref['job_id'])
    def test_actual_independent_termination_is_required_for_native_assurance(self):
        self.event('namespace_termination',{'execution':self.ref,'capture_hash':'f'*64,'kernel_observation':{'populated':0}})
        with self.assertRaises(Held):self.issuer.verifier(self.ref['job_id'])
    def test_older_job_cannot_be_restamped_in_a_new_collection(self):
        self.now=1001.;issuer=NativeReceiptIssuer(self.runtime)
        with self.assertRaises(Held):issuer.verifier(self.ref['job_id'])
    def test_probe_source_reference_matches_native_fixture(self):
        self.assertEqual(self.source,(Path(__file__).parents[2]/'tests/integration/fixtures/isolation/verifier_boundary.py').read_bytes())
