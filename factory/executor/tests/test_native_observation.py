"""Transient read uncertainty must not relaunch or prematurely cancel a probe."""
import importlib.util
from pathlib import Path
from types import SimpleNamespace
import unittest
from unittest.mock import Mock,patch,call

spec=importlib.util.spec_from_file_location('native_controller',Path('factory/tests/integration/fixtures/isolation/executor_driver.py'))
controller=importlib.util.module_from_spec(spec);spec.loader.exec_module(controller)


class NativeObservation(unittest.TestCase):
    def test_unknown_read_reconciles_same_job_without_relaunch_or_new_deadline(self):
        jobs=SimpleNamespace(observe=Mock(side_effect=[{'state':'unknown'},{'state':'running'},{'state':'stopped'}]))
        sample=Mock()
        with patch.object(controller.time,'time',side_effect=[100,101,102]),patch.object(controller.time,'sleep'):
            result,unknown=controller.observe_native(SimpleNamespace(jobs=jobs),'same-job',110,sample)
        self.assertEqual(result,{'state':'stopped'});self.assertEqual(unknown,1)
        self.assertEqual(jobs.observe.call_args_list,[call('same-job')]*3)
        self.assertEqual(sample.call_count,3)

    def test_persistent_uncertainty_still_stops_at_original_deadline(self):
        jobs=SimpleNamespace(observe=Mock(return_value={'state':'unknown'}))
        with patch.object(controller.time,'time',side_effect=[100,101,111]),patch.object(controller.time,'sleep'):
            with self.assertRaisesRegex(ValueError,'original native execution deadline'):
                controller.observe_native(SimpleNamespace(jobs=jobs),'same-job',110,lambda:None)
        self.assertEqual(jobs.observe.call_count,2)
