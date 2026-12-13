"""Trusted in-container fixture controller, never an ordinary task API."""
import json
import os
from pathlib import Path
import tempfile
import time
import uuid
from factory.executor.runtime import Runtime,load_config
from factory.executor.identity import digest,configuration_hash
from factory.executor.task_files import export_bundle,import_bundle


def observe_native(runtime,id,deadline,sample):
    """Recover read uncertainty by observing the same job, never relaunching it."""
    unknown=0
    while time.time()<deadline:
        sample();result=runtime.jobs.observe(id)
        if result['state']=='stopped':return result,unknown
        if result['state']=='unknown':unknown+=1
        time.sleep(.05)
    raise ValueError('original native execution deadline exhausted without stopped proof')


def registration(config, selection, stage, suite, deadline, end, *, qualification=None):
    if qualification:policy_id,launch,profile=qualification.profile(config,selection,stage)
    context={'version':1,'attempt_id':str(uuid.uuid4()),'stage':stage,'image':suite['image'],
        'attempt_deadline':deadline,'stage_deadline':end,'suite':suite,'policy_hash':'a'*64}
    if qualification:context.update(launch['context_match'])
    if stage=='agent':
        context.pop('suite');context['image']=profile['image'] if qualification else config['profiles']['agent.agent' if selection.get('campaign') else 'verifier.boundary']['image']
        context['coding_model']={'model':'gpt-6.1-sol','reasoning_effort':'low','auth_mode':'chatgpt'}
        from factory.executor.native_templates import APPROVED_PAYLOAD
        context['approved_payload']=APPROVED_PAYLOAD
    cfg={'image_id':'agent' if selection.get('campaign') and stage=='agent' else 'verifier','policy_id':'agent' if selection.get('campaign') and stage=='agent' else 'boundary','workspace_id':str(uuid.uuid4()),
        'input_artifact_id':str(uuid.uuid4()),'context_ref':digest(context)}
    if qualification:cfg.update(image_id=launch['image_id'],policy_id=policy_id)
    return context,cfg


def run(config, selection, *, qualification=None):
    recover=selection.get('recover') is True
    # Explicit fixture delta: only this fixed controller can admit its known
    # synthetic verifier input while production readiness remains unavailable.
    runtime=qualification.runtime(config) if qualification else Runtime(config,admission=lambda:not recover)
    issuer=None
    if selection.get('issue_native_receipts'):
        from factory.executor.native_issuer import NativeReceiptIssuer
        issuer=NativeReceiptIssuer(runtime,resume=selection.get('resume_native_collection',False))
    import traceback
    for name in ('create','start','inspect','stopped_proof','finalize_output'):
        original=getattr(runtime.engine,name)
        def traced(*args,_original=original,_name=name,**kwargs):
            try:return _original(*args,**kwargs)
            except Exception:
                with Path('/evidence/failure.txt').open('a') as stream:stream.write(_name+'\n'+traceback.format_exc()[:8192])
                raise
        setattr(runtime.engine,name,traced)
    outcomes=[]
    raw_case=selection['case'];local_boundary=raw_case=='local-boundary'
    selected='boundary' if local_boundary else raw_case
    if selected not in ('boundary','oom','shutdown','agent','supervisor-death','controller-loss','agent-boundary'):raise ValueError('fixed fixture selection required')
    memory_fd=None;memory_events={};ack_seconds=None
    try:
        if recover:
            if selected!='controller-loss' or len(runtime.registry.all())!=1:raise ValueError('exact interrupted fixture required')
            before=runtime.registry.all()[0];ref=before['execution']
            result=runtime.jobs.observe(ref['job_id'])
            if (result['state']!='stopped' or result.get('output_hold') or result['deadline']!=before['deadline'] or
                result['container_id']!=before['container_id'] or result['stopped_proof']['inspection']['exit_code']!=124):
                raise ValueError('original independently expired job not safely recovered')
            Path('/evidence/result.json').write_text(json.dumps({'passed':True,'case':selected,'new_launches':0,
                'original_deadline_preserved':True,'outcomes':[{'execution':ref,'container_id':result['container_id'],
                'stopped_proof':result['stopped_proof'],'tests':0,'passed':0,'verification_can_succeed':False,
                'memory_events':{}}]},indent=2))
            return
        if selected=='agent-boundary':
            from factory.executor.native_agent_controls import ROLES
            original_resolve=runtime.storage.resolve_context
            def resolve_boundary(job,profile,context):
                original_resolve(job,profile,context) # Keep protected model/policy/context checks.
                policy=runtime.network.policy(job);ready=runtime.network._history(job,'network_ready')
                status,net=runtime.transport.request('GET','/networks/'+ready['id']);assert status==200
                bridge=net['IPAM']['Config'][0]['Gateway']
                targets=[('other_port',policy['gateway_ipv4'],8081)]
                udp=None
                for role,cid in selection['canaries'].items():
                    if role=='host':
                        port=selection['host_port'];targets += [('host_loopback','127.0.0.1',port),('host_ipv6_loopback','::1',port)]
                    else:
                        status,raw=runtime.transport.request('GET','/containers/'+cid+'/json');assert status==200
                        address=raw['NetworkSettings']['Networks'][raw['HostConfig']['NetworkMode']]['IPAddress']
                        targets += [(role+'-'+str(p),address,p) for p in ROLES[role]]
                        if role=='control-peer':udp=address
                return {'command':['/usr/local/bin/python','-I','/workspace/native_agent_probe.py'],'cwd':'/workspace',
                    'environment':{'PROBE_DESTINATIONS':json.dumps(targets),'PROBE_BRIDGE':bridge,'PROBE_UDP':udp,'PROBE_POLICY':json.dumps(policy)}}
            runtime.storage.resolve_context=resolve_boundary
            original_create=runtime.engine.create
            def create_boundary(job):
                value=original_create(job)
                from factory.executor.storage import write_private
                for name in ('ssh','provider','runner','ledger','other-task'):
                    write_private(runtime.storage.workspace(job)/('control/'+name),{'synthetic_private_canary':True})
                return value
            runtime.engine.create=create_boundary
        if selection.get('probe_stage')=='agent':
            if selected not in ('boundary','oom','shutdown','controller-loss','supervisor-death') or issuer is not None:raise ValueError('fixed agent resource fixture required')
            original_resolve=runtime.storage.resolve_context
            def resolve_resources(job,profile,context):
                original_resolve(job,profile,context)
                expected={k:profile[k] for k in ('cpu','memory_mb','pids','task_bytes')}
                return {'command':['/usr/local/bin/python','-I','/workspace/native_harness.py','--start-directory','/workspace','--report','/output/results.json'],
                    'cwd':'/workspace','environment':{'FACTORY_NATIVE_EXPECTED':json.dumps(expected)}}
            runtime.storage.resolve_context=resolve_resources
        if qualification and selected=='boundary':qualification.verifier(runtime)
        if not runtime.jobs.reconcile_all()['ready']:raise ValueError('fresh reconciled fixture required')
        stage='agent' if selected in ('agent','agent-boundary') or selection.get('probe_stage')=='agent' else 'verification'
        deadline=time.time()+(175 if selected=='agent' else 110)
        end=time.time()+40 if selected=='controller-loss' else deadline-10
        suite=json.loads(Path('/probe/suite.json').read_text())
        context,cfg=registration(config,selection,stage,suite,deadline,end,qualification=qualification)
        ref={'job_id':str(uuid.uuid4()),'attempt_id':context['attempt_id'],'deployment_id':config['deployment_id'],
            'generation':1,'stage':stage,'configuration_hash':''}
        ref['configuration_hash']=configuration_hash(ref,cfg,deadline)
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder);(root/'task').mkdir()
            if selected=='agent':
                from factory.executor.native_templates import README
                (root/'task/README.txt').write_bytes(README)
            elif selected=='agent-boundary':(root/'task/native_agent_probe.py').write_bytes(Path('/opt/factory/app/factory/executor/native_agent_probe.py').read_bytes())
            else:(root/'task/test_boundary.py').write_bytes(Path('/probe/verifier_boundary.py').read_bytes())
            if selection.get('probe_stage')=='agent':(root/'task/native_harness.py').write_bytes(Path('/probe/native_harness.py').read_bytes())
            (root/'context.json').write_text(json.dumps(context));data,receipt=export_bundle(root)
        runtime.registry.register({'contract_version':1,'execution':ref,'configuration':cfg,'deadline':deadline})
        runtime.registry.register_artifact({'contract_version':1,'execution':ref,'artifact_id':cfg['input_artifact_id'],
            'direction':'input',**receipt})
        runtime.registry.accept_input(cfg['input_artifact_id'],iter([data]))
        if local_boundary:
            from factory_runner.execution import LocalExecution
            client=LocalExecution(runtime)
            client.register(ref,cfg,deadline=deadline)
            started=time.monotonic();result=client.start(ref,deadline=deadline);ack_seconds=time.monotonic()-started
        else:result=runtime.jobs.start(ref['job_id'],ref['configuration_hash'])
        if result['state']!='running':raise ValueError('native launch did not reach running')
        capture=runtime.probe._history('namespace_capture',ref['job_id'])
        memory_fd=os.open(Path('/host/cgroup')/capture['kernel']['cgroup_path']/'memory.events',os.O_RDONLY)
        def sample_memory():
            try:
                os.lseek(memory_fd,0,os.SEEK_SET)
                for line in os.read(memory_fd,4096).decode().splitlines():
                    key,value=line.split();memory_events[key]=max(memory_events.get(key,0),int(value))
            except OSError:pass # Offline disappearance never substitutes for proof.
        if selected in ('shutdown','supervisor-death','controller-loss'):
            log=runtime.storage.workspace(runtime.registry.get(ref['job_id']))/'receipts/payload.log'
            while time.time()<end and (not log.exists() or b'cancel-ready' not in log.read_bytes()):time.sleep(.02)
            if not log.exists() or b'cancel-ready' not in log.read_bytes():raise ValueError('descendant fixture not ready')
            if selected=='shutdown':
                if not runtime.shutdown()['complete']:raise ValueError('independent executor shutdown incomplete')
            elif selected=='supervisor-death':
                status,_=runtime.transport.request('POST','/containers/'+result['container_id']+'/kill?signal=KILL')
                if status!=204:raise ValueError('exact supervisor kill acknowledgement unavailable')
            else:
                Path('/evidence/live-job.json').write_text(json.dumps({'execution':ref,'container_id':result['container_id'],
                    'deadline':deadline,'stage_deadline':end}))
                while True:time.sleep(1) # The host intentionally kills this controller.
        result,unknown_observations=observe_native(runtime,ref['job_id'],deadline,sample_memory)
        if result['state']!='stopped' or result.get('output_hold'):raise ValueError('stopped output unavailable')
        inspection=result['stopped_proof']['inspection']
        if selected in ('boundary','agent') and inspection['exit_code']!=0:raise ValueError('synthetic job failed')
        if selected in ('oom','shutdown','supervisor-death') and inspection['exit_code']==0:raise ValueError('interrupted job cannot certify success')
        if selected=='oom' and not (inspection['oom_killed'] or memory_events.get('oom_kill',0)>0):raise ValueError('kernel OOM evidence unavailable')
        supervisor=runtime.storage.supervisor_receipt(runtime.registry.get(ref['job_id']))
        if selected=='supervisor-death' and (supervisor is not None or result['stopped_proof']['evidence_path']!='abnormal'):
            raise ValueError('receipt-free independent abnormal proof required')
        if supervisor is not None and supervisor['descendants_terminated'] is not True:raise ValueError('descendants not stopped')
        artifact=result['result']['output_artifact_id'];metadata=runtime.registry.artifact(artifact,ref)
        content=runtime.registry.content(artifact,ref)
        receipt={k:metadata['metadata'][k] for k in ('manifest','bundle_sha256','byte_count','file_count')}
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder)/'snapshot';import_bundle(content,receipt,root)
            if selected=='boundary':
                report=json.loads((root/'report/results.json').read_text());events=report['events']
                if len(events)!=7 or any(e['outcome']!='passed' for e in events):raise ValueError('independent report mismatch')
                if (root/'task/allowed-edit.txt').read_text()!='synthetic task edit\n':raise ValueError('task edit snapshot mismatch')
            elif selected=='agent':
                import jsonschema
                report=json.loads((root/'report/agent-result.json').read_text())
                jsonschema.validate(report,json.loads(Path('/probe/agent-result.schema.json').read_text()))
                if report['outcome']!='done':raise ValueError('model returned question/stuck')
                if (root/'task/native-proof.txt').read_text()!='isolated model edit\n':raise ValueError('exact model edit unavailable')
                if set(p.name for p in (root/'task').iterdir())!={'README.txt','native-proof.txt'}:raise ValueError('model changed unexpected task files')
            elif (root/'report/results.json').exists():raise ValueError('interrupted fixture unexpectedly published a report')
        if selected=='agent-boundary':
            with runtime.registry.transaction() as connection:
                connection.execute('INSERT INTO events(kind,identity,body) VALUES(?,?,?)',('native_agent_controls',ref['job_id'],json.dumps({'execution':ref,'canaries':selection['canaries'],'host_port':selection['host_port']})))
        issued=(issuer.model(ref['job_id']) if selected=='agent' else issuer.agent_network(ref['job_id']) if selected=='agent-boundary' else issuer.verifier(ref['job_id'])) if issuer else []
        if issuer and not selection.get('campaign'):
            try:issuer.complete()
            except FileNotFoundError:pass # Missing agent checks must not create readiness.
            else:raise ValueError('a verifier-only fixture cannot satisfy complete production readiness')
            if Path(config['preflight_file']).exists():raise ValueError('partial native collection opened admission')
        outcomes.append({'execution':ref,'container_id':result['container_id'],'stopped_proof':result['stopped_proof'],
            'tests':7 if selected=='boundary' else 0,'passed':7 if selected=='boundary' else 0,
            'verification_can_succeed':selected=='boundary' and stage=='verification','memory_events':memory_events,'unknown_readbacks':unknown_observations,
            'output_bundle_sha256':receipt['bundle_sha256']})
        Path('/evidence/result.json').write_text(json.dumps({'passed':True,'case':raw_case,
            'start_ack_seconds':ack_seconds,'outcomes':outcomes,'native_receipt_checks':issued,'readiness_evidence_produced':False},indent=2))
    except Exception:
        # Retain exact registrations and event history, never retry a launch.
        raise
    finally:
        if memory_fd is not None:os.close(memory_fd)
        try:runtime.shutdown()
        finally:runtime.close()


def main(selection_override=None):
    """Compatibility entry for isolated fixture callers, without qualification adapter."""
    run(load_config('/run/factory/executor.json'),
        selection_override or json.loads(Path('/probe/selection.json').read_text()))


class Qualification:
    """Trusted owner probe adapter; never selected by a task context or HTTP API."""
    def runtime(self, config):
        config['admission_enabled']=True  # Fixed probes only; the service is stopped/locked.
        runtime=Runtime(config,admission=lambda:True)
        runtime.jobs.reconcile_all()
        return runtime

    def profile(self, config, selection, stage):
        candidates=[(k,p) for k,p in config['launch_policies'].items()
                    if p['stage']==stage and (not selection.get('native_policy_id') or k==selection['native_policy_id'])]
        if len(candidates)!=1:raise ValueError('One exact protected native policy required')
        policy_id,launch=candidates[0]
        profile=config['profiles'][launch['image_id']+'.'+policy_id]
        if profile['stage']!=stage or profile['policy_id']!=policy_id:
            raise ValueError('Matching protected native profile required')
        return policy_id,launch,profile

    def verifier(self, runtime):
        original_resolve=runtime.storage.resolve_context
        def resolve(job,profile,context):
            original_resolve(job,profile,context)
            return {'command':['/usr/local/bin/python','-I','/opt/factory/harness.py','--start-directory','/workspace','--report','/output/results.json'],
                    'cwd':'/workspace','environment':{'FACTORY_NATIVE_EXPECTED':json.dumps({k:profile[k] for k in ('cpu','memory_mb','pids','task_bytes')})}}
        runtime.storage.resolve_context=resolve


def qualify():
    """Fixed in-container owner qualification entry; retains exclusive service lock."""
    import fcntl
    config=load_config('/run/factory/executor.json')
    selection=json.loads(Path('/probe/selection.json').read_text())
    allowed={'case','campaign','issue_native_receipts','resume_native_collection','native_policy_id','canaries','host_port'}
    if (set(selection)-allowed or selection.get('case') not in ('boundary','agent','agent-boundary') or
            selection.get('campaign') is not True or selection.get('issue_native_receipts') is not True):
        raise ValueError('Fixed qualification selection required')
    fd=os.open(Path(config['state_root'])/'.service.lock',os.O_RDWR|os.O_NOFOLLOW)
    try:
        fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
        run(config,selection,qualification=Qualification())
    finally:os.close(fd)


if __name__=='__main__':qualify()
