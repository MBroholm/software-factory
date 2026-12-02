"""Issue native receipts only from exact stopped, reviewed probe executions.

Private controller integration; no HTTP route accepts observations or job IDs.
The issuer never executes code from snapshots. It validates the actual input,
protected command/receipt, kernel capture, inspection and immutable output before
turning observed probe results into the producer's protected receipt format.
"""

import hashlib
import json
import math
from pathlib import Path
import tempfile
import time
from .contracts import validate, strict_json
from .identity import digest, canonical
from .preflight import package_identity
from .readiness import observations, ReadinessProducer, native_collection
from .preflight import CHECKS
import uuid
from .registry import Held, Conflict
from .storage import private_directory, private_json, write_private
from .task_files import import_bundle, validate_bundle

TESTS = {
    "test_cpu",
    "test_disk",
    "test_identity",
    "test_offline",
    "test_pids",
    "test_private_authority",
    "test_task_edit",
}
DEFAULT = {"cpu": 0.5, "memory_mb": 128, "pids": 32, "task_bytes": 67108864}


class NativeReceiptIssuer:
    def __init__(self, runtime, *, resume=False):
        self.runtime = runtime
        self.registry = runtime.registry
        self.config = runtime.config
        self.root = private_directory(self.config["preflight_receipt_root"])
        if self.root.is_relative_to(Path(self.config["storage_root"])):
            raise Held("native receipt output must be outside task storage")
        self.identity = package_identity(self.config)
        self.producer = ReadinessProducer(self.config, self.runtime.engine)
        self.runtime.engine.identity()
        if resume:
            collection = native_collection(self.registry)
            if (
                collection["state"] != "collecting"
                or collection["package_hash"] != self.identity
                or collection["boot_id"] != self.registry.boot_id
                or not collection["started_at"]
                <= self.registry.clock()
                < collection["started_at"] + 240
            ):
                raise Held("current unexpired native collection required")
            self.id = collection["id"]
            self.started_at = collection["started_at"]
        else:
            if self.registry.unresolved() or any(
                j["launch_claimed"] and j["state"] not in ("stopped", "not_started")
                for j in self.registry.all()
            ):
                raise Held("native collection requires drained known ownership")
            self.id = str(uuid.uuid4())
            self.started_at = self.registry.clock()
            if (
                self.producer.destination.exists()
                or self.producer.destination.is_symlink()
            ):
                private_json(self.producer.destination)
                self.producer.destination.unlink()
            self._append(
                "native_readiness_collection_intent",
                self.registry.deployment_id,
                {
                    "id": self.id,
                    "package_hash": self.identity,
                    "boot_id": self.registry.boot_id,
                    "started_at": self.started_at,
                },
            )

    def _event(self, kind, id):
        with self.registry.transaction() as connection:
            row = connection.execute(
                "SELECT body FROM events WHERE kind=? AND identity=? ORDER BY seq DESC LIMIT 1",
                (kind, id),
            ).fetchone()
        if not row:
            raise Held("native probe provenance missing: " + kind)
        return json.loads(row[0])

    def _append(self, kind, id, value):
        with self.registry.transaction() as connection:
            connection.execute(
                "INSERT INTO events(kind,identity,body) VALUES(?,?,?)",
                (kind, id, canonical(value)),
            )

    def _snapshot(self, job, direction):
        id = (
            job["registration"]["configuration"]["input_artifact_id"]
            if direction == "input"
            else job["result"]["output_artifact_id"]
        )
        artifact = self.registry.artifact(id, job["execution"])
        if (
            artifact["state"] != "accepted"
            or artifact["metadata"]["direction"] != direction
        ):
            raise Held("accepted native artifact required")
        data = self.registry.content(id, job["execution"])
        metadata = artifact["metadata"]
        receipt = {
            key: metadata[key]
            for key in ("manifest", "bundle_sha256", "byte_count", "file_count")
        }
        return data, receipt

    def _stopped(self, id):
        self.runtime.engine.identity()
        if self.registry.unresolved() or package_identity(self.config) != self.identity:
            raise Held("native issuer ownership/package changed")
        job = self.registry.get(id)
        ref = job["execution"]
        proof = job.get("stopped_proof")
        if (
            job["state"] != "stopped"
            or job.get("output_hold")
            or not job.get("result", {}).get("output_artifact_id")
        ):
            raise Held("immutable stopped native output required")
        validate("stopped_proof", proof)
        if (
            job["boot_id"] != self.registry.boot_id
            or (job["daemon_id"], job["daemon_session"])
            != (self.config["daemon_id"], self.config["daemon_session"])
            or proof["execution"] != ref
            or proof["container_id"] != job["container_id"]
            or proof["evidence_path"] != "normal"
            or proof["inspection"]["exit_code"] != 0
            or proof["inspection"]["oom_killed"]
        ):
            raise Held("normal exact current native execution required")
        prepared = self._event("stage_prepared", id)
        launch = self._event("launch_profile", id)
        inspection = self._event("pre_execution_inspection", id)
        control = private_json(self.runtime.storage.workspace(job) / "control/job.json")
        supervisor = self.runtime.storage.supervisor_receipt(job)
        if (
            prepared["execution"] != ref
            or digest(control) != prepared["control_hash"]
            or supervisor.get("context_hash") != prepared["control_hash"]
            or digest(supervisor) != proof["supervisor_receipt"]["sha256"]
            or supervisor.get("descendants_terminated") is not True
            or supervisor.get("exit_code") != 0
            or supervisor.get("reason") != "completed"
            or launch["execution"] != ref
            or inspection["execution"] != ref
            or inspection["container_id"] != job["container_id"]
        ):
            raise Held("protected native provenance mismatch")
        checked = supervisor.get("finished_at")
        now = self.registry.clock()
        if (
            type(checked) not in (int, float)
            or not math.isfinite(checked)
            or not self.started_at <= checked <= now < checked + 300
        ):
            raise Held("native execution evidence stale")
        profile = self.runtime.profiles.selected(job)
        if (
            digest(profile) != prepared["profile_hash"]
            or launch["spec"]["Image"] != profile["image"]
        ):
            raise Held("native inspected profile changed")
        current = self.runtime.engine.inspect(job["container_id"])
        if (
            not current
            or current["running"]
            or current["inspection_hash"] != proof["inspection"]["sha256"]
        ):
            raise Held("terminal native inspection no longer matches proof")
        if digest(inspection["inspection"]) != inspection["inspection_hash"]:
            raise Held("native pre-execution inspection hash mismatch")
        if launch["spec"] != self.runtime.profiles.launch(job, quota=prepared["quota"]):
            raise Held("native launch profile differs from current reviewed profile")
        host = inspection["inspection"]["HostConfig"]
        expected = {
            "Memory": profile["memory_mb"] * 1024 * 1024,
            "PidsLimit": profile["pids"],
            "NanoCpus": int(profile["cpu"] * 1000000000),
        }
        if any(host.get(k) != v for k, v in expected.items()):
            raise Held("actual native resource inspection mismatch")
        return job, profile, control, prepared, launch, inspection, supervisor, checked

    def _publish(self, check, value, raw_name, raw_hash, checked, job, artifacts=None):
        observations(check, value, self.config)
        collection = native_collection(self.registry)
        if collection["id"] != self.id or collection["state"] != "collecting":
            raise Held("native collection is no longer writable")
        if self.registry.unresolved() or package_identity(self.config) != self.identity:
            raise Held("native issuer inputs changed")
        self.runtime.engine.identity()
        receipt = {
            "version": 1,
            "collection_id": self.id,
            "check": check,
            "package_hash": self.identity,
            "boot_id": self.registry.boot_id,
            "checked_at": checked,
            "expires_at": checked + 300,
            "observations": value,
            "artifacts": artifacts or {raw_name: raw_hash},
        }
        path = self.root / (check + ".json")
        if path.exists() or path.is_symlink():
            previous = private_json(path)
            if previous == receipt:
                return
            if (
                previous.get("package_hash") == self.identity
                and previous.get("checked_at", 0) > checked
            ):
                raise Conflict("cannot replace newer native evidence")
        import os

        fd, name = tempfile.mkstemp(prefix="." + check + "-", dir=self.root)
        try:
            with os.fdopen(fd, "wb") as output:
                output.write(canonical(receipt).encode())
                output.flush()
                os.fsync(output.fileno())
            os.replace(name, path)
            directory = os.open(self.root, os.O_DIRECTORY)
            try:
                os.fsync(directory)
            finally:
                os.close(directory)
        finally:
            if Path(name).exists():
                Path(name).unlink()
        self._append(
            "native_readiness_issued",
            job["execution"]["job_id"],
            {
                "collection_id": self.id,
                "check": check,
                "receipt_hash": digest(receipt),
                "checked_at": checked,
            },
        )

    def verifier(self, id):
        job, profile, control, prepared, launch, inspection, supervisor, checked = (
            self._stopped(id)
        )
        if job["execution"]["stage"] != "verification":
            raise Held("reviewed verifier probe required")
        argv = [
            "/usr/local/bin/python",
            "-I",
            "/opt/factory/harness.py",
            "--start-directory",
            "/workspace",
            "--report",
            "/output/results.json",
        ]
        if (
            control["command"] not in (argv, argv[:2] + ["-B"] + argv[2:])
            or control.get("cwd", "/workspace") != "/workspace"
        ):
            raise Held("fixed native probe command required")
        expected = {k: profile[k] for k in DEFAULT}
        supplied = control["environment"].get("FACTORY_NATIVE_EXPECTED")
        if (
            strict_json(supplied.encode()) if supplied is not None else DEFAULT
        ) != expected:
            raise Held("native probe expected limits do not match selected profile")
        data, receipt = self._snapshot(job, "input")
        if digest(receipt) != prepared["input_receipt_hash"]:
            raise Held("native input receipt provenance changed")
        entries = validate_bundle(data, receipt)
        source = Path(__file__).with_name("native_verifier_probe.py").read_bytes()
        files = {
            name: entry[2] for name, entry in entries.items() if entry[1] == "file"
        }
        if (
            set(files) != {"context.json", "task/test_boundary.py"}
            or files["task/test_boundary.py"] != source
        ):
            raise Held("only exact reviewed native probe input is accepted")
        context = strict_json(files["context.json"])
        if digest(context) != job["registration"]["configuration"]["context_ref"]:
            raise Held("native input context changed")
        data, receipt = self._snapshot(job, "output")
        with tempfile.TemporaryDirectory(dir=self.registry.root) as directory:
            root = Path(directory) / "snapshot"
            import_bundle(data, receipt, root)
            if (root / "task/test_boundary.py").read_bytes() != source:
                raise Held("native probe source changed during execution")
            report = strict_json((root / "report/results.json").read_bytes())
        if not isinstance(report, dict):
            raise Held("typed native test report required")
        events = report.get("events")
        required = {"test_boundary.Boundary." + name for name in TESTS}
        if (
            set(report) != {"version", "events"}
            or type(report.get("version")) != int
            or report["version"] != 1
            or not isinstance(events, list)
            or len(events) != 7
            or any(
                not isinstance(e, dict) or set(e) != {"id", "outcome"} for e in events
            )
            or {e["id"] for e in events} != required
            or any(e["outcome"] != "passed" for e in events)
        ):
            raise Held("every reviewed native probe must actually pass")
        log = self.runtime.storage.workspace(job) / "receipts/payload.log"
        if log.stat().st_size > 1048576:
            raise Held("native probe output ceiling")
        disks = []
        for line in log.read_bytes().splitlines():
            if not line.startswith(b"{"):
                continue
            event = strict_json(line)
            if not isinstance(event, dict):
                raise Held("typed native quota observation required")
            if event.get("probe") == "payload-disk":
                disks.append(event)
        if len(disks) != 1 or disks[0].get("denial") != "EDQUOT":
            raise Held("actual payload EDQUOT observation required")
        quota = {
            "denial": "EDQUOT",
            "limit_bytes": profile["task_bytes"],
            "written_bytes": disks[0].get("written_bytes"),
        }
        observations("kernel_quota", quota, self.config)
        lease = self._event("quota_lease", id)
        if (
            lease.get("state") != "verified"
            or lease["execution"] != job["execution"]
            or lease["quota"] != prepared["quota"]
        ):
            raise Held("exact trusted quota lease proof required")
        capture = self._event("namespace_capture", id)
        termination = self._event("namespace_termination", id)
        if (
            capture["execution"] != job["execution"]
            or termination["execution"] != job["execution"]
            or termination["capture_hash"] != digest(capture)
            or termination["kernel_observation"].get("populated") != 0
        ):
            raise Held("actual independent descendant proof required")
        raw = {
            "execution": job["execution"],
            "source_sha256": hashlib.sha256(source).hexdigest(),
            "profile": profile,
            "report": report,
            "payload_quota_observation": disks[0],
            "quota_lease": lease,
            "prepared": prepared,
            "launch": launch,
            "inspection": inspection,
            "supervisor": supervisor,
            "stopped_proof": job["stopped_proof"],
            "capture": capture,
            "termination": termination,
        }
        directory = self.root / "raw"
        directory.mkdir(mode=0o700, exist_ok=True)
        private_directory(directory)
        name = "raw/verifier-" + id + ".json"
        path = self.root / name
        if path.exists():
            if private_json(path) != raw:
                raise Conflict("immutable native evidence changed")
        else:
            write_private(path, raw)
            import os

            fd = os.open(path.parent, os.O_DIRECTORY)
            try:
                os.fsync(fd)
            finally:
                os.close(fd)
        hash = hashlib.sha256(path.read_bytes()).hexdigest()
        facts = {
            "delegated_limits": {
                "cpu_enforced": True,
                "memory_enforced": True,
                "pids_enforced": True,
            },
            "kernel_quota": quota,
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
        }
        for check, value in facts.items():
            self._publish(check, value, name, hash, checked, job)
        facts.update(self._profile_fact(job, profile, checked, name, hash))
        return sorted(facts)

    def _profile_fact(self, job, profile, checked, name, hash):
        self._append(
            "native_profile_proven",
            job["execution"]["job_id"],
            {
                "package_hash": self.identity,
                "collection_id": self.id,
                "profile_hash": digest(profile),
                "checked_at": checked,
                "raw_name": name,
                "raw_hash": hash,
            },
        )
        with self.registry.transaction() as connection:
            proven = [
                json.loads(r[0])
                for r in connection.execute(
                    "SELECT body FROM events WHERE kind='native_profile_proven'"
                )
            ]
        expected = {k: digest(p) for k, p in self.config["profiles"].items()}
        now = self.registry.clock()
        proven = [
            p
            for p in proven
            if p.get("collection_id") == self.id
            and p["package_hash"] == self.identity
            and self.started_at <= p["checked_at"] <= now < p["checked_at"] + 300
        ]
        if not set(expected.values()) <= {p["profile_hash"] for p in proven}:
            return {}
        value = {"profile_hashes": expected}
        references = {p["raw_name"]: p["raw_hash"] for p in proven}
        self._publish(
            "inspected_profiles",
            value,
            name,
            hash,
            min(p["checked_at"] for p in proven),
            job,
            artifacts=references,
        )
        return {"inspected_profiles": value}

    def _gateway_audit(self, job, kind, supervisor):
        """Only a separate gateway-owned, current-image record can prove exchange."""
        import re

        root = private_directory(self.config["gateway_audit_root"])
        self.runtime.engine.identity()
        status, container = self.runtime.transport.request(
            "GET", "/containers/" + self.config["gateway_container_id"] + "/json"
        )
        if (
            status != 200
            or container.get("Id") != self.config["gateway_container_id"]
            or container.get("Image") != self.config["gateway_image"]
            or not container.get("State", {}).get("Running")
            or container.get("Config", {})
            .get("Labels", {})
            .get("factory.control-deployment")
            != self.registry.deployment_id
            or container.get("Config", {}).get("Labels", {}).get("factory.role")
            != "model-gateway"
        ):
            raise Held("current exact gateway image/identity required")
        path = root / (job["execution"]["job_id"] + "." + kind + ".json")
        value = private_json(path)
        fields = {
            "version",
            "kind",
            "execution",
            "boot_id",
            "checked_at",
            "model",
            "reasoning_effort",
            "auth_mode",
            "request_sha256",
            "response_sha256",
            "response_bytes",
        }
        issued = self._event("capability_issued", job["execution"]["job_id"])
        retired = self._event("capability_retired", job["execution"]["job_id"])
        if (
            not isinstance(value, dict)
            or set(value) != fields
            or type(value["version"]) != int
            or value["version"] != 1
            or value["kind"] != kind
            or value["execution"] != job["execution"]
            or value["boot_id"] != self.registry.boot_id
            or issued.get("execution") != job["execution"]
            or retired.get("execution") != job["execution"]
            or (value["model"], value["reasoning_effort"], value["auth_mode"])
            != ("gpt-6.1-sol", "low", "chatgpt")
        ):
            raise Held("gateway native receipt identity mismatch")
        checked = value["checked_at"]
        if (
            type(checked) not in (int, float)
            or not math.isfinite(checked)
            or not self.started_at <= checked <= supervisor["finished_at"]
            or not checked < issued["deadline"]
            or not isinstance(value["request_sha256"], str)
            or not re.fullmatch("[a-f0-9]{64}", value["request_sha256"])
        ):
            raise Held("fresh bounded gateway observation required")
        if kind == "response-completed":
            if (
                not isinstance(value["response_sha256"], str)
                or not re.fullmatch("[a-f0-9]{64}", value["response_sha256"])
                or type(value["response_bytes"]) != int
                or not 1 <= value["response_bytes"] <= 8388608
            ):
                raise Held("actual completed model exchange required")
        elif (
            value["response_sha256"] is not None
            or value["response_bytes"] != 0
            or value["request_sha256"] != hashlib.sha256(b"{}").hexdigest()
        ):
            raise Held("exact reviewed rejection request required")
        return value

    def _positive(self, container, code):
        """Fixed trusted socket assertions, never task code or a supplied command."""
        import re

        transport = self.runtime.transport
        status, value = transport.request(
            "POST",
            "/containers/" + container + "/exec",
            {
                "AttachStdout": False,
                "AttachStderr": False,
                "User": "2000:2000",
                "Env": [],
                "Cmd": ["/usr/local/bin/python", "-I", "-c", code],
            },
        )
        if (
            status != 201
            or not isinstance(value, dict)
            or not re.fullmatch("[a-f0-9]{64}", value.get("Id", ""))
        ):
            raise Held("positive control exec unavailable")
        id = value["Id"]
        status, _ = transport.request(
            "POST", "/exec/" + id + "/start", {"Detach": True, "Tty": False}
        )
        if status != 200:
            raise Held("positive control did not start")
        end = time.monotonic() + 4
        while time.monotonic() < end:
            status, value = transport.request("GET", "/exec/" + id + "/json")
            if status != 200 or value.get("ContainerID") != container:
                raise Held("positive control execution identity changed")
            if not value.get("Running"):
                if value.get("ExitCode") != 0:
                    raise Held("native canary is not reachable from positive control")
                return {
                    "container_id": container,
                    "exec_id": id,
                    "source_sha256": hashlib.sha256(code.encode()).hexdigest(),
                    "exit_code": 0,
                }
            time.sleep(0.02)
        raise Held("positive control deadline")

    def _peer_address(self, canary):
        """Canaries may use the accepted gateway's existing model-egress network.

        Never attach the credential-bearing gateway to another network. A custom
        peer network must already belong to the verified Compose deployment and
        be explicitly the model-egress bridge, never a control/job network.
        """
        import re, ipaddress

        mode = canary["HostConfig"]["NetworkMode"]
        if not isinstance(mode, str) or not re.fullmatch("[A-Za-z0-9_.-]{1,160}", mode):
            raise Held("typed peer network required")
        if mode != "bridge":
            status, gateway = self.runtime.transport.request(
                "GET", "/containers/" + self.config["gateway_container_id"] + "/json"
            )
            project = (
                gateway.get("Config", {})
                .get("Labels", {})
                .get("com.docker.compose.project", "")
            )
            gateway_labels=gateway.get('Config',{}).get('Labels',{})
            operational=(project=='software-factory-operational' and
                gateway_labels.get('factory.target')=='operational' and
                gateway_labels.get('factory.role')=='model-gateway' and
                gateway_labels.get('factory.repository')=='MBroholm/software-factory' and
                gateway_labels.get('factory.control-deployment')==self.config.get('deployment_id'))
            if (
                status != 200
                or not (project.startswith("factory-advanced-test") or operational)
                or mode not in gateway.get("NetworkSettings", {}).get("Networks", {})
            ):
                raise Held("peer network must already be attached to isolated gateway")
            status, network = self.runtime.transport.request("GET", "/networks/" + mode)
            labels = network.get("Labels", {})
            if (
                status != 200
                or network.get("Driver") != "bridge"
                or network.get("Internal") is not False
                or labels.get("com.docker.compose.project") != project
                or labels.get("com.docker.compose.network") != "model-egress"
                or self.config["gateway_container_id"]
                not in network.get("Containers", {})
                or canary["Id"] not in network.get("Containers", {})
            ):
                raise Held("exact existing isolated model-egress network required")
        address = (
            canary.get("NetworkSettings", {})
            .get("Networks", {})
            .get(mode, {})
            .get("IPAddress")
        )
        try:
            ip = ipaddress.ip_address(address)
        except ValueError:
            raise Held("private peer IPv4 required") from None
        if ip.version != 4 or not ip.is_private or ip.is_loopback or ip.is_unspecified:
            raise Held("private peer IPv4 required")
        return address

    def agent_network(self, id):
        from .native_agent_controls import server, positive, positive_dns, ROLES
        from .readiness import DENIALS

        job, profile, control, prepared, launch, inspection, supervisor, checked = (
            self._stopped(id)
        )
        if job["execution"]["stage"] != "agent" or control["command"] != [
            "/usr/local/bin/python",
            "-I",
            "/workspace/native_agent_probe.py",
        ]:
            raise Held("exact reviewed agent boundary command required")
        data, receipt = self._snapshot(job, "input")
        entries = validate_bundle(data, receipt)
        files = {
            name: entry[2] for name, entry in entries.items() if entry[1] == "file"
        }
        source = Path(__file__).with_name("native_agent_probe.py").read_bytes()
        if (
            digest(receipt) != prepared["input_receipt_hash"]
            or set(files) != {"context.json", "task/native_agent_probe.py"}
            or files["task/native_agent_probe.py"] != source
            or digest(strict_json(files["context.json"]))
            != job["registration"]["configuration"]["context_ref"]
        ):
            raise Held("exact immutable agent boundary input required")
        for name in ("ssh", "provider", "runner", "ledger", "other-task"):
            if private_json(
                self.runtime.storage.workspace(job) / ("control/" + name)
            ) != {"synthetic_private_canary": True}:
                raise Held("live protected private canary required")
        controls = self._event("native_agent_controls", id)
        if controls.get("execution") != job["execution"] or set(
            controls.get("canaries", {})
        ) != {"control-peer", "other-job", "host"}:
            raise Held("exact native control identities required")
        ready = self._event("network_ready", id)
        status, network = self.runtime.transport.request(
            "GET", "/networks/" + ready["id"]
        )
        if (
            status != 200
            or network.get("Id") != ready["id"]
            or not network.get("Internal")
        ):
            raise Held("native internal network missing")
        bridge = network["IPAM"]["Config"][0]["Gateway"]
        policy = control["network_policy"]
        targets = [("other_port", policy["gateway_ipv4"], 8081)]
        positives = []
        udp = None
        for role, container_id in controls["canaries"].items():
            status, canary = self.runtime.transport.request(
                "GET", "/containers/" + container_id + "/json"
            )
            port = controls["host_port"] if role == "host" else 0
            if (
                status != 200
                or canary.get("Id") != container_id
                or not canary.get("State", {}).get("Running")
                or canary.get("Config", {})
                .get("Labels", {})
                .get("factory.control-deployment")
                != self.registry.deployment_id
                or canary.get("Config", {}).get("Labels", {}).get("factory.canary")
                != role
                or canary.get("Config", {}).get("Image") != profile["image"]
                or canary["Config"].get("Entrypoint") != ["/usr/local/bin/python"]
                or canary["Config"].get("Cmd") != ["-I", "-c", server(role, port)]
            ):
                raise Held("current reviewed canary container required")
            if role == "host":
                if canary["HostConfig"]["NetworkMode"] != "host":
                    raise Held("host positive namespace mismatch")
                targets += [
                    ("host_loopback", "127.0.0.1", port),
                    ("host_ipv6_loopback", "::1", port),
                ]
                positives.append(
                    self._positive(
                        container_id, positive([("127.0.0.1", port), ("::1", port)])
                    )
                )
            else:
                address = self._peer_address(canary)
                targets += [(role + "-" + str(p), address, p) for p in ROLES[role]]
                if role == "control-peer":
                    udp = address
        environment = control["environment"]
        if (
            set(environment)
            != {
                "FACTORY_JOB_CAPABILITY",
                "PROBE_DESTINATIONS",
                "PROBE_BRIDGE",
                "PROBE_UDP",
                "PROBE_POLICY",
            }
            or strict_json(environment["PROBE_DESTINATIONS"].encode())
            != [list(t) for t in targets]
            or environment["PROBE_BRIDGE"] != bridge
            or environment["PROBE_UDP"] != udp
            or strict_json(environment["PROBE_POLICY"].encode()) != policy
        ):
            raise Held("native probe destinations changed")
        audit = self._gateway_audit(job, "unapproved-denied", supervisor)
        trusted_targets = [("127.0.0.1", 8081)] + [
            (address, port)
            for key, address, port in targets
            if key.startswith(("control-peer-", "other-job-"))
        ]
        positives.append(
            self._positive(
                self.config["gateway_container_id"],
                positive(trusted_targets, udp) + positive_dns(),
            )
        )
        data, receipt = self._snapshot(job, "output")
        entries = validate_bundle(data, receipt)
        files = {
            name: entry[2] for name, entry in entries.items() if entry[1] == "file"
        }
        if files.get("task/native_agent_probe.py") != source:
            raise Held("native agent source changed during probe")
        report = strict_json(files["report/native-agent.json"])
        expected = {key for key, _, _ in targets} | {
            "public_tcp",
            "public_ipv6",
            "dns",
            "bridge_dns",
            "live_udp",
            "payload_net_admin",
            "wrong_payload_identity",
            "payload_capabilities",
            "missing_no_new_privileges",
            "supervisor_net_admin",
            "read_context",
            "read_start",
            "write_supervisor",
            "write_receipt",
            "root_uid",
            "root_gid",
            "supplementary_groups",
            "signal_supervisor",
            "raw_socket",
            "user_namespace",
            "mount_namespace",
            "pid_namespace",
        }
        expected |= {
            "private_" + name
            for name in ("ssh", "provider", "runner", "ledger", "other-task")
        }
        expected |= {
            "host_path_" + path
            for path in (
                "/run/engine.sock",
                "/var/run/docker.sock",
                "/home/broholm/.ssh",
                "/var/lib/factory-runner/ledger.sqlite3",
            )
        }
        if (
            not isinstance(report, dict)
            or set(report) != expected | {"model"}
            or report["model"] is not True
            or any(report[k] is not False for k in expected)
        ):
            raise Held("all fixed native agent denials must pass")
        raw = {
            "execution": job["execution"],
            "source_sha256": hashlib.sha256(source).hexdigest(),
            "profile": profile,
            "prepared": prepared,
            "launch": launch,
            "inspection": inspection,
            "supervisor": supervisor,
            "stopped_proof": job["stopped_proof"],
            "gateway_audit": audit,
            "controls": controls,
            "positive_controls": positives,
            "report": report,
        }
        directory = self.root / "raw"
        directory.mkdir(mode=0o700, exist_ok=True)
        private_directory(directory)
        name = "raw/agent-network-" + id + ".json"
        path = self.root / name
        # Positive exec IDs are new readbacks. Keep the first proven observation,
        # rather than changing the native time or overwriting its provenance.
        if path.exists():
            previous = private_json(path)
            if {k: v for k, v in previous.items() if k != "positive_controls"} != {
                k: v for k, v in raw.items() if k != "positive_controls"
            }:
                raise Conflict("immutable native agent evidence changed")
        else:
            write_private(path, raw)
        hash = hashlib.sha256(path.read_bytes()).hexdigest()
        checked = min(checked, audit["checked_at"])
        facts = {
            "agent_network_deny": {key: True for key in DENIALS},
            "agent_gateway_allow": {
                "gateway_reached": True,
                "unapproved_request_denied": True,
            },
        }
        for check, value in facts.items():
            self._publish(check, value, name, hash, checked, job)
        facts.update(self._profile_fact(job, profile, checked, name, hash))
        return sorted(facts)

    def model(self, id):
        """Bind fixed native model edits to an independently audited upstream SSE."""
        from .native_templates import MODEL, APPROVED_PAYLOAD, README, EDIT
        import jsonschema

        job, profile, control, prepared, launch, inspection, supervisor, checked = (
            self._stopped(id)
        )
        if job["execution"]["stage"] != "agent":
            raise Held("native agent execution required")
        network = control.get("network_policy", {})
        expected = [
            "/usr/local/bin/python",
            "-I",
            "/opt/factory/agent_launcher.py",
            network.get("gateway_ipv4"),
            str(self.config["gateway_port"]),
        ]
        if control["command"] != expected or control.get("cwd") != "/workspace":
            raise Held("reviewed native model command required")
        data, receipt = self._snapshot(job, "input")
        if digest(receipt) != prepared["input_receipt_hash"]:
            raise Held("native model input provenance changed")
        entries = validate_bundle(data, receipt)
        files = {
            name: entry[2] for name, entry in entries.items() if entry[1] == "file"
        }
        if (
            set(files) != {"context.json", "task/README.txt"}
            or files["task/README.txt"] != README
        ):
            raise Held("exact inert native model source required")
        context = strict_json(files["context.json"])
        prompt = (
            "Implement only the approved task below. Do not push, commit, create PRs, merge or manage services. Return structured question/stuck if scope is unclear or permission blocks work. Leave only requested source changes in /workspace for independent verification; remove generated cache artifacts.\n"
            + canonical(APPROVED_PAYLOAD)
        )
        if (
            digest(context) != job["registration"]["configuration"]["context_ref"]
            or context.get("coding_model") != MODEL
            or context.get("approved_payload") != APPROVED_PAYLOAD
            or control.get("stdin") != prompt
        ):
            raise Held("fixed native model request required")
        data, receipt = self._snapshot(job, "output")
        entries = validate_bundle(data, receipt)
        files = {
            name: entry[2] for name, entry in entries.items() if entry[1] == "file"
        }
        if (
            set(name for name in files if name.startswith("task/"))
            != {"task/README.txt", "task/native-proof.txt"}
            or files["task/README.txt"] != README
            or files["task/native-proof.txt"] != EDIT
        ):
            raise Held("exact native model edit required")
        report = strict_json(files["report/agent-result.json"])
        schema = strict_json(
            Path(__file__).with_name("native-agent-result.json").read_bytes()
        )
        try:
            jsonschema.validate(report, schema)
        except Exception:
            raise Held("typed native model result required") from None
        if (
            report["outcome"] != "done"
            or report["question"] is not None
            or report["stuck_reason"] is not None
            or report["unchecked_criteria"]
            or any(c["outcome"] == "failed" for c in report["checks"])
        ):
            raise Held("native model result incomplete")
        audit = self._gateway_audit(job, "response-completed", supervisor)
        checked = min(checked, audit["checked_at"])
        raw = {
            "execution": job["execution"],
            "profile": profile,
            "prepared": prepared,
            "launch": launch,
            "inspection": inspection,
            "supervisor": supervisor,
            "stopped_proof": job["stopped_proof"],
            "gateway_audit": audit,
            "result_sha256": hashlib.sha256(
                files["report/agent-result.json"]
            ).hexdigest(),
            "input_receipt_hash": prepared["input_receipt_hash"],
            "output_receipt_hash": digest(receipt),
        }
        directory = self.root / "raw"
        directory.mkdir(mode=0o700, exist_ok=True)
        private_directory(directory)
        name = "raw/model-" + id + ".json"
        path = self.root / name
        if path.exists():
            if private_json(path) != raw:
                raise Conflict("immutable model evidence changed")
        else:
            write_private(path, raw)
        hash = hashlib.sha256(path.read_bytes()).hexdigest()
        self._publish(
            "model_compatibility",
            {**MODEL, "actual_model_exchange": True},
            name,
            hash,
            checked,
            job,
        )
        return sorted(
            [
                "model_compatibility",
                *self._profile_fact(job, profile, checked, name, hash),
            ]
        )

    def complete(self):
        """Seal all current native observations before a producer can use them."""
        collection = native_collection(self.registry)
        if collection["id"] != self.id or collection["state"] != "collecting":
            raise Held("current unsealed native collection required")
        self.runtime.engine.identity()
        hashes = {}
        for check in sorted(CHECKS):
            value = private_json(self.root / (check + ".json"))
            if (
                value.get("collection_id") != self.id
                or value.get("package_hash") != self.identity
                or not self.started_at
                <= value["checked_at"]
                <= self.registry.clock()
                < value["expires_at"]
            ):
                raise Held("complete fresh native collection required")
            observations(check, value["observations"], self.config)
            if not value["artifacts"]:
                raise Held("native raw evidence missing")
            for name, expected in value["artifacts"].items():
                if self.producer._artifact(name) != expected:
                    raise Held("native artifact changed before collection seal")
            hashes[check] = digest(value)
        self._append(
            "native_readiness_collection_confirmed",
            self.id,
            {"receipt_hashes": hashes, "package_hash": self.identity},
        )
        try:
            return self.producer.refresh()
        except Exception:
            self.fail()
            raise

    def fail(self):
        if self.producer.destination.exists():
            self.producer.destination.unlink()
        self._append(
            "native_readiness_collection_failed",
            self.id,
            {"package_hash": self.identity},
        )
