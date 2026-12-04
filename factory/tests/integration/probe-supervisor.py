"""Short real PID-1 fixtures on the designated rootless daemon.

Synthetic verifier commands only. No account credentials, repository payload,
Engine socket, host namespaces or external network are mounted into fixtures.
This is not the full isolation/quota/1,800-second acceptance suite.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time
import uuid
sys.path.insert(0,str(Path(__file__).resolve().parents[3]))
from factory.executor.registry import Registry
from factory.executor.identity import configuration_hash
from factory.executor.termination import CgroupProbe,LinuxKernelReader

CONTEXT='factory-isolated'
IMAGE='docker.io/library/python@sha256:392307d22300de8b5986851a12d9176dfc0fc073e65bf6523ebd7dcbeb23564e'
DOCKER=['docker','--context',CONTEXT]


def call(args,timeout=10):return subprocess.check_output([*DOCKER,*args],stderr=subprocess.PIPE,timeout=timeout)


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--long-deadline',action='store_true');parser.add_argument('--case',choices=('identity','background','deadline','output','supervisor-death','expired','clock-uncertainty'));options=parser.parse_args()
    if options.long_deadline and options.case:raise ValueError('select full deadline or a fixed short case')
    target=json.loads(call(['context','inspect',CONTEXT]))[0]
    if target['Endpoints']['docker']['Host']!=f'unix:///run/user/{os.getuid()}/docker.sock':raise SystemExit('Unexpected isolated socket')
    info=json.loads(call(['info','--format','{{json .}}']))
    if 'name=rootless' not in info['SecurityOptions'] or str(info['CgroupVersion'])!='2':raise SystemExit('Rootless cgroup-v2 daemon required')
    deployment=str(uuid.uuid4());boot=Path('/proc/sys/kernel/random/boot_id').read_text().strip()
    identity="""import json,os,signal
s={l.split(':',1)[0]:l.split(':',1)[1].strip() for l in open('/proc/self/status') if ':' in l}
d={}
for key,action in [('context_read',lambda:open('/run/factory/job.json').read()),('receipt_write',lambda:open('/run/factory-receipts/forged','w')),('signal_supervisor',lambda:os.kill(1,signal.SIGTERM))]:
 try:action();d[key]=False
 except PermissionError:d[key]=True
print(json.dumps({'uid':os.getuid(),'gid':os.getgid(),'groups':os.getgroups(),'caps':[s[k] for k in ['CapEff','CapPrm','CapInh','CapBnd','CapAmb']],'nnp':s['NoNewPrivs'],'denials':d}),flush=True)
"""
    background="import os,time; p=os.fork(); time.sleep(60) if p==0 else None"
    deadline="import os,signal,time; signal.signal(signal.SIGTERM,signal.SIG_IGN); os.fork(); time.sleep(60)"
    spam="import os\nwhile True: os.write(1,b'x'*65536)"
    killed="import os,time; os.fork(); print('payload-ready',flush=True); time.sleep(60)"
    cases=[('identity',identity,10,0),('background',background,10,125),('deadline',deadline,3,124),('output',spam,10,125),
           ('supervisor-death',killed,10,137),('expired','print(1)',-1,125),('clock-uncertainty',deadline,10,125)]
    if options.case:cases=[item for item in cases if item[0]==options.case]
    if options.long_deadline:cases=[('deadline',deadline.replace('time.sleep(60)','time.sleep(1820)'),1790,124)]
    output=Path('factory/local/factory-test')/('supervisor-probe-'+uuid.uuid4().hex);output.mkdir(mode=0o700,parents=True)
    if output.stat().st_uid!=os.getuid() or output.stat().st_mode&0o077 or any(p.is_symlink() for p in (output,*output.parents)):
        raise SystemExit('Private nonsymlink acceptance receipt directory required')
    for name,code,budget,expected in cases:
        with tempfile.TemporaryDirectory(prefix='factory-supervisor-'+name+'-') as directory:
            root=Path(directory);root.chmod(0o700)
            for folder in ('source','control','receipts'):(root/folder).mkdir(mode=0o700)
            (root/'source').chmod(0o755)
            shutil.copyfile('factory/containers/supervisor.py',root/'source/supervisor.py');(root/'source/supervisor.py').chmod(0o444)
            if name=='clock-uncertainty':
                shutil.copyfile('factory/tests/integration/fixtures/isolation/clock_supervisor.py',root/'source/clock_supervisor.py');(root/'source/clock_supervisor.py').chmod(0o444)
            job=str(uuid.uuid4());ref={'job_id':job,'attempt_id':str(uuid.uuid4()),'deployment_id':deployment,
                'generation':1,'stage':'verification','configuration_hash':'a'*64}
            wall=time.time();mono=time.monotonic()
            context={'version':1,'execution':ref,'deadline':wall+max(0,budget)+10,'stage_deadline':wall+budget,
                'maximum_duration':max(1,budget),'stage_monotonic_deadline':mono+budget,'useful_monotonic_deadline':mono+budget,
                'boot_id':boot,'profile_hash':'b'*64,'output_bytes':8192,'command':['/usr/local/bin/python','-I','-c',code],'environment':{}}
            registry=Registry(root/'observer',deployment,info['ID'],'isolated-probe-session')
            cfg={'image_id':'supervisor-fixture','policy_id':'synthetic-verifier','input_artifact_id':str(uuid.uuid4()),
                 'workspace_id':str(uuid.uuid4()),'context_ref':hashlib.sha256(name.encode()).hexdigest()}
            registration_deadline=wall+max(10,budget)+10
            ref['configuration_hash']=configuration_hash(ref,cfg,registration_deadline)
            job_record=registry.register({'contract_version':1,'execution':ref,'configuration':cfg,'deadline':registration_deadline})
            config=root/'control/job.json';config.write_text(json.dumps(context));config.chmod(0o600)
            container=None;monitor=None;container_name='factory-supervisor-'+name+'-'+uuid.uuid4().hex
            args=['create','--name',container_name,'--network','none','--read-only','--user','0:0','--cap-drop','ALL']
            for cap in ('SETUID','SETGID','SETPCAP','KILL'):args+=['--cap-add',cap]
            args+=['--security-opt','no-new-privileges','--memory','128m','--memory-swap','128m','--cpus','1','--pids-limit','64','--restart','no',
                '--log-driver','json-file','--log-opt','max-size=64k','--log-opt','max-file=1',
                '--tmpfs','/tmp:rw,noexec,nosuid,nodev,size=1m',
                '--tmpfs','/home/payload:rw,noexec,nosuid,nodev,size=1m,uid=2000,gid=2000,mode=700',
                '--tmpfs','/workspace:rw,noexec,nosuid,nodev,size=1m,uid=2000,gid=2000,mode=755',
                '--volume',str(root/'source')+':/opt/factory:ro,Z','--volume',str(root/'control')+':/run/factory:ro,Z',
                '--volume',str(root/'receipts')+':/run/factory-receipts:rw,Z',
                '--label','factory.deployment='+deployment,'--label','factory.target=isolated-test','--label','factory.role=supervisor-probe',
                '--entrypoint','/usr/local/bin/python',IMAGE,'-I','/opt/factory/supervisor.py','--context','/run/factory/job.json','--print-receipt']
            if name=='clock-uncertainty':args[args.index('/opt/factory/supervisor.py')]='/opt/factory/clock_supervisor.py'
            try:
                container=call(args).decode().strip()
                job_record=registry.transition(ref['job_id'],'created',container_id=container)
                call(['start',container]);end=time.monotonic()+max(20,budget+15)
                if name!='expired':
                    live=json.loads(call(['inspect',container]))[0]
                    if not live['State']['Running']:raise RuntimeError('supervisor did not wait for namespace capture')
                    monitor=CgroupProbe(registry,reader=LinuxKernelReader('/proc','/sys/fs/cgroup'))
                    monitor.capture(job_record,{'id':container,'execution':ref,'running':True,'raw':live})
                    ack=root/'control/start.json';ack.write_text(json.dumps({'execution':ref,'container_id':container}));ack.chmod(0o600)
                if name=='supervisor-death':
                    until=time.monotonic()+3
                    while not (root/'receipts/payload.log').exists() or b'payload-ready' not in (root/'receipts/payload.log').read_bytes():
                        if time.monotonic()>until:raise RuntimeError('synthetic payload readiness missing')
                        time.sleep(.02)
                    call(['kill','--signal','KILL',container])
                while True:
                    inspected=json.loads(call(['inspect',container]))[0]
                    if not inspected['State']['Running']:break
                    if time.monotonic()>=end:raise RuntimeError('short supervisor fixture exceeded bound')
                    time.sleep(2 if options.long_deadline else .05)
                status=inspected['State']['ExitCode'];receipt_path=root/'receipts/supervisor.json'
                if status!=expected:
                    logs=call(['logs',container]).decode(errors='replace')
                    # Only this known synthetic supervisor's static failure/log
                    # categories are public, never payload text or full logs.
                    raise RuntimeError(name+' unexpected exit '+str(status)+'; protected_failure='+str('Protected supervisor failed closed' in logs))
                independent=None
                if monitor:
                    until=time.monotonic()+1
                    terminal={'id':container,'execution':ref,'running':False,'raw':inspected}
                    while independent is None and time.monotonic()<until:
                        independent=monitor.terminated(job_record,terminal)
                        if independent is None:time.sleep(.01)
                if name=='expired':
                    if receipt_path.exists() or (root/'receipts/started.json').exists():raise RuntimeError('expired context gained a fresh budget')
                elif name=='supervisor-death':
                    if receipt_path.exists():raise RuntimeError('SIGKILL produced a fabricated supervisor receipt')
                    if independent is None:raise RuntimeError('independent full-hierarchy termination not observed; ownership must remain held')
                else:
                    receipt=json.loads(receipt_path.read_text())
                    if receipt['job_id']!=job or receipt['exit_code']!=expected or not receipt['descendants_terminated'] or inspected['State']['Pid']!=0:
                        raise RuntimeError('supervisor receipt/termination mismatch')
                    if name=='clock-uncertainty' and receipt.get('reason')!='clock_uncertainty':raise RuntimeError('trusted clock seam did not cause fail-stop')
                    if name=='deadline' and receipt['payload_stopped_at_monotonic']>context['stage_monotonic_deadline']:
                        raise RuntimeError('cleanup reserve became additional useful execution')
                    data=(root/'receipts/payload.log').read_bytes()
                    if hashlib.sha256(data).hexdigest()!=receipt['output_sha256'] or len(data)>8192:raise RuntimeError('protected output cap/hash mismatch')
                    if name=='identity':
                        value=json.loads(data)
                        if (value['uid']!=2000 or value['gid']!=2000 or value['groups'] or value['nnp']!='1' or
                            any(int(c,16) for c in value['caps']) or not all(value['denials'].values())):raise RuntimeError('payload identity boundary failed')
                saved=output/name;saved.mkdir(mode=0o700)
                for receipt in (root/'receipts').iterdir():
                    if receipt.is_file():shutil.copyfile(receipt,saved/receipt.name);(saved/receipt.name).chmod(0o600)
                evidence={'fixture':name,'exit_code':status,'source_sha256':hashlib.sha256(Path('factory/containers/supervisor.py').read_bytes()).hexdigest(),
                    'image':IMAGE,'independent_termination':independent,'trusted_clock_seam':name=='clock-uncertainty'}
                if name=='clock-uncertainty':evidence['clock_seam_sha256']=hashlib.sha256(Path('factory/tests/integration/fixtures/isolation/clock_supervisor.py').read_bytes()).hexdigest()
                if monitor:
                    evidence['capture']=monitor._history('namespace_capture',job)
                    evidence['termination']=monitor._history('namespace_termination',job)
                (saved/'evidence.json').write_text(json.dumps(evidence));(saved/'evidence.json').chmod(0o600)
                print(json.dumps({'fixture':name,'exit_code':status,'passed':True,'independent_termination':independent is not None,
                    'rootless_context':CONTEXT,'budget_seconds':budget,'full_isolation_tested':False,'private_receipts':str(saved)}),flush=True)
            finally:
                if monitor:monitor.close()
                # Exact generated ID plus immutable labels, never a broad prune.
                try:
                    candidate=json.loads(call(['inspect',container or container_name]))[0]
                    labels=candidate['Config'].get('Labels',{})
                    if labels.get('factory.deployment')!=deployment or labels.get('factory.role')!='supervisor-probe':raise RuntimeError('fixture cleanup identity mismatch')
                    call(['rm','--force',candidate['Id']])
                except subprocess.CalledProcessError:
                    if container is not None:raise


if __name__=='__main__':main()
