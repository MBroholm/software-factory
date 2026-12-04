"""Automatic cleanup is scoped to released acknowledged jobs, never live work."""
import copy
import unittest
import test_storage
import test_engine
import test_jobs
from factory.executor.job_retention import KEEP_SECONDS
from factory.executor.registry import Held, Conflict, Missing


class AutomaticRetention(unittest.TestCase):
    def setUp(self):
        self.fixture = test_storage.StorageContracts(); self.fixture.setUp()
        self.addCleanup(self.fixture.doCleanups)
        self.pool, self.job, self.jobs = self.fixture.retention_job()
        self.registry = self.fixture.registry; self.ref = self.fixture.ref; self.id = self.ref['job_id']
        self.now = 1000; self.registry.clock = lambda: self.now
        self.jobs.acknowledge_output(self.id, self.ref, self.job['result']['output_artifact_id'], self.job['result']['output_receipt']['bundle_sha256'])
        self.retention = self.jobs.retention; self.removed = []
        self.jobs.engine.retire_network = lambda _: True
        def remove(job):
            self.removed.append(job['container_id'])
            self.retention.record('container_retirement', self.id, {'container_id': job['container_id'], 'state': 'complete'})
        self.jobs.engine.retire_container = remove

    def release(self):
        return self.retention.release(self.id, self.ref, self.job['stopped_proof'], 1000)

    def test_release_removes_container_without_waiting_for_payload_expiry(self):
        self.retention.sweep(); self.assertEqual(self.removed, [])
        self.release(); self.retention.sweep()
        self.assertEqual(len(self.removed), 1)
        self.registry.content(self.job['result']['output_artifact_id'], self.ref)
        self.retention.sweep(); self.assertEqual(len(self.removed), 1)

    def test_seven_day_expiry_retains_proofs_and_returned_slot(self):
        self.release(); self.retention.sweep()
        slot = self.pool / '.pool/slot-0001'; (slot / 'later-job').write_text('live')
        self.now += KEEP_SECONDS - 1; self.retention.sweep()
        self.registry.content(self.job['result']['output_artifact_id'], self.ref)
        self.now += 1; self.retention.sweep()
        self.assertTrue(self.retention.event('job_payload_retired', self.id))
        with self.assertRaises(Missing): self.registry.content(self.job['result']['output_artifact_id'], self.ref)
        self.assertEqual((slot / 'later-job').read_text(), 'live')
        self.assertEqual(self.registry.get(self.id)['stopped_proof'], self.job['stopped_proof'])
        self.assertTrue((self.registry.root/'retired'/self.id/'manifest.json').exists())
        self.retention.sweep(); self.assertEqual(len(self.removed), 1)

    def test_changed_release_proof_timestamp_and_unreturned_workspace_refused(self):
        self.release()
        with self.assertRaises(Conflict): self.retention.release(self.id, self.ref, self.job['stopped_proof'], 999)
        with self.assertRaises(ValueError): self.retention.release(self.id, self.ref, self.job['stopped_proof'], float('nan'))
        with self.registry.transaction() as db:
            # Immutable events cannot be removed even by maintenance.
            self.assertTrue(db.execute("SELECT 1 FROM events WHERE kind='workspace_returned'").fetchone())
        changed = copy.deepcopy(self.job['stopped_proof']); changed['execution']['generation'] += 1
        with self.assertRaises(Held): self.retention.release(self.id, self.ref, changed, 1000)

    def test_held_job_is_deferred_without_removal_or_payload_expiry(self):
        self.release(); self.registry.hold_output(self.id); self.now += KEEP_SECONDS
        self.retention.sweep(); self.assertEqual(self.removed, [])
        self.assertFalse(self.retention.event('job_payload_retired', self.id))

    def test_network_failure_does_not_remove_container_or_expire_payloads(self):
        self.release(); self.now += KEEP_SECONDS
        self.jobs.engine.retire_network = lambda _: False
        self.retention.sweep(); self.assertEqual(self.removed, [])
        self.registry.content(self.job['result']['output_artifact_id'], self.ref)

    def test_restarted_sweeper_reads_durable_release_and_container_receipts(self):
        from factory.executor.job_retention import JobRetention
        self.release(); self.retention.sweep(); self.now += KEEP_SECONDS
        JobRetention(self.jobs).sweep()
        self.assertEqual(len(self.removed), 1)
        self.assertTrue(self.retention.event('job_payload_retired', self.id))

    def test_retention_api_requires_auth_exact_fields_and_acknowledged_output(self):
        import asyncio, json
        from factory.executor.api import create_app
        app = create_app(self.registry, self.jobs, 'b'*40, ready=lambda: False)
        async def call(method, value=None, bearer='b'*40):
            raw = json.dumps(value).encode() if value is not None else b''
            sent = False; messages = []
            async def receive():
                nonlocal sent
                if sent: return {'type': 'http.disconnect'}
                sent = True; return {'type': 'http.request', 'body': raw, 'more_body': False}
            async def send(message): messages.append(message)
            path = '/v1/jobs/' + self.id + '/retention'
            await app({'type': 'http', 'asgi': {'version': '3.0'}, 'http_version': '1.1',
                'method': method, 'path': path, 'raw_path': path.encode(), 'query_string': b'',
                'scheme': 'http', 'server': ('executor', 8788), 'client': ('127.0.0.1', 1),
                'headers': [(b'authorization', ('Bearer '+bearer).encode())]}, receive, send)
            return next(m['status'] for m in messages if m['type']=='http.response.start'), json.loads(
                b''.join(m.get('body', b'') for m in messages if m['type']=='http.response.body'))
        value = {'execution': self.ref, 'stopped_proof': self.job['stopped_proof'], 'stopped_at': 1000}
        self.assertEqual(asyncio.run(call('PUT', value, 'wrong'))[0], 401)
        self.assertEqual(asyncio.run(call('PUT', {**value, 'force': True}))[0], 422)
        self.assertIsNone(asyncio.run(call('GET'))[1]['release'])
        self.assertEqual(asyncio.run(call('PUT', value))[0], 200)
        self.assertEqual(asyncio.run(call('GET'))[1]['release'], value)
        self.registry.hold_output(self.id)
        self.assertEqual(asyncio.run(call('PUT', value))[0], 409)


    def test_expiry_interruption_retries_payload_deletion_without_container_replay(self):
        from factory.executor.job_retention import JobRetention
        from pathlib import Path
        from unittest.mock import patch
        self.release(); self.retention.sweep(); self.now += KEEP_SECONDS
        original = Path.unlink
        def fail(path, *args, **kwargs):
            if path.parent == self.registry.artifacts: raise OSError('synthetic unlink interruption')
            return original(path, *args, **kwargs)
        with patch.object(Path, 'unlink', fail): self.retention.sweep()
        self.assertFalse(self.retention.event('job_payload_retired', self.id))
        JobRetention(self.jobs).sweep()
        self.assertTrue(self.retention.event('job_payload_retired', self.id))
        self.assertEqual(len(self.removed), 1)
        self.jobs.engine.finalize_output = lambda _: self.fail('must not recreate expired output')
        self.assertEqual(self.jobs.observe(self.id)['state'], 'stopped')

    def test_unacknowledged_output_is_not_eligible_for_release(self):
        fixture = test_storage.StorageContracts(); fixture.setUp(); self.addCleanup(fixture.doCleanups)
        _, job, jobs = fixture.retention_job()
        with self.assertRaises(Held):
            jobs.retention.release(job['execution']['job_id'], job['execution'], job['stopped_proof'], 1000)
        self.assertIsNone(jobs.retention.event('runner_released', job['execution']['job_id']))

    def test_stopped_sweeper_never_deletes_jobs(self):
        import threading
        stop = threading.Event(); stop.set()
        self.release(); self.retention.sweep(stop=stop)
        self.assertEqual(self.removed, [])


    def test_completed_network_and_capability_receipts_survive_service_replacement(self):
        self.release()
        self.retention.record('capability_retired', self.id, {'execution': self.ref})
        self.retention.record('network_retirement', self.id, {'id': 'a'*64, 'state': 'complete'})
        self.jobs.engine.finalize_security = lambda _: self.fail('must retain completed capability proof')
        self.jobs.engine.retire_network = lambda _: self.fail('must retain completed network proof')
        self.retention.sweep()
        self.assertEqual(len(self.removed), 1)



class ContainerRetirement(unittest.TestCase):
    def setUp(self):
        self.f = test_engine.EngineContracts(); self.f.setUp(); self.addCleanup(self.f.doCleanups)
        self.container = self.f.create()
        proof = test_jobs.JobContracts(); proof.ref = self.f.ref
        stopped = proof.proof(self.container)
        stopped['inspection']['finished_at'] = self.f.transport.raw['State']['FinishedAt']
        self.job = self.f.registry.transition(self.f.ref['job_id'], 'stopped', proof=stopped)
        self.deleted = []; self.lost = False
        original = self.f.transport.request
        def request(method, path, body=None, **kw):
            if method == 'DELETE':
                self.assertEqual(path, '/containers/' + self.container)
                self.assertIsNone(body); self.deleted.append(path); self.f.transport.raw = None
                if self.lost: raise TimeoutError('lost acknowledgement')
                return 204, None
            return original(method, path, body, **kw)
        self.f.transport.request = request

    def test_exact_stopped_delete_is_idempotent(self):
        self.assertTrue(self.f.engine.retire_container(self.job))
        self.assertTrue(self.f.engine.retire_container(self.job)); self.assertEqual(len(self.deleted), 1)

    def test_lost_delete_ack_is_read_back_without_write_replay(self):
        self.lost = True
        with self.assertRaises(TimeoutError): self.f.engine.retire_container(self.job)
        self.assertTrue(self.f.engine.retire_container(self.job)); self.assertEqual(len(self.deleted), 1)

    def test_uncertain_delete_with_remaining_container_never_replays(self):
        with self.f.registry.transaction() as db:
            import json
            db.execute('INSERT INTO events(kind,identity,body) VALUES(?,?,?)', ('container_retirement', self.f.ref['job_id'],
                json.dumps({'container_id': self.container, 'state': 'delete-intent'})))
        with self.assertRaises(Held): self.f.engine.retire_container(self.job)
        self.assertEqual(self.deleted, [])

    def test_running_foreign_and_unexpected_missing_containers_are_protected(self):
        original = copy.deepcopy(self.f.transport.raw)
        self.f.transport.raw['State']['Running'] = True
        with self.assertRaises(Held): self.f.engine.retire_container(self.job)
        self.f.transport.raw = original
        self.f.transport.raw['Config']['Labels']['factory.job'] = 'foreign'
        with self.assertRaises(Held): self.f.engine.retire_container(self.job)
        self.f.transport.raw = None
        with self.assertRaises(Held): self.f.engine.retire_container(self.job)
        self.assertEqual(self.deleted, [])

    def test_restarted_then_stopped_container_does_not_match_original_proof(self):
        self.f.transport.raw['State']['FinishedAt'] = '2026-12-01T00:00:00Z'
        with self.assertRaises(Held): self.f.engine.retire_container(self.job)
        self.assertEqual(self.deleted, [])
