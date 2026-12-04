"""Private durable executor ownership. Intent always precedes Engine effects.

Owner maintenance may expire acknowledged payloads, retaining metadata. Unknown ownership
survives process restart and blocks a fresh launch of the same job.
"""

from contextlib import contextmanager
import copy
import fcntl
import json
import math
import os
from pathlib import Path
import re
import sqlite3
import tempfile
import time
from .contracts import validate, MAX_BODY
from .identity import canonical, digest, identifier, configuration_hash
from .task_files import MAX_BYTES, MAX_FILES, validate_bundle


class Conflict(Exception):
    pass


from .errors import Held


class Missing(Exception):
    pass


class Registry:
    def __init__(
        self,
        root,
        deployment_id,
        daemon_id,
        daemon_session,
        *,
        clock=time.time,
        monotonic=time.monotonic,
        boot_id=None,
    ):
        self.root = Path(root)
        self.deployment_id = identifier(deployment_id)
        if not daemon_id or not daemon_session:
            raise ValueError("daemon/session identity required")
        self.daemon_id = daemon_id
        self.daemon_session = daemon_session
        self.clock = clock
        self.monotonic = monotonic
        self.boot_id = (
            boot_id or Path("/proc/sys/kernel/random/boot_id").read_text().strip()
        )
        if self.root.is_symlink():
            raise ValueError("private real registry directory required")
        self.root.mkdir(mode=0o700, parents=True, exist_ok=True)
        if self.root.stat().st_uid != os.getuid() or self.root.stat().st_mode & 0o077:
            raise ValueError("registry must be owner-only")
        self.path = self.root / "registry.sqlite3"
        if self.path.is_symlink():
            raise ValueError("registry symlink refused")
        fd = os.open(self.path, os.O_CREAT | os.O_RDWR | os.O_NOFOLLOW, 0o600)
        os.close(fd)
        if self.path.stat().st_uid != os.getuid() or self.path.stat().st_mode & 0o077:
            raise ValueError("registry must be owner-only")
        with self.transaction() as db:
            version = db.execute("PRAGMA user_version").fetchone()[0]
            if version not in (0, 1):
                raise ValueError("unsupported executor schema")
            if version == 0:
                if db.execute(
                    "SELECT name FROM sqlite_master WHERE type='table'"
                ).fetchall():
                    raise ValueError("unversioned registry is not empty")
                db.execute(
                    "CREATE TABLE identity (singleton INTEGER PRIMARY KEY CHECK(singleton=1), deployment TEXT NOT NULL)"
                )
                db.execute("INSERT INTO identity VALUES (1,?)", (self.deployment_id,))
                db.execute(
                    "CREATE TABLE jobs (id TEXT PRIMARY KEY, body TEXT NOT NULL)"
                )
                db.execute(
                    "CREATE TABLE artifacts (id TEXT PRIMARY KEY, body TEXT NOT NULL)"
                )
                db.execute(
                    "CREATE TABLE events (seq INTEGER PRIMARY KEY, kind TEXT NOT NULL, identity TEXT NOT NULL, body TEXT NOT NULL)"
                )
                for operation in ("UPDATE", "DELETE"):
                    db.execute(
                        f"CREATE TRIGGER events_no_{operation.lower()} BEFORE {operation} ON events BEGIN SELECT RAISE(ABORT,'immutable executor events'); END"
                    )
                db.execute("PRAGMA user_version=1")
            self._validate_schema(db)
            row = db.execute(
                "SELECT deployment FROM identity WHERE singleton=1"
            ).fetchone()
            if not row or row[0] != self.deployment_id:
                raise Conflict("foreign deployment registry")
        self.artifacts = self.root / "artifacts"
        self.artifacts.mkdir(mode=0o700, exist_ok=True)
        if self.artifacts.is_symlink() or self.artifacts.stat().st_mode & 0o077:
            raise ValueError("private artifact directory required")

    def _validate_schema(self, db):
        columns = {
            "identity": [("singleton", "INTEGER", 0, 1), ("deployment", "TEXT", 1, 0)],
            "jobs": [("id", "TEXT", 0, 1), ("body", "TEXT", 1, 0)],
            "artifacts": [("id", "TEXT", 0, 1), ("body", "TEXT", 1, 0)],
            "events": [
                ("seq", "INTEGER", 0, 1),
                ("kind", "TEXT", 1, 0),
                ("identity", "TEXT", 1, 0),
                ("body", "TEXT", 1, 0),
            ],
        }
        names = {
            r[0]
            for r in db.execute(
                "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'"
            )
        }
        if names != set(columns):
            raise ValueError("unsupported executor registry tables")
        for name, expected in columns.items():
            actual = [
                (r[1], r[2], r[3], r[5])
                for r in db.execute("PRAGMA table_info(" + name + ")")
            ]
            if actual != expected:
                raise ValueError("unsupported executor registry columns")
        for operation in ("UPDATE", "DELETE"):
            row = db.execute(
                "SELECT sql FROM sqlite_master WHERE type='trigger' AND name=?",
                ("events_no_" + operation.lower(),),
            ).fetchone()
            expected = f"CREATE TRIGGER events_no_{operation.lower()} BEFORE {operation} ON events BEGIN SELECT RAISE(ABORT,'immutable executor events'); END"
            if (
                not row
                or " ".join(row[0].split()).lower()
                != " ".join(expected.split()).lower()
            ):
                raise ValueError("immutable executor event guards required")
        if db.execute("PRAGMA quick_check(1)").fetchone()[0] != "ok":
            raise ValueError("executor registry integrity failure")

    @contextmanager
    def job_lock(self, id):
        # Serialize start/stop/reconciliation across API threads and processes.
        # SQLite still owns the once-only launch claim across process crashes.
        identifier(id)
        fd = os.open(
            self.root / ("job-" + id + ".lock"),
            os.O_CREAT | os.O_RDWR | os.O_NOFOLLOW,
            0o600,
        )
        end = time.monotonic() + 5
        try:
            while True:
                try:
                    fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
                    break
                except BlockingIOError:
                    if time.monotonic() >= end:
                        raise Held("job operation still in progress")
                    time.sleep(0.01)
            yield
        finally:
            os.close(fd)

    @contextmanager
    def transaction(self):
        db = sqlite3.connect(self.path, timeout=5, isolation_level=None)
        try:
            db.execute("PRAGMA synchronous=FULL")
            db.execute("BEGIN IMMEDIATE")
            yield db
            db.execute("COMMIT")
        except BaseException:
            if db.in_transaction:
                db.execute("ROLLBACK")
            raise
        finally:
            db.close()

    def _read(self, db, table, id):
        identifier(id)
        row = db.execute(f"SELECT body FROM {table} WHERE id=?", (id,)).fetchone()
        if not row:
            raise Missing("unknown " + table)
        return json.loads(row[0])

    def _write(self, db, table, id, body, kind):
        encoded = canonical(body)
        db.execute(
            f"INSERT INTO {table} VALUES (?,?) ON CONFLICT(id) DO UPDATE SET body=excluded.body",
            (id, encoded),
        )
        db.execute(
            "INSERT INTO events(kind,identity,body) VALUES (?,?,?)", (kind, id, encoded)
        )

    def _reference(self, ref):
        validate("execution_reference", ref)
        if ref["deployment_id"] != self.deployment_id:
            raise ValueError("foreign deployment")

    def register(self, request):
        if (
            not isinstance(request, dict)
            or set(request)
            != {"contract_version", "execution", "configuration", "deadline"}
            or type(request["contract_version"]) != int
            or request["contract_version"] != 1
        ):
            raise ValueError("invalid registration fields")
        if len(canonical(request).encode()) > MAX_BODY:
            raise ValueError("registration too large")
        ref = request["execution"]
        self._reference(ref)
        config = request["configuration"]
        deadline = request["deadline"]
        if not isinstance(config, dict) or set(config) != {
            "image_id",
            "policy_id",
            "input_artifact_id",
            "workspace_id",
            "context_ref",
        }:
            raise ValueError("fixed reviewed configuration required")
        for key in ("image_id", "policy_id"):
            if not isinstance(config[key], str) or not re.fullmatch(
                r"[A-Za-z0-9_.-]{1,100}", config[key]
            ):
                raise ValueError("reviewed profile ID required")
        for key in ("input_artifact_id", "workspace_id"):
            identifier(config[key])
        if not isinstance(config["context_ref"], str) or not re.fullmatch(
            "[a-f0-9]{64}", config["context_ref"]
        ):
            raise ValueError("context hash required")
        if type(deadline) not in (int, float) or not math.isfinite(deadline):
            raise ValueError("finite deadline required")
        if configuration_hash(ref, config, deadline) != ref["configuration_hash"]:
            raise ValueError("configuration hash mismatch")
        with self.transaction() as db:
            try:
                old = self._read(db, "jobs", ref["job_id"])
            except Missing:
                old = None
            if old:
                if old["registration"] != request:
                    raise Conflict("immutable job registration conflict")
                return old
            now = self.clock()
            if not now + 10 < deadline <= now + 1800:
                raise ValueError("expired useful budget or excessive original deadline")
            mono = self.monotonic()
            mono_deadline = mono + min(1790, deadline - now - 10)
            # Do not let a fresh job identity take over a retained workspace.
            for (raw,) in db.execute("SELECT body FROM jobs"):
                previous = json.loads(raw)
                if previous["execution"]["attempt_id"] == ref["attempt_id"] and (
                    previous["deadline"] != deadline
                    or previous["execution"]["generation"] != ref["generation"]
                ):
                    raise Conflict(
                        "original attempt deadline/generation cannot change between jobs"
                    )
                if previous["execution"]["attempt_id"] == ref["attempt_id"]:
                    if (
                        previous.get("boot_id") != self.boot_id
                        or "useful_monotonic_deadline" not in previous
                    ):
                        raise Conflict("original attempt clock identity is unavailable")
                    mono_deadline = min(
                        mono_deadline, previous["useful_monotonic_deadline"]
                    )
                if (
                    previous["registration"]["configuration"]["workspace_id"]
                    == config["workspace_id"]
                ):
                    raise Conflict("workspace already assigned")
            if mono_deadline <= mono:
                raise ValueError("original monotonic useful deadline expired")
            job = {
                "execution": copy.deepcopy(ref),
                "registration": copy.deepcopy(request),
                "deadline": deadline,
                "daemon_id": self.daemon_id,
                "daemon_session": self.daemon_session,
                "state": "intent",
                "launch_claimed": False,
                "container_id": None,
                "created_at": now,
                "updated_at": now,
                "maximum_duration": min(
                    1790, deadline - now - 10, mono_deadline - mono
                ),
                "useful_monotonic_deadline": mono_deadline,
                "boot_id": self.boot_id,
            }
            self._write(db, "jobs", ref["job_id"], job, "registered")
            return job

    def get(self, id):
        with self.transaction() as db:
            return self._read(db, "jobs", id)

    def all(self):
        with self.transaction() as db:
            return [
                json.loads(r[0])
                for r in db.execute("SELECT body FROM jobs ORDER BY id")
            ]

    def unresolved(self):
        with self.transaction() as db:
            row = db.execute(
                "SELECT body FROM events WHERE kind='inventory' AND identity=? ORDER BY seq DESC LIMIT 1",
                (self.deployment_id,),
            ).fetchone()
            inventory = json.loads(row[0]) if row else {}
        return bool(inventory.get("uncertain") or inventory.get("orphans")) or any(
            j.get("output_hold")
            or j["state"] == "unknown"
            or (j["launch_claimed"] and j["state"] in ("intent", "created", "stopping"))
            for j in self.all()
        )

    def record_inventory(self, orphans, *, uncertain=False):
        # Orphan disappearance cannot erase an observed execution. Only future
        # owner reconciliation with independent stop evidence may clear it.
        if not isinstance(orphans, list) or len(orphans) > 256:
            raise ValueError("bounded inventory required")
        if any(
            not isinstance(value, str) or not re.fullmatch("[a-f0-9]{64}", value)
            for value in orphans
        ):
            raise ValueError("inventory fingerprints required")
        with self.transaction() as db:
            row = db.execute(
                "SELECT body FROM events WHERE kind='inventory' AND identity=? ORDER BY seq DESC LIMIT 1",
                (self.deployment_id,),
            ).fetchone()
            prior = json.loads(row[0]) if row else {}
            combined = sorted(set(prior.get("orphans", [])) | set(orphans))
            body = {
                "orphans": combined[:256],
                "uncertain": bool(uncertain or len(combined) > 256),
                "daemon_id": self.daemon_id,
                "daemon_session": self.daemon_session,
            }
            db.execute(
                "INSERT INTO events(kind,identity,body) VALUES (?,?,?)",
                ("inventory", self.deployment_id, canonical(body)),
            )
            return body

    def claim_start(self, id, hash):
        with self.transaction() as db:
            job = self._read(db, "jobs", id)
            if hash != job["execution"]["configuration_hash"]:
                raise Conflict("configuration changed")
            if job["launch_claimed"]:
                return job, False
            if job["state"] != "intent" or job["deadline"] - 10 <= self.clock():
                raise Held("job not launchable")
            if (
                job.get("boot_id") != self.boot_id
                or job.get("useful_monotonic_deadline", 0) <= self.monotonic()
            ):
                raise Held("original job clock identity/budget unavailable")
            if (job["daemon_id"], job["daemon_session"]) != (
                self.daemon_id,
                self.daemon_session,
            ):
                raise Held("daemon identity changed")
            inventory = db.execute(
                "SELECT body FROM events WHERE kind='inventory' AND identity=? ORDER BY seq DESC LIMIT 1",
                (self.deployment_id,),
            ).fetchone()
            if inventory:
                evidence = json.loads(inventory[0])
                if evidence.get("uncertain") or evidence.get("orphans"):
                    raise Held("deployment inventory unresolved")
            for (raw,) in db.execute("SELECT body FROM jobs WHERE id<>?", (id,)):
                other = json.loads(raw)
                if (
                    other.get("output_hold")
                    or other["state"] == "unknown"
                    or other["launch_claimed"]
                    and other["state"] not in ("stopped", "not_started")
                ):
                    raise Held("another job owns the execution resource budget")
            artifact = (
                self._read(
                    db,
                    "artifacts",
                    job["registration"]["configuration"]["input_artifact_id"],
                )
                if db.execute(
                    "SELECT 1 FROM artifacts WHERE id=?",
                    (job["registration"]["configuration"]["input_artifact_id"],),
                ).fetchone()
                else None
            )
            if (
                not artifact
                or artifact["state"] != "accepted"
                or artifact["metadata"]["execution"] != job["execution"]
            ):
                raise Held("accepted exact-job input required")
            job.update(launch_claimed=True, updated_at=self.clock())
            self._write(db, "jobs", id, job, "launch_intent")
            return job, True

    def mark_not_started(self, id, proof):
        with self.transaction() as db:
            job = self._read(db, "jobs", id)
            if job["state"] == "not_started":
                return job
            if (
                job.get("container_id")
                or job["state"] != "unknown"
                or set(proof)
                != {
                    "kind",
                    "execution",
                    "daemon_id",
                    "daemon_session",
                    "registration_hash",
                    "observed_containers",
                    "checked_at",
                }
                or proof["kind"] != "container-create-not-issued"
                or proof["execution"] != job["execution"]
                or proof["registration_hash"] != digest(job["registration"])
                or proof["observed_containers"] != []
                or (proof["daemon_id"], proof["daemon_session"])
                != (job["daemon_id"], job["daemon_session"])
                or db.execute(
                    "SELECT 1 FROM events WHERE kind='launch_profile' AND identity=?",
                    (id,),
                ).fetchone()
            ):
                raise Held("definite non-dispatch proof required")
            job.update(
                state="not_started", not_started_proof=proof, updated_at=self.clock()
            )
            job.pop("hold_reason", None)
            self._write(db, "jobs", id, job, "not_started")
            return job

    def transition(self, id, state, *, container_id=None, proof=None, reason=None):
        if state not in ("created", "running", "stopping", "stopped", "unknown"):
            raise ValueError("invalid job state")
        with self.transaction() as db:
            job = self._read(db, "jobs", id)
            if job["state"] in ("stopped", "not_started"):
                return job
            if container_id is not None:
                if not re.fullmatch("[a-f0-9]{64}", container_id):
                    raise ValueError("immutable Engine ID required")
                if job["container_id"] and job["container_id"] != container_id:
                    raise Conflict("container identity changed")
                job["container_id"] = container_id
            if state == "stopped":
                validate("stopped_proof", proof)
                if (
                    proof["backend"] != "docker-v1"
                    or proof["execution"] != job["execution"]
                    or proof["container_id"] != job["container_id"]
                    or proof["daemon_id"] != job["daemon_id"]
                    or proof["daemon_session"] != job["daemon_session"]
                ):
                    raise ValueError("stopped proof identity mismatch")
                job["stopped_proof"] = copy.deepcopy(proof)
            job.update(state=state, updated_at=self.clock())
            if reason:
                job["hold_reason"] = (
                    reason  # fixed internal reason only, never raw Engine errors
                )
            elif state != "unknown":
                job.pop("hold_reason", None)
            self._write(db, "jobs", id, job, state)
            return job

    def register_artifact(self, metadata):
        keys = {
            "contract_version",
            "execution",
            "artifact_id",
            "direction",
            "manifest",
            "bundle_sha256",
            "byte_count",
            "file_count",
        }
        if (
            not isinstance(metadata, dict)
            or set(metadata) != keys
            or type(metadata["contract_version"]) != int
            or metadata["contract_version"] != 1
            or metadata["direction"] != "input"
        ):
            raise ValueError("input registration only")
        self._reference(metadata["execution"])
        id = identifier(metadata["artifact_id"])
        if len(canonical(metadata).encode()) > MAX_BODY:
            raise ValueError("artifact metadata too large")
        if (
            type(metadata["byte_count"]) != int
            or not 0 < metadata["byte_count"] <= MAX_BYTES
            or type(metadata["file_count"]) != int
            or not 0 <= metadata["file_count"] <= MAX_FILES
            or not isinstance(metadata["manifest"], list)
            or len(metadata["manifest"]) != metadata["file_count"]
            or not isinstance(metadata["bundle_sha256"], str)
            or not re.fullmatch("[a-f0-9]{64}", metadata["bundle_sha256"])
        ):
            raise ValueError("bounded artifact receipt required")
        with self.transaction() as db:
            try:
                old = self._read(db, "artifacts", id)
            except Missing:
                old = None
            if old:
                if old["metadata"] != metadata:
                    raise Conflict("immutable artifact conflict")
                return old
            body = {
                "metadata": copy.deepcopy(metadata),
                "state": "staging",
                "registration_hash": digest(metadata),
            }
            self._write(db, "artifacts", id, body, "artifact_registered")
            return body

    def artifact(self, id, ref=None):
        with self.transaction() as db:
            body = self._read(db, "artifacts", id)
        if ref is not None and body["metadata"]["execution"] != ref:
            raise Conflict("cross-job artifact")
        return body

    def accept_input(self, id, chunks):
        body = self.artifact(id)
        metadata = body["metadata"]
        if metadata["direction"] != "input":
            raise ValueError("input only")
        # Stage privately and publish only after total size/digest/manifest validation.
        # A partial upload never alters an existing accepted bundle.
        fd, name = tempfile.mkstemp(dir=self.artifacts, prefix=".upload-")
        try:
            with os.fdopen(fd, "wb") as target:
                total = 0
                for chunk in chunks:
                    if not isinstance(chunk, bytes):
                        raise ValueError("binary chunks required")
                    total += len(chunk)
                    if total > metadata["byte_count"] or total > MAX_BYTES:
                        raise ValueError("artifact byte ceiling")
                    target.write(chunk)
                target.flush()
                os.fsync(target.fileno())
            receipt = {
                k: metadata[k]
                for k in ("manifest", "bundle_sha256", "byte_count", "file_count")
            }
            validate_bundle(Path(name).read_bytes(), receipt)
            destination = self.artifacts / id
            with self.transaction() as db:
                current = self._read(db, "artifacts", id)
                if current["metadata"] != metadata:
                    raise Conflict("artifact registration changed")
                if current["state"] != "accepted":
                    os.replace(name, destination)
                    directory = os.open(self.artifacts, os.O_DIRECTORY)
                    try:
                        os.fsync(directory)
                    finally:
                        os.close(directory)
                    current["state"] = "accepted"
                    self._write(db, "artifacts", id, current, "artifact_accepted")
                return current
        finally:
            Path(name).unlink(missing_ok=True)

    def content(self, id, ref=None):
        artifact = self.artifact(id, ref)
        with self.transaction() as db:
            if db.execute("SELECT 1 FROM events WHERE kind='artifact_expired' AND identity=?", (id,)).fetchone():
                raise Missing('artifact payload expired by owner retention')
        if artifact["state"] != "accepted":
            raise Held("artifact unavailable")
        if artifact["metadata"]["direction"] == "output":
            job = self.get(artifact["metadata"]["execution"]["job_id"])
            if (
                job.get("output_hold")
                or job["state"] != "stopped"
                or digest(job["stopped_proof"])
                != artifact["metadata"]["stopped_proof_hash"]
            ):
                raise Held("output lacks exact stopped proof")
        path = self.artifacts / identifier(id)
        fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW)
        with os.fdopen(fd, "rb") as source:
            data = source.read(MAX_BYTES + 1)
        validate_bundle(
            data,
            {
                k: artifact["metadata"][k]
                for k in ("manifest", "bundle_sha256", "byte_count", "file_count")
            },
        )
        return data

    def publish_output(self, job_id, data, receipt, *, suite_receipt=None):
        """Trusted adapter only: publish one immutable snapshot after exact stop.

        There is intentionally no API route accepting an output registration or
        caller filesystem path. The adapter supplies bytes from its stopped job.
        """
        import uuid

        job = self.get(job_id)
        if job["state"] != "stopped":
            raise Held("output requires exact termination proof")
        validate_bundle(data, receipt)
        id = str(uuid.uuid5(uuid.UUID(job_id), "stopped-output"))
        metadata = {
            "artifact_id": id,
            "execution": job["execution"],
            "direction": "output",
            **receipt,
            "snapshot_hash": digest(receipt),
            "stopped_proof_hash": digest(job["stopped_proof"]),
        }
        if len(canonical(metadata).encode()) > MAX_BODY - 8192:
            raise ValueError("output metadata ceiling")
        expected_result = {
            "output_artifact_id": id,
            "output_receipt": copy.deepcopy(receipt),
        }
        if suite_receipt is not None:
            if (
                not isinstance(suite_receipt, dict)
                or len(canonical(suite_receipt).encode()) > 8192
            ):
                raise ValueError("bounded suite receipt required")
            expected_result["suite_receipt"] = copy.deepcopy(suite_receipt)
        fd, name = tempfile.mkstemp(dir=self.artifacts, prefix=".snapshot-")
        try:
            with os.fdopen(fd, "wb") as target:
                target.write(data)
                target.flush()
                os.fsync(target.fileno())
            with self.transaction() as db:
                current = self._read(db, "jobs", job_id)
                if current.get("stopped_proof") != job["stopped_proof"]:
                    raise Conflict("snapshot stop identity changed")
                try:
                    old = self._read(db, "artifacts", id)
                except Missing:
                    old = None
                if old:
                    if old["metadata"] != metadata:
                        raise Conflict("immutable output snapshot conflict")
                    if current.get("result") != expected_result:
                        raise Conflict("published output/job receipt mismatch")
                    if current.get("output_hold"):
                        current.pop("output_hold", None)
                        self._write(db, "jobs", job_id, current, "output_reconciled")
                    return old
                os.replace(name, self.artifacts / id)
                directory = os.open(self.artifacts, os.O_DIRECTORY)
                try:
                    os.fsync(directory)
                finally:
                    os.close(directory)
                artifact = {
                    "metadata": metadata,
                    "state": "accepted",
                    "registration_hash": digest(metadata),
                }
                self._write(db, "artifacts", id, artifact, "output_accepted")
                current["result"] = expected_result
                current.pop("output_hold", None)
                self._write(db, "jobs", job_id, current, "output_published")
                return artifact
        finally:
            Path(name).unlink(missing_ok=True)

    def hold_output(self, id):
        with self.transaction() as db:
            job = self._read(db, "jobs", id)
            if job["state"] != "stopped":
                raise Held("stopped proof required for output hold")
            job["output_hold"] = True
            self._write(db, "jobs", id, job, "output_unresolved")
            return job
