"""Trusted job orchestration around an injected reviewed Engine adapter.

Calls are bounded by the adapter. No exception text from an Engine response is
persisted or returned to callers. A failed acknowledgement never grants retry.
"""

import re
from .contracts import validate
from .identity import digest
from .registry import Conflict, Held


class Jobs:
    def __init__(self, registry, engine):
        self.registry = registry
        self.engine = engine

    def _daemon(self, job):
        if self.engine.identity() != (job["daemon_id"], job["daemon_session"]):
            raise Held("daemon identity changed")

    def start(self, id, configuration_hash):
        with self.registry.job_lock(id):
            return self._start(id, configuration_hash)

    def _start(self, id, configuration_hash):
        existing = self.registry.get(id)
        self._daemon(existing)
        ready = getattr(self.engine, "ready", None)
        if not existing["launch_claimed"] and ready is not None and not ready():
            raise Held("execution readiness unavailable before launch claim")
        if not existing["launch_claimed"] and self.registry.unresolved():
            raise Held("executor reconciliation required")
        job, claimed = self.registry.claim_start(id, configuration_hash)
        if not claimed:
            return job
        try:
            # Both durable registration and exclusive launch intent exist now.
            container = self.engine.create(job)
            job = self.registry.transition(id, "created", container_id=container)
            if self.registry.clock() >= job[
                "deadline"
            ] - 10 or self.registry.monotonic() >= job.get(
                "useful_monotonic_deadline", 0
            ):
                raise Held("useful deadline exhausted during creation")
            self.engine.start(container)
            return self.registry.transition(id, "running")
        except Exception:
            return self.registry.transition(
                id, "unknown", reason="Engine launch acknowledgement uncertain"
            )

    def observe(self, id):
        with self.registry.job_lock(id):
            return self._observe(id)

    def _observe(self, id):
        job = self.registry.get(id)
        if job["state"] == "not_started":
            return job
        if job["state"] == "stopped":
            return self._outputs(job)  # durable proof survives retention cleanup
        if not job["launch_claimed"]:
            return job
        try:
            self._daemon(job)
            matches = self.engine.discover(job["execution"])
            if (
                not matches
                and job["state"] == "unknown"
                and hasattr(self.engine, "not_started_proof")
            ):
                proof = self.engine.not_started_proof(job)
                if proof:
                    return self.registry.mark_not_started(id, proof)
            if len(matches) != 1:
                raise Held("missing or ambiguous registration")
            found = matches[0]
            if found["execution"] != job["execution"] or not re.fullmatch(
                "[a-f0-9]{64}", found["id"]
            ):
                raise Held("foreign registration")
            if job["container_id"] and job["container_id"] != found["id"]:
                raise Held("container changed")
            inspection = self.engine.inspect(found["id"])
            if (
                not inspection
                or inspection["execution"] != job["execution"]
                or inspection["id"] != found["id"]
            ):
                raise Held("inspection mismatch")
            if inspection["running"]:
                return self.registry.transition(id, "running", container_id=found["id"])
            proof = self.engine.stopped_proof(job, inspection)
            if not proof:
                raise Held("termination evidence missing")
            job = self.registry.transition(
                id, "stopped", container_id=found["id"], proof=proof
            )
            return self._outputs(job)
        except Exception:
            return self.registry.transition(
                id, "unknown", reason="Exact execution termination unresolved"
            )

    def _outputs(self, job):
        if hasattr(self.engine, "finalize_security"):
            try:
                self.engine.finalize_security(job)
            except Exception:
                return self.registry.hold_output(job["execution"]["job_id"])
        if not hasattr(self.engine, "finalize_output"):
            return job  # minimal injected test adapter
        if (job.get("result") or {}).get("output_artifact_id") and not job.get(
            "output_hold"
        ):
            if hasattr(self.engine, 'retire_network'):
                with self.registry.transaction() as db:
                    returned = db.execute("SELECT 1 FROM events WHERE kind='workspace_returned' AND identity=?",
                                          (job['execution']['job_id'],)).fetchone()
                if returned:
                    try:self.engine.retire_network(job)
                    except Exception:pass # durable intent permits readback, never write replay
            return job
        try:
            self.engine.finalize_output(job)
            current = self.registry.get(job["execution"]["job_id"])
            if (
                current["stopped_proof"] != job["stopped_proof"]
                or current.get("output_hold")
                or not (current.get("result") or {}).get("output_artifact_id")
            ):
                raise Held("immutable stopped output unavailable")
            return current
        except Exception:
            return self.registry.hold_output(job["execution"]["job_id"])

    def reconcile_all(self):
        orphans = []
        try:
            if self.engine.identity() != (
                self.registry.daemon_id,
                self.registry.daemon_session,
            ):
                raise Held("daemon changed")
            inventory = self.engine.inventory()
            if not isinstance(inventory, list) or len(inventory) > 256:
                raise Held("bounded complete inventory required")
            known = {job["execution"]["job_id"]: job for job in self.registry.all()}
            seen = set()
            for item in inventory:
                try:
                    ref = item["execution"]
                    validate("execution_reference", ref)
                    if ref[
                        "deployment_id"
                    ] != self.registry.deployment_id or not re.fullmatch(
                        "[a-f0-9]{64}", item["id"]
                    ):
                        raise Held("foreign inventory")
                except Exception:
                    # A subsequently absent malformed/foreign execution is not
                    # independent proof that its descendants stopped.
                    try:
                        orphans.append(digest({"unresolved_inventory": item}))
                    except Exception:
                        orphans.append(digest({"unparseable_inventory": True}))
                    raise
                job = known.get(ref["job_id"])
                if item["id"] in seen:
                    raise Held("duplicate inventory")
                seen.add(item["id"])
                if (
                    not job
                    or job["state"] == "not_started"
                    or not job["launch_claimed"]
                    or job["execution"] != ref
                    or job["container_id"]
                    and job["container_id"] != item["id"]
                ):
                    orphans.append(
                        digest({"container_id": item["id"], "execution": ref})
                    )
                    if job:
                        self.registry.transition(
                            ref["job_id"],
                            "unknown",
                            reason="Unclaimed or foreign execution discovered",
                        )
            for id in known:
                self.observe(id)
            result = self.registry.record_inventory(orphans)
        except Exception:
            result = self.registry.record_inventory(orphans, uncertain=True)
        return {**result, "ready": not self.registry.unresolved()}

    def stop(self, id, ref, reason):
        with self.registry.job_lock(id):
            return self._stop(id, ref, reason)

    @property
    def retention(self):
        if not hasattr(self, '_retention'):
            from .job_retention import JobRetention
            self._retention = JobRetention(self)
        return self._retention

    def acknowledge_output(self,id,ref,artifact_id,bundle_sha256):
        """The trusted runner acknowledges its validated immutable output copy."""
        with self.registry.job_lock(id):
            job=self.registry.get(id)
            if job['execution']!=ref:raise Conflict('output acknowledgement identity mismatch')
            self._daemon(job)
            if job['state']!='stopped' or job.get('output_hold') or (job.get('result') or {}).get('output_artifact_id')!=artifact_id:
                raise Held('exact stopped output required before workspace reuse')
            artifact=self.registry.artifact(artifact_id,ref)
            if artifact['metadata'].get('bundle_sha256')!=bundle_sha256:
                raise Conflict('acknowledged output digest mismatch')
            from .retention import return_workspace
            # A repeated acknowledgement must not inspect or clear a reused slot.
            with self.registry.transaction() as c:
                prior=c.execute("SELECT body FROM events WHERE kind='workspace_returned' AND identity=?",(id,)).fetchone()
            if not prior:
                inspection=self.engine.inspect(job['container_id'])
                if inspection['execution']!=ref or inspection['id']!=job['container_id'] or inspection['running']:
                    raise Held('current exact container must remain stopped')
                self.engine.finalize_security(job)
            return_workspace(self.registry,self.engine.storage,job)
            retired = True
            if hasattr(self.engine, 'retire_network'):
                try:
                    retired = self.engine.retire_network(job) is True
                except Exception:
                    # Workspace/output acknowledgement remains valid. Retain the
                    # network intent and reconcile by readback on the next ack.
                    retired = False
            return {'execution':ref,'output_artifact_id':artifact_id,'workspace_returned':True,
                    'network_retired':retired}

    def _stop(self, id, ref, reason):
        job = self.registry.get(id)
        if job["execution"] != ref:
            raise Conflict("stop identity mismatch")
        if reason not in ("cancellation", "deadline", "owner"):
            raise ValueError("typed stop reason required")
        if job["state"] == "not_started":
            return job
        if job["state"] == "stopped":
            return self._outputs(job)
        self.registry.transition(id, "stopping")
        try:
            self._daemon(job)
            current = self._observe(id)
            if current["state"] == "stopped":
                return current
            if not current["container_id"]:
                raise Held("no exact container to stop")
            self.engine.stop(current["container_id"])
            return self._observe(id)
        except Exception:
            return self.registry.transition(
                id, "unknown", reason="Exact stop acknowledgement unresolved"
            )
