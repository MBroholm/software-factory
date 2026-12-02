"""Model-only gateway contracts. Synthetic credentials/upstream, no sockets."""
import copy
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
import uuid
sys.path.insert(0,str(Path(__file__).resolve().parents[3]))
from factory.executor.capabilities import CapabilityStore
from factory.gateway.config import Config, Credentials
from factory.gateway.app import Gateway, Denied, UpstreamFailure, create_app, FixedUpstream


class Reply:
    def __init__(self,status=200,chunks=None,content_type='text/event-stream'):
        self.status=status;self.content_type=content_type;self.parts=chunks if chunks is not None else [b'data: {"type":"response.completed"}\n\n'];self.closed=False
    def chunks(self):yield from self.parts
    def close(self):self.closed=True


class Transport:
    def __init__(self):self.calls=[];self.reply=Reply();self.error=None
    def open(self,body,credentials,timeout):
        self.calls.append((json.loads(body),timeout))
        if self.error:raise self.error
        return self.reply


class GatewayContracts(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.root=Path(self.tmp.name)
        self.now=1000.;self.mono=100.;self.deployment=str(uuid.uuid4());self.boot='fixture-boot'
        self.clock=lambda:self.now;self.monotonic=lambda:self.mono
        self.store=CapabilityStore(self.root/'registry',self.deployment,clock=self.clock,monotonic=self.monotonic,boot_id=self.boot)
        self.ref=dict(job_id=str(uuid.uuid4()),attempt_id=str(uuid.uuid4()),deployment_id=self.deployment,
                      generation=1,stage='agent',configuration_hash='a'*64)
        self.token=self.store.issue(self.ref,deadline=1100,model='gpt-6.1-sol',reasoning_effort='low')
        self.config=Config(deployment_id=self.deployment,registry_path=self.root/'registry',auth_path=self.root/'auth.json')
        self.credentials=Credentials('synthetic-provider-secret-value','synthetic-account-id')
        self.transport=Transport();self.gateway=Gateway(self.config,self.credentials,transport=self.transport,
            clock=self.clock,monotonic=self.monotonic,boot_id=self.boot)
        self.headers={'authorization':'Bearer '+self.token,'content-type':'application/json'}
        self.body={'model':'gpt-6.1-sol','reasoning':{'effort':'low','context':'all_turns'},'input':[{'role':'user','content':'Hello'}],
                   'stream':True,'store':False,'tool_choice':'auto'}

    def open(self,body=None,method='POST',path='/v1/responses',headers=None):
        raw=json.dumps(body if body is not None else self.body).encode()
        return self.gateway.open(method,path,headers or self.headers,raw)

    def test_fixed_model_stream_and_no_caller_auth_or_destination_forwarding(self):
        headers=dict(self.headers,host='evil.example',**{'x-forwarded-host':'evil.example','chatgpt-account-id':'wrong'})
        stream=self.open(headers=headers);result=b''.join(stream.chunks())
        self.assertIn(b'response.completed',result);self.assertTrue(self.transport.reply.closed)
        self.assertEqual(self.transport.calls[0][0]['model'],'gpt-6.1-sol')
        self.assertFalse(self.transport.calls[0][0]['store'])
        self.assertLessEqual(self.transport.calls[0][1],min(self.config.max_request_seconds,100))
        self.assertNotIn(self.token,repr(self.transport.calls))
        self.assertNotIn(self.credentials.access_token,repr(self.credentials))

    def test_slow_stream_survives_old_30_second_cap_but_original_job_deadline_still_bounds_it(self):
        def slow():
            yield b'data: {"type":"response.in_progress"}\n\n'
            self.mono+=40;self.now+=40
            yield b'data: {"type":"response.completed"}\n\n'
        self.transport.reply.chunks=slow
        self.assertIn(b'response.completed',b''.join(self.open().chunks()))
        self.assertEqual(self.transport.calls[0][1],100)
        self.assertTrue(self.transport.reply.closed)

    def test_owner_can_keep_shorter_request_limit_and_cannot_exceed_120_seconds(self):
        from dataclasses import replace
        self.gateway.config=replace(self.config,max_request_seconds=30)
        self.open().close()
        self.assertEqual(self.transport.calls[0][1],30)
        with self.assertRaises(ValueError):replace(self.config,max_request_seconds=121)

    def test_routes_connect_redirect_login_query_and_absolute_url_rejected(self):
        for method,path in [('CONNECT','chatgpt.com:443'),('GET','/v1/models'),('POST','/login'),
            ('POST','/v1/responses?url=https://evil.example'),('POST','https://evil.example/v1/responses'),
            ('POST','/v1/responses/'),('POST','/v1/responses%3furl=x')]:
            with self.subTest(method=method,path=path),self.assertRaises(Denied):self.open(method=method,path=path)
        self.assertEqual(self.transport.calls,[])
        for status in (301,302,307,308,401,500):
            self.transport.reply=Reply(status,[b'secret upstream error'])
            with self.assertRaises(UpstreamFailure):self.open()
            self.assertTrue(self.transport.reply.closed)

    def test_provider_model_tool_url_and_header_payload_overrides_rejected(self):
        for key,value in [('model','other'),('reasoning',{'effort':'high'}),('url','https://evil.example'),
            ('headers',{'Authorization':'evil'}),('provider','evil'),('previous_response_id','cross-job'),('store',True),
            ('stream',False),('tools',[{'type':'web_search'}]),('tools',[{'type':'mcp','server_url':'https://evil.example'}]),
            ('tools',[{'type':'function','name':'unapproved_mcp','parameters':{}}]),
            ('tools',[{'type':'function','name':'exec_command','parameters':{'$ref':'https://evil.example/schema'}}])]:
            bad=copy.deepcopy(self.body);bad[key]=value
            with self.subTest(key=key,value=value),self.assertRaises(Denied):self.open(bad)
        self.assertEqual(self.transport.calls,[])
        body=copy.deepcopy(self.body);body['tools']=[{'type':'function','name':'exec_command','parameters':{'type':'object'}}]
        b''.join(self.open(body).chunks())

    def test_capability_hash_only_expiry_revocation_boot_and_cross_deployment(self):
        self.assertNotIn(self.token,''.join(p.read_text() for p in (self.root/'registry').rglob('*') if p.is_file()))
        self.now=1101
        with self.assertRaises(Denied):self.open()
        self.now=1001;self.mono=201
        with self.assertRaises(Denied):self.open()
        self.mono=101;self.gateway.boot_id='other-boot'
        with self.assertRaises(Denied):self.open()
        self.gateway.boot_id=self.boot;self.store.revoke(self.ref['job_id'])
        with self.assertRaises(Denied):self.open()
        self.assertEqual(self.transport.calls,[])

    def test_unknown_token_or_reissue_or_verifier_capability_refused(self):
        with self.assertRaises(Denied):self.open(headers=dict(self.headers,authorization='Bearer '+'z'*43))
        with self.assertRaises(ValueError):self.store.issue(self.ref,deadline=1150,model='gpt-6.1-sol',reasoning_effort='low')
        other=dict(self.ref,job_id=str(uuid.uuid4()),stage='verification')
        with self.assertRaises(ValueError):self.store.issue(other,deadline=1100,model='gpt-6.1-sol',reasoning_effort='low')

    def test_stream_bound_deadline_revocation_and_secret_suppression_close_transport(self):
        self.transport.reply=Reply(chunks=[b'x'*(self.config.max_response_bytes+1)])
        with self.assertRaises(UpstreamFailure):b''.join(self.open().chunks())
        self.assertTrue(self.transport.reply.closed)
        def revoked():
            yield b'first'
            self.store.revoke(self.ref['job_id']);yield b'forbidden after revoke'
        self.transport.reply=Reply();self.transport.reply.chunks=revoked
        with self.assertRaises(Denied):b''.join(self.open().chunks())
        self.assertTrue(self.transport.reply.closed)

    def test_secrets_split_across_chunks_never_reach_payload(self):
        secret=self.credentials.access_token.encode();self.transport.reply=Reply(chunks=[b'data: '+secret[:8],secret[8:]])
        delivered=[]
        with self.assertRaises(UpstreamFailure):
            for chunk in self.open().chunks():delivered.append(chunk)
        self.assertNotIn(secret,b''.join(delivered));self.assertTrue(self.transport.reply.closed)

    def test_duplicate_keys_size_and_unsupported_cli_account_configuration_fail(self):
        with self.assertRaises(Denied):self.gateway.open('POST','/v1/responses',self.headers,b'{"model":"x","model":"y"}')
        with self.assertRaises(Denied):self.gateway.open('POST','/v1/responses',self.headers,b' '* (self.config.max_request_bytes+1))
        for field,value in [('model','other'),('reasoning_effort','high'),('account_mode','api-key'),('cli_version','0.0.0')]:
            with self.subTest(field=field),self.assertRaises(ValueError):Config(**{**self.config.mapping(),field:value})
        self.assertEqual(self.transport.calls,[])

    def test_private_auth_loader_accepts_chatgpt_only_and_never_refreshes(self):
        self.config.auth_path.write_text(json.dumps({'auth_mode':'chatgpt','tokens':{'access_token':'synthetic-token','account_id':'synthetic-id'}}))
        self.config.auth_path.chmod(0o600)
        auth=Credentials.load(self.config.auth_path);self.assertEqual(auth.account_id,'synthetic-id')
        self.config.auth_path.chmod(0o644)
        with self.assertRaises(ValueError):Credentials.load(self.config.auth_path)

    def test_real_transport_uses_fixed_tls_origin_path_and_trusted_headers_only(self):
        from unittest.mock import patch
        class Response:
            status=200
            def getheader(self,*args):return 'text/event-stream; charset=utf-8'
            def read1(self,size):return b''
        class Connection:
            sock=None
            def connect(self):pass
            def request(self,*args):self.request_args=args
            def getresponse(self):return Response()
            def close(self):self.closed=True
        connection=Connection()
        with patch('factory.gateway.app.resolve_upstream',return_value='1.1.1.1'),patch('factory.gateway.app.FixedTLSConnection',return_value=connection) as factory:
            reply=FixedUpstream().open(b'{}',self.credentials,5)
            self.assertEqual(factory.call_args.args[0],'1.1.1.1')
            self.assertTrue(factory.call_args.args[2].check_hostname)
            method,path,body,headers=connection.request_args
            self.assertEqual((method,path),('POST','/backend-api/codex/responses'))
            self.assertEqual(headers['Authorization'],'Bearer '+self.credentials.access_token)
            self.assertEqual(headers['ChatGPT-Account-Id'],self.credentials.account_id)
            self.assertNotIn(self.token,repr(headers))
            self.assertEqual(list(reply.chunks()),[]);reply.close();self.assertTrue(connection.closed)

    def test_dns_is_bounded_credential_free_and_private_destinations_fail(self):
        from unittest.mock import patch
        from types import SimpleNamespace
        from factory.gateway.app import resolve_upstream, FixedTLSConnection
        import ssl
        with patch('factory.gateway.app.subprocess.run',return_value=SimpleNamespace(stdout=b'["1.1.1.1"]')) as run:
            self.assertEqual(resolve_upstream(20),'1.1.1.1')
            self.assertLessEqual(run.call_args.kwargs['timeout'],3)
            self.assertNotIn(self.credentials.access_token,repr(run.call_args))
            self.assertEqual(run.call_args.kwargs['env'],{'LANG':'C.UTF-8'})
        for value in (b'["127.0.0.1"]',b'["::1"]',b'["192.168.3.20"]',b'[]'):
            with patch('factory.gateway.app.subprocess.run',return_value=SimpleNamespace(stdout=value)),self.assertRaises(UpstreamFailure):resolve_upstream(20)
        context=ssl.create_default_context()
        with patch('factory.gateway.app.socket.create_connection') as connect,patch.object(context,'wrap_socket') as wrap:
            connection=FixedTLSConnection('1.1.1.1',2,context);connection.connect()
            self.assertEqual(connect.call_args.args,(('1.1.1.1',443),))
            self.assertEqual(wrap.call_args.kwargs['server_hostname'],'chatgpt.com')

    def test_stream_deadline_clock_uncertainty_and_concurrency_are_fail_closed(self):
        first=self.open()
        with self.assertRaises(Denied):self.open()
        first.close()
        def expired():
            self.mono+=121;self.now+=121;yield b'expired'
        self.transport.reply=Reply();self.transport.reply.chunks=expired
        with self.assertRaises(Denied):b''.join(self.open().chunks())
        self.assertTrue(self.transport.reply.closed)
        self.now=1000.;self.mono=100.
        def clock_jump():
            self.now-=10;yield b'uncertain'
        self.transport.reply=Reply();self.transport.reply.chunks=clock_jump
        with self.assertRaises(Denied):b''.join(self.open().chunks())
        self.assertTrue(self.transport.reply.closed)

    def test_cross_deployment_and_symlink_registry_records_are_rejected(self):
        import hashlib
        from dataclasses import replace
        other=Gateway(replace(self.config,deployment_id=str(uuid.uuid4())),self.credentials,transport=self.transport,
            clock=self.clock,monotonic=self.monotonic,boot_id=self.boot)
        with self.assertRaises(Denied):other.open('POST','/v1/responses',self.headers,json.dumps(self.body).encode())
        path=self.root/'registry/tokens'/hashlib.sha256(self.token.encode()).hexdigest()
        saved=self.root/'saved';path.rename(saved);path.symlink_to(saved)
        with self.assertRaises(Denied):self.open()
        self.assertEqual(self.transport.calls,[])

    def request(self,method,path,raw=b'',headers=None):
        import asyncio
        messages=[];headers=headers if headers is not None else self.headers
        async def receive():return {'type':'http.request','body':raw,'more_body':False}
        async def send(message):messages.append(message)
        scope={'type':'http','asgi':{'version':'3.0','spec_version':'2.4'},'http_version':'1.1',
               'method':method,'path':path.split('?')[0],'raw_path':path.split('?')[0].encode(),
               'query_string':path.partition('?')[2].encode(),'scheme':'http','server':('gateway',8789),
               'client':('127.0.0.1',1),'headers':[(k.encode(),v.encode()) for k,v in headers.items()]}
        asyncio.run(create_app(self.gateway)(scope,receive,send))
        status=next(m['status'] for m in messages if m['type']=='http.response.start')
        return status,b''.join(m.get('body',b'') for m in messages if m['type']=='http.response.body')

    def test_actual_asgi_route_auth_errors_and_streaming(self):
        self.assertEqual(self.request('CONNECT','/v1/responses')[0],403)
        self.assertEqual(self.request('POST','/v1/responses?url=evil',b'{}')[0],403)
        self.assertEqual(self.request('POST','/v1/responses',b'{}',headers={})[0],401)
        status,body=self.request('POST','/v1/responses',json.dumps(self.body).encode())
        self.assertEqual(status,200);self.assertIn(b'response.completed',body)
        self.transport.reply=Reply(307,[b'private redirect details'])
        status,body=self.request('POST','/v1/responses',json.dumps(self.body).encode())
        self.assertEqual(status,502);self.assertNotIn(b'private redirect',body)
        self.assertEqual(self.request('POST','/capabilities',b'{}')[0],403)

    def test_missing_content_type_requires_a_bounded_responses_sse_opening(self):
        self.transport.reply=Reply(content_type='')
        self.assertIn(b'response.completed',b''.join(self.open().chunks()))
        for content in (b'<html>not a model</html>',b'{"error":"private"}',b'',b'data: {"type":"unrelated"}\n\n',b'x'*65537):
            self.transport.reply=Reply(content_type='',chunks=[content])
            with self.subTest(size=len(content)),self.assertRaises(UpstreamFailure):self.open()
            self.assertTrue(self.transport.reply.closed)


if __name__=='__main__':unittest.main()
