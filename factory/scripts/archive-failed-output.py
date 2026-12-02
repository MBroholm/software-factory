"""Owner-only retention of an oversized, failed agent snapshot; never certifies work.

This explicit 32 MiB archival exception leaves the immutable 8 MiB execution
profile/context unchanged. It applies only to a stopped nonzero-exit agent with
an empty structured result. The failed runner outcome cannot become success.
"""
import argparse
import inspect
import json
from pathlib import Path
import subprocess

REPO=Path(__file__).resolve().parents[2]


def archive(runtime, job_id, attempt_id, owner_record, apply=False):
    import hashlib
    import json
    import os
    import tempfile
    from pathlib import Path
    from factory.executor.identity import canonical,digest
    from factory.executor.registry import Held
    from factory.executor.storage import private_json
    from factory.executor.task_files import export_bundle,import_bundle

    def require(ok,message):
        if not ok:raise Held(message)

    require(isinstance(owner_record,str) and 1<=len(owner_record.strip())<=512,'Explicit owner archival review required')
    cap=32*1024*1024
    with runtime.registry.job_lock(job_id):
        job=runtime.registry.get(job_id);ref=job['execution'];proof=job.get('stopped_proof')
        require(ref['attempt_id']==attempt_id and ref['stage']=='agent' and job['state']=='stopped' and
                job.get('output_hold') is True and not job.get('result') and proof and
                proof['execution']==ref and proof['inspection']['exit_code']!=0,
                'Exact failed stopped agent with unresolved output required')
        require(runtime.engine.identity()==(proof['daemon_id'],proof['daemon_session']), 'Current exact daemon required')
        observed=runtime.engine.inspect(job['container_id'])
        require(observed['execution']==ref and observed['id']==job['container_id'] and not observed['running'] and
                observed['inspection_hash']==proof['inspection']['sha256'], 'Fresh exact stopped inspection required')
        root=runtime.storage.workspace(job);prepared=runtime.storage._prepared(job_id)
        control=private_json(root/'control/job.json')
        supervisor=runtime.storage.supervisor_receipt(job)
        require(prepared and digest(control)==prepared['control_hash'] and
                supervisor and supervisor['exit_code']==proof['inspection']['exit_code'] and
                type(supervisor.get('payload_exit_code')) is int and supervisor['payload_exit_code']!=0,
                'Unchanged protected failed-supervisor receipt required')
        log=(root/'receipts/payload.log').read_bytes()
        require(hashlib.sha256(log).hexdigest()==supervisor['output_sha256'], 'Protected payload log digest changed')
        result=root/'output/agent-result.json'
        require(result.is_file() and not result.is_symlink() and result.stat().st_size==0,
                'Only the inspected empty failed result may use this archival exception')
        with runtime.registry.transaction() as c:
            require(c.execute("SELECT 1 FROM events WHERE kind='capability_retired' AND identity=?",(job_id,)).fetchone(),
                    'Retired agent capability required')
        old_cap=control['output_bytes']
        require(type(old_cap) is int and 0<old_cap<cap,'Original smaller output cap required')
        usage=os.statvfs(runtime.registry.root)
        require(usage.f_bavail*usage.f_frsize>=512*1024*1024+3*cap,'Archival storage reserve required')
        task,task_receipt=export_bundle(root/'task',max_bytes=cap)
        require(task_receipt['byte_count']>old_cap,'Snapshot must actually exceed the original cap')
        report,report_receipt=export_bundle(root/'output',max_bytes=cap)
        with tempfile.TemporaryDirectory(dir=runtime.registry.root,prefix='.failed-archive-') as folder:
            target=Path(folder)
            import_bundle(task,task_receipt,target/'task',max_bytes=cap)
            import_bundle(report,report_receipt,target/'report',max_bytes=cap)
            data,receipt=export_bundle(target,max_bytes=cap)
        review={'execution':ref,'owner_record':owner_record.strip(),'original_output_limit':old_cap,
                'archival_limit':cap,'stopped_proof_hash':digest(proof),'control_hash':digest(control),
                'snapshot_hash':digest(receipt),'payload_log_hash':supervisor['output_sha256'],
                'failure_only':True,'verification_success':False}
        if apply:
            with runtime.registry.transaction() as c:
                c.execute('INSERT INTO events(kind,identity,body) VALUES(?,?,?)',
                          ('owner_failed_output_archive',job_id,canonical(review)))
            artifact=runtime.registry.publish_output(job_id,data,receipt)
            review['output_artifact_id']=artifact['metadata']['artifact_id']
        return {'verified':True,'applied':bool(apply),'job_id':job_id,'snapshot_bytes':receipt['byte_count'],
                'original_limit':old_cap,'archival_limit':cap,'coding_retried':False,'verification_success':False,
                **({'output_artifact_id':review['output_artifact_id']} if apply else {})}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--job',required=True);p.add_argument('--attempt',required=True)
    p.add_argument('--owner-record',required=True);p.add_argument('--apply',action='store_true');a=p.parse_args()
    v=json.loads((REPO/'factory/local/operational/current.json').read_bytes())
    subprocess.run(['python3',str(REPO/'factory/scripts/compose-operational.py'),'status'],check=True,stdout=subprocess.DEVNULL)
    c=['docker','--context','factory-isolated','compose','--env-file',v['compose_env'],'-p',v['project']]
    for name in ('compose.yaml','compose.advanced.yaml','compose.operational.yaml'):c+=['-f',str(REPO/'factory'/name)]
    js="const {DatabaseSync}=require('node:sqlite');const d=new DatabaseSync('/home/node/.n8n/database.sqlite',{readOnly:true});console.log(JSON.stringify({workflows:d.prepare('SELECT id,active,activeVersionId FROM workflow_entity').all(),writers:d.prepare(\"SELECT id FROM execution_entity WHERE status IN ('new','running','waiting')\").all()}));d.close()"
    m=json.loads(subprocess.run(c+['exec','-T','n8n','node','-e',js],check=True,capture_output=True,text=True,timeout=20).stdout)
    if a.apply and (m['writers'] or {w['id'] for w in m['workflows']}!=set(v['workflow_ids'].values()) or
                    any(w['active'] or w['activeVersionId'] for w in m['workflows'])):
        raise SystemExit('Deactivate/unpublish all workflows; no active writers permitted')
    payload=json.dumps([a.job,a.attempt,a.owner_record,a.apply])
    code=inspect.getsource(archive)+'\n'+'''
import json
from factory.executor.runtime import Runtime,load_config
r=Runtime(load_config('/run/factory/executor.json'))
try:print(json.dumps(archive(r,*json.loads('''+repr(payload)+'''))))
finally:r.close()
'''
    r=subprocess.run(c+['exec','-T','executor','python','-c',code],capture_output=True,text=True,timeout=45)
    if r.returncode:raise SystemExit((r.stderr.strip().splitlines() or ['Archival refused'])[-1][:512])
    print(r.stdout.strip())


if __name__=='__main__':main()
