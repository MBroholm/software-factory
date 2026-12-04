"""Online retention for runner-released, acknowledged, stopped jobs only."""
import json
import logging
import math
from pathlib import Path
from .contracts import validate
from .identity import canonical
from .registry import Conflict, Held
from factory.setup.retention import candidate_file

KEEP_SECONDS = 7 * 86400


class JobRetention:
    def __init__(self, jobs):
        self.jobs = jobs; self.registry = jobs.registry; self.engine = jobs.engine
        self.deferred = {}

    def event(self, kind, id):
        with self.registry.transaction() as db:
            row = db.execute('SELECT body FROM events WHERE kind=? AND identity=? ORDER BY seq DESC LIMIT 1', (kind, id)).fetchone()
        return json.loads(row[0]) if row else None

    def record(self, kind, id, value):
        with self.registry.transaction() as db:
            db.execute('INSERT INTO events(kind,identity,body) VALUES(?,?,?)', (kind, id, canonical(value)))

    def status(self, id):
        job = self.registry.get(id)
        return {'execution': job['execution'], 'release': self.event('runner_released', id)}

    def release(self, id, ref, proof, stopped_at):
        validate('execution_reference', ref); validate('stopped_proof', proof)
        if type(stopped_at) not in (int, float) or not math.isfinite(stopped_at) or not 0 < stopped_at <= self.registry.clock():
            raise ValueError('Valid stopped timestamp required')
        value = {'execution': ref, 'stopped_proof': proof, 'stopped_at': stopped_at}
        with self.registry.job_lock(id):
            self.eligible(id, value)
            prior = self.event('runner_released', id)
            if prior and prior != value: raise Conflict('Released job receipt changed')
            if not prior: self.record('runner_released', id, value)
        return {'execution': ref, 'release': value}

    def eligible(self, id, release):
        job = self.registry.get(id)
        if (job['execution'] != release['execution'] or job['state'] != 'stopped'
                or job.get('output_hold') or job.get('stopped_proof') != release['stopped_proof']
                or not release['stopped_proof']['descendants_terminated']
                or not (job.get('result') or {}).get('output_artifact_id')):
            raise Held('Exact stopped output required for retention')
        returned = self.event('workspace_returned', id)
        if not returned or returned.get('execution') != job['execution']:
            raise Held('Acknowledged returned workspace required for retention')
        return job

    def retire(self, id):
        with self.registry.job_lock(id):
            release = self.event('runner_released', id)
            if not release or self.event('job_payload_retired', id): return
            job = self.eligible(id, release)
            if not self.event('container_retirement', id) or self.event('container_retirement', id)['state'] != 'complete':
                capability = self.event('capability_retired', id)
                if not capability or capability.get('execution') != job['execution']:
                    self.engine.finalize_security(job)
                network = self.event('network_retirement', id)
                if not network or network.get('state') != 'complete':
                    if not self.engine.retire_network(job): raise Held('Network retirement incomplete')
                self.engine.retire_container(job)
            if self.registry.clock() < release['stopped_at'] + KEEP_SECONDS: return
            self.expire_payloads(job)

    def expire_payloads(self, job):
        id = job['execution']['job_id']; files = []; artifacts = []
        with self.registry.transaction() as db:
            rows = db.execute("SELECT id,body FROM artifacts WHERE json_extract(body,'$.metadata.execution.job_id')=?", (id,)).fetchall()
        registered = set()
        for aid, body in rows:
            a = json.loads(body)
            if a['metadata'].get('execution') != job['execution']: continue
            from .identity import identifier
            identifier(aid)
            if a['state'] != 'accepted': raise Held('Acknowledged artifact state changed')
            registered.add(aid)
            path = self.registry.artifacts / aid; item = candidate_file(path)
            if item:
                files.append(item); artifacts.append(aid)
            elif not self.event('artifact_expired', aid):
                raise Held('Missing artifact without expiry receipt')
        if job['result']['output_artifact_id'] not in registered: raise Held('Output registration missing')
        log = candidate_file(self.registry.root / 'retired' / id / 'payload.log')
        if log: files.append(log)
        with self.registry.transaction() as db:
            for aid in artifacts:
                if not db.execute("SELECT 1 FROM events WHERE kind='artifact_expired' AND identity=?", (aid,)).fetchone():
                    db.execute('INSERT INTO events(kind,identity,body) VALUES(?,?,?)',
                               ('artifact_expired', aid, canonical({'job_id': id, 'expired_at': self.registry.clock()})))
        for item in files:
            path = Path(item['path'])
            if candidate_file(path) != item: raise Held('Payload identity changed during expiry')
            path.unlink()
        self.record('job_payload_retired', id, {'execution': job['execution'], 'retired_at': self.registry.clock()})

    def sweep(self, limit=16, stop=None):
        now = self.registry.clock()
        with self.registry.transaction() as db:
            ids = [row[0] for row in db.execute("""SELECT r.identity FROM events r
                WHERE r.kind='runner_released'
                AND NOT EXISTS(SELECT 1 FROM events e WHERE e.kind='job_payload_retired' AND e.identity=r.identity)
                AND (json_extract(r.body,'$.stopped_at')<=? OR NOT EXISTS(
                    SELECT 1 FROM events c WHERE c.kind='container_retirement' AND c.identity=r.identity
                    AND json_extract(c.body,'$.state')='complete')) ORDER BY r.seq""", (now - KEEP_SECONDS,))]
        count = 0
        for id in ids:
            if stop is not None and stop.is_set(): break
            if self.deferred.get(id, 0) > now: continue
            try:
                self.retire(id); self.deferred.pop(id, None)
            except Exception as error:
                self.deferred[id] = now + 60
                logging.getLogger(__name__).warning('Retention deferred for job %s (%s)', id, type(error).__name__)
            count += 1
            if count >= limit: break
