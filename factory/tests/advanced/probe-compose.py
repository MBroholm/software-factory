"""Paused Compose smoke/restart fixture; synthetic secrets, no task admission.

No workflows are imported and no provider/GitHub requests are made. This is not
quota, dynamic-job cleanup, current-state recovery or operational acceptance.
Only a fresh uniquely named designated rootless project is created and stopped.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import sqlite3
import subprocess
import sys
import uuid

ROOT=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT/'factory/runner'))
sys.path.insert(0,str(ROOT))
from factory_runner.config import advanced_execution_package
from factory_runner.verification import Policy
from factory.executor.daemon_identity import capture

DOCKER=['docker','--context','factory-isolated']


def call(args,timeout=20):
    return subprocess.check_output([*DOCKER,*args],stderr=subprocess.PIPE,timeout=timeout)


def write(path,value):
    path.write_text(value if isinstance(value,str) else json.dumps(value,sort_keys=True));path.chmod(0o600)


def toml(value):
    lines=[]
    for key,item in value.items():
        if not isinstance(item,dict):lines.append(key+' = '+json.dumps(item))
    for key,item in value.items():
        if isinstance(item,dict):
            lines.append('\n['+key+']')
            lines.extend(k+' = '+json.dumps(str(v)) for k,v in item.items())
    return '\n'.join(lines)+'\n'


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument("--mvp",action="store_true",help="leave a fresh isolated paused stack running with existing scoped test credentials; no task admission")
    args=parser.parse_args()
    context=json.loads(call(['context','inspect','factory-isolated']))[0]
    socket=f'/run/user/{os.getuid()}/docker.sock'
    if context['Endpoints']['docker']['Host']!='unix://'+socket:raise ValueError('isolated socket mismatch')
    info=json.loads(call(['info','--format','{{json .}}']))
    if 'name=rootless' not in info['SecurityOptions'] or str(info['CgroupVersion'])!='2':raise ValueError('rootless cgroup-v2 required')
    suffix=uuid.uuid4().hex;deployment=str(uuid.uuid4());project='factory-advanced-test-'+suffix[:12]
    volume=project+'-n8n'
    if call(['ps','-aq','--filter','label=com.docker.compose.project='+project]).strip():raise ValueError('fresh project required')
    if volume in call(['volume','ls','--format','{{.Name}}']).decode().splitlines():raise ValueError('fresh volume required')
    images={}
    for role in ('runner','executor','gateway','agent','verifier'):
        image=json.loads(call(['image','inspect','factory-'+role+':advanced-dev']))[0]
        images[role]=image['RepoDigests'][0]
    n8n='docker.n8n.io/n8nio/n8n@sha256:e0df076a41076127d5f765e05acb8ba746bddff86442a92269c0f5a7219a7e4b'
    call(['image','inspect',n8n])  # Never pull implicitly during the fixture.
    root=ROOT/'factory/local/advanced-test'/('compose-probe-'+suffix);root.mkdir(mode=0o700)
    for name in ('runner-private','executor-private','gateway-private','runner-state','executor-state','tasks','capabilities','gateway-audit','ownership'):
        (root/name).mkdir(mode=0o700)
    for name in ('tokens','revoked'):(root/'capabilities'/name).mkdir(mode=0o700)
    paths={name:'/var/lib/factory-runner/'+name for name in ('work','checkout','candidates','verification','bundles')}
    for name in paths:(root/'runner-state'/name).mkdir(mode=0o700)
    subprocess.run(['git','init','--bare',str(root/'runner-state/candidates')],check=True,
        env={'PATH':os.defpath,'HOME':str(root),'GIT_CONFIG_NOSYSTEM':'1','GIT_CONFIG_GLOBAL':'/dev/null'},
        stdout=subprocess.DEVNULL,stderr=subprocess.PIPE,timeout=10)
    paths.update(ledger='/var/lib/factory-runner/ledger.sqlite3',policy='/run/factory/policy.json')
    model={'model':'gpt-6.1-sol','reasoning_effort':'low','auth_mode':'chatgpt'}
    data=json.loads((ROOT/'factory/config/verification-policy.example.json').read_text())
    repository='MBroholm/software-factory-test' if args.mvp else 'test/compose-fixture'
    data.update(repository=repository,agent_image=images['agent'])
    for suite in data['suites']:suite['image']=images['verifier']
    policy=Policy.from_mapping(data);package=advanced_execution_package(policy,model)
    write(root/'runner-private/policy.json',policy.data)
    credentials={};values={}
    for role in ('orchestrator_bearer','executor_bearer','github_orchestrator','github_git'):
        if args.mvp and role in ('github_orchestrator','github_git'):
            from factory_runner.config import secret
            filename='orchestrator.token' if role=='github_orchestrator' else 'git.token'
            values[role]=secret(ROOT/'factory/local/advanced-test/github-roles'/filename)
        else:values[role]='synthetic-'+role+'-'+uuid.uuid4().hex
        write(root/'runner-private'/role,values[role]);credentials[role]='/run/factory/'+role
    workflows={name:hashlib.sha256((ROOT/'factory/workflows'/(name+'.json')).read_bytes()).hexdigest()
        for name in ('refine','reserve','collect','track')}
    runner={'version':1,'deployment_id':deployment,'repository':repository,'owner_id':202449424 if args.mvp else 7,
        'target_kind':'isolated-test','target_identity':repository,'runner_image':images['runner'],
        'policy_hash':policy.policy_hash,'workflow_hashes':workflows,'paths':paths,'credentials':credentials,
        'executor_url':'http://executor:8788','coding_model':model}
    runner['ownership_file']='/var/lib/factory-ownership/'+deployment+'.json'
    write(root/'ownership'/(deployment+'.json'),{'version':1,'deployment_id':deployment,'nonce':str(uuid.uuid4())})
    write(root/'runner-private/runner.toml',toml(runner))
    if args.mvp:
        from factory.gateway.config import Credentials
        source=Path.home()/'.codex/auth.json';Credentials.load(source)
        (root/'gateway-private/auth.json').write_bytes(source.read_bytes());(root/'gateway-private/auth.json').chmod(0o600)
    else:write(root/'gateway-private/auth.json',{'auth_mode':'chatgpt','tokens':{'access_token':'synthetic-no-provider-access','account_id':'synthetic-account'}})
    write(root/'gateway-private/gateway.toml',toml({'deployment_id':deployment,
        'registry_path':'/var/lib/factory-capabilities','auth_path':'/run/factory/auth.json','audit_root':'/var/lib/factory-gateway-audit'}))
    write(root/'executor-private/bearer.json',{'bearer':values['executor_bearer']})
    marker=capture(socket,info['ID']);session=marker['daemon_session']
    write(root/'executor-private/session.json',marker)
    env={'FACTORY_DEPLOYMENT_ID':deployment,'FACTORY_TEST_PROJECT':project,'FACTORY_TEST_N8N_VOLUME':volume,
        'FACTORY_N8N_VOLUME':volume,'FACTORY_ENGINE_SOCKET':socket,'FACTORY_N8N_IMAGE':n8n,
        'N8N_ENCRYPTION_KEY':'synthetic-'+uuid.uuid4().hex}
    for role in ('runner','executor','gateway'):
        env['FACTORY_'+role.upper()+'_IMAGE']=images[role]
        env['FACTORY_'+role.upper()+'_PRIVATE']=str(root/(role+'-private'))
    for role in ('runner','executor'):env['FACTORY_'+role.upper()+'_STATE']=str(root/(role+'-state'))
    env['FACTORY_OWNERSHIP_ROOT']=str(root/'ownership')
    env['FACTORY_GATEWAY_AUDIT_ROOT']=str(root/'gateway-audit')
    env['FACTORY_TASK_ROOT']=str(root/'tasks');env['FACTORY_CAPABILITY_ROOT']=str(root/'capabilities')
    write(root/'compose.env','\n'.join(k+'='+v for k,v in env.items())+'\n')
    compose=['compose','--env-file',str(root/'compose.env'),'-p',project]
    for name in ('compose.yaml','compose.advanced.yaml','compose.advanced-test.yaml'):
        compose+=['-f',str(ROOT/'factory'/name)]
    def run(args):return call([*compose,*args],timeout=150)
    config=json.loads(run(['config','--format','json']))
    if config['volumes']['n8n_data']['name']!=volume:raise ValueError('test volume identity mismatch')
    for role in ('runner','executor','model-gateway'):
        if config['services'][role].get('ports'):raise ValueError('control services must not publish host ports')
    def inventory():
        ids=run(['ps','-aq']).decode().split()
        if not ids:return []
        resources=json.loads(call(['inspect',*ids]))
        for item in resources:
            labels=item['Config']['Labels']
            if labels.get('factory.control-deployment')!=deployment or labels.get('factory.target')!='isolated-test' or labels.get('com.docker.compose.project')!=project:
                raise ValueError('foreign fixture resource')
        return resources
    outcomes=[];retain_running=False
    try:
        for cycle in range(1 if args.mvp else 2):
            run(['up','-d','--wait','--wait-timeout','60','model-gateway'])
            gateway=next(item for item in inventory() if item['Config']['Labels']['factory.role']=='model-gateway')
            executor={'version':1,'deployment_id':deployment,'daemon_id':info['ID'],'daemon_session':session,
                'session_file':'/run/factory/session.json','engine_socket':'/run/factory-engine.sock',
                'state_root':'/var/lib/factory-executor','storage_root':str(root/'tasks'),
                'capability_root':'/var/lib/factory-capabilities','bearer_file':'/run/factory/bearer.json',
                'gateway_container_id':gateway['Id'],'gateway_image':gateway['Image'],
                'gateway_audit_root':'/var/lib/factory-gateway-audit','gateway_port':8080,'admission_enabled':False,**package}
            write(root/'executor-private/executor.json',executor)
            run(['up','-d','--wait','--wait-timeout','90'])
            resources=inventory()
            if len(resources)!=4:raise ValueError('exact four-service fixture required')
            inspected=json.loads(run(['exec','-T','runner','python','-m','factory_runner','--advanced','inspect','--config','/run/factory/runner.toml']))
            if inspected['paused'] is not True or inspected['slot']['attempt_id'] is not None:raise ValueError('paused empty runner required')
            # Exercise the production history fence, not an out-of-band SQL
            # write that would correctly leave the next startup recovery-only.
            script="from factory_runner.config import AdvancedConfig; from factory_runner.ledger import Ledger; from factory_runner.state_fence import attach; import json; c=AdvancedConfig.load('/run/factory/runner.toml'); l=Ledger(c.paths['ledger']); f=attach(l,c); "
            if cycle==0 and not args.mvp:script+="l.append_advanced('artifact','compose-fixture',{'synthetic_history':'retained'}); "
            expected=[] if args.mvp else [{"synthetic_history":"retained"}]
            script+="assert f.valid(), 'history fence changed'; assert [r['body'] for r in l.advanced_history('artifact','compose-fixture')]=="+repr(expected)+"; print(json.dumps({'history_fence_valid':True}))"
            continuity=json.loads(run(['exec','-T','runner','python','-c',script]))
            if continuity!={'history_fence_valid':True}:raise ValueError('durable fenced history unavailable')
            outcomes.append({'cycle':cycle,'services':4,'paused':True,'admission':False,
                'gateway_id':gateway['Id'],'n8n_volume':volume,'history_fence_valid':True})
            if args.mvp:break
            run(['down','--timeout','25'])
            if run(['ps','-aq']).strip():raise ValueError('Compose down left service containers')
            with sqlite3.connect(root/'executor-state/registry.sqlite3') as connection:
                observations=connection.execute("SELECT body FROM events WHERE kind='shutdown_observation'").fetchall()
                if len(observations)!=cycle+1 or any(json.loads(row[0]).get('complete') is not True for row in observations):
                    raise ValueError('executor shutdown history unavailable')
        receipt={'fixture':'paused-mvp-start' if args.mvp else 'paused-compose-restart','passed':True,'deployment_id':deployment,
            'project':project,'daemon_id':info['ID'],'images':images,'outcomes':outcomes,
            'dynamic_jobs_tested':False,'quota_tested':False,'current_state_recovery_tested':False}
        if args.mvp:
            receipt.update(repository=repository,editor_url='http://localhost:5680',running=True,ordinary_admission_enabled=False,needs=['owner n8n setup','fresh quota pool','owner-approved test issue'])
            write(ROOT/'factory/local/advanced-test/mvp-current.json',{'root':str(root),'deployment_id':deployment,'project':project,'compose_env':str(root/'compose.env'),'editor_url':'http://localhost:5680'})
            retain_running=True
        write(root/'evidence.json',receipt)
        print(json.dumps({'passed':True,'fixture':receipt['fixture'],'private_receipts':str(root.relative_to(ROOT))}))
    except Exception as error:
        if isinstance(error,subprocess.CalledProcessError):write(root/'failure.txt',error.stderr.decode(errors='replace')[:16384])
        try:write(root/'service-logs.txt',run(['logs','--no-color','--tail','50']).decode(errors='replace')[:32768])
        except Exception:pass
        raise
    finally:
        inventory()  # Positively scoped before any cleanup; no volume deletion.
        if not retain_running:run(['down','--timeout','25'])


if __name__=='__main__':main()
