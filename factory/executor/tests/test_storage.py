"""Private staging/snapshot contracts. Quota enforcement is a fake adapter here."""
import json
from pathlib import Path
import sys
import tempfile
import unittest
import uuid
sys.path.insert(0,str(Path(__file__).resolve().parents[3]))
from factory.executor.storage import Storage,QuotaPool
from factory.executor.registry import Registry,Held,Conflict
from factory.executor.identity import digest,configuration_hash
from factory.executor.task_files import export_bundle,import_bundle
from test_jobs import reference
import test_jobs as proof_fixture


class Quotas:
    def __init__(self,root,deployment):self.root=root;self.deployment=deployment;self.calls=0
    def allocate(self,job,limit):
        self.calls+=1;workspace=job['registration']['configuration']['workspace_id']
        path=self.root/self.deployment/workspace;path.mkdir(mode=0o700,parents=True)
        return {'workspace_id':workspace,'job_id':job['execution']['job_id'],'bytes':limit,'enforced':True,'receipt_hash':'b'*64}


class StorageContracts(unittest.TestCase):
    def setUp(self):
        # Capacity is a synthetic dependency here, just like the quota adapter.
        # Do not require the verifier's bounded /tmp to expose host free space.
        from types import SimpleNamespace
        from unittest.mock import patch
        capacity=patch('os.statvfs',return_value=SimpleNamespace(f_bavail=4*1024**3,f_frsize=1))
        capacity.start();self.addCleanup(capacity.stop)
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.root=Path(self.tmp.name)
        self.deployment=str(uuid.uuid4());self.registry=Registry(self.root/'state',self.deployment,'fixture-daemon','fixture-session',clock=lambda:1000)
        self.ref=reference(self.deployment);self.profile={'image':'example.invalid/agent@sha256:'+'a'*64,'stage':'agent','policy_id':'reviewed',
            'cpu':1,'memory_mb':256,'pids':64,'scratch_bytes':1048576,'output_bytes':1048576,'task_bytes':1048576}
        self.context={'version':1,'attempt_id':self.ref['attempt_id'],'stage':'agent','stage_deadline':1080,'attempt_deadline':1100,'image':self.profile['image']}
        self.config={'image_id':'agent','policy_id':'reviewed','input_artifact_id':str(uuid.uuid4()),'workspace_id':str(uuid.uuid4()),'context_ref':digest(self.context)}
        self.ref['configuration_hash']=configuration_hash(self.ref,self.config,1100)
        self.job=self.registry.register({'contract_version':1,'execution':self.ref,'configuration':self.config,'deadline':1100})
        self.quota=Quotas(self.root/'storage',self.deployment)
        self.storage=Storage(self.registry,self.root/'storage',self.quota,
            resolve_context=lambda job,profile,context:{'command':['/usr/local/bin/codex'],'environment':{}},payload_owner=lambda path:None,network_policy=lambda job:{'version':1,'gateway_ipv4':'172.31.2.3','gateway_port':8080},capability_context=lambda job,deadline:{'FACTORY_JOB_CAPABILITY':'a'*43})

    def upload(self,escaping=False):
        root=self.root/'input';root.mkdir();(root/'task').mkdir();(root/'task/code.py').write_text('safe source')
        (root/'context.json').write_text(json.dumps(self.context))
        if escaping:(root/'task/escape').symlink_to('../context.json')
        data,receipt=export_bundle(root)
        self.registry.register_artifact({'contract_version':1,'execution':self.ref,'artifact_id':self.config['input_artifact_id'],'direction':'input',**receipt})
        self.registry.accept_input(self.config['input_artifact_id'],iter([data]))

    def prepare(self):self.upload();return self.storage.prepare(self.job,self.profile)

    def test_owner_expired_payload_is_explicitly_missing_even_before_unlink(self):
        from factory.executor.registry import Missing
        self.upload()
        id = self.config['input_artifact_id']
        with self.registry.transaction() as db:
            db.execute('INSERT INTO events(kind,identity,body) VALUES(?,?,?)',
                       ('artifact_expired', id, json.dumps({'job_id': self.ref['job_id']})))
        with self.assertRaisesRegex(Missing, 'expired'):
            self.registry.content(id, self.ref)

    def test_input_context_and_task_are_separated_from_protected_configuration(self):
        quota=self.prepare();root=self.storage.workspace(self.job)
        self.assertEqual((root/'task/code.py').read_text(),'safe source')
        self.assertFalse((root/'task/context.json').exists())
        self.assertEqual((root/'control').stat().st_mode&0o777,0o700)
        control=json.loads((root/'control/job.json').read_text())
        self.assertEqual(control['execution'],self.ref);self.assertEqual(control['deadline'],1100)
        self.assertEqual(control['command'],['/usr/local/bin/codex'])
        self.assertEqual(self.storage.prepare(self.job,self.profile),quota);self.assertEqual(self.quota.calls,1)

    def test_agent_network_policy_is_bound_and_changes_hold(self):
        self.prepare();control=json.loads((self.storage.workspace(self.job)/'control/job.json').read_text())
        self.assertEqual(control['network_policy']['gateway_ipv4'],'172.31.2.3')
        self.storage.network_policy=lambda job:{'version':1,'gateway_ipv4':'172.31.2.4','gateway_port':8080}
        with self.assertRaises(Held):self.storage.prepare(self.job,self.profile)

    def test_missing_context_resolver_and_unaccepted_input_fail_before_quota_allocation(self):
        with self.assertRaises(Held):self.storage.prepare(self.job,self.profile)
        self.upload();self.storage.resolve_context=None
        with self.assertRaises(Held):self.storage.prepare(self.job,self.profile)
        self.assertEqual(self.quota.calls,0)

    def test_task_links_safe_for_outer_bundle_cannot_escape_the_task_mount(self):
        self.upload(escaping=True)
        with self.assertRaises(ValueError):self.storage.prepare(self.job,self.profile)
        self.assertFalse((self.storage.workspace(self.job)/'control/job.json').exists())

    def test_context_hash_or_image_mismatch_never_becomes_ready(self):
        self.context['image']='other.invalid/image@sha256:'+'f'*64;self.upload()
        with self.assertRaises(ValueError):self.storage.prepare(self.job,self.profile)
        self.assertEqual(self.quota.calls,0)

    def stopped(self):
        self.registry.transition(self.ref['job_id'],'created',container_id='f'*64)
        fixture=proof_fixture.JobContracts();fixture.ref=self.ref;proof=fixture.proof('f'*64)
        return self.registry.transition(self.ref['job_id'],'stopped',proof=proof)

    def test_snapshot_rejects_insufficient_capacity_even_with_fake_quota_adapter(self):
        from unittest.mock import patch
        from types import SimpleNamespace
        self.prepare();job=self.stopped()
        with patch('os.statvfs',return_value=SimpleNamespace(f_bavail=1,f_frsize=1)):
            with self.assertRaisesRegex(Held,'snapshot host storage reserve unavailable'):
                self.storage.snapshot(job)

    def test_snapshot_is_stopped_only_and_preserves_original_source_identity(self):
        self.prepare();root=self.storage.workspace(self.job)
        (root/'output/agent-result.json').write_text('{"outcome":"fixture"}')
        with self.assertRaises(Held):self.storage.snapshot(self.job)
        job=self.stopped();artifact=self.storage.snapshot(job)
        data=self.registry.content(artifact['metadata']['artifact_id'],self.ref)
        dest=self.root/'download';import_bundle(data,{k:artifact['metadata'][k] for k in ('manifest','bundle_sha256','byte_count','file_count')},dest)
        self.assertTrue((dest/'task/code.py').is_file());self.assertTrue((dest/'report/agent-result.json').is_file())
        self.assertFalse((dest/'control').exists());self.assertFalse((dest/'receipts').exists())
        self.assertEqual(self.storage.snapshot(job),artifact)
        (root/'task/code.py').write_text('changed after snapshot')
        with self.assertRaises(Conflict):self.storage.snapshot(job)

    def test_untrusted_output_symlinks_and_protected_receipt_symlinks_are_refused(self):
        self.prepare();root=self.storage.workspace(self.job)
        (root/'output/link').symlink_to('../control/job.json')
        with self.assertRaises(ValueError):self.storage.snapshot(self.stopped())
        (root/'receipts/supervisor.json').symlink_to(root/'control/job.json')
        with self.assertRaises(ValueError):self.storage.supervisor_receipt(self.job)

    def test_unprovisioned_quota_pool_has_no_unlimited_directory_fallback(self):
        with self.assertRaises((ValueError,FileNotFoundError,Held)):QuotaPool(self.registry,self.root/'unprovisioned')

    def pool(self):
        root=self.root/'pool';root.mkdir(mode=0o700);(root/'.pool').mkdir(mode=0o700)
        slot=root/'.pool/slot-0001';slot.mkdir(mode=0o700);st=slot.stat()
        marker={'version':1,'deployment_id':self.deployment,'slots':{'slot-0001':{'driver':'btrfs-qgroup','quota_id':'0/123',
            'limit_bytes':1048576,'device':st.st_dev,'inode':st.st_ino,'owner_receipt_hash':'a'*64}}}
        file=root/'.deployment.json';file.write_text(json.dumps(marker));file.chmod(0o600)
        return QuotaPool(self.registry,root),root

    def retention_job(self):
        from unittest.mock import patch
        from types import SimpleNamespace
        from factory.executor.jobs import Jobs
        pool,root=self.pool();self.storage.root=root;self.storage.quotas=pool
        result=SimpleNamespace(stdout=b'{"quota_denial":"EDQUOT","written_bytes":1048576,"limit_bytes":1048576}')
        with patch('factory.executor.storage.subprocess.run',return_value=result):self.prepare()
        self.storage.snapshot(self.stopped());job=self.registry.get(self.ref['job_id'])
        engine=SimpleNamespace(storage=self.storage,identity=lambda:('fixture-daemon','fixture-session'),
            inspect=lambda id:{'id':id,'execution':self.ref,'running':False},finalize_security=lambda job:None)
        return root,job,Jobs(self.registry,engine)

    def test_acknowledged_output_returns_exact_slot_and_preserves_history_and_bytes(self):
        root,job,jobs=self.retention_job();id=self.ref['job_id'];artifact=job['result']['output_artifact_id']
        sha=job['result']['output_receipt']['bundle_sha256'];before=self.registry.content(artifact,self.ref)
        workspace=self.storage.workspace(job);identity=(workspace.stat().st_dev,workspace.stat().st_ino)
        outside=self.root/'outside';outside.write_text('retained');(workspace/'task/link').symlink_to(outside)
        self.assertTrue(jobs.acknowledge_output(id,self.ref,artifact,sha)['workspace_returned'])
        slot=root/'.pool/slot-0001';self.assertEqual((slot.stat().st_dev,slot.stat().st_ino),identity)
        self.assertEqual(list(slot.iterdir()),[]);self.assertEqual(outside.read_text(),'retained')
        self.assertEqual(self.registry.content(artifact,self.ref),before)
        self.assertEqual(self.registry.get(id)['stopped_proof'],job['stopped_proof'])
        self.assertTrue((self.registry.root/'retired'/id/'manifest.json').exists())
        # Retry after allocation to another workspace never clears the reused slot.
        slot.rename(root/'next-workspace');(root/'next-workspace/live').write_text('new job')
        self.assertTrue(jobs.acknowledge_output(id,self.ref,artifact,sha)['workspace_returned'])
        self.assertEqual((root/'next-workspace/live').read_text(),'new job')

    def test_live_container_wrong_acknowledgement_and_output_hold_cannot_clear_workspace(self):
        root,job,jobs=self.retention_job();id=self.ref['job_id'];artifact=job['result']['output_artifact_id'];sha=job['result']['output_receipt']['bundle_sha256']
        with self.assertRaises(Conflict):jobs.acknowledge_output(id,self.ref,artifact,'0'*64)
        jobs.engine.inspect=lambda id:{'id':id,'execution':self.ref,'running':True}
        with self.assertRaises(Held):jobs.acknowledge_output(id,self.ref,artifact,sha)
        self.registry.hold_output(id)
        with self.assertRaises(Held):jobs.acknowledge_output(id,self.ref,artifact,sha)
        self.assertTrue(self.storage.workspace(job).exists());self.assertFalse((root/'.pool/slot-0001').exists())

    def test_interrupted_slot_publication_resumes_without_repeating_cleanup(self):
        from unittest.mock import patch
        root,job,jobs=self.retention_job();id=self.ref['job_id'];artifact=job['result']['output_artifact_id'];sha=job['result']['output_receipt']['bundle_sha256']
        original=Path.rename
        def fail_publication(path,target):
            if path.name=='.returning-'+id:raise OSError('synthetic interrupted publication')
            return original(path,target)
        with patch.object(Path,'rename',fail_publication),self.assertRaises(OSError):
            jobs.acknowledge_output(id,self.ref,artifact,sha)
        self.assertTrue((root/'.pool'/('.returning-'+id)).exists())
        self.assertTrue(jobs.acknowledge_output(id,self.ref,artifact,sha)['workspace_returned'])
        self.assertEqual(list((root/'.pool/slot-0001').iterdir()),[])

    def test_pool_checks_kernel_denial_and_binds_immutable_slot_without_reuse(self):
        from unittest.mock import patch
        from types import SimpleNamespace
        pool,root=self.pool()
        result=SimpleNamespace(stdout=b'{"quota_denial":"EDQUOT","written_bytes":1048576,"limit_bytes":1048576}')
        with patch('factory.executor.storage.subprocess.run',return_value=result) as run:
            quota=pool.allocate(self.job,1048576)
            self.assertTrue(quota['enforced']);self.assertEqual(run.call_args.kwargs['env'],{'LANG':'C.UTF-8'})
            self.assertLessEqual(run.call_args.kwargs['timeout'],30)
            self.assertEqual(pool.allocate(self.job,1048576),quota);self.assertEqual(run.call_count,1)
        self.assertFalse((root/'.pool/slot-0001').exists())
        self.assertTrue((root/self.deployment/self.config['workspace_id']).is_dir())

    def test_quota_failure_retains_assignment_and_cannot_fall_back_or_reset(self):
        from unittest.mock import patch
        import subprocess
        pool,root=self.pool()
        with patch('factory.executor.storage.subprocess.run',side_effect=subprocess.TimeoutExpired('private fixture',30)) as run:
            with self.assertRaises(Held):pool.allocate(self.job,1048576)
            with self.assertRaises(Held):pool.allocate(self.job,1048576)
            self.assertEqual(run.call_count,1)
        self.assertTrue((root/self.deployment/self.config['workspace_id']).is_dir())

    def test_snapshot_failure_keeps_stopped_proof_and_holds_admission_until_exact_repair(self):
        from factory.executor.jobs import Jobs
        self.prepare();job=self.stopped();storage=self.storage;registry=self.registry
        class Finalizer:
            fail=True
            def finalize_output(self,job):
                if self.fail:raise Held('fixture snapshot unavailable')
                storage.snapshot(job);return registry.get(job['execution']['job_id'])
        engine=Finalizer();jobs=Jobs(self.registry,engine)
        held=jobs.observe(self.ref['job_id'])
        self.assertTrue(held.get('output_hold'));self.assertEqual(held['stopped_proof'],job['stopped_proof'])
        self.assertTrue(self.registry.unresolved())
        engine.fail=False;ready=jobs.observe(self.ref['job_id'])
        self.assertNotIn('output_hold',ready);self.assertIn('output_artifact_id',ready['result'])
        self.assertFalse(self.registry.unresolved())

    def test_quota_probe_accepts_edquot_but_not_full_disk_or_file_size_failures(self):
        import errno
        from unittest.mock import patch
        from factory.executor.quota_probe import probe
        directory=self.root/'probe';directory.mkdir()
        # Mock writes and rlimits: never change this test process's hard limits
        # or perform exhaustion on the host filesystem.
        for error in (errno.EDQUOT,errno.ENOSPC,errno.EFBIG):
            with patch('factory.executor.quota_probe.resource.setrlimit'),patch('factory.executor.quota_probe.os.write',side_effect=OSError(error,'synthetic')):
                if error==errno.EDQUOT:self.assertEqual(probe(directory,1024)['quota_denial'],'EDQUOT')
                else:
                    with self.assertRaises(ValueError):probe(directory,1024)
            self.assertFalse((directory/'.factory-quota-probe').exists())




    def test_verifier_snapshot_carries_protected_suite_receipt_and_rejects_changed_receipt(self):
        self.ref.update(job_id=str(uuid.uuid4()),stage='verification')
        self.profile['stage']='verification';self.context['stage']='verification'
        self.config.update(input_artifact_id=str(uuid.uuid4()),workspace_id=str(uuid.uuid4()),context_ref=digest(self.context))
        self.ref['configuration_hash']=configuration_hash(self.ref,self.config,1100)
        self.job=self.registry.register({'contract_version':1,'execution':self.ref,'configuration':self.config,'deadline':1100})
        metadata={'argv':['/usr/local/bin/python','/opt/factory/harness.py'],'cwd':'.','image':self.profile['image']}
        self.storage.resolve_context=lambda *args:{'command':metadata['argv'],'environment':{},'suite_metadata':metadata}
        self.prepare();root=self.storage.workspace(self.job);prepared=self.storage._prepared(self.ref['job_id'])
        receipt={'context_hash':prepared['control_hash'],'exit_code':0,'payload_exit_code':0,'started_at':1000,'finished_at':1001,
            'reason':'completed','output_sha256':'a'*64}
        path=root/'receipts/supervisor.json';path.write_text(json.dumps(receipt));path.chmod(0o600)
        (root/'output/results.json').write_text('{"version":1,"events":[]}')
        job=self.stopped();self.storage.snapshot(job)
        published=self.registry.get(self.ref['job_id'])['result']['suite_receipt']
        self.assertEqual(published['argv'],metadata['argv']);self.assertEqual(published['cwd'],'.');self.assertEqual(published['exit_code'],0)
        self.assertFalse(published['timeout']);self.assertEqual(self.storage.snapshot(job)['state'],'accepted')
        receipt['finished_at']=1002;path.write_text(json.dumps(receipt))
        with self.assertRaises(Conflict):self.storage.snapshot(job)
        receipt['context_hash']='f'*64;path.write_text(json.dumps(receipt))
        with self.assertRaises(Held):self.storage.snapshot(job)

    def test_quota_probe_batches_fsync_but_still_requires_kernel_edquot(self):
        import errno
        from unittest.mock import patch
        from factory.executor.quota_probe import probe
        directory=self.root/'batched-probe';directory.mkdir()
        writes=[65536]*16+[OSError(errno.EDQUOT,'synthetic quota')]
        with patch('factory.executor.quota_probe.resource.setrlimit'),patch('factory.executor.quota_probe.os.write',side_effect=writes),patch('factory.executor.quota_probe.os.fsync') as sync:
            evidence=probe(directory,2097152)
        self.assertEqual(evidence['written_bytes'],1048576)
        self.assertEqual(evidence['quota_denial'],'EDQUOT')
        self.assertEqual(sync.call_count,2) # One data barrier plus unlink directory.
        self.assertFalse((directory/'.factory-quota-probe').exists())


if __name__=='__main__':unittest.main()
