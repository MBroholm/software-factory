"""Isolated synthetic Compose build/persistence rehearsal. No provider or GitHub calls.

Uses a fake quota marker only to start with admission disabled; does not qualify
host quotas or ordinary jobs. Leaves synthetic volumes/receipts, stops its stack.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import tempfile
import time
import uuid

ROOT=Path(__file__).resolve().parents[3]
D=['docker','--context','factory-isolated']


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--apply',action='store_true');args=parser.parse_args()
    if not args.apply:print(json.dumps({'apply':False,'scope':'New factory-test project, synthetic inputs, no tasks/provider calls'}));return
    def read(*a):return subprocess.check_output(D+list(a),text=True,stderr=subprocess.PIPE,timeout=60)
    context=json.loads(read('context','inspect','factory-isolated'))[0]
    info=json.loads(read('info','--format','{{json .SecurityOptions}}'))
    if context['Endpoints']['docker']['Host']!=f'unix:///run/user/{os.getuid()}/docker.sock' or 'name=rootless' not in info:raise ValueError('Dedicated local rootless Engine required')
    project='factory-test-volumes-'+uuid.uuid4().hex[:8];deployment=str(uuid.uuid4())
    parent=ROOT/'factory/local/factory-test';parent.mkdir(mode=0o700,parents=True,exist_ok=True)
    root=Path(tempfile.mkdtemp(prefix='compose-volumes-',dir=parent));root.chmod(0o700)
    for name,value in [('orchestrator','synthetic-orchestrator-'+'a'*48),('git','synthetic-git-'+'b'*48),('auth',json.dumps({'auth_mode':'chatgpt','tokens':{'access_token':'synthetic-access-token','account_id':'synthetic-account'}}))]:
        path=root/name;path.write_text(value);path.chmod(0o600)
    pool=root/'workspaces';pool.mkdir(mode=0o700)
    (pool/'.deployment.json').write_text(json.dumps({'deployment_id':deployment,'slots':{'slot-0001':{}}}))
    owner=root/'owner.env';owner.write_text('\n'.join(k+'='+v for k,v in {'FACTORY_GITHUB_ORCHESTRATOR_FILE':str(root/'orchestrator'),'FACTORY_GITHUB_GIT_FILE':str(root/'git'),'FACTORY_CHATGPT_AUTH_FILE':str(root/'auth')}.items())+'\n');owner.chmod(0o600)
    # Use an unoccupied loopback editor port; only n8n publishes a host port.
    import socket
    with socket.socket() as sock:sock.bind(('127.0.0.1',0));port=sock.getsockname()[1]
    environment={**os.environ,'COMPOSE_PROJECT_NAME':project,'FACTORY_TASK_ROOT':str(pool),'FACTORY_OWNER_ENV':str(owner),'FACTORY_EDITOR_PORT':str(port),'FACTORY_MAPPED_ROOT':str(root/'mapped')}
    compose=[*D,'compose','--env-file',str(owner),'-p',project,'-f',str(ROOT/'compose.yml')]
    def run(*a,timeout=600):
        with (root/'compose.log').open('a') as log:
            subprocess.run([*compose,*a],cwd=ROOT,env=environment,check=True,stdout=log,stderr=subprocess.STDOUT,timeout=timeout)
    try:
        run('up','-d','--build')
        for _ in range(60):
            c=json.loads(read('inspect',project+'-runner-1'))[0]
            if c['State'].get('Health',{}).get('Status')=='healthy':break
            if c['State']['Status']=='exited':raise ValueError('Runner startup failed')
            time.sleep(1)
        else:raise ValueError('Runner health deadline exceeded')
        volume=json.loads(read('volume','inspect',project+'-settings'))[0];settings=Path(volume['Mountpoint'])
        identity=json.loads((settings/'identity.json').read_bytes())
        code="const fs=require('node:fs');console.log(require('node:crypto').createHash('sha256').update(fs.readFileSync('/home/node/.n8n/config')).digest('hex'))"
        n8n_hash=read('exec',project+'-n8n-1','node','-e',code).strip()
        seed="from factory_runner.config import Config;from factory_runner.ledger import Ledger;c=Config.load('/run/factory/runner.toml');l=Ledger(c.paths['ledger']);l.append_evidence('artifact','compose-fixture',{'synthetic_history':'retained'})"
        read('exec',project+'-runner-1','python','-c',seed)
        # Repeated up and an explicit force-recreate both retain the same stores.
        for flags in ((),('--force-recreate',)):
            run('up','-d','--build',*flags)
            assert json.loads((settings/'identity.json').read_bytes())==identity
            assert read('exec',project+'-n8n-1','node','-e',code).strip()==n8n_hash
            check="from factory_runner.config import Config;from factory_runner.ledger import Ledger;c=Config.load('/run/factory/runner.toml');l=Ledger(c.paths['ledger']);assert l.evidence_history('artifact','compose-fixture')[-1]['body']=={'synthetic_history':'retained'}"
            read('exec',project+'-runner-1','python','-c',check)
        with owner.open('a') as output:
            output.write('FACTORY_CONTROL_TABLE_ID=synthetic_table\nFACTORY_RUNNER_CREDENTIAL_ID=synthetic_runner\nFACTORY_GEMINI_CREDENTIAL_ID=synthetic_gemini\n')
        run('run','--rm','map-workflows')
        run('run','--rm','map-workflows','--check')
        assert len(list((root/'mapped/operational').glob('*.json')))==5
        (root/'evidence.json').write_text(json.dumps({'passed':True,'project':project,'deployment_id':deployment,'keys_preserved':True,'n8n_settings_preserved':True,'runner_history_preserved':True,'provider_calls':0,'ordinary_tasks':0,'native_quota_qualified':False},indent=2))
        print(json.dumps({'passed':True,'receipt':str(root/'evidence.json')}))
    finally:run('down',timeout=120)


if __name__=='__main__':main()
