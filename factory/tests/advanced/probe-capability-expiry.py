"""Native pinned gateway expiry/revocation; network-none, synthetic auth only."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import time
import uuid
ROOT=Path(__file__).resolve().parents[3];sys.path.insert(0,str(ROOT))
from factory.executor.capabilities import CapabilityStore

D=['docker','--context','factory-isolated']
def call(args,timeout=15):return subprocess.check_output(D+args,stderr=subprocess.PIPE,timeout=timeout)
def write(path,value):path.write_text(json.dumps(value,indent=2));path.chmod(0o600)


def main():
    context=json.loads(call(['context','inspect','factory-isolated']))[0];info=json.loads(call(['info','--format','{{json .}}']))
    if context['Endpoints']['docker']['Host']!=f'unix:///run/user/{os.getuid()}/docker.sock' or 'name=rootless' not in info['SecurityOptions']:raise ValueError('designated rootless target required')
    pin=json.loads((ROOT/'factory/containers/versions.json').read_bytes())['built_images']['gateway']
    if json.loads(call(['image','inspect',pin['reference']]))[0]['Id']!=pin['image_id']:raise ValueError('pinned gateway image required')
    root=ROOT/'factory/local/advanced-test'/('gateway-capability-probe-'+uuid.uuid4().hex);root.mkdir(mode=0o700)
    private=root/'private';private.mkdir(mode=0o700);deployment=str(uuid.uuid4());store=CapabilityStore(root/'registry',deployment)
    write(private/'auth.json',{'auth_mode':'chatgpt','tokens':{'access_token':'synthetic-never-sent','account_id':'synthetic-only'}})
    path=private/'gateway.toml';path.write_text('deployment_id = '+json.dumps(deployment)+'\nregistry_path = "/registry"\nauth_path = "/run/factory/auth.json"\n');path.chmod(0o600)
    gateway=None
    probe="""import json,sys,urllib.request,urllib.error
value=json.load(sys.stdin)
body={'model':'gpt-6.1-sol','reasoning':{'effort':'low'},'input':'Native credential-free expiry test','stream':True,'store':False}
request=urllib.request.Request('http://127.0.0.1:8080/v1/responses',data=json.dumps(body).encode(),headers={'Authorization':'Bearer '+value['token'],'Content-Type':'application/json'})
try:
 response=urllib.request.urlopen(request,timeout=6);print(response.status);response.close()
except urllib.error.HTTPError as error:print(error.code)
"""
    def request(token):
        result=subprocess.run(D+['exec','-i','--user','2000:2000',gateway,'python','-I','-c',probe],input=json.dumps({'token':token}).encode(),stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=8)
        if result.returncode:raise ValueError('bounded native gateway request failed')
        return int(result.stdout)
    def issue(seconds):
        ref={'deployment_id':deployment,'attempt_id':str(uuid.uuid4()),'job_id':str(uuid.uuid4()),'generation':1,'stage':'agent','configuration_hash':'a'*64}
        deadline=time.time()+seconds
        return ref,deadline,store.issue(ref,deadline=deadline,model='gpt-6.1-sol',reasoning_effort='low')
    try:
        gateway=call(['run','-d','--network','none','--read-only','--cap-drop','ALL','--security-opt','no-new-privileges','--memory','128m','--pids-limit','64',
            '--label','factory.target=isolated-test','--label','factory.control-deployment='+deployment,'--label','factory.role=model-gateway',
            '-v',str(private)+':/run/factory:ro,Z','-v',str(root/'registry')+':/registry:ro,z',pin['reference']]).decode().strip()
        end=time.monotonic()+10
        while subprocess.run(D+['exec',gateway,'python','-m','factory.gateway','--health-check'],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,timeout=3).returncode:
            if time.monotonic()>end:raise ValueError('gateway health deadline')
            time.sleep(.1)
        ref,deadline,token=issue(8)
        if request(token)!=502 or time.time()>=deadline:raise ValueError('live capability positive control failed')
        time.sleep(max(0,deadline-time.time()+.1))
        if request(token)!=403:raise ValueError('actual expired capability was not denied')
        expired_at=time.time()
        ref,revocation_deadline,token=issue(20)
        if request(token)!=502:raise ValueError('live revocation positive control failed')
        store.revoke(ref['job_id'])
        if request(token)!=403 or time.time()>=revocation_deadline:raise ValueError('revocation did not deny a still-unexpired capability')
        write(root/'evidence.json',{'passed':True,'fixture':'native-gateway-capability-expiry','image':pin,'deployment_id':deployment,
            'daemon_id':info['ID'],'active_valid_request_status':502,'expired_valid_request_status':403,'revoked_unexpired_request_status':403,
            'expiry_deadline':deadline,'expired_observed_at':expired_at,'revoked_observed_before_deadline':True,
            'source_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),'network':'none','provider_credentials_used':False,
            'fixture_delta':'active valid request reaches unavailable network-none transport; expired/revoked identical request is rejected before transport'})
        print(json.dumps({'passed':True,'private_receipts':str(root.relative_to(ROOT)),'provider_calls':0}))
    finally:
        if gateway:
            raw=json.loads(call(['inspect',gateway]))[0]
            if raw['Config']['Labels'].get('factory.control-deployment')!=deployment:raise ValueError('foreign gateway cleanup refused')
            call(['rm','-f',gateway])


if __name__=='__main__':main()
