"""Return an acknowledged stopped workspace without deleting execution history."""
import fcntl
import hashlib
import json
import os
import stat
from .contracts import validate
from .identity import canonical,digest
from .registry import Held
from .storage import QuotaPool,private_directory,private_json,write_private


def return_workspace(registry,storage,job):
    id=job['execution']['job_id']
    validate('stopped_proof',job.get('stopped_proof'))
    if job['state']!='stopped' or job.get('output_hold') or not job['stopped_proof']['descendants_terminated']:
        raise Held('proven stopped output required')
    artifact=registry.artifact(job['result']['output_artifact_id'],job['execution'])
    registry.content(artifact['metadata']['artifact_id'],job['execution'])
    pool=QuotaPool(registry,storage.root)
    with registry.transaction() as c:
        prior=c.execute("SELECT body FROM events WHERE kind='workspace_returned' AND identity=?",(id,)).fetchone()
        lease=c.execute("SELECT body FROM events WHERE kind='quota_lease' AND identity=? ORDER BY seq DESC LIMIT 1",(id,)).fetchone()
    if prior:
        receipt=json.loads(prior[0]);staging=pool.pool/('.returning-'+id)
        if staging.exists() or staging.is_symlink():
            fd=os.open(pool.root/'.pool.lock',os.O_CREAT|os.O_RDWR|os.O_NOFOLLOW,0o600)
            try:
                fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
                staged=private_directory(staging);st=staged.stat();target=pool.pool/receipt['slot']
                if list(staged.iterdir()) or [st.st_dev,st.st_ino]!=receipt['filesystem_identity'] or target.exists() or target.is_symlink():
                    raise Held('interrupted slot publication identity changed')
                staged.rename(target)
                directory=os.open(pool.pool,os.O_DIRECTORY)
                try:os.fsync(directory)
                finally:os.close(directory)
            finally:os.close(fd)
        return receipt
    if not lease:raise Held('original verified quota lease required')
    lease=json.loads(lease[0]);slot=lease['slot'];declared=pool.slots.get(slot)
    if lease['state']!='verified' or lease['execution']!=job['execution'] or lease['owner_quota_receipt']!=declared:
        raise Held('original owner-provisioned quota identity required')
    fd=os.open(pool.root/'.pool.lock',os.O_CREAT|os.O_RDWR|os.O_NOFOLLOW,0o600)
    try:
        fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
        workspace=private_directory(storage.workspace(job));st=workspace.stat()
        if [st.st_dev,st.st_ino]!=lease['filesystem_identity']:
            raise Held('quota workspace kernel identity changed')
        target=pool.pool/slot;staging=pool.pool/('.returning-'+id)
        if target.exists() or target.is_symlink() or staging.exists() or staging.is_symlink():
            raise Held('slot return destination already exists')
        prepared=storage._prepared(id);control=private_json(workspace/'control/job.json')
        if not prepared or prepared['execution']!=job['execution'] or digest(control)!=prepared['control_hash']:
            raise Held('protected context changed')
        archive=registry.root/'retired';archive.mkdir(mode=0o700,exist_ok=True);private_directory(archive)
        archive=archive/id;archive.mkdir(mode=0o700) # Incomplete retirement stays held.
        hashes={};total=0
        for name in ('supervisor.json','started.json','payload.log'):
            source=workspace/'receipts'/name
            if not source.exists():continue
            st=source.lstat()
            if not stat.S_ISREG(st.st_mode) or st.st_uid!=os.getuid() or st.st_size>64*1024*1024:
                raise Held('protected regular receipt required')
            data=source.read_bytes();total+=len(data)
            if total>64*1024*1024+65536:raise Held('receipt archive ceiling')
            path=archive/name
            with path.open('xb') as stream:
                os.chmod(path,0o600);stream.write(data);stream.flush();os.fsync(stream.fileno())
            hashes[name]=hashlib.sha256(data).hexdigest()
        receipt={'execution':job['execution'],'slot':slot,'filesystem_identity':lease['filesystem_identity'],
                 'stopped_proof_hash':digest(job['stopped_proof']),'output_registration_hash':artifact['registration_hash'],
                 'control_hash':digest(control),'protected_receipt_hashes':hashes,'recorded_at':registry.clock()}
        write_private(archive/'manifest.json',receipt)
        directory=os.open(archive,os.O_DIRECTORY)
        try:os.fsync(directory)
        finally:os.close(directory)
        directory=os.open(archive.parent,os.O_DIRECTORY)
        try:os.fsync(directory)
        finally:os.close(directory)
        count=0
        def remove(path):
            nonlocal count
            count+=1
            if count>30000:raise Held('workspace cleanup entry ceiling')
            st=path.lstat()
            if stat.S_ISDIR(st.st_mode):
                if st.st_dev!=lease['filesystem_identity'][0]:raise Held('foreign filesystem entry')
                os.chown(path,os.getuid(),os.getgid(),follow_symlinks=False);path.chmod(0o700)
                for child in list(path.iterdir()):remove(child)
                path.rmdir()
            else:path.unlink() # Never follow payload links.
        for child in list(workspace.iterdir()):remove(child)
        workspace.chmod(0o700);workspace.rename(staging)
        with registry.transaction() as c:
            c.execute('INSERT INTO events(kind,identity,body) VALUES(?,?,?)',('workspace_returned',id,canonical(receipt)))
        staging.rename(target)
        directory=os.open(pool.pool,os.O_DIRECTORY)
        try:os.fsync(directory)
        finally:os.close(directory)
        return receipt
    finally:os.close(fd)
