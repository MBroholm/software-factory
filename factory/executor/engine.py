"""Bounded Unix Docker API adapter; no caller-selectable Engine arguments.

Runtime launch requires trusted readiness, quota/storage, network and independent
termination adapters. These are mandatory integration gates, never inferred
from a container name or parent exit. No image pull or automatic retry exists.
"""

import copy
import http.client
import json
import os
from pathlib import Path
import re
import socket
import stat
import time
from urllib.parse import quote, urlencode
from .contracts import validate, MAX_BODY
from .identity import canonical, digest
from .registry import Held, Conflict

API_VERSION = "1.57"


class EngineFailure(Exception):
    pass


def digest_reference(value):
    if not isinstance(value, str) or not re.fullmatch(
        "[A-Za-z0-9_./:-]+@sha256:[a-f0-9]{64}", value
    ):
        raise ValueError("immutable repository digest required")
    name, hash = value.split("@")
    parts = name.lower().split("/")
    # Docker canonicalizes Docker Hub aliases in RepoDigests. Normalize only
    # repository naming; the complete SHA-256 digest remains exact.
    if "." in parts[0] or ":" in parts[0] or parts[0] == "localhost":
        registry = parts.pop(0)
    else:
        registry = "docker.io"
    if registry == "index.docker.io":
        registry = "docker.io"
    if not parts:
        raise ValueError("repository path required")
    parts[-1] = parts[-1].split(":", 1)[0]
    if registry == "docker.io" and len(parts) == 1:
        parts.insert(0, "library")
    return registry + "/" + ("/".join(parts)) + "@" + hash


def decode(raw):
    def pairs(items):
        value = {}
        for key, item in items:
            if key in value:
                raise ValueError("duplicate Engine key")
            value[key] = item
        return value

    def invalid(value):
        raise ValueError("nonfinite Engine value")

    return json.loads(raw, object_pairs_hook=pairs, parse_constant=invalid)


class UnixHTTP:
    def __init__(self, path, *, api_version=API_VERSION, max_response=2 * 1024 * 1024):
        from contextvars import ContextVar
        self._budget = ContextVar("engine_request_deadline", default=None)
        self.path = Path(path)
        if (
            not self.path.is_absolute()
            or ".." in self.path.parts
            or self.path.is_symlink()
        ):
            raise ValueError("fixed real Unix socket required")
        st = self.path.stat()
        if not stat.S_ISSOCK(st.st_mode) or st.st_uid != os.getuid():
            raise ValueError("owned rootless daemon socket required")
        if (
            api_version != API_VERSION
            or type(max_response) != int
            or not 0 < max_response <= 2 * 1024 * 1024
        ):
            raise ValueError("reviewed Engine protocol/response bound required")
        self.api_version = api_version
        self.max_response = max_response

    from contextlib import contextmanager

    @contextmanager
    def bounded(self, deadline):
        previous = self._budget.get()
        token = self._budget.set(min(previous, deadline) if previous is not None and deadline is not None else deadline or previous)
        try:yield
        finally:self._budget.reset(token)

    def request(self, method, path, body=None, *, timeout=5):
        if (
            (method not in ("GET", "POST") and not (method == "DELETE" and isinstance(path,str)
                 and re.fullmatch(r"/(?:networks|containers)/[a-f0-9]{64}",path) and body is None))
            or not isinstance(path, str)
            or not path.startswith("/")
            or path.startswith("//")
            or "://" in path
            or any(c in path for c in "\r\n#")
        ):
            raise ValueError("internal Engine route required")
        if type(timeout) not in (int, float) or not 0 < timeout <= 5:
            raise ValueError("bounded Engine timeout required")
        if self._budget.get() is not None:
            timeout = min(timeout, self._budget.get() - time.monotonic())
            if timeout <= 0:raise TimeoutError("Docker operation budget exhausted")
        try:
            st = self.path.lstat()
        except OSError:
            raise EngineFailure("owned daemon socket unavailable") from None
        if not stat.S_ISSOCK(st.st_mode) or st.st_uid != os.getuid():
            raise EngineFailure("owned daemon socket identity changed")
        data = canonical(body).encode() if body is not None else None
        if data is not None and len(data) > MAX_BODY:
            raise ValueError("Engine control ceiling")
        end = time.monotonic() + timeout
        socket_path = str(self.path)

        class Connection(http.client.HTTPConnection):
            def connect(self):
                self.sock = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
                self.sock.settimeout(max(0.001, end - time.monotonic()))
                self.sock.connect(socket_path)

        connection = Connection("localhost", timeout=timeout)
        route = path if path == "/version" else "/v" + self.api_version + path
        try:
            connection.connect()
            channel = connection.sock

            def remaining():
                value = end - time.monotonic()
                if value <= 0:
                    raise TimeoutError("Engine deadline")
                channel.settimeout(value)

            remaining()
            connection.request(
                method,
                route,
                data,
                {"Content-Type": "application/json", "Connection": "close"},
            )
            remaining()
            response = connection.getresponse()
            chunks = []
            size = 0
            while not response.isclosed():
                remaining()
                chunk = response.read1(min(65536, self.max_response - size + 1))
                if not chunk:
                    break
                size += len(chunk)
                if size > self.max_response:
                    raise ValueError("Engine response ceiling")
                chunks.append(chunk)
            raw = b"".join(chunks)
            return response.status, decode(raw) if raw else None
        except Exception:
            raise EngineFailure("bounded local Engine request failed") from None
        finally:
            connection.close()


class Engine:
    def __init__(
        self,
        registry,
        profiles,
        transport,
        *,
        session_probe,
        storage=None,
        ready=None,
        network=None,
        termination_probe=None,
        capabilities=None,
    ):
        if not callable(session_probe):
            raise ValueError("independent daemon session probe required")
        self.registry = registry
        self.profiles = profiles
        self.transport = transport
        self.session_probe = session_probe
        self.capabilities = capabilities
        self.storage = storage
        self.ready = ready
        self.network = network
        self.termination_probe = termination_probe

    def _request(self, method, path, body=None, *, job=None):
        timeout = 5
        if job is not None:
            if job.get("boot_id") != self.registry.boot_id:
                raise Held("original execution boot identity changed")
            timeout = min(
                timeout,
                job["deadline"] - 10 - self.registry.clock(),
                job.get("useful_monotonic_deadline", 0) - self.registry.monotonic(),
            )
            if timeout <= 0:
                raise Held("useful Engine budget exhausted")
        return self.transport.request(method, path, body, timeout=timeout)

    def identity(self):
        status, info = self._request("GET", "/info")
        if (
            status != 200
            or not isinstance(info, dict)
            or info.get("ID") != self.registry.daemon_id
            or "name=rootless" not in info.get("SecurityOptions", [])
            or str(info.get("CgroupVersion")) != "2"
            or info.get("LiveRestoreEnabled") is not False
            or self.session_probe() != self.registry.daemon_session
        ):
            raise Held("rootless daemon/session identity cannot be confirmed")
        return self.registry.daemon_id, self.registry.daemon_session

    def _record(self, id, body):
        encoded = canonical(body)
        if len(encoded.encode()) > MAX_BODY:
            raise ValueError("launch profile ceiling")
        with self.registry.transaction() as db:
            row = db.execute(
                "SELECT body FROM events WHERE kind='launch_profile' AND identity=? LIMIT 1",
                (id,),
            ).fetchone()
            if row:
                if row[0] != encoded:
                    raise Conflict("immutable launch profile changed")
            else:
                db.execute(
                    "INSERT INTO events(kind,identity,body) VALUES (?,?,?)",
                    ("launch_profile", id, encoded),
                )

    def _profile(self, id):
        with self.registry.transaction() as db:
            row = db.execute(
                "SELECT body FROM events WHERE kind='launch_profile' AND identity=? LIMIT 1",
                (id,),
            ).fetchone()
        if not row:
            raise Held("durable exact launch profile unavailable")
        return json.loads(row[0])

    def _inspection_evidence(self, kind, job, inspection, probe):
        body = {
            "execution": job["execution"],
            "container_id": inspection["id"],
            "daemon_id": job["daemon_id"],
            "daemon_session": job["daemon_session"],
            "inspection_hash": inspection["inspection_hash"],
            "inspection": inspection["raw"],
            "namespace_evidence": probe,
        }
        encoded = canonical(body)
        if len(encoded.encode()) > MAX_BODY:
            raise Held("private inspection evidence ceiling")
        with self.registry.transaction() as db:
            prior = db.execute(
                "SELECT body FROM events WHERE kind=? AND identity=? ORDER BY seq DESC LIMIT 1",
                (kind, job["execution"]["job_id"]),
            ).fetchone()
            if not prior or prior[0] != encoded:
                db.execute(
                    "INSERT INTO events(kind,identity,body) VALUES (?,?,?)",
                    (kind, job["execution"]["job_id"], encoded),
                )

    def not_started_proof(self, job):
        """No launch profile means this Engine never reached container creation.

        The profile event is durable and immutable before POST /containers/create.
        Missing containers alone never qualify: require the same daemon/session,
        no assigned ID, no profile event and a fresh exact-job empty inventory.
        Caller holds the registry's cross-process job lock.
        """
        if job.get("container_id") or self.identity() != (
            job["daemon_id"],
            job["daemon_session"],
        ):
            return None
        with self.registry.transaction() as db:
            if db.execute(
                "SELECT 1 FROM events WHERE kind='launch_profile' AND identity=?",
                (job["execution"]["job_id"],),
            ).fetchone():
                return None
        if self.discover(job["execution"]):
            return None
        return {
            "kind": "container-create-not-issued",
            "execution": job["execution"],
            "daemon_id": job["daemon_id"],
            "daemon_session": job["daemon_session"],
            "registration_hash": digest(job["registration"]),
            "observed_containers": [],
            "checked_at": self.registry.clock(),
        }

    def create(self, job):
        self.identity()
        current = self.registry.get(job["execution"]["job_id"])
        if (
            not current["launch_claimed"]
            or current["registration"] != job["registration"]
            or self.storage is None
            or self.ready is None
            or not self.ready()
        ):
            raise Held("reviewed execution prerequisites unavailable")
        if job["execution"]["stage"] == "agent" and (
            self.network is None or self.capabilities is None
        ):
            raise Held("model-only network/capability adapters unavailable")
        profile = self.profiles.selected(current)
        if job["execution"]["stage"] == "agent":
            if (
                self.network.prepare(current)
                != "factory-job-" + job["execution"]["job_id"]
            ):
                raise Held("exact isolated job network required")
        quota = self.storage.prepare(current, copy.deepcopy(profile))
        spec = self.profiles.launch(current, quota=quota)
        status, image = self._request(
            "GET", "/images/" + quote(spec["Image"], safe="") + "/json", job=job
        )
        if (
            status != 200
            or not isinstance(image, dict)
            or not re.fullmatch("sha256:[a-f0-9]{64}", image.get("Id", ""))
            or digest_reference(spec["Image"])
            not in [digest_reference(ref) for ref in image.get("RepoDigests", [])]
        ):
            raise Held("approved immutable image not installed")
        environment = image.get("Config", {}).get("Env", []) or []
        if (
            not isinstance(environment, list)
            or len(environment) > 100
            or any(not isinstance(v, str) or len(v) > 8192 for v in environment)
        ):
            raise Held("bounded reviewed image environment required")
        record = {
            "execution": job["execution"],
            "spec": spec,
            "image_id": image["Id"],
            "image_environment": environment,
        }
        self._record(job["execution"]["job_id"], record)
        if self.discover(job["execution"]):
            raise Held("existing execution requires reconciliation; never replace")
        if job["execution"]["stage"] == "agent":
            if self.network.prepare(current) != spec["HostConfig"]["NetworkMode"]:
                raise Held("exact isolated job network required")
        status, result = self._request(
            "POST",
            "/containers/create?"
            + urlencode({"name": "factory-job-" + job["execution"]["job_id"]}),
            spec,
            job=job,
        )
        if (
            status != 201
            or not isinstance(result, dict)
            or not re.fullmatch("[a-f0-9]{64}", result.get("Id", ""))
        ):
            raise EngineFailure("execution creation acknowledgement uncertain")
        return result["Id"]

    def _reference(self, labels):
        ref = {
            "deployment_id": labels["factory.deployment"],
            "attempt_id": labels["factory.attempt"],
            "job_id": labels["factory.job"],
            "generation": int(labels["factory.generation"]),
            "stage": labels["factory.stage"],
            "configuration_hash": labels["factory.configuration_hash"],
        }
        validate("execution_reference", ref)
        return ref

    def _inventory(self, job_id=None):
        filters = {"label": ["factory.deployment=" + self.registry.deployment_id]}
        if job_id:
            filters["label"].append("factory.job=" + job_id)
        status, items = self._request(
            "GET",
            "/containers/json?"
            + urlencode({"all": "1", "filters": canonical(filters)}),
        )
        if status != 200 or not isinstance(items, list) or len(items) > 256:
            raise Held("complete bounded deployment inventory unavailable")
        result = []
        for item in items:
            try:
                ref = self._reference(item.get("Labels", {}))
            except Exception:
                ref = {}  # Reconciler persists this as unknown ownership.
            result.append(
                {
                    "id": item.get("Id"),
                    "execution": ref,
                    "running": item.get("State") == "running",
                }
            )
        return result

    def inventory(self):
        self.identity()
        return self._inventory()

    def discover(self, ref):
        validate("execution_reference", ref)
        return self._inventory(ref["job_id"])

    def inspect(self, id):
        if not isinstance(id, str) or not re.fullmatch("[a-f0-9]{64}", id):
            raise ValueError("immutable container ID required")
        self.identity()
        status, raw = self._request("GET", "/containers/" + id + "/json")
        if status == 404:
            return None
        try:
            if status != 200 or raw["Id"] != id:
                raise ValueError()
            config = raw["Config"]
            ref = self._reference(config.get("Labels", {}))
            job = self.registry.get(ref["job_id"])
            if (
                job["execution"] != ref
                or not job["launch_claimed"]
                or job["container_id"]
                and job["container_id"] != id
            ):
                raise ValueError()
            record = self._profile(ref["job_id"])
            spec = record["spec"]
            host = raw["HostConfig"]
            expected = spec["HostConfig"]
            if record["execution"] != ref or raw["Image"] != record["image_id"]:
                raise ValueError()
            if digest_reference(config.get("Image")) != digest_reference(spec["Image"]):
                raise ValueError()
            for key in ("User", "WorkingDir", "Entrypoint", "Cmd", "Tty", "OpenStdin"):
                if config.get(key) != spec[key]:
                    raise ValueError()
            if sorted(config.get("Env") or []) != sorted(record["image_environment"]):
                raise ValueError()
            if any(
                config.get("Labels", {}).get(k) != v for k, v in spec["Labels"].items()
            ):
                raise ValueError()
            for key in (
                "ReadonlyRootfs",
                "Privileged",
                "Memory",
                "MemorySwap",
                "NanoCpus",
                "PidsLimit",
                "NetworkMode",
                "PidMode",
                "IpcMode",
                "CgroupnsMode",
                "PublishAllPorts",
            ):
                if host.get(key) != expected[key]:
                    raise ValueError()
            for key in ("CapAdd", "CapDrop"):
                norm = lambda values: sorted(
                    v.removeprefix("CAP_") for v in (values or [])
                )
                if norm(host.get(key)) != norm(expected[key]):
                    raise ValueError()
            security = host.get("SecurityOpt") or []
            if security not in (["no-new-privileges"], ["no-new-privileges:true"]):
                raise ValueError()
            if (
                host.get("RestartPolicy", {}).get("Name") != "no"
                or raw.get("RestartCount", 0) != 0
            ):
                raise ValueError()
            if (
                host.get("PortBindings")
                or host.get("Devices")
                or host.get("DeviceRequests")
            ):
                raise ValueError()
            mounts = sorted(
                (m["Type"], m["Source"], m["Destination"], m["RW"])
                for m in raw["Mounts"]
            )
            wanted = sorted(
                (m["Type"], m["Source"], m["Target"], not m["ReadOnly"])
                for m in expected["Mounts"]
            )
            if mounts != wanted:
                raise ValueError()
            if (
                host.get("Tmpfs") != expected["Tmpfs"]
                or host.get("LogConfig") != expected["LogConfig"]
            ):
                raise ValueError()
            if ref["stage"] == "agent" and set(
                raw.get("NetworkSettings", {}).get("Networks", {})
            ) != {expected["NetworkMode"]}:
                raise ValueError()
            state = raw["State"]
            if (
                type(state["Running"]) != bool
                or state.get("Paused")
                or state.get("Restarting")
            ):
                raise ValueError()
            return {
                "id": id,
                "execution": ref,
                "running": state["Running"],
                "started": not state.get("StartedAt", "0001-").startswith("0001-"),
                "raw": raw,
                "inspection_hash": digest(raw),
            }
        except Exception:
            raise Held(
                "exact inspected execution profile cannot be confirmed"
            ) from None

    def start(self, id):
        inspection = self.inspect(id)
        if (
            not inspection
            or inspection["running"]
            or inspection["started"]
            or inspection["raw"]["State"].get("Status") != "created"
        ):
            raise Held("exact never-started execution required")
        if (
            self.termination_probe is None
            or not hasattr(self.termination_probe, "capture")
            or not hasattr(self.storage, "acknowledge_supervisor")
        ):
            raise Held("independent namespace capture/handshake unavailable")
        job = self.registry.get(inspection["execution"]["job_id"])
        if job["execution"]["stage"] == "agent":
            if (
                self.network is None
                or self.network.prepare(job)
                != "factory-job-" + job["execution"]["job_id"]
            ):
                raise Held("isolated network revalidation failed")
        status, _ = self._request("POST", "/containers/" + id + "/start", job=job)
        if status != 204:
            raise EngineFailure("execution start acknowledgement uncertain")
        running = self.inspect(id)
        if not running or not running["running"]:
            raise Held("supervisor handshake not observed")
        capture = self.termination_probe.capture(job, running)
        if (
            not isinstance(capture, dict)
            or capture.get("job_id") != job["execution"]["job_id"]
            or capture.get("container_id") != id
            or capture.get("configuration_hash")
            != job["execution"]["configuration_hash"]
            or capture.get("namespace_held") is not True
            or not re.fullmatch("[a-f0-9]{64}", capture.get("sha256", ""))
        ):
            raise Held("bound independent namespace capture required")
        if job["execution"]["stage"] == "agent":
            self.network.prepare(job)
        self._inspection_evidence("pre_execution_inspection", job, running, capture)
        self.storage.acknowledge_supervisor(job, running)

    def stop(self, id):
        inspection = self.inspect(id)
        if not inspection:
            raise Held("missing execution cannot be stopped by name")
        status, _ = self._request("POST", "/containers/" + id + "/stop?t=1")
        if status not in (204, 304):
            raise EngineFailure("exact execution stop acknowledgement uncertain")

    def finalize_security(self, job):
        if job["execution"]["stage"] == "agent":
            if self.capabilities is None:
                raise Held("capability retirement adapter unavailable")
            self.capabilities.revoke_stopped(job)

    def retire_network(self, job):
        if job['execution']['stage'] != 'agent':
            return True
        if self.network is None:
            raise Held('network retirement adapter unavailable')
        self.identity()
        return self.network.retire_stopped(job)

    def finalize_output(self, job):
        if self.storage is None or not hasattr(self.storage, "snapshot"):
            raise Held("protected stopped snapshot adapter unavailable")
        self.storage.snapshot(job)
        return self.registry.get(job["execution"]["job_id"])

    def retire_container(self, job):
        """Delete an exact stopped container; uncertain deletion is read back only."""
        id = job['execution']['job_id']; container = job['container_id']
        self.identity()
        with self.registry.transaction() as db:
            row = db.execute("SELECT body FROM events WHERE kind='container_retirement' AND identity=? ORDER BY seq DESC LIMIT 1", (id,)).fetchone()
        prior = json.loads(row[0]) if row else None
        if prior and prior['container_id'] != container: raise Held('Retirement container changed')
        if prior and prior['state'] == 'complete': return True
        inspection = self.inspect(container)
        def record(state):
            with self.registry.transaction() as db:
                db.execute('INSERT INTO events(kind,identity,body) VALUES(?,?,?)',
                           ('container_retirement', id, canonical({'container_id': container, 'state': state})))
        if inspection is None:
            if not prior: raise Held('Unexpected missing container')
            record('complete'); return True
        if (inspection['id'] != container or inspection['execution'] != job['execution']
                or inspection['running'] or job['state'] != 'stopped'
                or not job['stopped_proof']['descendants_terminated']):
            raise Held('Exact stopped container required')
        state = inspection['raw']['State']; stopped = job['stopped_proof']['inspection']
        if (state.get('Pid') != 0 or state.get('Status') not in ('exited', 'dead')
                or state.get('FinishedAt') != stopped['finished_at']
                or state.get('ExitCode') != stopped['exit_code']
                or state.get('OOMKilled') != stopped['oom_killed']):
            raise Held('Container stop differs from retained proof')
        if prior: raise Held('Uncertain container deletion; no automatic replay')
        record('delete-intent')
        status, _ = self._request('DELETE', '/containers/' + container)
        if status not in (204, 404) or self.inspect(container) is not None:
            raise Held('Container deletion unconfirmed')
        record('complete'); return True

    def stopped_proof(self, job, inspection):
        if (
            not inspection
            or inspection["execution"] != job["execution"]
            or inspection["id"] != job["container_id"]
            or inspection["running"]
        ):
            return None
        raw = inspection["raw"]
        state = raw["State"]
        if (
            state.get("Pid") != 0
            or state.get("Status") not in ("exited", "dead")
            or not inspection["started"]
            or state.get("FinishedAt", "0001-").startswith("0001-")
        ):
            return None
        wire = {
            "sha256": inspection["inspection_hash"],
            "running": False,
            "finished_at": state["FinishedAt"],
            "exit_code": state["ExitCode"],
            "oom_killed": state["OOMKilled"],
        }
        proof = {
            "backend": "docker-v1",
            "execution": job["execution"],
            "daemon_id": job["daemon_id"],
            "daemon_session": job["daemon_session"],
            "container_id": inspection["id"],
            "inspection": wire,
            "descendants_terminated": True,
        }
        try:
            receipt = self.storage.supervisor_receipt(job) if self.storage else None
        except Exception:
            receipt = None
        normal = (
            isinstance(receipt, dict)
            and type(receipt.get("version")) == int
            and receipt["version"] == 1
            and receipt.get("job_id") == job["execution"]["job_id"]
            and receipt.get("configuration_hash")
            == job["execution"]["configuration_hash"]
            and receipt.get("descendants_terminated") is True
            and type(receipt.get("exit_code")) == int
            and receipt["exit_code"] == state["ExitCode"]
        )
        if normal:
            self._inspection_evidence(
                "terminal_inspection",
                job,
                inspection,
                {"protected_supervisor_sha256": digest(receipt)},
            )
            proof.update(
                evidence_path="normal",
                supervisor_receipt={
                    "job_id": job["execution"]["job_id"],
                    "configuration_hash": job["execution"]["configuration_hash"],
                    "sha256": digest(receipt),
                    "descendants_terminated": True,
                },
            )
        else:
            if self.termination_probe is None:
                return None
            try:
                probe = (
                    self.termination_probe.terminated(job, inspection)
                    if hasattr(self.termination_probe, "terminated")
                    else self.termination_probe(job, inspection)
                )
                if (
                    not isinstance(probe, dict)
                    or probe.get("job_id") != job["execution"]["job_id"]
                    or probe.get("container_id") != inspection["id"]
                    or probe.get("configuration_hash")
                    != job["execution"]["configuration_hash"]
                    or probe.get("namespace_terminated") is not True
                    or not re.fullmatch("[a-f0-9]{64}", probe.get("sha256", ""))
                ):
                    return None
            except Exception:
                return None
            self._inspection_evidence("terminal_inspection", job, inspection, probe)
            proof.update(
                evidence_path="abnormal",
                executor_recovery_receipt={
                    "job_id": job["execution"]["job_id"],
                    "configuration_hash": job["execution"]["configuration_hash"],
                    "container_id": inspection["id"],
                    "inspection_hash": inspection["inspection_hash"],
                    "namespace_terminated": True,
                    "sha256": digest({"termination": probe, "inspection": wire}),
                },
            )
        return validate("stopped_proof", proof)
