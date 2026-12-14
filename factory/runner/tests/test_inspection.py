"""Read-only owner diagnostics with real retained SQLite, no service management."""
import copy
import hashlib
import json
from pathlib import Path
import sqlite3
import tempfile
import unittest
import uuid
from unittest.mock import patch

from support import Clock, payload
from factory_runner.contracts import attempt_uuid, digest
from factory_runner.ledger import Ledger
from factory.executor.registry import Registry
from factory.setup.inspection import inspect_deployment, database, render


class Docker:
    def __init__(self):
        self.values = {k: {'state':'running','running':True,'container_health':'healthy'} for k in ('runner','n8n','model-gateway')}
        self.tasks = []
    def services(self, v): return copy.deepcopy(self.values)
    def live_tasks(self, v): return {'count':len(self.tasks),'container_ids':self.tasks[:]}


class Runtime:
    def __init__(self):
        self.calls = 0
        self.value = {'workflows':[{'id':k,'versionId':'saved-'+k,'activeVersionId':'published-'+k,'active':1} for k in ('refine','reserve','collect','track')],
                      'guard':[{'key':'global','busy':0,'execution_id':'old-context','issue_number':None,'started_at':'old'}], 'active':[], 'latest_finished':[]}
    def n8n(self): self.calls += 1; return copy.deepcopy(self.value)


class Inspection(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory(); self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name); (self.root/'runner-state').mkdir(mode=0o700)
        self.ledger = Ledger(self.root/'runner-state/ledger.sqlite3', Clock()); Path(self.ledger.path).chmod(0o600)
        self.deployment = str(uuid.uuid4())
        self.registry = Registry(self.root/'executor-state', self.deployment, 'fixture-daemon', 'fixture-session')
        self.registry.record_inventory([])
        self.v = {'root':str(self.root),'project':'software-factory','repository':'MBroholm/software-factory','deployment_id':self.deployment,
                  'workflow_ids':{k:k for k in ('refine','reserve','collect','track')}}
        self.docker = Docker(); self.runtime = Runtime()
        self.receipt = {'id':'fixture','deployment_id':self.deployment,'workflow_ids':self.v['workflow_ids'], 'phase':'complete','actions':{},
            'original':{k:{'versionId':'saved-'+k,'activeVersionId':'published-'+k} for k in self.v['workflow_ids']}}
        self.save_receipt()
    def save_receipt(self):
        p=self.root/'maintenance.json';p.write_text(json.dumps(self.receipt));p.chmod(0o600)
    def inspect(self): return inspect_deployment(self.v, docker=self.docker, runtime=self.runtime)
    def codes(self, report): return [r['code'] for r in report['findings']]
    def fingerprint(self):
        return {str(p.relative_to(self.root)):(p.stat().st_mtime_ns, hashlib.sha256(p.read_bytes()).hexdigest()) for p in self.root.rglob('*') if p.is_file()}
    def event(self, kind, id, body):
        with self.ledger.tx() as c:
            c.execute('INSERT INTO advanced_events(kind,identity,body,recorded_at) VALUES(?,?,?,0)', (kind,id,json.dumps(body)))

    def test_idle_healthy_snapshots_are_not_readiness_authority_and_never_write(self):
        before=self.fingerprint();report=self.inspect()
        self.assertEqual(report['findings'],[])
        self.assertEqual(report['readiness'],'not_checked')
        self.assertEqual(before,self.fingerprint())
        with database(self.ledger.path) as db:
            with self.assertRaises(sqlite3.OperationalError): db.execute('UPDATE control SET paused=1')
        self.assertEqual(before,self.fingerprint())
        self.assertIn('admission readiness was not checked',render(report))

    def test_stopped_runner_uses_retained_ledger_without_running_container_cli(self):
        self.docker.values['runner'].update(state='exited',running=False,container_health=None)
        with patch('subprocess.check_output', side_effect=AssertionError('no runner exec')):
            report=self.inspect()
        self.assertTrue(report['sources']['ledger']['available'])
        self.assertIn('service_stopped',self.codes(report))
        self.assertEqual(report['sources']['services']['data']['runner']['state'],'exited')

    def test_stopped_n8n_is_unknown_and_guard_free_is_never_inferred(self):
        self.docker.values['n8n'].update(state='exited',running=False)
        report=self.inspect()
        self.assertFalse(report['sources']['n8n']['available']);self.assertEqual(self.runtime.calls,0)
        self.assertIn('n8n_unknown',self.codes(report))
        self.assertNotIn('No blockers observed',render(report))

    def test_owned_held_task_and_unknown_task_effect_show_original_ids_without_payload(self):
        p=payload();p['specification']='private task prompt must not be printed';p['source']['specification_digest']=digest(p['specification']);id=attempt_uuid(p)
        self.ledger.reserve(id,p)
        with self.ledger.tx() as db:
            db.execute("UPDATE reservation SET hold_reason='reconciliation required'")
            db.execute("INSERT INTO effects VALUES(?, 'comment', 'hash', 'private response', 'unknown', NULL, 0)",(id,))
        before=self.fingerprint();report=self.inspect();codes=self.codes(report)
        self.assertIn('slot_held',codes);self.assertIn('task_owned',codes);self.assertIn('task_effect_unresolved',codes)
        self.assertIn(id,render(report));self.assertNotIn('private task prompt',json.dumps(report));self.assertNotIn('private response',json.dumps(report))
        self.assertEqual(before,self.fingerprint())

    def test_missing_and_unknown_write_receipts_block_but_old_reads_are_not_parsed(self):
        with self.ledger.tx() as db:
            db.execute("INSERT INTO advanced_events(kind,identity,body,recorded_at) VALUES('broker_request','read','not-json: private unrelated poll response',0)")
        self.event('broker_effect','effect',{'request_id':'original-write'})
        report=self.inspect();self.assertIn('github_write_unresolved',self.codes(report))
        self.assertIn('original-write',render(report))
        self.event('broker_request','original-write',{'operation':'post_comment','state':'unknown','data':'private'})
        self.assertIn('github_write_unresolved',self.codes(self.inspect()))
        self.event('broker_request','original-write',{'state':'confirmed'})
        self.assertNotIn('github_write_unresolved',self.codes(self.inspect()))

    def test_active_issue_lease_and_owner_remain_visible_until_recorded_completed(self):
        self.event('broker_guard_lease','MBroholm/software-factory:40',{'owner':'track:123','state':'active'})
        report=self.inspect();self.assertIn('issue_lease_active',self.codes(report));self.assertIn('track:123',render(report))
        self.event('broker_guard_lease','MBroholm/software-factory:40',{'owner':'track:123','state':'completed'})
        self.assertNotIn('issue_lease_active',self.codes(self.inspect()))

    def test_recorded_stopped_job_without_descendant_stop_claim_still_needs_review(self):
        ref={'job_id':str(uuid.uuid4()),'attempt_id':str(uuid.uuid4()),'deployment_id':self.deployment,'stage':'agent'}
        job={'execution':ref,'state':'stopped','stopped_proof':{'execution':ref,'descendants_terminated':False},'output_hold':None}
        with self.registry.transaction() as db: db.execute('INSERT INTO jobs VALUES(?,?)',(ref['job_id'],json.dumps(job)))
        self.assertIn('job_unreconciled',self.codes(self.inspect()))
        job['stopped_proof']['descendants_terminated']=True
        with self.registry.transaction() as db: db.execute('UPDATE jobs SET body=? WHERE id=?',(json.dumps(job),ref['job_id']))
        self.assertNotIn('job_unreconciled',self.codes(self.inspect()))

    def test_guard_context_is_not_a_live_owner_and_other_workflow_cannot_prove_it(self):
        self.runtime.value['guard'][0].update(busy=1,execution_id='42')
        self.runtime.value['active']=[{'id':42,'workflowId':'collect','status':'running'}]
        report=self.inspect();finding=next(r for r in report['findings'] if r['code']=='refinement_busy')
        self.assertIn('not listed active',finding['message']);self.assertIn('never reset',finding['next_action'])
        self.runtime.value['active'][0]['workflowId']='refine'
        self.assertIn('is listed active',next(r['message'] for r in self.inspect()['findings'] if r['code']=='refinement_busy'))

    def test_latest_failure_and_queue_are_reported_without_claiming_replay_is_safe(self):
        self.runtime.value['active']=[{'id':41,'workflowId':'track','status':'new'}]
        self.runtime.value['latest_finished']=[{'id':40,'workflowId':'track','status':'error'}]
        report=self.inspect();self.assertIn('poll_failed',self.codes(report));self.assertIn('polls_pending',self.codes(report))
        self.assertIn('40',render(report));self.assertIn('snapshot alone',render(report))
        self.runtime.value['latest_finished'][0].update(id=42,status='success')
        self.assertNotIn('poll_failed',self.codes(self.inspect()))

    def test_incomplete_receipt_or_changed_publications_are_not_claimed_complete(self):
        self.receipt.update(phase='entering',actions={'pause:refine':{'state':'intent'}});self.save_receipt()
        self.assertIn('maintenance_incomplete',self.codes(self.inspect()))
        self.receipt.update(phase='paused',actions={});self.save_receipt()
        self.assertIn('publication_changed',self.codes(self.inspect()))
        self.assertIn('pause_state_mismatch',self.codes(self.inspect()))
        for w in self.runtime.value['workflows']:w['activeVersionId']=None
        with self.ledger.tx() as db: db.execute('UPDATE control SET paused=1')
        codes=self.codes(self.inspect());self.assertNotIn('publication_changed',codes);self.assertIn('runner_paused',codes)
        self.runtime.value['workflows'][0]['versionId']='edited-draft'
        self.assertNotIn('publication_changed',self.codes(self.inspect()))

    def test_new_publication_set_receipt_allows_saved_drafts_and_checks_actual_targets(self):
        original=self.receipt.pop('original')
        self.receipt.update(phase='complete',published={k:True for k in original},targets={k:w['activeVersionId'] for k,w in original.items()})
        self.save_receipt()
        for w in self.runtime.value['workflows']:w['versionId']='edited-draft'
        self.assertNotIn('publication_changed',self.codes(self.inspect()))
        self.runtime.value['workflows'][0]['activeVersionId']='unexpected-publication'
        self.assertIn('publication_changed',self.codes(self.inspect()))

    def test_orphan_disappearance_and_unconfirmed_output_never_imply_safe_stop(self):
        self.registry.record_inventory(['a'*64])
        self.assertIn('job_inventory_unresolved',self.codes(self.inspect()))
        ref={'job_id':str(uuid.uuid4()),'attempt_id':str(uuid.uuid4()),'deployment_id':self.deployment,'stage':'verification'}
        job={'execution':ref,'state':'stopped','stopped_proof':{'execution':ref},'output_hold':'private diagnostic not printed'}
        with self.registry.transaction() as db: db.execute('INSERT INTO jobs VALUES(?,?)',(ref['job_id'],json.dumps(job)))
        report=self.inspect();self.assertIn('job_unreconciled',self.codes(report));self.assertIn(ref['job_id'],render(report))
        self.assertNotIn('private diagnostic',json.dumps(report))
        self.docker.tasks=['live-container'];self.assertIn('live_jobs_without_slot',self.codes(self.inspect()))

    def test_missing_foreign_busy_or_replaced_files_are_unknown_not_initialized(self):
        original=Path(self.ledger.path);other=self.root/'moved-ledger';original.rename(other)
        report=self.inspect();self.assertFalse(report['sources']['ledger']['available']);self.assertFalse(original.exists())
        original.symlink_to(other)
        self.assertFalse(self.inspect()['sources']['ledger']['available']);original.unlink();other.rename(original)
        with sqlite3.connect(original) as db:
            db.execute('BEGIN EXCLUSIVE')
            self.assertFalse(self.inspect()['sources']['ledger']['available'])
        with sqlite3.connect(original) as db: db.execute('PRAGMA user_version=999')
        self.assertFalse(self.inspect()['sources']['ledger']['available'])
        with self.registry.transaction() as db: db.execute("UPDATE identity SET deployment='foreign'")
        self.assertFalse(self.inspect()['sources']['jobs']['available'])

    def test_unbound_initial_setup_keeps_retained_inspection_without_attempting_n8n(self):
        self.v.pop('workflow_ids');(self.root/'maintenance.json').unlink()
        report=self.inspect()
        self.assertTrue(report['sources']['ledger']['available'])
        self.assertIsNone(report['sources']['maintenance']['data']['phase'])
        self.assertFalse(report['sources']['n8n']['available']);self.assertEqual(self.runtime.calls,0)

    def test_incomplete_receipt_is_unknown_without_losing_other_snapshots(self):
        self.receipt['original'].pop('track');self.save_receipt()
        report=self.inspect()
        self.assertFalse(report['sources']['maintenance']['available'])
        self.assertTrue(report['sources']['ledger']['available'])
        self.assertTrue(report['sources']['n8n']['available'])

    def test_queue_details_are_bounded_but_guard_owner_and_counts_use_complete_snapshot(self):
        self.runtime.value['active']=[{'id':i,'workflowId':'refine','status':'new'} for i in range(25)]
        self.runtime.value['guard'][0].update(busy=1,execution_id='24')
        report=self.inspect();data=report['sources']['n8n']['data']
        self.assertEqual(len(data['active']),10);self.assertEqual(data['active_count'],25)
        self.assertEqual(data['active_counts'],{'new':25});self.assertTrue(data['guard_owner_active'])
        self.assertIn('new=25',render(report))

    def test_unavailable_command_errors_are_redacted_and_valid_sources_remain(self):
        self.runtime.n8n=lambda: (_ for _ in ()).throw(ValueError('secret token in synthetic error'))
        report=self.inspect();self.assertFalse(report['sources']['n8n']['available'])
        self.assertTrue(report['sources']['ledger']['available']);self.assertNotIn('secret token',json.dumps(report))
        with self.registry.transaction() as db:
            db.execute("INSERT INTO events(kind,identity,body) VALUES('inventory',?,'[]')", (self.deployment,))
        partial=self.inspect()
        self.assertFalse(partial['sources']['jobs']['available']);self.assertTrue(partial['sources']['ledger']['available'])


class InspectionBoundary(unittest.TestCase):
    def test_metadata_failure_is_concise_and_does_not_expose_subprocess_output(self):
        import io
        import subprocess
        from contextlib import redirect_stderr
        from factory.setup import inspection
        error = subprocess.CalledProcessError(1, ['docker'], output='secret-key')
        output = io.StringIO()
        with patch('sys.argv', ['inspect']), patch.object(inspection, 'metadata_path', side_effect=error), redirect_stderr(output):
            with self.assertRaises(SystemExit) as result: inspection.main()
        self.assertEqual(result.exception.code, 1)
        self.assertIn('Inspection unavailable', output.getvalue());self.assertNotIn('secret-key', output.getvalue())

    def test_docker_adapter_only_reads_and_checks_service_identity(self):
        from factory.setup.inspection import Docker as RealDocker
        from unittest.mock import Mock
        v={'project':'software-factory','repository':'MBroholm/software-factory','deployment_id':'fixture'}
        item={'Name':'/software-factory-runner-1','Config':{'Labels':{'com.docker.compose.service':'runner','factory.target':'operational','factory.repository':v['repository']}},
              'State':{'Status':'exited','Running':False}}
        docker=RealDocker();docker.run=Mock(side_effect=['container-id',json.dumps([item])])
        result=docker.services(v);self.assertEqual(result['runner']['state'],'exited')
        self.assertEqual([c.args[0] for c in docker.run.call_args_list],['ps','inspect'])
        item['Config']['Labels']['factory.repository']='foreign/repository'
        docker.run=Mock(side_effect=['container-id',json.dumps([item])])
        with self.assertRaises(ValueError):docker.services(v)
