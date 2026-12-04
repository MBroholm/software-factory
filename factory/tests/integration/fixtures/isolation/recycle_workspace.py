"""Trusted cleanup of one stopped synthetic fixture; no production API route.

Retain immutable output plus protected receipts before emptying its subvolume.
Only the original owner-provisioned slot is returned, with unchanged inode/quota.
CHOWN is needed solely for removing the stopped payload's owned directories.
"""
import fcntl
import json
import os
from pathlib import Path
import shutil
import stat
import time
from factory.executor.runtime import load_config
from factory.executor.registry import Registry,Held
from factory.executor.storage import QuotaPool,private_directory,private_json,write_private
from factory.executor.identity import canonical,digest


def main(job_id=None):
    config=load_config('/run/factory/executor.json')
    registry=Registry('/state',config['deployment_id'],config['daemon_id'],config['daemon_session'])
    jobs=registry.all()
    if job_id is None:
        if len(jobs)!=1:raise Held('exactly one synthetic fixture job required')
        job=jobs[0]
    else:
        from factory.executor.readiness import native_collection
        from factory.executor.preflight import package_identity
        collection=native_collection(registry)
        if collection['package_hash']!=package_identity(config) or collection['state'] not in ('collecting','confirmed') or registry.unresolved():raise Held('current known native campaign required')
        job=registry.get(job_id)
        with registry.transaction() as connection:
            issued=[json.loads(r[0]) for r in connection.execute("SELECT body FROM events WHERE kind='native_readiness_issued' AND identity=?",(job_id,))]
        if not any(r.get('collection_id')==collection['id'] for r in issued):
            # A failed positive-control assertion does not make an otherwise
            # proven-stopped fixed native payload unsafe to retire. Validate its
            # exact inert input instead; never clear a hold or claim readiness.
            from factory.executor.task_files import validate_bundle
            from factory.executor.native_templates import README
            artifact=registry.artifact(job['registration']['configuration']['input_artifact_id'],job['execution'])
            metadata=artifact['metadata'];receipt={k:metadata[k] for k in ('manifest','bundle_sha256','byte_count','file_count')}
            entries=validate_bundle(registry.content(metadata['artifact_id'],job['execution']),receipt)
            files={name:entry[2] for name,entry in entries.items() if entry[1]=='file'}
            context=files.pop('context.json',None)
            from factory.executor import __file__ as executor_file
            source_root=Path(executor_file).parent
            if job['execution']['stage']=='verification':expected={'task/test_boundary.py':(source_root/'native_verifier_probe.py').read_bytes()}
            elif 'task/native_agent_probe.py' in files:expected={'task/native_agent_probe.py':(source_root/'native_agent_probe.py').read_bytes()}
            else:expected={'task/README.txt':README}
            if files!=expected or context is None or digest(json.loads(context))!=job['registration']['configuration']['context_ref']:
                raise Held('exact reviewed native probe input required')
        if any(j['launch_claimed'] and j['state']!='stopped' for j in jobs):raise Held('native campaign must be drained before slot reuse')
    ref=job['execution'];id=ref['job_id']
    if (job['state']!='stopped' or job.get('output_hold') or not job.get('result',{}).get('output_artifact_id') or
        not job.get('stopped_proof',{}).get('descendants_terminated')):raise Held('immutable stopped snapshot required')
    # Validate the retained artifact bytes before deleting any working files.
    artifact=registry.artifact(job['result']['output_artifact_id'],ref)
    registry.content(artifact['metadata']['artifact_id'],ref)
    pool=QuotaPool(registry,config['storage_root']);workspace=pool.root/ref['deployment_id']/job['registration']['configuration']['workspace_id']
    with registry.job_lock(id):
        fd=os.open(pool.root/'.pool.lock',os.O_CREAT|os.O_RDWR|os.O_NOFOLLOW,0o600)
        try:
            fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
            with registry.transaction() as connection:
                previous=connection.execute("SELECT body FROM events WHERE kind='fixture_quota_return_authorized' AND identity=?",(id,)).fetchone()
                lease=connection.execute("SELECT body FROM events WHERE kind='quota_lease' AND identity=? ORDER BY seq DESC LIMIT 1",(id,)).fetchone()
            if previous:
                receipt=json.loads(previous[0]);slot=private_directory(pool.pool/receipt['slot'])
                if list(slot.iterdir()) or [slot.stat().st_dev,slot.stat().st_ino]!=receipt['filesystem_identity']:
                    raise Held('returned slot has since changed or been reused')
                print(json.dumps({'returned':True,'replayed':True,'job_id':id,'slot':receipt['slot']}));return
            if not lease:raise Held('original quota lease required')
            lease=json.loads(lease[0]);name=lease['slot'];declared=pool.slots.get(name)
            if lease['state']!='verified' or lease['execution']!=ref or lease['owner_quota_receipt']!=declared:raise Held('original verified owner slot required')
            private_directory(workspace);identity=workspace.stat()
            if [identity.st_dev,identity.st_ino]!=lease['filesystem_identity']:raise Held('workspace kernel identity changed')
            target=pool.pool/name;staging=pool.pool/('.returning-'+id)
            if target.exists() or target.is_symlink() or staging.exists() or staging.is_symlink():raise Held('slot return destination already exists')
            audit=registry.root/'retired';audit.mkdir(mode=0o700,exist_ok=True);private_directory(audit)
            audit=audit/id;audit.mkdir(mode=0o700) # Incomplete audit is held, never overwritten.
            control=private_json(workspace/'control/job.json')
            with registry.transaction() as connection:
                prepared=json.loads(connection.execute("SELECT body FROM events WHERE kind='stage_prepared' AND identity=?",(id,)).fetchone()[0])
            if digest(control)!=prepared['control_hash']:raise Held('protected context changed')
            hashes={};total=0
            import hashlib
            for name_in_receipts in ('supervisor.json','started.json','payload.log'):
                source=workspace/'receipts'/name_in_receipts
                if not source.exists():continue
                st=source.lstat()
                if not stat.S_ISREG(st.st_mode) or st.st_uid!=os.getuid() or st.st_size>64*1024*1024:raise Held('protected receipt file required')
                data=source.read_bytes();total+=len(data)
                if total>64*1024*1024+65536:raise Held('protected audit ceiling')
                path=audit/name_in_receipts;path.write_bytes(data);path.chmod(0o600)
                with path.open('rb') as stream:os.fsync(stream.fileno())
                hashes[name_in_receipts]=hashlib.sha256(data).hexdigest()
            receipt={'execution':ref,'slot':name,'filesystem_identity':lease['filesystem_identity'],
                'stopped_proof_hash':digest(job['stopped_proof']),'output_registration_hash':artifact['registration_hash'],
                'control_hash':digest(control),'protected_receipt_hashes':hashes,'recorded_at':time.time()}
            write_private(audit/'manifest.json',receipt)
            directory=os.open(audit,os.O_DIRECTORY)
            try:os.fsync(directory)
            finally:os.close(directory)
            count=0
            def remove(path):
                nonlocal count
                count+=1
                if count>30000:raise Held('fixture cleanup entry ceiling')
                st=path.lstat()
                if stat.S_ISDIR(st.st_mode):
                    os.chown(path,0,0,follow_symlinks=False);path.chmod(0o700)
                    for child in list(path.iterdir()):remove(child)
                    path.rmdir()
                else:path.unlink() # Never follow a payload symlink.
            for child in list(workspace.iterdir()):remove(child)
            workspace.chmod(0o700);workspace.rename(staging)
            # Authorize reuse durably before making the empty slot visible to
            # allocators. A crash before publication leaves .returning-* held.
            with registry.transaction() as connection:
                connection.execute('INSERT INTO events(kind,identity,body) VALUES(?,?,?)',
                    ('fixture_quota_return_authorized',id,canonical(receipt)))
            staging.rename(target)
            directory=os.open(pool.pool,os.O_DIRECTORY)
            try:os.fsync(directory)
            finally:os.close(directory)
            print(json.dumps({'returned':True,'job_id':id,'slot':name}))
        finally:os.close(fd)


if __name__=='__main__':main()
