"""Named user units; missing invocation/cgroup evidence is unknown, never stopped."""
import os
import subprocess
from pathlib import Path
import uuid
import time



class Dispatch:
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
        from .contracts import validate_execution
        a=self.ledger.get(id)
        if a['payload'].get('contract_version')!=2:raise ValueError('Docker observation requires factory attempt')
        proofs=[];running=False
        with self.client.bounded(self.deadline) if self.deadline is not None else nullcontext():
            for ref in a['executions']:
                value=self.client.status(ref,deadline=a['deadline'])
                if value.get('execution')!=ref:raise RuntimeError('foreign executor observation')
                if value.get('state')!='stopped':running=True;continue
                proof=validate_execution('stopped_proof',value.get('stopped_proof'))
                if proof['backend']!='docker-v1' or proof['execution']!=ref:raise RuntimeError('foreign Docker stopped proof')
                proofs.append(proof)
        return {'backend':'docker-v1','proofs':proofs,'active':running,'all_stopped':bool(a['executions']) and len(proofs)==len(a['executions'])}

    def stop(self,id,reason='owner'):
        from contextlib import nullcontext
        a=self.ledger.get(id)
        if a['payload'].get('contract_version')!=2:raise ValueError('Docker stop requires factory attempt')
        with self.client.bounded(self.deadline) if self.deadline is not None else nullcontext():
            for ref in a['executions']:
                value=self.client.status(ref,deadline=a['deadline'])
                if value.get('execution')!=ref:raise RuntimeError('foreign executor observation')
                if value.get('state')!='stopped':self.client.stop(ref,reason,deadline=a['deadline'])

    def verify_drained(self):
        slot=self.ledger.slot()
        if not slot['attempt_id']:return True
        id=slot['attempt_id']
        if self.active(id) or not self.observe(id)['all_stopped']:raise RuntimeError('factory controller or execution remains live/unknown')
        return True
