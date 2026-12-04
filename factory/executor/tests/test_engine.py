"""Unix Engine boundary and exact profile/receipt binding; no Docker writes."""
import copy
import json
from pathlib import Path
import sys
import tempfile
import unittest
import uuid
sys.path.insert(0,str(Path(__file__).resolve().parents[3]))
from factory.executor.engine import Engine, UnixHTTP, EngineFailure,digest_reference
from factory.executor.registry import Registry,Held
from factory.executor.profiles import Profiles
from factory.executor.identity import configuration_hash
from test_jobs import reference


class Transport:
    def __init__(self):self.calls=[];self.entries=[];self.raw=None;self.lose_create=False
    def request(self,method,path,body=None,*,timeout=5):
        self.calls.append((method,path,copy.deepcopy(body)))
        if path=='/info':return 200,{'ID':'fixture-daemon','SecurityOptions':['name=rootless'],'CgroupVersion':'2','LiveRestoreEnabled':False}
        if path.startswith('/images/'):
            return 200,{'Id':'sha256:'+'c'*64,'RepoDigests':['example.invalid/verifier@sha256:'+'a'*64],'Config':{'Env':['PATH=/usr/local/bin:/usr/bin:/bin']}}
        if path.startswith('/containers/json'):return 200,copy.deepcopy(self.entries)
        if method=='POST' and path.startswith('/containers/create'):
            self.spec=copy.deepcopy(body)
            if self.lose_create:raise TimeoutError('ack lost')
            return 201,{'Id':'d'*64}
        if method=='GET' and path.startswith('/containers/'):
            return (200,copy.deepcopy(self.raw)) if self.raw else (404,{})
        if method=='POST':return 204,None
        raise AssertionError('unexpected Engine request')


class Storage:
    def __init__(self):self.quota=None;self.receipt=None
    def prepare(self,job,profile):return self.quota
    def supervisor_receipt(self,job):return self.receipt


class EngineContracts(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.root=Path(self.tmp.name)
        self.deployment=str(uuid.uuid4());self.registry=Registry(self.root/'state',self.deployment,'fixture-daemon','fixture-session',clock=lambda:1000)
        self.profiles=Profiles(self.deployment,self.root/'storage',{'verify':{'image':'example.invalid/verifier@sha256:'+'a'*64,
            'stage':'verification','policy_id':'reviewed','cpu':1,'memory_mb':256,'pids':64,'scratch_bytes':1048576,'output_bytes':1048576,'task_bytes':1048576}})
        self.ref=reference(self.deployment);self.ref['stage']='verification'
        self.config={'image_id':'verify','policy_id':'reviewed','input_artifact_id':str(uuid.uuid4()),'workspace_id':str(uuid.uuid4()),'context_ref':'b'*64}
        self.ref['configuration_hash']=configuration_hash(self.ref,self.config,1100)
        self.job=self.registry.register({'contract_version':1,'execution':self.ref,'configuration':self.config,'deadline':1100})
        self.transport=Transport();self.storage=Storage()
        self.engine=Engine(self.registry,self.profiles,self.transport,session_probe=lambda:'fixture-session',storage=self.storage,
            ready=lambda:True,termination_probe=lambda job,inspection:{'job_id':self.ref['job_id'],'configuration_hash':self.ref['configuration_hash'],
                'container_id':'d'*64,'namespace_terminated':True,'sha256':'e'*64})

    def create(self):
        self.storage.quota={'workspace_id':self.config['workspace_id'],'job_id':self.ref['job_id'],'bytes':1048576,'enforced':True,'receipt_hash':'f'*64}
        # Mimic Jobs' durable once-only claim (without executing a real payload).
        with self.registry.transaction() as db:
            self.job.update(launch_claimed=True)
            self.registry._write(db,'jobs',self.ref['job_id'],self.job,'fixture_launch_intent')
        id=self.engine.create(self.job)
        self.job=self.registry.transition(self.ref['job_id'],'created',container_id=id)
        spec=self.transport.spec
        self.transport.raw={'Id':id,'Image':'sha256:'+'c'*64,'Config':{**copy.deepcopy(spec),'Env':['PATH=/usr/local/bin:/usr/bin:/bin']},
            'HostConfig':copy.deepcopy(spec['HostConfig']),'Mounts':[{'Type':'bind','Source':m['Source'],'Destination':m['Target'],'RW':not m['ReadOnly']} for m in spec['HostConfig']['Mounts']],
            'State':{'Running':False,'Paused':False,'Restarting':False,'Pid':0,'Status':'exited','ExitCode':0,'OOMKilled':False,'StartedAt':'2026-11-30T00:00:00Z','FinishedAt':'2026-11-30T00:00:01Z'}}
        return id

    def test_no_launch_without_readiness_quota_or_durable_claim(self):
        with self.assertRaises(Held):self.engine.create(self.job)
        self.assertFalse(any(m=='POST' for m,p,b in self.transport.calls))
        self.engine.ready=lambda:False
        with self.assertRaises(Held):self.engine.create(self.job)

    def test_create_persists_exact_spec_and_uses_reviewed_image_no_pull(self):
        self.create();calls=self.transport.calls
        posts=[(p,b) for m,p,b in calls if m=='POST'];self.assertEqual(len(posts),1)
        self.assertTrue(posts[0][0].startswith('/containers/create?name=factory-job-'))
        self.assertEqual(posts[0][1]['HostConfig']['NetworkMode'],'none')
        with self.registry.transaction() as db:
            self.assertEqual(db.execute("SELECT count(*) FROM events WHERE kind='launch_profile'").fetchone()[0],1)
        self.assertFalse(any('/images/create' in p for m,p,b in calls))

    def test_foreign_inspection_mount_caps_image_or_environment_never_matches(self):
        id=self.create();original=copy.deepcopy(self.transport.raw)
        for mutate in [lambda r:r['HostConfig'].update(Privileged=True),lambda r:r['Mounts'][0].update(Source='/etc'),
            lambda r:r['HostConfig']['CapAdd'].append('SYS_ADMIN'),lambda r:r.update(RestartCount=1),
            lambda r:r['HostConfig']['Tmpfs'].update({'/tmp':'rw,size=99999999'}),
            lambda r:r.update(Image='sha256:'+'f'*64),lambda r:r['Config'].update(Env=['TOKEN=forbidden']),
            lambda r:r['Config']['Labels'].update({'factory.configuration_hash':'0'*64})]:
            self.transport.raw=copy.deepcopy(original);mutate(self.transport.raw)
            with self.assertRaises(Held):self.engine.inspect(id)
        self.transport.raw=original;self.assertEqual(self.engine.inspect(id)['execution'],self.ref)

    def test_terminal_inspection_requires_independent_namespace_proof(self):
        id=self.create();inspection=self.engine.inspect(id)
        self.engine.termination_probe=None
        self.assertIsNone(self.engine.stopped_proof(self.job,inspection))
        self.assertFalse(any('/start' in p for m,p,b in self.transport.calls))

    def test_supervisor_receipt_normal_or_missing_receipt_abnormal_never_fakes_success(self):
        id=self.create();inspection=self.engine.inspect(id)
        abnormal=self.engine.stopped_proof(self.job,inspection)
        self.assertEqual(abnormal['evidence_path'],'abnormal')
        self.storage.receipt={'version':1,'job_id':self.ref['job_id'],'configuration_hash':self.ref['configuration_hash'],
            'exit_code':0,'descendants_terminated':True}
        normal=self.engine.stopped_proof(self.job,inspection)
        self.assertEqual(normal['evidence_path'],'normal')
        self.storage.receipt['job_id']=str(uuid.uuid4())
        self.assertEqual(self.engine.stopped_proof(self.job,inspection)['evidence_path'],'abnormal')

    def test_normal_protected_completion_survives_lost_cgroup_observation(self):
        id=self.create();inspection=self.engine.inspect(id)
        self.engine.termination_probe=None
        self.storage.receipt={'version':1,'job_id':self.ref['job_id'],
            'configuration_hash':self.ref['configuration_hash'],
            'exit_code':0,'descendants_terminated':True}
        self.assertEqual(self.engine.stopped_proof(self.job,inspection)['evidence_path'],'normal')
        for field,value in [('job_id',str(uuid.uuid4())),('configuration_hash','0'*64),
                ('exit_code',1),('descendants_terminated',False)]:
            valid=copy.deepcopy(self.storage.receipt);self.storage.receipt[field]=value
            self.assertIsNone(self.engine.stopped_proof(self.job,inspection))
            self.storage.receipt=valid
        self.storage.receipt=None
        self.assertIsNone(self.engine.stopped_proof(self.job,inspection))

    def test_daemon_session_or_rootless_mismatch_blocks_effects(self):
        self.engine.session_probe=lambda:'changed'
        with self.assertRaises(Held):self.engine.identity()
        self.assertFalse(any(m=='POST' for m,p,b in self.transport.calls))

    def test_docker_hub_digest_aliases_normalize_without_relaxing_digest_identity(self):
        hash='@sha256:'+'a'*64
        expected='docker.io/library/python'+hash
        for name in ('python','library/python','docker.io/python','docker.io/library/python','index.docker.io/library/python'):
            self.assertEqual(digest_reference(name+hash),expected)
        self.assertNotEqual(digest_reference('example.invalid/library/python'+hash),expected)
        self.assertNotEqual(digest_reference('python@sha256:'+'b'*64),expected)
        with self.assertRaises(ValueError):digest_reference('python:latest')

    def test_engine_create_lost_ack_is_fenced_by_the_durable_job_claim(self):
        from factory.executor.jobs import Jobs
        from factory.executor.task_files import export_bundle
        task=self.root/'input';task.mkdir();(task/'fixture').write_text('inert')
        data,receipt=export_bundle(task)
        metadata={'contract_version':1,'execution':self.ref,'artifact_id':self.config['input_artifact_id'],'direction':'input',**receipt}
        self.registry.register_artifact(metadata);self.registry.accept_input(metadata['artifact_id'],iter([data]))
        self.storage.quota={'workspace_id':self.config['workspace_id'],'job_id':self.ref['job_id'],'bytes':1048576,'enforced':True,'receipt_hash':'f'*64}
        self.transport.lose_create=True;jobs=Jobs(self.registry,self.engine)
        self.assertEqual(jobs.start(self.ref['job_id'],self.ref['configuration_hash'])['state'],'unknown')
        jobs.start(self.ref['job_id'],self.ref['configuration_hash'])
        self.assertEqual(len([c for c in self.transport.calls if c[0]=='POST']),1)

    def test_namespace_capture_and_durable_inspection_precede_payload_acknowledgement(self):
        id=self.create();state=self.transport.raw['State']
        state.update(Status='created',StartedAt='0001-01-01T00:00:00Z',FinishedAt='0001-01-01T00:00:00Z')
        events=[];ref=self.ref;transport=self.transport;original=transport.request;registry=self.registry
        def request(method,path,body=None,**kwargs):
            if path.endswith('/start'):
                transport.raw['State'].update(Status='running',Running=True,Pid=42,StartedAt='2026-11-30T00:00:00Z')
            return original(method,path,body,**kwargs)
        transport.request=request
        class Probe:
            def capture(self,job,inspection):
                events.append('capture')
                return {'job_id':ref['job_id'],'container_id':id,'configuration_hash':ref['configuration_hash'],'namespace_held':True,'sha256':'e'*64}
        self.engine.termination_probe=Probe()
        def acknowledge(job,inspection):
            with registry.transaction() as db:
                row=db.execute("SELECT body FROM events WHERE kind='pre_execution_inspection' AND identity=?",(ref['job_id'],)).fetchone()
            self.assertIsNotNone(row);self.assertEqual(json.loads(row[0])['inspection_hash'],inspection['inspection_hash'])
            events.append('acknowledge')
        self.storage.acknowledge_supervisor=acknowledge
        self.engine.start(id)
        self.assertEqual(events,['capture','acknowledge'])


if __name__=='__main__':unittest.main()


class RetirementTransport(unittest.TestCase):
    def test_only_exact_bodyless_network_or_container_delete_reaches_socket_identity_check(self):
        import socket
        tmp=tempfile.TemporaryDirectory();self.addCleanup(tmp.cleanup)
        path=Path(tmp.name)/'engine.sock';sock=socket.socket(socket.AF_UNIX,socket.SOCK_STREAM)
        self.addCleanup(sock.close);sock.bind(str(path));client=UnixHTTP(path);path.unlink()
        with self.assertRaises(EngineFailure):client.request('DELETE','/networks/'+'a'*64)
        with self.assertRaises(EngineFailure):client.request('DELETE','/containers/'+'a'*64)
        for path,body in [('/containers/'+'a'*64+'?force=true',None),('/networks/name',None),('/networks/'+'a'*64+'?force=true',None),('/networks/'+'a'*64,{'force':True})]:
            with self.assertRaises(ValueError):client.request('DELETE',path,body)
