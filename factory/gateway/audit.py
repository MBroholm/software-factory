"""Bounded gateway-owned evidence; no prompts, response text or credentials.

Two immutable records per execution at most. This directory is never mounted
in a task; the executor receives a read-only mount for native evidence checks.
"""
import hashlib
import json
import math
import os
from pathlib import Path
import stat
import tempfile

KINDS=frozenset(('response-completed','unapproved-denied'))


def private_root(path):
    path=Path(path)
    if not path.is_absolute() or any(p.is_symlink() for p in (path,*path.parents)):
        raise ValueError('real absolute gateway audit directory required')
    st=path.stat()
    if not stat.S_ISDIR(st.st_mode) or st.st_uid!=os.getuid() or st.st_mode&0o077:
        raise ValueError('owner-only gateway audit directory required')
    return path


class Audit:
    def __init__(self,root):self.root=private_root(root)

    def record(self,kind,record,*,clock,request_hash,response_hash=None,response_bytes=0):
        if kind not in KINDS:raise ValueError('fixed gateway audit kind required')
        root=private_root(self.root)
        checked=clock()
        if type(checked) not in (int,float) or not math.isfinite(checked):raise ValueError('finite audit clock required')
        value={'version':1,'kind':kind,'execution':record['execution'],'boot_id':record['boot_id'],
            'checked_at':checked,'model':record['model'],'reasoning_effort':record['reasoning_effort'],
            'auth_mode':'chatgpt','request_sha256':request_hash,
            'response_sha256':response_hash,'response_bytes':response_bytes}
        raw=json.dumps(value,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
        destination=root/(record['execution']['job_id']+'.'+kind+'.json')
        fd,name=tempfile.mkstemp(prefix='.audit-',dir=root)
        try:
            with os.fdopen(fd,'wb') as output:output.write(raw);output.flush();os.fsync(output.fileno())
            try:os.link(name,destination)  # Atomic first-wins, never renew evidence.
            except FileExistsError:
                from .config import private_bytes,strict_json
                previous=strict_json(private_bytes(destination,4096))
                if previous.get('execution')!=record['execution'] or previous.get('kind')!=kind or previous.get('boot_id')!=record['boot_id']:
                    raise ValueError('gateway audit identity collision')
            directory=os.open(root,os.O_DIRECTORY|os.O_NOFOLLOW)
            try:os.fsync(directory)
            finally:os.close(directory)
        finally:os.unlink(name)


class CompletedStream:
    """Inspect bounded SSE frames before their bytes leave the trusted gateway."""
    def __init__(self,audit,record,clock,request_hash,maximum):
        self.audit=audit;self.record=record;self.clock=clock;self.request_hash=request_hash
        self.maximum=maximum;self.pending=b'';self.hash=hashlib.sha256();self.total=0;self.completed=False

    def feed(self,chunk):
        self.total+=len(chunk)
        if self.total>self.maximum:raise ValueError('gateway audit stream ceiling')
        self.hash.update(chunk);self.pending+=chunk
        # Responses may contain a large output item; bounded by the same fixed
        # response ceiling as forwarding, never by caller-controlled SSE length.
        normalized=self.pending.replace(b'\r\n',b'\n')
        while b'\n\n' in normalized:
            frame,normalized=normalized.split(b'\n\n',1)
            data=b'\n'.join(line[5:].lstrip(b' ') for line in frame.split(b'\n') if line.startswith(b'data:'))
            if not data or data==b'[DONE]':continue
            from .config import strict_json
            event=strict_json(data)
            if not isinstance(event,dict):raise ValueError('typed Responses event required')
            if event.get('type')=='response.completed' and not self.completed:
                # A failed/incomplete response cannot establish compatibility.
                response=event.get('response')
                if not isinstance(response,dict) or response.get('status')!='completed' or response.get('model')!=self.record['model']:
                    raise ValueError('completed fixed-model response required')
                self.audit.record('response-completed',self.record,clock=self.clock,request_hash=self.request_hash,
                    response_hash=self.hash.hexdigest(),response_bytes=self.total)
                self.completed=True
        # Preserve a trailing CR: it may be the first half of a CRLF delimiter.
        self.pending=normalized
