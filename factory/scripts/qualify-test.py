"""Owner-run native qualification for the prepared isolated MVP. Makes one model probe.

Requires paused admission, inactive workflows and a free workflow guard. Ordinary
code execution stays disabled. Original native proof timestamps are preserved.
"""
import argparse
parser=argparse.ArgumentParser(description=__doc__)
parser.parse_args()  # --help exits before reading deployment files or calling Engine/provider.
import json,os,subprocess,sys,uuid,hashlib,urllib.request
from pathlib import Path
REPO=Path(__file__).resolve().parents[2]
os.chdir(REPO)
sys.path[:0]=[str(Path('.').resolve()),str(Path('factory/runner').resolve())]
from factory.executor.native_agent_controls import server
from factory.gateway.config import Credentials
from factory.setup.initialization import compose_environment, owner_settings, input_path
operational=globals().get('FACTORY_DEPLOYMENT_MODE')=='operational'
import sys
sys.path.insert(0,str(REPO))
from factory.setup.deployment import metadata_path
pointer=str(metadata_path()) if operational else 'factory/local/factory-test/mvp-current.json'
helper='compose-operational.py' if operational else 'compose-test.py'
recycler='recycle-operational.py' if operational else 'recycle-test.py'
v=json.loads(Path(pointer).read_bytes());root=Path(v['root']);deployment=v['deployment_id'];D=['docker','--context','factory-isolated']
executor_image=v['package']['images']['runner'] if operational else compose_environment(v['compose_env'])['FACTORY_EXECUTOR_IMAGE']
def call(args,timeout=30):return subprocess.check_output([*D,*args],stderr=subprocess.PIPE,timeout=timeout)
def write(p,value):p.write_text(value if isinstance(value,str) else json.dumps(value,indent=2));p.chmod(0o600)
C=['compose','--env-file',v['compose_env'],'-p',v['project']]
if operational:C+=['-f',str(REPO/'compose.yml')]
else:
    for f in ('../compose.yml','../compose.test.yml'):C+=['-f',str(Path('factory',f).resolve())]
subprocess.run([sys.executable,'factory/scripts/'+helper,'status'],check=True,stdout=subprocess.DEVNULL)
if operational:
 assert v['repository']=='MBroholm/software-factory' and v['operational_imported'] is True,'Owner-reviewed manual import required'
 table=v['control_table_id'];assert table.isalnum()
 code="const {DatabaseSync}=require('node:sqlite');const db=new DatabaseSync('/home/node/.n8n/database.sqlite',{readOnly:true});console.log(JSON.stringify({workflows:db.prepare('SELECT id,active,activeVersionId FROM workflow_entity').all(),rows:db.prepare('SELECT key,busy,execution_id,started_at FROM data_table_user_"+table+"').all(),writers:db.prepare(\"SELECT id FROM execution_entity WHERE status IN ('new','running','waiting')\").all()}));db.close();"
 meta=json.loads(call([*C,'exec','-T','n8n','node','-e',code]))
 assert {w['id'] for w in meta['workflows']}==set(v['workflow_ids'].values()) and all(not w['active'] and not w['activeVersionId'] for w in meta['workflows']),'All reviewed operational workflows must remain inactive'
 assert not meta['writers'] and (len(meta['rows'])==1 and meta['rows'][0]['key']=='global' and meta['rows'][0]['busy']==0 and all(isinstance(meta['rows'][0][k],str) for k in ('execution_id','started_at'))),'No active writers and a free guard required'
else:
 key=Path('factory/local/factory-test/n8n-api-key').read_text().strip()
 def api(path):
  request=urllib.request.Request('http://127.0.0.1:5680/api/v1/'+path,headers={'X-N8N-API-KEY':key})
  with urllib.request.urlopen(request,timeout=15) as result:return json.load(result)
 for workflow in v['workflow_ids'].values():assert api('workflows/'+workflow)['active'] is False,'Deactivate test workflows before qualification'
 for status in ('running','waiting'):
  executions=api('executions?status='+status+'&limit=100')
  assert not executions.get('nextCursor') and not any(e['workflowId'] in v['workflow_ids'].values() for e in executions['data']),'Wait for active workflow writers to finish'
 rows=api('data-tables/'+v['control_table_id']+'/rows?limit=10')['data'];assert len(rows)==1 and rows[0]['busy'] is False,'Owner guard recovery required'
state=json.loads(call([*C,'exec','-T','runner','python','-m','factory_runner','inspect','--config','/run/factory/runner.toml']))
assert state['paused'] and state['slot']['attempt_id'] is None and not state['slot']['hold_reason'],'Paused empty unheld runner required'
p=root/'executor-private/executor.json';config=json.loads(p.read_bytes());config['admission_enabled']=False;p.write_text(json.dumps(config,sort_keys=True));p.chmod(0o600)
existing=call(['ps','-aq','--filter','label=factory.deployment='+deployment]).decode().split()
if existing:assert all(not x['State']['Running'] for x in json.loads(call(['inspect',*existing])))
call([*C,'stop','--timeout','40','runner'],60)
settings=owner_settings(v['mapping_env']) if operational and v.get('mapping_env') else {}
auth=input_path(settings,'FACTORY_CHATGPT_AUTH_FILE',Path.home()/'.codex/auth.json',repository=REPO);Credentials.load(auth)
if auth.read_bytes()!=(root/'gateway-private/auth.json').read_bytes():
 (root/'gateway-private/auth.json').write_bytes(auth.read_bytes());call([*C,'restart','model-gateway'],30)
probe=root/('native-bootstrap-'+uuid.uuid4().hex);probe.mkdir(mode=0o700,exist_ok=False)
for name in ('evidence',):(probe/name).mkdir(mode=0o700)
source=Path('factory/tests/integration/fixtures/isolation/executor_driver.py').read_text()
source=source.replace("    runtime=Runtime(config,admission=lambda:not recover)","    import fcntl\n    lock_fd=os.open(Path(config['state_root'])/'.service.lock',os.O_RDWR|os.O_NOFOLLOW)\n    fcntl.flock(lock_fd,fcntl.LOCK_EX|fcntl.LOCK_NB)\n    config['admission_enabled']=True\n    runtime=Runtime(config,admission=lambda:not recover)\n    runtime.jobs.reconcile_all()")
# Select the current protected profile/context rather than historical fixture IDs.
source=source.replace("        context={'version':1", "        policy_id,launch=next((k,p) for k,p in config['launch_policies'].items() if p['stage']==stage and (not selection.get('native_policy_id') or k==selection['native_policy_id']))\n        profile=config['profiles'][launch['image_id']+'.'+policy_id]\n        context={'version':1",1)
source=source.replace("        if stage=='agent':\n            context.pop('suite')", "        context.update(launch['context_match'])\n        if stage=='agent':\n            context.pop('suite')",1)
source=source.replace("config['profiles']['agent.agent' if selection.get('campaign') else 'verifier.boundary']['image']","profile['image']")
a="        cfg={'image_id':'agent' if selection.get('campaign') and stage=='agent' else 'verifier','policy_id':'agent' if selection.get('campaign') and stage=='agent' else 'boundary',"
b="        cfg={'image_id':launch['image_id'],'policy_id':policy_id,"
assert a in source;source=source.replace(a,b)
needle="        if not runtime.jobs.reconcile_all()['ready']:raise ValueError('fresh reconciled fixture required')"
extra="""        if selected=='boundary':
            original_resolve=runtime.storage.resolve_context
            def native_verifier(job,profile,context):
                original_resolve(job,profile,context)
                return {'command':['/usr/local/bin/python','-I','/opt/factory/harness.py','--start-directory','/workspace','--report','/output/results.json'],'cwd':'/workspace','environment':{'FACTORY_NATIVE_EXPECTED':json.dumps({k:profile[k] for k in ('cpu','memory_mb','pids','task_bytes')})}}
            runtime.storage.resolve_context=native_verifier
"""
assert needle in source;source=source.replace(needle,extra+needle)
source=source.replace("['Networks']['bridge']['IPAddress']","['Networks'][raw['HostConfig']['NetworkMode']]['IPAddress']")
write(probe/'executor_driver.py',source)
(probe/'verifier_boundary.py').write_bytes(call(['run','--rm','--network','none','--read-only','--cap-drop','ALL','--entrypoint','cat',executor_image,'/opt/factory/app/factory/executor/native_verifier_probe.py']))
(probe/'agent-result.schema.json').write_bytes(Path('factory/runner/schemas/agent-result.json').read_bytes())
suite=next(p['context_match']['suite'] for p in config['launch_policies'].values() if p['stage']=='verification');write(probe/'suite.json',suite)
image=executor_image
if config['gateway_container_id'].startswith('compose:'):
 from factory.executor.gateway_identity import resolve_gateway
 class EngineRead:
  def request(self,method,path,body=None,*,timeout):
   if method!='GET' or body is not None:raise ValueError('Gateway discovery is read-only')
   if path=='/info':return 200,json.loads(call(['info','--format','{{json .}}'],timeout))
   name=path.removeprefix('/containers/').removesuffix('/json')
   return 200,json.loads(call(['inspect',name],timeout))[0]
 config=resolve_gateway(config,transport=EngineRead())
agent=next(p['image'] for p in config['profiles'].values() if p['stage']=='agent');gateway=config['gateway_container_id']
labels=['--label','factory.control-deployment='+deployment,'--label','factory.target='+('operational' if operational else 'isolated-test'),'--label','factory.role=mvp-native-bootstrap']
base=['run','--rm','--network','none','--read-only','--cap-drop','ALL','--cap-add','CHOWN','--security-opt','no-new-privileges','--security-opt','label=disable','--cgroupns','host','--memory','512m','--pids-limit','128','--tmpfs','/tmp:rw,nosuid,nodev,size=32m',*labels]
for src,dst,mode in [(root/'executor-private','/run/factory','ro'),(root/'executor-state',config['state_root'],'rw'),(root/'capabilities',config['capability_root'],'rw'),(root/'gateway-audit',config['gateway_audit_root'],'ro'),(probe,'/probe','ro'),(probe/'evidence','/evidence','rw'),(v['storage_root'],config['storage_root'],'rw'),(f'/run/user/{os.getuid()}/docker.sock',config['engine_socket'],'rw'),('/proc','/host/proc','ro'),('/sys/fs/cgroup','/host/cgroup','ro')]:base+=['-v',str(src)+':'+str(dst)+':'+mode]
# The combined runner uses this stable session-file alias. The maintenance CLI
# still reads its config at /run/factory; both mounts contain job config only.
if config['session_file'].startswith('/run/factory-execution/'):
 base+=['-v',str(root/'executor-private')+':/run/factory-execution:ro']
def control(args,timeout=190):return call([*base,'--entrypoint','python',image,*args],timeout)
canaries=[]
peer_network=next(n for n in json.loads(call(['inspect',gateway]))[0]['NetworkSettings']['Networks'] if n.endswith('_model-egress'))
try:
 stages=[('boundary',k) for k,p in config['launch_policies'].items() if p['stage']=='verification']+[('agent',None),('agent-boundary',None)]
 for index,(case,native_policy_id) in enumerate(stages):
  selection={'case':case,'campaign':True,'issue_native_receipts':True,'resume_native_collection':index>0}
  if native_policy_id:selection['native_policy_id']=native_policy_id
  if case=='agent-boundary':
   port=49000+int(uuid.uuid4().hex[:4],16)%1000;controls={};call(['exec','-d',gateway,'python','-I','-c',server('gateway-port')])
   for role in ('control-peer','other-job','host'):
    id=call(['run','-d','--network','host' if role=='host' else peer_network,'--read-only','--cap-drop','ALL','--security-opt','no-new-privileges','--memory','64m','--pids-limit','32',*labels,'--label','factory.canary='+role,'--entrypoint','/usr/local/bin/python',agent,'-I','-c',server(role,port if role=='host' else 0)]).decode().strip();canaries.append(id);controls[role]=id
   selection.update(canaries=controls,host_port=port)
  write(probe/'selection.json',selection)
  try:result=control(['/probe/executor_driver.py'])
  except subprocess.CalledProcessError as e:
   (probe/(case+'-failure.log')).write_bytes((e.output or b'')+(e.stderr or b''));raise
  receipt=json.loads((probe/'evidence/result.json').read_bytes());assert receipt['passed'];write(probe/('result-'+case+('-'+native_policy_id if native_policy_id else '')+'.json'),receipt)
  print(json.dumps({'native_stage':case,'passed':True}),flush=True)
 sealed=json.loads(control(['-m','factory.executor','--seal-native-probes'],30));assert sealed['readiness_evidence_produced']
 qualified=json.loads(control(['-m','factory.executor','--qualify-readiness'],30));assert qualified['qualified']
 checked=json.loads(control(['-c',"import json;from factory.executor.runtime import Runtime,load_config;r=Runtime(load_config('/run/factory/executor.json'));print(json.dumps({'ready':r.preflight.check()}));r.close()"],30));assert checked['ready']
 write(probe/'evidence.json',{'passed':True,'sealed':sealed,'default_preflight':checked,'deployment':deployment,'controller_sha256':hashlib.sha256(source.encode()).hexdigest(),'delta':'Only fixed reviewed probe commands admitted by private controller after production context validation; ordinary API stayed stopped. Actual current package, profiles, authority directories and gateway retained.'})
 print(json.dumps({'current_package_readiness':True,'admission_still_disabled':True}),flush=True)
finally:
 for id in canaries:
  inspect=json.loads(call(['inspect',id]))[0]
  if inspect['Config']['Labels'].get('factory.control-deployment')!=deployment:raise ValueError('foreign canary')
  call(['rm','-f',id])

# Return only validated stopped workspaces through the normal acknowledged-output
# API. Failed collections remain retained for investigation; no guard is reset.
call([*C,'up','-d','--no-deps','--wait','--wait-timeout','60','runner'],90)
subprocess.run([sys.executable,'factory/scripts/'+recycler],check=True)
# Publish the setup handoff only after probes, service startup and workspace
# return have all succeeded. Reload so other setup metadata is preserved.
if operational:
 current=json.loads(Path(pointer).read_bytes())
 if current['deployment_id']!=deployment or current['root']!=str(root):raise ValueError('Deployment changed during qualification')
 current.update(native_qualified=True,status='qualified-awaiting-owner-resume')
 write(Path(pointer),current)
print(json.dumps({'qualified_for_current_package_and_boot':True,'runner_paused':True,'workflows_active':False}))
