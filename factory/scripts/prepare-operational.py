"""Prepare and start a fresh paused real-repository Compose deployment.

Uses existing private role files and local immutable images. No workflow import,
approval, code task, provider request or operational activation is performed.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import secrets
import socket
import subprocess
import sys
import uuid

REPO=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(REPO),str(REPO/'factory/runner')]
from factory_runner.config import advanced_execution_package,secret
from factory_runner.verification import Policy
from factory.executor.daemon_identity import capture
from factory.gateway.config import Credentials


def write(path,value):
    path.write_text(value if isinstance(value,str) else json.dumps(value,sort_keys=True,indent=2))
    path.chmod(0o600)


def toml(value):
    lines=[key+' = '+json.dumps(item) for key,item in value.items() if not isinstance(item,dict)]
    for key,item in value.items():
        if isinstance(item,dict):
            lines.append('\n['+key+']')
            lines.extend(k+' = '+json.dumps(str(v)) for k,v in item.items())
    return '\n'.join(lines)+'\n'


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--apply',action='store_true');args=parser.parse_args()
    if not args.apply:parser.error('Use --apply only for the owner-authorized fresh paused setup')
    os.chdir(REPO);os.umask(0o077)
    parent=REPO/'factory/local/operational';root=parent/'deployment';pointer=parent/'current.json'
    if root.exists() or pointer.exists():raise ValueError('Existing operational setup retained; use compose-operational.py instead')
    D=['docker','--context','factory-isolated']
    def call(args,timeout=30):return subprocess.check_output([*D,*args],stderr=subprocess.PIPE,timeout=timeout)
    endpoint=f'/run/user/{os.getuid()}/docker.sock'
    context=json.loads(call(['context','inspect','factory-isolated']))[0];info=json.loads(call(['info','--format','{{json .}}']))
    if context['Endpoints']['docker']['Host']!='unix://'+endpoint or 'name=rootless' not in info['SecurityOptions'] or str(info['CgroupVersion'])!='2':
        raise ValueError('Dedicated owner rootless cgroup-v2 Engine required')
    with socket.socket() as available:available.bind(('127.0.0.1',5678))
    project='software-factory-operational';deployment=str(uuid.uuid4());volume=project+'-'+deployment[:8]+'-n8n'
    if call(['ps','-aq','--filter','label=com.docker.compose.project='+project]).strip():raise ValueError('Existing project retained; inspect before preparation')
    versions=json.loads((REPO/'factory/containers/versions.json').read_bytes())
    images={r:versions['built_images'][r]['reference'] for r in ('runner','executor','gateway','agent')}
    for role in ('runner','executor','gateway'):
        images[role]=versions.get('operational_images',{}).get(role,versions['built_images'][role])['reference']
    verifier=json.loads((parent/'product-verifier.json').read_bytes());images['verifier']=verifier['reference']
    if not verifier['positive_passed'] or not verifier['outside_product_change_rejected']:raise ValueError('Product verifier validation required')
    images['n8n']=versions['base_images']['n8n_native_expression_test']
    for image in images.values():call(['image','inspect',image])
    roles={r:secret(parent/'github-roles'/name) for r,name in [('github_orchestrator','orchestrator.token'),('github_git','git.token')]}
    if len(set(roles.values()))!=2:raise ValueError('Separate GitHub roles required')
    auth=Path.home()/'.codex/auth.json';Credentials.load(auth)
    root.mkdir(mode=0o700)
    for name in ('runner-private','executor-private','gateway-private','runner-state','executor-state','tasks','capabilities','gateway-audit','ownership'):(root/name).mkdir(mode=0o700)
    for name in ('tokens','revoked'):(root/'capabilities'/name).mkdir(mode=0o700)
    paths={k:'/var/lib/factory-runner/'+k for k in ('work','checkout','candidates','verification','bundles')}
    for name in paths:(root/'runner-state'/name).mkdir(mode=0o700)
    subprocess.run(['git','-c','core.hooksPath=/dev/null','init','--bare',str(root/'runner-state/candidates')],check=True,capture_output=True,timeout=10,
        env={'PATH':os.defpath,'HOME':str(root),'GIT_CONFIG_NOSYSTEM':'1','GIT_CONFIG_GLOBAL':'/dev/null'})
    paths.update(ledger='/var/lib/factory-runner/ledger.sqlite3',policy='/run/factory/policy.json')
    limits={'cpu':1.0,'memory_mb':512,'pids':128,'scratch_bytes':16*1024*1024,'output_bytes':32*1024*1024,'stage_timeout':600}
    suites=[]
    for id,start,count in [('trusted-product-contract','/opt/factory/product-checks',12),('product-unit-tests','product/tests',6)]:
        suites.append({'id':id,'argv':['/usr/local/bin/python','-I','-B','/opt/factory/harness.py','--start-directory',start,'--report','/output/results.json'],
            'cwd':'.','image':images['verifier'],'adapter':'unittest-json','minimum_tests':count,'allowed_skipped_tests':[],
            'timeout':120,'environment':{},'offline_prerequisites':[]})
    policy=Policy.from_mapping({'version':1,'policy_id':'product-text-stats-v1','repository':'MBroholm/software-factory','target_kind':'operational',
        'reviewed_revision':verifier['reviewed_revision'],'qualifying_paths':['product/**'],'existing_test_paths':['product/tests/**'],
        'excluded_paths':[],'agent_image':images['agent'],'limits':limits,'suites':suites})
    write(root/'runner-private/policy.json',policy.data)
    write(REPO/'factory/config/product-text-stats-policy.json',policy.data)
    roles.update(orchestrator_bearer=secrets.token_urlsafe(48),executor_bearer=secrets.token_urlsafe(48));credentials={}
    for name,value in roles.items():write(root/'runner-private'/name,value+'\n');credentials[name]='/run/factory/'+name
    workflows={name:hashlib.sha256((REPO/'factory/workflows'/(name+'.json')).read_bytes()).hexdigest() for name in ('refine','reserve','collect','track')}
    model={'model':'gpt-6.1-sol','reasoning_effort':'low','auth_mode':'chatgpt'}
    runner={'version':1,'deployment_id':deployment,'repository':'MBroholm/software-factory','owner_id':202449424,'target_kind':'operational',
        'target_identity':'MBroholm/software-factory','runner_image':images['runner'],'policy_hash':policy.policy_hash,'workflow_hashes':workflows,
        'paths':paths,'credentials':credentials,'executor_url':'http://executor:8788','coding_model':model,
        'ownership_file':'/var/lib/factory-ownership/'+deployment+'.json'}
    write(root/'runner-private/runner.toml',toml(runner));write(root/'ownership'/(deployment+'.json'),{'version':1,'deployment_id':deployment,'nonce':str(uuid.uuid4())})
    (root/'gateway-private/auth.json').write_bytes(auth.read_bytes());(root/'gateway-private/auth.json').chmod(0o600)
    write(root/'gateway-private/gateway.toml',toml({'deployment_id':deployment,'registry_path':'/var/lib/factory-capabilities',
        'auth_path':'/run/factory/auth.json','audit_root':'/var/lib/factory-gateway-audit'}))
    write(root/'executor-private/bearer.json',{'bearer':roles['executor_bearer']})
    session=capture(endpoint,info['ID']);write(root/'executor-private/session.json',session)
    env={'FACTORY_DEPLOYMENT_ID':deployment,'FACTORY_N8N_VOLUME':volume,'FACTORY_ENGINE_SOCKET':endpoint,'FACTORY_N8N_IMAGE':images['n8n'],
        'N8N_ENCRYPTION_KEY':secrets.token_urlsafe(48)}
    for role in ('runner','executor','gateway'):
        env['FACTORY_'+role.upper()+'_IMAGE']=images[role];env['FACTORY_'+role.upper()+'_PRIVATE']=str(root/(role+'-private'))
    for role in ('runner','executor'):env['FACTORY_'+role.upper()+'_STATE']=str(root/(role+'-state'))
    for key,name in [('OWNERSHIP_ROOT','ownership'),('TASK_ROOT','tasks'),('CAPABILITY_ROOT','capabilities'),('GATEWAY_AUDIT_ROOT','gateway-audit')]:env['FACTORY_'+key]=str(root/name)
    write(root/'compose.env','\n'.join(k+'='+v for k,v in env.items())+'\n')
    C=['compose','--env-file',str(root/'compose.env'),'-p',project]
    for name in ('compose.yaml','compose.advanced.yaml','compose.operational.yaml'):C+=['-f',str(REPO/'factory'/name)]
    # Config rendering precedes creation. Never print its secret-bearing output.
    merged=json.loads(call([*C,'config','--format','json']))
    assert merged['volumes']['n8n_data']['name']==volume and merged['volumes']['n8n_data']['external'] is True
    for name in ('n8n','runner','executor','model-gateway'):
        assert merged['services'][name]['labels']['factory.target']=='operational'
        if name!='n8n':assert not merged['services'][name].get('ports')
    call(['volume','create','--label','factory.control-deployment='+deployment,'--label','factory.target=operational',volume])
    call([*C,'up','-d','--wait','--wait-timeout','60','model-gateway'],90)
    gateway=call([*C,'ps','-q','model-gateway']).decode().strip();raw=json.loads(call(['inspect',gateway]))[0]
    assert raw['Config']['Labels']['factory.control-deployment']==deployment
    executor={'version':1,'deployment_id':deployment,'daemon_id':info['ID'],'daemon_session':session['daemon_session'],
        'session_file':'/run/factory/session.json','engine_socket':'/run/factory-engine.sock','state_root':'/var/lib/factory-executor',
        'storage_root':str(root/'tasks'),'capability_root':'/var/lib/factory-capabilities','bearer_file':'/run/factory/bearer.json',
        'gateway_container_id':raw['Id'],'gateway_image':raw['Image'],'gateway_audit_root':'/var/lib/factory-gateway-audit',
        'gateway_port':8080,'admission_enabled':False,'preflight_file':'/var/lib/factory-executor/readiness.json',
        'preflight_receipt_root':'/var/lib/factory-executor/native-receipts',**advanced_execution_package(policy,model)}
    (root/'executor-state/native-receipts').mkdir(mode=0o700)
    write(root/'executor-private/executor.json',executor)
    call([*C,'up','-d','--wait','--wait-timeout','90'],120)
    state=json.loads(call([*C,'exec','-T','runner','python','-m','factory_runner','--advanced','inspect','--config','/run/factory/runner.toml']))
    assert state['paused'] and state['slot']['attempt_id'] is None
    write(pointer,{'deployment_id':deployment,'project':project,'root':str(root),'compose_env':str(root/'compose.env'),
        'editor_url':'http://localhost:5678','repository':'MBroholm/software-factory','owner_id':202449424,'policy_hash':policy.policy_hash,
        'reviewed_revision':policy.data['reviewed_revision'],'n8n_volume':volume,'status':'paused-owner-setup-required','quota_provisioned':False,
        'native_qualified':False,'operational_imported':False,'activated':False})
    mapping='''# Current Compose mapping references only; no token values here.
FACTORY_TARGET=operational
FACTORY_MODE=advanced
FACTORY_CONTROL_TABLE_ID=
FACTORY_RUNNER_CREDENTIAL_ID=
FACTORY_RUNNER_CREDENTIAL_NAME="Factory Runner Bearer"
FACTORY_GEMINI_CREDENTIAL_ID=
FACTORY_GEMINI_CREDENTIAL_NAME="Factory Gemini x-goog-api-key"
FACTORY_RUNNER_URL=http://runner:8787
FACTORY_POLICY_HASH='''+policy.policy_hash+'''
N8N_BASE_URL=http://localhost:5678
N8N_API_KEY=
'''
    write(REPO/'factory/local/operational.env',mapping)
    print(json.dumps({'prepared':True,'project':project,'deployment_id':deployment,'editor_url':'http://localhost:5678','runner_paused':True,
        'slot_empty':True,'task_admission_enabled':False,'workflows_imported':False,'policy_hash':policy.policy_hash,
        'quota_provisioned':False,'native_qualified':False,'next':'Owner n8n account and credentials; then mappings, quota provisioning, native qualification and owner-reviewed workflow adoption.'}))


if __name__=='__main__':main()
