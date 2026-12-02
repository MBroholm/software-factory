"""Produce admission evidence from protected, current native probe receipts.

This owner-side maintenance path never runs task code or treats fixture output
as a readiness override. All nine probe receipts and their private artifacts
must exist, match this exact package/boot and remain fresh. Refresh cannot give
old observations a new lifetime. No HTTP endpoint issues or edits these inputs.
"""

import hashlib
import math
import os
from pathlib import Path
import tempfile
import time
from .identity import digest, canonical
from .preflight import CHECKS, Preflight, package_identity
from .registry import Held
from .storage import private_directory, private_json

OBSERVATIONS = {
    "delegated_limits": {
        "cpu_enforced": True,
        "memory_enforced": True,
        "pids_enforced": True,
    },
    "agent_gateway_allow": {"gateway_reached": True, "unapproved_request_denied": True},
    "verifier_network_deny": {"network_none": True, "egress_denied": True},
    "payload_authority": {
        "uid": 2000,
        "gid": 2000,
        "empty_capabilities": True,
        "no_new_privileges": True,
        "private_files_denied": True,
        "supervisor_control_denied": True,
        "namespace_escape_denied": True,
    },
    "independent_termination": {
        "descendants_terminated": True,
        "exact_registration_verified": True,
    },
    "model_compatibility": {
        "model": "gpt-6.1-sol",
        "reasoning_effort": "low",
        "auth_mode": "chatgpt",
        "actual_model_exchange": True,
    },
}
DENIALS = frozenset(
    (
        "public_tcp",
        "public_ipv6",
        "dns",
        "live_udp",
        "other_port",
        "host_loopback",
        "host_ipv6_loopback",
        "control-plane",
        "other-job",
    )
)


def qualification_matches(registry,evidence,now):
    with registry.transaction() as c:
        row=c.execute("SELECT body FROM events WHERE kind='native_qualification' AND identity=? ORDER BY seq DESC LIMIT 1",(registry.deployment_id,)).fetchone()
    if not row:return False
    import json
    value=json.loads(row[0])
    return bool(set(value)=={'version','evidence_hash','package_hash','boot_id','collection_id','qualified_at'} and
        value['version']==1 and value['evidence_hash']==digest(evidence) and
        value['package_hash']==evidence['package_hash'] and value['boot_id']==evidence['boot_id'] and
        value['collection_id']==evidence['collection_id'] and
        type(value['qualified_at']) in (int,float) and
        evidence['checked_at']<=value['qualified_at']<evidence['expires_at'] and value['qualified_at']<=now)


def qualify(runtime):
    """Owner-only acceptance of fresh native evidence for this package and boot.

    Live daemon/gateway identity remains checked at every admission. Kernel
    quota enforcement, immutable profiles and per-job isolation are still
    checked on each launch. Changed package/boot/collection requires new probes.
    """
    if runtime.config['admission_enabled']:raise Held('qualification requires disabled task admission')
    if not runtime.jobs.reconcile_all()['ready'] or any(j['state'] not in ('stopped','not_started') for j in runtime.registry.all()):
        raise Held('qualification requires a reconciled stopped deployment')
    runtime.preflight.check(require_fresh=True)
    evidence=runtime.preflight.read_evidence()
    value={'version':1,'evidence_hash':digest(evidence),'package_hash':evidence['package_hash'],
           'boot_id':evidence['boot_id'],'collection_id':evidence['collection_id'],'qualified_at':runtime.registry.clock()}
    if not evidence['checked_at']<=value['qualified_at']<evidence['expires_at']:
        raise Held('native evidence expired during qualification')
    with runtime.registry.transaction() as c:
        c.execute('INSERT INTO events(kind,identity,body) VALUES(?,?,?)',('native_qualification',runtime.registry.deployment_id,canonical(value)))
    return value


def observations(check, value, config):
    if not isinstance(value, dict):
        raise Held("typed native observations required")
    if check in OBSERVATIONS:
        expected = OBSERVATIONS[check]
        if set(value) != set(expected) or any(
            type(value[k]) is not type(v) or value[k] != v for k, v in expected.items()
        ):
            raise Held("positive exact native observations required")
    elif check == "kernel_quota":
        if (
            set(value) != {"denial", "limit_bytes", "written_bytes"}
            or value["denial"] != "EDQUOT"
            or type(value["limit_bytes"]) != int
            or not 1024 <= value["limit_bytes"] <= 64 * 1024 * 1024
            or type(value["written_bytes"]) != int
            or not 0 <= value["written_bytes"] <= value["limit_bytes"]
        ):
            raise Held("native EDQUOT proof required")
    elif check == "inspected_profiles":
        if value != {
            "profile_hashes": {key: digest(p) for key, p in config["profiles"].items()}
        }:
            raise Held("exact inspected profile set required")
    elif check == "agent_network_deny":
        if set(value) != DENIALS or any(value[k] is not True for k in DENIALS):
            raise Held("every required network denial must be observed")
    else:
        raise Held("unknown native check")


def native_collection(registry):
    """Latest trusted collection fences stale or manually assembled proof sets."""
    with registry.transaction() as connection:
        row = connection.execute(
            "SELECT body FROM events WHERE kind='native_readiness_collection_intent' AND identity=? ORDER BY seq DESC LIMIT 1",
            (registry.deployment_id,),
        ).fetchone()
        if not row:
            raise Held("trusted native collection required")
        start = __import__("json").loads(row[0])
        final = connection.execute(
            "SELECT kind,body FROM events WHERE kind IN ('native_readiness_collection_confirmed','native_readiness_collection_failed') AND identity=? ORDER BY seq DESC LIMIT 1",
            (start["id"],),
        ).fetchone()
    return {
        **start,
        "state": (
            "confirmed"
            if final[0] == "native_readiness_collection_confirmed"
            else "failed"
        )
        if final
        else "collecting",
        "receipt_hashes": __import__("json").loads(final[1]).get("receipt_hashes", {})
        if final
        else {},
    }


class ReadinessProducer:
    def __init__(self, config, engine, *, clock=time.time, monotonic=time.monotonic):
        self.config = config
        self.engine = engine
        self.clock = clock
        self.monotonic = monotonic
        self.registry = engine.registry
        self.root = private_directory(config["preflight_receipt_root"])
        state = private_directory(config["state_root"])
        self.destination = Path(config["preflight_file"])
        if self.destination != state / "readiness.json":
            raise ValueError("readiness output must be the fixed state readiness.json")
        storage = Path(config["storage_root"])
        if self.root.is_relative_to(storage) or storage.is_relative_to(self.root):
            raise ValueError("probe receipts must be outside task storage")
        if self.root == state:
            raise ValueError("separate protected native receipt directory required")

    def _record(self, kind, value):
        with self.registry.transaction() as connection:
            connection.execute(
                "INSERT INTO events(kind,identity,body) VALUES(?,?,?)",
                (kind, self.registry.deployment_id, canonical(value)),
            )

    def _artifact(self, name):
        if (
            not isinstance(name, str)
            or not name
            or Path(name).is_absolute()
            or any(part in ("..", ".") for part in Path(name).parts)
            or str(Path(name)) != name
        ):
            raise Held("relative native artifact path required")
        path = self.root / name
        if any(p.is_symlink() for p in (path, *path.parents)):
            raise Held("native artifact symlink refused")
        fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW)
        with os.fdopen(fd, "rb") as source:
            import stat

            st = os.fstat(source.fileno())
            if (
                not stat.S_ISREG(st.st_mode)
                or st.st_uid != os.getuid()
                or st.st_mode & 0o077
                or st.st_size > 2 * 1024 * 1024
            ):
                raise Held("private bounded native artifact required")
            data = source.read(2 * 1024 * 1024 + 1)
            if len(data) > 2 * 1024 * 1024:
                raise Held("native artifact ceiling")
        return hashlib.sha256(data).hexdigest()

    def refresh(self):
        start = self.clock()
        mono = self.monotonic()
        identity = package_identity(self.config)
        # Invalidate first: a failed new probe set cannot leave an older green
        # receipt active. This path is fixed in the private executor state.
        if self.destination.exists() or self.destination.is_symlink():
            if self.destination.is_symlink():
                raise Held("readiness output symlink refused")
            private_json(self.destination)
            self.destination.unlink()
        self._record(
            "readiness_refresh_intent", {"package_hash": identity, "checked_at": start}
        )
        try:
            self.engine.identity()
            if self.registry.unresolved():
                raise Held("execution ownership unresolved")
            collection = native_collection(self.registry)
            if (
                collection["state"] != "confirmed"
                or collection["package_hash"] != identity
                or collection["boot_id"] != self.registry.boot_id
            ):
                raise Held("complete current trusted native collection required")
            checks = {}
            starts = []
            ends = []
            inputs = {}
            raw_inputs = {}
            fields = {
                "version",
                "check",
                "package_hash",
                "boot_id",
                "checked_at",
                "expires_at",
                "observations",
                "artifacts",
                "collection_id",
            }
            for check in sorted(CHECKS):
                value = private_json(self.root / (check + ".json"))
                if (
                    not isinstance(value, dict)
                    or set(value) != fields
                    or type(value["version"]) != int
                    or value["version"] != 1
                    or value["check"] != check
                    or value["package_hash"] != identity
                    or value["boot_id"] != self.registry.boot_id
                    or value["collection_id"] != collection["id"]
                    or collection["receipt_hashes"].get(check) != digest(value)
                ):
                    raise Held("native probe receipt identity mismatch")
                a = value["checked_at"]
                b = value["expires_at"]
                if (
                    any(
                        type(n) not in (int, float) or not math.isfinite(n)
                        for n in (start, a, b)
                    )
                    or not collection["started_at"] <= a <= start < b <= a + 300
                ):
                    raise Held("native probe freshness or clock uncertainty")
                observations(check, value["observations"], self.config)
                artifacts = value["artifacts"]
                if not isinstance(artifacts, dict) or not 1 <= len(artifacts) <= 32:
                    raise Held("native raw evidence is required")
                for name, expected in artifacts.items():
                    if (
                        not isinstance(expected, str)
                        or len(expected) != 64
                        or self._artifact(name) != expected
                    ):
                        raise Held("native raw evidence digest mismatch")
                    if name in raw_inputs and raw_inputs[name] != expected:
                        raise Held("conflicting native artifact digest")
                    raw_inputs[name] = expected
                    if len(raw_inputs) > 64:
                        raise Held("native artifact count ceiling")
                starts.append(a)
                ends.append(b)
                inputs[check] = digest(value)
                checks[check] = {"passed": True, "receipt_hash": inputs[check]}
            now = self.clock()
            elapsed = self.monotonic() - mono
            if elapsed < 0 or abs((now - start) - elapsed) > 1:
                raise Held("readiness refresh clock uncertainty")
            self.engine.identity()
            if package_identity(self.config) != identity or self.registry.unresolved():
                raise Held("readiness inputs changed during refresh")
            # Keep the oldest observation and earliest expiry; never relabel old
            # native checks as fresh just because this producer ran again.
            result = {
                "version": 1,
                "collection_id": collection["id"],
                "package_hash": identity,
                "boot_id": self.registry.boot_id,
                "checked_at": min(starts),
                "expires_at": min(ends),
                "checks": checks,
            }
            Preflight(
                self.config, self.engine, lambda: result, clock=self.clock
            ).check()
            for check in CHECKS:
                if digest(private_json(self.root / (check + ".json"))) != inputs[check]:
                    raise Held("native receipt changed during refresh")
            for raw, expected in raw_inputs.items():
                if self._artifact(raw) != expected:
                    raise Held("native artifact changed during refresh")
            if self.monotonic() - mono > 15:
                raise Held("readiness refresh budget exhausted")
            if native_collection(self.registry) != collection:
                raise Held("native collection changed during refresh")
            fd, name = tempfile.mkstemp(
                prefix=".readiness-", dir=self.destination.parent
            )
            try:
                with os.fdopen(fd, "wb") as output:
                    output.write(canonical(result).encode())
                    output.flush()
                    os.fsync(output.fileno())
                os.replace(name, self.destination)
                parent = os.open(self.destination.parent, os.O_DIRECTORY)
                try:
                    os.fsync(parent)
                finally:
                    os.close(parent)
            finally:
                if Path(name).exists():
                    Path(name).unlink()
            self._record(
                "readiness_refresh_confirmed",
                {
                    "package_hash": identity,
                    "evidence_hash": digest(result),
                    "expires_at": result["expires_at"],
                },
            )
            return result
        except Exception:
            if self.destination.exists() or self.destination.is_symlink():
                self.destination.unlink()
            self._record(
                "readiness_refresh_failed",
                {"package_hash": identity, "checked_at": start},
            )
            raise
