"""Native packaging test with explicitly synthetic inputs and admission disabled.

This proves producer/consumer/locking behavior, never actual isolation readiness.
No task, provider credential, GitHub token or ordinary factory state is mounted.
"""
import fcntl
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import time
import uuid
ROOT=Path(__file__).resolve().parents[3];sys.path.insert(0,str(ROOT))
from factory.executor.daemon_identity import capture
from factory.executor.identity import digest
from factory.executor.registry import Registry
from factory.executor.preflight import CHECKS
from factory.executor.readiness import OBSERVATIONS,DENIALS
D=['docker','--context','factory-isolated']
def call(args,timeout=15):return subprocess.check_output([*D,*args],stderr=subprocess.PIPE,timeout=timeout)
def write(path,value):path.write_text(json.dumps(value,indent=2));path.chmod(0o600)

def main():
    os.umask(0o077);socket=f'/run/user/{os.getuid()}/docker.sock'
    context=json.loads(call(['context','inspect','factory-isolated']))[0];info=json.loads(call(['info','--format','{{json .}}']))
    if context['Endpoints']['docker']['Host']!='unix://'+socket or 'name=rootless' not in info['SecurityOptions']:raise ValueError('designated rootless endpoint required')
    marker=capture(socket,info['ID']);deployment=str(uuid.uuid4())
    images={role:json.loads(call(['image','inspect','factory-'+role+':advanced-dev']))[0]['RepoDigests'][0] for role in ('executor','verifier')}
    root=ROOT/'factory/local/advanced-test'/('readiness-producer-'+uuid.uuid4().hex);root.mkdir(mode=0o700)
    for name in ('config','state','native','tasks','capabilities'):(root/name).mkdir(mode=0o700)
    write(root/'config/session.json',marker);write(root/'config/bearer.json',{'bearer':'synthetic-readiness-fixture-'+uuid.uuid4().hex})
    profile={'image':images['verifier'],'stage':'verification','policy_id':'readiness.fixture','cpu':1,'memory_mb':128,'pids':32,
        'scratch_bytes':1048576,'output_bytes':1048576,'task_bytes':1048576}
    config={'version':1,'deployment_id':deployment,'daemon_id':info['ID'],'daemon_session':marker['daemon_session'],
        'session_file':'/run/factory/session.json','engine_socket':'/run/engine.sock','state_root':'/state','storage_root':'/tasks',
        'capability_root':'/caps','bearer_file':'/run/factory/bearer.json','gateway_container_id':'a'*64,'gateway_port':8080,
        'profiles':{'verifier':profile},'launch_policies':{'readiness.fixture':{'stage':'verification','image_id':'verifier',
            'context_match':{'policy_hash':'a'*64},'command':['/usr/local/bin/python'],'cwd':'/workspace','environment':{}}},
        'admission_enabled':False,'preflight_receipt_root':'/native','preflight_file':'/state/readiness.json'}
    write(root/'config/executor.json',config)
    base=['run','--rm','--pull','never','--network','none','--read-only','--cap-drop','ALL','--security-opt','no-new-privileges',
        '--security-opt','label=disable','--memory','128m','--pids-limit','64','--tmpfs','/tmp:rw,size=8m,nosuid,nodev',
        '--label','factory.control-deployment='+deployment,'--label','factory.target=isolated-test','--label','factory.role=readiness-producer-fixture']
    for source,target,mode in ((root/'config','/run/factory','ro'),(root/'state','/state','rw'),(root/'native','/native','ro'),
        (root/'tasks','/tasks','rw'),(root/'capabilities','/caps','rw'),(socket,'/run/engine.sock','rw'),('/proc','/host/proc','ro'),('/sys/fs/cgroup','/host/cgroup','ro')):
        base+=['-v',str(source)+':'+target+':'+mode]
    code="from factory.executor.runtime import load_config;from factory.executor.preflight import package_identity;print(package_identity(load_config('/run/factory/executor.json')))"
    package=call([*base,'--entrypoint','/usr/local/bin/python',images['executor'],'-c',code]).decode().strip()
    if len(package)!=64:raise ValueError('image-owned package fingerprint unavailable')
    raw=root/'native/raw.bin';raw.write_bytes(b'EXPLICITLY SYNTHETIC READINESS TEST INPUT; NOT A NATIVE ISOLATION PROOF');raw.chmod(0o600)
    receipts={};collection_id=str(uuid.uuid4());collection_started=time.time()-2
    for check in CHECKS:
        if check=='kernel_quota':observed={'denial':'EDQUOT','limit_bytes':1024,'written_bytes':900}
        elif check=='inspected_profiles':observed={'profile_hashes':{'verifier':digest(profile)}}
        elif check=='agent_network_deny':observed={name:True for name in DENIALS}
        else:observed=OBSERVATIONS[check]
        receipts[check]={'version':1,'collection_id':collection_id,'check':check,'package_hash':package,'boot_id':marker['boot_id'],'checked_at':time.time()-1,
            'expires_at':time.time()+120,'observations':observed,'artifacts':{'raw.bin':hashlib.sha256(raw.read_bytes()).hexdigest()}}
        write(root/'native'/(check+'.json'),receipts[check])
    registry=Registry(root/'state',deployment,info['ID'],marker['daemon_session'])
    with registry.transaction() as connection:
        connection.execute('INSERT INTO events(kind,identity,body) VALUES(?,?,?)',('native_readiness_collection_intent',deployment,json.dumps({'id':collection_id,'package_hash':package,'boot_id':marker['boot_id'],'started_at':collection_started})))
        connection.execute('INSERT INTO events(kind,identity,body) VALUES(?,?,?)',('native_readiness_collection_confirmed',collection_id,json.dumps({'receipt_hashes':{k:digest(v) for k,v in receipts.items()}})))
    args=[*base,images['executor'],'--refresh-readiness']
    result=call(args);write(root/'successful-command.json',json.loads(result))
    evidence=root/'state/readiness.json'
    if not evidence.exists():raise ValueError('synthetic package evidence not produced')
    previous=hashlib.sha256(evidence.read_bytes()).hexdigest()
    fd=os.open(root/'state/.service.lock',os.O_RDWR)
    try:
        fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
        locked=subprocess.run([*D,*args],capture_output=True,timeout=15)
        if locked.returncode==0 or hashlib.sha256(evidence.read_bytes()).hexdigest()!=previous:raise ValueError('exclusive maintenance ownership failed')
    finally:os.close(fd)
    health="import json;from factory.executor.runtime import Runtime,load_config;r=Runtime(load_config('/run/factory/executor.json'));endpoint=next(t.endpoint for t in r.app.routes if t.path=='/v1/health');v=endpoint();assert v.status_code==503 and json.loads(v.body)['ready'] is False;assert not r.registry.all();r.close();print('closed')"
    if call([*base,'--entrypoint','/usr/local/bin/python',images['executor'],'-c',health]).decode().strip()!='closed':raise ValueError('fixture admission must remain disabled')
    raw.write_bytes(b'tampered synthetic input')
    rejected=subprocess.run([*D,*args],capture_output=True,timeout=15)
    if rejected.returncode==0 or evidence.exists():raise ValueError('tamper did not invalidate earlier green receipt')
    raw.write_bytes(b'EXPLICITLY SYNTHETIC READINESS TEST INPUT; NOT A NATIVE ISOLATION PROOF')
    for check,value in receipts.items():
        value.update(checked_at=time.time()-400,expires_at=time.time()-100);write(root/'native'/(check+'.json'),value)
    stale=subprocess.run([*D,*args],capture_output=True,timeout=15)
    if stale.returncode==0 or evidence.exists():raise ValueError('expired observations were renewed')
    with __import__('sqlite3').connect(root/'state/registry.sqlite3') as connection:
        if connection.execute('SELECT COUNT(*) FROM jobs').fetchone()[0]:raise ValueError('producer must never execute a job')
    summary={'fixture':'native-readiness-producer-packaging','passed':True,'synthetic_inputs':True,'native_isolation_proven':False,
        'admission_enabled':False,'jobs_launched':0,'service_lock_verified':True,'artifact_tamper_rejected':True,'expired_inputs_rejected':True,
        'images':images,'package_hash':package}
    write(root/'evidence.json',summary)
    print(json.dumps({'passed':True,'synthetic_inputs':True,'admission_enabled':False,'jobs_launched':0,'private_receipts':str(root.relative_to(ROOT))}))

if __name__=='__main__':main()
