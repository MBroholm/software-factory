"""Native model issuer rejects caller reports without protected gateway proof."""
import copy
import json
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch
from factory.executor.tests import test_native_issuer as fixtures
from factory.executor.native_issuer import NativeReceiptIssuer
from factory.executor.native_templates import MODEL,APPROVED_PAYLOAD,README,EDIT
from factory.executor.identity import digest,canonical
from factory.executor.storage import write_private,private_json
from factory.executor.task_files import export_bundle
from factory.executor.registry import Held


class NativeModel(unittest.TestCase):
    def setUp(self):
        self.base=fixtures.NativeIssuance('test_exact_native_job_issues_six_facts_but_cannot_complete_missing_agent_probes')
        self.base.setUp();self.addCleanup(self.base.doCleanups)
        b=self.base;self.root=b.root;self.runtime=b.runtime
        audit=self.root/'gateway-audit';audit.mkdir(mode=0o700)
        b.config.update(gateway_audit_root=str(audit),gateway_image='sha256:'+'f'*64)
        self.issuer=NativeReceiptIssuer(self.runtime)
        self.job=copy.deepcopy(b.job);self.job['execution']['stage']='agent';self.ref=self.job['execution']
        self.context={'coding_model':MODEL,'approved_payload':APPROVED_PAYLOAD}
        self.job['registration']['configuration']['context_ref']=digest(self.context)
        self.control={'command':['/usr/local/bin/python','-I','/opt/factory/agent_launcher.py','192.168.1.2','8080'],
            'cwd':'/workspace','network_policy':{'gateway_ipv4':'192.168.1.2'},
            'stdin':'Implement only the approved task below. Do not push, commit, create PRs, merge or manage services. Return structured question/stuck if scope is unclear or permission blocks work. Leave only requested source changes in /workspace for independent verification; remove generated cache artifacts.\n'+canonical(APPROVED_PAYLOAD)}
        self.input=self.bundle({'context.json':canonical(self.context).encode(),'task/README.txt':README})
        self.report={'outcome':'done','summary':'synthetic edit','question':None,'stuck_reason':None,'checks':[],'unchecked_criteria':[]}
        self.output=self.bundle({'task/README.txt':README,'task/native-proof.txt':EDIT,'report/agent-result.json':canonical(self.report).encode()})
        prepared={**b.prepared,'input_receipt_hash':digest(self.input[1])}
        self.stopped=patch.object(self.issuer,'_stopped',return_value=(self.job,b.profile,self.control,prepared,{}, {}, b.supervisor,1000.))
        self.stopped.start();self.addCleanup(self.stopped.stop)
        self.snapshot=patch.object(self.issuer,'_snapshot',side_effect=lambda job,direction:self.input if direction=='input' else self.output)
        self.snapshot.start();self.addCleanup(self.snapshot.stop)
        self.container={'Id':b.config['gateway_container_id'],'Image':b.config['gateway_image'],'State':{'Running':True},
            'Config':{'Labels':{'factory.control-deployment':b.registry.deployment_id,'factory.role':'model-gateway'}}}
        self.runtime.transport=SimpleNamespace(request=lambda *args:(200,self.container))
        for kind,body in [('capability_issued',{'execution':self.ref,'deadline':1100}),('capability_retired',{'execution':self.ref})]:b.event(kind,body)
        self.audit={'version':1,'kind':'response-completed','execution':self.ref,'boot_id':'boot','checked_at':1000.,
            'model':'gpt-6.1-sol','reasoning_effort':'low','auth_mode':'chatgpt','request_sha256':'a'*64,
            'response_sha256':'b'*64,'response_bytes':100}
        self.path=audit/(self.ref['job_id']+'.response-completed.json');write_private(self.path,self.audit)

    def bundle(self,files):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory)
            for name,data in files.items():
                path=root/name;path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(data)
            return export_bundle(root)

    def test_exact_native_edit_and_independent_audit_issue_only_model_fact(self):
        self.assertEqual(self.issuer.model(self.ref['job_id']),['inspected_profiles','model_compatibility'])
        receipt=private_json(self.issuer.root/'model_compatibility.json')
        self.assertEqual(receipt['observations'],{**MODEL,'actual_model_exchange':True})
        self.assertEqual(receipt['checked_at'],1000.)
        with self.assertRaises(FileNotFoundError):self.issuer.complete()
        self.assertFalse(Path(self.base.config['preflight_file']).exists())

    def test_model_claim_without_gateway_record_is_rejected(self):
        self.path.unlink()
        with self.assertRaises(FileNotFoundError):self.issuer.model(self.ref['job_id'])

    def test_gateway_identity_time_configuration_and_response_mismatch_rejected(self):
        for key,value in [('execution',{**self.ref,'generation':2}),('boot_id','other'),('checked_at',999),
            ('checked_at',1001),('model','other'),('response_bytes',0),('response_bytes',True),('response_sha256',None)]:
            with self.subTest(key=key,value=value):
                self.path.unlink();write_private(self.path,{**self.audit,key:value})
                with self.assertRaises(Held):self.issuer.model(self.ref['job_id'])
        self.assertFalse((self.issuer.root/'model_compatibility.json').exists())

    def test_replaced_or_stopped_gateway_cannot_attest(self):
        self.container['Image']='sha256:'+'0'*64
        with self.assertRaises(Held):self.issuer.model(self.ref['job_id'])
        self.container['Image']=self.base.config['gateway_image'];self.container['State']['Running']=False
        with self.assertRaises(Held):self.issuer.model(self.ref['job_id'])

    def test_modified_input_prompt_or_unexpected_output_rejected(self):
        self.control['stdin']='do something else'
        with self.assertRaises(Held):self.issuer.model(self.ref['job_id'])
        self.assertFalse((self.issuer.root/'model_compatibility.json').exists())

    def test_extra_output_and_question_not_accepted_as_compatibility(self):
        for files in ({'task/README.txt':README,'task/native-proof.txt':EDIT,'task/extra':b'x','report/agent-result.json':canonical(self.report).encode()},
            {'task/README.txt':README,'task/native-proof.txt':EDIT,'report/agent-result.json':canonical({**self.report,'outcome':'question'}).encode()}):
            with self.subTest(files=list(files)):
                self.output=self.bundle(files)
                with self.assertRaises(Held):self.issuer.model(self.ref['job_id'])

    def test_schema_matches_runner_reviewed_copy(self):
        self.assertEqual(Path('factory/executor/native-agent-result.json').read_bytes(),Path('factory/runner/schemas/agent-result.json').read_bytes())
