"""One fixed owner-approved isolated task, actual coding/checks/push/review PR.

No operational services, n8n imports or merge are performed. The private fixture
controller admits only issue4 after independently checking its real owner event.
Production readiness remains closed; this is designated native test evidence.
"""
import json
import os
from pathlib import Path
import subprocess
import sys
import time
import uuid
import sqlite3
import argparse
ROOT=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT));sys.path.insert(0,str(ROOT/'factory/runner'))
from factory.executor.daemon_identity import capture
from factory.executor.storage import private_directory,private_json
from factory_runner.config import advanced_execution_package
from factory_runner.github_broker import GitHubTransport,STATES
from factory_runner.verification import Policy

DEPLOYMENT='2b21b576-0dde-45ce-8c37-544a327432c3';REPO='MBroholm/software-factory-test';OWNER=202449424
DOCKER=['docker','--context','factory-isolated']


def call(args,timeout=20):return subprocess.check_output([*DOCKER,*args],stderr=subprocess.PIPE,timeout=timeout)
def write(path,value):path.write_text(value if isinstance(value,str) else json.dumps(value,indent=2));path.chmod(0o600)
def toml(data):
    lines=[key+' = '+json.dumps(value) for key,value in data.items() if not isinstance(value,dict)]
    for key,value in data.items():
        if isinstance(value,dict):lines+=['\n['+key+']',*[k+' = '+json.dumps(str(v)) for k,v in value.items()]]
    return '\n'.join(lines)+'\n'


def main():
    os.umask(0o077)
    parser=argparse.ArgumentParser();parser.add_argument('--retry',type=Path);args=parser.parse_args()
    for previous in (ROOT/'factory/local/advanced-test').glob('approved-task-*'):
        database=previous/'runner-state/ledger.sqlite3'
        if database.exists():
            with sqlite3.connect(database.resolve().as_uri()+'?mode=ro',uri=True) as connection:
                if args.retry is None and connection.execute('SELECT 1 FROM attempts WHERE repository=? AND issue_number=4',(REPO,)).fetchone():
                    raise ValueError('retained issue4 history exists; use its explicit recovery/retry path, never a fresh ledger')
    roles=ROOT/'factory/local/advanced-test/github-roles'
    rest=GitHubTransport(REPO,roles/'orchestrator.token')
    status,issue=rest.request('GET','issues/4')
    if status!=200 or issue['user']['id']!=OWNER or {v['name'] for v in issue['labels'] if v['name'] in STATES}!={'Approved'}:
        raise ValueError('the fixed isolated issue requires current explicit owner approval')
    status,reference=rest.request('GET','git/ref/heads/main')
    if status!=200:raise ValueError('approved test baseline unavailable')
    storage=private_directory('/var/lib/factory-isolated-quota-'+DEPLOYMENT+'/workspaces')
    if private_json(storage/'.deployment.json')['deployment_id']!=DEPLOYMENT:raise ValueError('owner pool mismatch')
    socket=f'/run/user/{os.getuid()}/docker.sock'
    context=json.loads(call(['context','inspect','factory-isolated']))[0];info=json.loads(call(['info','--format','{{json .}}']))
    if context['Endpoints']['docker']['Host']!='unix://'+socket or 'name=rootless' not in info['SecurityOptions']:raise ValueError('designated rootless endpoint required')
    if call(['ps','-aq','--filter','label=factory.deployment='+DEPLOYMENT]).strip():raise ValueError('retained job requires recovery first')
    images={role:json.loads(call(['image','inspect','factory-'+role+':advanced-dev']))[0]['RepoDigests'][0]
        for role in ('runner','executor','gateway','agent','verifier')}
    if args.retry:
        root=args.retry.absolute()
        if root.parent!=ROOT/'factory/local/advanced-test' or not root.name.startswith('approved-task-') or root.is_symlink():raise ValueError('exact retained fixture required')
        previous=json.loads((root/'evidence/result.json').read_text())
        if previous['outcome']!='stuck' or previous['state']!='Stuck':raise ValueError('published failed predecessor required')
        request=root/'runner-private/retry-existing'
        if request.exists() and request.read_text().strip()==previous['attempt_id']:raise ValueError('retry already requested; recover existing outcome')
        policy_data=json.loads((root/'runner-private/policy.json').read_text())
        for suite in policy_data['suites']:suite['image']=images['verifier']
        policy=Policy.from_mapping(policy_data)
        write(root/'runner-private/policy.json',policy.data)
        config_path=root/'runner-private/runner.toml'
        import re
        text=config_path.read_text()
        text=re.sub(r'^policy_hash = .*$', 'policy_hash = '+json.dumps(policy.policy_hash),text,flags=re.MULTILINE)
        text=re.sub(r'^runner_image = .*$', 'runner_image = '+json.dumps(images['runner']),text,flags=re.MULTILINE)
        import hashlib
        for name in ('refine','reserve','collect','track'):
            value=hashlib.sha256((ROOT/'factory/workflows'/(name+'.json')).read_bytes()).hexdigest()
            text=re.sub(r'^'+name+r' = .*$',name+' = '+json.dumps(value),text,flags=re.MULTILINE)
        write(config_path,text)
        model={'model':'gpt-6.1-sol','reasoning_effort':'low','auth_mode':'chatgpt'}
        bearer=json.loads((root/'executor-private/bearer.json').read_text())['bearer']
        marker=capture(socket,info['ID'])
        old=json.loads((root/'executor-private/session.json').read_text())
        if marker!=old:raise ValueError('retained daemon session changed; explicit recovery required')
        for name in ('runner-private','executor-private'):(root/name/'recover-existing').unlink(missing_ok=True)
        write(root/'runner-private/retry-existing',previous['attempt_id']+'\n')
        (root/'evidence/result.json').rename(root/'evidence'/('result-'+previous['attempt_id']+'.json'))
    else:
        root=ROOT/'factory/local/advanced-test'/('approved-task-'+uuid.uuid4().hex);root.mkdir(mode=0o700)
        for name in ('runner-private','executor-private','gateway-private','runner-state','executor-state','capabilities','evidence'):
            (root/name).mkdir(mode=0o700)
        for name in ('tokens','jobs','revoked'):(root/'capabilities'/name).mkdir(mode=0o700)
        paths={name:'/var/lib/factory-runner/'+name for name in ('work','checkout','candidates','verification','bundles')}
        for name in paths:(root/'runner-state'/name).mkdir(mode=0o700)
        subprocess.run(['git','init','--bare',str(root/'runner-state/candidates')],check=True,capture_output=True,
            env={'PATH':os.defpath,'HOME':str(root),'GIT_CONFIG_NOSYSTEM':'1','GIT_CONFIG_GLOBAL':'/dev/null'},timeout=5)
        paths.update(ledger='/var/lib/factory-runner/ledger.sqlite3',policy='/run/factory/policy.json')
        model={'model':'gpt-6.1-sol','reasoning_effort':'low','auth_mode':'chatgpt'}
        policy=Policy.from_mapping({'version':1,'policy_id':'isolated-approved-normalize-label-v1','repository':REPO,
            'target_kind':'isolated-test','reviewed_revision':reference['object']['sha'],'qualifying_paths':['factory_probe.py','tests/**'],
            'existing_test_paths':['tests/**'],'excluded_paths':['**/__pycache__/**','**/*.pyc'],'agent_image':images['agent'],
            'limits':{'cpu':1,'memory_mb':256,'pids':128,'scratch_bytes':16*1024*1024,'output_bytes':2*1024*1024,'stage_timeout':240},
            'suites':[{'id':'unittest','argv':['/usr/local/bin/python','-I','-B','/opt/factory/harness.py','--start-directory','tests','--report','/output/results.json'],
                'cwd':'.','image':images['verifier'],'adapter':'unittest-json','minimum_tests':5,'allowed_skipped_tests':[],
                'timeout':60,'environment':{},'offline_prerequisites':[]}]})
        write(root/'runner-private/policy.json',policy.data)
        credentials={name:'/run/factory/'+name for name in ('orchestrator_bearer','executor_bearer','github_orchestrator','github_git')}
        bearer='fixture-executor-'+uuid.uuid4().hex
        write(root/'runner-private/executor_bearer',bearer);write(root/'runner-private/orchestrator_bearer','fixture-orchestrator-'+uuid.uuid4().hex)
        for name in ('github_orchestrator','github_git'):write(root/'runner-private'/name,'') # Read-only secret mounts overlay placeholders.
        import hashlib
        runner={'version':1,'deployment_id':DEPLOYMENT,'repository':REPO,'owner_id':OWNER,'target_kind':'isolated-test','target_identity':REPO,
            'runner_image':images['runner'],'policy_hash':policy.policy_hash,'workflow_hashes':{name:hashlib.sha256((ROOT/'factory/workflows'/(name+'.json')).read_bytes()).hexdigest()
                for name in ('refine','reserve','collect','track')},'paths':paths,'credentials':credentials,'executor_url':'http://executor:8788','coding_model':model}
        write(root/'runner-private/runner.toml',toml(runner))
        marker=capture(socket,info['ID']);write(root/'executor-private/session.json',marker)
        write(root/'executor-private/bearer.json',{'bearer':bearer})
    from factory.gateway.config import Credentials
    auth=Path.home()/'.codex/auth.json';Credentials.load(auth)
    (root/'gateway-private/auth.json').write_bytes(auth.read_bytes());(root/'gateway-private/auth.json').chmod(0o600)
    write(root/'gateway-private/gateway.toml',toml({'deployment_id':DEPLOYMENT,'registry_path':'/var/lib/factory-capabilities','auth_path':'/run/factory/auth.json'}))
    network=None;containers=[];executor=None;controller=None
    label=['--label','factory.control-deployment='+DEPLOYMENT,'--label','factory.target=isolated-test']
    limits=['--read-only','--cap-drop','ALL','--security-opt','no-new-privileges','--pids-limit','128','--memory','512m','--tmpfs','/tmp:rw,nosuid,nodev,size=64m']
    try:
        network=call(['network','create','--internal','--label','factory.control-deployment='+DEPLOYMENT,'factory-approved-control-'+uuid.uuid4().hex]).decode().strip()
        gateway=call(['run','-d','--pull','never','--network','bridge',*limits,*label,'--label','factory.role=model-gateway',
            '-v',str(root/'gateway-private')+':/run/factory:ro,Z','-v',str(root/'capabilities')+':/var/lib/factory-capabilities:ro,z',images['gateway']]).decode().strip();containers.append(gateway)
        config={'version':1,'deployment_id':DEPLOYMENT,'daemon_id':info['ID'],'daemon_session':marker['daemon_session'],
            'session_file':'/run/factory/session.json','engine_socket':'/run/engine.sock','state_root':'/state','storage_root':str(storage),
            'capability_root':'/var/lib/factory-capabilities','bearer_file':'/run/factory/bearer.json','gateway_container_id':gateway,
            'gateway_port':8080,'admission_enabled':True,**advanced_execution_package(policy,model)}
        write(root/'executor-private/executor.json',config)
        service=ROOT/'factory/tests/advanced/fixtures/lifecycle/executor_service.py'
        argv=['run','-d','--pull','never','--network',network,'--network-alias','executor',*limits,'--cap-add','CHOWN','--cgroupns','host',
            '--security-opt','label=disable',*label,'--label','factory.role=approved-fixture-executor','--entrypoint','/usr/local/bin/python']
        for source,target,mode in ((root/'executor-private','/run/factory','ro'),(root/'executor-state','/state','rw'),(storage,str(storage),'rw'),
                (root/'capabilities','/var/lib/factory-capabilities','rw'),(socket,'/run/engine.sock','rw'),('/proc','/host/proc','ro'),
                ('/sys/fs/cgroup','/host/cgroup','ro'),(service,'/probe/service.py','ro')):argv+=['-v',str(source)+':'+target+':'+mode]
        executor=call([*argv,images['executor'],'/probe/service.py']).decode().strip();containers.append(executor)
        until=time.monotonic()+15
        while True:
            good=all(subprocess.run([*DOCKER,'exec',id,'python','-m','factory.'+role,'--health-check'],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,timeout=4).returncode==0
                for id,role in ((gateway,'gateway'),(executor,'executor')))
            if good:break
            if time.monotonic()>until:raise ValueError('private fixture services not healthy')
            time.sleep(.2)
        script=ROOT/'factory/tests/advanced/fixtures/lifecycle/approved_task.py'
        argv=['create','--network',network,*limits,*label,'--label','factory.role=approved-fixture-controller','--entrypoint','/usr/local/bin/python']
        for source,target,mode in ((root/'runner-private','/run/factory','ro,Z'),(root/'runner-state','/var/lib/factory-runner','rw,Z'),
                (root/'evidence','/evidence','rw,Z'),(script,'/probe/task.py','ro,Z'),(roles/'orchestrator.token','/run/factory/github_orchestrator','ro,z'),
                (roles/'git.token','/run/factory/github_git','ro,z')):argv+=['-v',str(source)+':'+target+':'+mode]
        controller=call([*argv,images['runner'],'/probe/task.py']).decode().strip();containers.append(controller)
        call(['network','connect','bridge',controller]);call(['start',controller])
        result=call(['wait',controller],timeout=420).decode().strip()
        if result!='0':
            logs=subprocess.run([*DOCKER,'logs',controller],stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=10)
            write(root/'controller-failure.txt',logs.stdout.decode(errors='replace'));raise ValueError('approved fixture held; inspect '+str(root.relative_to(ROOT)))
        evidence=json.loads((root/'evidence/result.json').read_text());write(root/'evidence.json',{'images':images,'result':evidence,
            'fixture_delta':'private one-issue controller/executor admission; no public runner API or n8n; real owner approval required'})
        print(json.dumps({'fixture':'owner-approved-isolated-task','outcome':evidence['outcome'],'pr_url':evidence['pr_url'],
            'private_receipts':str(root.relative_to(ROOT))}))
    finally:
        for id in reversed(containers):
            raw=json.loads(call(['inspect',id]))[0]
            if raw['Config']['Labels'].get('factory.control-deployment')!=DEPLOYMENT:raise ValueError('foreign fixture cleanup refused')
            if raw['State']['Running']:call(['stop','-t','20' if id==executor else '5',id],timeout=30)
            logs=subprocess.run([*DOCKER,'logs',id],stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=10)
            write(root/('logs-'+id+'.txt'),logs.stdout.decode(errors='replace'))
            call(['rm',id])
        (root/'gateway-private/auth.json').unlink(missing_ok=True)
        if network:
            raw=json.loads(call(['network','inspect',network]))[0]
            if raw['Labels'].get('factory.control-deployment')!=DEPLOYMENT or raw['Containers']:raise ValueError('foreign/live control network cleanup refused')
            call(['network','rm',network])


if __name__=='__main__':main()
