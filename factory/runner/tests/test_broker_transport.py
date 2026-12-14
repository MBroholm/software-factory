"""Fixed REST transport and API boundary with synthetic token/TLS, no network."""
import json
from pathlib import Path
import tempfile
import unittest
import uuid
from support import ASGIClient,Clock
from factory_runner.github_broker import GitHubTransport,Broker
from factory_runner.ledger import Ledger
from factory_runner.api import create_app


class Connection:
    def __init__(self):self.status=200;self.raw=b'[]';self.calls=[];self.closed=False;self.sock=None
    def request(self,*args,**kwargs):self.calls.append((args,kwargs))
    def getresponse(self):return self
    def read1(self,maximum):part=self.raw[:maximum];self.raw=self.raw[maximum:];return part
    def close(self):self.closed=True


class BrokerTransport(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory();self.addCleanup(tmp.cleanup);self.root=Path(tmp.name)
        token=self.root/'token';token.write_text('synthetic_scoped_token_'+'x'*40);token.chmod(0o600)
        self.connection=Connection();self.opens=[]
        def connect(host,**kw):self.opens.append((host,kw));return self.connection
        self.transport=GitHubTransport('test/fixture',token,connection=connect)
        self.ledger=Ledger(self.root/'db',Clock());self.ready=False
        self.broker=Broker(self.ledger,'test/fixture',7,self.transport)
        self.client=ASGIClient(create_app(self.ledger,'b'*40,'test/fixture',7,{'fixture'},
            ready=lambda:self.ready,broker=self.broker))
        self.headers={'Authorization':'Bearer '+'b'*40}
    def request(self):return {'contract_version':2,'request_id':str(uuid.uuid4()),'operation':'list_comments','repository':'test/fixture',
        'arguments':{'issue_number':1,'page':1,'per_page':100},'effect':None}
    def test_fixed_tls_origin_no_proxy_headers_or_redirect_following(self):
        self.connection.status=302;self.connection.raw=b'synthetic-private-upstream-error'
        self.assertEqual(self.transport.request('GET','issues/1'),(302,None))
        self.assertEqual(self.opens,[('api.github.com',{'timeout':5})]);self.assertEqual(len(self.connection.calls),1)
        args,kw=self.connection.calls[0];self.assertEqual(args,('GET','/repos/test/fixture/issues/1'))
        self.assertNotIn('proxy-authorization',str(kw).lower());self.assertTrue(self.connection.closed)
    def test_unknown_routes_duplicate_json_and_overflow_refused_without_retry(self):
        for method,path in [('PATCH','issues/1'),('GET','https://evil.example'),('POST','graphql'),('PUT','contents/x'),('POST','pulls/1/merge')]:
            with self.assertRaises(ValueError):self.transport.request(method,path)
        self.assertEqual(self.opens,[])
        self.connection.raw=b'{"id":1,"id":2}'
        with self.assertRaises(ValueError):self.transport.request('GET','issues/1')
        self.assertTrue(self.connection.closed);self.assertEqual(len(self.connection.calls),1)
        self.connection.raw=b'x'*(2*1024*1024+1)
        with self.assertRaises(ValueError):self.transport.request('GET','issues/1')
    def test_authenticated_read_and_receipt_remain_available_while_paused(self):
        req=self.request()
        denied=self.client.request('POST','/v2/github/operations',json=req)
        self.assertEqual(denied.status_code,401);self.assertEqual(self.opens,[])
        response=self.client.request('POST','/v2/github/operations',json=req,headers=self.headers)
        self.assertEqual(response.status_code,200);self.assertEqual(response.json()['state'],'confirmed')
        receipt=self.client.request('GET','/v2/github/operations/'+req['request_id'],headers=self.headers)
        self.assertEqual(receipt.json(),response.json());self.assertEqual(len(self.opens),1)
    def test_new_write_is_blocked_while_paused_and_default_authorization_denies_when_ready(self):
        req=self.request();req.update(operation='post_comment',arguments={'issue_number':1,'purpose':'refinement','body':'synthetic comment'},
            effect={'guard_execution_id':'fixture-guard','source_digest':'a'*64})
        self.assertEqual(self.client.request('POST','/v2/github/operations',json=req,headers=self.headers).status_code,503)
        self.ready=True
        self.assertEqual(self.client.request('POST','/v2/github/operations',json=req,headers=self.headers).status_code,403)
        self.assertEqual(self.opens,[])

    def test_duplicate_authorization_is_refused_before_any_broker_operation(self):
        import asyncio
        messages=[]
        async def receive():return {'type':'http.request','body':b'','more_body':False}
        async def send(message):messages.append(message)
        async def request():
            scope={'type':'http','asgi':{'version':'3.0'},'http_version':'1.1','method':'POST','scheme':'http',
                'path':'/v2/github/operations','raw_path':b'/v2/github/operations','query_string':b'',
                'headers':[(b'authorization',b'Bearer '+b'b'*40)]*2,'client':('127.0.0.1',1),'server':('fixture',80)}
            await self.client.app(scope,receive,send)
        asyncio.run(request());self.assertEqual(messages[0]['status'],401);self.assertEqual(self.opens,[])

    def test_native_safe_wire_alias_and_dispatch_keep_canonical_receipts(self):
        req=self.request();wire={**req,'parameters':req['arguments']};wire.pop('arguments')
        response=self.client.request('POST','/v2/github/dispatch',json=wire,headers=self.headers)
        self.assertEqual(response.status_code,200);self.assertEqual(response.json(),[])
        replay=self.client.request('POST','/v2/github/operations',json=req,headers=self.headers)
        self.assertEqual(replay.json()['state'],'confirmed');self.assertEqual(len(self.opens),1)
        bad={**req,'request_id':str(uuid.uuid4()),'parameters':req['arguments']}
        self.assertEqual(self.client.request('POST','/v2/github/operations',json=bad,headers=self.headers).status_code,422)

    def test_dispatch_read_diagnostics_distinguish_failure_without_private_text(self):
        from unittest.mock import Mock
        for error,code in [(TimeoutError('PRIVATE'),'timeout'),(OSError('PRIVATE'),'connection'),(ValueError('PRIVATE'),'invalid_response'),(RuntimeError('PRIVATE'),'unavailable')]:
            with self.subTest(code=code):
                self.transport.request=Mock(side_effect=error)
                req=self.request();response=self.client.request('POST','/v2/github/dispatch',json=req,headers=self.headers)
                self.assertEqual(response.status_code,503);body=response.json()
                self.assertEqual(body['failure_code'],code);self.assertEqual(body['request_id'],req['request_id']);self.assertNotIn('PRIVATE',str(body))
        self.transport.request=Mock(return_value=(429,None));response=self.client.request('POST','/v2/github/dispatch',json=self.request(),headers=self.headers)
        self.assertEqual(response.status_code,429);self.assertEqual(response.json()['failure_code'],'http_status');self.assertEqual(self.transport.request.call_count,1)
