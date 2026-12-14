"""Notify executor of durable release; never grant retention for active attempts."""
import json
import logging
import threading
from .contracts import digest


class RetentionNotifier:
    def __init__(self, ledger, client, deployment):
        self.ledger = ledger; self.client = client; self.deployment = deployment
        self.deferred = {}
        self.wake = threading.Event(); self.stop = threading.Event(); self.thread = None

    def sweep(self, limit=16):
        with self.ledger.connect() as db:
            ids = [r[0] for r in db.execute("""SELECT id FROM attempts a WHERE status='released'
                AND json_extract(result,'$.outcome') IN ('done','stuck')
                AND EXISTS(SELECT 1 FROM advanced_events e WHERE e.kind='execution' AND e.identity=a.id)
                ORDER BY stopped_at""")]
        count = 0
        for id in ids:
            if self.stop.is_set(): break
            a = self.ledger.get(id)
            if (a['status'] != 'released' or a['stopped_at'] is None
                    or any(e['status'] != 'confirmed' for e in a['effects'])): continue
            proofs = (a['release_evidence'] or {}).get('stopped_proofs', [])
            for proof in proofs:
                ref = proof['execution']; job = ref['job_id']
                if ref['deployment_id'] != self.deployment: continue
                with self.ledger.connect() as db:
                    if db.execute("SELECT 1 FROM advanced_events WHERE kind='retention_notified' AND identity=?", (job,)).fetchone(): continue
                if self.deferred.get(job, 0) > self.ledger.clock(): continue
                value = {'execution': ref, 'stopped_proof': proof, 'stopped_at': a['stopped_at']}
                try:
                    self.client.release_for_retention(job, value)
                    self.deferred.pop(job, None)
                    self.ledger.append_evidence('retention_notified', job, {'attempt_id': id, 'receipt_hash': digest(value)})
                except Exception as error:
                    self.deferred[job] = self.ledger.clock() + 300
                    logging.getLogger(__name__).warning('Retention notification deferred for job %s (%s)', job, type(error).__name__)
                count += 1
                if count >= limit or self.stop.is_set(): return

    def start(self):
        def run():
            while not self.stop.is_set():
                self.wake.clear()
                try: self.sweep()
                except Exception as error:
                    # No job is known when the scan itself fails; retry next sweep.
                    logging.getLogger(__name__).warning('Retention notification deferred (%s)', type(error).__name__)
                self.wake.wait(60)
        self.thread = threading.Thread(target=run, name='factory-retention', daemon=True)
        self.thread.start()

    def close(self):
        self.stop.set(); self.wake.set()
        if self.thread: self.thread.join(timeout=6)
        return self.thread is None or not self.thread.is_alive()
