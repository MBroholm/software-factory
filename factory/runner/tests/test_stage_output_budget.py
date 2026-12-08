"""Full-source output capacity is checked before job registration/model launch."""
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
import uuid
from unittest.mock import patch
from factory_runner.execution import StageExecution
from factory.executor.task_files import export_bundle


class UploadReached(Exception):
    pass


class Budget(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        root=Path(self.tmp.name)
        (root/'unchanged-source').write_bytes(b'x'*(9*1024*1024))
        self.bundle,self.receipt=export_bundle(root)
        self.uploads=[];self.registered=[]
        def upload(*args,**kwargs):
            self.uploads.append(args)
            raise UploadReached()
        self.client=SimpleNamespace(clock=lambda:100.0,upload_input=upload)
        self.ledger=SimpleNamespace(get=lambda id:{'deadline':1000.0},slot=lambda:{'generation':1})

    def run_stage(self,limit):
        policy=SimpleNamespace(data={'limits':{'output_bytes':limit}},policy_hash='a'*64)
        stage=StageExecution(self.client,self.ledger,None,policy,str(uuid.uuid4()))
        return stage._stage(str(uuid.uuid4()),'agent',self.bundle,self.receipt,
                            {'image':'factory-agent@sha256:'+'b'*64},deadline=900.0,
                            on_registered=self.registered.append,cancelled=lambda:False)

    def test_existing_source_larger_than_output_budget_is_refused_before_any_job_or_upload(self):
        with self.assertRaisesRegex(ValueError,'complete task snapshot exceeds output budget'):
            self.run_stage(8*1024*1024)
        self.assertEqual(self.registered,[])
        self.assertEqual(self.uploads,[])

    def test_reviewed_larger_budget_accepts_same_source_for_staging(self):
        with self.assertRaises(UploadReached):
            self.run_stage(32*1024*1024)
        self.assertEqual(len(self.registered),1)
        self.assertEqual(len(self.uploads),1)

    def test_failed_agent_reports_exit_before_parsing_empty_model_result(self):
        policy=SimpleNamespace(data={'limits':{'stage_timeout':100},'agent_image':'fixture'},policy_hash='a'*64)
        stage=StageExecution(self.client,self.ledger,None,policy,str(uuid.uuid4()))
        for exit_code,oom in ((1,False),(137,True)):
            stopped={'stopped_proof':{'inspection':{'exit_code':exit_code,'oom_killed':oom}}}
            with self.subTest(exit_code=exit_code),patch.object(stage,'_stage',return_value=({},stopped,{},b'')):
                with self.assertRaisesRegex(ValueError,'Coding agent failed.*Inspect the retained task log'):
                    stage.run_agent({},str(uuid.uuid4()),deadline=900,on_registered=lambda r:None,
                                    cancelled=lambda:False,input_bundle=b'',input_receipt={})
