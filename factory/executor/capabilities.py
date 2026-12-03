"""Executor-only capability issuance. Gateway mounts this registry read-only.

The plaintext capability is returned once for the fresh job configuration; only
its hash is retained. Lost issuance acknowledgement cannot mint a replacement.
"""

import hashlib
import json
import math
import os
from pathlib import Path
import secrets
import time
from .contracts import validate
from .identity import canonical, identifier


def host_boot_id():
    return Path("/proc/sys/kernel/random/boot_id").read_text().strip()


class CapabilityStore:
    def __init__(
        self,
        root,
        deployment_id,
        *,
        clock=time.time,
        monotonic=time.monotonic,
        boot_id=None,
    ):
        self.root = Path(root)
        self.deployment_id = identifier(deployment_id)
        self.clock = clock
        self.monotonic = monotonic
        self.boot_id = boot_id or host_boot_id()
        self.root.mkdir(parents=True, mode=0o700, exist_ok=True)
        for directory in (
            self.root,
            self.root / "jobs",
            self.root / "tokens",
            self.root / "revoked",
        ):
            if directory.is_symlink():
                raise ValueError("private real capability directory required")
            directory.mkdir(mode=0o700, exist_ok=True)
            if (
                directory.stat().st_uid != os.getuid()
                or directory.stat().st_mode & 0o077
            ):
                raise ValueError("private capability registry required")

    def _create(self, path, value):
        fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
        try:
            with os.fdopen(fd, "wb") as target:
                target.write(canonical(value).encode())
                target.flush()
                os.fsync(target.fileno())
            directory = os.open(path.parent, os.O_DIRECTORY)
            try:
                os.fsync(directory)
            finally:
                os.close(directory)
        except BaseException:
            # Preserve a partially issued identity. No replacement token may be
            # minted after uncertain persistence.
            raise

    def issue(self, ref, *, deadline, model, reasoning_effort):
        validate("execution_reference", ref)
        if ref["deployment_id"] != self.deployment_id or ref["stage"] != "agent":
            raise ValueError("agent deployment capability required")
        if model != "gpt-6.1-sol" or reasoning_effort != "low":
            raise ValueError("unreviewed model configuration")
        now = self.clock()
        if (
            type(deadline) not in (int, float)
            or not math.isfinite(deadline)
            or not now < deadline <= now + 1790
        ):
            raise ValueError("bounded job deadline required")
        token = secrets.token_urlsafe(32)
        hash = hashlib.sha256(token.encode()).hexdigest()
        record = {
            "version": 1,
            "execution": ref,
            "model": model,
            "reasoning_effort": reasoning_effort,
            "issued_at": now,
            "deadline": deadline,
            "boot_id": self.boot_id,
            "monotonic_deadline": self.monotonic() + deadline - now,
        }
        try:
            self._create(self.root / "jobs" / ref["job_id"], {"capability_hash": hash})
        except FileExistsError:
            raise ValueError("job capability already issued; cannot replace") from None
        self._create(self.root / "tokens" / hash, record)
        return token

    def revoke(self, job_id):
        identifier(job_id)
        path = self.root / "jobs" / job_id
        fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW)
        with os.fdopen(fd) as source:
            record = json.loads(source.read(1024))
        hash = record["capability_hash"]
        if (
            not isinstance(hash, str)
            or len(hash) != 64
            or any(c not in "0123456789abcdef" for c in hash)
        ):
            raise ValueError("invalid capability index")
        try:
            self._create(self.root / "revoked" / hash, {"revoked": True})
        except FileExistsError:
            pass


class JobCapabilities:
    """Trusted registry binding. Plaintext goes only to protected launch context."""

    def __init__(self, registry, store):
        if (
            registry.deployment_id != store.deployment_id
            or registry.boot_id != store.boot_id
        ):
            raise ValueError("capability deployment/boot mismatch")
        self.registry = registry
        self.store = store

    def prepare(self, job, stage_deadline):
        from .registry import Held

        current = self.registry.get(job["execution"]["job_id"])
        if (
            current["execution"] != job["execution"]
            or current["registration"] != job["registration"]
            or job["execution"]["stage"] != "agent"
            or current["state"] == "stopped"
            or job["boot_id"] != self.store.boot_id
        ):
            raise Held("exact live agent registration required")
        now = self.store.clock()
        mono = self.store.monotonic()
        deadline = min(
            stage_deadline,
            job["deadline"] - 10,
            now + job["useful_monotonic_deadline"] - mono,
        )
        token = self.store.issue(
            job["execution"],
            deadline=deadline,
            model="gpt-6.1-sol",
            reasoning_effort="low",
        )
        # Neither durable events nor public job status contain plaintext.
        with self.registry.transaction() as db:
            db.execute(
                "INSERT INTO events(kind,identity,body) VALUES (?,?,?)",
                (
                    "capability_issued",
                    job["execution"]["job_id"],
                    canonical({"execution": job["execution"], "deadline": deadline}),
                ),
            )
        return {"FACTORY_JOB_CAPABILITY": token}

    def revoke_stopped(self, job):
        from .registry import Held

        current = self.registry.get(job["execution"]["job_id"])
        if (
            current["execution"] != job["execution"]
            or current["state"] != "stopped"
            or not current.get("stopped_proof")
        ):
            raise Held("durable exact stopped proof required for capability retirement")
        id = job["execution"]["job_id"]
        index = self.store.root / "jobs" / id
        # No issuance is safe, but a symlink/partial index is never ignored.
        if index.exists() or index.is_symlink():
            self.store.revoke(id)
        with self.registry.transaction() as db:
            if not db.execute(
                "SELECT 1 FROM events WHERE kind='capability_retired' AND identity=?",
                (id,),
            ).fetchone():
                db.execute(
                    "INSERT INTO events(kind,identity,body) VALUES (?,?,?)",
                    (
                        "capability_retired",
                        id,
                        canonical({"execution": job["execution"]}),
                    ),
                )
