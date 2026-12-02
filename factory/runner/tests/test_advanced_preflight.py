"""Advanced readiness checks use inert policy/workflow files and fake API reads."""
import copy
import hashlib
import json
from pathlib import Path
import tempfile
import uuid
from types import SimpleNamespace
import unittest
from support import Clock
from test_verification import policy
from factory_runner.config import advanced_execution_package,advanced_preflight
from factory_runner.ledger import Ledger
from factory_runner.verification import Policy


class AdvancedReadiness(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory();self.addCleanup(tmp.cleanup);self.root=Path(tmp.name)
        self.ledger=Ledger(self.root/'ledger',Clock())
        self.policy=Policy.from_mapping(policy());p=self.root/'policy.json'
        p.write_text(json.dumps(self.policy.data));p.chmod(0o600)
        self.workflows=self.root/'workflows';self.workflows.mkdir()
        hashes={}
        for name in ('refine','reserve','collect','track'):
            data=json.dumps({'name':name}).encode();(self.workflows/(name+'.json')).write_bytes(data)
            hashes[name]=hashlib.sha256(data).hexdigest()
        self.config=SimpleNamespace(validate_private_paths=lambda:None,paths={'policy':p,'work':self.root/'work'},
            policy_hash=self.policy.policy_hash,repository='test/fixture',target_kind='isolated-test',
            deployment_id='fixture',workflow_hashes=hashes,
            coding_model={'model':'gpt-6.1-sol','reasoning_effort':'low','auth_mode':'chatgpt'})
        from factory_runner.ownership import accept_deployment,resume_deployment
        from factory_runner.lifecycle import pause
        self.config.owner_id=7;self.config.target_identity=self.config.repository;self.config.runner_image='runner@sha256:'+'f'*64
        self.config.executor_url='http://executor:8788';self.config.credentials={}
        self.config.paths['ledger']=Path(self.ledger.path)
        self.config.ownership_file=self.root/'owner.lock'
        self.config.ownership_file.write_text(json.dumps({'version':1,'deployment_id':self.config.deployment_id,'nonce':str(uuid.uuid4())}));self.config.ownership_file.chmod(0o600)
        pause(self.ledger)
        accept_deployment(self.ledger,self.config,{'source_manifest_sha256':'a'*64,'workers_stopped':True,'launch_path_disabled':True,'owner_reference':'synthetic old workers stopped'},'synthetic owner acceptance')
        self.package=advanced_execution_package(self.policy,self.config.coding_model)
        self.package['hash']='e'*64
        resume_deployment(self.ledger,self.config,'e'*64,'synthetic owner resume')
        self.response={'ready':True,'deployment_id':'fixture','package':self.package}
        self.client=SimpleNamespace(readiness=lambda:self.response)

    def check(self):
        return advanced_preflight(self.config,self.ledger,self.client,workflow_root=self.workflows)

    def test_exact_package_and_workflows_pass_without_host_service_calls(self):
        self.assertTrue(self.check()['ok'])
        self.assertEqual(len(self.package['profiles']),2)

    def test_changed_image_policy_limits_and_command_refuse(self):
        original=copy.deepcopy(self.package)
        for section,key,value in (('profiles','image','agent:latest'),('profiles','memory_mb',8192),
                ('launch_policies','command',['/bin/sh']),('launch_policies','context_match',{})):
            self.package=copy.deepcopy(original)
            next(iter(self.package[section].values()))[key]=value
            self.response['package']=self.package
            self.assertFalse(self.check()['ok'],key)

    def test_changed_workflow_and_missing_policy_refuse(self):
        path=self.workflows/'refine.json';path.write_text('{}')
        self.assertIn('reviewed workflow mismatch: refine',self.check()['errors'])
        self.config.paths['policy'].unlink();self.assertFalse(self.check()['ok'])

    def test_wrong_deployment_or_non_boolean_admission_refuses(self):
        for change in ({'ready':1},{'ready':False},{'deployment_id':'foreign'}):
            self.response.update(change);self.assertFalse(self.check()['ok'])

    def test_executor_loss_returns_held_report(self):
        def unavailable():raise TimeoutError()
        self.client.readiness=unavailable
        self.assertIn('executor readiness unavailable',self.check()['errors'])

    def test_shared_verifier_image_keeps_distinct_suite_policy(self):
        data=policy();second=copy.deepcopy(data['suites'][0]);second['id']='other';second['cwd']='tests'
        data['suites'].append(second)
        result=advanced_execution_package(Policy.from_mapping(data),self.config.coding_model)
        self.assertEqual(len(result['profiles']),3)
        self.assertEqual(len(result['launch_policies']),3)
