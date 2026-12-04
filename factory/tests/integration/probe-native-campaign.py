"""One fixed dual-profile readiness collection; no ordinary tasks or activation.

Uses the same package/directories/daemon/gateway across all three executions.
Returns only proven-stopped reviewed probe slots between stages, retaining raw
proofs and immutable bundles. --live explicitly permits the one model execution.
"""
import argparse
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import time
import uuid
ROOT=Path(__file__).resolve().parents[3];sys.path.insert(0,str(ROOT))
from factory.executor.storage import private_directory,private_json
from factory.executor.daemon_identity import capture
from factory.executor.native_agent_controls import server
from factory.gateway.config import Credentials

spec=importlib.util.spec_from_file_location('quota_probe',Path(__file__).with_name('probe-quota-job.py'))
fixture=importlib.util.module_from_spec(spec);spec.loader.exec_module(fixture)
call=fixture.call;write=fixture.write;DEPLOYMENT=fixture.DEPLOYMENT;DOCKER=fixture.DOCKER


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--storage-root',required=True);parser.add_argument('--live',action='store_true');args=parser.parse_args()
    if not args.live:raise ValueError('fixed model compatibility probe requires explicit --live')
    storage=private_directory(args.storage_root)
    if private_json(storage/'.deployment.json').get('deployment_id')!=DEPLOYMENT:raise ValueError('designated quota pool required')
    socket=f'/run/user/{os.getuid()}/docker.sock'
    context=json.loads(call(['context','inspect','factory-isolated']))[0]
    info=json.loads(call(['info','--format','{{json .}}']))
    if context['Endpoints']['docker']['Host']!='unix://'+socket or 'name=rootless' not in info['SecurityOptions'] or str(info['CgroupVersion'])!='2' or info['LiveRestoreEnabled']:
        raise ValueError('designated rootless cgroup-v2 target required')
    if call(['ps','-aq','--filter','label=factory.deployment='+DEPLOYMENT]).strip():raise ValueError('existing designated jobs must be recovered first')
    versions=json.loads((ROOT/'factory/containers/versions.json').read_text());images={}
    for role in ('executor','agent','verifier','gateway'):
        record=versions['built_images'][role];image=json.loads(call(['image','inspect',record['reference']]))[0]
        if image['Id']!=record['image_id']:raise ValueError('reviewed image pin mismatch')
        images[role]=record['reference']
    auth=Path.home()/'.codex/auth.json';Credentials.load(auth)
    root=ROOT/'factory/local/factory-test'/('quota-job-'+uuid.uuid4().hex);root.mkdir(mode=0o700)
    for name in ('config','state','capabilities','probe','evidence','native-receipts','gateway-audit','gateway-private'):(root/name).mkdir(mode=0o700)
    for name in ('tokens','revoked'):(root/'capabilities'/name).mkdir(mode=0o700)
    for name in ('executor_driver.py','verifier_boundary.py'):
        (root/'probe'/name).write_bytes((ROOT/'factory/tests/integration/fixtures/isolation'/name).read_bytes())
    (root/'probe/agent-result.schema.json').write_bytes((ROOT/'factory/runner/schemas/agent-result.json').read_bytes())
    suite={'argv':['/usr/local/bin/python','-I','/opt/factory/harness.py','--start-directory','/workspace','--report','/output/results.json'],
        'cwd':'.','image':images['verifier'],'environment':{}}
    write(root/'probe/suite.json',suite);write(root/'config/session.json',capture(socket,info['ID']))
    write(root/'config/bearer.json',{'bearer':'synthetic-unused-'+uuid.uuid4().hex})
    private=root/'gateway-private';(private/'auth.json').write_bytes(auth.read_bytes());(private/'auth.json').chmod(0o600)
    (private/'gateway.toml').write_text('deployment_id = '+json.dumps(DEPLOYMENT)+'\nregistry_path = "/var/lib/factory-capabilities"\nauth_path = "/run/factory/auth.json"\naudit_root = "/var/lib/factory-gateway-audit"\n');(private/'gateway.toml').chmod(0o600)
    labels=['--label','factory.control-deployment='+DEPLOYMENT,'--label','factory.target=isolated-test']
    gateway=None;canaries=[];controllers=[];outcomes=[]
    config=None
    def jobs():
        import sqlite3
        path=root/'state/registry.sqlite3'
        if not path.exists():return []
        with sqlite3.connect(path) as connection:return [json.loads(row[0]) for row in connection.execute('SELECT body FROM jobs')]
    def retire_job(job):
        id=job.get('container_id')
        if not id:return
        found=subprocess.run([*DOCKER,'inspect',id],stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,timeout=10)
        if found.returncode:return # Already retained and removed by an earlier phase.
        raw=json.loads(found.stdout)[0];ref=job['execution']
        if (raw['Id']!=id or raw['State']['Running'] or job['state']!='stopped' or job.get('output_hold') or
            raw['Config']['Labels'].get('factory.job')!=ref['job_id'] or raw['Config']['Labels'].get('factory.deployment')!=DEPLOYMENT or
            raw['Config']['Labels'].get('factory.configuration_hash')!=ref['configuration_hash']):raise ValueError('unproven/foreign job cleanup refused')
        write(root/('terminal-'+ref['job_id']+'.json'),raw);call(['rm',id])
        import sqlite3
        with sqlite3.connect(root/'state/registry.sqlite3') as connection:
            row=connection.execute("SELECT body FROM events WHERE kind='network_created' AND identity=? ORDER BY seq DESC LIMIT 1",(ref['job_id'],)).fetchone()
        if row:
            network=json.loads(row[0]);raw=json.loads(call(['network','inspect',network['id']]))[0]
            if raw['Labels'].get('factory.job')!=ref['job_id'] or raw['Labels'].get('factory.deployment')!=DEPLOYMENT:raise ValueError('foreign network retirement refused')
            if set(raw.get('Containers',{}))-{gateway}:raise ValueError('foreign network endpoint')
            if gateway in raw.get('Containers',{}):call(['network','disconnect',network['id'],gateway])
            call(['network','rm',network['id']])
    def controller(command,name):
        argv=['create','--name',name,'--network','none','--read-only','--cap-drop','ALL','--cap-add','CHOWN','--security-opt','no-new-privileges',
            '--security-opt','label=disable','--cgroupns','host','--memory','256m','--pids-limit','128','--tmpfs','/tmp:rw,nosuid,nodev,size=16m',*labels,
            '--label','factory.role=native-campaign-controller','--entrypoint','/usr/local/bin/python']
        for source,target,mode in ((root/'config','/run/factory','ro'),(root/'state','/state','rw'),(root/'capabilities','/capabilities','rw'),
            (root/'probe','/probe','ro'),(root/'evidence','/evidence','rw'),(root/'native-receipts','/native-receipts','rw'),
            (root/'gateway-audit','/gateway-audit','ro'),(storage,str(storage),'rw'),(socket,'/run/engine.sock','rw'),('/proc','/host/proc','ro'),('/sys/fs/cgroup','/host/cgroup','ro')):
            argv+=['-v',str(source)+':'+target+':'+mode]
        id=call([*argv,images['executor'],*command]).decode().strip();controllers.append(id)
        call(['start',id]);status=call(['wait',id],timeout=205).decode().strip()
        logs=subprocess.run([*DOCKER,'logs',id],stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=10)
        (root/(name+'.log')).write_bytes(logs.stdout)
        write(root/(name+'.inspection.json'),json.loads(call(['inspect',id]))[0])
        if status!='0':raise ValueError('native campaign failed; private diagnostics retained at '+str(root.relative_to(ROOT)))
        call(['rm',id]);controllers.remove(id)
        return logs.stdout
    try:
        gateway=call(['run','-d','--network','bridge','--read-only','--cap-drop','ALL','--security-opt','no-new-privileges',
            '--memory','128m','--pids-limit','64',*labels,'--label','factory.role=model-gateway',
            '-v',str(private)+':/run/factory:ro,Z','-v',str(root/'capabilities')+':/var/lib/factory-capabilities:ro,z',
            '-v',str(root/'gateway-audit')+':/var/lib/factory-gateway-audit:rw,z',images['gateway']]).decode().strip()
        end=time.monotonic()+10
        while subprocess.run([*DOCKER,'exec',gateway,'python','-m','factory.gateway','--health-check'],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,timeout=4).returncode:
            if time.monotonic()>end:raise ValueError('native gateway unavailable')
            time.sleep(.1)
        verifier={'image':images['verifier'],'stage':'verification','policy_id':'boundary','cpu':.5,'memory_mb':128,'pids':32,
            'scratch_bytes':1048576,'output_bytes':1048576,'task_bytes':67108864}
        agent={**verifier,'image':images['agent'],'stage':'agent','policy_id':'agent','memory_mb':256,'pids':128,'scratch_bytes':16777216}
        model={'model':'gpt-6.1-sol','reasoning_effort':'low','auth_mode':'chatgpt'}
        config={'version':1,'deployment_id':DEPLOYMENT,'daemon_id':info['ID'],'daemon_session':private_json(root/'config/session.json')['daemon_session'],
            'session_file':'/run/factory/session.json','engine_socket':'/run/engine.sock','state_root':'/state','storage_root':str(storage),
            'capability_root':'/capabilities','bearer_file':'/run/factory/bearer.json','gateway_container_id':gateway,'gateway_port':8080,
            'gateway_image':versions['built_images']['gateway']['image_id'],'gateway_audit_root':'/gateway-audit','admission_enabled':True,
            'preflight_file':'/state/readiness.json','preflight_receipt_root':'/native-receipts','profiles':{'verifier.boundary':verifier,'agent.agent':agent},
            'launch_policies':{'boundary':{'stage':'verification','image_id':'verifier','context_match':{'policy_hash':'a'*64,'suite':suite},
                'command':suite['argv'],'cwd':'/workspace','environment':{}},'agent':{'stage':'agent','image_id':'agent',
                'context_match':{'policy_hash':'a'*64,'coding_model':model},'command':[],'cwd':'/workspace','environment':{}}}}
        write(root/'config/executor.json',config)
        for index,case in enumerate(('boundary','agent','agent-boundary')):
            selection={'case':case,'campaign':True,'issue_native_receipts':True,'resume_native_collection':index>0}
            if case=='agent-boundary':
                port=49000+int(uuid.uuid4().hex[:4],16)%1000;controls={}
                call(['exec','-d',gateway,'python','-I','-c',server('gateway-port')])
                for role in ('control-peer','other-job','host'):
                    id=call(['run','-d','--network','host' if role=='host' else 'bridge','--read-only','--cap-drop','ALL','--security-opt','no-new-privileges',
                        '--memory','64m','--pids-limit','32',*labels,'--label','factory.canary='+role,'--entrypoint','/usr/local/bin/python',
                        images['agent'],'-I','-c',server(role,port if role=='host' else 0)]).decode().strip();canaries.append(id);controls[role]=id
                selection.update(canaries=controls,host_port=port)
            write(root/'probe/selection.json',selection)
            controller(['/probe/executor_driver.py'],'factory-native-campaign-'+uuid.uuid4().hex)
            evidence=json.loads((root/'evidence/result.json').read_text());write(root/('result-'+case+'.json'),evidence);outcomes.append(evidence)
            if not evidence['passed'] or (root/'state/readiness.json').exists():raise ValueError('partial campaign granted readiness')
            for job in jobs():retire_job(job)
            id=evidence['outcomes'][0]['execution']['job_id']
            subprocess.run([sys.executable,str(Path(__file__).with_name('recycle-quota-fixture.py')),'--receipt-directory',str(root),'--job-id',id],
                check=True,stdout=subprocess.DEVNULL,stderr=subprocess.PIPE,timeout=30)
        config['admission_enabled']=False;write(root/'config/executor.json',config)
        result=json.loads(controller(['-m','factory.executor','--seal-native-probes'],'factory-native-seal-'+uuid.uuid4().hex))
        if result.get('readiness_evidence_produced') is not True:raise ValueError('native collection did not seal')
        readback=json.loads(controller(['-c',"import json;from factory.executor.runtime import Runtime,load_config;r=Runtime(load_config('/run/factory/executor.json'));print(json.dumps({'evidence_valid':r.preflight.check(),'ordinary_admission_enabled':r.config['admission_enabled']}));r.close()"],'factory-native-readback-'+uuid.uuid4().hex))
        if readback!={'evidence_valid':True,'ordinary_admission_enabled':False}:raise ValueError('default readiness readback failed')
        evidence=private_json(root/'state/readiness.json')
        if len(evidence['checks'])!=9:raise ValueError('complete native checks required')
        write(root/'evidence.json',{'passed':True,'fixture':'dual-profile-native-readiness','images':images,'result':result,'outcomes':outcomes,
            'checks':sorted(evidence['checks']),'default_preflight_readback':readback,'ordinary_admission_opened':False,'ordinary_jobs':0,'full_isolation_tested':False,
            'source_sha256':{str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in (Path(__file__),ROOT/'factory/tests/integration/fixtures/isolation/executor_driver.py',ROOT/'factory/executor/quota_probe.py',ROOT/'factory/executor/native_agent_probe.py',ROOT/'factory/executor/native_verifier_probe.py')},
            'fixture_delta':'reviewed synthetic probe profiles and fixed in-process admission; not an operational policy package'})
        print(json.dumps({'passed':True,'checks':9,'ordinary_admission_opened':False,'private_receipts':str(root.relative_to(ROOT))}))
    finally:
        for job in jobs():
            if job['state']=='stopped' and not job.get('output_hold'):retire_job(job)
        for id in controllers+canaries+([gateway] if gateway else []):
            raw=json.loads(call(['inspect',id]))[0]
            if raw['Config']['Labels'].get('factory.control-deployment')!=DEPLOYMENT:raise ValueError('foreign control cleanup refused')
            call(['rm','-f',id])
        (private/'auth.json').unlink(missing_ok=True)


if __name__=='__main__':main()
