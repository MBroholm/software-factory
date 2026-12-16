"""Fail-closed admission from current identity and bounded trusted probe evidence.

Receipts are produced by trusted deployment probes, never by task payloads. This
validator does not provision quotas, pull images or launch ordinary tasks.
"""

import math
import time
from .identity import digest
from .registry import Held


CHECKS = frozenset(
    (
        "delegated_limits",
        "kernel_quota",
        "inspected_profiles",
        "agent_network_deny",
        "agent_gateway_allow",
        "verifier_network_deny",
        "payload_authority",
        "independent_termination",
        "model_compatibility",
    )
)


def executor_code_identity():
    """Image-owned implementation and contract bytes invalidate old receipts."""
    import hashlib
    from pathlib import Path

    root = Path(__file__).parent
    paths = sorted([*root.glob("*.py"), *root.glob("*.json")])
    if any(p.is_symlink() or not p.is_file() for p in paths):
        raise Held("fixed executor code artifacts required")
    artifacts = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}
    from .prompts import CODING_PROMPT
    if CODING_PROMPT.is_symlink() or not CODING_PROMPT.is_file():
        raise Held("fixed coding prompt artifact required")
    artifacts["prompts/coding-agent.md"] = hashlib.sha256(CODING_PROMPT.read_bytes()).hexdigest()
    return digest(artifacts)


def authority_identity(config):
    """Container path aliases must not make copied/rebound state look original."""
    from pathlib import Path

    result = {}
    for key in (
        "storage_root",
        "state_root",
        "capability_root",
        "preflight_receipt_root",
        "gateway_audit_root",
    ):
        if key not in config:
            continue
        path = Path(config[key])
        if (
            not path.is_absolute()
            or any(p.is_symlink() for p in (path, *path.parents))
            or not path.is_dir()
        ):
            raise Held("real execution authority directory required")
        st = path.stat()
        result[key] = {"device": st.st_dev, "inode": st.st_ino}
    return result


def package_identity(config):
    """Bind every execution-affecting private setting without publishing secrets."""
    configuration = {
        key: config[key]
        for key in (
            "deployment_id",
            "daemon_id",
            "daemon_session",
            "engine_socket",
            "storage_root",
            "gateway_container_id",
            "gateway_port",
            "profiles",
            "launch_policies",
        )
    }
    for key in (
        "state_root",
        "capability_root",
        "preflight_file",
        "preflight_receipt_root",
        "gateway_audit_root",
        "gateway_project",
    ):
        if key in config:
            configuration[key] = config[key]
    return digest(
        {
            "executor_code_hash": executor_code_identity(),
            "authority": authority_identity(config),
            "configuration": configuration,
        }
    )


class Preflight:
    def __init__(
        self,
        config,
        engine,
        read_evidence,
        *,
        clock=time.time,
        maximum_age=300,
        collection_reader=None,
    ):
        if type(maximum_age) is not int or not 1 <= maximum_age <= 300:
            raise ValueError("bounded readiness freshness required")
        self.config = config
        self.engine = engine
        self.read_evidence = read_evidence
        self.clock = clock
        self.maximum_age = maximum_age
        self.collection_reader = collection_reader

    def check(self,*,require_fresh=False):
        self.engine.identity()  # Recheck daemon/session even for fresh receipts.
        network = getattr(self.engine, "network", None)
        if network is not None and not network.verify_gateway(
            self.config["gateway_container_id"]
        ):
            raise Held("current exact gateway unavailable")
        evidence = self.read_evidence()
        fields = {
            "version",
            "package_hash",
            "boot_id",
            "checked_at",
            "expires_at",
            "checks",
            "collection_id",
        }
        if (
            not isinstance(evidence, dict)
            or set(evidence) != fields
            or type(evidence["version"]) is not int
            or evidence["version"] != 1
            or evidence["package_hash"] != package_identity(self.config)
            or evidence["boot_id"] != self.engine.registry.boot_id
        ):
            raise Held("isolation evidence identity mismatch")
        from .readiness import native_collection

        collection = (
            self.collection_reader()
            if self.collection_reader
            else native_collection(self.engine.registry)
        )
        if (
            collection["state"] != "confirmed"
            or collection["id"] != evidence["collection_id"]
            or collection["package_hash"] != evidence["package_hash"]
            or collection["boot_id"] != evidence["boot_id"]
        ):
            raise Held("native collection is unconfirmed or changed")
        now = self.clock()
        start = evidence["checked_at"]
        end = evidence["expires_at"]
        if (
            any(
                type(x) not in (int, float) or not math.isfinite(x)
                for x in (now, start, end)
            )
            or not start <= now or not start < end <= start + self.maximum_age
        ):
            raise Held("isolation evidence expired or clock uncertain")
        if now>=end:
            if require_fresh:raise Held('fresh native qualification evidence required')
            # Owner qualification preserves the original observations and their
            # timestamps. It binds them to this exact package/boot/session; it
            # never fabricates another five-minute observation window.
            from .readiness import qualification_matches
            if not qualification_matches(self.engine.registry,evidence,now):
                raise Held('isolation evidence expired; owner qualification required')
        checks = evidence["checks"]
        if (
            not isinstance(checks, dict)
            or set(checks) != CHECKS
            or any(
                not isinstance(value, dict)
                or set(value) != {"passed", "receipt_hash"}
                or collection["receipt_hashes"].get(key) != value.get("receipt_hash")
                or value["passed"] is not True
                or not isinstance(value["receipt_hash"], str)
                or len(value["receipt_hash"]) != 64
                or any(c not in "0123456789abcdef" for c in value["receipt_hash"])
                for key, value in checks.items()
            )
        ):
            raise Held("complete positive isolation probe evidence required")
        return True

    def ready(self):
        try:
            return self.check()
        except Exception:
            return False  # Recovery API stays available on loss.
