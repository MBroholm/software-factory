"""Current execution and configuration contracts, using disposable local state."""
import sqlite3
import json
import uuid
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from support import payload, Clock
from factory_runner.contracts import attempt_uuid
from factory_runner.ledger import Ledger, Conflict


class VersionedExecution(unittest.TestCase):
    def check(self, kind, value):
        from factory_runner.contracts import validate_execution
        return validate_execution(kind, value)

    def reference(self):
        return {'job_id': str(uuid.uuid4()), 'deployment_id': str(uuid.uuid4()),
                'attempt_id': str(uuid.uuid4()), 'generation': 1,
                'stage': 'agent', 'configuration_hash': 'a'*64}

    def test_reference_strict_identity_and_stage(self):
        r = self.reference()
        self.check('execution_reference', r)
        for change in ({'stage':'shell'}, {'job_id':'wrong'}, {'generation':True}, {'docker_args':['--privileged']}):
            with self.subTest(change=change), self.assertRaises(ValueError):
                self.check('execution_reference', {**r, **change})

    def test_phase_versions_and_duplicate_jobs(self):
        r=self.reference()
        phase={'protocol_version':2,'execution_backend':'docker-v1','phase':'agent_running',
               'executions':[r],'verification':None}
        self.check('attempt_phase',phase)
        for change in ({'protocol_version':1},{'execution_backend':'systemd-v1'},
                       {'phase':'succeeded'},{'executions':[r,r]}):
            with self.subTest(change=change),self.assertRaises(ValueError):
                self.check('attempt_phase',{**phase,**change})

    def test_shared_packaged_schema_and_executor_validator(self):
        from factory.executor.contracts import validate as executor_validate
        root=Path(__file__).resolve().parents[2]
        self.assertEqual((root/'runner/factory_runner/execution-contracts.json').read_bytes(),
                         (root/'executor/execution-contracts.json').read_bytes())
        executor_validate('execution_reference',self.reference())
        self.assertEqual((root/'runner/factory_runner/execution_contracts.py').read_bytes(),
                         (root/'executor/contracts.py').read_bytes())
        self.assertEqual((root/'runner/factory_runner/verification_adapters.py').read_bytes(),
                         (root/'verification/adapters.py').read_bytes())
        import ast
        runner=(root/'runner/factory_runner/task_files.py').read_text().replace('from .contracts import canonical','from .identity import canonical')
        self.assertEqual(ast.dump(ast.parse(runner)),ast.dump(ast.parse((root/'executor/task_files.py').read_text())))

    def test_docker_normal_and_abnormal_bind_exact_receipts(self):
        r=self.reference()
        base={'backend':'docker-v1','execution':r,'daemon_id':'daemon','daemon_session':'session',
              'container_id':'b'*64,'descendants_terminated':True,
              'inspection':{'sha256':'c'*64,'running':False,'finished_at':'2026-11-29T20:00:00Z',
                            'exit_code':0,'oom_killed':False}}
        normal={**base,'evidence_path':'normal','supervisor_receipt':{
            'job_id':r['job_id'],'configuration_hash':r['configuration_hash'],
            'sha256':'d'*64,'descendants_terminated':True}}
        self.check('stopped_proof',normal)
        with self.assertRaises(ValueError):self.check('stopped_proof',{**normal,'descendants_terminated':False})
        abnormal={**base,'evidence_path':'abnormal','executor_recovery_receipt':{
            'job_id':r['job_id'],'configuration_hash':r['configuration_hash'],
            'container_id':'b'*64,'inspection_hash':'c'*64,'namespace_terminated':True,'sha256':'e'*64}}
        self.check('stopped_proof',abnormal)
        abnormal['executor_recovery_receipt']['container_id']='f'*64
        with self.assertRaises(ValueError):self.check('stopped_proof',abnormal)

    def test_duplicate_json_keys_rejected(self):
        from factory_runner.contracts import strict_json
        with self.assertRaises(ValueError):strict_json('{"version":1,"version":2}')
        with self.assertRaises(ValueError):strict_json('{"value":NaN}')


class ProtectedConfiguration(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name)

    def config(self):
        root=self.root
        return {'version':1,'deployment_id':str(uuid.uuid4()),'repository':'test/fixture','owner_id':7,
                'target_kind':'isolated-test','target_identity':'test/fixture',
                'runner_image':'runner@sha256:'+'a'*64,'policy_hash':'b'*64,
                'workflow_hashes':{name:'c'*64 for name in ('refine','reserve','collect','track')},
                'paths':{name:str(root/name) for name in ('ledger','work','checkout','candidates','verification','bundles','policy')},
                'credentials':{name:str(root/name) for name in ('orchestrator_bearer','executor_bearer','github_orchestrator','github_git')},
                'executor_url':'http://executor:8788',
                'coding_model':{'model':'gpt-6.1-sol','reasoning_effort':'low','auth_mode':'chatgpt'}}

    def check(self, data):
        from factory_runner.config import Config
        return Config.from_mapping(data)

    def test_valid_private_identity(self):
        self.assertEqual(self.check(self.config()).repository,'test/fixture')

    def test_unknown_fields_versions_and_shared_secrets_rejected(self):
        for change in ({'version':2},{'execution_backend':'systemd-v1'},{'executor_url':'https://public.example.com'},
                       {'deployment_id':'unknown'},{'target_identity':'other/repo'},{'runner_image':'runner:latest'}):
            with self.subTest(change=change),self.assertRaises(ValueError):self.check({**self.config(),**change})
        data=self.config();data['credentials']['executor_bearer']=data['credentials']['orchestrator_bearer']
        with self.assertRaises(ValueError):self.check(data)

    def test_relative_overlapping_and_task_private_paths_rejected(self):
        for field,value in (('ledger','relative.db'),('policy',str(self.root/'work/policy')),
                            ('bundles',str(self.root/'checkout/bundles'))):
            data=self.config();data['paths'][field]=value
            with self.subTest(field=field),self.assertRaises(ValueError):self.check(data)


class TaskTransfer(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name)/'task';self.root.mkdir()

    def test_round_trip_manifest_and_digest(self):
        from factory_runner.task_files import export_bundle, import_bundle
        (self.root/'hello').write_text('hello\n')
        (self.root/'link').symlink_to('hello')
        bundle, receipt=export_bundle(self.root)
        destination=self.root.parent/'imported'
        actual=import_bundle(bundle,receipt,destination)
        self.assertEqual(actual,receipt['manifest'])
        self.assertEqual((destination/'hello').read_text(),'hello\n')
        self.assertEqual((destination/'link').readlink(),Path('hello'))
        with self.assertRaises(ValueError):import_bundle(bundle+b'changed',receipt,self.root.parent/'tampered')
        with self.assertRaises(ValueError):import_bundle(bundle,receipt,destination)

    def test_hostile_source_files_refused(self):
        from factory_runner.task_files import export_bundle
        for name,target in (('.git','hello'),('escape','../../secret')):
            entry=self.root/name;entry.symlink_to(target)
            with self.subTest(name=name),self.assertRaises(ValueError):export_bundle(self.root)
            entry.unlink()
        import os
        os.mkfifo(self.root/'fifo')
        with self.assertRaises(ValueError):export_bundle(self.root)

    def test_symlink_dotdot_chain_cannot_escape_after_resolution(self):
        from factory_runner.task_files import export_bundle
        (self.root/'dir').mkdir();(self.root/'x').mkdir()
        (self.root/'dir/a').symlink_to('../x')
        (self.root/'escape').symlink_to('dir/a/../../outside')
        with self.assertRaises(ValueError):export_bundle(self.root)

    def test_archive_traversal_duplicate_link_and_limits_refused(self):
        from factory_runner.task_files import validate_bundle
        import tarfile,io,hashlib
        for names in (['../escape'],['/absolute'],['.git/config'],['a','a']):
            buf=io.BytesIO()
            with tarfile.open(fileobj=buf,mode='w',format=tarfile.USTAR_FORMAT) as tar:
                for name in names:
                    item=tarfile.TarInfo(name);item.size=1;tar.addfile(item,io.BytesIO(b'x'))
            data=buf.getvalue()
            receipt={'manifest':[],'bundle_sha256':hashlib.sha256(data).hexdigest(),'byte_count':len(data),'file_count':len(names)}
            with self.subTest(names=names),self.assertRaises(ValueError):validate_bundle(data,receipt)
        with self.assertRaises(ValueError):validate_bundle(b'0'*100,{},max_bytes=10)


class ExecutorBoundary(unittest.TestCase):
    def test_deadline_unknown_and_identity_conflict(self):
        from factory_runner.executor_client import ExecutorClient, UnknownExecution, configuration_hash
        from fakes.executor import Transport
        ref=VersionedExecution().reference()
        config={'image_id':'approved','policy_id':'reviewed','input_artifact_id':str(uuid.uuid4()),'workspace_id':str(uuid.uuid4()),'context_ref':'c'*64}
        ref['configuration_hash']=configuration_hash(ref,config,20)
        transport=Transport([(202,{'execution':ref,'state':'intent'})])
        client=ExecutorClient('http://executor:8788','x'*32,transport=transport,clock=lambda:10)
        client.register(ref,config,deadline=20)
        self.assertEqual(transport.calls[0]['timeout'],5)
        with self.assertRaises(ValueError):client.register(ref,{**config,'image_id':'different'},deadline=20)
        with self.assertRaises(ValueError):client.start(ref,deadline=21)
        transport.steps.append(OSError('lost acknowledgement'))
        with self.assertRaises(UnknownExecution):client.start(ref,deadline=20)
        self.assertEqual(len(transport.calls),2)
        with self.assertRaises(UnknownExecution):client.start(ref,deadline=20)
        self.assertEqual(len(transport.calls),2)

    def test_response_identity_and_stopped_only_output(self):
        from factory_runner.executor_client import ExecutorClient
        from fakes.executor import Transport
        ref=VersionedExecution().reference();other={**ref,'job_id':str(uuid.uuid4())}
        transport=Transport([(200,{'execution':other,'state':'stopped'})])
        client=ExecutorClient('http://executor:8788','x'*32,transport=transport,clock=lambda:10)
        with self.assertRaises(ValueError):client.status(ref,deadline=20)
        with self.assertRaises(ValueError):client.download_output(ref,str(uuid.uuid4()),{},deadline=20)

    def test_interrupted_artifact_can_restage_identically_without_start(self):
        from factory_runner.executor_client import ExecutorClient, UnknownExecution
        from factory_runner.contracts import digest
        from factory_runner.task_files import export_bundle
        from fakes.executor import Transport
        with tempfile.TemporaryDirectory() as folder:
            data,receipt=export_bundle(Path(folder))
        ref=VersionedExecution().reference();artifact=str(uuid.uuid4())
        metadata={'contract_version':1,'execution':ref,'artifact_id':artifact,'direction':'input',**receipt}
        accepted={'state':'accepted','registration_hash':digest(metadata),'bundle_sha256':receipt['bundle_sha256']}
        steps=[(201,{'registration_hash':digest(metadata)}),OSError('interrupted upload'),
               (200,{'registration_hash':digest(metadata)}),(200,accepted)]
        transport=Transport(steps)
        client=ExecutorClient('http://executor:8788','x'*32,transport=transport,clock=lambda:10)
        with self.assertRaises(UnknownExecution):client.upload_input(ref,artifact,data,receipt,deadline=20)
        self.assertEqual(client.upload_input(ref,artifact,data,receipt,deadline=20),accepted)
        self.assertFalse(any(c['path'].endswith('/start') for c in transport.calls))
        with self.assertRaises(ValueError):client.upload_input({**ref,'attempt_id':str(uuid.uuid4())},artifact,data,receipt,deadline=20)

    def test_malformed_write_ack_and_expired_execution_fail_closed(self):
        from factory_runner.executor_client import ExecutorClient, UnknownExecution
        from fakes.executor import Transport
        ref=VersionedExecution().reference()
        transport=Transport([(200,b'{"state":1,"state":2}')])
        client=ExecutorClient('http://executor:8788','x'*32,transport=transport,clock=lambda:10)
        with self.assertRaises(UnknownExecution):client.stop(ref,'owner',deadline=20)
        with self.assertRaises(UnknownExecution):client.stop(ref,'owner',deadline=20)
        with self.assertRaises(ValueError):client._call('PUT','/fixture',{},9)
        self.assertEqual(len(transport.calls),1)
