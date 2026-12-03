"""Executor authority contracts with a fake Engine, never a real daemon."""
import copy
import hashlib
import json
from pathlib import Path
import sys
import tempfile
import unittest
import uuid

sys.path.insert(0,str(Path(__file__).resolve().parents[3]))
from factory.executor.registry import Registry, Conflict, Held
from factory.executor.jobs import Jobs
from factory.executor.identity import digest, configuration_hash


def reference(deployment):
    return dict(job_id=str(uuid.uuid4()),deployment_id=deployment,attempt_id=str(uuid.uuid4()),
                generation=1,stage='agent',configuration_hash='0'*64)


class Engine:
    def __init__(self):self.calls=[];self.containers={};self.fail=None
    def identity(self):return ('fixture-daemon','fixture-session')
    def create(self,job):
        self.calls.append('create');id=hashlib.sha256(job['execution']['job_id'].encode()).hexdigest()
        self.containers[id]={'id':id,'execution':job['execution'],'running':False,'started':False}
        if self.fail=='create':raise TimeoutError('lost create acknowledgement')
        return id
    def start(self,id):
        self.calls.append('start');self.containers[id].update(running=True,started=True)
        if self.fail=='start':raise TimeoutError('lost start acknowledgement')
    def stop(self,id):
        self.calls.append('stop');self.containers[id]['running']=False
        if self.fail=='stop':raise TimeoutError('lost stop acknowledgement')
    def discover(self,ref):return [copy.deepcopy(v) for v in self.containers.values() if v['execution']['job_id']==ref['job_id']]
    def inspect(self,id):return copy.deepcopy(self.containers.get(id))
    def stopped_proof(self,job,inspection):return inspection.get('proof')


class JobContracts(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name)/'state';self.now=1000;self.deployment=str(uuid.uuid4())
        self.registry=Registry(self.root,self.deployment,'fixture-daemon','fixture-session',clock=lambda:self.now)
        self.engine=Engine();self.jobs=Jobs(self.registry,self.engine)
        self.ref=reference(self.deployment)
        self.config=dict(image_id='agent',policy_id='reviewed',input_artifact_id=str(uuid.uuid4()),
                         workspace_id=str(uuid.uuid4()),context_ref='a'*64)
        self.deadline=1100
        self.ref['configuration_hash']=configuration_hash(self.ref,self.config,self.deadline)
        self.registration=dict(contract_version=1,execution=self.ref,configuration=self.config,deadline=self.deadline)

    def register(self):
        return self.registry.register(self.registration)

    def test_immutable_registration_and_original_deadline_survive_restart(self):
        first=self.register();self.assertEqual(first,self.register())
        reopened=Registry(self.root,self.deployment,'fixture-daemon','fixture-session',clock=lambda:self.now)
        self.assertEqual(reopened.get(self.ref['job_id'])['deadline'],1100)
        altered=copy.deepcopy(self.registration);altered['deadline']=1200
        altered['execution']['configuration_hash']=configuration_hash(altered['execution'],self.config,1200)
        with self.assertRaises(Conflict):reopened.register(altered)
        self.assertEqual((self.root/'registry.sqlite3').stat().st_mode&0o777,0o600)

    def test_original_1800_second_deadline_is_accepted_but_useful_budget_reserves_cleanup(self):
        self.deadline=self.now+1800
        self.ref['configuration_hash']=configuration_hash(self.ref,self.config,self.deadline)
        self.registration.update(deadline=self.deadline)
        job=self.register()
        self.assertEqual(job['deadline'],2800)
        self.assertLessEqual(job['maximum_duration'],1790)
        self.assertAlmostEqual(job['maximum_duration'],1790,places=6)

    def test_attempt_deadline_and_generation_cannot_change_between_jobs(self):
        self.register()
        for deadline,generation in ((1200,1),(1100,2)):
            config=dict(self.config,workspace_id=str(uuid.uuid4()),input_artifact_id=str(uuid.uuid4()))
            ref=dict(self.ref,job_id=str(uuid.uuid4()),generation=generation,stage='verification')
            ref['configuration_hash']=configuration_hash(ref,config,deadline)
            with self.assertRaises(Conflict):self.registry.register({'contract_version':1,'execution':ref,'configuration':config,'deadline':deadline})

    def test_wall_clock_rollback_between_stages_cannot_reset_monotonic_budget(self):
        now=[1000];mono=[10]
        registry=Registry(self.root/'clock',self.deployment,'fixture-daemon','fixture-session',clock=lambda:now[0],monotonic=lambda:mono[0],boot_id='fixture-boot')
        first=registry.register(self.registration);self.assertEqual(first['useful_monotonic_deadline'],100)
        now[0]=900;mono[0]=40
        config=dict(self.config,workspace_id=str(uuid.uuid4()),input_artifact_id=str(uuid.uuid4()))
        ref=dict(self.ref,job_id=str(uuid.uuid4()),stage='verification')
        ref['configuration_hash']=configuration_hash(ref,config,1100)
        second=registry.register({'contract_version':1,'execution':ref,'configuration':config,'deadline':1100})
        self.assertEqual(second['useful_monotonic_deadline'],100);self.assertEqual(second['maximum_duration'],60)

    def test_only_one_live_job_can_claim_resources_and_next_stage_waits_for_proof(self):
        from factory.executor.task_files import export_bundle
        self.register();self.accepted_input();first=self.jobs.start(self.ref['job_id'],self.ref['configuration_hash'])
        config=dict(self.config,workspace_id=str(uuid.uuid4()),input_artifact_id=str(uuid.uuid4()))
        ref=dict(self.ref,job_id=str(uuid.uuid4()),stage='verification')
        ref['configuration_hash']=configuration_hash(ref,config,self.deadline)
        self.registry.register({'contract_version':1,'execution':ref,'configuration':config,'deadline':self.deadline})
        task=Path(self.tmp.name)/'second';task.mkdir();(task/'test.py').write_text('inert')
        data,receipt=export_bundle(task);metadata={'contract_version':1,'execution':ref,'artifact_id':config['input_artifact_id'],'direction':'input',**receipt}
        self.registry.register_artifact(metadata);self.registry.accept_input(metadata['artifact_id'],iter([data]))
        with self.assertRaises(Held):self.jobs.start(ref['job_id'],ref['configuration_hash'])
        self.assertEqual(self.engine.calls,['create','start'])
        id=first['container_id'];self.engine.containers[id].update(running=False,proof=self.proof(id))
        self.assertEqual(self.jobs.observe(self.ref['job_id'])['state'],'stopped')
        self.assertEqual(self.jobs.start(ref['job_id'],ref['configuration_hash'])['state'],'running')

    def test_unreviewed_fields_or_foreign_identity_never_reach_engine(self):
        for key,value in [('mount','/etc'),('argv',['sh']),('environment',{'TOKEN':'x'}),('network','host')]:
            bad=copy.deepcopy(self.registration);bad['configuration'][key]=value
            with self.assertRaises(ValueError):self.registry.register(bad)
        bad=copy.deepcopy(self.registration);bad['execution']['deployment_id']=str(uuid.uuid4())
        with self.assertRaises(ValueError):self.registry.register(bad)
        self.assertEqual(self.engine.calls,[])

    def test_deadlines_and_missing_inputs_fail_before_launch(self):
        self.register()
        with self.assertRaises(Held):self.jobs.start(self.ref['job_id'],self.ref['configuration_hash'])
        self.now=1101
        with self.assertRaises(Held):self.jobs.start(self.ref['job_id'],self.ref['configuration_hash'])
        self.assertEqual(self.engine.calls,[])

    def accepted_input(self):
        from factory.executor.task_files import export_bundle
        task=Path(self.tmp.name)/'input';task.mkdir(exist_ok=True);(task/'code.py').write_text('pass\n')
        bundle,receipt=export_bundle(task)
        metadata=dict(contract_version=1,execution=self.ref,artifact_id=self.config['input_artifact_id'],direction='input',**receipt)
        self.registry.register_artifact(metadata)
        self.registry.accept_input(metadata['artifact_id'],iter([bundle]))

    def test_lost_create_ack_discovers_exact_container_without_second_create_or_start(self):
        self.register();self.accepted_input();self.engine.fail='create'
        self.assertEqual(self.jobs.start(self.ref['job_id'],self.ref['configuration_hash'])['state'],'unknown')
        self.jobs.start(self.ref['job_id'],self.ref['configuration_hash'])
        self.jobs.observe(self.ref['job_id'])
        self.assertEqual(self.engine.calls,['create'])
        self.assertNotEqual(self.registry.get(self.ref['job_id'])['state'],'stopped')

    def test_lost_start_ack_does_not_launch_twice_and_missing_container_holds(self):
        self.register();self.accepted_input();self.engine.fail='start'
        self.assertEqual(self.jobs.start(self.ref['job_id'],self.ref['configuration_hash'])['state'],'unknown')
        self.jobs.start(self.ref['job_id'],self.ref['configuration_hash'])
        self.assertEqual(self.engine.calls,['create','start'])
        self.assertEqual(self.jobs.observe(self.ref['job_id'])['state'],'running')
        self.engine.containers.clear()
        self.assertEqual(self.jobs.observe(self.ref['job_id'])['state'],'unknown')
        self.jobs.start(self.ref['job_id'],self.ref['configuration_hash'])
        self.assertEqual(self.engine.calls,['create','start'])

    def proof(self,container,abnormal=False):
        inspection={'sha256':'a'*64,'running':False,'finished_at':'2026-11-30T00:00:00Z','exit_code':137 if abnormal else 0,'oom_killed':abnormal}
        p=dict(backend='docker-v1',execution=self.ref,daemon_id='fixture-daemon',daemon_session='fixture-session',
               container_id=container,descendants_terminated=True,inspection=inspection,evidence_path='abnormal' if abnormal else 'normal')
        receipt=dict(job_id=self.ref['job_id'],configuration_hash=self.ref['configuration_hash'],sha256='b'*64,descendants_terminated=True)
        if abnormal:
            receipt.pop('descendants_terminated')
            receipt.update(container_id=container,inspection_hash='a'*64,namespace_terminated=True)
        p['executor_recovery_receipt' if abnormal else 'supervisor_receipt']=receipt
        return p

    def test_security_retirement_failure_holds_stopped_output_and_retries_on_recovery(self):
        self.register();self.accepted_input();job=self.jobs.start(self.ref['job_id'],self.ref['configuration_hash'])
        container=job['container_id'];self.engine.containers[container].update(running=False,proof=self.proof(container))
        events=[]
        def retire(job):events.append('retire');raise OSError('synthetic registry failure')
        self.engine.finalize_security=retire
        held=self.jobs.observe(self.ref['job_id'])
        self.assertEqual(held['state'],'stopped');self.assertTrue(held['output_hold']);self.assertTrue(self.registry.unresolved())
        def retire_ok(job):events.append('retired')
        self.engine.finalize_security=retire_ok
        self.jobs.observe(self.ref['job_id'])
        self.assertEqual(events,['retire','retired'])

    def test_terminal_inspection_alone_or_foreign_proof_cannot_stop_job(self):
        self.register();self.accepted_input();job=self.jobs.start(self.ref['job_id'],self.ref['configuration_hash'])
        id=job['container_id'];self.engine.containers[id]['running']=False
        self.assertEqual(self.jobs.observe(self.ref['job_id'])['state'],'unknown')
        bad=self.proof(id);bad['execution']=dict(self.ref,attempt_id=str(uuid.uuid4()))
        self.engine.containers[id]['proof']=bad
        self.assertEqual(self.jobs.observe(self.ref['job_id'])['state'],'unknown')
        self.engine.containers[id]['proof']=self.proof(id)
        self.assertEqual(self.jobs.observe(self.ref['job_id'])['state'],'stopped')
        self.engine.containers.clear()
        self.assertEqual(self.jobs.observe(self.ref['job_id'])['state'],'stopped')

    def test_abnormal_proof_retains_termination_only_and_cancellation_no_restart(self):
        self.register();self.accepted_input();job=self.jobs.start(self.ref['job_id'],self.ref['configuration_hash'])
        id=job['container_id'];self.engine.containers[id]['proof']=self.proof(id,True)
        stopped=self.jobs.stop(self.ref['job_id'],self.ref,'cancellation')
        self.assertEqual(stopped['state'],'stopped')
        self.assertEqual(stopped['stopped_proof']['evidence_path'],'abnormal')
        self.jobs.start(self.ref['job_id'],self.ref['configuration_hash'])
        self.assertEqual(self.engine.calls,['create','start','stop'])

    def test_daemon_change_and_orphan_or_duplicate_discovery_hold(self):
        self.register();self.accepted_input();job=self.jobs.start(self.ref['job_id'],self.ref['configuration_hash'])
        self.engine.identity=lambda:('other-daemon','other-session')
        self.assertEqual(self.jobs.observe(self.ref['job_id'])['state'],'unknown')
        with self.assertRaises(Held):self.jobs.start(self.ref['job_id'],self.ref['configuration_hash'])
        self.assertEqual(self.engine.calls,['create','start'])

    def test_duplicate_or_foreign_discovery_and_expired_registration_never_replace(self):
        self.register();self.accepted_input();job=self.jobs.start(self.ref['job_id'],self.ref['configuration_hash'])
        other=copy.deepcopy(self.engine.containers[job['container_id']]);other['id']='c'*64
        self.engine.containers[other['id']]=other
        self.assertEqual(self.jobs.observe(self.ref['job_id'])['state'],'unknown')
        self.now=1200
        self.jobs.start(self.ref['job_id'],self.ref['configuration_hash'])
        self.assertEqual(self.engine.calls,['create','start'])
        self.assertEqual(self.register()['deadline'],1100)

    def test_artifact_partial_invalid_restage_conflict_and_cross_attempt(self):
        from factory.executor.task_files import export_bundle
        task=Path(self.tmp.name)/'task';task.mkdir();(task/'safe.txt').write_text('safe')
        bundle,receipt=export_bundle(task);id=self.config['input_artifact_id']
        metadata=dict(contract_version=1,execution=self.ref,artifact_id=id,direction='input',**receipt)
        self.registry.register_artifact(metadata)
        def interrupted():
            yield bundle[:100]
            raise OSError('upload interrupted')
        with self.assertRaises(OSError):self.registry.accept_input(id,interrupted())
        self.assertEqual(self.registry.artifact(id)['state'],'staging')
        with self.assertRaises(Held):self.registry.content(id)
        with self.assertRaises(ValueError):self.registry.accept_input(id,iter([bundle+b'x']))
        with self.assertRaises(ValueError):self.registry.accept_input(id,iter([b'0'*len(bundle)]))
        self.registry.accept_input(id,iter([bundle[:500],bundle[500:]]))
        self.assertEqual(self.registry.content(id,self.ref),bundle)
        self.registry.accept_input(id,iter([bundle]))
        altered=copy.deepcopy(metadata);altered['execution']['attempt_id']=str(uuid.uuid4())
        with self.assertRaises(Conflict):self.registry.register_artifact(altered)
        with self.assertRaises(Conflict):self.registry.content(id,altered['execution'])
        self.assertFalse(list(self.registry.artifacts.glob('.upload-*')))

    def test_registry_rejects_foreign_deployment_and_unknown_schema(self):
        import sqlite3
        with self.assertRaises(Conflict):Registry(self.root,str(uuid.uuid4()),'fixture-daemon','fixture-session')
        with sqlite3.connect(self.registry.path) as db:db.execute('PRAGMA user_version=99')
        with self.assertRaises(ValueError):Registry(self.root,self.deployment,'fixture-daemon','fixture-session')

    def test_partial_schema_or_missing_immutable_event_guard_is_refused(self):
        import sqlite3
        with sqlite3.connect(self.registry.path) as db:db.execute('DROP TRIGGER events_no_update')
        with self.assertRaises(ValueError):Registry(self.root,self.deployment,'fixture-daemon','fixture-session')

    def test_output_requires_stop_and_is_immutable_and_bound_to_proof(self):
        from factory.executor.task_files import export_bundle
        task=Path(self.tmp.name)/'output';task.mkdir();(task/'code.py').write_text('output')
        data,receipt=export_bundle(task)
        self.register()
        with self.assertRaises(Held):self.registry.publish_output(self.ref['job_id'],data,receipt)
        self.accepted_input();job=self.jobs.start(self.ref['job_id'],self.ref['configuration_hash'])
        id=job['container_id'];self.engine.containers[id].update(running=False,proof=self.proof(id))
        self.jobs.observe(self.ref['job_id'])
        output=self.registry.publish_output(self.ref['job_id'],data,receipt)
        artifact=output['metadata']['artifact_id']
        self.assertEqual(self.registry.content(artifact,self.ref),data)
        self.assertEqual(output['metadata']['stopped_proof_hash'],digest(self.registry.get(self.ref['job_id'])['stopped_proof']))
        self.assertEqual(self.registry.publish_output(self.ref['job_id'],data,receipt),output)
        (task/'code.py').write_text('changed');other,changed=export_bundle(task)
        with self.assertRaises(Conflict):self.registry.publish_output(self.ref['job_id'],other,changed)
        self.assertEqual(self.registry.content(artifact,self.ref),data)

    def test_concurrent_starts_claim_once_and_stop_before_start_cannot_launch(self):
        from concurrent.futures import ThreadPoolExecutor
        self.register();self.accepted_input()
        with ThreadPoolExecutor(max_workers=2) as pool:
            results=list(pool.map(lambda _:self.jobs.start(self.ref['job_id'],self.ref['configuration_hash']),range(2)))
        self.assertEqual(self.engine.calls,['create','start'])
        self.assertEqual([j['state'] for j in results],['running','running'])
        # An unlaunched registered job has no fabricated stopped proof.
        self.setUp();self.register();self.accepted_input()
        self.assertEqual(self.jobs.stop(self.ref['job_id'],self.ref,'cancellation')['state'],'unknown')
        with self.assertRaises(Held):self.jobs.start(self.ref['job_id'],self.ref['configuration_hash'])
        self.assertEqual(self.engine.calls,[])

    def test_deadline_exhaustion_during_create_does_not_start(self):
        self.register();self.accepted_input();create=self.engine.create
        def slow_create(job):
            id=create(job);self.now=1101;return id
        self.engine.create=slow_create
        result=self.jobs.start(self.ref['job_id'],self.ref['configuration_hash'])
        self.assertEqual(result['state'],'unknown');self.assertEqual(self.engine.calls,['create'])

    def test_orphan_inventory_blocks_admission_without_adopting_or_relaunching(self):
        self.register();self.accepted_input()
        orphan=reference(self.deployment)
        self.engine.inventory=lambda:[{'id':'c'*64,'execution':orphan,'running':True}]
        result=self.jobs.reconcile_all()
        self.assertFalse(result['ready']);self.assertTrue(self.registry.unresolved())
        self.assertEqual(self.engine.calls,[])
        self.assertEqual(len(self.registry.all()),1)
        # Disappearance alone cannot establish descendant termination or clear
        # the previously observed live orphan ownership.
        self.engine.inventory=lambda:[]
        self.assertFalse(self.jobs.reconcile_all()['ready'])

    def test_resource_profile_rejects_missing_quota_unreviewed_ids_and_inherited_authority(self):
        from factory.executor.profiles import Profiles
        profiles=Profiles(self.deployment,Path(self.tmp.name)/'storage',{
            'agent':{'image':'example.invalid/agent@sha256:'+'a'*64,'stage':'agent','policy_id':'reviewed',
                     'cpu':1,'memory_mb':256,'pids':64,'scratch_bytes':1048576,'output_bytes':1048576,'task_bytes':1048576}})
        self.register();job=self.registry.get(self.ref['job_id'])
        with self.assertRaises(Held):profiles.launch(job,quota=None)
        quota={'workspace_id':self.config['workspace_id'],'job_id':self.ref['job_id'],'bytes':1048576,'enforced':True,'receipt_hash':'b'*64}
        spec=profiles.launch(job,quota=quota)
        host=spec['HostConfig']
        self.assertEqual(host['Memory'],256*1024*1024);self.assertEqual(host['PidsLimit'],64)
        self.assertEqual(host['NanoCpus'],1000000000);self.assertEqual(host['CapDrop'],['ALL'])
        self.assertTrue(host['ReadonlyRootfs']);self.assertEqual(host['RestartPolicy'],{'Name':'no'})
        self.assertEqual(host['SecurityOpt'],['no-new-privileges:true'])
        self.assertFalse(host['Privileged']);self.assertFalse(host['PortBindings'])
        self.assertEqual(spec['Entrypoint'],['/usr/local/bin/python','-I','/opt/factory/supervisor.py'])
        self.assertTrue(all(self.config['workspace_id'] in m['Source'] for m in host['Mounts']))
        bad=copy.deepcopy(job);bad['registration']['configuration']['image_id']='unreviewed'
        with self.assertRaises(ValueError):profiles.launch(bad,quota=quota)
        quota['bytes']=2*1048576
        with self.assertRaises(Held):profiles.launch(job,quota=quota)

    def test_missing_descendant_evidence_and_malformed_inventory_remain_held(self):
        self.register();self.accepted_input();job=self.jobs.start(self.ref['job_id'],self.ref['configuration_hash'])
        id=job['container_id'];bad=self.proof(id,True);bad['executor_recovery_receipt']['namespace_terminated']=False
        self.engine.containers[id].update(running=False,proof=bad)
        self.assertEqual(self.jobs.observe(self.ref['job_id'])['state'],'unknown')
        self.assertNotIn('stopped_proof',self.registry.get(self.ref['job_id']))
        self.engine.inventory=lambda:[{'id':'c'*64,'execution':{'deployment_id':'unrecognized'}}]
        self.assertFalse(self.jobs.reconcile_all()['ready'])
        self.engine.inventory=lambda:[]
        self.assertFalse(self.jobs.reconcile_all()['ready'])

    def test_verification_profile_has_no_network_or_network_admin_capability(self):
        from factory.executor.profiles import Profiles
        profile={'image':'example.invalid/verifier@sha256:'+'a'*64,'stage':'verification','policy_id':'reviewed',
                 'cpu':1,'memory_mb':256,'pids':64,'scratch_bytes':1048576,'output_bytes':1048576,'task_bytes':1048576}
        profiles=Profiles(self.deployment,Path(self.tmp.name)/'storage',{'verify':profile})
        self.ref['stage']='verification';self.config['image_id']='verify'
        self.ref['configuration_hash']=configuration_hash(self.ref,self.config,self.deadline)
        self.register();job=self.registry.get(self.ref['job_id'])
        quota={'workspace_id':self.config['workspace_id'],'job_id':self.ref['job_id'],'bytes':1048576,'enforced':True,'receipt_hash':'b'*64}
        host=profiles.launch(job,quota=quota)['HostConfig']
        self.assertEqual(host['NetworkMode'],'none');self.assertNotIn('NET_ADMIN',host['CapAdd'])
        for key,value in [('cpu',True),('memory_mb',float('nan')),('pids',0),('scratch_bytes',1),('bind','/etc')]:
            with self.assertRaises(ValueError):Profiles(self.deployment,Path(self.tmp.name)/'storage',{'verify':{**profile,key:value}})


    def test_same_image_can_have_distinct_reviewed_suite_profiles(self):
        from factory.executor.profiles import Profiles
        self.register();job=self.registry.get(self.ref['job_id'])
        p={'image':'example.invalid/agent@sha256:'+'a'*64,'stage':'agent','policy_id':'one','cpu':1,'memory_mb':128,
            'pids':32,'scratch_bytes':1048576,'output_bytes':1048576,'task_bytes':1048576}
        profiles=Profiles(self.deployment,self.root/'storage',{'agent.one':p,'agent.two':{**p,'policy_id':'two','cpu':2}})
        job['registration']['configuration'].update(image_id='agent',policy_id='one')
        self.assertEqual(profiles.selected(job)['cpu'],1)
        job['registration']['configuration']['policy_id']='two';self.assertEqual(profiles.selected(job)['cpu'],2)
        job['registration']['configuration']['policy_id']='unreviewed'
        with self.assertRaises(ValueError):profiles.selected(job)

if __name__=='__main__':unittest.main()
