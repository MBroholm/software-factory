"""Acknowledge stopped isolated-test outputs and safely return their quota slots.

Preserves immutable artifacts, complete job histories and protected receipts.
Requires paused admission and no live or uncertain jobs. Never removes containers.
"""
import json,subprocess,sqlite3
from pathlib import Path
import os
REPO=Path(__file__).resolve().parents[2];os.chdir(REPO)
operational=globals().get('FACTORY_DEPLOYMENT_MODE')=='operational'
import sys
sys.path.insert(0,str(REPO))
from factory.setup.deployment import metadata_path
pointer=str(metadata_path()) if operational else 'factory/local/factory-test/mvp-current.json'
helper='compose-operational.py' if operational else 'compose-test.py'
v=json.loads(Path(pointer).read_text());root=Path(v['root']);subprocess.run(['python3','factory/scripts/'+helper,'status'],check=True,stdout=subprocess.DEVNULL)
with sqlite3.connect((root/'executor-state/registry.sqlite3').as_uri()+'?mode=ro',uri=True) as db:
 jobs=[json.loads(r[0]) for r in db.execute('SELECT body FROM jobs')]
assert all(j['state'] in ('stopped','not_started') and not j.get('output_hold') for j in jobs),'Reconcile live/unknown/held jobs before reuse'
items=[]
for j in jobs:
 workspace=Path(v['storage_root'])/v['deployment_id']/j['registration']['configuration']['workspace_id']
 if workspace.exists() and j['state']=='stopped' and (j.get('result') or {}).get('output_artifact_id'):
  items.append({'execution':j['execution'],'output_artifact_id':j['result']['output_artifact_id'],'bundle_sha256':j['result']['output_receipt']['bundle_sha256']})
plan={'items':items};
p=root/'runner-private/workspace-reuse-plan.json';p.write_text(json.dumps({'items':[{k:x[k] for k in ('execution','output_artifact_id','bundle_sha256')} for x in plan['items']]}));p.chmod(0o600)
C=['docker','--context','factory-isolated','compose','--env-file',v['compose_env'],'-p',v['project']]
if operational:C+=['-f',str(REPO/'compose.yml')]
else:
    for f in ('../compose.yml','../compose.test.yml'):C+=['-f',str(Path('factory',f).resolve())]
state=json.loads(subprocess.check_output([*C,'exec','-T','runner','python','-m','factory_runner','inspect','--config','/run/factory/runner.toml'],timeout=20));assert state['paused'] and state['slot']['attempt_id'] is None and not state['slot']['hold_reason']
code="""import json,time
from factory_runner.config import Config,secret
from factory_runner.executor_client import ExecutorClient
c=Config.load('/run/factory/runner.toml');client=ExecutorClient(c.executor_url,secret(c.credentials['executor_bearer']))
plan=json.load(open('/run/factory/workspace-reuse-plan.json'))
for item in plan['items']:
 ref=item['execution'];job=client.status(ref,deadline=time.time()+30)
 assert job['state']=='stopped' and job['result']['output_artifact_id']==item['output_artifact_id']
 receipt=job['result']['output_receipt'];assert receipt['bundle_sha256']==item['bundle_sha256']
 client.download_output(ref,item['output_artifact_id'],receipt,deadline=time.time()+30)
 assert ref['job_id'] not in client.retention_pending,'Workspace acknowledgement unresolved'
 print(json.dumps({'workspace_returned':True,'job_id':ref['job_id'],'immutable_output_verified':True}),flush=True)
"""
r=subprocess.run([*C,'exec','-T','runner','python','-c',code],capture_output=True,timeout=160);p=root/'workspace-reuse-result.log';p.write_bytes(r.stdout+r.stderr);p.chmod(0o600);print(r.stdout.decode());print(r.stderr.decode()[-1500:]);raise SystemExit(r.returncode)
