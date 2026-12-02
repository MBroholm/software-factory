"""History fence outside copied runner state; rewound state cannot replace it.

A pending write precedes SQLite commit. Only observing its exact committed
history can complete that pending record; an older history remains held.
"""
import hashlib
import fcntl
import time
from contextlib import contextmanager
from functools import wraps
import json
import os
from pathlib import Path
import stat
import tempfile
import uuid
from .contracts import canonical
from .ledger import Conflict

TABLES=('tasks','authorizations','attempts','reservation','questions','effects','push_recovery','rejected_pr_recovery')


def history_hash(connection):
    value=hashlib.sha256()
    for name in TABLES:
        value.update((name+'\n').encode())
        columns=[r[1] for r in connection.execute('PRAGMA table_info('+name+')')]
        if not columns:raise Conflict('complete historical schema required')
        order=','.join('"'+c+'"' for c in columns)
        for row in connection.execute('SELECT * FROM '+name+' ORDER BY '+order):value.update((canonical(list(row))+'\n').encode())
    tables={r[0] for r in connection.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    value.update(b'operational-events\n')
    if 'advanced_events' in tables:
        for row in connection.execute("SELECT kind,identity,body,recorded_at FROM advanced_events WHERE kind NOT IN ('lifecycle','baseline') ORDER BY sequence"):
            value.update((canonical(list(row))+'\n').encode())
    return value.hexdigest()


def serialized(method):
    @wraps(method)
    def run(self,*args,**kwargs):
        with self._lock():return method(self,*args,**kwargs)
    return run


class StateFence:
    def __init__(self,ledger,config):
        from .ownership import lock_identity
        self.ledger=ledger;self.config=config;self.lock=lock_identity(config)
        self.path=Path(str(config.ownership_file)+'.history.json')

    @contextmanager
    def _lock(self):
        path=Path(str(self.config.ownership_file)+'.history.lock')
        fd=os.open(path,os.O_CREAT|os.O_RDWR|os.O_NOFOLLOW,0o600)
        try:
            st=os.fstat(fd)
            if not stat.S_ISREG(st.st_mode) or st.st_uid!=os.getuid() or st.st_mode&0o077:raise Conflict('private history serialization lock required')
            end=time.monotonic()+5
            while True:
                try:fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB);break
                except BlockingIOError:
                    if time.monotonic()>=end:raise Conflict('history fence update still in progress')
                    time.sleep(.01)
            yield
        finally:os.close(fd)

    def _identity(self):
        from .ownership import ledger_identity,lock_identity
        if lock_identity(self.config)!=self.lock:raise Conflict('deployment ownership file changed')
        return ledger_identity(self.ledger)

    def _read(self):
        if not self.path.exists() and not self.path.is_symlink():return None
        fd=os.open(self.path,os.O_RDONLY|os.O_NOFOLLOW)
        try:
            st=os.fstat(fd)
            if not stat.S_ISREG(st.st_mode) or st.st_uid!=os.getuid() or st.st_mode&0o077 or st.st_size>16384:raise Conflict('private deployment history fence required')
            value=json.loads(os.read(fd,16385))
        finally:os.close(fd)
        fields={'version','deployment_id','ownership_hash','lineage_id','ledger_identity','history_hash','pending'}
        if (not isinstance(value,dict) or set(value)!=fields or type(value['version'])!=int or value['version']!=1 or
            value['deployment_id']!=self.config.deployment_id or value['ownership_hash']!=self.lock['content_hash'] or
            str(uuid.UUID(value['lineage_id']))!=value['lineage_id']):raise Conflict('history fence identity mismatch')
        return value

    def _write(self,value):
        fd,name=tempfile.mkstemp(prefix='.history-',dir=self.path.parent)
        try:
            with os.fdopen(fd,'w') as stream:stream.write(canonical(value));stream.flush();os.fsync(stream.fileno())
            os.replace(name,self.path)
            directory=os.open(self.path.parent,os.O_DIRECTORY)
            try:os.fsync(directory)
            finally:os.close(directory)
        finally:
            if Path(name).exists():Path(name).unlink()

    def _hash(self):
        with self.ledger.connect() as c:return history_hash(c)

    def _bootstrap(self):
        """Called only while owning the shared deployment lease or transferring."""
        value=self._read();current=self._hash();identity=self._identity()
        if value is None:
            value={'version':1,'deployment_id':self.config.deployment_id,'ownership_hash':self.lock['content_hash'],
                'lineage_id':str(uuid.uuid4()),'ledger_identity':identity,'history_hash':current,'pending':None}
            self._write(value)
        elif value['ledger_identity']!=identity:raise Conflict('copied state requires explicit stopped owner migration')
        return value

    @serialized
    def bootstrap(self):return self._bootstrap()

    @serialized
    def transfer(self):
        """Caller holds the deployment lease and has checked paused old ownership."""
        value=self._read()
        if value is None:return self._bootstrap()
        current=self._hash();expected=value['pending']['history_hash'] if value['pending'] else value['history_hash']
        if current!=expected:raise Conflict('state replacement would forget newer retained history')
        value.update(ledger_identity=self._identity(),history_hash=current,pending=None);self._write(value)
        return value

    @serialized
    def valid(self):
        try:
            value=self._read()
            if value is None or value['ledger_identity']!=self._identity():return False
            current=self._hash()
            if value['pending']:
                if current!=value['pending']['history_hash']:return False
                # Forward completion only: SQLite durably contains the exact
                # proposed new history; an old snapshot can never satisfy this.
                value.update(history_hash=current,pending=None);self._write(value)
            return current==value['history_hash']
        except Exception:return False

    @serialized
    def prepare(self,before,connection):
        after=history_hash(connection)
        if before==after:return None # Recovery pause/metadata may remain available.
        value=self._read()
        if value is None or value['ledger_identity']!=self._identity():raise Conflict('unaccepted/copy history ownership requires forward recovery')
        if value['pending']:
            if before!=value['pending']['history_hash']:raise Conflict('pending history cannot be rewound')
            value.update(history_hash=before,pending=None)
        if value['history_hash']!=before:raise Conflict('retained history differs from deployment fence')
        ticket={'transaction_id':str(uuid.uuid4()),'history_hash':after}
        value['pending']=ticket;self._write(value);return ticket

    @serialized
    def confirm(self,ticket):
        if ticket is None:return
        value=self._read()
        if value and value['pending']==ticket:
            value.update(history_hash=ticket['history_hash'],pending=None);self._write(value)


def attach(ledger,config,*,bootstrap=False):
    fence=StateFence(ledger,config)
    if bootstrap:fence.bootstrap()
    ledger.fence=fence
    return fence
