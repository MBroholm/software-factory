"""One supervised synthetic job across the dedicated rootless daemon restart.

No ordinary task, credentials, quota provisioning or default Docker context.
Refuse any pre-existing container, preserve old registration/deadline and prove
stale-session refusal. A terminal parent alone never clears registry ownership.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import time
import uuid
ROOT=Path(__file__).resolve().parents[3];sys.path.insert(0,str(ROOT))
from factory.executor.daemon_identity import capture,verify
from factory.executor.registry import Registry
from factory.executor.identity import configuration_hash,digest
from factory.executor.storage import private_json
from factory.executor.task_files import export_bundle
D=['docker','--context','factory-isolated']
def call(args,timeout=10):return subprocess.check_output([*D,*args],stderr=subprocess.PIPE,timeout=timeout)
def write(path,value):path.write_text(json.dumps(value,indent=2));path.chmod(0o600)

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--restart',action='store_true');parser.add_argument('--stage',choices=('agent','verification'),default='verification');args=parser.parse_args()
    endpoint=f'/run/user/{os.getuid()}/docker.sock'
    target=json.loads(call(['context','inspect','factory-isolated']))[0];info=json.loads(call(['info','--format','{{json .}}']))
    if target['Endpoints']['docker']['Host']!='unix://'+endpoint or 'name=rootless' not in info['SecurityOptions'] or info['LiveRestoreEnabled']:raise ValueError('designated rootless daemon with live-restore disabled required')
    if call(['ps','-aq']).strip():raise ValueError('dedicated daemon must contain no pre-existing containers')
    marker=capture(endpoint,info['ID']);group=subprocess.check_output(['systemctl','--user','show','docker.service','--property=ControlGroup','--value'],timeout=5).decode().strip()
    if not group.endswith('/docker.service') or ('0::'+group) not in Path('/proc/'+str(marker['process']['pid'])+'/cgroup').read_text().splitlines():raise ValueError('exact endpoint daemon must belong to user docker.service')
    if not args.restart:print(json.dumps({'restart':False,'target_verified':True,'empty':True}));return
    root=ROOT/'factory/local/advanced-test'/('live-daemon-restart-'+uuid.uuid4().hex);root.mkdir(mode=0o700)
    for name in ('control','receipts'):(root/name).mkdir(mode=0o700)
    deployment=str(uuid.uuid4());registry=Registry(root/'state',deployment,info['ID'],marker['daemon_session'])
    wall=time.time();mono=time.monotonic();deadline=wall+100
    cfg={'image_id':'fixture','policy_id':'fixture','input_artifact_id':str(uuid.uuid4()),'workspace_id':str(uuid.uuid4()),'context_ref':'a'*64}
    ref={'deployment_id':deployment,'attempt_id':str(uuid.uuid4()),'job_id':str(uuid.uuid4()),'stage':args.stage,'generation':1}
    ref['configuration_hash']=configuration_hash(ref,cfg,deadline)
    job=registry.register({'contract_version':1,'execution':ref,'configuration':cfg,'deadline':deadline})
    source=root/'synthetic-input';source.mkdir(mode=0o700);(source/'README.txt').write_text('Reviewed synthetic daemon interruption fixture.\n')
    data,receipt=export_bundle(source)
    registry.register_artifact({'contract_version':1,'execution':ref,'artifact_id':cfg['input_artifact_id'],'direction':'input',**receipt})
    registry.accept_input(cfg['input_artifact_id'],iter([data]))
    context={'version':1,'execution':ref,'deadline':deadline,'stage_deadline':wall+80,'maximum_duration':80,
        'stage_monotonic_deadline':mono+80,'useful_monotonic_deadline':job['useful_monotonic_deadline'],
        'boot_id':job['boot_id'],'profile_hash':'b'*64,'output_bytes':8192,
        'command':['/usr/local/bin/python','-I','-c','import os,time;os.fork();print("live-daemon-ready",flush=True);time.sleep(75)'],
        'environment':{}}
    image=json.loads(call(['image','inspect','factory-'+('agent' if args.stage=='agent' else 'verifier')+':advanced-dev']))[0]['RepoDigests'][0]
    container=None;gateway=None;network=None;restarted=False
    try:
        network_name='none'
        if args.stage=='agent':
            from factory.executor.engine import UnixHTTP
            from factory.executor.network import Networks
            gateway=call(['run','-d','--network','bridge','--read-only','--cap-drop','ALL','--security-opt','no-new-privileges',
                '--restart','no','--memory','64m','--pids-limit','32','--label','factory.control-deployment='+deployment,
                '--label','factory.target=isolated-test','--label','factory.role=model-gateway','--entrypoint','/usr/local/bin/python',
                image,'-I','-c',"import socket,time;s=socket.socket();s.bind(('0.0.0.0',8080));s.listen();time.sleep(100)"]).decode().strip()
            adapter=Networks(registry,UnixHTTP(endpoint).request,gateway_id=gateway,gateway_port=8080,verify_gateway=lambda id:id==gateway)
            network_name=adapter.prepare(job);network=adapter._history(job,'network_ready')['id'];context['network_policy']=adapter.policy(job)
        write(root/'control/job.json',context)
        argv=['create','--network',network_name,'--read-only','--cap-drop','ALL','--security-opt','no-new-privileges',
            '--restart','no','--memory','256m' if args.stage=='agent' else '128m','--pids-limit','128' if args.stage=='agent' else '32','--cpus','0.5',
            '--label','factory.deployment='+deployment,'--label','factory.target=isolated-test',
            '--label','factory.job='+ref['job_id'],'--label','factory.configuration_hash='+ref['configuration_hash']]
        for cap in ('SETUID','SETGID','SETPCAP','KILL',*(['NET_ADMIN'] if args.stage=='agent' else [])):argv+=['--cap-add',cap]
        for name,destination,mode in (('control','/run/factory','ro,Z'),('receipts','/run/factory-receipts','rw,Z')):argv+=['-v',str(root/name)+':'+destination+':'+mode]
        for name in ('/tmp','/workspace','/output','/home/payload'):argv+=['--tmpfs',name+':rw,nosuid,nodev,size=1m,uid=2000,gid=2000']
        container=call([*argv,image,'--context','/run/factory/job.json']).decode().strip()
        registry.claim_start(ref['job_id'],ref['configuration_hash']);registry.transition(ref['job_id'],'created',container_id=container)
        write(root/'control/start.json',{'execution':ref,'container_id':container});call(['start',container]);registry.transition(ref['job_id'],'running')
        until=time.monotonic()+10
        while not (root/'receipts/payload.log').exists() or b'live-daemon-ready' not in (root/'receipts/payload.log').read_bytes():
            if time.monotonic()>until:raise ValueError('supervised live job not ready')
            time.sleep(.05)
        current=json.loads(call(['inspect',container]))[0]
        if not current['State']['Running'] or current['RestartCount']!=0 or set(call(['ps','-aq','--no-trunc']).decode().split())!={container,*([gateway] if gateway else [])}:raise ValueError('unexpected daemon inventory before restart')
        write(root/'before.json',{'daemon':marker,'job':registry.get(ref['job_id']),'container':current,'context_hash':digest(context)})
        subprocess.run(['systemctl','--user','restart','docker.service'],capture_output=True,check=True,timeout=45);restarted=True
        until=time.monotonic()+20
        while True:
            try:after_info=json.loads(call(['info','--format','{{json .}}']));after=capture(endpoint,after_info['ID']);break
            except Exception:
                if time.monotonic()>until:raise
                time.sleep(.2)
        refused=False
        try:verify(marker,info['ID'],marker['boot_id'],proc_root='/proc')
        except Exception:refused=True
        terminal=json.loads(call(['inspect',container]))[0];retained=registry.get(ref['job_id'])
        gateway_terminal=json.loads(call(['inspect',gateway]))[0] if gateway else None
        if gateway_terminal and (gateway_terminal['State']['Running'] or gateway_terminal['RestartCount']!=0):raise ValueError('gateway restarted or retained live execution')
        if (not refused or after['daemon_session']==marker['daemon_session'] or after_info['ID']!=info['ID'] or
            terminal['State']['Running'] or terminal['RestartCount']!=0 or retained['deadline']!=deadline or
            retained['container_id']!=container or len(registry.all())!=1):raise ValueError('restart/session/original-job invariants failed')
        # Session loss is deliberately not rewritten as a fabricated stop proof.
        registry.transition(ref['job_id'],'unknown',reason='Native daemon restart: old session requires forward reconciliation')
        receipt=private_json(root/'receipts/supervisor.json') if (root/'receipts/supervisor.json').exists() else None
        evidence={'fixture':'live-daemon-restart','passed':True,'before_session':marker,'after_session':after,
            'execution':ref,'deadline':deadline,'original_deadline_preserved':True,'old_session_refused':True,
            'new_launches':0,'restart_count':terminal['RestartCount'],'terminal_state':terminal['State'],
            'supervisor_receipt_retained':receipt,'ownership':'held','verification_can_succeed':False,
            'image':image,'stage':args.stage,'gateway_stopped_without_restart':bool(gateway_terminal) if gateway else None,
            'profile_delta':'fixed credential-free supervised '+args.stage+' fixture; bounded tmpfs instead of quota workload; agent mode uses a non-provider gateway listener and the actual namespace filter',
            'source_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
        write(root/'terminal-inspection.json',terminal);write(root/'evidence.json',evidence)
        print(json.dumps({'passed':True,'fixture':evidence['fixture'],'new_launches':0,'ownership':'held','private_receipts':str(root.relative_to(ROOT))}))
    finally:
        if gateway:
            raw=json.loads(call(['inspect',gateway]))[0]
            if raw['Config']['Labels'].get('factory.control-deployment')!=deployment:raise ValueError('foreign gateway cleanup refused')
            call(['rm','-f',gateway])
        if container:
            # Keep the exact held job and all data for forward reconciliation.
            # Before a failed restart, stop the scoped fixture but never infer proof.
            if not restarted:
                raw=json.loads(call(['inspect',container]))[0]
                if raw['Config']['Labels'].get('factory.deployment')!=deployment:raise ValueError('foreign cleanup refused')
                if raw['State']['Running']:call(['stop','-t','2',container])
                elif raw['State']['Status']=='created':call(['rm',container])

if __name__=='__main__':main()
