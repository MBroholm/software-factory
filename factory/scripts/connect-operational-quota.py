"""Connect an existing owner-provisioned quota pool; never creates host filesystems.

Ordinary task admission remains disabled. Source staging and all histories remain
retained. A separate native qualification must prove actual kernel enforcement.
"""
import argparse
import json
import os
from pathlib import Path
import re
import subprocess
import sqlite3

REPO=Path(__file__).resolve().parents[2]


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--apply',action='store_true');p.add_argument('--executor-image');a=p.parse_args()
    v=json.loads((REPO/'factory/local/operational/current.json').read_bytes());root=Path(v['root'])
    if v['repository']!='MBroholm/software-factory' or v['project']!='software-factory-operational':raise ValueError('Prepared operational deployment required')
    pool=Path('/var/lib/factory-isolated-quota-'+v['deployment_id'])/'workspaces'
    for path in (pool,pool/'.pool',pool/'.deployment.json',pool/'.provisioning.json'):
        st=path.lstat()
        if st.st_uid!=os.getuid() or st.st_mode&0o077 or any(p.is_symlink() for p in (path,*path.parents)):
            raise ValueError('Existing private owner-provisioned pool required')
    marker=json.loads((pool/'.deployment.json').read_bytes());provision=json.loads((pool/'.provisioning.json').read_bytes())
    if marker['deployment_id']!=v['deployment_id'] or provision['plan']['deployment_id']!=v['deployment_id'] or provision['plan']['uid']!=os.getuid():
        raise ValueError('Quota deployment/owner identity mismatch')
    for name,receipt in marker['slots'].items():
        if not re.fullmatch('slot-[0-9]{4}',name):raise ValueError('Typed quota slot required')
        path=pool/'.pool'/name;st=path.lstat()
        if path.is_symlink() or not path.is_dir() or [st.st_dev,st.st_ino]!=[receipt['device'],receipt['inode']] or any(path.iterdir()) or receipt['limit_bytes']!=64*1024**2:
            raise ValueError('Original empty quota slots with matching kernel identities required')
    plan={'deployment_id':v['deployment_id'],'storage_root':str(pool),'slots':len(marker['slots']),'task_admission_enabled':False,'native_qualification_required':True}
    if not a.apply:print(json.dumps({'apply':False,'plan':plan}));return
    subprocess.run(['python3',str(REPO/'factory/scripts/compose-operational.py'),'status'],cwd=REPO,check=True,stdout=subprocess.DEVNULL)
    D=['docker','--context','factory-isolated'];C=[*D,'compose','--env-file',v['compose_env'],'-p',v['project']]
    for name in ('compose.yaml','compose.advanced.yaml','compose.operational.yaml'):C+=['-f',str(REPO/'factory'/name)]
    def run(argv,timeout=30):return subprocess.check_output(argv,cwd=REPO,stderr=subprocess.PIPE,timeout=timeout)
    state=json.loads(run([*C,'exec','-T','runner','python','-m','factory_runner','--advanced','inspect','--config','/run/factory/runner.toml']))
    if not state['paused'] or state['slot']['attempt_id'] or state['slot']['hold_reason']:raise ValueError('Paused empty unheld runner required')
    table=v['control_table_id'];assert table.isalnum()
    code="const {DatabaseSync}=require('node:sqlite');const db=new DatabaseSync('/home/node/.n8n/database.sqlite',{readOnly:true});console.log(JSON.stringify({active:db.prepare('SELECT id FROM workflow_entity WHERE active=1 OR activeVersionId IS NOT NULL').all(),writers:db.prepare(\"SELECT id FROM execution_entity WHERE status IN ('new','running','waiting')\").all(),rows:db.prepare('SELECT key,busy,execution_id,started_at FROM data_table_user_"+table+"').all()}));db.close();"
    meta=json.loads(run([*C,'exec','-T','n8n','node','-e',code]))
    if meta['active'] or meta['writers'] or (len(meta['rows'])!=1 or meta['rows'][0]['key']!='global' or meta['rows'][0]['busy']!=0 or not all(isinstance(meta['rows'][0][k],str) for k in ('execution_id','started_at'))):raise ValueError('Inactive workflows and free singleton guard required')
    with sqlite3.connect((root/'executor-state/registry.sqlite3').as_uri()+'?mode=ro',uri=True) as db:
        if db.execute('SELECT COUNT(*) FROM jobs').fetchone()[0]:raise ValueError('Fresh unstarted executor required for pool binding')
    image=a.executor_image
    if image:
        if not re.fullmatch(r'factory-executor@sha256:[a-f0-9]{64}',image):raise ValueError('Reviewed local immutable executor image required')
        run([*D,'image','inspect',image])
    run([*C,'stop','--timeout','25','runner','executor'],60)
    path=root/'executor-private/executor.json';config=json.loads(path.read_bytes());config.update(storage_root=str(pool),admission_enabled=False);path.write_text(json.dumps(config,sort_keys=True));path.chmod(0o600)
    path=Path(v['compose_env']);text=path.read_text();text=re.sub(r'^FACTORY_TASK_ROOT=.*$','FACTORY_TASK_ROOT='+str(pool),text,flags=re.M)
    if image:text=re.sub(r'^FACTORY_EXECUTOR_IMAGE=.*$','FACTORY_EXECUTOR_IMAGE='+image,text,flags=re.M)
    path.write_text(text);path.chmod(0o600)
    run([*C,'up','-d','--no-deps','--wait','--wait-timeout','90','executor','runner'],120)
    v.update(storage_root=str(pool),quota_provisioned=True,status='quota-connected-awaiting-native-qualification')
    if image:v['executor_image']=image
    path=REPO/'factory/local/operational/current.json';path.write_text(json.dumps(v,indent=2));path.chmod(0o600)
    print(json.dumps({'connected':True,**plan}))


if __name__=='__main__':main()
