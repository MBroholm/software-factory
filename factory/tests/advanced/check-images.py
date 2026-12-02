"""Bounded native image checks, synthetic credentials and network-none only."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import tempfile
import time
import uuid
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[3]))
from factory.executor.daemon_identity import capture

DOCKER=['docker','--context','factory-isolated']
def call(args):return subprocess.check_output([*DOCKER,*args],stderr=subprocess.PIPE,timeout=20)

def main():
    target=json.loads(call(['context','inspect','factory-isolated']))[0]
    if target['Endpoints']['docker']['Host']!=f'unix:///run/user/{os.getuid()}/docker.sock':raise ValueError('isolated socket mismatch')
    info=json.loads(call(['info','--format','{{json .}}']))
    if 'name=rootless' not in info['SecurityOptions']:raise ValueError('rootless daemon required')
    ids={role:json.loads(call(['image','inspect','factory-'+role+':advanced-dev']))[0]['Id'] for role in ('agent','verifier','gateway','executor')}
    limits=['--network','none','--read-only','--cap-drop','ALL','--security-opt','no-new-privileges','--memory','128m','--pids-limit','64']
    code="""from pathlib import Path
import json,subprocess
root=Path('/workspace');(root/'test_fixture.py').write_text('import unittest\\nclass Fixture(unittest.TestCase):\\n def test_one(self):self.assertTrue(True)\\n')
subprocess.run(['/usr/local/bin/python','-I','/opt/factory/harness.py','--start-directory',str(root),'--report','/workspace/report.json'],check=True)
report=json.loads((root/'report.json').read_text());assert len(report['events'])==1 and report['events'][0]['outcome']=='passed'
assert subprocess.check_output(['node','--version']).decode().strip()=='v24.19.0'
print('Verifier native harness passed')
"""
    version=call(['run','--rm',*limits,'--user','2000:2000','--entrypoint','/usr/local/bin/codex',ids['agent'],'--version']).decode().strip()
    if version!='codex-cli 0.172.0':raise ValueError('CLI image version mismatch')
    call(['run','--rm',*limits,'--user','2000:2000','--tmpfs','/workspace:rw,size=1m,uid=2000,gid=2000',
        '--entrypoint','/usr/local/bin/python',ids['verifier'],'-I','-c',code])
    deployment=str(uuid.uuid4());container=None
    with tempfile.TemporaryDirectory(prefix='factory-gateway-smoke-') as folder:
        root=Path(folder);root.chmod(0o700)
        for directory in ('registry','registry/tokens','registry/revoked'):(root/directory).mkdir(mode=0o700)
        (root/'auth.json').write_text(json.dumps({'auth_mode':'chatgpt','tokens':{'access_token':'synthetic-no-provider-access','account_id':'synthetic-account'}}));(root/'auth.json').chmod(0o600)
        (root/'gateway.toml').write_text(f'deployment_id = "{deployment}"\nregistry_path = "/run/factory/registry"\nauth_path = "/run/factory/auth.json"\n');(root/'gateway.toml').chmod(0o600)
        try:
            container=call(['run','-d',*limits,'--label','factory.deployment='+deployment,'--label','factory.role=image-smoke',
                '-v',str(root)+':/run/factory:ro,Z',ids['gateway']]).decode().strip()
            until=time.monotonic()+10
            while True:
                result=subprocess.run([*DOCKER,'exec',container,'python','-m','factory.gateway','--health-check'],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,timeout=4)
                if result.returncode==0:break
                if time.monotonic()>until:raise ValueError('gateway bounded native health failed')
                time.sleep(.1)
        finally:
            if container:
                observed=json.loads(call(['inspect',container]))[0]
                if observed['Config']['Labels'].get('factory.deployment')!=deployment:raise ValueError('cleanup identity mismatch')
                call(['rm','-f',container])
    with tempfile.TemporaryDirectory(prefix='factory-executor-smoke-') as folder:
        root=Path(folder);root.chmod(0o700)
        for directory in ('state','storage','caps'):(root/directory).mkdir(mode=0o700)
        boot=Path('/proc/sys/kernel/random/boot_id').read_text().strip()
        def private(name,value):
            path=root/name;path.write_text(json.dumps(value));path.chmod(0o600)
        marker=capture(f'/run/user/{os.getuid()}/docker.sock',info['ID'])
        private('session.json',marker)
        private('bearer.json',{'bearer':'synthetic-private-executor-'+'b'*32})
        profile={'image':json.loads(call(['image','inspect',ids['verifier']]))[0]['RepoDigests'][0],
            'stage':'verification','policy_id':'synthetic','cpu':1,'memory_mb':128,'pids':32,
            'scratch_bytes':1048576,'output_bytes':1048576,'task_bytes':1048576}
        private('executor.json',{'version':1,'deployment_id':deployment,'daemon_id':info['ID'],'daemon_session':marker['daemon_session'],
            'session_file':'/run/factory/session.json','engine_socket':'/run/engine.sock','state_root':'/run/factory/state',
            'storage_root':'/run/factory/storage','capability_root':'/run/factory/caps','bearer_file':'/run/factory/bearer.json',
            'gateway_container_id':'a'*64,'gateway_port':8080,'admission_enabled':False,'profiles':{'verify':profile},
            'launch_policies':{'synthetic':{'stage':'verification','image_id':'verify','context_match':{'policy_hash':'b'*64},
                'command':['/usr/local/bin/python','/opt/factory/harness.py'],'cwd':'/workspace','environment':{}}}})
        container=None
        try:
            container=call(['run','-d',*limits,'--cgroupns','host','--security-opt','label=disable',
                '--label','factory.deployment='+deployment,'--label','factory.role=image-smoke',
                '-v',str(root)+':/run/factory:ro','-v',str(root/'state')+':/run/factory/state:rw',
                '-v',str(root/'storage')+':/run/factory/storage:rw','-v',str(root/'caps')+':/run/factory/caps:rw','-v',f'/run/user/{os.getuid()}/docker.sock:/run/engine.sock:ro',
                '-v','/proc:/host/proc:ro','-v','/sys/fs/cgroup:/host/cgroup:ro',ids['executor']]).decode().strip()
            until=time.monotonic()+10
            while True:
                result=subprocess.run([*DOCKER,'exec',container,'python','-m','factory.executor','--health-check'],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,timeout=4)
                if result.returncode==0:break
                if time.monotonic()>until:raise ValueError('executor bounded paused health failed')
                time.sleep(.1)
        finally:
            if container:
                observed=json.loads(call(['inspect',container]))[0]
                if observed['Config']['Labels'].get('factory.deployment')!=deployment:raise ValueError('executor cleanup identity mismatch')
                call(['rm','-f',container])
    out=Path('factory/local/advanced-test')/('image-check-'+uuid.uuid4().hex);out.mkdir(mode=0o700,parents=True)
    evidence={'passed':True,'images':ids,'cli_version':version,'verifier_harness_tests':1,'gateway_health':'passed-network-none-synthetic-auth','executor_health':'passed-paused-network-none-read-only-control-mounts'}
    (out/'evidence.json').write_text(json.dumps(evidence));(out/'evidence.json').chmod(0o600)
    print(json.dumps({'passed':True,'private_evidence':str(out)}))

if __name__=='__main__':main()
