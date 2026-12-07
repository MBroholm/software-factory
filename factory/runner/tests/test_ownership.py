"""Durable package acceptance and shared deployment lock; no services/network."""
from pathlib import Path
import shutil
import json
import tempfile
from types import SimpleNamespace
import unittest
import uuid
from support import Clock
from factory_runner.ledger import Ledger,Conflict
from factory_runner.lifecycle import pause
from factory_runner.ownership import DeploymentOwnership,accept_deployment,accepted_deployment,resume_deployment,accepted_executor


class Ownership(unittest.TestCase):
    def setUp(self):
        temporary=tempfile.TemporaryDirectory();self.addCleanup(temporary.cleanup);self.root=Path(temporary.name)
        self.ledger=Ledger(self.root/'ledger',Clock());pause(self.ledger)
        lock=self.root/'owner.lock';lock.touch(mode=0o600)
        self.config=SimpleNamespace(deployment_id=str(uuid.uuid4()),ownership_file=lock,
            repository='test/fixture',owner_id=7,target_kind='isolated-test',target_identity='test/fixture',
            runner_image='runner@sha256:'+'a'*64,policy_hash='b'*64,workflow_hashes={k:'c'*64 for k in ('refine','reserve','collect','track')},
            paths={'ledger':self.root/'ledger','work':self.root/'work'},credentials={},execution_config='/run/factory-execution/executor.json',
            coding_model={'model':'gpt-6.1-sol','reasoning_effort':'low','auth_mode':'chatgpt'})
        lock.write_text(json.dumps({'version':1,'deployment_id':self.config.deployment_id,'nonce':str(uuid.uuid4())}))
        self.proof={'source_manifest_sha256':'d'*64,'workers_stopped':True,'launch_path_disabled':True,'owner_reference':'synthetic current-deployment quiescence'}

    def test_two_controllers_cannot_own_same_deployment_even_with_different_ledgers(self):
        first=DeploymentOwnership(self.config);self.addCleanup(first.close)
        with self.assertRaises(Conflict):DeploymentOwnership(self.config)

    def test_acceptance_is_explicit_paused_and_bound_to_package_and_inodes(self):
        self.assertFalse(accepted_deployment(self.ledger,self.config))
        accept_deployment(self.ledger,self.config,self.proof,'owner reviewed fixed test package')
        self.assertTrue(accepted_deployment(self.ledger,self.config))
        self.config.runner_image='runner@sha256:'+'e'*64
        self.assertFalse(accepted_deployment(self.ledger,self.config))

    def test_copied_ledger_or_replaced_lock_cannot_reuse_old_acceptance(self):
        accept_deployment(self.ledger,self.config,self.proof,'test acceptance')
        copied=self.root/'copied';shutil.copyfile(self.ledger.path,copied)
        self.assertFalse(accepted_deployment(Ledger(copied),self.config))
        self.config.ownership_file.unlink();self.config.ownership_file.touch(mode=0o600)
        self.assertFalse(accepted_deployment(self.ledger,self.config))

    def test_unpaused_or_missing_worker_proof_cannot_accept(self):
        with self.ledger.tx() as c:c.execute('UPDATE control SET paused=0')
        with self.assertRaises(Conflict):accept_deployment(self.ledger,self.config,self.proof,'test')
        pause(self.ledger)
        for key in ('workers_stopped','launch_path_disabled'):
            with self.assertRaises(ValueError):accept_deployment(self.ledger,self.config,{**self.proof,key:False},'test')
        self.assertFalse(accepted_deployment(self.ledger,self.config))

    def test_unknown_broker_write_blocks_acceptance_without_erasing_history(self):
        import json
        with self.ledger.tx() as c:
            c.execute("INSERT INTO advanced_events(kind,identity,body,recorded_at) VALUES('broker_effect','effect',?,1)",(json.dumps({'request_id':'request'}),))
            c.execute("INSERT INTO advanced_events(kind,identity,body,recorded_at) VALUES('broker_request','request',?,1)",(json.dumps({'state':'unknown'}),))
        with self.assertRaises(Conflict):accept_deployment(self.ledger,self.config,self.proof,'test')
        self.assertEqual(len(self.ledger.evidence_history('broker_request','request')),1)

    def test_lock_replacement_invalidates_live_owner_and_symlink_is_refused(self):
        owner=DeploymentOwnership(self.config);self.addCleanup(owner.close)
        self.assertTrue(owner.valid())
        self.config.ownership_file.rename(self.root/'held.lock');self.config.ownership_file.touch(mode=0o600)
        self.assertFalse(owner.valid())
        self.config.ownership_file.unlink();self.config.ownership_file.symlink_to(self.root/'held.lock')
        with self.assertRaises(Conflict):DeploymentOwnership(self.config)

    def test_owner_resume_binds_exact_executor_package_and_new_acceptance_fences_old_resume(self):
        accept_deployment(self.ledger,self.config,self.proof,'first acceptance')
        self.assertFalse(accepted_executor(self.ledger,self.config,'f'*64))
        resume_deployment(self.ledger,self.config,'f'*64,'owner resume after actual preflight')
        self.assertTrue(accepted_executor(self.ledger,self.config,'f'*64))
        self.assertFalse(accepted_executor(self.ledger,self.config,'e'*64))
        pause(self.ledger)
        accept_deployment(self.ledger,self.config,self.proof,'new acceptance')
        self.assertFalse(accepted_executor(self.ledger,self.config,'f'*64))
