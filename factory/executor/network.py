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
