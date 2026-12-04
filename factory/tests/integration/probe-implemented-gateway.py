"""Pinned Codex CLI → implemented gateway compatibility, not task isolation.

Default: synthetic upstream/auth only. --live uses existing ChatGPT sign-in in
this trusted gateway process. Fresh child CODEX_HOME gets a job capability only.
No transcript, request body, provider headers or credential values are printed.
"""
import argparse
import json
import os
from pathlib import Path
import shutil
import signal
import socket
import subprocess
import sys
import tempfile
import threading
import time
import uuid
sys.path.insert(0,str(Path(__file__).resolve().parents[3]))
from factory.executor.capabilities import CapabilityStore
from factory.gateway.config import Config, Credentials
from factory.gateway.app import Gateway, FixedUpstream, create_app, Denied, UpstreamFailure


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--live',action='store_true');args=parser.parse_args()
    codex=shutil.which('codex')
    if not codex:raise SystemExit('Pinned Codex CLI unavailable')
    version=subprocess.check_output([codex,'--version'],timeout=5).decode().strip()
    if version!='codex-cli 0.172.0':raise SystemExit('Reviewed Codex CLI version required')
    credentials=Credentials.load(Path.home()/'.codex/auth.json') if args.live else Credentials('synthetic-provider-only','synthetic-account-only')
    observations=[];stream_failures=[]
    class Synthetic:
        def open(self,body,credentials,timeout):
            class Reply:
                status=200;content_type='text/event-stream'
                def close(self):pass
                def chunks(self):
                    message={'id':'msg_fixture','type':'message','role':'assistant','status':'completed',
                             'content':[{'type':'output_text','text':'OK','annotations':[]}]}
                    response={'id':'resp_fixture','object':'response','created_at':int(time.time()),'model':'gpt-6.1-sol',
                              'status':'completed','output':[message],
                              'usage':{'input_tokens':1,'output_tokens':1,'total_tokens':2}}
                    for event in [{'type':'response.created','response':dict(response,status='in_progress',output=[])},
                        {'type':'response.output_item.done','output_index':0,'item':message},
                        {'type':'response.completed','response':response}]:
                        yield ('event: '+event['type']+'\ndata: '+json.dumps(event)+'\n\n').encode()
            return Reply()
    upstream=FixedUpstream() if args.live else Synthetic()
    class Observed:
        def open(self,body,credentials,timeout):
            value=json.loads(body)
            started=time.monotonic()
            reply=upstream.open(body,credentials,timeout)
            observations.append({'model':value['model'],'reasoning_effort':value['reasoning']['effort'],
                'http_status':reply.status,'event_stream':reply.content_type=='text/event-stream',
                'response_type':reply.content_type if reply.content_type in ('text/event-stream','text/plain','text/html','application/json','') else 'other',
                'open_seconds':round(time.monotonic()-started,2),'tool_types':[t.get('type') for t in value.get('tools',[])]})
            return reply
    with tempfile.TemporaryDirectory(prefix='factory-implemented-gateway-') as directory:
        root=Path(directory);root.chmod(0o700);home=root/'home';home.mkdir(mode=0o700);task=root/'task';task.mkdir(mode=0o700)
        deployment=str(uuid.uuid4());ref={'deployment_id':deployment,'attempt_id':str(uuid.uuid4()),'job_id':str(uuid.uuid4()),
            'generation':1,'stage':'agent','configuration_hash':'a'*64}
        store=CapabilityStore(root/'registry',deployment)
        capability=store.issue(ref,deadline=time.time()+25,model='gpt-6.1-sol',reasoning_effort='low')
        config=Config(deployment,root/'registry',root/'unused-auth.json',max_request_seconds=25)
        class InstrumentedGateway(Gateway):
            def open(self,*args,**kwargs):
                try:stream=super().open(*args,**kwargs)
                except UpstreamFailure as error:
                    stream_failures.append(str(error));raise
                class ObservedStream:
                    def close(self):stream.close()
                    def chunks(self):
                        try:yield from stream.chunks()
                        except (Denied,UpstreamFailure) as error:
                            stream_failures.append(str(error));raise
                return ObservedStream()
            def payload(self,raw):
                try:return super().payload(raw)
                except Denied as error:
                    value=json.loads(raw)
                    observations.append({'denied':str(error),'fields':sorted(value),
                        'reasoning':value.get('reasoning'),'stream':value.get('stream'),
                        'include':value.get('include'),'tool_choice':value.get('tool_choice')})
                    raise
        app=create_app(InstrumentedGateway(config,credentials,transport=Observed()))
        import uvicorn
        listener=socket.socket();listener.bind(('127.0.0.1',0));listener.listen(8)
        port=listener.getsockname()[1]
        server=uvicorn.Server(uvicorn.Config(app,host='127.0.0.1',port=port,log_level='critical',access_log=False,
            proxy_headers=False,limit_concurrency=8,timeout_graceful_shutdown=3))
        thread=threading.Thread(target=server.run,kwargs={'sockets':[listener]},daemon=True);thread.start()
        try:
            end=time.monotonic()+5
            while not server.started:
                if time.monotonic()>=end or not thread.is_alive():raise SystemExit('Private gateway fixture did not start')
                time.sleep(.01)
            env={'PATH':os.environ.get('PATH','/usr/bin:/bin'),'HOME':str(home),'CODEX_HOME':str(home),
                 'LANG':'C.UTF-8','FACTORY_JOB_CAPABILITY':capability}
            argv=[codex,'--no-daemon','exec','--ignore-user-config','--ignore-rules','--ephemeral','--skip-git-repo-check',
                  '--sandbox','read-only','--model','gpt-6.1-sol','--cd',str(task)]
            settings={'model_provider':'factory-gateway','model_reasoning_effort':'low','web_search':'disabled',
                'model_providers.factory-gateway.name':'Implemented factory gateway',
                'model_providers.factory-gateway.base_url':f'http://127.0.0.1:{port}/v1',
                'model_providers.factory-gateway.wire_api':'responses','model_providers.factory-gateway.requires_openai_auth':False,
                'model_providers.factory-gateway.env_key':'FACTORY_JOB_CAPABILITY',
                'model_providers.factory-gateway.request_max_retries':0,'model_providers.factory-gateway.stream_max_retries':0}
            for key,value in settings.items():argv.extend(['-c',key+'='+json.dumps(value)])
            argv.append('Reply only with OK. Do not use tools.')
            process=subprocess.Popen(argv,cwd=task,env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,start_new_session=True)
            try:transcript,_=process.communicate(timeout=30)
            except subprocess.TimeoutExpired:
                os.killpg(process.pid,signal.SIGKILL);process.communicate();raise SystemExit('Implemented gateway compatibility deadline exceeded')
            passed=process.returncode==0 and len(observations)==1 and observations[0]['http_status']==200
            print(json.dumps({'probe':'implemented-gateway','live_model':args.live,'cli_version':version,'cli_exit':process.returncode,
                'observations':observations,'stream_failures':stream_failures,
                'cli_error_categories':[name for name in ['stream disconnected','unexpected status','error loading configuration','timed out'] if name.encode() in transcript.lower()],
                'completion_passed':passed,'real_isolation_tested':False}))
            if not passed:raise SystemExit(1)
        finally:
            store.revoke(ref['job_id']);server.should_exit=True;thread.join(timeout=5);listener.close()
            if thread.is_alive():raise SystemExit('Private gateway fixture shutdown incomplete')


if __name__=='__main__':main()
