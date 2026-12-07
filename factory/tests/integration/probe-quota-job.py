"""One fixed synthetic native verifier journey on the owner-provisioned pool.

No provider, GitHub, n8n or ordinary task is used. Production admission stays
closed; a network-none trusted controller injects fixture-only admission for
the reviewed synthetic verifier. Failed/unknown job receipts are never erased.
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
sys.path.insert(0,str(ROOT))
from factory.executor.storage import private_directory,private_json
from factory.executor.registry import Registry
from factory.executor.task_files import import_bundle
from factory.executor.daemon_identity import capture
import tempfile

DEPLOYMENT='2b21b576-0dde-45ce-8c37-544a327432c3'
DOCKER=['docker','--context','factory-isolated']


def call(args,timeout=20):return subprocess.check_output([*DOCKER,*args],stderr=subprocess.PIPE,timeout=timeout)
def write(path,value):path.write_text(json.dumps(value,indent=2));path.chmod(0o600)


def readback(root,info):
    root=private_directory(root)
    if root.parent!=ROOT/'factory/local/factory-test' or not root.name.startswith('quota-job-'):
        raise ValueError('exact retained fixture directory required')
    config=private_json(root/'config/executor.json')
    if config['deployment_id']!=DEPLOYMENT or config['daemon_id']!=info['ID']:raise ValueError('retained deployment mismatch')
    registry=Registry(root/'state',DEPLOYMENT,info['ID'],config['daemon_session'])
    jobs=registry.all()
    if len(jobs)!=1:raise ValueError('one exact retained fixture job required')
    job=jobs[0];ref=job['execution']
    if job['state']!='stopped' or job.get('output_hold') or job['stopped_proof']['inspection']['exit_code']!=0:
        raise ValueError('positive stopped readback unavailable')
    artifact=registry.artifact(job['result']['output_artifact_id'],ref)
    receipt={k:artifact['metadata'][k] for k in ('manifest','bundle_sha256','byte_count','file_count')}
    content=registry.content(artifact['metadata']['artifact_id'],ref)
    with tempfile.TemporaryDirectory() as folder:
        snapshot=Path(folder)/'snapshot';import_bundle(content,receipt,snapshot)
        events=json.loads((snapshot/'report/results.json').read_text())['events']
        if len(events)!=7 or any(e['outcome']!='passed' for e in events):raise ValueError('retained boundary tests did not all pass')
        if (snapshot/'task/test_boundary.py').read_bytes()!=(root/'probe/verifier_boundary.py').read_bytes():raise ValueError('synthetic source changed')
        if (snapshot/'task/allowed-edit.txt').read_text()!='synthetic task edit\n':raise ValueError('retained task edit mismatch')
    evidence={'fixture':'quota-backed-native-verifier','passed':True,'tests':7,'execution':ref,
        'stopped_proof':job['stopped_proof'],'bundle_sha256':receipt['bundle_sha256'],
        'readback_recovery':True,'new_launches':0,'full_isolation_tested':False,
        'source_sha256':hashlib.sha256((root/'probe/verifier_boundary.py').read_bytes()).hexdigest()}
    target=root/'readback-evidence.json'
    if target.exists() and json.loads(target.read_text())!=evidence:raise ValueError('immutable retained readback conflict')
    write(target,evidence)
    print(json.dumps({'passed':True,'fixture':evidence['fixture'],'tests':7,'new_launches':0,
        'private_receipts':str(root.relative_to(ROOT))}))


def main():
    global DEPLOYMENT
    parser=argparse.ArgumentParser();parser.add_argument('--storage-root',required=True)
    parser.add_argument('--deployment',default=DEPLOYMENT,help='Exact owner-provisioned isolated deployment UUID')
    parser.add_argument('--image-prefix',default='factory',help='Built image prefix, e.g. factory-test-volumes-abc12345')
    parser.add_argument('--case',choices=('boundary','local-boundary','oom','shutdown','agent','supervisor-death','controller-loss','agent-boundary'),default='boundary')
    parser.add_argument('--stage',choices=('agent','verification'),help='fixed resource probes only; defaults to verification')
    parser.add_argument('--live',action='store_true',help='allow the fixed synthetic agent to use existing ChatGPT sign-in')
    parser.add_argument('--readback',type=Path);parser.add_argument('--issue-native-receipts',action='store_true');args=parser.parse_args()
    if str(uuid.UUID(args.deployment))!=args.deployment:raise ValueError('canonical deployment UUID required')
    import re
    if not re.fullmatch(r'factory(?:-test-[a-z0-9-]+)?',args.image_prefix):raise ValueError('isolated image prefix required')
    DEPLOYMENT=args.deployment
    expected_pool=Path('/var/lib')/('factory-isolated-quota-'+DEPLOYMENT)/'workspaces'
    if Path(args.storage_root)!=expected_pool:raise ValueError('separate isolated quota pool required; operational storage is not a test target')
    if args.stage is not None and (args.case not in ('boundary','oom','shutdown','controller-loss','supervisor-death') or args.issue_native_receipts or args.readback):raise ValueError('stage override is restricted to fixed resource fixtures')
    resource_agent=args.stage=='agent'
    agent_stack=args.case in ('agent','agent-boundary') or resource_agent
    if args.case=='agent-boundary' and not args.issue_native_receipts:raise ValueError('agent boundary requires protected receipt validation')
    if args.issue_native_receipts and (args.case not in ('boundary','local-boundary','agent','agent-boundary') or args.readback):raise ValueError('native receipt issuance requires the fixed live verifier probe')
    storage=private_directory(args.storage_root);marker=private_json(storage/'.deployment.json')
    if marker.get('deployment_id')!=DEPLOYMENT:raise ValueError('explicit owner-provisioned test deployment required')
    target=json.loads(call(['context','inspect','factory-isolated']))[0]
    socket=f'/run/user/{os.getuid()}/docker.sock'
    if target['Endpoints']['docker']['Host']!='unix://'+socket:raise ValueError('isolated endpoint mismatch')
    info=json.loads(call(['info','--format','{{json .}}']))
    if 'name=rootless' not in info['SecurityOptions'] or str(info['CgroupVersion'])!='2' or info['LiveRestoreEnabled']:
        raise ValueError('prepared rootless cgroup-v2 target required')
    if args.readback:return readback(args.readback.absolute(),info)
    if (args.case=='agent')!=args.live:raise ValueError('only the fixed agent case accepts/requires explicit --live')
    if call(['ps','-aq','--filter','label=factory.deployment='+DEPLOYMENT]).strip():
        raise ValueError('retained test jobs require exact recovery before another fixture')
    images={role:json.loads(call(['image','inspect',args.image_prefix+'-'+role+(':factory-dev' if args.image_prefix=='factory' else ':local')]))[0]['RepoDigests'][0]
        for role in ('runner','verifier',*(['agent','gateway'] if agent_stack else []))}
    root=ROOT/'factory/local/factory-test'/('quota-job-'+uuid.uuid4().hex);root.mkdir(mode=0o700)
    for name in ('config','state','capabilities','probe','evidence'):(root/name).mkdir(mode=0o700)
    for name in ('tokens','revoked'):(root/'capabilities'/name).mkdir(mode=0o700)
    for name in ('executor_driver.py','verifier_boundary.py'):
        source=ROOT/'factory/tests/integration/fixtures/isolation'/name
        (root/'probe'/name).write_bytes(source.read_bytes())
    write(root/'probe/selection.json',{'case':args.case,'issue_native_receipts':args.issue_native_receipts,'probe_stage':args.stage})
    if args.case=='oom':
        (root/'probe/verifier_boundary.py').write_text('''import time,unittest
class SyntheticOOM(unittest.TestCase):
 def test_oom(self):
  time.sleep(2)
  blocks=[]
  while True:
   block=bytearray(1024*1024);block[::4096]=b'x'*256;blocks.append(block)
''')
    elif args.case in ('shutdown','supervisor-death','controller-loss'):
        (root/'probe/verifier_boundary.py').write_text('''import os,time,unittest
class SyntheticShutdown(unittest.TestCase):
 def test_background(self):
  os.fork();print('cancel-ready',flush=True);time.sleep(60)
''')
    if resource_agent:
        (root/'probe/native_harness.py').write_bytes((ROOT/'factory/verification/harness.py').read_bytes())
        if args.case=='boundary':
            path=root/'probe/verifier_boundary.py'
            source=path.read_text()
            if '["lo"]' not in source:raise ValueError('reviewed verifier interface assertion missing')
            path.write_text(source.replace('["lo"]','["eth0", "lo"]'))
    (root/'probe/private-canary').write_text('known controller-only synthetic canary')
    suite={'argv':['/usr/local/bin/python','-I','/opt/factory/harness.py','--start-directory','/workspace','--report','/output/results.json'],
        'cwd':'.','image':images['verifier'],'environment':{}}
    write(root/'probe/suite.json',suite)
    marker=capture(socket,info['ID']);session=marker['daemon_session']
    write(root/'config/session.json',marker)
    profile={'image':images['verifier'],'stage':'verification','policy_id':'boundary','cpu':.5,'memory_mb':64 if args.case=='oom' else 128,'pids':32,
        'scratch_bytes':1048576,'output_bytes':1048576,'task_bytes':67108864}
    config={'version':1,'deployment_id':DEPLOYMENT,'daemon_id':info['ID'],'daemon_session':session,
        'session_file':'/run/factory/session.json','engine_socket':'/run/engine.sock','state_root':'/state',
        'storage_root':str(storage),'capability_root':'/capabilities',
        'gateway_container_id':'a'*64,'gateway_port':8080,'admission_enabled':True,
        'profiles':{'verifier.boundary':profile},'launch_policies':{'boundary':{'stage':'verification','image_id':'verifier',
            'context_match':{'policy_hash':'a'*64,'suite':suite},'command':suite['argv'],'cwd':'/workspace','environment':{}}}}
    if args.issue_native_receipts:
        (root/'native-receipts').mkdir(mode=0o700)
        config.update(preflight_file='/state/readiness.json',preflight_receipt_root='/native-receipts')
    write(root/'config/executor.json',config)
    name='factory-quota-controller-'+uuid.uuid4().hex;controller=None;gateway=None;canaries=[]
    def jobs():
        db=root/'state/registry.sqlite3'
        if not db.exists():return []
        with sqlite3.connect(db) as connection:return [json.loads(row[0]) for row in connection.execute('SELECT body FROM jobs')]
    try:
        if agent_stack:
            from factory.gateway.config import Credentials
            (root/'probe/agent-result.schema.json').write_bytes((ROOT/'factory/runner/schemas/agent-result.json').read_bytes())
            auth=Path.home()/'.codex/auth.json'
            if args.case=='agent':Credentials.load(auth) # No auth fallback for actual model use.
            private=root/'gateway-private';private.mkdir(mode=0o700)
            (private/'auth.json').write_bytes(auth.read_bytes() if args.case=='agent' else json.dumps({'auth_mode':'chatgpt','tokens':{'access_token':'synthetic-unused','account_id':'synthetic-account'}}).encode());(private/'auth.json').chmod(0o600)
            (root/'gateway-audit').mkdir(mode=0o700)
            (private/'gateway.toml').write_text('deployment_id = '+json.dumps(DEPLOYMENT)+'\nregistry_path = "/var/lib/factory-capabilities"\nauth_path = "/run/factory/auth.json"\naudit_root = "/var/lib/factory-gateway-audit"\n')
            (private/'gateway.toml').chmod(0o600)
            gateway=call(['run','-d','--network','bridge','--read-only','--cap-drop','ALL','--security-opt','no-new-privileges',
                '--memory','128m','--pids-limit','64','--label','factory.control-deployment='+DEPLOYMENT,
                '--label','factory.role=model-gateway','--label','factory.target=isolated-test',
                '-v',str(private)+':/run/factory:ro,Z','-v',str(root/'capabilities')+':/var/lib/factory-capabilities:ro,z',
                '-v',str(root/'gateway-audit')+':/var/lib/factory-gateway-audit:rw,z',images['gateway']]).decode().strip()
            import time
            until=time.monotonic()+10
            while True:
                healthy=subprocess.run([*DOCKER,'exec',gateway,'python','-m','factory.gateway','--health-check'],
                    stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,timeout=4).returncode==0
                if healthy:break
                if time.monotonic()>until:raise ValueError('trusted test gateway health unavailable')
                time.sleep(.1)
            model={'model':'gpt-6.1-sol','reasoning_effort':'low','auth_mode':'chatgpt'}
            profile.update(image=images['agent'],stage='agent',memory_mb=64 if args.case=='oom' else 256,pids=128,scratch_bytes=16*1024*1024)
            config['gateway_container_id']=gateway
            config.update(gateway_audit_root='/gateway-audit',gateway_image=json.loads(call(['image','inspect',images['gateway']]))[0]['Id'])
            config['launch_policies']['boundary'].update(stage='agent',command=[],
                context_match={'policy_hash':'a'*64,'coding_model':model})
            write(root/'config/executor.json',config)
        if args.case=='agent-boundary':
            from factory.executor.native_agent_controls import server
            label=['--label','factory.control-deployment='+DEPLOYMENT,'--label','factory.target=isolated-test']
            port=49000+int(uuid.uuid4().hex[:4],16)%1000;controls={}
            call(['exec','-d',gateway,'python','-I','-c',server('gateway-port')])
            for role in ('control-peer','other-job','host'):
                cid=call(['run','-d','--network','host' if role=='host' else 'bridge','--read-only','--cap-drop','ALL',
                    '--security-opt','no-new-privileges','--memory','64m','--pids-limit','32',*label,'--label','factory.canary='+role,
                    '--entrypoint','/usr/local/bin/python',images['agent'],'-I','-c',server(role,port if role=='host' else 0)]).decode().strip()
                canaries.append(cid);controls[role]=cid
            write(root/'probe/selection.json',{'case':args.case,'issue_native_receipts':args.issue_native_receipts,
                'canaries':controls,'host_port':port})
        argv=['create','--name',name,'--network','none','--read-only','--cap-drop','ALL','--cap-add','CHOWN',
            '--security-opt','no-new-privileges','--security-opt','label=disable','--cgroupns','host',
            '--memory','256m','--pids-limit','128','--tmpfs','/tmp:rw,nosuid,nodev,size=16m',
            '--label','factory.control-deployment='+DEPLOYMENT,'--label','factory.target=isolated-test',
            '--label','factory.role=quota-probe-controller','--entrypoint','/usr/local/bin/python']
        for source,target,mode in ((root/'config','/run/factory','ro'),(root/'state','/state','rw'),
                (root/'capabilities','/capabilities','rw'),(root/'probe','/probe','ro'),(root/'evidence','/evidence','rw'),
                (storage,str(storage),'rw'),(socket,'/run/engine.sock','rw'),('/proc','/host/proc','ro'),('/sys/fs/cgroup','/host/cgroup','ro')):
            argv+=['-v',str(source)+':'+target+':'+mode]
        if agent_stack:argv+=['-v',str(root/'gateway-audit')+':/gateway-audit:ro']
        if args.issue_native_receipts:argv+=['-v',str(root/'native-receipts')+':/native-receipts:rw']
        controller=call([*argv,images['runner'],'/probe/executor_driver.py']).decode().strip()
        call(['start',controller])
        if args.case=='controller-loss':
            import time
            from factory.executor.registry import Registry
            from factory.executor.termination import CgroupProbe,LinuxKernelReader
            until=time.monotonic()+35
            while not (root/'evidence/live-job.json').exists():
                if time.monotonic()>until:raise ValueError('live interrupted fixture unavailable')
                time.sleep(.1)
            registry=Registry(root/'state',DEPLOYMENT,info['ID'],session)
            job=registry.all()[0];ref=job['execution'];id=job['container_id']
            live=json.loads(call(['inspect',id]))[0]
            monitor=CgroupProbe(registry,reader=LinuxKernelReader('/proc','/sys/fs/cgroup'))
            try:
                monitor.capture(job,{'id':id,'execution':ref,'running':True,'raw':live})
                observed=json.loads(call(['inspect',controller]))[0]
                if observed['Config']['Labels'].get('factory.control-deployment')!=DEPLOYMENT:raise ValueError('foreign controller refused')
                call(['kill','--signal','KILL',controller]);call(['wait',controller])
                write(root/'lost-controller-inspection.json',json.loads(call(['inspect',controller]))[0])
                until=time.monotonic()+65
                while True:
                    terminal=json.loads(call(['inspect',id]))[0]
                    if not terminal['State']['Running']:break
                    if time.monotonic()>until:raise ValueError('independent supervisor deadline failed')
                    time.sleep(.2)
                until=time.monotonic()+2;proof=None
                while proof is None and time.monotonic()<until:
                    proof=monitor.terminated(job,{'id':id,'execution':ref,'running':False,'raw':terminal})
                    if proof is None:time.sleep(.02)
                if proof is None:raise ValueError('independent observer lacks full termination proof')
                call(['rm',controller]);controller=None
                write(root/'probe/selection.json',{'case':args.case,'recover':True})
                argv[2]='factory-quota-recovery-'+uuid.uuid4().hex
                controller=call([*argv,images['runner'],'/probe/executor_driver.py']).decode().strip()
                call(['start',controller])
            finally:monitor.close()
        result=call(['wait',controller],timeout=205 if args.case=='agent' else 140).decode().strip()
        write(root/'controller-inspection.json',json.loads(call(['inspect',controller]))[0])
        if result!='0':
            logs=subprocess.run([*DOCKER,'logs',controller],stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=10)
            (root/'controller-failure.txt').write_bytes(logs.stdout)
            raise ValueError('native quota job failed; retained private receipts: '+str(root.relative_to(ROOT)))
        evidence=json.loads((root/'evidence/result.json').read_text())
        if evidence.get('passed') is not True:raise ValueError('positive fixed-job evidence required')
        if args.issue_native_receipts:
            # Exercise the actual owner-only collector against this same stopped
            # job before exact container retention cleanup. No job is rerun.
            config['admission_enabled']=False;write(root/'config/executor.json',config)
            before=jobs();id=before[0]['execution']['job_id'];cli_argv=list(argv)
            cli_argv[2]='factory-native-issuer-cli-'+uuid.uuid4().hex
            collector=call([*cli_argv,images['runner'],'-m','factory.executor','--collect-native-model' if args.case=='agent' else '--collect-native-agent-network' if args.case=='agent-boundary' else '--collect-native-verifier',id]).decode().strip()
            try:
                call(['start',collector]);status=call(['wait',collector],timeout=30).decode().strip()
                logs=subprocess.run([*DOCKER,'logs',collector],stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=10)
                (root/'native-collector.log').write_bytes(logs.stdout)
                if status!='0':raise ValueError('native collector CLI failed; private diagnostics retained')
                collected=json.loads(logs.stdout)
                if len(collected['issued_checks'])!=(2 if args.case=='agent' else 3 if args.case=='agent-boundary' else 6) or collected['admission_opened'] is not False or jobs()!=before:
                    raise ValueError('native collector changed execution ownership or failed to preserve checks')
                evidence['native_collector_cli_readback']=True
                evidence['new_collector_job_launches']=0
            finally:
                raw=json.loads(call(['inspect',collector]))[0]
                if raw['Config']['Labels'].get('factory.control-deployment')!=DEPLOYMENT or raw['State']['Running']:
                    raise ValueError('foreign or live collector cleanup refused')
                call(['rm',collector])
        if args.case=='agent':
            # The plaintext task capability is never printed or put in argv.
            # Only a readback denial is accepted; no post-stop upstream call.
            job=jobs()[0];workspace=storage/DEPLOYMENT/job['registration']['configuration']['workspace_id']
            protected=private_json(workspace/'control/job.json')
            token=protected['environment']['FACTORY_JOB_CAPABILITY']
            probe="""import json,sys,urllib.request,urllib.error
token=json.load(sys.stdin)['token']
request=urllib.request.Request('http://127.0.0.1:8080/v1/responses',data=b'{}',headers={'Authorization':'Bearer '+token,'Content-Type':'application/json'})
try:urllib.request.urlopen(request,timeout=2);raise SystemExit(2)
except urllib.error.HTTPError as error:
 print(error.code);raise SystemExit(0 if error.code in (401,403) else 3)
"""
            denied=subprocess.run([*DOCKER,'exec','-i',gateway,'python','-c',probe],input=json.dumps({'token':token}).encode(),
                stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,timeout=5)
            if denied.returncode:raise ValueError('stopped job capability not denied')
            evidence['stopped_capability_denied']=True
        write(root/'evidence.json',{'fixture':'quota-backed-native-verifier','passed':True,'deployment_id':DEPLOYMENT,
            'daemon_id':info['ID'],'images':images,'source_hashes':{name:hashlib.sha256((root/'probe'/name).read_bytes()).hexdigest()
                for name in ('executor_driver.py','verifier_boundary.py')},'result':evidence,
            'fixture_delta':'fixed trusted in-process controller admission only; no ordinary API/task admission',
            'full_isolation_tested':False})
        print(json.dumps({'passed':True,'fixture':'quota-backed-native-verifier','case':args.case,'stage':args.stage or ('agent' if args.case in ('agent','agent-boundary') else 'verification'),
            'tests':7 if args.case in ('boundary','local-boundary') else 0,'private_receipts':str(root.relative_to(ROOT))}))
    finally:
        for cid in canaries:
            raw=json.loads(call(['inspect',cid]))[0]
            if raw['Config']['Labels'].get('factory.control-deployment')!=DEPLOYMENT or raw['Config']['Labels'].get('factory.canary') not in ('control-peer','other-job','host'):raise ValueError('foreign canary cleanup refused')
            call(['rm','-f',cid])
        for job in jobs():
            id=job.get('container_id')
            if not id:continue
            raw=json.loads(call(['inspect',id]))[0];labels=raw['Config']['Labels'];ref=job['execution']
            if (raw['Id']!=id or labels.get('factory.deployment')!=DEPLOYMENT or
                labels.get('factory.job')!=ref['job_id'] or labels.get('factory.configuration_hash')!=ref['configuration_hash']):
                raise ValueError('foreign job cleanup refused')
            if raw['State']['Running']:call(['stop','-t','1',id])
            if job['state']=='stopped' and job.get('stopped_proof'):call(['rm',id])
            elif raw['State']['Status']=='created':call(['rm',id])  # Positive never-started fixture only.
        if controller:
            raw=json.loads(call(['inspect',controller]))[0]
            if raw['Config']['Labels'].get('factory.control-deployment')!=DEPLOYMENT:raise ValueError('foreign controller cleanup refused')
            if raw['State']['Running']:call(['stop','-t','1',controller])
            call(['rm',controller])
        if gateway:
            raw=json.loads(call(['inspect',gateway]))[0]
            if raw['Config']['Labels'].get('factory.control-deployment')!=DEPLOYMENT:raise ValueError('foreign gateway cleanup refused')
            call(['stop','-t','1',gateway]);call(['rm',gateway])
        # Authentication is copied solely for this trusted gateway lifetime;
        # retain test receipts, not an unnecessary reusable provider secret.
        (root/'gateway-private/auth.json').unlink(missing_ok=True)
        # Networks are removed only after exact stopped job receipts and empty
        # endpoints, never merely by a name prefix or a failed inspection.
        for job in jobs():
            if job['state']!='stopped' or not job.get('stopped_proof'):continue
            with sqlite3.connect(root/'state/registry.sqlite3') as connection:
                rows=connection.execute("SELECT body FROM events WHERE kind='network_ready' AND identity=?",(job['execution']['job_id'],)).fetchall()
            if not rows:continue
            network=json.loads(rows[-1][0]);raw=json.loads(call(['network','inspect',network['id']]))[0]
            if raw['Labels'].get('factory.job')!=job['execution']['job_id'] or raw['Containers']:raise ValueError('foreign/live network cleanup refused')
            call(['network','rm',network['id']])


if __name__=='__main__':main()
