"""Private config and read-only fail-closed deployment checks."""

import os
import platform
import re
import shutil
import stat
import subprocess
import tomllib
from dataclasses import dataclass
from pathlib import Path
from types import MappingProxyType
import uuid


def private(path):
    st = path.stat()
    if st.st_uid != os.getuid() or stat.S_IMODE(st.st_mode) & 0o077:
        raise ValueError("private owner-only path required")
    if path.is_symlink():
        raise ValueError("symlink config/secret rejected")


@dataclass(frozen=True)
class Config:
    """Private factory deployment configuration."""

    version: int
    deployment_id: str
    repository: str
    owner_id: int
    target_kind: str
    target_identity: str
    runner_image: str
    policy_hash: str
    workflow_hashes: dict
    paths: dict
    credentials: dict
    execution_config: str
    coding_model: dict
    ownership_file: Path | None = None

    @classmethod
    def load(cls, path):
        path = Path(path)
        private(path)
        result = cls.from_mapping(tomllib.loads(path.read_text()))
        if any(
            path.resolve().is_relative_to(result.paths[k]) for k in ("work", "checkout")
        ):
            raise ValueError("protected configuration must be outside task paths")
        return result

    @classmethod
    def from_mapping(cls, data):
        try:
            required = set(cls.__dataclass_fields__) - {"ownership_file"}
            if not required <= set(data) <= required | {"ownership_file"}:
                raise ValueError("unknown/missing factory config field")
            if type(data["version"]) is not int or data["version"] != 1:
                raise ValueError("unsupported config version")
            if str(uuid.UUID(data["deployment_id"])) != data["deployment_id"]:
                raise ValueError("canonical deployment UUID required")
            if (
                not re.fullmatch(r"[\w.-]+/[\w.-]+", data["repository"])
                or type(data["owner_id"]) is not int
                or data["owner_id"] < 1
            ):
                raise ValueError("invalid repository/owner")
            if (
                data["target_kind"] not in ("isolated-test", "operational")
                or data["target_identity"] != data["repository"]
            ):
                raise ValueError("explicit matching target required")
            if not re.fullmatch(
                r"[A-Za-z0-9_./:-]+@sha256:[a-f0-9]{64}", data["runner_image"]
            ):
                raise ValueError("immutable runner image required")
            if not re.fullmatch(r"[a-f0-9]{64}", data["policy_hash"]):
                raise ValueError("policy hash required")
            hashes = data["workflow_hashes"]
            if set(hashes) != {"refine", "reserve", "collect", "track"} or any(
                not re.fullmatch(r"[a-f0-9]{64}", h) for h in hashes.values()
            ):
                raise ValueError("exact four-workflow package required")
            paths = data["paths"]
            credentials = data["credentials"]
            if set(paths) != {
                "ledger",
                "work",
                "checkout",
                "candidates",
                "verification",
                "bundles",
                "policy",
            }:
                raise ValueError("explicit private path map required")
            if set(credentials) != {
                "orchestrator_bearer",
                "github_orchestrator",
                "github_git",
            }:
                raise ValueError("separate credential roles required")

            def checked_path(value):
                p = Path(value)
                if (
                    not p.is_absolute()
                    or ".." in p.parts
                    or any(x.is_symlink() for x in (p, *p.parents))
                ):
                    raise ValueError("absolute nonsymlink private path required")
                return p

            all_paths = {
                k: checked_path(v) for k, v in {**paths, **credentials}.items()
            }
            if data.get("ownership_file") is not None:
                all_paths["ownership_file"] = checked_path(data["ownership_file"])
            values = list(all_paths.values())
            if any(
                a.is_relative_to(b) or b.is_relative_to(a)
                for i, a in enumerate(values)
                for b in values[i + 1 :]
            ):
                raise ValueError("private paths and credential roles must be disjoint")
            checked_path(data["execution_config"])
            model = data["coding_model"]
            if set(model) != {"model", "reasoning_effort", "auth_mode"} or model != {
                "model": "gpt-6.1-sol",
                "reasoning_effort": "low",
                "auth_mode": "chatgpt",
            }:
                raise ValueError("reviewed coding-model configuration required")
            copy = dict(data)
            copy["ownership_file"] = all_paths.get("ownership_file")
            copy["paths"] = MappingProxyType({k: all_paths[k] for k in paths})
            copy["credentials"] = MappingProxyType(
                {k: all_paths[k] for k in credentials}
            )
            copy["workflow_hashes"] = MappingProxyType(dict(hashes))
            copy["coding_model"] = MappingProxyType(dict(model))
            return cls(**copy)
        except (TypeError, KeyError, AttributeError) as exc:
            raise ValueError("invalid factory configuration") from exc

    def validate_private_paths(self):
        """Readiness check after provisioning, separate from syntactic parsing."""
        for name, path in self.paths.items():
            private(path.parent if name == "ledger" and not path.exists() else path)
        if self.ownership_file is not None:
            private(self.ownership_file)
        credentials = [secret(path) for path in self.credentials.values()]
        if len(set(credentials)) != len(credentials):
            raise ValueError("credential roles must use distinct values")


def secret(path):
    private(path)
    s = path.read_text().strip()
    if len(s) < 32 or "\n" in s:
        raise ValueError("invalid secret file")
    return s


def diagnostic(message, secrets=()):
    text = str(message)
    for s in secrets:
        if s:
            text = text.replace(s, "[redacted]")
    text = re.sub(
        r"(?i)(?:bearer\s+|(?:gh[pousr]_|github_pat_|sk-)[a-zA-Z0-9_-]*)\S*",
        "[redacted]",
        text,
    )
    text = re.sub(r"[\x00-\x08\x0b-\x1f\x7f]", "", text)
    return text[:4096]


def execution_package(policy, coding_model):
    """Derive executor configuration from the independently reviewed policy.

    Shared by private configuration preparation and runner preflight; task input
    never selects launch policies, images, environment or resource limits.
    """
    from .contracts import digest

    data = policy.data
    profiles = {}
    launch = {}
    stages = [("agent", None, data["agent_image"])]
    stages.extend(("verification", suite, suite["image"]) for suite in data["suites"])
    for stage, suite, image in stages:
        suite_id = suite["id"] if suite else None
        policy_id = ("agent-" if stage == "agent" else "verifier-") + digest(
            {"policy": policy.policy_hash, "suite": suite_id}
        )[:32]
        image_id = "image-" + digest(image)[:32]
        limits = data["limits"]
        profiles[image_id + "." + policy_id] = {
            "image": image,
            "stage": stage,
            "policy_id": policy_id,
            **{
                name: limits[name]
                for name in (
                    "cpu",
                    "memory_mb",
                    "pids",
                    "scratch_bytes",
                    "output_bytes",
                )
            },
            "task_bytes": 64 * 1024 * 1024,
        }
        match = {"policy_hash": policy.policy_hash}
        if suite is None:
            match["coding_model"] = dict(coding_model)
        else:
            match.update(suite=suite, suite_id=suite_id)
        launch[policy_id] = {
            "stage": stage,
            "image_id": image_id,
            "context_match": match,
            "command": suite["argv"] if suite else [],
            "environment": suite["environment"] if suite else {},
            "cwd": (
                "/workspace" if suite["cwd"] == "." else "/workspace/" + suite["cwd"]
            )
            if suite
            else "/workspace",
        }
    return {"profiles": profiles, "launch_policies": launch}


def preflight(
    c, ledger, client, *, workflow_root=None, allow_occupied=False, for_resume=False
):
    """Read-only factory boundary checks; never call host service managers.

    Deployment ownership/owner resume remain separate gates. Executor readiness
    requires fresh trusted native probe evidence, not this report alone.
    """
    import hashlib
    from .verification import Policy
    from .ledger import Ledger

    errors = []

    def check(ok, name):
        if not ok:
            errors.append(name)

    try:
        c.validate_private_paths()
    except Exception:
        errors.append("private paths or separate credential roles unavailable")
    from .ownership import accepted_deployment, accepted_executor, unresolved_broker

    check(
        accepted_deployment(ledger, c), "owner deployment/package acceptance required"
    )
    with ledger.connect() as connection:
        check(
            not unresolved_broker(
                connection, excluding=ledger.broker_readiness_context.get()
            ),
            "unresolved broker writes require forward recovery",
        )
    check(platform.system() == "Linux", "Linux required")
    check(
        ledger.schema_version() == Ledger.SCHEMA_VERSION,
        "unsupported factory ledger schema",
    )
    try:
        policy = Policy.load(
            c.paths["policy"],
            expected_hash=c.policy_hash,
            repository=c.repository,
            target_kind=c.target_kind,
            task_root=c.paths["work"],
        )
        expected = execution_package(policy, c.coding_model)
    except Exception:
        expected = None
        errors.append("reviewed verification policy unavailable")
    root = (
        Path(workflow_root)
        if workflow_root is not None
        else Path("/opt/factory/workflows")
    )
    for name, pin in c.workflow_hashes.items():
        try:
            source = root / (name + ".json")
            check(
                source.is_file()
                and not source.is_symlink()
                and hashlib.sha256(source.read_bytes()).hexdigest() == pin,
                "reviewed workflow mismatch: " + name,
            )
        except Exception:
            errors.append("reviewed workflow unavailable: " + name)
    try:
        response = client.readiness()
        from .contracts import digest

        check(
            response.get("ready") is True
            and response.get("deployment_id") == c.deployment_id,
            "executor deployment admission unavailable",
        )
        package = response.get("package", {})
        if not for_resume:
            check(
                accepted_executor(ledger, c, package.get("hash")),
                "owner-accepted executor package changed or missing",
            )
        check(
            expected is not None
            and digest({k: package.get(k) for k in ("profiles", "launch_policies")})
            == digest(expected),
            "executor image/policy/resource package mismatch",
        )
    except Exception:
        errors.append("executor readiness unavailable")
    if not allow_occupied:
        slot = ledger.slot()
        check(
            not slot["attempt_id"] and not slot["hold_reason"],
            "slot requires reconciliation",
        )
    return {
        "ok": not errors,
        "errors": errors,
        "target": c.target_kind,
        "deployment_id": c.deployment_id,
        "executor_package_hash": locals().get("package", {}).get("hash"),
    }
