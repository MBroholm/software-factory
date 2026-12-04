"""Trusted process construction; no real Engine, provider or payload launch."""
import asyncio
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
from types import SimpleNamespace
import uuid
sys.path.insert(0,str(Path(__file__).resolve().parents[3]))
from factory.executor.runtime import load_config,Runtime


class RuntimeContracts(unittest.TestCase):
    def setUp(self):
        temp=tempfile.TemporaryDirectory();self.addCleanup(temp.cleanup);self.root=Path(temp.name)
        self.deployment=str(uuid.uuid4());self.state=self.root/'state';storage=self.root/'storage';storage.mkdir(mode=0o700)
        self.config={'version':1,'deployment_id':self.deployment,'daemon_id':'fixture-daemon','daemon_session':'fixture-session',
            'session_file':str(self.root/'session.json'),'engine_socket':str(self.root/'socket'),'state_root':str(self.state),
            'storage_root':str(storage),'capability_root':str(self.root/'caps'),'bearer_file':str(self.root/'bearer.json'),
            'gateway_container_id':'a'*64,'gateway_port':8080,'admission_enabled':True,
            'profiles':{'verify':{'image':'example.invalid/verifier@sha256:'+'b'*64,'stage':'verification','policy_id':'reviewed',
                'cpu':1,'memory_mb':128,'pids':32,'scratch_bytes':1048576,'output_bytes':1048576,'task_bytes':1048576}},
            'launch_policies':{'reviewed':{'stage':'verification','image_id':'verify','context_match':{'policy_hash':'c'*64},
                'command':['/usr/local/bin/python','/opt/factory/harness.py'],'environment':{},'cwd':'/workspace'}}}
        self.path=self.root/'executor.json';self.write(self.path,self.config)
        self.write(self.root/'bearer.json',{'bearer':'b'*40})
    def write(self,path,value):path.write_text(json.dumps(value));path.chmod(0o600)
    def test_config_rejects_unknown_fields_and_agent_command_override(self):
        self.assertEqual(load_config(self.path),self.config)
        self.write(self.path,{**self.config,'token':'not-allowed'})
        with self.assertRaises(ValueError):load_config(self.path)
        self.config['launch_policies']['reviewed']['stage']='agent';self.write(self.path,self.config)
        with self.assertRaises(ValueError):load_config(self.path)
    def test_configuration_alone_cannot_open_admission_but_recovery_health_exists(self):
        with patch('factory.executor.runtime.UnixHTTP'),patch('factory.executor.runtime.CgroupProbe'):
            runtime=Runtime(load_config(self.path));self.addCleanup(runtime.close)
        endpoint=next(route.endpoint for route in runtime.app.routes if route.path=='/v1/health')
        response=endpoint();body=json.loads(response.body)
        self.assertEqual(response.status_code,503);self.assertTrue(body['alive']);self.assertFalse(body['ready'])
    def test_service_configuration_does_not_include_provider_or_github_credentials(self):
        for secret_key in ('provider_auth','github_token','github_auth_path'):
            self.write(self.path,{**self.config,secret_key:'rejected'})
            with self.assertRaises(ValueError):load_config(self.path)

    def test_missing_private_preflight_receipt_preserves_recovery_health(self):
        self.config['preflight_file']=str(self.root/'not-yet-proven.json')
        self.write(self.path,self.config)
        with patch('factory.executor.runtime.UnixHTTP'),patch('factory.executor.runtime.CgroupProbe'):
            runtime=Runtime(load_config(self.path));self.addCleanup(runtime.close)
        endpoint=next(route.endpoint for route in runtime.app.routes if route.path=='/v1/health')
        response=endpoint();body=json.loads(response.body)
        self.assertEqual(response.status_code,503)
        self.assertTrue(body['alive']);self.assertFalse(body['ready'])

    def test_readiness_package_requires_admission_and_excludes_private_paths(self):
        from factory.executor.registry import Held
        with patch('factory.executor.runtime.UnixHTTP'),patch('factory.executor.runtime.CgroupProbe'):
            runtime=Runtime(load_config(self.path),admission=lambda:True);self.addCleanup(runtime.close)
        endpoint=next(route.endpoint for route in runtime.app.routes if route.path=='/v1/readiness')
        response=endpoint()
        self.assertEqual(response['deployment_id'],self.deployment)
        self.assertEqual(response['package']['profiles'],self.config['profiles'])
        self.assertNotIn(str(self.root),json.dumps(response))
        self.config['admission_enabled']=False
        runtime.config['admission_enabled']=False
        with self.assertRaises(Held):endpoint()

    def test_shutdown_records_intent_and_keeps_admission_closed(self):
        from types import SimpleNamespace
        with patch('factory.executor.runtime.UnixHTTP'),patch('factory.executor.runtime.CgroupProbe'):
            runtime=Runtime(load_config(self.path));self.addCleanup(runtime.close)
        runtime.jobs=SimpleNamespace(reconcile_all=lambda:runtime.registry.record_inventory([]))
        self.assertTrue(runtime.shutdown(budget=1)['complete'])
        self.assertFalse(runtime.config['admission_enabled'])
        with runtime.registry.transaction() as connection:
            kinds=[row[0] for row in connection.execute("SELECT kind FROM events WHERE kind LIKE 'shutdown_%'")]
        self.assertIn('shutdown_intent',kinds);self.assertIn('shutdown_observation',kinds)

    def test_failed_shutdown_reconciliation_cannot_report_success(self):
        from types import SimpleNamespace
        with patch('factory.executor.runtime.UnixHTTP'),patch('factory.executor.runtime.CgroupProbe'):
            runtime=Runtime(load_config(self.path));self.addCleanup(runtime.close)
        def failed():raise OSError('synthetic unavailable Engine')
        runtime.jobs=SimpleNamespace(reconcile_all=failed)
        self.assertFalse(runtime.shutdown(budget=1)['complete'])
        self.assertTrue(runtime.registry.unresolved())

    def test_gateway_control_identity_is_separate_from_dynamic_job_inventory(self):
        with patch('factory.executor.runtime.UnixHTTP'),patch('factory.executor.runtime.CgroupProbe'):
            runtime=Runtime(load_config(self.path));self.addCleanup(runtime.close)
        runtime.engine.identity=lambda:('fixture','session')
        labels={'factory.control-deployment':self.deployment,'factory.role':'model-gateway'}
        raw={'Id':self.config['gateway_container_id'],'State':{'Running':True},'Config':{'Labels':labels}}
        runtime.transport.request=lambda *args:(200,raw)
        self.assertTrue(runtime.network.verify_gateway(raw['Id']))
        labels['factory.deployment']=labels.pop('factory.control-deployment')
        self.assertFalse(runtime.network.verify_gateway(raw['Id']))

    def test_native_receipt_input_requires_a_fixed_real_output_path(self):
        self.config['preflight_receipt_root']=str(self.root/'native-probes')
        self.write(self.path,self.config)
        with self.assertRaises(ValueError):load_config(self.path)
        self.config['preflight_file']=str(self.state/'readiness.json');self.write(self.path,self.config)
        self.assertEqual(load_config(self.path)['preflight_file'],str(self.state/'readiness.json'))

    def test_readiness_plan_is_read_only_and_never_opens_admission(self):
        import factory.executor.__main__ as cli
        self.config.update(preflight_receipt_root=str(self.root/'native-probes'),preflight_file=str(self.state/'readiness.json'))
        self.write(self.path,self.config)
        for key in ('state_root','capability_root','preflight_receipt_root'):Path(self.config[key]).mkdir(mode=0o700,exist_ok=True)
        with patch.object(sys,'argv',['executor','--config',str(self.path),'--readiness-plan']), \
                patch.object(cli,'Runtime',side_effect=AssertionError('plan must not construct runtime')), \
                patch('builtins.print') as output:
            self.assertEqual(cli.main(),0)
        value=json.loads(output.call_args.args[0]);self.assertFalse(value['target_verified']);self.assertFalse(value['admission_opened'])
        self.assertEqual(len(value['required_native_checks']),9);self.assertFalse((self.state/'registry.sqlite3').exists())

    def test_native_collection_cli_does_not_stop_or_execute_registered_work(self):
        import factory.executor.__main__ as cli
        from unittest.mock import Mock
        self.config['admission_enabled']=False;self.write(self.path,self.config)
        runtime=SimpleNamespace(engine=object(),jobs=Mock(),close=Mock(),shutdown=Mock())
        issuer=SimpleNamespace(id='synthetic-collection',verifier=Mock(return_value=['kernel_quota']))
        with patch.object(sys,'argv',['executor','--config',str(self.path),'--collect-native-verifier','synthetic-job']), \
                patch.object(cli,'Runtime',return_value=runtime), \
                patch('factory.executor.native_issuer.NativeReceiptIssuer',return_value=issuer), \
                patch.dict(cli.os.environ,{},clear=True), \
                patch('builtins.print') as output:
            self.assertEqual(cli.main(),0)
        issuer.verifier.assert_called_once_with('synthetic-job');runtime.shutdown.assert_not_called();runtime.close.assert_called_once()
        self.assertFalse(json.loads(output.call_args.args[0])['admission_opened'])

    def test_health_does_not_require_gateway_discovery_or_open_admission(self):
        from factory.executor import __main__ as cli
        from unittest.mock import Mock
        audit=self.root/'audit';audit.mkdir(mode=0o700)
        self.config.update(gateway_container_id='compose:factory-startup-test',
                           gateway_image='sha256:'+'b'*64,gateway_audit_root=str(audit))
        self.write(self.path,self.config)
        response=SimpleNamespace(status=503,read=lambda _:b'{"alive":true,"ready":false}')
        connection=Mock();connection.getresponse.return_value=response
        with patch.object(sys,'argv',['executor','--config',str(self.path),'--health-check']), \
                patch('factory.executor.engine.UnixHTTP',side_effect=AssertionError('liveness must not call Engine')), \
                patch.object(cli.http.client,'HTTPConnection',return_value=connection):
            self.assertEqual(cli.main(),0)
        connection.close.assert_called_once()
