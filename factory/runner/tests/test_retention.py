"""Maintenance never treats released state alone as permission to delete data."""
import json
from pathlib import Path
import sqlite3
import tempfile
import unittest
import uuid
from factory.setup.retention import plan, expire, validate_container


class Retention(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(); self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.deployment = str(uuid.uuid4()); self.attempt = str(uuid.uuid4()); self.job = str(uuid.uuid4())
        self.ref = {'deployment_id': self.deployment, 'attempt_id': self.attempt, 'job_id': self.job,
                    'generation': 1, 'stage': 'agent', 'configuration_hash': 'a' * 64}
        self.proof = {'execution': self.ref, 'descendants_terminated': True}
        for name in ('runner-state', 'executor-state', 'executor-state/artifacts',
                     'executor-state/retired', 'executor-state/retired/' + self.job):
            (self.root / name).mkdir(mode=0o700)
        self.ledger = self.root / 'runner-state/ledger.sqlite3'
        self.registry = self.root / 'executor-state/registry.sqlite3'
        with sqlite3.connect(self.ledger) as db:
            db.executescript('''CREATE TABLE attempts(id,status,stopped_at,result,release_evidence);
                CREATE TABLE control(id,paused); INSERT INTO control VALUES(1,1);
                CREATE TABLE reservation(id,attempt_id,hold_reason); INSERT INTO reservation VALUES(1,NULL,NULL);
                CREATE TABLE effects(status); CREATE TABLE advanced_events(sequence INTEGER PRIMARY KEY,kind,identity,body);''')
            db.execute('INSERT INTO attempts VALUES(?,?,?,?,?)', (self.attempt, 'released', 1,
                json.dumps({'outcome': 'stuck'}), json.dumps({'stopped_proofs': [self.proof]})))
        self.artifact = str(uuid.uuid4())
        self.body = {'execution': self.ref, 'state': 'stopped', 'stopped_proof': self.proof,
                     'container_id': 'c' * 64, 'result': {'output_artifact_id': self.artifact}}
        with sqlite3.connect(self.registry) as db:
            db.executescript('CREATE TABLE jobs(id,body); CREATE TABLE artifacts(id,body); CREATE TABLE events(kind,identity,body); CREATE TABLE identity(singleton,deployment);')
            db.execute('INSERT INTO identity VALUES(1,?)', (self.deployment,))
            db.execute('INSERT INTO jobs VALUES(?,?)', (self.job, json.dumps(self.body)))
            db.execute('INSERT INTO artifacts VALUES(?,?)', (self.artifact, json.dumps(
                {'state': 'accepted', 'metadata': {'execution': self.ref}})))
            db.execute('INSERT INTO events VALUES(?,?,?)', ('workspace_returned', self.job, json.dumps({'execution': self.ref})))
        for path in (self.ledger, self.registry): path.chmod(0o600)
        self.payload = self.root / 'executor-state/artifacts' / self.artifact
        self.payload.write_bytes(b'payload'); self.payload.chmod(0o600)
        self.log = self.root / 'executor-state/retired' / self.job / 'payload.log'
        self.log.write_bytes(b'log'); self.log.chmod(0o600)
        self.receipt = self.log.with_name('manifest.json'); self.receipt.write_text('receipt')

    def preview(self):
        return plan(self.root, self.deployment, 7, now=10 * 86400)

    def change_job(self, **changes):
        self.body.update(changes)
        with sqlite3.connect(self.registry) as db:
            db.execute('UPDATE jobs SET body=?', (json.dumps(self.body),))

    def test_preview_is_read_only_and_age_filtered(self):
        self.assertEqual(self.preview()['payload_bytes'], 10)
        self.assertTrue(self.payload.exists())
        self.assertEqual(plan(self.root, self.deployment, 30, now=10 * 86400)['jobs'], [])

    def test_apply_removes_bulk_only_and_is_repeatable(self):
        removed = []
        expire(self.root, self.preview(), removed.append)
        self.assertEqual(len(removed), 1)
        self.assertFalse(self.payload.exists()); self.assertFalse(self.log.exists())
        self.assertTrue(self.receipt.exists())
        with sqlite3.connect(self.registry) as db:
            self.assertEqual(db.execute('SELECT count(*) FROM jobs').fetchone()[0], 1)
            self.assertEqual(db.execute('SELECT count(*) FROM artifacts').fetchone()[0], 1)
            self.assertEqual(db.execute("SELECT count(*) FROM events WHERE kind='artifact_expired'").fetchone()[0], 1)
        self.assertEqual(self.preview()['payload_bytes'], 0)
        self.assertEqual(self.preview()['jobs'], [])
        expire(self.root, self.preview(), removed.append)

    def test_running_unknown_held_and_wrong_proof_jobs_are_protected(self):
        for change in ({'state': 'running'}, {'state': 'unknown'}, {'state': 'stopped', 'output_hold': True},
                       {'output_hold': False, 'stopped_proof': {'descendants_terminated': False}}):
            self.change_job(**change)
            self.assertEqual(self.preview()['jobs'], [])

    def test_return_receipt_and_matching_deployment_required(self):
        with self.assertRaisesRegex(ValueError, 'deployment identity'):
            plan(self.root, str(uuid.uuid4()), 0)
        with sqlite3.connect(self.registry) as db: db.execute('DELETE FROM events')
        self.assertEqual(self.preview()['jobs'], [])

    def test_questions_and_unreleased_work_are_preserved(self):
        for status, outcome in (('released', 'question'), ('running', 'stuck')):
            with sqlite3.connect(self.ledger) as db:
                db.execute('UPDATE attempts SET status=?,result=?', (status, json.dumps({'outcome': outcome})))
            self.assertEqual(self.preview()['jobs'], [])

    def test_active_guard_or_unresolved_writes_prevent_apply(self):
        report = self.preview()
        for statement in ('UPDATE control SET paused=0',
                          "UPDATE control SET paused=1; UPDATE reservation SET hold_reason='unknown'",
                          "UPDATE reservation SET hold_reason=NULL; INSERT INTO effects VALUES('unknown')"):
            with sqlite3.connect(self.ledger) as db: db.executescript(statement)
            with self.assertRaises(ValueError): expire(self.root, report, lambda _: self.fail('must not remove'))
            self.assertTrue(self.payload.exists())

    def test_changed_files_and_symlinks_are_refused(self):
        report = self.preview(); self.payload.write_bytes(b'changed-size')
        with self.assertRaises(ValueError): expire(self.root, report, lambda _: None)
        self.payload.unlink(); self.payload.symlink_to(self.receipt)
        with self.assertRaises(ValueError): self.preview()
        self.assertTrue(self.receipt.exists())

    def test_interrupted_deletion_can_resume_without_losing_history(self):
        def fail(_): raise RuntimeError('Engine unavailable')
        with self.assertRaises(RuntimeError): expire(self.root, self.preview(), fail)
        self.assertTrue(self.payload.exists())
        expire(self.root, self.preview(), lambda _: None)
        self.assertFalse(self.payload.exists())

    def test_only_exact_stopped_container_can_be_removed(self):
        c = {'Id': 'c' * 64, 'State': {'Running': False, 'Pid': 0, 'Status': 'exited'},
             'Config': {'Labels': {'factory.deployment': self.deployment, 'factory.attempt': self.attempt,
                 'factory.job': self.job, 'factory.generation': '1', 'factory.stage': 'agent',
                 'factory.configuration_hash': 'a' * 64}}}
        validate_container(self.body, c)
        for change in ({'Running': True}, {'Running': False, 'Pid': 999}, {'Pid': 0, 'Status': 'created'}):
            c['State'].update(change)
            with self.assertRaises(ValueError): validate_container(self.body, c)
        c['State'] = {'Running': False, 'Pid': 0, 'Status': 'exited'}
        c['Config']['Labels']['factory.deployment'] = str(uuid.uuid4())
        with self.assertRaises(ValueError): validate_container(self.body, c)

    def test_native_or_unknown_attempts_are_not_retention_candidates(self):
        self.body['execution'] = {**self.ref, 'attempt_id': str(uuid.uuid4())}
        self.change_job()
        self.assertEqual(self.preview()['jobs'], [])

    def test_hardlinked_payload_refused(self):
        import os
        os.link(self.payload, self.payload.with_name('other-link'))
        with self.assertRaises(ValueError): self.preview()

    def test_unknown_broker_write_prevents_apply(self):
        with sqlite3.connect(self.ledger) as db:
            db.execute('INSERT INTO advanced_events(kind,identity,body) VALUES(?,?,?)',
                       ('broker_effect', 'write', json.dumps({'request_id': 'request'})))
            db.execute('INSERT INTO advanced_events(kind,identity,body) VALUES(?,?,?)',
                       ('broker_request', 'request', json.dumps({'state': 'unknown'})))
        with self.assertRaises(ValueError): expire(self.root, self.preview(), lambda _: self.fail('must not remove'))
        self.assertTrue(self.payload.exists())

    def test_missing_unexpired_artifact_is_not_treated_as_clean(self):
        self.payload.unlink()
        with self.assertRaisesRegex(ValueError, 'missing without prior'):
            self.preview()

    def run_cli(self, services_running=False):
        import contextlib
        import importlib.util
        import io
        from unittest.mock import patch
        spec = importlib.util.spec_from_file_location('cleanup_cli', Path('factory/scripts/cleanup.py'))
        cli = importlib.util.module_from_spec(spec); spec.loader.exec_module(cli)
        metadata = self.root / 'current.json'
        metadata.write_text(json.dumps({'root': str(self.root), 'deployment_id': self.deployment, 'project': 'fixture'}))
        for path in (self.root / '.initialize.lock', self.ledger.with_name(self.ledger.name + '.controller.lock')):
            path.touch(mode=0o600)
        calls = []
        def docker(argv, **kwargs):
            args = argv[3:]; calls.append(args)
            if args[0] == 'ps':
                if 'label=com.docker.compose.project=fixture' in args:
                    return 'service\n' if services_running else ''
                return 'c' * 64 + '\n'
            if args[0] == 'inspect':
                return json.dumps([{'Id': 'c' * 64,
                    'State': {'Running': False, 'Pid': 0, 'Status': 'exited'},
                    'Config': {'Labels': {'factory.deployment': self.deployment,
                        'factory.attempt': self.attempt, 'factory.job': self.job,
                        'factory.generation': '1', 'factory.stage': 'agent',
                        'factory.configuration_hash': 'a' * 64}}}])
            if args[0] == 'rm': return args[1]
            self.fail('Unexpected Engine command: ' + str(args))
        with patch.object(cli, 'metadata_path', return_value=metadata), \
             patch.object(cli.subprocess, 'check_output', side_effect=docker), \
             patch('sys.argv', ['cleanup.py', '--apply']), contextlib.redirect_stdout(io.StringIO()):
            cli.main()
        return calls

    def test_cli_apply_deletes_only_registered_stopped_container_and_payloads(self):
        calls = self.run_cli()
        self.assertIn(['rm', 'c' * 64], calls)
        self.assertFalse(any('--force' in c or '--volumes' in c for c in calls))
        self.assertFalse(self.payload.exists()); self.assertTrue(self.receipt.exists())

    def test_cli_refuses_running_control_services_before_deletion(self):
        with self.assertRaisesRegex(ValueError, 'Stop Compose'):
            self.run_cli(services_running=True)
        self.assertTrue(self.payload.exists())
