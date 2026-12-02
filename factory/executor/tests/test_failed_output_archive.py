"""Owner archival of failed oversized output does not certify or rerun a stage."""
import copy
import hashlib
import json
from pathlib import Path
import runpy
import sys
from types import SimpleNamespace
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[3]))
import test_storage as storage_fixture
import test_jobs as job_fixture
from factory.executor.identity import digest
from factory.executor.registry import Held
from factory.executor.task_files import import_bundle

archive=runpy.run_path('factory/scripts/archive-failed-output.py')['archive']


class FailedArchive(unittest.TestCase):
    def setUp(self):
        f=storage_fixture.StorageContracts('test_snapshot_is_stopped_only_and_preserves_original_source_identity')
        f.setUp();self.addCleanup(f.doCleanups);self.f=f
        f.prepare();self.root=f.storage.workspace(f.job)
        (self.root/'task/large-unchanged-source').write_bytes(b'x'*(9*1024*1024))
        (self.root/'output/agent-result.json').write_bytes(b'')
        log=b'fixture model stream disconnected\n';(self.root/'receipts/payload.log').write_bytes(log)
        self.control=json.loads((self.root/'control/job.json').read_text())
        receipt={'context_hash':digest(self.control),'exit_code':1,'payload_exit_code':1,
                 'reason':'completed','output_sha256':hashlib.sha256(log).hexdigest()}
        p=self.root/'receipts/supervisor.json';p.write_text(json.dumps(receipt));p.chmod(0o600)
        f.registry.transition(f.ref['job_id'],'created',container_id='f'*64)
        fixture=job_fixture.JobContracts();fixture.ref=f.ref;proof=fixture.proof('f'*64);proof['inspection']['exit_code']=1
        f.registry.transition(f.ref['job_id'],'stopped',proof=proof)
        f.registry.hold_output(f.ref['job_id'])
        with f.registry.transaction() as c:
            c.execute('INSERT INTO events(kind,identity,body) VALUES(?,?,?)',('capability_retired',f.ref['job_id'],'{}'))
        self.inspection={'execution':f.ref,'id':'f'*64,'running':False,'inspection_hash':proof['inspection']['sha256']}
        self.runtime=SimpleNamespace(registry=f.registry,storage=f.storage,engine=SimpleNamespace(
            identity=lambda:('fixture-daemon','fixture-session'),inspect=lambda id:copy.deepcopy(self.inspection)))
        self.before=f.registry.get(f.ref['job_id'])

    def call(self,apply=False):
        return archive(self.runtime,self.f.ref['job_id'],self.f.ref['attempt_id'],'Owner reviewed failed snapshot',apply)

    def test_explicit_archive_preserves_source_and_immutable_context_with_no_success_claim(self):
        f=self.f
        report=self.call()
        self.assertFalse(report['applied']);self.assertGreater(report['snapshot_bytes'],self.control['output_bytes'])
        self.assertEqual(f.registry.get(f.ref['job_id']),self.before)
        report=self.call(True)
        job=f.registry.get(f.ref['job_id'])
        self.assertFalse(job.get('output_hold'));self.assertEqual(job['state'],'stopped')
        self.assertEqual(job['stopped_proof'],self.before['stopped_proof'])
        self.assertEqual(json.loads((self.root/'control/job.json').read_text()),self.control)
        self.assertFalse(report['verification_success']);self.assertFalse(report['coding_retried'])
        data=f.registry.content(report['output_artifact_id'],f.ref)
        dest=f.root/'archived';import_bundle(data,job['result']['output_receipt'],dest)
        self.assertEqual((dest/'task/large-unchanged-source').stat().st_size,9*1024*1024)
        self.assertEqual((dest/'report/agent-result.json').read_bytes(),b'')
        with self.assertRaises(Held):self.call(True)

    def test_running_changed_inspection_or_nonempty_result_is_refused_without_mutation(self):
        for change in ('running','inspection','result','receipt'):
            with self.subTest(change=change):
                original=copy.deepcopy(self.inspection)
                log=(self.root/'receipts/payload.log').read_bytes()
                if change=='running':self.inspection['running']=True
                if change=='inspection':self.inspection['inspection_hash']='0'*64
                if change=='result':(self.root/'output/agent-result.json').write_text('{}')
                if change=='receipt':(self.root/'receipts/payload.log').write_text('tampered')
                with self.assertRaises(Held):self.call(True)
                self.assertEqual(self.f.registry.get(self.f.ref['job_id']),self.before)
                self.inspection=original
                (self.root/'output/agent-result.json').write_bytes(b'')
                (self.root/'receipts/payload.log').write_bytes(log)

    def test_successful_supervisor_receipt_cannot_use_failure_archival(self):
        p=self.root/'receipts/supervisor.json';receipt=json.loads(p.read_text());receipt['payload_exit_code']=0;p.write_text(json.dumps(receipt))
        with self.assertRaises(Held):self.call(True)
        self.assertEqual(self.f.registry.get(self.f.ref['job_id']),self.before)
