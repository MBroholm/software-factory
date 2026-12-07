"""Private quota-backed preparation and stopped snapshots.

QuotaPool requires owner-preprovisioned kernel-limited slots. It never creates
an unlimited replacement or enables host quotas. Task context/commands are
resolved by trusted controller policy; caller input cannot supply launch argv.
"""

import fcntl
import json
import math
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import time
from .contracts import strict_json, MAX_BODY
from .identity import canonical, digest, identifier
from .registry import Held, Conflict, Missing
from .task_files import import_bundle, export_bundle, inventory, validate_bundle


def private_directory(path):
    path = Path(path)
    if (
        not path.is_absolute()
        or not path.is_dir()
        or any(p.is_symlink() for p in (path, *path.parents))
    ):
        raise ValueError("real absolute private directory required")
    st = path.stat()
    if st.st_uid != os.getuid() or st.st_mode & 0o077:
        raise ValueError("owner-only directory required")
    return path


def private_json(path):
    path = Path(path)
    if path.is_symlink():
        raise ValueError("protected file symlink refused")
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW)
    with os.fdopen(fd, "rb") as source:
        import stat

        st = os.fstat(source.fileno())
        if (
            not stat.S_ISREG(st.st_mode)
            or st.st_uid != os.getuid()
            or st.st_mode & 0o077
            or st.st_size > MAX_BODY
        ):
            raise ValueError("private bounded file required")
        return strict_json(source.read(MAX_BODY + 1))


def write_private(path, value):
    data = canonical(value).encode()
    if len(data) > MAX_BODY:
        raise ValueError("protected context ceiling")
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
    with os.fdopen(fd, "wb") as output:
        output.write(data)
        output.flush()
        os.fsync(output.fileno())


class QuotaPool:
    def __init__(self, registry, root, *, reserve_bytes=512 * 1024 * 1024):
        self.registry = registry
        self.root = private_directory(root)
        self.pool = private_directory(self.root / ".pool")
        marker = private_json(self.root / ".deployment.json")
        if (
            not isinstance(marker, dict)
            or set(marker) != {"version", "deployment_id", "slots"}
            or type(marker["version"]) != int
            or marker["version"] != 1
            or marker["deployment_id"] != registry.deployment_id
            or not isinstance(marker["slots"], dict)
            or not 0 < len(marker["slots"]) <= 256
        ):
            raise ValueError("owner-provisioned deployment pool required")
        self.slots = marker["slots"]
        for name, receipt in self.slots.items():
            if (
                not re.fullmatch("slot-[0-9]{4}", name)
                or not isinstance(receipt, dict)
                or set(receipt)
                != {
                    "driver",
                    "quota_id",
                    "limit_bytes",
                    "device",
                    "inode",
                    "owner_receipt_hash",
                }
                or receipt["driver"] not in ("btrfs-qgroup", "xfs-project")
                or not isinstance(receipt["quota_id"], str)
                or not re.fullmatch("[A-Za-z0-9_:/.-]{1,100}", receipt["quota_id"])
                or any(
                    type(receipt[k]) != int or receipt[k] < 1
                    for k in ("limit_bytes", "device", "inode")
                )
                or receipt["limit_bytes"] > 64 * 1024 * 1024
                or not isinstance(receipt["owner_receipt_hash"], str)
                or not re.fullmatch("[a-f0-9]{64}", receipt["owner_receipt_hash"])
            ):
                raise ValueError("typed owner quota provisioning receipts required")
        if type(reserve_bytes) != int or reserve_bytes < 512 * 1024 * 1024:
            raise ValueError("minimum host reserve required")
        self.reserve_bytes = reserve_bytes

    def _event(self, id, body):
        with self.registry.transaction() as db:
            db.execute(
                "INSERT INTO events(kind,identity,body) VALUES (?,?,?)",
                ("quota_lease", id, canonical(body)),
            )

    def allocate(self, job, limit):
        id = identifier(job["execution"]["job_id"])
        workspace = identifier(job["registration"]["configuration"]["workspace_id"])
        if job["execution"]["deployment_id"] != self.registry.deployment_id:
            raise ValueError("foreign quota deployment")
        if type(limit) != int or not 1024 <= limit <= 64 * 1024 * 1024:
            raise ValueError("reviewed quota limit required")
        fd = os.open(
            self.root / ".pool.lock", os.O_CREAT | os.O_RDWR | os.O_NOFOLLOW, 0o600
        )
        try:
            lock_end = time.monotonic() + 5
            while True:
                try:
                    fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
                    break
                except BlockingIOError:
                    if time.monotonic() >= lock_end:
                        raise Held("quota allocator still in progress")
                    time.sleep(0.01)
            with self.registry.transaction() as db:
                old = db.execute(
                    "SELECT body FROM events WHERE kind='quota_lease' AND identity=? ORDER BY seq DESC LIMIT 1",
                    (id,),
                ).fetchone()
            if old:
                lease = json.loads(old[0])
                if lease["execution"] != job["execution"] or lease["limit"] != limit:
                    raise Conflict("quota lease changed")
                if lease["state"] != "verified":
                    raise Held("prior quota allocation unresolved")
                target = self.root / self.registry.deployment_id / workspace
                st = target.stat()
                if (
                    target.is_symlink()
                    or [st.st_dev, st.st_ino] != lease["filesystem_identity"]
                ):
                    raise Held("quota workspace identity changed")
                return lease["quota"]
            usage = os.statvfs(self.root)
            if usage.f_bavail * usage.f_frsize < self.reserve_bytes + 2 * limit:
                raise Held("host storage reserve unavailable")
            slots = sorted(
                p for p in self.pool.iterdir() if re.fullmatch("slot-[0-9]{4}", p.name)
            )
            if not slots:
                raise Held("preprovisioned quota slots exhausted")
            source = private_directory(slots[0])
            declared = self.slots.get(source.name)
            identity = source.stat()
            if (
                not declared
                or declared["limit_bytes"] != limit
                or declared["device"] != identity.st_dev
                or declared["inode"] != identity.st_ino
            ):
                raise Held(
                    "quota slot does not match reviewed owner/kernel provisioning identity"
                )
            if any(source.iterdir()):
                raise Held("fresh empty quota slot required")
            parent = self.root / self.registry.deployment_id
            parent.mkdir(mode=0o700, exist_ok=True)
            private_directory(parent)
            target = parent / workspace
            if target.exists() or target.is_symlink():
                raise Held("workspace already exists")
            st = source.stat()
            lease = {
                "execution": job["execution"],
                "workspace_id": workspace,
                "limit": limit,
                "slot": source.name,
                "filesystem_identity": [st.st_dev, st.st_ino],
                "owner_quota_receipt": declared,
                "state": "intent",
            }
            self._event(id, lease)
            source.rename(target)
            # Only the trusted helper runs here. It receives no inherited model,
            # runner or GitHub environment, and cannot choose another directory.
            try:
                timeout = min(
                    30,
                    job["deadline"] - 10 - self.registry.clock(),
                    job["useful_monotonic_deadline"] - self.registry.monotonic(),
                )
                if timeout <= 0:
                    raise Held("quota preparation useful deadline expired")
                result = subprocess.run(
                    [
                        sys.executable,
                        "-I",
                        str(Path(__file__).with_name("quota_probe.py")),
                        str(target),
                        str(limit),
                    ],
                    env={"LANG": "C.UTF-8"},
                    stdout=subprocess.PIPE,
                    stderr=subprocess.DEVNULL,
                    timeout=timeout,
                    check=True,
                )
                evidence = strict_json(result.stdout)
                if (
                    evidence.get("quota_denial") != "EDQUOT"
                    or evidence.get("limit_bytes") != limit
                    or not 0 <= evidence.get("written_bytes", limit + 1) <= limit
                ):
                    raise ValueError("quota not proven")
            except Exception:
                raise Held(
                    "kernel quota enforcement unavailable; slot retained"
                ) from None
            quota = {
                "workspace_id": workspace,
                "job_id": id,
                "bytes": limit,
                "enforced": True,
                "receipt_hash": digest({"lease": lease, "kernel_evidence": evidence}),
            }
            self._event(id, {**lease, "state": "verified", "quota": quota})
            return quota
        finally:
            os.close(fd)


class Storage:
    def __init__(
        self,
        registry,
        root,
        quotas,
        *,
        resolve_context=None,
        payload_owner=None,
        network_policy=None,
        capability_context=None,
    ):
        self.registry = registry
        self.root = Path(root)
        self.quotas = quotas
        self.resolve_context = resolve_context
        if not self.root.is_absolute() or any(
            p.is_symlink() for p in (self.root, *self.root.parents)
        ):
            raise ValueError("real storage root required")
        self.capability_context = capability_context
        self.network_policy = network_policy
        self.payload_owner = payload_owner or self._payload_owner

    @staticmethod
    def _payload_owner(path):
        # The rootless executor container's mapped root needs CHOWN for this
        # preparation. Failure is fatal; no same-UID payload fallback exists.
        def unreadable(error):
            raise error

        # Finish traversing each directory before handing it to the payload.
        # CHOWN does not grant permission to traverse another UID's private dir.
        if path.is_dir() and not path.is_symlink():
            for folder, dirs, files in os.walk(
                path, topdown=False, followlinks=False, onerror=unreadable
            ):
                for leaf in dirs + files:
                    os.chown(Path(folder) / leaf, 2000, 2000, follow_symlinks=False)
        os.chown(path, 2000, 2000, follow_symlinks=False)

    def workspace(self, job):
        ref = job["execution"]
        if ref["deployment_id"] != self.registry.deployment_id:
            raise ValueError("foreign workspace")
        return (
            self.root
            / self.registry.deployment_id
            / identifier(job["registration"]["configuration"]["workspace_id"])
        )

    def _prepared(self, id):
        with self.registry.transaction() as db:
            row = db.execute(
                "SELECT body FROM events WHERE kind='stage_prepared' AND identity=? ORDER BY seq DESC LIMIT 1",
                (id,),
            ).fetchone()
        return json.loads(row[0]) if row else None

    def prepare(self, job, profile):
        if self.resolve_context is None:
            raise Held("trusted launch policy resolver unavailable")
        ref = job["execution"]
        config = job["registration"]["configuration"]
        id = ref["job_id"]
        network = None
        if ref["stage"] == "agent":
            if self.network_policy is None:
                raise Held("trusted job network policy unavailable")
            network = self.network_policy(job)
            if not isinstance(network, dict):
                raise Held("trusted job network policy unavailable")
        old = self._prepared(id)
        if old:
            if old["execution"] != ref or old["profile_hash"] != digest(profile):
                raise Conflict("immutable prepared stage changed")
            control = private_json(self.workspace(job) / "control/job.json")
            if digest(control) != old["control_hash"] or (
                network is not None and control.get("network_policy") != network
            ):
                raise Held("protected stage context changed")
            return old["quota"]
        try:
            artifact = self.registry.artifact(config["input_artifact_id"], ref)
        except Missing:
            raise Held("accepted input unavailable") from None
        if (
            artifact["state"] != "accepted"
            or artifact["metadata"]["direction"] != "input"
        ):
            raise Held("accepted input required")
        data = self.registry.content(config["input_artifact_id"], ref)
        receipt = {
            k: artifact["metadata"][k]
            for k in ("manifest", "bundle_sha256", "byte_count", "file_count")
        }
        entries = validate_bundle(data, receipt)
        if any(name.split("/")[0] not in ("task", "context.json") for name in entries):
            raise ValueError("task/context inputs only")
        entry = entries.get("context.json")
        if not entry or entry[1] != "file":
            raise ValueError("regular immutable input context required")
        context = strict_json(entry[2])
        if (
            not isinstance(context, dict)
            or digest(context) != config["context_ref"]
            or type(context.get("version")) != int
            or context["version"] != 1
            or context.get("attempt_id") != ref["attempt_id"]
            or context.get("stage") != ref["stage"]
            or context.get("image") != profile["image"]
            or context.get("attempt_deadline") != job["deadline"]
            or type(context.get("stage_deadline")) not in (int, float)
            or not math.isfinite(context["stage_deadline"])
            or not self.registry.clock()
            < context["stage_deadline"]
            <= job["deadline"] - 10
        ):
            raise ValueError("input context identity/deadline mismatch")
        resolved = self.resolve_context(job, profile, context)
        if not isinstance(resolved, dict):
            raise ValueError("trusted resolved context required")
        resolved = dict(resolved)
        suite_metadata = resolved.pop("suite_metadata", None)
        if suite_metadata is not None and (
            ref["stage"] != "verification"
            or not isinstance(suite_metadata, dict)
            or set(suite_metadata) != {"argv", "cwd", "image"}
        ):
            raise ValueError("trusted verifier metadata required")
        mono = self.registry.monotonic()
        stage_mono = min(
            job["useful_monotonic_deadline"],
            mono + context["stage_deadline"] - self.registry.clock(),
        )
        if job["boot_id"] != self.registry.boot_id or stage_mono <= mono:
            raise Held("original stage clock identity/budget unavailable")
        protected = {
            **resolved,
            "version": 1,
            "execution": ref,
            "deadline": job["deadline"],
            "stage_deadline": context["stage_deadline"],
            "maximum_duration": min(job["maximum_duration"], stage_mono - mono),
            "stage_monotonic_deadline": stage_mono,
            "useful_monotonic_deadline": job["useful_monotonic_deadline"],
            "boot_id": job["boot_id"],
            "profile_hash": digest(profile),
            "output_bytes": profile["output_bytes"],
        }
        if "network_policy" in resolved:
            raise ValueError("network policy belongs to executor adapter")
        if network is not None:
            protected["network_policy"] = network
            if self.capability_context is None:
                raise Held("trusted capability context unavailable")
            if "FACTORY_JOB_CAPABILITY" in resolved.get("environment", {}):
                raise ValueError("job capability belongs to executor adapter")
            capability = self.capability_context(job, context["stage_deadline"])
            if not isinstance(capability, dict) or set(capability) != {
                "FACTORY_JOB_CAPABILITY"
            }:
                raise Held("exact job capability context required")
            protected["environment"] = {**resolved.get("environment", {}), **capability}
        if len(canonical(protected).encode()) > MAX_BODY:
            raise ValueError("protected context ceiling")
        quota = self.quotas.allocate(job, profile["task_bytes"])
        root = private_directory(self.workspace(job))
        # Never overwrite an incomplete or potentially executed prior staging.
        if any(root.iterdir()):
            raise Held("workspace staging already exists; reconcile without overwrite")
        import_bundle(data, receipt, root / "input")
        task = root / "input/task"
        if not task.is_dir() or task.is_symlink():
            raise ValueError("task directory required")
        _, source = inventory(task)  # Revalidate links against the task mount alone.
        task.rename(root / "task")
        (root / "task").chmod(0o755)
        for name in ("control", "receipts", "output"):
            (root / name).mkdir(mode=0o700)
        # Set the mount mode before handing ownership to the payload. The
        # trusted executor needs CHOWN, not FOWNER, and cannot chmod afterward.
        (root / "output").chmod(0o755)
        self.payload_owner(root / "task")
        self.payload_owner(root / "output")
        write_private(root / "control/job.json", protected)
        prepared = {
            "execution": ref,
            "profile_hash": digest(profile),
            "quota": quota,
            "control_hash": digest(protected),
            "source_before": digest(source),
            "input_receipt_hash": digest(receipt),
        }
        if suite_metadata is not None:
            prepared["suite_metadata"] = suite_metadata
        with self.registry.transaction() as db:
            db.execute(
                "INSERT INTO events(kind,identity,body) VALUES (?,?,?)",
                ("stage_prepared", id, canonical(prepared)),
            )
        return quota

    def acknowledge_supervisor(self, job, inspection):
        if inspection["execution"] != job["execution"] or not inspection["running"]:
            raise Held("exact live supervisor handshake required")
        path = self.workspace(job) / "control/start.json"
        expected = {"execution": job["execution"], "container_id": inspection["id"]}
        if path.exists():
            if private_json(path) != expected:
                raise Conflict("supervisor acknowledgement changed")
        else:
            write_private(path, expected)

    def supervisor_receipt(self, job):
        path = self.workspace(job) / "receipts/supervisor.json"
        if not path.exists() and not path.is_symlink():
            return None
        receipt = private_json(path)
        prepared = self._prepared(job["execution"]["job_id"])
        if (
            not prepared
            or prepared["execution"] != job["execution"]
            or receipt.get("context_hash") != prepared["control_hash"]
        ):
            raise Held("protected supervisor context mismatch")
        return receipt

    def snapshot(self, job):
        current = self.registry.get(job["execution"]["job_id"])
        if (
            current["execution"] != job["execution"]
            or current["state"] != "stopped"
            or not current.get("stopped_proof")
        ):
            raise Held("exact stopped proof required for snapshot")
        prepared = self._prepared(job["execution"]["job_id"])
        if not prepared or prepared["execution"] != job["execution"]:
            raise Held("prepared source identity unavailable")
        root = self.workspace(job)
        control = private_json(root / "control/job.json")
        if digest(control) != prepared["control_hash"]:
            raise Held("protected snapshot policy changed")
        cap = control["output_bytes"]
        usage = os.statvfs(self.registry.root)
        if usage.f_bavail * usage.f_frsize < 512 * 1024 * 1024 + 3 * cap:
            raise Held("snapshot host storage reserve unavailable")
        task, task_receipt = export_bundle(root / "task", max_bytes=cap)
        report, report_receipt = export_bundle(root / "output", max_bytes=cap)
        # Both exports are inert, independently validated snapshots. No control,
        # receipt channel or original input metadata crosses back to the runner.
        with tempfile.TemporaryDirectory(
            dir=self.registry.root, prefix=".snapshot-"
        ) as folder:
            snapshot = Path(folder)
            import_bundle(task, task_receipt, snapshot / "task", max_bytes=cap)
            import_bundle(report, report_receipt, snapshot / "report", max_bytes=cap)
            data, receipt = export_bundle(snapshot, max_bytes=cap)
        suite_receipt = None
        if prepared.get("suite_metadata") is not None:
            supervisor = self.supervisor_receipt(job)
            if supervisor is not None:
                import uuid

                if (
                    supervisor.get("context_hash") != prepared["control_hash"]
                    or supervisor.get("exit_code")
                    != current["stopped_proof"]["inspection"]["exit_code"]
                ):
                    raise Held("protected verifier receipt binding mismatch")
                payload_exit = supervisor.get("payload_exit_code")
                suite_receipt = {
                    **prepared["suite_metadata"],
                    "started_at": supervisor["started_at"],
                    "ended_at": supervisor["finished_at"],
                    "exit_code": supervisor["exit_code"],
                    "signal": -payload_exit
                    if type(payload_exit) == int and -64 <= payload_exit < 0
                    else None,
                    "timeout": supervisor["reason"]
                    in ("deadline", "clock_uncertainty"),
                    "output_hash": supervisor["output_sha256"],
                    "log_id": str(
                        uuid.uuid5(
                            uuid.UUID(job["execution"]["job_id"]), "supervisor-log"
                        )
                    ),
                    "environment": "docker-v1 protected supervisor; offline verifier",
                }
        return self.registry.publish_output(
            job["execution"]["job_id"], data, receipt, suite_receipt=suite_receipt
        )
