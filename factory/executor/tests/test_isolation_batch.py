"""Standalone batch planning stays private and cannot select arbitrary commands."""
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[3]
spec=importlib.util.spec_from_file_location('isolation_batch',ROOT/'factory/tests/integration/batch-isolation.py')
batch=importlib.util.module_from_spec(spec);spec.loader.exec_module(batch)

class IsolationBatch(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory();self.addCleanup(tmp.cleanup);self.root=Path(tmp.name)
        self.storage=self.root/'storage';self.storage.mkdir(mode=0o700)
        marker=self.storage/'.deployment.json';marker.write_text(json.dumps({'deployment_id':batch.DEPLOYMENT}));marker.chmod(0o600)
        self.config={'version':1,'context':'factory-isolated','deployment_id':batch.DEPLOYMENT,'daemon_id':'fixture',
            'storage_root':str(self.storage),'cases':['boundary','clock'],'reuse_full_deadline':None}
        self.path=self.root/'batch.json';self.write()
    def write(self):self.path.write_text(json.dumps(self.config));self.path.chmod(0o600)
    def test_explicit_closed_cases_and_no_execute_during_plan(self):
        with patch.object(batch.subprocess,'run',side_effect=AssertionError('no execution during plan')):
            self.assertEqual(batch.load(self.path)['cases'],['boundary','clock'])
            self.assertEqual(batch.command('boundary',self.config),['probe-quota-job.py','--case','local-boundary','--storage-root',str(self.storage)])
        with self.assertRaises(ValueError):batch.command('arbitrary-script.py',self.config)
    def test_operational_rootful_unknown_and_implicit_live_model_refused(self):
        for field,value in [('context','default'),('deployment_id','operational'),('cases',['agent']),
                ('cases',['network','network']),('cases',[]),('cases',['shell']),('version',True)]:
            with self.subTest(field=field,value=value):
                old=self.config[field];self.config[field]=value;self.write()
                with self.assertRaises(ValueError):batch.load(self.path)
                self.config[field]=old
    def test_shared_or_symlink_configuration_and_pool_mismatch_refused(self):
        self.path.chmod(0o644)
        with self.assertRaises(ValueError):batch.load(self.path)
        self.write();link=self.root/'link';link.symlink_to(self.path)
        with self.assertRaises(ValueError):batch.load(link)
        self.config['storage_root']=str(self.root/'storage/../storage');self.write()
        with self.assertRaises(ValueError):batch.load(self.path)
    def test_failed_driver_is_not_retried_or_retired(self):
        result=batch.subprocess.CompletedProcess([],2,b'',b'synthetic failure')
        with patch.object(batch.subprocess,'run',return_value=result) as run:
            with self.assertRaises(ValueError):batch.execute('boundary',self.config,self.root)
            self.assertEqual(run.call_count,1)
        self.assertEqual((self.root/'boundary.log').stat().st_mode&0o077,0)
    def test_short_deadline_receipt_never_counts_as_full_duration(self):
        folder=self.root/'private/deadline';folder.mkdir(parents=True)
        e=folder/'evidence.json';e.write_text(json.dumps({'fixture':'deadline','duration':3}));e.chmod(0o600)
        r=folder/'supervisor.json';r.write_text(json.dumps({'duration':3}));r.chmod(0o600)
        with patch.object(batch,'PRIVATE',folder.parent):
            with self.assertRaises(ValueError):batch.long_receipt(e)

    def test_partial_selection_never_hides_unrun_inventory(self):
        c=batch.coverage(['network','clock'])
        self.assertIn('private-files',c['selected_probes'])
        self.assertIn('full-deadline',c['not_run_probes'])
        self.assertEqual(len(batch.coverage(batch.CASES)['selected_probes']),17)
        self.assertEqual(batch.coverage(batch.CASES)['not_run_probes'],[])
