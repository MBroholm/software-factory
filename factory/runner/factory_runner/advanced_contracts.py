"""Strict shared wire contracts; no Engine transport or runtime authority."""

import json
from pathlib import Path
from jsonschema import Draft202012Validator

MAX_BODY = 256 * 1024
SCHEMAS = json.loads(Path(__file__).with_name("advanced-contracts.json").read_text())


def strict_json(raw):
    if len(raw.encode() if isinstance(raw, str) else raw) > MAX_BODY:
        raise ValueError("contract body too large")

    def pairs(items):
        result = {}
        for key, value in items:
            if key in result:
                raise ValueError("duplicate JSON key")
            result[key] = value
        return result

    def invalid(value):
        raise ValueError("nonfinite JSON value")

    return json.loads(raw, object_pairs_hook=pairs, parse_constant=invalid)


def validate(kind, value):
    try:
        if len(json.dumps(value, allow_nan=False).encode()) > MAX_BODY:
            raise ValueError("contract body too large")
        Draft202012Validator(
            SCHEMAS[kind], format_checker=Draft202012Validator.FORMAT_CHECKER
        ).validate(value)
        if kind == "attempt_phase":
            jobs = [r["job_id"] for r in value["executions"]]
            if len(set(jobs)) != len(jobs):
                raise ValueError("duplicate execution identity")
            identities = {
                (r["deployment_id"], r["attempt_id"], r["generation"])
                for r in value["executions"]
            }
            if len(identities) > 1:
                raise ValueError("cross-attempt execution identity")
            if value["phase"] in ("verified", "pushing") and not value["verification"]:
                raise ValueError("verification reference required")
        if kind == "stopped_proof" and value["backend"] == "docker-v1":
            normal = value["evidence_path"] == "normal"
            receipt = value[
                "supervisor_receipt" if normal else "executor_recovery_receipt"
            ]
            if any(
                receipt[k] != value["execution"][k]
                for k in ("job_id", "configuration_hash")
            ):
                raise ValueError("stopped receipt execution mismatch")
            if not normal and (
                receipt["container_id"] != value["container_id"]
                or receipt["inspection_hash"] != value["inspection"]["sha256"]
            ):
                raise ValueError("recovery receipt inspection mismatch")
    except Exception as exc:
        raise ValueError("invalid advanced " + kind + " contract") from exc
    return value
