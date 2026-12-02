"""Model-only Responses gateway. No general proxy or capability-admin route.

The fixed upstream owns provider semantics. All caller routing/authentication
headers are discarded; only the trusted-side ChatGPT authentication is used.
"""
import hashlib
import http.client
import ipaddress
import math
import os
from pathlib import Path
import re
import ssl
import socket
import subprocess
import sys
import threading
import time
from itertools import chain
from .config import CLI_VERSION, UPSTREAM_HOST, UPSTREAM_PATH, strict_json, private_bytes


class Denied(Exception):pass
class UpstreamFailure(Exception):pass


def boot_identity():return Path('/proc/sys/kernel/random/boot_id').read_text().strip()


def resolve_upstream(timeout):
    # libc DNS has no reliable per-call Python timeout. Keep it in a bounded
    # credential-free child; a stalled resolver cannot keep a model call alive.
    script="import json,socket; print(json.dumps(sorted(set(x[4][0] for x in socket.getaddrinfo('chatgpt.com',443,type=socket.SOCK_STREAM)))[:16]))"
    try:
        result=subprocess.run([sys.executable,'-I','-c',script],env={'LANG':'C.UTF-8'},
            stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,timeout=min(3,timeout),check=True)
        if len(result.stdout)>4096:raise ValueError()
        values=strict_json(result.stdout)
        if not isinstance(values,list) or not 0<len(values)<=16:raise ValueError()
        addresses=[ipaddress.ip_address(v) for v in values]
        if any(not a.is_global for a in addresses):raise ValueError()
        return str(sorted(addresses,key=lambda a:(a.version,str(a)))[0])
    except Exception:raise UpstreamFailure('fixed upstream DNS unavailable') from None


class FixedTLSConnection(http.client.HTTPSConnection):
    def __init__(self,address,timeout,context):
        if not ipaddress.ip_address(address).is_global or not context.check_hostname or context.verify_mode!=ssl.CERT_REQUIRED:
            raise ValueError('fixed verified TLS connection required')
        super().__init__(UPSTREAM_HOST,443,timeout=timeout,context=context)
        self.address=address;self.verified_context=context

    def connect(self):
        # Numeric address avoids another unbounded hostname lookup. Certificate
        # verification and SNI still use the single reviewed upstream hostname.
        raw=socket.create_connection((self.address,443),timeout=self.timeout)
        try:self.sock=self.verified_context.wrap_socket(raw,server_hostname=UPSTREAM_HOST)
        except BaseException:raw.close();raise


class FixedUpstream:
    def open(self,body,credentials,timeout):
        end=time.monotonic()+timeout
        address=resolve_upstream(timeout)
        remaining_time=end-time.monotonic()
        if remaining_time<=0:raise UpstreamFailure('fixed upstream deadline')
        connection=FixedTLSConnection(address,remaining_time,ssl.create_default_context())
        def remaining():
            value=end-time.monotonic()
            if value<=0:raise UpstreamFailure('fixed upstream deadline')
            if connection.sock:connection.sock.settimeout(value)
            return value
        try:
            # Explicit connect permits a post-DNS/TLS deadline check before any
            # authenticated HTTP request is sent. No proxy environment is used.
            connection.connect();remaining()
            connection.request('POST',UPSTREAM_PATH,body,{
                'Authorization':'Bearer '+credentials.access_token,'ChatGPT-Account-Id':credentials.account_id,
                'Content-Type':'application/json','Accept':'text/event-stream',
                'User-Agent':'codex_cli_rs/'+CLI_VERSION,'originator':'codex_cli_rs'})
            remaining();response=connection.getresponse();remaining()
        except Exception:
            connection.close();raise UpstreamFailure('fixed model upstream unavailable') from None
        class Reply:
            status=response.status
            content_type=response.getheader('Content-Type','').split(';',1)[0].strip().lower()
            def chunks(self):
                while True:
                    remaining()
                    chunk=response.read1(65536)
                    if not chunk:break
                    yield chunk
            def close(self):connection.close()
        return Reply()


class Gateway:
    def __init__(self,config,credentials,*,transport=None,clock=time.time,monotonic=time.monotonic,boot_id=None):
        self.config=config;self.credentials=credentials;self.transport=transport or FixedUpstream()
        self.clock=clock;self.monotonic=monotonic;self.boot_id=boot_id or boot_identity()
        self.semaphore=threading.BoundedSemaphore(config.max_concurrent)
        self.lock=threading.Lock();self.active=set()
        from .audit import Audit
        self.audit=Audit(config.audit_root) if config.audit_root is not None else None
        directory=config.registry_path
        for path in (directory,directory/'tokens',directory/'revoked'):
            if path.is_symlink() or not path.is_dir() or path.stat().st_uid!=os.getuid() or path.stat().st_mode&0o077:
                raise ValueError('private read-only capability registry required')

    def capability(self,token):
        if not isinstance(token,str) or not re.fullmatch('[A-Za-z0-9_-]{43}',token):raise Denied('invalid job capability')
        hash=hashlib.sha256(token.encode()).hexdigest();root=self.config.registry_path
        try:
            if (root/'revoked'/hash).exists() or (root/'revoked'/hash).is_symlink():raise ValueError()
            record=strict_json(private_bytes(root/'tokens'/hash,16384))
            if set(record)!={'version','execution','model','reasoning_effort','issued_at','deadline','boot_id','monotonic_deadline'}:raise ValueError()
            ref=record['execution']
            if set(ref)!={'deployment_id','attempt_id','job_id','generation','stage','configuration_hash'}:raise ValueError()
            import uuid
            for name in ('deployment_id','attempt_id','job_id'):
                if str(uuid.UUID(ref[name]))!=ref[name]:raise ValueError()
            for name in ('issued_at','deadline','monotonic_deadline'):
                if type(record[name]) not in (int,float) or not math.isfinite(record[name]):raise ValueError()
            if (type(record['version'])!=int or record['version']!=1 or ref['deployment_id']!=self.config.deployment_id or
                ref['stage']!='agent' or type(ref['generation'])!=int or ref['generation']<1 or
                not isinstance(ref['configuration_hash'],str) or not re.fullmatch('[a-f0-9]{64}',ref['configuration_hash']) or
                record['model']!=self.config.model or record['reasoning_effort']!=self.config.reasoning_effort or
                record['boot_id']!=self.boot_id or not record['issued_at']<=self.clock()<record['deadline'] or
                not 0<record['deadline']-record['issued_at']<=1790 or self.monotonic()>=record['monotonic_deadline']):
                raise ValueError()
            return hash,record
        except Exception:raise Denied('job capability expired or unavailable') from None

    def _tools(self,tools,depth=0):
        if not isinstance(tools,list) or len(tools)>32 or depth>1:raise Denied('unapproved tools')
        names={'exec_command','write_stdin','apply_patch','update_plan'}
        for tool in tools:
            if not isinstance(tool,dict):raise Denied('invalid tool')
            kind=tool.get('type')
            if kind=='namespace':
                if depth or set(tool)-{'type','name','description','tools'} or tool.get('name')!='functions':raise Denied('unapproved tool namespace')
                self._tools(tool.get('tools'),depth+1)
            elif kind=='function':
                if set(tool)-{'type','name','description','parameters','strict'} or tool.get('name') not in names or not isinstance(tool.get('parameters'),dict):
                    raise Denied('unapproved function tool')
            elif kind=='custom':
                format=tool.get('format')
                if (set(tool)-{'type','name','description','format'} or tool.get('name')!='apply_patch' or not isinstance(format,dict) or
                    set(format)!={'type','syntax','definition'} or format['type']!='grammar' or format['syntax']!='lark' or
                    not isinstance(format['definition'],str) or len(format['definition'])>65536):raise Denied('unapproved custom tool')
            else:raise Denied('provider/external tools forbidden')
            def refs(value):
                if isinstance(value,dict):
                    for key,item in value.items():
                        if key in ('$ref','$dynamicRef') and (not isinstance(item,str) or not item.startswith('#/')):raise Denied('external schema reference')
                        refs(item)
                elif isinstance(value,list):
                    for item in value:refs(item)
            refs(tool)

    def payload(self,raw):
        if not isinstance(raw,bytes) or not 0<len(raw)<=self.config.max_request_bytes:raise Denied('request ceiling')
        try:value=strict_json(raw)
        except ValueError:raise Denied('invalid JSON request') from None
        fields={'model','reasoning','input','instructions','stream','store','tools','tool_choice','parallel_tool_calls',
                'include','text','prompt_cache_key','client_metadata','max_output_tokens'}
        if (not isinstance(value,dict) or set(value)-fields or value.get('model')!=self.config.model or
            value.get('stream') is not True or value.get('store',False) is not False or
            not isinstance(value.get('input'),(list,str))):raise Denied('unapproved model request')
        reasoning=value.get('reasoning')
        if (not isinstance(reasoning,dict) or set(reasoning)-{'effort','summary','context'} or
            reasoning.get('effort')!=self.config.reasoning_effort or reasoning.get('summary','auto') not in ('auto','concise','detailed') or
            reasoning.get('context','all_turns')!='all_turns'):
            raise Denied('unapproved reasoning configuration')
        if value.get('tool_choice','auto') not in ('auto','none'):raise Denied('unapproved tool selection')
        self._tools(value.get('tools',[]))
        if 'parallel_tool_calls' in value and type(value['parallel_tool_calls'])!=bool:raise Denied('invalid parallel tools')
        if 'max_output_tokens' in value and (type(value['max_output_tokens'])!=int or not 0<value['max_output_tokens']<=32768):raise Denied('output token ceiling')
        if 'include' in value and (not isinstance(value['include'],list) or any(v!='reasoning.encrypted_content' for v in value['include'])):raise Denied('unapproved response fields')
        # Cache/metadata stay within this job and cannot select upstream headers.
        value.pop('client_metadata',None);value.pop('prompt_cache_key',None)
        value['store']=False
        return value

    def open(self,method,path,headers,raw):
        if method!='POST' or path!='/v1/responses':raise Denied('model route forbidden')
        auth=headers.get('authorization','')
        if not auth.startswith('Bearer '):raise Denied('job capability required')
        token=auth[7:];hash,record=self.capability(token)
        request_hash=hashlib.sha256(raw).hexdigest()
        try:payload=self.payload(raw)
        except Denied:
            if self.audit is not None:
                try:self.audit.record('unapproved-denied',record,clock=self.clock,request_hash=request_hash)
                except Exception:raise UpstreamFailure('gateway audit unavailable') from None
            raise
        payload['prompt_cache_key']=record['execution']['job_id']
        wall=self.clock();mono=self.monotonic()
        timeout=min(self.config.max_request_seconds,record['deadline']-wall,record['monotonic_deadline']-mono)
        if timeout<=0:raise Denied('expired job deadline')
        if not self.semaphore.acquire(blocking=False):raise Denied('model concurrency ceiling')
        with self.lock:
            if hash in self.active:
                self.semaphore.release();raise Denied('job model request already active')
            self.active.add(hash)
        released=False
        def release():
            nonlocal released
            with self.lock:
                if released:return
                released=True;self.active.discard(hash)
            self.semaphore.release()
        try:
            import json
            reply=self.transport.open(json.dumps(payload,separators=(',',':'),allow_nan=False).encode(),self.credentials,timeout)
            try:self.capability(token)
            except Denied:
                reply.close();raise
            if self.monotonic()-mono>=timeout or reply.status!=200 or reply.content_type not in ('text/event-stream',''):
                reply.close();raise UpstreamFailure('fixed model upstream refused request')
            iterator=iter(reply.chunks());prefix=[]
            if not reply.content_type:
                # The observed ChatGPT transport can omit Content-Type. Accept
                # only a bounded, parsed Responses SSE opening record; an HTML,
                # JSON or empty HTTP-200 response is never relayed as a model.
                opening=b''
                try:
                    while True:
                        self.capability(token)
                        if self.monotonic()-mono>=timeout:raise ValueError('opening deadline')
                        chunk=next(iterator)
                        if not isinstance(chunk,bytes):raise ValueError('binary SSE required')
                        opening+=chunk
                        if len(opening)>65536:raise ValueError('opening record ceiling')
                        normalized=opening.replace(b'\r\n',b'\n');end=normalized.find(b'\n\n')
                        if end>=0:
                            if end>65536:raise ValueError('opening record ceiling')
                            lines=normalized[:end].split(b'\n')
                            data=b'\n'.join(line[5:].lstrip(b' ') for line in lines if line.startswith(b'data:'))
                            event=strict_json(data)
                            if not isinstance(event,dict) or event.get('type') not in ('response.created','response.in_progress','response.completed'):
                                raise ValueError('Responses opening record required')
                            prefix=[opening];break
                except Exception:
                    reply.close();raise UpstreamFailure('untyped upstream is not a Responses event stream') from None
        except Exception:
            release();raise UpstreamFailure('fixed model upstream unavailable') from None
        gateway=self
        class Stream:
            closed=False
            def close(self):
                if not self.closed:
                    self.closed=True
                    try:reply.close()
                    finally:release()
            def chunks(self):
                total=0;pending=b''
                from .audit import CompletedStream
                audit=CompletedStream(gateway.audit,record,gateway.clock,request_hash,gateway.config.max_response_bytes) if gateway.audit is not None else None
                secrets=[gateway.credentials.access_token.encode(),gateway.credentials.account_id.encode()]
                hold=max(map(len,secrets))-1
                try:
                    for chunk in chain(prefix,iterator):
                        gateway.capability(token)
                        elapsed=gateway.monotonic()-mono
                        if elapsed<0 or elapsed>=timeout or abs((gateway.clock()-wall)-elapsed)>5:
                            raise Denied('model stream deadline or clock uncertainty')
                        if not isinstance(chunk,bytes):raise UpstreamFailure('invalid upstream stream')
                        total+=len(chunk)
                        if total>gateway.config.max_response_bytes:raise UpstreamFailure('model response ceiling')
                        pending+=chunk
                        if any(secret in pending for secret in secrets):raise UpstreamFailure('upstream secret reflection refused')
                        if audit is not None:audit.feed(chunk)
                        if len(pending)>hold:
                            split=len(pending)-hold if hold else len(pending)
                            yield pending[:split];pending=pending[split:]
                    gateway.capability(token)
                    elapsed=gateway.monotonic()-mono
                    if elapsed<0 or elapsed>=timeout or abs((gateway.clock()-wall)-elapsed)>5:raise Denied('model stream deadline or clock uncertainty')
                    if pending:yield pending
                except (Denied,UpstreamFailure):raise
                except Exception:raise UpstreamFailure('model stream interrupted') from None
                finally:self.close()
        return Stream()


def create_app(gateway):
    """Only model POST and private liveness; no auth/capability admin routes."""
    import asyncio
    from fastapi import FastAPI, Request
    from fastapi.responses import JSONResponse, StreamingResponse
    from starlette.concurrency import run_in_threadpool
    from starlette.background import BackgroundTask
    app=FastAPI(docs_url=None,redoc_url=None,openapi_url=None)
    # FastAPI resolves annotations against module globals, not this local scope.
    globals()['Request']=Request
    @app.get('/health')
    async def health():return {'alive':True,'model':gateway.config.model,'account_mode':gateway.config.account_mode}
    @app.api_route('/{path:path}',methods=['GET','POST','PUT','PATCH','DELETE','OPTIONS','HEAD','CONNECT'])
    async def model(path,request:Request):
        raw_path=request.scope.get('raw_path',b'')
        if request.method!='POST' or raw_path!=b'/v1/responses' or request.url.query:
            return JSONResponse({'error':'model route forbidden'},403)
        headers=request.scope.get('headers',[])
        if len([v for k,v in headers if k==b'authorization'])!=1:return JSONResponse({'error':'job capability required'},401)
        async def read():
            chunks=[];total=0
            async for chunk in request.stream():
                total+=len(chunk)
                if total>gateway.config.max_request_bytes:raise Denied('model request ceiling')
                chunks.append(chunk)
            return b''.join(chunks)
        try:
            raw=await asyncio.wait_for(read(),timeout=5)
            stream=await run_in_threadpool(gateway.open,request.method,'/v1/responses',dict(request.headers),raw)
        except (Denied,asyncio.TimeoutError):return JSONResponse({'error':'model request denied'},403)
        except UpstreamFailure:return JSONResponse({'error':'fixed model upstream unavailable'},502)
        def step(iterator):
            try:return False,next(iterator)
            except StopIteration:return True,None
        async def chunks():
            iterator=stream.chunks()
            try:
                while True:
                    done,chunk=await run_in_threadpool(step,iterator)
                    if done:break
                    yield chunk
            except (Denied,UpstreamFailure):
                # No upstream errors/headers/secrets are relayed. A stream that
                # has already started ends incomplete; Codex must not infer done.
                yield b'event: error\ndata: {"error":{"message":"Bounded model stream ended"}}\n\n'
            finally:stream.close()
        return StreamingResponse(chunks(),media_type='text/event-stream',background=BackgroundTask(stream.close))
    return app
