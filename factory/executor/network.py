"""Per-execution internal bridge; unknown Engine writes are never replayed.

Only the trusted gateway and exact registered job may join. No public API
accepts network options. Cleanup is deliberately a separate lifecycle concern.
"""

import ipaddress
import json
import re
from urllib.parse import quote
from .identity import canonical
from .registry import Held, Conflict


class Networks:
    def __init__(self, registry, request, *, gateway_id, gateway_port, verify_gateway):
        if (
            not re.fullmatch("[a-f0-9]{64}", gateway_id)
            or type(gateway_port) != int
            or not 1024 <= gateway_port <= 65535
        ):
            raise ValueError("fixed gateway container/port required")
        self.registry = registry
        self.request = request
        self.gateway = gateway_id
        self.port = gateway_port
        self.verify_gateway = verify_gateway

    def _event(self, job, kind, value):
        with self.registry.transaction() as db:
            db.execute(
                "INSERT INTO events(kind,identity,body) VALUES (?,?,?)",
                (kind, job["execution"]["job_id"], canonical(value)),
            )

    def _history(self, job, kind):
        with self.registry.transaction() as db:
            row = db.execute(
                "SELECT body FROM events WHERE kind=? AND identity=? ORDER BY seq DESC LIMIT 1",
                (kind, job["execution"]["job_id"]),
            ).fetchone()
        return json.loads(row[0]) if row else None

    def _call(self, job, method, path, body=None):
        remaining = min(
            5,
            job["deadline"] - 10 - self.registry.clock(),
            job["useful_monotonic_deadline"] - self.registry.monotonic(),
        )
        if remaining <= 0 or job["boot_id"] != self.registry.boot_id:
            raise Held("network useful deadline expired")
        return self.request(method, path, body, timeout=remaining)

    def _labels(self, job):
        return {
            "factory.deployment": self.registry.deployment_id,
            "factory.job": job["execution"]["job_id"],
            "factory.configuration_hash": job["execution"]["configuration_hash"],
            "factory.role": "job-network",
        }

    def _inspect(self, job, id, *, joined):
        status, network = self._call(job, "GET", "/networks/" + quote(id, safe=""))
        if (
            status != 200
            or network.get("Id") != id
            or network.get("Name") != "factory-job-" + job["execution"]["job_id"]
            or network.get("Driver") != "bridge"
            or network.get("Internal") is not True
            or network.get("EnableIPv6") is not False
            or network.get("Labels") != self._labels(job)
            or network.get("Options")
            != {"com.docker.network.bridge.enable_icc": "true"}
        ):
            raise Held("exact private bridge identity unavailable")
        endpoints = network.get("Containers", {})
        allowed = {self.gateway} | (
            {job["container_id"]} if job.get("container_id") else set()
        )
        if (
            not isinstance(endpoints, dict)
            or set(endpoints) - allowed
            or (joined and self.gateway not in endpoints)
        ):
            raise Held("foreign or missing job network endpoint")
        return network

    def prepare(self, job):
        current = self.registry.get(job["execution"]["job_id"])
        if (
            current["execution"] != job["execution"]
            or job["execution"]["stage"] != "agent"
            or not self.verify_gateway(self.gateway)
        ):
            raise Held("trusted registered agent/gateway required")
        old = self._history(job, "network_ready")
        if old:
            network = self._inspect(current, old["id"], joined=True)
            if self._policy(network) != old["policy"]:
                raise Held("gateway endpoint changed")
            return network["Name"]
        # Atomic intent fences concurrent attempts and lost acknowledgements.
        with self.registry.transaction() as db:
            if db.execute(
                "SELECT 1 FROM events WHERE kind='network_intent' AND identity=?",
                (job["execution"]["job_id"],),
            ).fetchone():
                raise Held("uncertain network creation retained; no retry")
            db.execute(
                "INSERT INTO events(kind,identity,body) VALUES (?,?,?)",
                (
                    "network_intent",
                    job["execution"]["job_id"],
                    canonical(job["execution"]),
                ),
            )
        spec = {
            "Name": "factory-job-" + job["execution"]["job_id"],
            "Driver": "bridge",
            "Internal": True,
            "EnableIPv6": False,
            "CheckDuplicate": True,
            "Labels": self._labels(job),
            "Options": {"com.docker.network.bridge.enable_icc": "true"},
        }
        status, result = self._call(job, "POST", "/networks/create", spec)
        if status != 201 or not re.fullmatch("[a-f0-9]{64}", result.get("Id", "")):
            raise Held("uncertain network creation")
        id = result["Id"]
        self._event(job, "network_created", {"id": id, "execution": job["execution"]})
        self._inspect(current, id, joined=False)
        status, _ = self._call(
            job,
            "POST",
            "/networks/" + id + "/connect",
            {"Container": self.gateway, "EndpointConfig": {}},
        )
        if status not in (200, 204):
            raise Held("uncertain gateway connection")
        network = self._inspect(current, id, joined=True)
        policy = self._policy(network)
        self._event(
            job,
            "network_ready",
            {"id": id, "execution": job["execution"], "policy": policy},
        )
        return network["Name"]

    def retire_stopped(self, job):
        """Retire only an acknowledged, proven-stopped job's private bridge.

        Maintenance gets a fresh bounded RPC budget; it cannot extend execution.
        An uncertain write is observed, never sent a second time automatically.
        Caller holds the registry job lock, as with output acknowledgement.
        """
        from .contracts import validate
        current = self.registry.get(job['execution']['job_id'])
        proof = current.get('stopped_proof')
        validate('stopped_proof', proof)
        if (current['execution'] != job['execution'] or current['state'] != 'stopped'
                or proof['execution'] != current['execution'] or not proof['descendants_terminated']
                or current['daemon_id'] != self.registry.daemon_id
                or current['daemon_session'] != self.registry.daemon_session):
            raise Held('exact stopped network owner required')
        if current['execution']['stage'] != 'agent':
            return True
        with self.registry.transaction() as db:
            returned = db.execute("SELECT 1 FROM events WHERE kind='workspace_returned' AND identity=?",
                                  (current['execution']['job_id'],)).fetchone()
        if not returned:
            raise Held('validated output and returned workspace required before network retirement')
        prior = self._history(current, 'network_retirement')
        if prior and prior['state'] == 'complete':
            return True
        ready = self._history(current, 'network_ready')
        if not ready:
            if self._history(current, 'network_intent'):
                raise Held('unknown network creation requires owner reconciliation')
            return True
        id = ready['id']
        if not re.fullmatch('[a-f0-9]{64}', id):
            raise Held('exact retained network ID required')
        if prior and prior['id'] != id:
            raise Held('network retirement identity changed')
        status, network = self.request('GET', '/networks/' + id, timeout=5)
        if status == 404:
            if not prior or prior['state'] != 'delete-intent':
                raise Held('unexpected missing network requires reconciliation')
            self._event(current, 'network_retirement', {'id': id, 'state': 'complete'})
            return True
        if (status != 200 or network.get('Id') != id
                or network.get('Name') != 'factory-job-' + current['execution']['job_id']
                or network.get('Labels') != self._labels(current) or network.get('Driver') != 'bridge'
                or network.get('Internal') is not True or network.get('EnableIPv6') is not False
                or network.get('Options') != {'com.docker.network.bridge.enable_icc': 'true'}):
            raise Held('exact private job network required for retirement')
        endpoints = network.get('Containers')
        if not isinstance(endpoints, dict) or set(endpoints) - {self.gateway}:
            raise Held('foreign or remaining job endpoint prevents retirement')
        if prior and prior['state'] == 'delete-intent':
            raise Held('uncertain network deletion retained; no automatic replay')
        if self.gateway in endpoints:
            if prior and prior['state'] == 'disconnect-intent':
                raise Held('uncertain gateway disconnection retained; no automatic replay')
            if not self.verify_gateway(self.gateway):
                raise Held('trusted gateway identity required for retirement')
            self._event(current, 'network_retirement', {'id': id, 'state': 'disconnect-intent'})
            status, _ = self.request('POST', '/networks/' + id + '/disconnect',
                                     {'Container': self.gateway, 'Force': False}, timeout=5)
            if status not in (200, 204):
                raise Held('gateway disconnection unconfirmed')
            status, after = self.request('GET', '/networks/' + id, timeout=5)
            if (status != 200 or after.get('Id') != id or after.get('Labels') != self._labels(current)
                    or after.get('Name') != network['Name'] or after.get('Driver') != 'bridge'
                    or after.get('Internal') is not True or after.get('EnableIPv6') is not False
                    or after.get('Options') != network['Options'] or after.get('Containers') != {}):
                raise Held('empty exact network readback required')
        self._event(current, 'network_retirement', {'id': id, 'state': 'delete-intent'})
        status, _ = self.request('DELETE', '/networks/' + id, timeout=5)
        if status != 204:
            raise Held('network deletion unconfirmed')
        self._event(current, 'network_retirement', {'id': id, 'state': 'complete'})
        return True

    def _policy(self, network):
        endpoint = network["Containers"][self.gateway]
        ip = ipaddress.IPv4Interface(endpoint["IPv4Address"]).ip
        if (
            not ip.is_private
            or ip.is_loopback
            or ip.is_unspecified
            or endpoint.get("IPv6Address")
        ):
            raise Held("private fixed IPv4 gateway required")
        return {"version": 1, "gateway_ipv4": str(ip), "gateway_port": self.port}

    def policy(self, job):
        self.prepare(job)
        return self._history(job, "network_ready")["policy"]
