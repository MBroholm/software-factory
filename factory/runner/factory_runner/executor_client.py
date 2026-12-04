"""Fixed executor API client. No Docker socket, caller URLs or retry-on-write."""
import http.client
from contextlib import contextmanager
import ipaddress
import json
import math
import re
import time
import uuid
from pathlib import Path
import tempfile
from urllib.parse import urlsplit
from .contracts import canonical, digest, strict_json, validate_execution, MAX_BODY
from .task_files import MAX_BYTES, validate_bundle, import_bundle, export_bundle


class UnknownExecution(Exception):
    """Write may have happened; keep ownership until exact remote readback."""


class ExecutorConflict(Exception):
    pass


def configuration_hash(reference, configuration, deadline):
    return digest({'execution':{k:v for k,v in reference.items() if k!='configuration_hash'},
                   'configuration':configuration,'deadline':deadline})


class HTTPTransport:
    def __init__(self, origin):
        self.origin=urlsplit(origin)

    def request(self,method,path,*,headers,body,timeout,limit):
        cls=http.client.HTTPSConnection if self.origin.scheme=='https' else http.client.HTTPConnection
        connection=cls(self.origin.hostname,self.origin.port,timeout=timeout)
        end=time.monotonic()+timeout
        try:
            def chunks():
                for offset in range(0,len(body),65536):
                    remaining=end-time.monotonic()
                    if remaining<=0:raise TimeoutError('executor upload deadline')
                    if connection.sock:connection.sock.settimeout(remaining)
                    yield memoryview(body)[offset:offset+65536]
            connection.request(method,path,body=chunks(),headers=headers)
            response=connection.getresponse();chunks=[];total=0
            while True:
                remaining=end-time.monotonic()
                if remaining<=0:raise TimeoutError('executor call deadline')
                if connection.sock:connection.sock.settimeout(remaining)
                chunk=response.read1(min(65536,limit-total+1))
                if not chunk:break
                total+=len(chunk)
                if total>limit:raise ValueError('executor response limit exceeded')
                chunks.append(chunk)
            return response.status,b''.join(chunks)
        finally:connection.close()


class ExecutorClient:
    def __init__(self,origin,bearer,*,transport=None,clock=time.time):
        url=urlsplit(origin)
        if (url.scheme not in ('http','https') or not url.hostname or not url.port or
            url.username or url.password or url.path not in ('','/') or url.query or url.fragment):
            raise ValueError('fixed executor origin required')
        if url.hostname!='executor':
            ip=ipaddress.ip_address(url.hostname)
            if not ip.is_private or ip.is_unspecified or ip.is_multicast:raise ValueError('private executor required')
        if len(bearer)<32 or any(c.isspace() for c in bearer):raise ValueError('invalid executor bearer')
        self.transport=transport or HTTPTransport(origin)
        from contextvars import ContextVar
        self._budget=ContextVar('executor_request_deadline',default=None)
        self.bearer=bearer;self.clock=clock;self.registrations={};self.unknown=set();self.stopped={};self.artifacts={}
        self.retention_pending={}

    @contextmanager
    def bounded(self,deadline):
        if deadline is None:yield;return
        previous=self._budget.get();token=self._budget.set(min(previous,deadline) if previous is not None else deadline)
        try:yield
        finally:self._budget.reset(token)

    def _call(self,method,path,body,deadline,*,binary=False,limit=MAX_BODY,maximum_timeout=5):
        remaining=deadline-self.clock()
        if self._budget.get() is not None:remaining=min(remaining,self._budget.get()-time.monotonic())
        if not math.isfinite(remaining) or remaining<=0:raise ValueError('original deadline exhausted')
        headers={'Authorization':'Bearer '+self.bearer}
        raw=(body if body is not None else b'') if binary else canonical(body).encode() if body is not None else b''
        if not binary and len(raw)>MAX_BODY:raise ValueError('executor control body too large')
        headers['Content-Type']='application/octet-stream' if binary else 'application/json'
        headers['Content-Length']=str(len(raw))
        try:
            status,response=self.transport.request(method,path,headers=headers,body=raw,timeout=min(maximum_timeout,remaining),limit=limit)
            if len(response)>limit:raise ValueError('executor response too large')
        except Exception as exc:
            if method!='GET':
                self.unknown.add(path)
                raise UnknownExecution('executor write outcome unknown; no automatic retry') from exc
            raise
        if status==409:raise ExecutorConflict('executor immutable identity conflict')
        if status>=500 and method!='GET':
            self.unknown.add(path);raise UnknownExecution('executor write outcome unknown')
        if status not in (200,201,202):raise ValueError('executor request refused: '+str(status))
        if method=='GET' and binary:return response
        try:
            value=strict_json(response)
            if not isinstance(value,dict):raise ValueError('executor object response required')
        except ValueError as exc:
            if method!='GET':
                self.unknown.add(path)
                raise UnknownExecution('invalid write acknowledgement; exact readback required') from exc
            raise
        return value

    def _reference(self,ref,deadline):
        validate_execution('execution_reference',ref)
        old=self.registrations.get(ref['job_id'])
        if old and (old['reference']!=ref or old['deadline']!=deadline):raise ValueError('execution identity/deadline changed')
        return '/v1/jobs/'+ref['job_id']

    def recovery(self):
        return self._call('GET','/v1/recovery',None,self.clock()+5)

    def readiness(self):
        """Authenticated bounded read; never retries or grants execution itself."""
        return self._call('GET','/v1/readiness',None,self.clock()+5)

    def _identity(self,value,ref):
        if value.get('execution')!=ref:raise ValueError('executor response identity mismatch')
        if value.get('state')=='not_started':raise UnknownExecution('executor proved container creation was not issued; no stopped execution or verification result')
        if value.get('state') not in ('intent','created','running','stopping','stopped','unknown'):
            raise ValueError('unknown executor state')
        if value['state']=='stopped':
            proof=value.get('stopped_proof')
            validate_execution('stopped_proof',proof)
            if proof.get('backend')!='docker-v1' or proof.get('execution')!=ref:
                raise ValueError('executor stopped proof mismatch')
            self.stopped[ref['job_id']]=proof
        return value

    def register(self,ref,config,*,deadline):
        path=self._reference(ref,deadline)
        keys={'image_id','policy_id','input_artifact_id','workspace_id','context_ref'}
        if set(config)!=keys:raise ValueError('fixed executor configuration fields required')
        for key in ('image_id','policy_id'):
            if not re.fullmatch(r'[A-Za-z0-9_.-]{1,100}',config[key]):raise ValueError('approved policy/image ID required')
        for key in ('input_artifact_id','workspace_id'):
            if str(uuid.UUID(config[key]))!=config[key]:raise ValueError('canonical artifact/workspace UUID required')
        if not re.fullmatch(r'[a-f0-9]{64}',config['context_ref']):raise ValueError('context hash required')
        body={'contract_version':1,'execution':ref,'configuration':config,'deadline':deadline}
        if ref['configuration_hash']!=configuration_hash(ref,config,deadline):
            raise ValueError('execution configuration hash mismatch')
        old=self.registrations.get(ref['job_id'])
        if old and old['request_hash']!=digest(body):raise ValueError('immutable registration changed')
        self.registrations[ref['job_id']]={'reference':dict(ref),'deadline':deadline,'request_hash':digest(body)}
        if path in self.unknown:raise UnknownExecution('registration requires exact readback')
        return self._identity(self._call('PUT',path,body,deadline),ref)

    def start(self,ref,*,deadline):
        path=self._reference(ref,deadline)+'/start'
        if ref['job_id'] not in self.registrations:raise ValueError('registered execution required')
        if path in self.unknown:raise UnknownExecution('start requires exact readback')
        # Native startup includes the bounded kernel quota probe (up to 30s),
        # plus exact Engine preparation. This is a private worker RPC, not the
        # quick orchestrator dispatch acknowledgement. Never extend the original
        # deadline or the caller's shorter recovery/cancellation budget.
        return self._identity(self._call('POST',path,{'configuration_hash':ref['configuration_hash']},deadline,maximum_timeout=45),ref)

    def status(self,ref,*,deadline):
        path=self._reference(ref,deadline)
        # Recovery reads remain possible after useful execution's deadline.
        return self._identity(self._call('GET',path,None,max(deadline,self.clock()+5)),ref)

    def stop(self,ref,reason,*,deadline):
        if reason not in ('cancellation','deadline','owner'):raise ValueError('typed stop reason required')
        path=self._reference(ref,deadline)+'/stop'
        if path in self.unknown:raise UnknownExecution('stop requires exact readback')
        return self._identity(self._call('POST',path,{'execution':ref,'reason':reason},max(deadline,self.clock()+5)),ref)

    def upload_input(self,ref,artifact_id,data,receipt,*,deadline):
        self._reference(ref,deadline)
        if str(uuid.UUID(artifact_id))!=artifact_id:raise ValueError('canonical artifact UUID required')
        validate_bundle(data,receipt)
        metadata={'contract_version':1,'execution':ref,'artifact_id':artifact_id,'direction':'input',**receipt}
        old=self.artifacts.get(artifact_id)
        if old and old!=digest(metadata):raise ValueError('immutable artifact registration changed')
        self.artifacts[artifact_id]=digest(metadata)
        path='/v1/artifacts/'+artifact_id
        # Immutable PUTs may restage the same interrupted content; never start a
        # job from a staging response. Executor must enforce atomic acceptance.
        registered=self._call('PUT',path,metadata,deadline)
        if registered.get('registration_hash')!=digest(metadata):raise ValueError('artifact registration mismatch')
        result=self._call('PUT',path+'/content',data,deadline,binary=True)
        if (result.get('state')!='accepted' or result.get('registration_hash')!=digest(metadata)
            or result.get('bundle_sha256')!=receipt['bundle_sha256']):raise ValueError('artifact not atomically accepted')
        return result

    def release_for_retention(self, id, value):
        # Read back before every idempotent notification, including after a lost
        # acknowledgement. This route cannot launch or replace an execution.
        if str(uuid.UUID(id)) != id or value['execution']['job_id'] != id:
            raise ValueError('Exact retention job required')
        path = '/v1/jobs/' + id + '/retention'
        status = self._call('GET', path, None, self.clock()+2, maximum_timeout=2)
        if status.get('execution') != value['execution']: raise ValueError('Retention execution changed')
        if status.get('release') is None:
            status = self._call('PUT', path, value, self.clock()+2, maximum_timeout=2)
        if status != {'execution': value['execution'], 'release': value}:
            raise ValueError('Retention release receipt changed')
        self.unknown.discard(path)
        return status

    def download_output(self,ref,artifact_id,receipt,*,deadline):
        self._reference(ref,deadline)
        if str(uuid.UUID(artifact_id))!=artifact_id or ref['job_id'] not in self.stopped:
            raise ValueError('exact-job stopped proof required before output download')
        path='/v1/artifacts/'+artifact_id
        metadata=self._call('GET',path,None,max(deadline,self.clock()+5))
        if (metadata.get('execution')!=ref or metadata.get('artifact_id')!=artifact_id or
            metadata.get('direction')!='output' or metadata.get('state')!='accepted' or
            metadata.get('stopped_proof_hash')!=digest(self.stopped[ref['job_id']]) or
            not re.fullmatch(r'[a-f0-9]{64}',metadata.get('snapshot_hash','')) or
            any(metadata.get(k)!=v for k,v in receipt.items())):
            raise ValueError('stopped output artifact identity mismatch')
        data=self._call('GET',path+'/content',None,max(deadline,self.clock()+5),binary=True,limit=MAX_BYTES)
        validate_bundle(data,receipt)
        # Output bytes and proofs remain in the immutable executor registry.
        # A lost cleanup acknowledgement never invalidates the verified result;
        # retry the exact acknowledgement on the next download, never relaunch.
        try:
            result=self._call('POST','/v1/jobs/'+ref['job_id']+'/acknowledge-output',
                {'execution':ref,'output_artifact_id':artifact_id,'bundle_sha256':receipt['bundle_sha256']},max(deadline,self.clock()+5))
            if result.get('execution')!=ref or result.get('output_artifact_id')!=artifact_id or result.get('workspace_returned') is not True:
                raise ValueError('workspace return unconfirmed')
            self.retention_pending.pop(ref['job_id'],None)
        except Exception:
            self.retention_pending[ref['job_id']]=ref
        return data


class StageExecution:
    """Agent/verifier stage adapter using only the bounded executor API.

    Reviewed executor profiles resolve image/policy IDs. Context is immutable
    input next to the exported task directory, not task-selectable Docker argv.
    """
    def __init__(self,client,ledger,candidates,policy,deployment_id,*,sleep=time.sleep):
        self.client=client;self.ledger=ledger;self.candidates=candidates;self.policy=policy
        if str(uuid.UUID(deployment_id))!=deployment_id:raise ValueError('canonical deployment identity required')
        self.deployment_id=deployment_id;self.sleep=sleep

    def stopped_for(self,attempt):
        return [p for p in self.client.stopped.values() if p['execution']['attempt_id']==attempt]

    def _wait(self,ref,original_deadline,stage_deadline,cancelled):
        remaining=stage_deadline-self.client.clock()
        monotonic_end=time.monotonic()+max(0,remaining)
        while self.client.clock()<stage_deadline and time.monotonic()<monotonic_end and not cancelled():
            status=self.client.status(ref,deadline=original_deadline)
            if status['state']=='stopped':return status
            if status['state']=='unknown':raise UnknownExecution('executor job identity unresolved')
            self.sleep(min(.1,max(0,stage_deadline-self.client.clock())))
        self.client.stop(ref,'cancellation' if cancelled() else 'deadline',deadline=original_deadline)
        cleanup_end=time.monotonic()+5
        while time.monotonic()<cleanup_end:
            status=self.client.status(ref,deadline=original_deadline)
            if status['state']=='stopped':return status
            self.sleep(.1)
        raise UnknownExecution('executor cleanup is not proven')

    def _stage(self,attempt,stage,task_bundle,task_receipt,context,*,deadline,on_registered,cancelled):
        state=self.ledger.get(attempt)
        original_deadline=state['deadline']
        deadline=min(deadline,original_deadline-10)
        if cancelled() or deadline<=self.client.clock():raise ValueError('stage cancelled or expired before dispatch')
        # Output snapshots contain the complete task tree, including unchanged
        # source. Reject an impossible budget before registration or a model call.
        output_limit=self.policy.data['limits']['output_bytes']
        if task_receipt['byte_count']>=output_limit:
            raise ValueError('complete task snapshot exceeds output budget; review policy before dispatch')
        generation=self.ledger.slot()['generation'];job=str(uuid.uuid4());artifact=str(uuid.uuid4())
        # The trusted executor consumes context.json from the accepted bundle and
        # checks this hash before mounting only task/ as the payload workspace.
        with tempfile.TemporaryDirectory(prefix='factory-stage-') as folder:
            root=Path(folder);import_bundle(task_bundle,task_receipt,root/'task')
            context={**context,'version':1,'attempt_id':attempt,'stage':stage,
                     'stage_deadline':deadline,'attempt_deadline':original_deadline}
            (root/'context.json').write_text(canonical(context))
            bundle,receipt=export_bundle(root)
        image=context['image']
        profile=('agent-' if stage=='agent' else 'verifier-')+digest({'policy':self.policy.policy_hash,'suite':context.get('suite_id')})[:32]
        config={'image_id':'image-'+digest(image)[:32],'policy_id':profile,'input_artifact_id':artifact,
                'workspace_id':str(uuid.uuid4()),'context_ref':digest(context)}
        ref={'job_id':job,'deployment_id':self.deployment_id,'attempt_id':attempt,'generation':generation,
             'stage':stage,'configuration_hash':''}
        ref['configuration_hash']=configuration_hash(ref,config,original_deadline)
        on_registered(ref)
        self.client.upload_input(ref,artifact,bundle,receipt,deadline=original_deadline)
        self.client.register(ref,config,deadline=original_deadline)
        if cancelled():
            self.client.stop(ref,'cancellation',deadline=original_deadline)
        else:self.client.start(ref,deadline=original_deadline)
        status=self._wait(ref,original_deadline,deadline,cancelled)
        result=status.get('result')
        if not isinstance(result,dict) or not isinstance(result.get('output_artifact_id'),str) or not isinstance(result.get('output_receipt'),dict):
            raise ValueError('stopped executor output registration unavailable')
        data=self.client.download_output(ref,result['output_artifact_id'],result['output_receipt'],deadline=original_deadline)
        validate_bundle(data,result['output_receipt'])
        if ref['job_id'] in getattr(self.client,'retention_pending',{}):
            self.ledger.append_evidence('execution',ref['job_id'],{'workspace_return_pending':True,'execution':ref})
        return ref,status,result,data

    def run_agent(self,p,attempt,*,deadline,on_registered,cancelled,input_bundle,input_receipt):
        deadline=min(deadline,self.client.clock()+self.policy.data['limits']['stage_timeout'])
        context={'image':self.policy.data['agent_image'],'policy_hash':self.policy.policy_hash,
                 'approved_payload':p,'coding_model':{'model':'gpt-6.1-sol','reasoning_effort':'low','auth_mode':'chatgpt'}}
        ref,status,result,data=self._stage(attempt,'agent',input_bundle,input_receipt,context,
            deadline=deadline,on_registered=on_registered,cancelled=cancelled)
        with tempfile.TemporaryDirectory(prefix='factory-agent-output-') as folder:
            root=Path(folder)/'output';import_bundle(data,result['output_receipt'],root)
            bundle,receipt=export_bundle(root/'task')
            agent=strict_json((root/'report/agent-result.json').read_bytes())
        return {'result':agent,'execution':ref,'stopped_proof':status['stopped_proof'],
                'artifact_id':result['output_artifact_id'],'snapshot_hash':digest(result['output_receipt']),
                'receipt':receipt,'bundle':bundle}

    def execute_verification(self,candidate,suite,limits,*,deadline,on_registered):
        bundle,receipt=self.candidates.export(candidate['candidate_sha'])
        if digest(receipt['manifest'])!=candidate['content_hash']:raise ValueError('candidate export changed')
        context={'image':suite['image'],'policy_hash':self.policy.policy_hash,'candidate_sha':candidate['candidate_sha'],
                 'candidate_content_hash':candidate['content_hash'],'suite_id':suite['id'],'suite':suite,'limits':limits}
        cancelled=lambda:bool(self.ledger.get(candidate['attempt_id'])['cancellation'])
        ref,status,result,data=self._stage(candidate['attempt_id'],'verification',bundle,receipt,context,
            deadline=deadline,on_registered=on_registered,cancelled=cancelled)
        with tempfile.TemporaryDirectory(prefix='factory-verifier-output-') as folder:
            root=Path(folder)/'output';import_bundle(data,result['output_receipt'],root)
            report_path=root/'report'/('results.json' if suite['adapter']=='unittest-json' else 'results.xml')
            if report_path.is_symlink():raise ValueError('machine report symlink rejected')
            raw=report_path.read_bytes()
            after=export_bundle(root/'task')[1]['manifest']
        receipt=result.get('suite_receipt')
        if not isinstance(receipt,dict):raise ValueError('trusted suite receipt missing')
        return {**receipt,'execution':ref,'stopped_proof':status['stopped_proof'],'report':raw,
                'source_before':candidate['content_hash'],'source_after':digest(after)}
