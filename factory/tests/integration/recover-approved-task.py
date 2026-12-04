"""Recover/publish the original interrupted fixture outcome; never rerun coding."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import time
import uuid
ROOT=Path(__file__).resolve().parents[3]
DOCKER=['docker','--context','factory-isolated'];DEPLOYMENT='2b21b576-0dde-45ce-8c37-544a327432c3'
def call(args,timeout=20):return subprocess.check_output([*DOCKER,*args],stderr=subprocess.PIPE,timeout=timeout)
def private_text(path,value):path.write_text(value);path.chmod(0o600)


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--receipt-directory',required=True,type=Path);args=parser.parse_args()
    root=args.receipt_directory.absolute()
    if root.parent!=ROOT/'factory/local/factory-test' or not root.name.startswith('approved-task-') or root.is_symlink():raise ValueError('exact retained fixture required')
    if (root/'evidence/result.json').exists():raise ValueError('publication already completed; use retained readback')
    target=json.loads(call(['context','inspect','factory-isolated']))[0];info=json.loads(call(['info','--format','{{json .}}']))
    if target['Endpoints']['docker']['Host']!=f'unix:///run/user/{os.getuid()}/docker.sock' or 'name=rootless' not in info['SecurityOptions']:raise ValueError('designated rootless endpoint required')
    config=json.loads((root/'executor-private/executor.json').read_text())
    if config['deployment_id']!=DEPLOYMENT or config['daemon_id']!=info['ID']:raise ValueError('retained daemon/deployment mismatch')
    for name in ('runner-private','executor-private'):private_text(root/name/'recover-existing','Recovery only: no new execution.\n')
    images={role:json.loads(call(['image','inspect','factory-'+role+':factory-dev']))[0]['RepoDigests'][0] for role in ('runner','executor')}
    roles=ROOT/'factory/local/factory-test/github-roles';containers=[];network=None
    labels=['--label','factory.control-deployment='+DEPLOYMENT,'--label','factory.target=isolated-test']
    limits=['--read-only','--cap-drop','ALL','--security-opt','no-new-privileges','--memory','512m','--pids-limit','128','--tmpfs','/tmp:rw,size=32m,nosuid,nodev']
    try:
        network=call(['network','create','--internal','--label','factory.control-deployment='+DEPLOYMENT,'factory-approved-recovery-'+uuid.uuid4().hex]).decode().strip()
        script=ROOT/'factory/tests/integration/fixtures/lifecycle/executor_service.py'
        argv=['run','-d','--pull','never','--network',network,'--network-alias','executor',*limits,'--cap-add','CHOWN','--cgroupns','host','--security-opt','label=disable',*labels,'--entrypoint','/usr/local/bin/python']
        for source,target,mode in ((root/'executor-private','/run/factory','ro'),(root/'executor-state','/state','rw'),
                (config['storage_root'],config['storage_root'],'rw'),(root/'capabilities','/var/lib/factory-capabilities','rw'),
                (f'/run/user/{os.getuid()}/docker.sock','/run/engine.sock','rw'),('/proc','/host/proc','ro'),
                ('/sys/fs/cgroup','/host/cgroup','ro'),(script,'/probe/service.py','ro')):argv+=['-v',str(source)+':'+target+':'+mode]
        executor=call([*argv,images['executor'],'/probe/service.py']).decode().strip();containers.append(executor)
        until=time.monotonic()+15
        while subprocess.run([*DOCKER,'exec',executor,'python','-m','factory.executor','--health-check'],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,timeout=4).returncode:
            if time.monotonic()>until:raise ValueError('recovery API unavailable')
            time.sleep(.2)
        script=ROOT/'factory/tests/integration/fixtures/lifecycle/approved_task.py'
        argv=['create','--network',network,*limits,*labels,'--entrypoint','/usr/local/bin/python']
        for source,target,mode in ((root/'runner-private','/run/factory','ro,Z'),(root/'runner-state','/var/lib/factory-runner','rw,Z'),
                (root/'evidence','/evidence','rw,Z'),(script,'/probe/task.py','ro,Z'),(roles/'orchestrator.token','/run/factory/github_orchestrator','ro,z'),
                (roles/'git.token','/run/factory/github_git','ro,z')):argv+=['-v',str(source)+':'+target+':'+mode]
        controller=call([*argv,images['runner'],'/probe/task.py']).decode().strip();containers.append(controller)
        call(['network','connect','bridge',controller]);call(['start',controller])
        if call(['wait',controller],timeout=90).decode().strip()!='0':raise ValueError('recovery remains held; inspect private logs')
        result=json.loads((root/'evidence/result.json').read_text())
        if result['outcome']!='stuck' or result['new_coding_executions']!=0 or not result['recovery_only']:raise ValueError('recovery cannot reconstruct success')
        private_text(root/'recovery-evidence.json',json.dumps({'images':images,'result':result},indent=2))
        print(json.dumps({'recovered':True,'outcome':'stuck','new_coding_executions':0,'private_receipts':str(root.relative_to(ROOT))}))
    finally:
        for id in reversed(containers):
            raw=json.loads(call(['inspect',id]))[0]
            if raw['Config']['Labels'].get('factory.control-deployment')!=DEPLOYMENT:raise ValueError('foreign recovery resource')
            if raw['State']['Running']:call(['stop','-t','20',id],timeout=30)
            logs=subprocess.run([*DOCKER,'logs',id],stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=10)
            private_text(root/('recovery-logs-'+id+'.txt'),logs.stdout.decode(errors='replace'));call(['rm',id])
        if network:
            raw=json.loads(call(['network','inspect',network]))[0]
            if raw['Labels'].get('factory.control-deployment')!=DEPLOYMENT or raw['Containers']:raise ValueError('unknown recovery network')
            call(['network','rm',network])


if __name__=='__main__':main()
