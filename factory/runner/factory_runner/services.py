"""Named user units; missing invocation/cgroup evidence is unknown, never stopped."""
import os
import subprocess
from pathlib import Path
import uuid
import time

class Services:
    def name(self,id): return f'factory-attempt@{uuid.UUID(id)}.service'
    def command(self,*args):
        remaining=min(5,self.deadline-time.monotonic()) if getattr(self,'deadline',None) else 5
        if remaining<=0:raise TimeoutError('unit observation budget exhausted')
        r=subprocess.run(['systemctl','--user',*args],capture_output=True,text=True,timeout=remaining)
        if r.returncode: raise RuntimeError('user service-manager request failed')
        return r.stdout
    def start(self,id):
        self.command('start',self.name(id))
        return self.identity(id)
    def identity(self,id):
        # Worker runs in that exact invocation; systemctl reads supplement environment evidence.
        values=dict(line.split('=',1) for line in self.command('show',self.name(id),'--property=InvocationID,ActiveState,SubState,ControlGroup,Result').splitlines() if '=' in line)
        invocation=values.get('InvocationID')
        if not invocation: raise RuntimeError('unit invocation unknown')
        return {'unit_name':self.name(id),'boot_id':Path('/proc/sys/kernel/random/boot_id').read_text().strip(),'invocation_id':invocation}
    def stopped(self,id):
        identity=self.identity(id)
        values=dict(line.split('=',1) for line in self.command('show',self.name(id),'--property=ActiveState,SubState,ControlGroup,Result').splitlines() if '=' in line)
        group=values.get('ControlGroup','')
        quiescent=(values.get('ActiveState') in {'inactive','failed'} and values.get('SubState') in {'dead','failed'}) or (values.get('ActiveState')=='active' and values.get('SubState')=='exited')
        empty=not group and quiescent
        if group:
            root=Path('/sys/fs/cgroup')/group.lstrip('/')
            try:
                # cgroup.events populated covers descendants, unlike only checking main PID.
                events=dict(x.split() for x in (root/'cgroup.events').read_text().splitlines())
                empty=events.get('populated')=='0'
            except FileNotFoundError:
                if root.exists(): raise RuntimeError('cgroup population evidence unavailable')
                empty=quiescent
        return {**identity,'cgroup_empty':empty and quiescent}

    def stop(self,id):
        # systemd applies TimeoutStopSec and KillMode to the complete cgroup.
        self.command('stop',self.name(id))
    def observe(self,id):
        identity=self.identity(id)
        values=dict(line.split('=',1) for line in self.command('show',self.name(id),'--property=ActiveState,SubState,ActiveEnterTimestampMonotonic').splitlines() if '=' in line)
        proof=self.stopped(id)
        if any(proof[k]!=identity[k] for k in identity):raise RuntimeError('unit changed during observation')
        quiescent=(values.get('ActiveState') in {'inactive','failed'} and values.get('SubState') in {'dead','failed'}) or (values.get('ActiveState')=='active' and values.get('SubState')=='exited')
        return {**proof,'quiescent':quiescent,'active':not quiescent,'clock_safe':True}

    def verify_drained(self):
        import json
        units=json.loads(self.command('list-units','--all','--plain','--output=json','factory-attempt@*.service'))
        for unit in units:
            name=unit['unit']
            id=name.removeprefix('factory-attempt@').removesuffix('.service')
            observation=self.observe(id)
            if not observation['quiescent'] or not observation['cgroup_empty']:raise RuntimeError('worker remains live or unknown')
        return True


class AdvancedDispatch:
    """Quick once-only dispatch into one trusted controller thread, never a job.

    Durable claims fence lost scheduling acknowledgements. Restart recovery
    observes existing execution; it never submits a replacement worker.
    """
    def __init__(self,worker,*,submit=None):
        import threading
        self.worker=worker;self.lock=threading.Lock();self.pending=set();self.threads=[];self.closed=False
        if submit is None:
            def submit(fn,id):
                thread=threading.Thread(target=fn,args=(id,),name='factory-controller',daemon=True)
                self.threads.append(thread);thread.start()
        self.submit=submit

    def dispatch(self,id):
        with self.lock:
            if self.closed or self.pending:
                from .ledger import Conflict
                raise Conflict('controller unavailable')
            self.worker.dispatch(id);self.pending.add(id)
            try:self.submit(self._run,id)
            except Exception:
                self.pending.discard(id);raise

    def _run(self,id):
        try:self.worker.run(id)
        finally:
            with self.lock:self.pending.discard(id)

    def active(self,id):
        with self.lock:return id in self.pending

    def close(self,timeout=10):
        with self.lock:self.closed=True
        end=time.monotonic()+max(0,min(10,timeout))
        for thread in self.threads:thread.join(timeout=max(0,end-time.monotonic()))
        return not any(thread.is_alive() for thread in self.threads)


class DockerServices:
    """All-job recovery through the executor; never invokes a service manager."""
    def __init__(self,ledger,client,*,active=None):
        self.ledger=ledger;self.client=client;self.is_active=active or (lambda id:False);self.deadline=None

    def active(self,id):return bool(self.is_active(id))

    def observe(self,id):
        from contextlib import nullcontext
        from .contracts import validate_advanced
        a=self.ledger.get(id)
        if a['payload'].get('contract_version')!=2:raise ValueError('Docker observation requires advanced attempt')
        proofs=[];running=False
        with self.client.bounded(self.deadline) if self.deadline is not None else nullcontext():
            for ref in a['executions']:
                value=self.client.status(ref,deadline=a['deadline'])
                if value.get('execution')!=ref:raise RuntimeError('foreign executor observation')
                if value.get('state')!='stopped':running=True;continue
                proof=validate_advanced('stopped_proof',value.get('stopped_proof'))
                if proof['backend']!='docker-v1' or proof['execution']!=ref:raise RuntimeError('foreign Docker stopped proof')
                proofs.append(proof)
        return {'backend':'docker-v1','proofs':proofs,'active':running,'all_stopped':bool(a['executions']) and len(proofs)==len(a['executions'])}

    def stop(self,id,reason='owner'):
        from contextlib import nullcontext
        a=self.ledger.get(id)
        if a['payload'].get('contract_version')!=2:raise ValueError('Docker stop requires advanced attempt')
        with self.client.bounded(self.deadline) if self.deadline is not None else nullcontext():
            for ref in a['executions']:
                value=self.client.status(ref,deadline=a['deadline'])
                if value.get('execution')!=ref:raise RuntimeError('foreign executor observation')
                if value.get('state')!='stopped':self.client.stop(ref,reason,deadline=a['deadline'])

    def verify_drained(self):
        slot=self.ledger.slot()
        if not slot['attempt_id']:return True
        id=slot['attempt_id']
        if self.active(id) or not self.observe(id)['all_stopped']:raise RuntimeError('advanced controller or execution remains live/unknown')
        return True
