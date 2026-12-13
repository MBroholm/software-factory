"""Qualification keeps protected launch checks separate from fixture defaults."""
import copy
import json
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import Mock,patch

from factory.executor import native_controller as controller
from factory.executor.identity import digest


class NativeController(unittest.TestCase):
    def setUp(self):
        self.suite={'image':'verifier@sha256:'+'a'*64,'argv':['fixed']}
        self.match={'policy_hash':'b'*64,'suite':self.suite,'suite_id':'core'}
        self.profile={'image':self.suite['image'],'stage':'verification','policy_id':'core','cpu':.5,'memory_mb':128,'pids':32,'task_bytes':67108864}
        self.config={'launch_policies':{'core':{'stage':'verification','image_id':'verifier','context_match':self.match}},'profiles':{'verifier.core':self.profile}}
        self.selection={'case':'boundary','campaign':True,'issue_native_receipts':True,'native_policy_id':'core'}

    def test_exact_protected_policy_and_context_replace_fixture_placeholders(self):
        context,cfg=controller.registration(self.config,self.selection,'verification',self.suite,110,100,qualification=controller.Qualification())
        self.assertEqual(context['policy_hash'],'b'*64);self.assertEqual(context['suite_id'],'core')
        self.assertEqual((cfg['image_id'],cfg['policy_id']),('verifier','core'))
        self.assertEqual(cfg['context_ref'],digest(context));self.assertEqual((context['attempt_deadline'],context['stage_deadline']),(110,100))

    def test_agent_uses_protected_profile_and_retains_approved_probe_payload(self):
        model={'model':'gpt-6.1-sol','reasoning_effort':'low','auth_mode':'chatgpt'}
        config={'launch_policies':{'coding':{'stage':'agent','image_id':'agent','context_match':{'policy_hash':'c'*64,'coding_model':model}}},
                'profiles':{'agent.coding':{'image':'agent@sha256:'+'d'*64,'stage':'agent','policy_id':'coding'}}}
        selection={'case':'agent','campaign':True,'issue_native_receipts':True}
        context,cfg=controller.registration(config,selection,'agent',self.suite,175,165,qualification=controller.Qualification())
        self.assertEqual(context['image'],config['profiles']['agent.coding']['image']);self.assertEqual(context['coding_model'],model)
        self.assertEqual(context['policy_hash'],'c'*64);self.assertNotIn('suite',context);self.assertIn('approved_payload',context)
        self.assertEqual((cfg['image_id'],cfg['policy_id']),('agent','coding'));self.assertEqual(cfg['context_ref'],digest(context))

    def test_missing_ambiguous_or_mismatched_policy_is_refused(self):
        for change in ('missing','ambiguous','mismatch'):
            config=copy.deepcopy(self.config);selection=copy.deepcopy(self.selection)
            if change=='missing':selection['native_policy_id']='absent'
            if change=='ambiguous':
                selection.pop('native_policy_id');config['launch_policies']['another']=copy.deepcopy(config['launch_policies']['core'])
            if change=='mismatch':config['profiles']['verifier.core']['stage']='agent'
            with self.subTest(change=change),self.assertRaises(ValueError):controller.Qualification().profile(config,selection,'verification')

    def test_fixture_call_keeps_original_profile_and_context_without_adapter(self):
        context,cfg=controller.registration({},self.selection,'verification',self.suite,110,100)
        self.assertEqual(context['policy_hash'],'a'*64);self.assertNotIn('suite_id',context)
        self.assertEqual((cfg['image_id'],cfg['policy_id']),('verifier','boundary'));self.assertEqual(cfg['context_ref'],digest(context))

    def test_fixed_verifier_command_still_validates_production_context_first(self):
        original=Mock();runtime=SimpleNamespace(storage=SimpleNamespace(resolve_context=original))
        controller.Qualification().verifier(runtime)
        result=runtime.storage.resolve_context('original-job',self.profile,{'original':'context'})
        original.assert_called_once_with('original-job',self.profile,{'original':'context'})
        self.assertEqual(result['command'][2],'/opt/factory/harness.py')
        self.assertEqual(json.loads(result['environment']['FACTORY_NATIVE_EXPECTED']),{k:self.profile[k] for k in ('cpu','memory_mb','pids','task_bytes')})
        original.side_effect=ValueError('protected context mismatch')
        with self.assertRaisesRegex(ValueError,'protected context mismatch'):runtime.storage.resolve_context('job',self.profile,{})

    def test_service_lock_refuses_competing_controller_before_runtime_creation(self):
        import fcntl
        with tempfile.TemporaryDirectory() as folder:
            lock=Path(folder)/'.service.lock';lock.touch()
            with lock.open('r+') as held:
                fcntl.flock(held,fcntl.LOCK_EX|fcntl.LOCK_NB)
                with patch.object(controller,'load_config',return_value={'state_root':folder}),patch.object(controller.Path,'read_text',return_value=json.dumps(self.selection)),patch.object(controller,'run') as run:
                    with self.assertRaises(BlockingIOError):controller.qualify()
                    run.assert_not_called()

    def test_lock_released_after_failed_probe_and_no_retry_occurs(self):
        import fcntl
        with tempfile.TemporaryDirectory() as folder:
            lock=Path(folder)/'.service.lock';lock.touch()
            with patch.object(controller,'load_config',return_value={'state_root':folder}),patch.object(controller.Path,'read_text',return_value=json.dumps(self.selection)),patch.object(controller,'run',side_effect=ValueError('probe failed')) as run:
                with self.assertRaisesRegex(ValueError,'probe failed'):controller.qualify()
                self.assertEqual(run.call_count,1)
            with lock.open('r+') as fd:fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)

    def test_qualification_rejects_resource_recovery_and_non_receipt_selections(self):
        for delta in ({'recover':True},{'probe_stage':'agent'},{'case':'oom'},{'campaign':False},{'issue_native_receipts':False}):
            with self.subTest(delta=delta),patch.object(controller,'load_config',return_value={}),patch.object(controller.Path,'read_text',return_value=json.dumps({**self.selection,**delta})),patch.object(controller,'run') as run:
                with self.assertRaisesRegex(ValueError,'Fixed qualification'):controller.qualify()
                run.assert_not_called()
