"""Private bounded executor API. No general Engine, filesystem or admin proxy."""

import asyncio
import hmac
import os
from pathlib import Path
import tempfile
import time
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse, Response
from starlette.concurrency import run_in_threadpool
from .contracts import MAX_BODY, strict_json
from .identity import identifier
from .registry import Conflict, Held, Missing
from .task_files import MAX_BYTES


def create_app(registry, jobs, bearer, *, ready=None, package=None):
    if (
        not isinstance(bearer, str)
        or len(bearer) < 32
        or any(c.isspace() for c in bearer)
    ):
        raise ValueError("private bearer required")
    app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)

    class Boundary:
        def __init__(self, app):
            self.app = app

        async def __call__(self, scope, receive, send):
            if scope["type"] != "http":
                return await self.app(scope, receive, send)
            headers = scope.get("headers", [])
            auth = [v for k, v in headers if k == b"authorization"]
            if len(auth) != 1 or not hmac.compare_digest(
                auth[0], ("Bearer " + bearer).encode()
            ):
                return await JSONResponse({"error": "unauthorized"}, 401)(
                    scope, receive, send
                )
            content = (
                scope["method"] == "PUT"
                and scope["path"].startswith("/v1/artifacts/")
                and scope["path"].endswith("/content")
            )
            maximum = MAX_BYTES if content else MAX_BODY
            total = 0
            end = time.monotonic() + 30

            async def bounded():
                nonlocal total
                remaining = end - time.monotonic()
                if remaining <= 0:
                    raise ValueError("request deadline")
                message = await asyncio.wait_for(receive(), timeout=min(10, remaining))
                total += len(message.get("body", b""))
                if total > maximum:
                    raise ValueError("request body ceiling")
                return message

            try:
                await self.app(scope, bounded, send)
            except (asyncio.TimeoutError, ValueError):
                return await JSONResponse({"error": "invalid bounded request"}, 422)(
                    scope, receive, send
                )

    app.add_middleware(Boundary)

    @app.exception_handler(ValueError)
    async def invalid(request, error):
        return JSONResponse({"error": "invalid executor contract"}, 422)

    @app.exception_handler(Conflict)
    async def conflict(request, error):
        return JSONResponse({"error": "immutable identity conflict"}, 409)

    @app.exception_handler(Held)
    async def held(request, error):
        return JSONResponse({"error": "execution held"}, 409)

    @app.exception_handler(Missing)
    async def missing(request, error):
        return JSONResponse({"error": "unknown identity"}, 404)

    async def body(request, keys):
        value = strict_json(await request.body())
        if not isinstance(value, dict) or set(value) != set(keys):
            raise ValueError("exact fields required")
        return value

    def public(job):
        keys = (
            "execution",
            "state",
            "container_id",
            "stopped_proof",
            "result",
            "deadline",
            "hold_reason",
            "output_hold",
            "not_started_proof",
        )
        return {k: job[k] for k in keys if k in job}

    def admission():
        if ready is None or not ready() or registry.unresolved():
            raise Held("admission unavailable")

    @app.get("/v1/health")
    def health():
        available = ready is not None and bool(ready()) and not registry.unresolved()
        return JSONResponse(
            {
                "alive": True,
                "ready": available,
                "deployment_id": registry.deployment_id,
                "daemon_id": registry.daemon_id,
                "daemon_session": registry.daemon_session,
            },
            200 if available else 503,
        )

    @app.get("/v1/recovery")
    def recovery():
        # Independent of admission: verify the current bounded inventory, but
        # never create/start/stop a job or expose task data/credentials here.
        observed = jobs.reconcile_all()
        known = registry.all()
        verified = observed.get("ready") is True
        stopped = all(
            (j["state"] == "not_started" and bool(j.get("not_started_proof")))
            or (
                j["state"] == "stopped"
                and (j.get("stopped_proof") or {}).get("descendants_terminated") is True
                and not j.get("output_hold")
            )
            for j in known
        )
        return {
            "deployment_id": registry.deployment_id,
            "daemon_id": registry.daemon_id,
            "daemon_session": registry.daemon_session,
            "inventory_verified": verified,
            "quiescent": bool(verified and stopped),
            "known_job_count": len(known),
        }

    @app.get("/v1/readiness")
    def readiness():
        admission()
        if package is None:
            raise Held("reviewed execution package unavailable")
        return {
            "deployment_id": registry.deployment_id,
            "ready": True,
            "package": package(),
        }

    @app.put("/v1/jobs/{id}")
    async def register(id, request: Request):
        identifier(id)
        value = await body(
            request, ("contract_version", "execution", "configuration", "deadline")
        )
        if (
            not isinstance(value["execution"], dict)
            or value["execution"].get("job_id") != id
        ):
            raise ValueError("path identity mismatch")
        # Existing identity readback remains available while admission is blocked.
        try:
            old = await run_in_threadpool(registry.get, id)
        except Missing:
            old = None
        if old is None:
            admission()
        return public(await run_in_threadpool(registry.register, value))

    @app.post("/v1/jobs/{id}/start")
    async def start(id, request: Request):
        identifier(id)
        value = await body(request, ("configuration_hash",))
        existing = await run_in_threadpool(registry.get, id)
        if not existing["launch_claimed"]:
            admission()
        return public(
            await run_in_threadpool(jobs.start, id, value["configuration_hash"])
        )

    @app.get("/v1/jobs/{id}")
    def status(id):
        identifier(id)
        return public(jobs.observe(id))

    @app.post("/v1/jobs/{id}/stop")
    async def stop(id, request: Request):
        identifier(id)
        value = await body(request, ("execution", "reason"))
        return public(
            await run_in_threadpool(jobs.stop, id, value["execution"], value["reason"])
        )

    @app.post("/v1/jobs/{id}/acknowledge-output")
    async def acknowledge_output(id,request:Request):
        identifier(id)
        value=await body(request,("execution","output_artifact_id","bundle_sha256"))
        return await run_in_threadpool(jobs.acknowledge_output,id,value['execution'],value['output_artifact_id'],value['bundle_sha256'])

    @app.get("/v1/jobs/{id}/retention")
    def retention_status(id):
        identifier(id)
        return jobs.retention.status(id)

    @app.put("/v1/jobs/{id}/retention")
    async def release_for_retention(id, request: Request):
        identifier(id)
        value = await body(request, ("execution", "stopped_proof", "stopped_at"))
        return await run_in_threadpool(jobs.retention.release, id, value['execution'], value['stopped_proof'], value['stopped_at'])

    @app.put("/v1/artifacts/{id}")
    async def register_artifact(id, request: Request):
        identifier(id)
        value = strict_json(await request.body())
        if not isinstance(value, dict) or value.get("artifact_id") != id:
            raise ValueError("path identity mismatch")
        result = await run_in_threadpool(registry.register_artifact, value)
        return {
            "registration_hash": result["registration_hash"],
            "state": result["state"],
        }

    @app.put("/v1/artifacts/{id}/content")
    async def upload(id, request: Request):
        identifier(id)
        artifact = await run_in_threadpool(registry.artifact, id)
        fd, name = tempfile.mkstemp(dir=registry.artifacts, prefix=".receive-")
        try:
            total = 0
            with os.fdopen(fd, "wb") as target:
                async for chunk in request.stream():
                    total += len(chunk)
                    if total > artifact["metadata"]["byte_count"]:
                        raise ValueError("declared size exceeded")
                    target.write(chunk)

            def accept():
                with open(name, "rb") as source:
                    return registry.accept_input(
                        id, iter(lambda: source.read(65536), b"")
                    )

            result = await run_in_threadpool(accept)
            return {
                "registration_hash": result["registration_hash"],
                "state": result["state"],
                "bundle_sha256": result["metadata"]["bundle_sha256"],
            }
        finally:
            Path(name).unlink(missing_ok=True)

    @app.get("/v1/artifacts/{id}")
    def artifact(id):
        identifier(id)
        value = registry.artifact(id)
        return {**value["metadata"], "state": value["state"]}

    @app.get("/v1/artifacts/{id}/content")
    def download(id):
        identifier(id)
        return Response(registry.content(id), media_type="application/octet-stream")

    return app
