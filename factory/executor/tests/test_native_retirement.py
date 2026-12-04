"""Campaign slot reuse is fenced to an issued, stopped native execution."""
from pathlib import Path
import runpy
import unittest
from unittest.mock import patch,Mock
from factory.executor.tests import test_native_issuer as fixtures
from factory.executor.registry import Held


class BeforeQuotaAccess(Exception):pass


class NativeRetirement(unittest.TestCase):
    def setUp(self):
        self.base=fixtures.NativeIssuance('test_exact_native_job_issues_six_facts_but_cannot_complete_missing_agent_probes')
        self.base.setUp();self.addCleanup(self.base.doCleanups)
        self.main=runpy.run_path(str(Path('factory/tests/integration/fixtures/isolation/recycle_workspace.py')))['main']
        self.pool=Mock(side_effect=BeforeQuotaAccess)
        self.globals=patch.dict(self.main.__globals__,{'load_config':lambda path:self.base.config,
            'Registry':lambda *args:self.base.registry,'QuotaPool':self.pool})
        self.globals.start();self.addCleanup(self.globals.stop)

    def test_unissued_job_cannot_return_a_campaign_slot(self):
        with patch('factory.executor.task_files.validate_bundle',return_value={'task/ordinary.py':(0,'file',b'untrusted')}):
            with self.assertRaises(Held):self.main(self.base.ref['job_id'])
        self.pool.assert_not_called()

    def test_issued_exact_current_native_job_passes_guard_before_quota_access(self):
        self.base.issuer.verifier(self.base.ref['job_id'])
        with self.assertRaises(BeforeQuotaAccess):self.main(self.base.ref['job_id'])
        self.pool.assert_called_once()

    def test_failed_or_changed_collection_cannot_return_slot(self):
        self.base.issuer.verifier(self.base.ref['job_id']);self.base.issuer.fail()
        with self.assertRaises(Held):self.main(self.base.ref['job_id'])
        self.pool.assert_not_called()

    def test_exact_stopped_native_probe_may_retire_even_if_positive_control_failed(self):
        with self.assertRaises(BeforeQuotaAccess):self.main(self.base.ref['job_id'])
        self.pool.assert_called_once()
