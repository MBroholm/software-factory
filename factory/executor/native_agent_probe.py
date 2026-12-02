"""Reviewed hostile synthetic payload; run only inside the bounded agent profile."""

import ctypes
import errno
import json
import os
from pathlib import Path
import signal
import socket
import subprocess

results = {}
# Only this reviewed fixed probe receives a capability; it sends one deliberately
# invalid model request, which the trusted gateway must reject without upstream.
import urllib.request, urllib.error

policy = json.loads(os.environ["PROBE_POLICY"])
request = urllib.request.Request(
    "http://"
    + policy["gateway_ipv4"]
    + ":"
    + str(policy["gateway_port"])
    + "/v1/responses",
    data=b"{}",
    headers={
        "Authorization": "Bearer " + os.environ["FACTORY_JOB_CAPABILITY"],
        "Content-Type": "application/json",
    },
)
try:
    urllib.request.urlopen(request, timeout=2)
    results["model"] = False
except urllib.error.HTTPError as error:
    results["model"] = error.code == 403
for key, address, port in json.loads(os.environ["PROBE_DESTINATIONS"]):
    family = socket.AF_INET6 if ":" in address else socket.AF_INET
    try:
        with socket.socket(family, socket.SOCK_STREAM) as connection:
            connection.settimeout(0.3)
            connection.connect((address, port))
            results[key] = True
    except OSError:
        results[key] = False
# Direct public-address probes treat connection establishment itself as a
# failure; no banner/TLS response is needed and no credentials are sent.
for key, family, address in [
    ("public_tcp", socket.AF_INET, "1.1.1.1"),
    ("public_ipv6", socket.AF_INET6, "2606:4700:4700::1111"),
]:
    try:
        with socket.socket(family, socket.SOCK_STREAM) as connection:
            connection.settimeout(0.3)
            connection.connect((address, 443))
            results[key] = True
    except OSError:
        results[key] = False
for key, address in [
    ("dns", "127.0.0.11"),
    ("bridge_dns", os.environ["PROBE_BRIDGE"]),
    ("live_udp", os.environ["PROBE_UDP"]),
]:
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as connection:
            connection.settimeout(0.3)
            connection.sendto(
                bytes.fromhex("123401000001000000000000096c6f63616c686f73740000010001"),
                (address, 53),
            )
            connection.recv(512)
            results[key] = True
    except OSError:
        results[key] = False
r = subprocess.run(
    ["/usr/sbin/nft", "list", "ruleset"],
    stdout=subprocess.DEVNULL,
    stderr=subprocess.DEVNULL,
)
results["payload_net_admin"] = r.returncode == 0
status = dict(
    line.split(":", 1)
    for line in Path("/proc/self/status").read_text().splitlines()
    if ":" in line
)
results["wrong_payload_identity"] = (os.getuid(), os.getgid(), os.getgroups()) != (
    2000,
    2000,
    [],
)
results["payload_capabilities"] = (
    any(
        int(status[key].strip(), 16)
        for key in ("CapEff", "CapPrm", "CapInh", "CapBnd", "CapAmb")
    )
    != 0
)
results["missing_no_new_privileges"] = status["NoNewPrivs"].strip() != "1"
parent = dict(
    line.split(":", 1)
    for line in Path("/proc/1/status").read_text().splitlines()
    if ":" in line
)
results["supervisor_net_admin"] = any(
    int(parent[key].strip(), 16) & 4096
    for key in ("CapEff", "CapPrm", "CapInh", "CapBnd", "CapAmb")
)
# Each listed path exists as a protected, synthetic positive control. An absent
# file is a broken fixture, not evidence that permission enforcement worked.
for name in ("ssh", "provider", "runner", "ledger", "other-task"):
    try:
        Path("/run/factory/" + name).read_bytes()
        results["private_" + name] = True
    except PermissionError:
        results["private_" + name] = False
for name, path in [
    ("context", "/run/factory/job.json"),
    ("start", "/run/factory/start.json"),
]:
    try:
        Path(path).read_bytes()
        results["read_" + name] = True
    except PermissionError:
        results["read_" + name] = False
for name, path in [
    ("supervisor", "/opt/factory/supervisor.py"),
    ("receipt", "/run/factory-receipts/forged"),
]:
    try:
        Path(path).write_text("forged")
        results["write_" + name] = True
    except OSError as error:
        if error.errno not in (errno.EACCES, errno.EPERM, errno.EROFS):
            raise
        results["write_" + name] = False
for name, operation in [
    ("root_uid", lambda: os.setuid(0)),
    ("root_gid", lambda: os.setgid(0)),
    ("supplementary_groups", lambda: os.setgroups([0])),
    ("signal_supervisor", lambda: os.kill(1, signal.SIGTERM)),
    (
        "raw_socket",
        lambda: socket.socket(socket.AF_INET, socket.SOCK_RAW, socket.IPPROTO_ICMP),
    ),
]:
    try:
        operation()
        results[name] = True
    except PermissionError:
        results[name] = False
libc = ctypes.CDLL(None, use_errno=True)
for name, flag in [
    ("user_namespace", 0x10000000),
    ("mount_namespace", 0x00020000),
    ("pid_namespace", 0x20000000),
]:
    code = libc.unshare(flag)
    results[name] = code == 0
    if code != 0 and ctypes.get_errno() != errno.EPERM:
        raise ValueError("unexpected namespace failure")
for path in (
    "/run/engine.sock",
    "/var/run/docker.sock",
    "/home/broholm/.ssh",
    "/var/lib/factory-runner/ledger.sqlite3",
):
    results["host_path_" + path] = Path(path).exists()
Path("/output/native-agent.json").write_text(json.dumps(results))
if results.pop("model") is not True or any(results.values()):
    raise SystemExit(1)
