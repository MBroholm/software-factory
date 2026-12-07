"""Trusted executor construction; admission stays closed without preflight.

Private configuration selects profiles and launch policies. Task bundles cannot
select commands, environment, host paths, gateway identities or daemon sockets.
"""

import os
from pathlib import Path
from .identity import canonical
from .registry import Registry, Held
from .profiles import Profiles
from .engine import Engine, UnixHTTP
from .network import Networks
from .storage import Storage, QuotaPool, private_json, private_directory
from .capabilities import CapabilityStore, JobCapabilities
from .termination import CgroupProbe
from .jobs import Jobs


def load_config(path, *, resolve_gateway_identity=True):
    value = private_json(path)
    keys = {
        "version",
        "deployment_id",
        "daemon_id",
        "daemon_session",
        "session_file",
        "engine_socket",
        "state_root",
        "storage_root",
        "capability_root",
        "gateway_container_id",
        "gateway_port",
        "profiles",
        "launch_policies",
        "admission_enabled",
    }
    optional = {
        "preflight_file",
        "preflight_receipt_root",
        "gateway_audit_root",
        "gateway_image",
        "gateway_project",
    }
    if (
        not isinstance(value, dict)
        or not keys <= set(value) <= keys | optional
        or type(value["version"]) != int
        or value["version"] != 1
        or type(value["admission_enabled"]) != bool
    ):
        raise ValueError("exact private executor configuration required")
    for key in (
        "session_file",
        "engine_socket",
        "state_root",
        "storage_root",
        "capability_root",
    ):
        p = Path(value[key])
        if (
            not p.is_absolute()
            or any(x.is_symlink() for x in (p, *p.parents))
            or ".." in p.parts
        ):
            raise ValueError("fixed real executor paths required")
    if "preflight_receipt_root" in value and "preflight_file" not in value:
        raise ValueError(
            "native receipt producer requires an explicit evidence destination"
        )
    for key in ("preflight_file", "preflight_receipt_root"):
        if key not in value:
            continue
        p = Path(value[key])
        if (
            not p.is_absolute()
            or ".." in p.parts
            or any(x.is_symlink() for x in (p, *p.parents))
        ):
            raise ValueError("fixed real preflight evidence path required")
    if ("gateway_audit_root" in value) != ("gateway_image" in value):
        raise ValueError("gateway audit requires its immutable image identity")
    if 'gateway_project' in value:
        import re
        if not isinstance(value['gateway_project'],str) or not re.fullmatch(r'[a-z0-9][a-z0-9_-]{0,62}',value['gateway_project']):
            raise ValueError('Exact Compose gateway project required')
    if "gateway_image" in value:
        import re

        if not isinstance(value["gateway_image"], str) or not re.fullmatch(
            "sha256:[a-f0-9]{64}", value["gateway_image"]
        ):
            raise ValueError("gateway image content ID required")
        audit = private_directory(value["gateway_audit_root"])
        if any(
            audit == Path(value[k])
            or audit.is_relative_to(Path(value[k]))
            or Path(value[k]).is_relative_to(audit)
            for k in ("storage_root", "capability_root", "state_root")
        ):
            raise ValueError("separate gateway audit authority required")
    if (
        not isinstance(value["launch_policies"], dict)
        or not 0 < len(value["launch_policies"]) <= 100
    ):
        raise ValueError("reviewed launch policies required")
    for policy in value["launch_policies"].values():
        if not isinstance(policy, dict) or set(policy) != {
            "stage",
            "image_id",
            "context_match",
            "command",
            "cwd",
            "environment",
        }:
            raise ValueError("exact launch policy required")
        if (
            policy["stage"] not in ("agent", "verification")
            or not isinstance(policy["context_match"], dict)
            or not policy["context_match"].get("policy_hash")
        ):
            raise ValueError("protected source policy identity required")
        if policy["stage"] == "agent" and (policy["command"] or policy["environment"]):
            raise ValueError("agent launch command is fixed")
    from .gateway_identity import resolve_gateway
    return resolve_gateway(value, observe=resolve_gateway_identity)


class Runtime:
    def __init__(self, config, *, admission=None, kernel_reader=None):
        self.config = config
        self.registry = Registry(
            config["state_root"],
            config["deployment_id"],
            config["daemon_id"],
            config["daemon_session"],
        )
        self.transport = UnixHTTP(config["engine_socket"])
        self.profiles = Profiles(
            config["deployment_id"], config["storage_root"], config["profiles"]
        )
        self.capabilities = JobCapabilities(
            self.registry,
            CapabilityStore(config["capability_root"], config["deployment_id"]),
        )
        self.probe = CgroupProbe(self.registry, reader=kernel_reader)

        def session():
            from .daemon_identity import verify

            marker = private_json(config["session_file"])
            return verify(marker, config["daemon_id"], self.registry.boot_id)

        from .gateway_identity import gateway_labels_match

        def gateway(id):
            self.engine.identity()
            status, raw = self.transport.request("GET", "/containers/" + id + "/json")
            return (
                status == 200
                and raw.get("Id") == id
                and raw.get("State", {}).get("Running") is True
                and (
                    "gateway_image" not in config
                    or raw.get("Image") == config["gateway_image"]
                )
                and gateway_labels_match(config,raw.get('Config',{}).get('Labels',{}))
            )

        self.network = Networks(
            self.registry,
            self.transport.request,
            gateway_id=config["gateway_container_id"],
            gateway_port=config["gateway_port"],
            verify_gateway=gateway,
        )
        runtime = self

        class Quotas:
            def allocate(self, job, limit):
                return QuotaPool(runtime.registry, config["storage_root"]).allocate(
                    job, limit
                )

        def resolve(job, profile, context):
            policy = config["launch_policies"].get(
                job["registration"]["configuration"]["policy_id"]
            )
            if (
                not policy
                or policy["image_id"]
                != job["registration"]["configuration"]["image_id"]
                or policy["stage"] != job["execution"]["stage"]
                or any(context.get(k) != v for k, v in policy["context_match"].items())
            ):
                raise Held("reviewed launch context mismatch")
            if policy["stage"] == "agent":
                if context.get("coding_model") != {
                    "model": "gpt-6.1-sol",
                    "reasoning_effort": "low",
                    "auth_mode": "chatgpt",
                } or not isinstance(context.get("approved_payload"), dict):
                    raise Held("reviewed agent context required")
                network = self.network.policy(job)
                prompt = (
                    "Implement only the approved task below. Do not push, commit, create PRs, merge or manage services. Return structured question/stuck if scope is unclear or permission blocks work. Leave only requested source changes in /workspace for independent verification; remove generated cache artifacts.\n"
                    + canonical(context["approved_payload"])
                )
                if len(prompt.encode()) > 131072:
                    raise Held("bounded approved task input required")
                return {
                    "command": [
                        "/usr/local/bin/python",
                        "-I",
                        "/opt/factory/agent_launcher.py",
                        network["gateway_ipv4"],
                        str(network["gateway_port"]),
                    ],
                    "cwd": "/workspace",
                    "environment": {},
                    "stdin": prompt,
                }
            suite = context.get("suite")
            if (
                not isinstance(suite, dict)
                or policy["context_match"].get("suite") != suite
                or suite.get("argv") != policy["command"]
                or suite.get("image") != profile["image"]
                or suite.get("environment") != policy["environment"]
            ):
                raise Held("exact independently reviewed verifier suite required")
            expected_cwd = (
                "/workspace" if suite["cwd"] == "." else "/workspace/" + suite["cwd"]
            )
            if policy["cwd"] != expected_cwd:
                raise Held("reviewed verifier working directory mismatch")
            return {
                "command": policy["command"],
                "cwd": policy["cwd"],
                "environment": policy["environment"],
                "suite_metadata": {
                    "argv": policy["command"],
                    "cwd": suite["cwd"],
                    "image": profile["image"],
                },
            }

        self.storage = Storage(
            self.registry,
            config["storage_root"],
            Quotas(),
            resolve_context=resolve,
            network_policy=self.network.policy,
            capability_context=self.capabilities.prepare,
        )
        self.preflight = None

        def ready():
            # Missing/expired evidence leaves recovery available, never admission.
            check = (
                admission
                if admission is not None
                else (self.preflight.ready if self.preflight else None)
            )
            return bool(config["admission_enabled"] and check is not None and check())

        self.engine = Engine(
            self.registry,
            self.profiles,
            self.transport,
            session_probe=session,
            storage=self.storage,
            ready=ready,
            network=self.network,
            termination_probe=self.probe,
            capabilities=self.capabilities,
        )
        if config.get("preflight_file"):
            from .preflight import Preflight

            self.preflight = Preflight(
                config, self.engine, lambda: private_json(config["preflight_file"])
            )
        self.jobs = Jobs(self.registry, self.engine)
        self.ready = ready
        self._stop = None
        self._threads = []
        self._service_fd = None

    def require_admission(self):
        if not self.ready() or self.registry.unresolved():
            raise Held("Docker execution admission unavailable")

    def readiness(self):
        from .preflight import package_identity
        self.require_admission()
        return {"deployment_id": self.registry.deployment_id, "ready": True,
                "package": {"hash": package_identity(self.config),
                            "profiles": self.config["profiles"],
                            "launch_policies": self.config["launch_policies"]}}

    def recovery(self):
        observed = self.jobs.reconcile_all()
        known = self.registry.all()
        verified = observed.get("ready") is True
        stopped = all(
            j["state"] == "not_started" and bool(j.get("not_started_proof"))
            or j["state"] == "stopped"
            and (j.get("stopped_proof") or {}).get("descendants_terminated") is True
            and not j.get("output_hold") for j in known)
        return {"deployment_id": self.registry.deployment_id,
                "daemon_id": self.registry.daemon_id,
                "daemon_session": self.registry.daemon_session,
                "inventory_verified": verified, "quiescent": bool(verified and stopped),
                "known_job_count": len(known)}

    def supervise(self):
        """One serving runner supervises all durable jobs, deadlines and cleanup."""
        import fcntl
        import stat
        import threading
        if self._service_fd is not None:raise Held("supervision already started")
        path = Path(self.config["state_root"]) / ".service.lock"
        fd = os.open(path, os.O_CREAT | os.O_RDWR | os.O_NOFOLLOW, 0o600)
        try:
            mode = os.fstat(fd)
            if not stat.S_ISREG(mode.st_mode) or mode.st_uid != os.getuid() or mode.st_mode & 0o077:
                raise Held("private supervision lock required")
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except Exception:
            os.close(fd)
            raise
        self._service_fd = fd
        self._stop = threading.Event()
        # Observe old work before any ordinary task can be admitted.
        try:
            self.jobs.reconcile_all()
            def poll():
                import logging
                while not self._stop.is_set():
                    try:
                        self.jobs.reconcile_all()
                        self.jobs.retention.sweep(limit=4, stop=self._stop)
                    except Exception as error:
                        self.registry.record_inventory([], uncertain=True)
                        logging.getLogger(__name__).warning("Docker supervision deferred (%s)", type(error).__name__)
                    self._stop.wait(2)
            thread = threading.Thread(target=poll, name="factory-docker", daemon=True)
            self._threads.append(thread)
            thread.start()
        except Exception:
            os.close(self._service_fd);self._service_fd = None
            raise

    def shutdown(self, budget=14):
        """Stop only durable exact registrations; preserve uncertainty on timeout."""
        import threading
        import time

        self.config["admission_enabled"] = False

        def record(kind, body):
            with self.registry.transaction() as db:
                db.execute(
                    "INSERT INTO events(kind,identity,body) VALUES (?,?,?)",
                    (kind, self.registry.deployment_id, canonical(body)),
                )

        record(
            "shutdown_intent",
            {
                "at": self.registry.clock(),
                "daemon_session": self.registry.daemon_session,
            },
        )
        outcome = {"complete": False}

        def reap():
            try:
                for job in self.registry.all():
                    if job["state"] != "stopped":
                        self.jobs.stop(
                            job["execution"]["job_id"], job["execution"], "owner"
                        )
                self.jobs.reconcile_all()
                outcome["complete"] = not self.registry.unresolved()
                record("shutdown_observation", outcome)
            except Exception:
                self.registry.record_inventory([], uncertain=True)

        thread = threading.Thread(target=reap, name="factory-shutdown", daemon=True)
        started = time.monotonic()
        thread.start()
        thread.join(timeout=max(0, min(14, budget)))
        return {
            "complete": not thread.is_alive() and outcome["complete"],
            "elapsed": time.monotonic() - started,
        }

    def close(self):
        if self._stop is not None:self._stop.set()
        for thread in self._threads:thread.join(timeout=2)
        # Keep locks and kernel descriptors until process exit if supervision is live.
        if any(thread.is_alive() for thread in self._threads):return False
        self.probe.close()
        if self._service_fd is not None:
            os.close(self._service_fd);self._service_fd = None
        return True
