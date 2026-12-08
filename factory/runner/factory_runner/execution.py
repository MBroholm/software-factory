"""Runner-owned Docker jobs and stage execution; no executor HTTP service.

The job registry still records container identities and stopped evidence. Keeping
that storage format lets this service consolidation preserve existing history.
"""

from contextlib import contextmanager
from contextvars import ContextVar
import math
import re
import time
import uuid
from pathlib import Path
import tempfile
from .contracts import canonical, digest, strict_json, validate_execution
from factory.executor.task_files import validate_bundle, import_bundle, export_bundle


class UnknownExecution(Exception):
    """Docker state is uncertain; retain ownership until exact inspection."""


def configuration_hash(reference, configuration, deadline):
    return digest(
        {
            "execution": {
                k: v for k, v in reference.items() if k != "configuration_hash"
            },
            "configuration": configuration,
            "deadline": deadline,
        }
    )


class LocalExecution:
    """Direct calls to the runner's trusted Docker runtime.

    This class never accepts URLs, bearer tokens or task-selected Docker commands.
    CLI maintenance may open the same durable store; per-job locks serialize it
    with supervision. Only the serving runner owns the supervision process lock.
    """

    def __init__(self, runtime, *, clock=time.time):
        self.runtime = runtime
        self.clock = clock
        self.stopped = {}
        self.retention_pending = {}
        self._budget = ContextVar("docker_operation_deadline", default=None)

    @classmethod
    def from_config(cls, path, *, clock=time.time):
        from factory.executor.runtime import Runtime, load_config

        return cls(Runtime(load_config(path)), clock=clock)

    @contextmanager
    def bounded(self, deadline):
        previous = self._budget.get()
        token = self._budget.set(
            min(previous, deadline)
            if previous is not None and deadline is not None
            else deadline or previous
        )
        try:
            with self.runtime.transport.bounded(self._budget.get()):
                yield
        finally:
            self._budget.reset(token)

    def _deadline(self, deadline):
        if not math.isfinite(deadline) or deadline <= self.clock():
            raise ValueError("original deadline exhausted")
        budget = self._budget.get()
        if budget is not None and budget <= time.monotonic():
            raise ValueError("operation budget exhausted")

    def _reference(self, ref, deadline):
        validate_execution("execution_reference", ref)
        if ref["deployment_id"] != self.runtime.registry.deployment_id:
            raise ValueError("foreign deployment")
        old = self.runtime.registry.get(ref["job_id"])
        if old["execution"] != ref:
            raise ValueError("execution identity changed")
        return old

    def _identity(self, value, ref):
        if value.get("execution") != ref:
            raise ValueError("Docker job identity mismatch")
        if value.get("state") == "not_started":
            raise UnknownExecution(
                "container creation was not issued; no stopped execution result"
            )
        if value.get("state") not in (
            "intent",
            "created",
            "running",
            "stopping",
            "stopped",
            "unknown",
        ):
            raise ValueError("unknown Docker job state")
        if value["state"] == "stopped":
            proof = validate_execution("stopped_proof", value.get("stopped_proof"))
            if proof.get("backend") != "docker-v1" or proof.get("execution") != ref:
                raise ValueError("stopped proof mismatch")
            self.stopped[ref["job_id"]] = proof
        return value

    def readiness(self):
        return self.runtime.readiness()

    def recovery(self):
        return self.runtime.recovery()

    def register(self, ref, config, *, deadline):
        self._deadline(deadline)
        validate_execution("execution_reference", ref)
        if ref["configuration_hash"] != configuration_hash(ref, config, deadline):
            raise ValueError("configuration hash mismatch")
        if ref["deployment_id"] != self.runtime.registry.deployment_id:
            raise ValueError("foreign deployment")
        self.runtime.require_admission()
        value = {
            "contract_version": 1,
            "execution": ref,
            "configuration": config,
            "deadline": deadline,
        }
        return self._identity(self.runtime.registry.register(value), ref)

    def start(self, ref, *, deadline):
        self._deadline(deadline)
        old = self._reference(ref, deadline)
        if old["deadline"] != deadline:
            raise ValueError("original execution deadline changed")
        if not old["launch_claimed"]:
            self.runtime.require_admission()
        return self._identity(
            self.runtime.jobs.start(ref["job_id"], ref["configuration_hash"]), ref
        )

    def status(self, ref, *, deadline):
        self._deadline(max(deadline, self.clock() + 5))
        self._reference(ref, deadline)
        return self._identity(self.runtime.jobs.observe(ref["job_id"]), ref)

    def stop(self, ref, reason, *, deadline):
        self._deadline(max(deadline, self.clock() + 5))
        self._reference(ref, deadline)
        if reason not in ("cancellation", "deadline", "owner"):
            raise ValueError("typed stop reason required")
        return self._identity(self.runtime.jobs.stop(ref["job_id"], ref, reason), ref)

    def upload_input(self, ref, artifact_id, data, receipt, *, deadline):
        self._deadline(deadline)
        validate_execution("execution_reference", ref)
        validate_bundle(data, receipt)
        if ref["deployment_id"] != self.runtime.registry.deployment_id:
            raise ValueError("foreign deployment")
        self.runtime.require_admission()
        metadata = {
            "contract_version": 1,
            "execution": ref,
            "artifact_id": artifact_id,
            "direction": "input",
            **receipt,
        }
        self.runtime.registry.register_artifact(metadata)
        result = self.runtime.registry.accept_input(artifact_id, iter((data,)))
        return {
            "state": result["state"],
            "registration_hash": result["registration_hash"],
            "bundle_sha256": result["metadata"]["bundle_sha256"],
        }

    def release_for_retention(self, id, value):
        if str(uuid.UUID(id)) != id or value["execution"]["job_id"] != id:
            raise ValueError("exact retention job required")
        retention = self.runtime.jobs.retention
        status = retention.status(id)
        if status.get("execution") != value["execution"]:
            raise ValueError("retention execution changed")
        if status.get("release") is None:
            status = retention.release(
                id, value["execution"], value["stopped_proof"], value["stopped_at"]
            )
        if status != {"execution": value["execution"], "release": value}:
            raise ValueError("retention release changed")
        return status

    def download_output(self, ref, artifact_id, receipt, *, deadline):
        self._deadline(max(deadline, self.clock() + 5))
        self._reference(ref, deadline)
        if (
            str(uuid.UUID(artifact_id)) != artifact_id
            or ref["job_id"] not in self.stopped
        ):
            raise ValueError("exact-job stopped proof required before output download")
        artifact = self.runtime.registry.artifact(artifact_id)
        metadata = artifact["metadata"]
        if (
            metadata.get("execution") != ref
            or metadata.get("direction") != "output"
            or artifact["state"] != "accepted"
            or metadata.get("stopped_proof_hash") != digest(self.stopped[ref["job_id"]])
            or not re.fullmatch(r"[a-f0-9]{64}", metadata.get("snapshot_hash", ""))
            or any(metadata.get(k) != v for k, v in receipt.items())
        ):
            raise ValueError("stopped output identity mismatch")
        data = self.runtime.registry.content(artifact_id, ref)
        validate_bundle(data, receipt)
        try:
            result = self.runtime.jobs.acknowledge_output(
                ref["job_id"], ref, artifact_id, receipt["bundle_sha256"]
            )
            if (
                result.get("execution") != ref
                or result.get("output_artifact_id") != artifact_id
                or result.get("workspace_returned") is not True
            ):
                raise ValueError("workspace return unconfirmed")
            self.retention_pending.pop(ref["job_id"], None)
        except Exception:
            self.retention_pending[ref["job_id"]] = ref
        return data

    def close(self):
        self.runtime.close()


class StageExecution:
    """Agent/verifier stage adapter using direct runner-owned Docker job calls.

    Reviewed executor profiles resolve image/policy IDs. Context is immutable
    input next to the exported task directory, not task-selectable Docker argv.
    """

    def __init__(
        self, client, ledger, candidates, policy, deployment_id, *, sleep=time.sleep
    ):
        self.client = client
        self.ledger = ledger
        self.candidates = candidates
        self.policy = policy
        if str(uuid.UUID(deployment_id)) != deployment_id:
            raise ValueError("canonical deployment identity required")
        self.deployment_id = deployment_id
        self.sleep = sleep

    def stopped_for(self, attempt):
        return [
            p
            for p in self.client.stopped.values()
            if p["execution"]["attempt_id"] == attempt
        ]

    def _wait(self, ref, original_deadline, stage_deadline, cancelled):
        remaining = stage_deadline - self.client.clock()
        monotonic_end = time.monotonic() + max(0, remaining)
        while (
            self.client.clock() < stage_deadline
            and time.monotonic() < monotonic_end
            and not cancelled()
        ):
            status = self.client.status(ref, deadline=original_deadline)
            if status["state"] == "stopped":
                return status
            if status["state"] == "unknown":
                raise UnknownExecution("executor job identity unresolved")
            self.sleep(min(0.1, max(0, stage_deadline - self.client.clock())))
        self.client.stop(
            ref,
            "cancellation" if cancelled() else "deadline",
            deadline=original_deadline,
        )
        cleanup_end = time.monotonic() + 5
        while time.monotonic() < cleanup_end:
            status = self.client.status(ref, deadline=original_deadline)
            if status["state"] == "stopped":
                return status
            self.sleep(0.1)
        raise UnknownExecution("executor cleanup is not proven")

    def _stage(
        self,
        attempt,
        stage,
        task_bundle,
        task_receipt,
        context,
        *,
        deadline,
        on_registered,
        cancelled,
    ):
        state = self.ledger.get(attempt)
        original_deadline = state["deadline"]
        deadline = min(deadline, original_deadline - 10)
        if cancelled() or deadline <= self.client.clock():
            raise ValueError("stage cancelled or expired before dispatch")
        # Output snapshots contain the complete task tree, including unchanged
        # source. Reject an impossible budget before registration or a model call.
        output_limit = self.policy.data["limits"]["output_bytes"]
        if task_receipt["byte_count"] >= output_limit:
            raise ValueError(
                "complete task snapshot exceeds output budget; review policy before dispatch"
            )
        generation = self.ledger.slot()["generation"]
        job = str(uuid.uuid4())
        artifact = str(uuid.uuid4())
        # The trusted executor consumes context.json from the accepted bundle and
        # checks this hash before mounting only task/ as the payload workspace.
        with tempfile.TemporaryDirectory(prefix="factory-stage-") as folder:
            root = Path(folder)
            import_bundle(task_bundle, task_receipt, root / "task")
            context = {
                **context,
                "version": 1,
                "attempt_id": attempt,
                "stage": stage,
                "stage_deadline": deadline,
                "attempt_deadline": original_deadline,
            }
            (root / "context.json").write_text(canonical(context))
            bundle, receipt = export_bundle(root)
        image = context["image"]
        profile = ("agent-" if stage == "agent" else "verifier-") + digest(
            {"policy": self.policy.policy_hash, "suite": context.get("suite_id")}
        )[:32]
        config = {
            "image_id": "image-" + digest(image)[:32],
            "policy_id": profile,
            "input_artifact_id": artifact,
            "workspace_id": str(uuid.uuid4()),
            "context_ref": digest(context),
        }
        ref = {
            "job_id": job,
            "deployment_id": self.deployment_id,
            "attempt_id": attempt,
            "generation": generation,
            "stage": stage,
            "configuration_hash": "",
        }
        ref["configuration_hash"] = configuration_hash(ref, config, original_deadline)
        on_registered(ref)
        self.client.upload_input(
            ref, artifact, bundle, receipt, deadline=original_deadline
        )
        self.client.register(ref, config, deadline=original_deadline)
        if cancelled():
            self.client.stop(ref, "cancellation", deadline=original_deadline)
        else:
            self.client.start(ref, deadline=original_deadline)
        status = self._wait(ref, original_deadline, deadline, cancelled)
        result = status.get("result")
        if (
            not isinstance(result, dict)
            or not isinstance(result.get("output_artifact_id"), str)
            or not isinstance(result.get("output_receipt"), dict)
        ):
            raise ValueError("stopped executor output registration unavailable")
        data = self.client.download_output(
            ref,
            result["output_artifact_id"],
            result["output_receipt"],
            deadline=original_deadline,
        )
        validate_bundle(data, result["output_receipt"])
        if ref["job_id"] in getattr(self.client, "retention_pending", {}):
            self.ledger.append_evidence(
                "execution",
                ref["job_id"],
                {"workspace_return_pending": True, "execution": ref},
            )
        return ref, status, result, data

    def run_agent(
        self,
        p,
        attempt,
        *,
        deadline,
        on_registered,
        cancelled,
        input_bundle,
        input_receipt,
    ):
        deadline = min(
            deadline, self.client.clock() + self.policy.data["limits"]["stage_timeout"]
        )
        context = {
            "image": self.policy.data["agent_image"],
            "policy_hash": self.policy.policy_hash,
            "approved_payload": p,
            "coding_model": {
                "model": "gpt-6.1-sol",
                "reasoning_effort": "low",
                "auth_mode": "chatgpt",
            },
        }
        ref, status, result, data = self._stage(
            attempt,
            "agent",
            input_bundle,
            input_receipt,
            context,
            deadline=deadline,
            on_registered=on_registered,
            cancelled=cancelled,
        )
        inspection = status.get("stopped_proof", {}).get("inspection", {})
        if inspection.get("exit_code") != 0 or inspection.get("oom_killed"):
            raise ValueError(
                "Coding agent failed before producing a reviewable result "
                f"(exit code {inspection.get('exit_code')}, "
                f"out of memory: {bool(inspection.get('oom_killed'))}). "
                "Inspect the retained task log for model or command errors."
            )
        with tempfile.TemporaryDirectory(prefix="factory-agent-output-") as folder:
            root = Path(folder) / "output"
            import_bundle(data, result["output_receipt"], root)
            bundle, receipt = export_bundle(root / "task")
            agent = strict_json((root / "report/agent-result.json").read_bytes())
        return {
            "result": agent,
            "execution": ref,
            "stopped_proof": status["stopped_proof"],
            "artifact_id": result["output_artifact_id"],
            "snapshot_hash": digest(result["output_receipt"]),
            "receipt": receipt,
            "bundle": bundle,
        }

    def execute_verification(
        self, candidate, suite, limits, *, deadline, on_registered
    ):
        bundle, receipt = self.candidates.export(candidate["candidate_sha"])
        if digest(receipt["manifest"]) != candidate["content_hash"]:
            raise ValueError("candidate export changed")
        context = {
            "image": suite["image"],
            "policy_hash": self.policy.policy_hash,
            "candidate_sha": candidate["candidate_sha"],
            "candidate_content_hash": candidate["content_hash"],
            "suite_id": suite["id"],
            "suite": suite,
            "limits": limits,
        }
        cancelled = lambda: bool(
            self.ledger.get(candidate["attempt_id"])["cancellation"]
        )
        ref, status, result, data = self._stage(
            candidate["attempt_id"],
            "verification",
            bundle,
            receipt,
            context,
            deadline=deadline,
            on_registered=on_registered,
            cancelled=cancelled,
        )
        with tempfile.TemporaryDirectory(prefix="factory-verifier-output-") as folder:
            root = Path(folder) / "output"
            import_bundle(data, result["output_receipt"], root)
            report_path = (
                root
                / "report"
                / (
                    "results.json"
                    if suite["adapter"] == "unittest-json"
                    else "results.xml"
                )
            )
            if report_path.is_symlink():
                raise ValueError("machine report symlink rejected")
            raw = report_path.read_bytes()
            after = export_bundle(root / "task")[1]["manifest"]
        receipt = result.get("suite_receipt")
        if not isinstance(receipt, dict):
            raise ValueError("trusted suite receipt missing")
        return {
            **receipt,
            "execution": ref,
            "stopped_proof": status["stopped_proof"],
            "report": raw,
            "source_before": candidate["content_hash"],
            "source_after": digest(after),
        }
