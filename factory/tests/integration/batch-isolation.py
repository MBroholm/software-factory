"""Fixed standalone native component batches; never opens production admission.

Each driver independently rechecks resource identity before mutation. The batch
has no arbitrary command/URL option and never retries a failed execution. Valid
unchanged full-duration evidence can be read back rather than repeated.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import uuid
ROOT=Path(__file__).resolve().parents[3];PRIVATE=ROOT/'factory/local/factory-test'
DEPLOYMENT='2b21b576-0dde-45ce-8c37-544a327432c3'
AGENT_RESOURCES={'agent-oom':'oom','agent-shutdown':'shutdown','agent-controller-loss':'controller-loss','agent-supervisor-death':'supervisor-death'}
CASES=(*AGENT_RESOURCES,'network','clock','boundary','oom','shutdown','controller-loss','supervisor-death','agent','output','background','deadline','daemon-restart','full-deadline')

COVERAGE={
 'agent-oom':('memory',),'agent-shutdown':('background-descendant',),'agent-controller-loss':('controller-loss',),'agent-supervisor-death':('supervisor-death',),
 'network':('network-denial','control-network-denial','private-files','privilege'),
 'clock':('clock-uncertainty',),'boundary':('malicious-tests','pids','disk'),
 'oom':('memory',),'shutdown':('background-descendant',),
 'controller-loss':('controller-loss',),'supervisor-death':('supervisor-death',),
 'agent':('model-and-task-edit','capability-expiry'),'output':('output',),
 'background':('background-descendant',),'deadline':(),
 'daemon-restart':('daemon-restart',),'full-deadline':('full-deadline',)}

def coverage(cases):
    manifest=json.loads((ROOT/'factory/tests/integration/fixtures/isolation/manifest.json').read_text())
    declared={item['id'] for item in manifest['cases']}
    if set(COVERAGE)!=set(CASES) or {item for group in COVERAGE.values() for item in group}!=declared:raise ValueError('reviewed native coverage inventory changed')
    selected={item for case in cases for item in COVERAGE[case]}
    return {'selected_probes':sorted(selected),'not_run_probes':sorted(declared-selected)}

def private(path):
    p=Path(path).absolute()
    if any(v.is_symlink() for v in (p,*p.parents)):raise ValueError('real private path required')
    st=p.stat()
    if not p.is_file() or st.st_uid!=os.getuid() or st.st_mode&0o077 or st.st_size>1024*1024:raise ValueError('bounded owner-only file required')
    return p

def load(path,*,allow_live=False):
    p=private(path);v=json.loads(p.read_text())
    if set(v)!={'version','context','deployment_id','daemon_id','storage_root','cases','reuse_full_deadline'} or type(v['version'])!=int or v['version']!=1:raise ValueError('exact standalone batch configuration required')
    if v['context']!='factory-isolated' or v['deployment_id']!=DEPLOYMENT or not isinstance(v['daemon_id'],str) or not v['daemon_id']:raise ValueError('designated isolated deployment required')
    storage=Path(v['storage_root'])
    if not storage.is_absolute() or '..' in storage.parts or any(x.is_symlink() for x in (storage,*storage.parents)):raise ValueError('fixed real owner-provisioned storage required')
    marker=json.loads(private(storage/'.deployment.json').read_text())
    if marker.get('deployment_id')!=DEPLOYMENT:raise ValueError('owner pool identity mismatch')
    if (not isinstance(v['cases'],list) or not v['cases'] or any(c not in CASES for c in v['cases']) or len(set(v['cases']))!=len(v['cases'])):raise ValueError('nonempty unique fixed native cases required')
    if 'agent' in v['cases'] and not allow_live:raise ValueError('live model use requires the separate explicit --live driver; never implicit in a batch')
    if 'full-deadline' in v['cases'] and v['reuse_full_deadline'] is None:raise ValueError('full-duration case requires retained unchanged evidence; use the explicit long-duration driver to create it')
    if v['reuse_full_deadline'] is not None:long_receipt(v['reuse_full_deadline'])
    coverage(v['cases'])
    return v

def long_receipt(path):
    p=private(path)
    if not p.is_relative_to(PRIVATE) or p.name!='evidence.json':raise ValueError('retained isolated duration receipt required')
    e=json.loads(p.read_text());r=json.loads(private(p.parent/'supervisor.json').read_text())
    source=hashlib.sha256((ROOT/'factory/containers/supervisor.py').read_bytes()).hexdigest()
    versions=json.loads((ROOT/'factory/containers/versions.json').read_text())
    if (e.get('image')!=versions['base_images']['python'] or e.get('fixture')!='deadline' or e.get('source_sha256')!=source or e.get('exit_code')!=124 or
        not e.get('independent_termination',{}).get('namespace_terminated') or r.get('reason')!='deadline' or
        not r.get('descendants_terminated') or not 1785<=r.get('duration',0)<=1790 or
        r.get('job_id')!=e['independent_termination']['job_id']):raise ValueError('unchanged full-duration independent evidence required')
    return {'receipt':str(p.relative_to(ROOT)),'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'duration':r['duration'],'source_sha256':source,'reexecuted':False}

def command(case,config):
    if case not in CASES:raise ValueError('fixed native case required')
    if case in AGENT_RESOURCES:return ['probe-quota-job.py','--case',AGENT_RESOURCES[case],'--stage','agent','--storage-root',config['storage_root']]
    if case=='daemon-restart':return ['probe-live-daemon-restart.py','--restart','--stage','agent']
    if case=='full-deadline':return []
    if case=='agent':return ['probe-quota-job.py','--case','agent','--live','--storage-root',config['storage_root']]
    if case=='network':return ['probe-network.py','--image','factory-agent:factory-dev']
    if case in ('clock','output','background','deadline'):
        return ['probe-supervisor.py','--case','clock-uncertainty' if case=='clock' else case]
    return ['probe-quota-job.py','--case','http-boundary' if case=='boundary' else case,'--storage-root',config['storage_root']]

def target(config):
    def docker(args):return subprocess.check_output(['docker','--context','factory-isolated',*args],stderr=subprocess.PIPE,timeout=10)
    context=json.loads(docker(['context','inspect','factory-isolated']))[0];info=json.loads(docker(['info','--format','{{json .}}']))
    if context['Endpoints']['docker']['Host']!=f'unix:///run/user/{os.getuid()}/docker.sock' or info['ID']!=config['daemon_id'] or 'name=rootless' not in info['SecurityOptions'] or str(info['CgroupVersion'])!='2' or info['LiveRestoreEnabled']:raise ValueError('exact rootless cgroup-v2 target required')
    versions=json.loads((ROOT/'factory/containers/versions.json').read_text())
    for role in ('executor','verifier','agent'):
        image=json.loads(docker(['image','inspect','factory-'+role+':factory-dev']))[0]
        if image['Id']!=versions['built_images'][role]['image_id']:raise ValueError('reviewed native image mismatch: '+role)
    return {'daemon_id':info['ID'],'engine':info['ServerVersion'],'boot_id':Path('/proc/sys/kernel/random/boot_id').read_text().strip()}

def execute(case,config,root):
    if case=='full-deadline':return {'case':case,'passed':True,'retained_evidence':long_receipt(config['reuse_full_deadline'])}
    args=command(case,config);script=ROOT/'factory/tests/integration'/args[0]
    result=subprocess.run([sys.executable,str(script),*args[1:]],cwd=ROOT,capture_output=True,timeout=240 if case=='agent' else 180)
    # Full output remains owner-only, never forwarded to chat or admission.
    log=root/(case+'.log');log.write_bytes(result.stdout+result.stderr);log.chmod(0o600)
    if result.returncode:raise ValueError('native '+case+' failed; private batch log retained; no automatic retry')
    rows=[json.loads(line) for line in result.stdout.decode().splitlines() if line.startswith('{')]
    if not rows or any(row.get('passed') is not True for row in rows):raise ValueError('positive fixed native receipts required')
    record={'case':case,'passed':True,'driver_sha256':hashlib.sha256(script.read_bytes()).hexdigest(),'receipts':rows}
    if case in AGENT_RESOURCES or case in ('boundary','oom','shutdown','controller-loss','supervisor-death','agent'):
        receipt=rows[-1]['private_receipts'];retained=(ROOT/receipt).absolute()
        if retained.parent!=PRIVATE or not retained.name.startswith('quota-job-') or retained.is_symlink():raise ValueError('exact completed component receipt required')
        # Return only this disposable component's proven-stopped slot. The
        # helper validates immutable output and archives protected receipts.
        cleanup=subprocess.run([sys.executable,str(ROOT/'factory/tests/integration/recycle-quota-fixture.py'),'--receipt-directory',str(retained)],cwd=ROOT,capture_output=True,timeout=40)
        log=root/(case+'-retirement.log');log.write_bytes(cleanup.stdout+cleanup.stderr);log.chmod(0o600)
        if cleanup.returncode:raise ValueError('native '+case+' passed but its slot retirement is held; stop batch')
        record['retirement']=json.loads(cleanup.stdout)
    return record

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--config',required=True,type=Path);parser.add_argument('--run',action='store_true');parser.add_argument('--live-model',action='store_true');args=parser.parse_args()
    config=load(args.config,allow_live=args.live_model)
    if not args.run:print(json.dumps({'execute':False,'cases':config['cases'],'commands':[command(c,config) for c in config['cases']],'full_isolation_tested':False}));return
    os.umask(0o077);identity=target(config);root=PRIVATE/('isolation-batch-'+uuid.uuid4().hex);root.mkdir(mode=0o700)
    record={'fixture':'standalone-native-component-batch','identity':identity,'cases':[],'passed':False,'full_isolation_tested':False,
        'admission_opened':False,'coverage':coverage(config['cases']),'pending':['full native component-suite execution','trusted production admission producer','full isolation/fresh lifecycle/current-recovery acceptance']}
    if config['reuse_full_deadline']:record['retained_full_deadline']=long_receipt(config['reuse_full_deadline'])
    path=root/'evidence.json'
    try:
        for case in config['cases']:
            record['cases'].append(execute(case,config,root));path.write_text(json.dumps(record,indent=2));path.chmod(0o600)
        record['passed']=True
        record['not_run_cases']=[case for case in CASES if case not in config['cases']]
    finally:path.write_text(json.dumps(record,indent=2));path.chmod(0o600)
    print(json.dumps({'passed':True,'cases':len(record['cases']),'private_receipts':str(root.relative_to(ROOT)),'full_isolation_tested':False,'admission_opened':False}))

if __name__=='__main__':main()
