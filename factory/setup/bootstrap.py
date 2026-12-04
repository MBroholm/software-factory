"""One-time volume identity and repeatable configuration for Compose builds.

No ordinary task launch, workflow import, model request, or state migration.
"""
import argparse
import fcntl
import hashlib
import json
import os
from pathlib import Path
import secrets
import sqlite3
import subprocess
import tempfile
import uuid

from factory.executor.daemon_identity import capture
from factory.executor.engine import UnixHTTP
from factory.gateway.config import Credentials
from factory_runner.config import execution_package,secret
from factory_runner.verification import Policy
from .initialization import owner_settings,env_text,_regular_private

ROOT=Path('/factory-settings')
CODE=Path('/opt/factory')


def write(path,value):
    value=value if isinstance(value,str) else json.dumps(value,sort_keys=True,indent=2)+'\n'
    if path.exists() and path.read_text()==value:return
    fd,tmp=tempfile.mkstemp(prefix='.initializing-',dir=path.parent)
    try:
        with os.fdopen(fd,'w') as stream:stream.write(value);stream.flush();os.fsync(stream.fileno())
        os.chmod(tmp,0o600);os.replace(tmp,path)
    finally:
        if Path(tmp).exists():Path(tmp).unlink()


def toml(value):
    lines=[k+' = '+json.dumps(v) for k,v in value.items() if not isinstance(v,dict)]
    for key,items in value.items():
        if isinstance(items,dict):
            lines.append('\n['+key+']');lines.extend(k+' = '+json.dumps(str(v)) for k,v in items.items())
    return '\n'.join(lines)+'\n'


def regression_policy(images,repository):
    # The retained schema's revision field is informational for this generic
    # policy. There is no task-specific protected-source baseline anymore.
    return Policy.from_mapping({'version':1,'policy_id':'repository-regression-v1','repository':repository,
        'target_kind':'operational','reviewed_revision':'0'*40,'qualifying_paths':['**'],
        'existing_test_paths':['product/tests/**','factory/tests/**','factory/runner/tests/**',
            'factory/executor/tests/**','factory/gateway/tests/**','factory/verification/**'],
        'excluded_paths':[],'agent_image':images['agent'],
        'limits':{'cpu':1.0,'memory_mb':512,'pids':128,'scratch_bytes':64*1024**2,'output_bytes':32*1024**2,'stage_timeout':600},
        'suites':[{'id':'repository-regression','argv':['/usr/local/bin/python','-I','-B','/opt/factory/regression.py','--report','/output/results.json'],
            'cwd':'.','image':images['verifier'],'adapter':'unittest-json','minimum_tests':1,
            'allowed_skipped_tests':['product.no-tests-available'],'timeout':600,'environment':{},'offline_prerequisites':[]}]})


def retained_identity(root,*,deployment,project,daemon):
    path=root/'identity.json'
    if path.exists():
        value=json.loads(_regular_private(path))
        if any(value.get(k)!=v for k,v in {'deployment_id':deployment,'project':project,'daemon_id':daemon}.items()):
            raise ValueError('Volume identity differs from quota storage/project/Engine; retained without changes')
        expected={'version','deployment_id','project','daemon_id','ownership_nonce','orchestrator_bearer','executor_bearer'}
        if set(value)!=expected or type(value['version']) is not int or value['version']!=1:
            raise ValueError('Unsupported volume identity; retained without changes')
        if str(uuid.UUID(value['ownership_nonce']))!=value['ownership_nonce']:
            raise ValueError('Invalid ownership identity')
        if any(len(value[k])!=64 or any(c not in '0123456789abcdef' for c in value[k]) for k in ('orchestrator_bearer','executor_bearer')):
            raise ValueError('Invalid retained service credentials')
        return value
    value={'version':1,'deployment_id':deployment,'project':project,'daemon_id':daemon,
        'ownership_nonce':str(uuid.uuid4()),'orchestrator_bearer':secrets.token_hex(32),'executor_bearer':secrets.token_hex(32)}
    write(path,value);return value


def image_reference(engine,tag):
    status,value=engine.request('GET','/images/'+tag+'/json',timeout=5)
    if status!=200:raise ValueError('Compose must build image first: '+tag)
    refs=[r for r in value.get('RepoDigests',[]) if r.split('@')[0].endswith('/'+tag.split(':')[0]) or r.split('@')[0]==tag.split(':')[0]]
    if len(refs)!=1:raise ValueError('One immutable built-image reference required: '+tag)
    return refs[0],value['Id']


def pause_for_update(ledger):
    if not ledger.exists():return
    from contextlib import closing
    with closing(sqlite3.connect(ledger)) as db,db:
        db.execute('BEGIN IMMEDIATE')
        slot=db.execute('SELECT attempt_id,hold_reason FROM reservation WHERE id=1').fetchone()
        if not slot or slot[0] or slot[1]:
            raise ValueError('Task still owned/held; pause and finish it before rebuilding. Settings retained.')
        db.execute('UPDATE control SET paused=1 WHERE id=1')


def initialize(root=ROOT,code=CODE):
    os.umask(0o077);root.mkdir(mode=0o700,parents=True,exist_ok=True)
    # Docker creates the named-volume root before initialization; mkdir's mode
    # only applies to new directories, so enforce privacy on that existing root.
    root.chmod(0o700)
    lock=os.open(root/'.initialize.lock',os.O_CREAT|os.O_RDWR|os.O_NOFOLLOW,0o600)
    try:
        fcntl.flock(lock,fcntl.LOCK_EX)
        project=os.environ['FACTORY_PROJECT'];repository='MBroholm/software-factory'
        socket='/run/factory-engine.sock';engine=UnixHTTP(socket)
        status,info=engine.request('GET','/info',timeout=5)
        if status!=200 or 'name=rootless' not in info.get('SecurityOptions',[]) or str(info.get('CgroupVersion'))!='2':
            raise ValueError('Dedicated rootless cgroup-v2 Engine required')
        volume=os.environ['FACTORY_SETTINGS_VOLUME']
        status,storage=engine.request('GET','/volumes/'+volume,timeout=5)
        if status!=200 or storage.get('Labels',{}).get('com.docker.compose.project')!=project:
            raise ValueError('Exact Compose settings volume required')
        hostroot=storage['Mountpoint'];pool=os.environ['FACTORY_TASK_ROOT']
        marker=json.loads((Path(pool)/'.deployment.json').read_bytes())
        deployment=marker['deployment_id']
        if str(uuid.UUID(deployment))!=deployment or not marker.get('slots'):raise ValueError('Provision quota storage first')
        identity=retained_identity(root,deployment=deployment,project=project,daemon=info['ID'])
        images={};image_ids={}
        for role in ('runner','executor','gateway','agent','verifier'):
            images[role],image_ids[role]=image_reference(engine,project+'-'+role+':local')
        policy=regression_policy(images,repository)
        model={'model':'gpt-6.1-sol','reasoning_effort':'low','auth_mode':'chatgpt'}
        workflows={k:hashlib.sha256((code/'workflows'/(k+'.json')).read_bytes()).hexdigest() for k in ('refine','reserve','collect','track')}
        session=capture(socket,info['ID'],proc_root='/host/proc')
        package={'images':images,'policy_hash':policy.policy_hash,'workflows':workflows,'daemon_session':session['daemon_session']}
        metadata=root/'current.json';previous=json.loads(metadata.read_bytes()) if metadata.exists() else {}
        changed=previous.get('package')!=package
        # All input validation precedes any replacement of existing config.
        roles={'github_orchestrator':secret(Path('/inputs/github-orchestrator')),'github_git':secret(Path('/inputs/github-git'))}
        if len(set(roles.values()))!=2:raise ValueError('Separate GitHub roles required')
        Credentials.load('/inputs/chatgpt-auth.json')
        package['inputs_sha256']=hashlib.sha256(json.dumps(roles,sort_keys=True).encode()+Path('/inputs/chatgpt-auth.json').read_bytes()).hexdigest()
        changed=previous.get('package')!=package
        if not changed:
            previous.update(compose_env=os.environ['FACTORY_OWNER_ENV'],mapping_env=os.environ['FACTORY_OWNER_ENV'],checkout_root=os.environ['FACTORY_CHECKOUT_ROOT'])
            write(metadata,previous)
            print(json.dumps({'configured':True,'settings_preserved':True,'deployment_id':deployment,'package_changed':False}));return
        pause_for_update(root/'runner-state/ledger.sqlite3')
        for name in ('runner-private','executor-private','gateway-private','runner-state','executor-state','ownership','capabilities','gateway-audit','mapping'):
            (root/name).mkdir(mode=0o700,exist_ok=True)
        for name in ('tokens','revoked'):(root/'capabilities'/name).mkdir(mode=0o700,exist_ok=True)
        (root/'executor-state/native-receipts').mkdir(mode=0o700,exist_ok=True)
        paths={k:'/var/lib/factory-runner/'+k for k in ('work','checkout','candidates','verification','bundles')}
        for name in paths:(root/'runner-state'/name).mkdir(mode=0o700,exist_ok=True)
        candidates=root/'runner-state/candidates'
        if not (candidates/'HEAD').exists():
            subprocess.run(['git','-c','core.hooksPath=/dev/null','init','--bare',str(candidates)],check=True,capture_output=True,timeout=10)
        paths.update(ledger='/var/lib/factory-runner/ledger.sqlite3',policy='/run/factory/policy.json')
        roles.update(orchestrator_bearer=identity['orchestrator_bearer'],executor_bearer=identity['executor_bearer'])
        for name,value in roles.items():write(root/'runner-private'/name,value+'\n')
        runner={'version':1,'deployment_id':deployment,'repository':repository,'owner_id':202449424,'target_kind':'operational',
            'target_identity':repository,'runner_image':images['runner'],'policy_hash':policy.policy_hash,'workflow_hashes':workflows,
            'paths':paths,'credentials':{k:'/run/factory/'+k for k in roles},'executor_url':'http://executor:8788','coding_model':model,
            'ownership_file':'/var/lib/factory-ownership/'+deployment+'.json'}
        write(root/'runner-private/policy.json',policy.data);write(root/'runner-private/runner.toml',toml(runner))
        write(root/'ownership'/(deployment+'.json'),{'version':1,'deployment_id':deployment,'nonce':identity['ownership_nonce']})
        write(root/'gateway-private/auth.json',Path('/inputs/chatgpt-auth.json').read_text())
        write(root/'gateway-private/gateway.toml',toml({'deployment_id':deployment,'registry_path':'/var/lib/factory-capabilities',
            'auth_path':'/run/factory/auth.json','audit_root':'/var/lib/factory-gateway-audit'}))
        write(root/'executor-private/bearer.json',{'bearer':identity['executor_bearer']});write(root/'executor-private/session.json',session)
        executor={'version':1,'deployment_id':deployment,'daemon_id':info['ID'],'daemon_session':session['daemon_session'],
            'session_file':'/run/factory/session.json','engine_socket':socket,'state_root':'/var/lib/factory-executor',
            'storage_root':pool,'capability_root':'/var/lib/factory-capabilities','bearer_file':'/run/factory/bearer.json',
            'gateway_container_id':'compose:'+project,'gateway_project':project,'gateway_image':image_ids['gateway'],'gateway_audit_root':'/var/lib/factory-gateway-audit',
            'gateway_port':8080,'admission_enabled':False,'preflight_file':'/var/lib/factory-executor/readiness.json',
            'preflight_receipt_root':'/var/lib/factory-executor/native-receipts',**execution_package(policy,model)}
        write(root/'executor-private/executor.json',executor)
        write(root/'mapping/runtime.env',env_text({'FACTORY_POLICY_HASH':policy.policy_hash,'FACTORY_RUNNER_URL':'http://runner:8787'}))
        envpath=os.environ['FACTORY_OWNER_ENV'];hostrepo=os.environ['FACTORY_CHECKOUT_ROOT']
        record={**previous,'deployment_id':deployment,'project':project,'root':hostroot,'compose_env':envpath,'mapping_env':envpath,
            'checkout_root':hostrepo,'storage_root':pool,'repository':repository,'owner_id':202449424,'policy_hash':policy.policy_hash,
            'reviewed_revision':'0'*40,'quota_provisioned':True,'native_qualified':False,
            'operational_imported':previous.get('operational_imported',False),'status':'configured-awaiting-native-qualification',
            'package':package,'n8n_volume':project+'-n8n'}
        write(metadata,record)
        print(json.dumps({'configured':True,'deployment_id':deployment,'package_changed':True,'settings_preserved':bool(previous),
            'task_admission_enabled':False,'next':'Open n8n, save credentials/table IDs in .env, map/import workflows; qualify and resume before tasks.'}))
    finally:os.close(lock)


def map_workflows():
    from .initialization import compose_environment
    settings=owner_settings('/inputs/owner.env')
    values={**settings,**compose_environment('/run/mapping/runtime.env')}
    with tempfile.TemporaryDirectory() as temporary:
        path=Path(temporary)/'mapping.env';write(path,env_text(values))
        subprocess.run(['node','/workspace/factory/scripts/map-workflows.cjs','--env',str(path),*__import__('sys').argv[2:]],cwd='/workspace',check=True)


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('action',nargs='?',default='initialize',choices=('initialize','map'))
    args,remaining=parser.parse_known_args()
    if args.action=='map':map_workflows()
    elif remaining:parser.error('Unexpected arguments')
    else:initialize()


if __name__=='__main__':main()
