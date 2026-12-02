"""Stale/copied stores cannot erase newer history or uncertain commits."""
import copy
from pathlib import Path
import shutil
import unittest
from unittest.mock import patch
import test_advanced_ownership as fixtures
from factory_runner.ledger import Ledger,Conflict
from factory_runner.ownership import accept_deployment,accepted_deployment
from factory_runner.state_fence import StateFence,attach


class HistoryFence(unittest.TestCase):
    def setUp(self):
        self.base=fixtures.Ownership('test_acceptance_is_explicit_paused_and_bound_to_package_and_inodes');self.base.setUp();self.addCleanup(self.base.doCleanups)
        self.ledger=self.base.ledger;self.config=self.base.config
        accept_deployment(self.ledger,self.config,self.base.proof,'initial fixture acceptance')
        self.fence=self.ledger.fence

    def copied(self,name):
        path=self.base.root/name;shutil.copyfile(self.ledger.path,path)
        return Ledger(path),copy.deepcopy(self.config)

    def test_stale_copy_refused_even_when_owner_changes_target_paths(self):
        clone,config=self.copied('old-copy');config.paths['ledger']=Path(clone.path)
        self.ledger.append_advanced('artifact','newer',{'retained':'new history'})
        with self.assertRaisesRegex(Conflict,'forget newer'):
            accept_deployment(clone,config,self.base.proof,'cannot bless stale copy')
        self.assertTrue(self.fence.valid())
        self.assertEqual(len(self.ledger.advanced_history('artifact','newer')),1)

    def test_exact_current_copy_can_transfer_and_old_store_becomes_write_fenced(self):
        self.ledger.append_advanced('artifact','latest',{'retained':'current'})
        clone,config=self.copied('current-copy');config.paths['ledger']=Path(clone.path)
        accept_deployment(clone,config,self.base.proof,'explicit stopped owner transfer')
        self.assertTrue(accepted_deployment(clone,config));self.assertFalse(accepted_deployment(self.ledger,self.config))
        with self.assertRaises(Conflict):self.ledger.append_advanced('artifact','old-writer',{'bad':'stale owner'})
        self.assertEqual(self.ledger.advanced_history('artifact','old-writer'),[])

    def test_lost_confirmation_only_completes_forward_from_exact_committed_history(self):
        with patch.object(self.fence,'confirm',side_effect=OSError('synthetic confirmation loss')):
            with self.assertRaises(OSError):self.ledger.append_advanced('artifact','committed',{'retained':True})
        self.assertIsNotNone(self.fence._read()['pending'])
        self.assertTrue(self.fence.valid());self.assertIsNone(self.fence._read()['pending'])
        self.assertEqual(len(self.ledger.advanced_history('artifact','committed')),1)

    def test_failed_sql_commit_keeps_pending_fence_instead_of_resetting_to_old_history(self):
        original=self.ledger.connect
        class FailingCommit:
            def __init__(self):self.c=original()
            def __getattr__(self,name):return getattr(self.c,name)
            def commit(self):raise OSError('synthetic commit failure')
        with patch.object(self.ledger,'connect',side_effect=FailingCommit):
            with self.assertRaises(OSError):self.ledger.append_advanced('artifact','not-committed',{'proposed':True})
        self.assertFalse(self.fence.valid());self.assertIsNotNone(self.fence._read()['pending'])
        self.assertEqual(self.ledger.advanced_history('artifact','not-committed'),[])
        from factory_runner.lifecycle import pause
        pause(self.ledger) # Metadata pause remains possible; no history is discarded.
        self.assertIsNotNone(self.fence._read()['pending'])

    def test_late_old_confirmation_cannot_overwrite_a_newer_fence(self):
        held=[];original=self.fence.confirm
        with patch.object(self.fence,'confirm',side_effect=lambda ticket:held.append(ticket)):
            self.ledger.append_advanced('artifact','first',{'first':True})
        self.ledger.append_advanced('artifact','second',{'second':True})
        latest=self.fence._read();original(held[0])
        self.assertEqual(self.fence._read(),latest);self.assertTrue(self.fence.valid())
