"""Owner-accepted deployment/package binding and a shared process lease.

The lock is provisioned outside copied runner state, mounted only in runners,
and never created by a task or opportunistically replaced on startup.
"""
import fcntl
import json
import os
from pathlib import Path
import re
import stat
import uuid
from .contracts import canonical,digest
from .ledger import Conflict


def package_identity(config):
    value={key:getattr(config,key) for key in ('deployment_id','repository','owner_id','target_kind',
        'target_identity','runner_image','policy_hash','execution_config')}
    for key in ('paths','credentials'):value[key]={k:str(p) for k,p in getattr(config,key).items()}
    value.update(workflow_hashes=dict(config.workflow_hashes),coding_model=dict(config.coding_model),ownership_file=str(config.ownership_file))
    return digest(value)


def lock_identity(config):
    if getattr(config,'ownership_file',None) is None:raise Conflict('provisioned deployment ownership file required')
    path=Path(config.ownership_file)
    if not path.is_absolute() or '..' in path.parts or any(p.is_symlink() for p in (path,*path.parents)):
        raise Conflict('real provisioned deployment ownership file required')
    fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW)
    try:
        st=os.fstat(fd)
        if not stat.S_ISREG(st.st_mode) or st.st_uid!=os.getuid() or st.st_mode&0o077 or st.st_size>4096:
            raise Conflict('private owner-only deployment lock required')
        raw=os.read(fd,4097);value=json.loads(raw)
        if set(value)!={'version','deployment_id','nonce'} or type(value['version'])!=int or value['version']!=1 or value['deployment_id']!=config.deployment_id or str(uuid.UUID(value['nonce']))!=value['nonce']:
            raise Conflict('provisioned deployment nonce/identity mismatch')
        return {'device':st.st_dev,'inode':st.st_ino,'content_hash':digest(value),'ctime_ns':st.st_ctime_ns,'mtime_ns':st.st_mtime_ns}
    except (ValueError,TypeError,KeyError):raise Conflict('invalid deployment ownership record') from None
    finally:os.close(fd)


def ledger_identity(ledger):
    path=Path(ledger.path)
    if not path.is_absolute() or any(p.is_symlink() for p in (path,*path.parents)):raise Conflict('real absolute ledger required')
    st=path.stat()
    return {'device':st.st_dev,'inode':st.st_ino}


def unresolved_broker(connection,*,excluding=None):
    """Unknown write effects fence admission; failed reads are not write effects."""
    # Do not parse every historical polling response to reconcile a few writes.
    rows = connection.execute("""
        WITH effects AS (
            SELECT DISTINCT json_extract(body, '$.request_id') AS request_id
            FROM advanced_events WHERE kind='broker_effect'
        ), latest AS (
            SELECT identity, max(sequence) AS seq FROM advanced_events
            WHERE kind='broker_request' AND identity IN (SELECT request_id FROM effects)
            GROUP BY identity
        )
        SELECT e.request_id, r.body FROM effects e
        LEFT JOIN latest l ON l.identity=e.request_id
        LEFT JOIN advanced_events r ON r.sequence=l.seq
    """)
    for id, body in rows:
        state = json.loads(body).get('state') if body is not None else None
        if state not in ('confirmed', 'definitive_failure') and not (id == excluding and state == 'intent'):
            return True
    return False



def assert_quiescent(connection, *, require_paused=True):
    paused=connection.execute('SELECT paused FROM control WHERE id=1').fetchone()[0]
    slot=connection.execute('SELECT attempt_id,hold_reason FROM reservation WHERE id=1').fetchone()
    if (require_paused and not paused) or any(slot) or connection.execute("SELECT 1 FROM attempts WHERE status!='released' LIMIT 1").fetchone():
        raise Conflict('paused, fully reconciled stopped ownership required')
    if connection.execute("SELECT 1 FROM effects WHERE status!='confirmed' LIMIT 1").fetchone() or unresolved_broker(connection):
        raise Conflict('unresolved external effects require forward recovery')


def accept_deployment(ledger,config,proof,owner_record, *, ownership=None):
    if not isinstance(owner_record,str) or not 1<=len(owner_record.strip())<=512:raise ValueError('explicit bounded owner record required')
    fields={'source_manifest_sha256','workers_stopped','launch_path_disabled','owner_reference'}
    if (not isinstance(proof,dict) or set(proof)!=fields or proof['workers_stopped'] is not True or proof['launch_path_disabled'] is not True or
        not isinstance(proof['source_manifest_sha256'],str) or not re.fullmatch('[a-f0-9]{64}',proof['source_manifest_sha256']) or
        not isinstance(proof['owner_reference'],str) or not 1<=len(proof['owner_reference'].strip())<=512):
        raise ValueError('explicit owner proof of stopped deployment and disabled launch path required')
    if ownership is not None and (ownership.config is not config or not ownership.valid()):
        raise Conflict('current held deployment lease required')
    with ledger.connect() as c:assert_quiescent(c)
    from .state_fence import StateFence
    fence=StateFence(ledger,config);lineage=fence._read()
    if ownership is not None and fence.lock != ownership.identity:
        raise Conflict('deployment ownership changed during acceptance')
    if lineage is None or lineage['ledger_identity']!=ledger_identity(ledger):
        if ownership is None:
            with DeploymentOwnership(config):lineage=fence.transfer()
        else:
            lineage=fence.transfer()
    elif not fence.valid():raise Conflict('retained history requires forward recovery')
    ledger.fence=fence
    lock=lock_identity(config);identity=ledger_identity(ledger);package=package_identity(config)
    body={'version':1,'operation':'accept-deployment','deployment_id':config.deployment_id,'package_hash':package,
        'ledger_identity':identity,'lock_identity':lock,'lineage_id':lineage['lineage_id'],'deployment_proof':proof,'owner_record':owner_record.strip()}
    with ledger.tx() as c:
        assert_quiescent(c)
        if lock_identity(config)!=lock or ledger_identity(ledger)!=identity:raise Conflict('ownership identity changed during acceptance')
        c.execute("INSERT INTO advanced_events(kind,identity,body,recorded_at) VALUES('lifecycle',?,?,?)",(config.deployment_id,canonical(body),ledger.clock()))
    return body


def accepted_deployment(ledger,config):
    try:
        history=ledger.evidence_history('lifecycle',config.deployment_id)
        accepted=[r['body'] for r in history if r['body'].get('operation')=='accept-deployment']
        if not accepted:return False
        value=accepted[-1]
        from .state_fence import StateFence
        fence=StateFence(ledger,config)
        return (fence.valid() and value.get('lineage_id')==fence._read()['lineage_id'] and value['package_hash']==package_identity(config) and value['ledger_identity']==ledger_identity(ledger) and value['lock_identity']==lock_identity(config))
    except Exception:return False


def accepted_executor(ledger,config,package_hash):
    if not isinstance(package_hash,str) or not re.fullmatch('[a-f0-9]{64}',package_hash):return False
    try:
        history=ledger.evidence_history('lifecycle',config.deployment_id)
        owners=[r['body'] for r in history if r['body'].get('operation')=='accept-deployment']
        resumes=[r['body'] for r in history if r['body'].get('operation')=='resume']
        return bool(owners and resumes and accepted_deployment(ledger,config) and
            resumes[-1]['ownership_acceptance_hash']==digest(owners[-1]) and resumes[-1]['executor_package_hash']==package_hash)
    except Exception:return False


def resume_deployment(ledger,config,package_hash,owner_record):
    if not isinstance(owner_record,str) or not 1<=len(owner_record.strip())<=512:raise ValueError('explicit bounded owner resume record required')
    if not isinstance(package_hash,str) or not re.fullmatch('[a-f0-9]{64}',package_hash):raise ValueError('exact accepted executor package hash required')
    with ledger.tx() as c:
        assert_quiescent(c)
        if not accepted_deployment(ledger,config):raise Conflict('current owner-accepted deployment/package required')
        owners=[r['body'] for r in ledger.evidence_history('lifecycle',config.deployment_id) if r['body'].get('operation')=='accept-deployment']
        body={'version':1,'operation':'resume','executor_package_hash':package_hash,'ownership_acceptance_hash':digest(owners[-1]),'owner_record':owner_record.strip()}
        c.execute("INSERT INTO advanced_events(kind,identity,body,recorded_at) VALUES('lifecycle',?,?,?)",(config.deployment_id,canonical(body),ledger.clock()))
        c.execute('UPDATE control SET paused=0 WHERE id=1')
    return body


class DeploymentOwnership:
    def __init__(self,config):
        self.config=config;self.fd=None
        try:
            self.identity=lock_identity(config)
            fd=os.open(config.ownership_file,os.O_RDWR|os.O_NOFOLLOW);self.fd=fd
            fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
            st=os.fstat(fd)
            if (st.st_dev,st.st_ino)!=(self.identity['device'],self.identity['inode']) or not self.valid():raise Conflict('deployment lock replaced during acquisition')
        except Exception:
            self.close();raise Conflict('deployment already owned or provisioned lock unavailable') from None

    def __enter__(self):return self

    def __exit__(self,*args):self.close()

    def valid(self):
        try:return self.fd is not None and lock_identity(self.config)==self.identity
        except Exception:return False

    def close(self):
        if self.fd is not None:os.close(self.fd);self.fd=None
