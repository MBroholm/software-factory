"""One fixed installed recovery entry, data-only transport and explicit apply."""
import argparse
import copy
import io
import json
from pathlib import Path
import subprocess
import tempfile
from types import SimpleNamespace
import unittest
import uuid
from unittest.mock import Mock, patch

from factory.setup import task_recovery as host
from factory_runner import task_recovery as runner
from factory_runner.ledger import Conflict


class TaskRecoveryCLI(unittest.TestCase):
    def setUp(self):
        self.id=str(uuid.uuid4())
        self.owner='Owner reviewed "quoted" context; $(no shell) and æ'
        self.v={'project':'software-factory','repository':'MBroholm/software-factory','compose_env':'fixture.env',
                'workflow_ids':{k:k for k in ('refine','reserve','collect','track')}}
        self.snapshot={'workflows':[{'id':k,'active':False,'activeVersionId':None} for k in self.v['workflow_ids']],
                       'guard':[{'key':'global','busy':0}], 'active':[],
                       'failed':{'id':42,'workflowId':'collect','status':'error'}}
        self.runtime=SimpleNamespace(compose=['docker','compose'],n8n=Mock(return_value=self.snapshot))
    def args(self,kind='not-started',apply=False):
        argv=[kind,'--attempt',self.id,'--owner-record',self.owner]
        if kind=='failure-publication':argv+=['--execution','42']
        if apply:argv+=['--apply']
        return host.arguments(argv)
    def launch(self,args,returncode=0,stderr='',stdout='{"verified":true}'):
        calls=Mock(side_effect=[SimpleNamespace(returncode=0),SimpleNamespace(returncode=returncode,stderr=stderr,stdout=stdout)])
        with patch.object(host,'metadata_path',return_value=Path('fixture')),patch.object(host,'private_json',return_value=self.v),patch.object(host,'Runtime',return_value=self.runtime),patch.object(host.subprocess,'run',calls):
            value=host.launch(args)
        return value,calls

    def test_explicit_kind_and_required_identity_are_validated_before_any_transport(self):
        for argv in (['--attempt',self.id,'--owner-record','review'],
                     ['not-started','--attempt','not-uuid','--owner-record','review'],
                     ['failure-publication','--attempt',self.id,'--owner-record','review'],
                     ['not-started','--attempt',self.id,'--execution','42','--owner-record','review'],
                     ['not-started','--attempt',self.id,'--owner-record',' ']):
            with self.subTest(argv=argv),patch('sys.stderr',io.StringIO()),self.assertRaises(SystemExit):host.arguments(argv)
        self.assertFalse(self.args().apply)
        legacy=host.arguments(['--attempt',self.id,'--owner-record','review'],kind='not-started')
        self.assertEqual(legacy.kind,'not-started')

    def test_transport_uses_installed_module_and_json_stdin_never_python_source(self):
        value,calls=self.launch(self.args())
        command=calls.call_args_list[-1].args[0]
        self.assertEqual(command[:7],['docker','compose','exec','-T','runner','python','-m'])
        self.assertEqual(command[7],'factory_runner.task_recovery')
        self.assertNotIn('-c',command);self.assertNotIn('--apply',command)
        self.assertEqual(command[command.index('--owner-record')+1],self.owner)
        metadata=json.loads(calls.call_args_list[-1].kwargs['input'])
        self.assertEqual(metadata,{'workflows':self.snapshot['workflows'],'rows':self.snapshot['guard'],'writers':[]})
        self.assertTrue(value['verified']);self.runtime.n8n.assert_called_once_with(execution_id=None)
        self.assertNotIn('shell',calls.call_args_list[-1].kwargs)

    def test_failure_publication_selects_exact_collect_execution_and_apply_is_explicit(self):
        _,calls=self.launch(self.args('failure-publication',True))
        command=calls.call_args_list[-1].args[0];self.assertIn('--apply',command)
        self.assertEqual(command[command.index('--execution')+1],'42')
        metadata=json.loads(calls.call_args_list[-1].kwargs['input'])
        self.assertEqual(metadata['collect_workflow_id'],'collect');self.assertEqual(metadata['failed'],self.snapshot['failed'])
        for change in ({'id':43},{'workflowId':'refine'},{'status':'success'}):
            with self.subTest(change=change):
                self.runtime.n8n.return_value={**self.snapshot,'failed':{**self.snapshot['failed'],**change}}
                with self.assertRaisesRegex(ValueError,'Exact failed Collect'):self.launch(self.args('failure-publication',True))
        self.runtime.n8n.return_value=self.snapshot

    def test_missing_installed_module_and_ambiguous_failures_do_not_fall_back_or_replay(self):
        for error,expected in [('No module named factory_runner.task_recovery','Installed runner lacks'),
                               ('Task recovery refused: uncertain broker effects','uncertain broker effects'),
                               ('secret upstream body','Installed recovery failed')]:
            with self.subTest(error=error),self.assertRaisesRegex(ValueError,expected):self.launch(self.args(),1,error)
        with self.assertRaisesRegex(ValueError,'inspect original writes'):self.launch(self.args(),stdout='not-json: secret body')

    def test_metadata_bound_refuses_before_invoking_recovery(self):
        self.runtime.n8n.return_value={**self.snapshot,'active':[{'id':'x'*host.MAX_METADATA}]}
        with self.assertRaisesRegex(ValueError,'exceeds recovery bound'):self.launch(self.args())

    def test_entry_refuses_invalid_or_oversized_stdin_before_runtime_initialization(self):
        for raw in (b'[]',b'x'*(host.MAX_METADATA+1),b'private malformed payload'):
            with self.subTest(size=len(raw)),patch.object(runner.sys,'stdin',SimpleNamespace(buffer=io.BytesIO(raw))),patch.object(runner,'run',side_effect=AssertionError('must not initialize')):
                with self.assertRaises(SystemExit) as result:runner.main(['not-started','--attempt',self.id,'--owner-record','review'])
                self.assertIn('Task recovery stopped',str(result.exception));self.assertNotIn('private malformed',str(result.exception))

    def test_missing_ledger_does_not_initialize_history_or_jobs(self):
        with tempfile.TemporaryDirectory() as folder:
            p=Path(folder)/'missing-ledger';config=SimpleNamespace(paths={'ledger':p})
            with patch('factory_runner.config.Config.load',return_value=config),patch('factory_runner.ledger.Ledger',side_effect=AssertionError('no initialization')),patch('factory_runner.execution.LocalExecution.from_config',side_effect=AssertionError('no jobs')):
                with self.assertRaisesRegex(Conflict,'Retained ledger required'):runner.run(self.args(),{})
            self.assertFalse(p.exists())

    def test_runtime_preflight_is_required_and_client_closes_on_refusal_or_dispatch(self):
        with tempfile.TemporaryDirectory() as folder:
            p=Path(folder)/'ledger';p.touch()
            config=SimpleNamespace(paths={'ledger':p},execution_config='protected-executor',repository='test/fixture',owner_id=7,credentials={'github_orchestrator':'private-token-path'})
            client=Mock();ledger=Mock();policy=Mock()
            with patch('factory_runner.config.Config.load',return_value=config) as load,patch('factory_runner.state_validation.validate_database') as validate,patch('factory_runner.ledger.Ledger',return_value=ledger),patch('factory_runner.state_fence.attach'),patch('factory_runner.execution.LocalExecution.from_config',return_value=client),patch('factory_runner.broker_policy.BrokerPolicy',return_value=policy),patch('factory_runner.github_broker.Broker'),patch('factory_runner.config.preflight',return_value={'ok':False}) as preflight,patch('factory_runner.failure_recovery.recover_not_started',return_value={'verified':True}) as recover:
                with self.assertRaisesRegex(Conflict,'readiness required'):runner.run(self.args(),{})
                recover.assert_not_called();client.close.assert_called_once()
                load.assert_called_with('/run/factory/runner.toml');validate.assert_called_with(p)
                preflight.return_value={'ok':True};client.reset_mock()
                self.assertEqual(runner.run(self.args(),{'fixture':'metadata'}),{'verified':True})
                self.assertEqual(recover.call_args.args[-4:],({'fixture':'metadata'},self.id,self.owner,False))
                client.close.assert_called_once()
                with patch('factory_runner.failure_recovery.recover_failure_publication',return_value={'verified':True}) as publication:
                    self.assertEqual(runner.run(self.args('failure-publication'),{'fixture':'metadata'}),{'verified':True})
                    self.assertEqual(publication.call_args.args[-5:],({'fixture':'metadata'},self.id,'42',self.owner,False))


class RefinementLeaseCLI(unittest.TestCase):
    def setUp(self):
        TaskRecoveryCLI.setUp(self)
        self.snapshot['guard']=[{'key':'global','busy':1,'execution_id':'24','issue_number':1}]
        self.snapshot['selected_executions']=[{'id':21,'status':'error','workflowId':'refine'},
                                              {'id':24,'status':'error','workflowId':'refine'}]
    def args(self,apply=False):
        argv=['refinement-lease','--issue','1','--previous-execution','21','--failed-execution','24','--owner-record',self.owner]
        if apply:argv+=['--apply']
        return host.arguments(argv)
    def launch(self,args,**kwargs): return TaskRecoveryCLI.launch(self,args,**kwargs)

    def test_exact_refinement_pair_uses_data_only_transport_without_attempt_flags(self):
        _,calls=self.launch(self.args(True));command=calls.call_args_list[-1].args[0]
        self.assertIn('refinement-lease',command);self.assertNotIn('--attempt',command);self.assertNotIn('--execution',command)
        self.assertEqual(command[command.index('--issue')+1],'1');self.assertIn('--apply',command)
        self.assertEqual(calls.call_args_list[-1].kwargs['timeout'],30)
        self.runtime.n8n.assert_called_once_with(execution_ids=['21','24'])
        metadata=json.loads(calls.call_args_list[-1].kwargs['input'])
        self.assertEqual(metadata['failed'],self.snapshot['selected_executions'])
        self.assertEqual(metadata['rows'][0]['busy'],1)

    def test_wrong_workflow_status_or_missing_execution_is_refused_before_runner(self):
        for change in ('workflow','status','id','missing'):
            with self.subTest(change=change):
                snapshot=copy.deepcopy(self.snapshot)
                if change=='workflow':snapshot['selected_executions'][0]['workflowId']='collect'
                if change=='status':snapshot['selected_executions'][0]['status']='success'
                if change=='id':snapshot['selected_executions'][0]['id']=99
                if change=='missing':snapshot['selected_executions'].pop()
                self.runtime.n8n.return_value=snapshot
                with self.assertRaisesRegex(ValueError,'Both exact failed Refine'):self.launch(self.args(True))
        self.runtime.n8n.return_value=self.snapshot

    def test_refinement_flags_cannot_be_mixed_into_failed_task_cases(self):
        valid=['refinement-lease','--issue','1','--previous-execution','21','--failed-execution','24','--owner-record','review']
        invalid=[valid+['--attempt',self.id],valid+['--execution','42'],
                 ['not-started','--attempt',self.id,'--issue','1','--owner-record','review'],
                 ['refinement-lease','--issue','1','--previous-execution','21','--failed-execution','21','--owner-record','review'],
                 ['refinement-lease','--issue','0','--previous-execution','21','--failed-execution','24','--owner-record','review']]
        for argv in invalid:
            with self.subTest(argv=argv),patch('sys.stderr',io.StringIO()),self.assertRaises(SystemExit):host.arguments(argv)

    def test_older_runner_rejecting_new_kind_requires_package_adoption_not_fallback(self):
        with self.assertRaisesRegex(ValueError,'does not support this recovery kind'):
            self.launch(self.args(),returncode=2,stderr="task_recovery.py: error: argument kind: invalid choice: 'refinement-lease'")

    def test_lease_retirement_never_constructs_executor_or_broker_or_requires_native_ready(self):
        with tempfile.TemporaryDirectory() as folder:
            p=Path(folder)/'ledger';p.touch()
            config=SimpleNamespace(paths={'ledger':p},repository='test/fixture',owner_id=7,credentials={'github_orchestrator':'private-token-path'})
            policy=Mock();report={'verified':True,'lease_retired':True,'n8n_guard_changed':False,'github_write_attempted':False}
            with patch('factory_runner.config.Config.load',return_value=config),patch('factory_runner.state_validation.validate_database'),patch('factory_runner.ledger.Ledger'),patch('factory_runner.state_fence.attach'),patch('factory_runner.broker_policy.BrokerPolicy',return_value=policy),patch('factory_runner.execution.LocalExecution.from_config',side_effect=AssertionError('no executor')),patch('factory_runner.config.preflight',side_effect=AssertionError('no coding readiness')),patch('factory_runner.github_broker.Broker',side_effect=AssertionError('no write broker')),patch('factory_runner.refinement_recovery.recover_refinement_lease',return_value=report) as retire:
                self.assertEqual(runner.run(self.args(True),{'fixture':'metadata'}),report)
                self.assertEqual(retire.call_args.args,(policy,{'fixture':'metadata'},1,'21','24',self.owner,True))

    def test_shared_reader_binds_pair_as_data_and_preserves_old_single_projection(self):
        from factory.setup.maintenance import Runtime as RealRuntime
        runtime=RealRuntime({**self.v,'control_table_id':'fixture'})
        runtime.run=Mock(return_value=json.dumps({'workflows':self.snapshot['workflows'],'guard':self.snapshot['guard'],'active':[]}))
        runtime.n8n(execution_ids=['21','24'])
        code=runtime.run.call_args.args[0][-1]
        self.assertIn('const selected=["21", "24"]',code);self.assertIn('if(false)snapshot.failed',code)
        self.assertIn('readOnly:true',code)
        runtime.n8n(execution_id='42');self.assertIn('if(true)snapshot.failed',runtime.run.call_args.args[0][-1])
        for values in (['21','21'],['1; DELETE'],[{}],('21','24')):
            with self.subTest(values=values),self.assertRaises(ValueError):runtime.n8n(execution_ids=values)
