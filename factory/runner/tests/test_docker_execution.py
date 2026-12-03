"""Runner/client ↔ actual executor ASGI contract with a fake Engine.

No task code executes and no Engine socket is opened. Real isolation remains a
separate acceptance gate.
"""
import asyncio
import copy
import json
from pathlib import Path
import sys
import tempfile
import unittest

from support import Clock
sys.path.insert(0,str(Path(__file__).resolve().parents[3]))
from factory.executor import registry as executor_registry
from factory.executor.jobs import Jobs
from factory.executor.api import create_app
from factory.executor.tests import test_jobs as fixtures
from factory_runner.executor_client import ExecutorClient, ExecutorConflict
from factory_runner.task_files import export_bundle


class ASGITransport:
    def __init__(self,app):self.app=app;self.calls=[]
    def request(self,method,path,*,headers,body,timeout,limit):
        self.calls.append((method,path))
        async def request():
            messages=[];sent=False
            async def receive():
                nonlocal sent
                if sent:return {'type':'http.disconnect'}
                sent=True;return {'type':'http.request','body':body or b'','more_body':False}
            async def send(message):messages.append(message)
            scope={'type':'http','asgi':{'version':'3.0'},'http_version':'1.1','method':method,'scheme':'http',
                   'path':path,'raw_path':path.encode(),'query_string':b'',
                   'headers':[(k.lower().encode(),v.encode()) for k,v in headers.items()],
                   'client':('127.0.0.1',1),'server':('executor',8788)}
            await self.app(scope,receive,send)
            status=next(m['status'] for m in messages if m['type']=='http.response.start')
            content=b''.join(m.get('body',b'') for m in messages if m['type']=='http.response.body')
            if len(content)>limit:raise ValueError('bounded response')
            return status,content
        return asyncio.run(request())


class DockerExecutionBoundary(unittest.TestCase):
    def setUp(self):
        import uuid
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.root=Path(self.tmp.name)
        self.clock=Clock();self.deployment=str(uuid.uuid4());self.bearer='executor-fixture-only-'+('x'*32)
        self.registry=executor_registry.Registry(self.root/'executor',self.deployment,'fixture-daemon','fixture-session',clock=self.clock)
        self.engine=fixtures.Engine();self.jobs=Jobs(self.registry,self.engine);self.ready=True
        self.transport=ASGITransport(create_app(self.registry,self.jobs,self.bearer,ready=lambda:self.ready))
        self.client=ExecutorClient('http://executor:8788',self.bearer,transport=self.transport,clock=self.clock)
        self.ref=fixtures.reference(self.deployment);self.deadline=self.clock()+100
        self.config=dict(image_id='agent',policy_id='reviewed',input_artifact_id=str(uuid.uuid4()),workspace_id=str(uuid.uuid4()),context_ref='a'*64)
        self.ref['configuration_hash']=fixtures.configuration_hash(self.ref,self.config,self.deadline)

    def upload(self):
        task=self.root/'task';task.mkdir();(task/'code.py').write_text('safe fixture, not executed')
        self.bundle,self.receipt=export_bundle(task)
        return self.client.upload_input(self.ref,self.config['input_artifact_id'],self.bundle,self.receipt,deadline=self.deadline)

    def raw(self,method,path,value=None,headers=None):
        body=value if isinstance(value,bytes) else json.dumps(value).encode() if value is not None else b''
        status,data=self.transport.request(method,path,headers=headers or {'Authorization':'Bearer '+self.bearer},body=body,timeout=5,limit=1024*1024)
        return status,json.loads(data)

    def test_full_input_registration_start_and_exact_status_with_no_host_execution(self):
        self.assertEqual(self.upload()['state'],'accepted')
        registered=self.client.register(self.ref,self.config,deadline=self.deadline)
        self.assertEqual(registered['state'],'intent')
        self.assertEqual(self.client.start(self.ref,deadline=self.deadline)['state'],'running')
        self.client.start(self.ref,deadline=self.deadline)
        self.assertEqual(self.engine.calls,['create','start'])
        self.assertEqual(self.client.status(self.ref,deadline=self.deadline)['execution'],self.ref)

    def test_original_1800_second_budget_is_preserved_through_real_client_api(self):
        self.deadline=self.clock()+1800
        self.ref['configuration_hash']=fixtures.configuration_hash(self.ref,self.config,self.deadline)
        self.upload();self.client.register(self.ref,self.config,deadline=self.deadline)
        job=self.registry.get(self.ref['job_id'])
        self.assertEqual(job['deadline'],self.deadline);self.assertLessEqual(job['maximum_duration'],1790)
        self.assertAlmostEqual(job['maximum_duration'],1790,places=6)
        self.assertEqual(self.client.start(self.ref,deadline=self.deadline)['state'],'running')

    def test_native_preparation_timeout_never_extends_attempt_or_recovery_budget(self):
        import time
        self.upload();self.client.register(self.ref,self.config,deadline=self.deadline)
        observed=[];original=self.transport.request
        def capture(*args,**kwargs):
            observed.append(kwargs['timeout']);return original(*args,**kwargs)
        self.transport.request=capture
        self.client.start(self.ref,deadline=self.deadline)
        self.assertGreater(observed[-1],5)
        with self.client.bounded(time.monotonic()+.2):self.client.start(self.ref,deadline=self.deadline)
        self.assertLessEqual(observed[-1],.2)
        self.clock.advance(self.deadline-self.clock()-1)
        self.client.start(self.ref,deadline=self.deadline)
        self.assertLessEqual(observed[-1],1)
        self.assertEqual(self.registry.get(self.ref['job_id'])['deadline'],self.deadline)
        self.assertEqual(self.engine.calls,['create','start'])

    def test_auth_duplicate_keys_unknown_fields_and_general_engine_routes_rejected(self):
        self.assertEqual(self.raw('GET','/v1/health',headers={'Authorization':'Bearer wrong'})[0],401)
        id=self.ref['job_id']
        self.assertEqual(self.raw('PUT','/v1/jobs/'+id,b'{"contract_version":1,"contract_version":1}')[0],422)
        self.assertEqual(self.raw('POST','/v1/jobs/'+id+'/start',{'configuration_hash':'a'*64,'command':'sh'})[0],422)
        self.assertEqual(self.raw('GET','/containers/json')[0],404)
        self.assertEqual(self.engine.calls,[])

    def test_readiness_loss_keeps_recovery_reads_and_stop_but_blocks_new_work(self):
        self.upload();self.client.register(self.ref,self.config,deadline=self.deadline)
        self.ready=False
        self.assertEqual(self.raw('GET','/v1/health')[0],503)
        self.assertEqual(self.client.status(self.ref,deadline=self.deadline)['state'],'intent')
        with self.assertRaises(ExecutorConflict):self.client.start(self.ref,deadline=self.deadline)
        self.assertEqual(self.engine.calls,[])

    def test_content_overflow_partial_and_invalid_bundle_do_not_become_accepted(self):
        self.upload();id=self.config['input_artifact_id']
        status,_=self.raw('PUT','/v1/artifacts/'+id+'/content',self.bundle+b'overflow')
        self.assertEqual(status,422)
        self.assertEqual(self.registry.content(id,self.ref),self.bundle)
        self.assertFalse(list(self.registry.artifacts.glob('.receive-*')))

    def test_lost_ack_blocks_readiness_but_exact_recovery_read_is_available(self):
        self.upload();self.client.register(self.ref,self.config,deadline=self.deadline)
        self.engine.fail='start'
        self.assertEqual(self.client.start(self.ref,deadline=self.deadline)['state'],'unknown')
        self.assertEqual(self.raw('GET','/v1/health')[0],503)
        self.assertEqual(self.client.status(self.ref,deadline=self.deadline)['state'],'running')
        self.assertEqual(self.raw('GET','/v1/health')[0],200)
        self.assertEqual(self.engine.calls,['create','start'])

    def test_stopped_output_round_trip_uses_real_executor_snapshot_and_client_validation(self):
        self.upload();self.client.register(self.ref,self.config,deadline=self.deadline)
        status=self.client.start(self.ref,deadline=self.deadline);id=status['container_id']
        proof_case=fixtures.JobContracts();proof_case.ref=self.ref
        proof=proof_case.proof(id)
        self.engine.containers[id].update(running=False,proof=proof)
        self.assertEqual(self.client.status(self.ref,deadline=self.deadline)['state'],'stopped')
        output=self.registry.publish_output(self.ref['job_id'],self.bundle,self.receipt)
        artifact=output['metadata']['artifact_id']
        self.assertEqual(self.client.download_output(self.ref,artifact,self.receipt,deadline=self.deadline),self.bundle)
        self.assertEqual(self.raw('PUT','/v1/artifacts/'+artifact,output['metadata'])[0],422)




    def test_recovery_call_budget_does_not_change_original_execution_deadline(self):
        import time
        self.upload();self.client.register(self.ref,self.config,deadline=self.deadline)
        count=len(self.transport.calls)
        with self.client.bounded(time.monotonic()-1):
            with self.assertRaises(ValueError):self.client.status(self.ref,deadline=self.deadline)
        self.assertEqual(len(self.transport.calls),count)
        self.assertEqual(self.client.registrations[self.ref['job_id']]['deadline'],self.deadline)
        self.assertEqual(self.client.status(self.ref,deadline=self.deadline)['execution'],self.ref)


if __name__=='__main__':unittest.main()
