"""Owner-run explicit resume of the reviewed operational deployment.

Default verifies/prepares a plan only. --apply requires an owner review record;
activation and initial task approval remain separate manual owner actions.
"""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import time

REPO=Path(__file__).resolve().parents[2]


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--apply',action='store_true');p.add_argument('--owner-record');a=p.parse_args()
    if a.apply and (not a.owner_record or not 1<=len(a.owner_record.strip())<=512):p.error('--apply requires --owner-record describing the reviewed deployment')
    parent=REPO/'factory/local/operational';v=json.loads((parent/'current.json').read_bytes());root=Path(v['root'])
    if not v.get('native_qualified') or not v.get('operational_imported'):raise ValueError('Verified owner import and native qualification required')
    subprocess.run(['python3',str(REPO/'factory/scripts/compose-operational.py'),'status'],cwd=REPO,check=True,stdout=subprocess.DEVNULL)
    D=['docker','--context','factory-isolated'];C=[*D,'compose','--env-file',v['compose_env'],'-p',v['project']]
    for name in ('compose.yaml','compose.advanced.yaml','compose.operational.yaml'):C+=['-f',str(REPO/'factory'/name)]
    def run(argv,timeout=30):return subprocess.run(argv,cwd=REPO,check=True,capture_output=True,text=True,timeout=timeout)
    cli=[*C,'exec','-T','runner','python','-m','factory_runner','--advanced']
    current=json.loads(run([*cli,'inspect','--config','/run/factory/runner.toml']).stdout)
    if not current['paused'] or current['slot']['attempt_id'] or current['slot']['hold_reason']:raise ValueError('Paused empty unheld runner required')
    table=v['control_table_id'];assert table.isalnum()
    code="const {DatabaseSync}=require('node:sqlite');const db=new DatabaseSync('/home/node/.n8n/database.sqlite',{readOnly:true});console.log(JSON.stringify({workflows:db.prepare('SELECT id,name,active,activeVersionId,nodes,connections,settings FROM workflow_entity').all(),rows:db.prepare('SELECT key,busy,execution_id,started_at FROM data_table_user_"+table+"').all(),writers:db.prepare(\"SELECT id FROM execution_entity WHERE status IN ('new','running','waiting')\").all()}));db.close();"
    meta=json.loads(run([*C,'exec','-T','n8n','node','-e',code]).stdout)
    if meta['writers'] or (len(meta['rows'])!=1 or meta['rows'][0]['key']!='global' or meta['rows'][0]['busy']!=0 or not all(isinstance(meta['rows'][0][k],str) for k in ('execution_id','started_at'))) or len(meta['workflows'])!=4:raise ValueError('Four inactive workflows, no writers and one free guard required')
    for kind in ('refine','reserve','collect','track'):
        expected=json.loads((REPO/'factory/local/mapped/advanced/operational'/(kind+'.json')).read_bytes())
        matches=[w for w in meta['workflows'] if w['name']==expected['name'] and w['id']==v['workflow_ids'][kind]]
        if len(matches)!=1 or matches[0]['active'] or matches[0]['activeVersionId']:raise ValueError('Matching inactive unpublished workflows required')
        for field in ('nodes','connections','settings'):
            actual=json.loads(matches[0][field])
            if field=='settings' and actual.get('binaryMode')=='separate' and 'binaryMode' not in expected[field]:actual={k:v for k,v in actual.items() if k!='binaryMode'}
            if actual!=expected[field]:raise ValueError('Imported reviewed artifact changed: '+kind+'/'+field)
    check="""import json
from factory_runner.config import AdvancedConfig,secret
from factory_runner.executor_client import ExecutorClient
from factory_runner.github_broker import GitHubTransport
c=AdvancedConfig.load('/run/factory/runner.toml');client=ExecutorClient(c.executor_url,secret(c.credentials['executor_bearer']))
r=client.recovery();assert r['inventory_verified'] and r['quiescent'] and r['deployment_id']==c.deployment_id
status,commit=GitHubTransport(c.repository,c.credentials['github_orchestrator']).request('GET','git/ref/heads/main')
assert status==200
print(json.dumps({'quiescent':True,'main_sha':commit['object']['sha']}))
"""
    checked=json.loads(run([*C,'exec','-T','runner','python','-c',check]).stdout)
    if checked['main_sha']!=v['reviewed_revision']:raise ValueError('Repository main changed; regenerate/review the product verifier baseline and policy before resume')
    manifest={'repository':v['repository'],'deployment_id':v['deployment_id'],'policy_hash':v['policy_hash'],
        'files':{str(path.relative_to(root)):hashlib.sha256(path.read_bytes()).hexdigest() for path in (root/'runner-private/runner.toml',root/'executor-private/executor.json',root/'runner-private/policy.json')},
        'workflow_manifest':json.loads((REPO/'factory/local/mapped/advanced/operational/manifest.json').read_bytes())}
    if not a.apply:print(json.dumps({'resume_plan_verified':True,'runner_paused':True,'workflows_active':False,'reviewed_revision':v['reviewed_revision']}));return
    proof={'source_manifest_sha256':hashlib.sha256(json.dumps(manifest,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()).hexdigest(),
        'workers_stopped':True,'launch_path_disabled':True,'owner_reference':a.owner_record.strip()}
    path=root/'runner-private/deployment-proof.json';path.write_text(json.dumps(proof));path.chmod(0o600)
    path=root/'executor-private/executor.json';config=json.loads(path.read_bytes());config['admission_enabled']=True;path.write_text(json.dumps(config,sort_keys=True));path.chmod(0o600)
    try:
        run([*C,'restart','--timeout','30','executor'],60)
        run([*C,'up','-d','--no-deps','--wait','--wait-timeout','90','executor'],120)
        result=run([*cli,'resume','--config','/run/factory/runner.toml','--deployment-proof','/run/factory/deployment-proof.json','--owner-record',a.owner_record],45)
        log=parent/'owner-resume.log';log.write_text(result.stdout+result.stderr);log.chmod(0o600)
        if json.loads(result.stdout)['paused'] is not False:raise ValueError('Owner resume was not confirmed')
    except Exception as error:
        config['admission_enabled']=False;path.write_text(json.dumps(config,sort_keys=True));path.chmod(0o600)
        run([*cli,'pause','--config','/run/factory/runner.toml'])
        run([*C,'restart','--timeout','30','executor'],60)
        if isinstance(error,subprocess.CalledProcessError):
            log=parent/'owner-resume-failure.log';log.write_text((error.stdout or '')+(error.stderr or ''));log.chmod(0o600)
        raise
    v.update(status='owner-resumed-workflows-still-inactive',owner_resumed_at=time.time());path=parent/'current.json';path.write_text(json.dumps(v,indent=2));path.chmod(0o600)
    print(json.dumps({'owner_resumed':True,'workflow_activation_performed':False,'task_approval_granted':False}))


if __name__=='__main__':main()
