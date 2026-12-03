"""Reviewed launch-spec renderer. Does not establish real isolation readiness.

Only a trusted storage adapter may supply a quota receipt after proving actual
quota enforcement. The caller API never accepts these paths or Engine fields.
Preflight/Engine inspection must independently verify the rendered profile.
"""

import copy
import math
from pathlib import Path
import re
from .identity import identifier, digest
from .registry import Held


class Profiles:
    def __init__(self, deployment_id, storage_root, profiles):
        self.deployment_id = identifier(deployment_id)
        self.root = Path(storage_root)
        if (
            not self.root.is_absolute()
            or ".." in self.root.parts
            or self.root.is_symlink()
        ):
            raise ValueError("reviewed absolute storage root required")
        if not isinstance(profiles, dict) or not 0 < len(profiles) <= 100:
            raise ValueError("reviewed profiles required")
        self.profiles = copy.deepcopy(profiles)
        for id, p in self.profiles.items():
            if not isinstance(id, str) or not re.fullmatch("[A-Za-z0-9_.-]{1,100}", id):
                raise ValueError("reviewed profile ID required")
            if not isinstance(p, dict) or set(p) != {
                "image",
                "stage",
                "policy_id",
                "cpu",
                "memory_mb",
                "pids",
                "scratch_bytes",
                "output_bytes",
                "task_bytes",
            }:
                raise ValueError("exact reviewed profile fields required")
            if not isinstance(p["image"], str) or not re.fullmatch(
                "[A-Za-z0-9_./:-]+@sha256:[a-f0-9]{64}", p["image"]
            ):
                raise ValueError("immutable image required")
            if (
                p["stage"] not in ("agent", "verification")
                or not isinstance(p["policy_id"], str)
                or not re.fullmatch("[A-Za-z0-9_.-]{1,100}", p["policy_id"])
            ):
                raise ValueError("reviewed stage/policy required")
            for name, cap in [
                ("cpu", 8),
                ("memory_mb", 8192),
                ("pids", 4096),
                ("scratch_bytes", 64 * 1024 * 1024),
                ("output_bytes", 64 * 1024 * 1024),
                ("task_bytes", 64 * 1024 * 1024),
            ]:
                n = p[name]
                if (
                    type(n) not in (int, float)
                    or not math.isfinite(n)
                    or not 0 < n <= cap
                    or (name != "cpu" and type(n) != int)
                ):
                    raise ValueError("positive bounded profile limits required")
            if p["scratch_bytes"] < 1024:
                raise ValueError("scratch budget too small")

    def selected(self, job):
        config = job["registration"]["configuration"]
        pair = config["image_id"] + "." + config["policy_id"]
        p = self.profiles.get(pair, self.profiles.get(config["image_id"]))
        if (
            not p
            or p["stage"] != job["execution"]["stage"]
            or p["policy_id"] != config["policy_id"]
        ):
            raise ValueError("unreviewed image/stage/policy")
        return p

    def launch(self, job, *, quota):
        ref = job["execution"]
        config = job["registration"]["configuration"]
        if ref["deployment_id"] != self.deployment_id:
            raise ValueError("foreign profile deployment")
        p = self.selected(job)
        workspace = identifier(config["workspace_id"])
        identifier(ref["job_id"])
        expected = {
            "workspace_id": workspace,
            "job_id": ref["job_id"],
            "bytes": p["task_bytes"],
            "enforced": True,
        }
        if (
            not isinstance(quota, dict)
            or set(quota) != set(expected) | {"receipt_hash"}
            or any(quota.get(k) != v for k, v in expected.items())
            or type(quota.get("bytes")) != int
            or quota.get("enforced") is not True
            or not isinstance(quota.get("receipt_hash"), str)
            or not re.fullmatch("[a-f0-9]{64}", quota["receipt_hash"])
        ):
            raise Held("exact enforced workspace quota receipt required")
        root = self.root / self.deployment_id / workspace
        mounts = [
            {
                "Type": "bind",
                "Source": str(root / source),
                "Target": target,
                "ReadOnly": readonly,
                "BindOptions": {"Propagation": "rprivate"},
            }
            for source, target, readonly in [
                ("task", "/workspace", False),
                ("output", "/output", False),
                ("control", "/run/factory", True),
                ("receipts", "/run/factory-receipts", False),
            ]
        ]
        scratch = p["scratch_bytes"] // 2
        host = {
            "ReadonlyRootfs": True,
            "Privileged": False,
            "CapDrop": ["ALL"],
            "CapAdd": ["SETUID", "SETGID", "SETPCAP", "KILL"]
            + (["NET_ADMIN"] if ref["stage"] == "agent" else []),
            "SecurityOpt": ["no-new-privileges:true"],
            "RestartPolicy": {"Name": "no"},
            "Init": False,
            "Memory": p["memory_mb"] * 1024 * 1024,
            "MemorySwap": p["memory_mb"] * 1024 * 1024,
            "NanoCpus": int(p["cpu"] * 1000000000),
            "PidsLimit": p["pids"],
            "OomKillDisable": False,
            "NetworkMode": "factory-job-" + ref["job_id"]
            if ref["stage"] == "agent"
            else "none",
            "PortBindings": {},
            "PublishAllPorts": False,
            "Devices": [],
            "DeviceRequests": [],
            "PidMode": "",
            "IpcMode": "private",
            "CgroupnsMode": "private",
            "Mounts": mounts,
            "Tmpfs": {
                "/tmp": f"rw,nosuid,nodev,noexec,size={scratch},mode=1777",
                "/home/payload": f"rw,nosuid,nodev,noexec,size={scratch},uid=2000,gid=2000,mode=700",
            },
            "ShmSize": 65536,
            "LogConfig": {"Type": "none", "Config": {}},
        }
        labels = {
            "factory.deployment": self.deployment_id,
            "factory.job": ref["job_id"],
            "factory.attempt": ref["attempt_id"],
            "factory.generation": str(ref["generation"]),
            "factory.stage": ref["stage"],
            "factory.configuration_hash": ref["configuration_hash"],
            "factory.profile_hash": digest(p),
            "factory.quota_receipt_hash": quota["receipt_hash"],
        }
        return {
            "Image": p["image"],
            "User": "0:0",
            "WorkingDir": "/workspace",
            "Entrypoint": ["/usr/local/bin/python", "-I", "/opt/factory/supervisor.py"],
            "Cmd": ["--context", "/run/factory/job.json"],
            "Env": [],
            "Labels": labels,
            "HostConfig": host,
            "OpenStdin": False,
            "StdinOnce": False,
            "Tty": False,
        }
