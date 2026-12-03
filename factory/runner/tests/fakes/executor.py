"""Scripted bounded executor transport. No sockets or Engine operations."""
import json
import tempfile
import uuid
from pathlib import Path


class Transport:
    def __init__(self,steps=()):
        self.steps=list(steps);self.calls=[]

    def request(self,method,path,*,headers,body,timeout,limit):
        if len(self.calls)>=100:raise ValueError('fake call limit')
        self.calls.append({'method':method,'path':path,'body':body,'timeout':timeout,'limit':limit})
        if not self.steps:raise AssertionError('unexpected executor request')
        step=self.steps.pop(0)
        if isinstance(step,Exception):raise step
        status,value=step
        raw=value if isinstance(value,bytes) else json.dumps(value).encode()
        if len(raw)>limit:raise ValueError('fake response bound')
        return status,raw


class StageTransport:
    """Stateful fake executor HTTP/artifact contract; never executes task code."""
    def __init__(self,clock):
        self.clock=clock;self.artifacts={};self.jobs={};self.calls=[];self.lose_start_ack=False
        self.events=[{'id':'test.one','outcome':'passed'},{'id':'test.two','outcome':'passed'}]

    def request(self,method,path,*,headers,body,timeout,limit):
        from factory_runner.contracts import digest
        from factory_runner.task_files import import_bundle,export_bundle,validate_bundle
        if len(self.calls)>=100:raise ValueError('fake executor call ceiling')
        self.calls.append((method,path))
        parts=path.strip('/').split('/');identity=parts[2]
        if parts[1]=='artifacts':
            if method=='PUT' and len(parts)==3:
                metadata=json.loads(body);old=self.artifacts.get(identity)
                if old and old['metadata']!=metadata:return 409,b'{}'
                self.artifacts.setdefault(identity,{'metadata':metadata})
                result={'registration_hash':digest(metadata)}
            elif method=='PUT':
                entry=self.artifacts[identity];metadata=entry['metadata']
                receipt={k:metadata[k] for k in ('manifest','bundle_sha256','byte_count','file_count')}
                validate_bundle(body,receipt);entry['content']=body
                result={'state':'accepted','registration_hash':digest(metadata),'bundle_sha256':receipt['bundle_sha256']}
            elif len(parts)==4:return 200,self.artifacts[identity]['content']
            else:result=self.artifacts[identity]['metadata']
        else:
            if method=='PUT':
                registration=json.loads(body);old=self.jobs.get(identity)
                if old and old['registration']!=registration:return 409,b'{}'
                self.jobs.setdefault(identity,{'registration':registration,'state':'intent'})
            job=self.jobs[identity];ref=job['registration']['execution']
            if method=='POST' and parts[-1]=='start':
                original=self.artifacts[job['registration']['configuration']['input_artifact_id']]
                receipt={k:original['metadata'][k] for k in ('manifest','bundle_sha256','byte_count','file_count')}
                with tempfile.TemporaryDirectory() as folder:
                    root=Path(folder)/'output';import_bundle(original['content'],receipt,root)
                    context=json.loads((root/'context.json').read_text())
                    if digest(context)!=job['registration']['configuration']['context_ref']:raise ValueError('fake context identity mismatch')
                    (root/'context.json').unlink();(root/'report').mkdir()
                    if ref['stage']=='agent':
                        (root/'task/code.py').write_text('print(1)\n')
                        from support import outcome
                        (root/'report/agent-result.json').write_text(json.dumps(outcome()))
                    else:(root/'report/results.json').write_text(json.dumps({'version':1,'events':self.events}))
                    output,output_receipt=export_bundle(root)
                proof={'backend':'docker-v1','execution':ref,'daemon_id':'fake-daemon','daemon_session':'fake-session',
                    'container_id':'f'*64,'descendants_terminated':True,
                    'inspection':{'sha256':'1'*64,'running':False,'finished_at':'2026-11-29T20:00:00Z','exit_code':0,'oom_killed':False},
                    'evidence_path':'normal','supervisor_receipt':{'job_id':ref['job_id'],'configuration_hash':ref['configuration_hash'],'sha256':'2'*64,'descendants_terminated':True}}
                artifact=str(uuid.uuid5(uuid.UUID(identity),'stopped-output'))
                self.artifacts[artifact]={'content':output,'metadata':{'execution':ref,'artifact_id':artifact,
                    'direction':'output','state':'accepted',**output_receipt,'stopped_proof_hash':digest(proof),'snapshot_hash':digest(output_receipt)}}
                job.update(state='stopped',stopped_proof=proof,result={'output_artifact_id':artifact,'output_receipt':output_receipt})
                if ref['stage']=='verification':
                    suite=context['suite']
                    job['result']['suite_receipt']={'argv':suite['argv'],'cwd':suite['cwd'],'started_at':self.clock(),
                        'ended_at':self.clock(),'exit_code':0,'signal':None,'timeout':False,'output_hash':'3'*64,
                        'log_id':str(uuid.uuid4()),'image':suite['image'],'environment':'fake bounded executor transport'}
                if self.lose_start_ack:raise OSError('start acknowledgement lost')
            result={k:v for k,v in job.items() if k!='registration'};result['execution']=ref
        data=json.dumps(result).encode()
        if len(data)>limit:raise ValueError('fake control response exceeded bound')
        return 200,data
