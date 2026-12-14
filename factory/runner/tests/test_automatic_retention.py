"""Released-job notification is durable, bounded and independent of admission."""
import copy
import json
from pathlib import Path
import sqlite3
import tempfile
import threading
import unittest
from unittest.mock import patch
import uuid
from types import SimpleNamespace
import support
from factory_runner.retention import RetentionNotifier
from factory_runner.execution import LocalExecution


class Notification(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(); self.addCleanup(temp.cleanup)
        self.path = Path(temp.name) / 'ledger'; self.now = 1000
        self.deployment = str(uuid.uuid4()); self.id = str(uuid.uuid4()); self.job = str(uuid.uuid4())
        self.ref = {'deployment_id': self.deployment, 'job_id': self.job, 'attempt_id': self.id}
        self.attempt = {'status': 'released', 'stopped_at': 900, 'effects': [{'status': 'confirmed'}],
                        'release_evidence': {'stopped_proofs': [{'execution': self.ref}]}}
        def connect(): return sqlite3.connect(self.path)
        with connect() as db:
            db.executescript('''CREATE TABLE attempts(id,status,result,stopped_at);
                CREATE TABLE advanced_events(sequence INTEGER PRIMARY KEY,kind,identity,body,recorded_at);''')
            db.execute('INSERT INTO attempts VALUES(?,?,?,?)', (self.id, 'released', '{"outcome":"stuck"}', 900))
            db.execute('INSERT INTO advanced_events(kind,identity) VALUES(?,?)', ('execution', self.id))
        def append(kind, id, body):
            with connect() as db: db.execute('INSERT INTO advanced_events(kind,identity,body) VALUES(?,?,?)', (kind, id, json.dumps(body)))
        self.ledger = SimpleNamespace(connect=connect, get=lambda _: copy.deepcopy(self.attempt),
                                      append_evidence=append, clock=lambda: self.now)
        self.calls = []; self.fail = False
        def release(id, value):
            self.calls.append((id, value))
            if self.fail: raise TimeoutError('lost ack')
        self.client = SimpleNamespace(release_for_retention=release)
        self.notifier = RetentionNotifier(self.ledger, self.client, self.deployment)

    def test_released_job_notified_once_even_after_restart(self):
        self.notifier.sweep(); self.notifier.sweep()
        RetentionNotifier(self.ledger, self.client, self.deployment).sweep()
        self.assertEqual(len(self.calls), 1)
        self.assertEqual(self.calls[0][1]['stopped_at'], 900)

    def test_questions_live_work_unknown_effects_and_other_deployments_not_notified(self):
        for status, outcome in (('running', 'stuck'), ('released', 'question')):
            with self.ledger.connect() as db: db.execute('UPDATE attempts SET status=?,result=?', (status, json.dumps({'outcome': outcome})))
            self.notifier.sweep()
        with self.ledger.connect() as db: db.execute('UPDATE attempts SET status=?,result=?', ('released', '{"outcome":"stuck"}'))
        self.attempt['effects'][0]['status'] = 'unknown'; self.notifier.sweep()
        self.attempt['effects'][0]['status'] = 'confirmed'
        self.ref['deployment_id'] = str(uuid.uuid4()); self.notifier.sweep()
        self.assertEqual(self.calls, [])

    def test_failure_is_deferred_without_recording_confirmation(self):
        self.fail = True; self.notifier.sweep(); self.notifier.sweep()
        self.assertEqual(len(self.calls), 1)
        self.fail = False; self.now += 301; self.notifier.sweep()
        self.assertEqual(len(self.calls), 2)
        self.notifier.sweep(); self.assertEqual(len(self.calls), 2)

    def test_background_scan_failure_keeps_worker_alive_for_next_sweep(self):
        sweep = self.notifier.sweep
        attempts = []
        errors = []
        def transient_failure():
            attempts.append(True)
            if len(attempts) == 1:
                raise sqlite3.OperationalError('synthetic unavailable ledger')
            sweep()
            self.notifier.stop.set()
        self.notifier.sweep = transient_failure
        self.addCleanup(self.notifier.close)
        with patch.object(self.notifier.wake, 'wait', return_value=True), \
                patch('threading.excepthook', side_effect=lambda args: errors.append(args.exc_value)), \
                self.assertLogs('factory_runner.retention', level='WARNING') as logs:
            self.notifier.start()
            self.notifier.thread.join(timeout=2)
        self.assertFalse(self.notifier.thread.is_alive())
        self.assertEqual(errors, [])
        self.assertEqual(len(attempts), 2)
        self.assertEqual(len(self.calls), 1)
        self.assertIn('OperationalError', logs.output[0])
        self.assertEqual(self.notifier.deferred, {})
        self.notifier.sweep = sweep
        self.notifier.stop.clear()
        self.notifier.sweep()
        self.assertEqual(len(self.calls), 1)  # Durable acknowledgement prevents duplicates.

    def test_background_worker_starts_wakes_and_stops(self):
        seen = threading.Event()
        self.notifier.sweep = seen.set
        self.notifier.start(); self.addCleanup(self.notifier.close)
        self.assertTrue(seen.wait(1)); seen.clear()
        self.notifier.wake.set(); self.assertTrue(seen.wait(1))
        self.assertTrue(self.notifier.close())


class RetentionReadback(unittest.TestCase):
    def setUp(self):
        self.id = str(uuid.uuid4()); self.value = {'execution': {'job_id': self.id}, 'stopped_proof': {}, 'stopped_at': 900}
        self.receipt = {'execution': self.value['execution'], 'release': self.value}
        self.calls = []; self.remote = None; self.lost = False
        def status(id):
            self.calls.append('read')
            return {'execution':self.value['execution'],'release':self.remote}
        def release(id,execution,proof,stopped_at):
            self.calls.append('release');self.remote=copy.deepcopy(self.value)
            if self.lost:raise TimeoutError('interrupted local acknowledgement')
            return self.receipt
        retention=SimpleNamespace(status=status,release=release)
        runtime=SimpleNamespace(jobs=SimpleNamespace(retention=retention))
        self.client=LocalExecution(runtime,clock=lambda:1000)

    def test_lost_notification_ack_is_read_back_without_write_replay(self):
        self.lost = True
        with self.assertRaises(TimeoutError): self.client.release_for_retention(self.id, self.value)
        self.assertEqual(self.client.release_for_retention(self.id, self.value), self.receipt)
        self.assertEqual(self.calls, ['read', 'release', 'read'])

    def test_conflicting_readback_is_refused_without_write(self):
        self.remote = {**self.value, 'stopped_at': 800}
        with self.assertRaises(ValueError): self.client.release_for_retention(self.id, self.value)
        self.assertEqual(self.calls, ['read'])
