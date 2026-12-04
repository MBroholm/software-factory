"""Single-process executor service with paused startup and recovery reads."""

import argparse
import fcntl
import http.client
import json
import os
from pathlib import Path
import threading
from .runtime import Runtime, load_config
from .storage import private_json


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", default="/run/factory/executor.json")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--health-check", action="store_true")
    mode.add_argument("--refresh-readiness", action="store_true")
    mode.add_argument("--readiness-plan", action="store_true")
    mode.add_argument("--begin-native-probes", action="store_true")
    mode.add_argument("--collect-native-verifier")
    mode.add_argument("--collect-native-model")
    mode.add_argument("--collect-native-agent-network")
    mode.add_argument("--seal-native-probes", action="store_true")
    mode.add_argument("--qualify-readiness", action="store_true")
    args = parser.parse_args()
    config = load_config(args.config, resolve_gateway_identity=not args.health_check)
    if args.readiness_plan:
        from .preflight import CHECKS, package_identity

        if "preflight_receipt_root" not in config:
            raise ValueError("native receipt root must be configured")
        print(
            json.dumps(
                {
                    "package_hash": package_identity(config),
                    "boot_id": Path("/proc/sys/kernel/random/boot_id")
                    .read_text()
                    .strip(),
                    "required_native_checks": sorted(CHECKS),
                    "target_verified": False,
                    "admission_opened": False,
                }
            )
        )
        return 0
    if args.health_check:
        bearer = private_json(config["bearer_file"])["bearer"]
        connection = http.client.HTTPConnection("127.0.0.1", 8788, timeout=2)
        try:
            connection.request(
                "GET", "/v1/health", headers={"Authorization": "Bearer " + bearer}
            )
            response = connection.getresponse()
            raw = response.read(4097)
            return (
                0
                if response.status in (200, 503)
                and len(raw) <= 4096
                and json.loads(raw).get("alive") is True
                else 1
            )
        finally:
            connection.close()
    if any(k.startswith(("GITHUB_", "GH_", "OPENAI_API_KEY")) for k in os.environ):
        raise ValueError("unexpected executor credentials")
    root = Path(config["state_root"])
    root.mkdir(mode=0o700, parents=True, exist_ok=True)
    fd = os.open(root / ".service.lock", os.O_CREAT | os.O_RDWR | os.O_NOFOLLOW, 0o600)
    import stat

    lock = os.fstat(fd)
    if (
        not stat.S_ISREG(lock.st_mode)
        or lock.st_uid != os.getuid()
        or lock.st_mode & 0o077
    ):
        os.close(fd)
        raise ValueError("private executor service lock required")
    fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
    maintenance = bool(
        args.refresh_readiness
        or args.qualify_readiness
        or args.begin_native_probes
        or args.collect_native_verifier
        or args.collect_native_model
        or args.collect_native_agent_network
        or args.seal_native_probes
    )
    runtime = None
    stop = threading.Event()
    thread = None
    retention_thread = None
    try:
        runtime = Runtime(config)
        if args.qualify_readiness:
            from .readiness import qualify
            print(json.dumps({'qualified':True,'qualification':qualify(runtime),'admission_opened':False}))
            return 0
        if (
            args.begin_native_probes
            or args.collect_native_verifier
            or args.collect_native_model
            or args.collect_native_agent_network
            or args.seal_native_probes
        ):
            if config["admission_enabled"]:
                raise ValueError(
                    "native collection requires disabled ordinary admission"
                )
            from .native_issuer import NativeReceiptIssuer

            runtime.jobs.reconcile_all()
            issuer = NativeReceiptIssuer(runtime, resume=not args.begin_native_probes)
            if (
                args.collect_native_verifier
                or args.collect_native_model
                or args.collect_native_agent_network
            ):
                checks = (
                    issuer.verifier(args.collect_native_verifier)
                    if args.collect_native_verifier
                    else issuer.model(args.collect_native_model)
                    if args.collect_native_model
                    else issuer.agent_network(args.collect_native_agent_network)
                )
                print(
                    json.dumps(
                        {
                            "collection_id": issuer.id,
                            "issued_checks": checks,
                            "admission_opened": False,
                        }
                    )
                )
            elif args.seal_native_probes:
                evidence = issuer.complete()
                print(
                    json.dumps(
                        {
                            "collection_id": issuer.id,
                            "readiness_evidence_produced": True,
                            "expires_at": evidence["expires_at"],
                        }
                    )
                )
            else:
                print(
                    json.dumps(
                        {
                            "collection_id": issuer.id,
                            "collection_started": True,
                            "admission_opened": False,
                        }
                    )
                )
            return 0
        if args.refresh_readiness:
            from .readiness import ReadinessProducer

            producer = ReadinessProducer(config, runtime.engine)
            runtime.jobs.reconcile_all()
            evidence = producer.refresh()
            print(
                json.dumps(
                    {
                        "ready_evidence_produced": True,
                        "package_hash": evidence["package_hash"],
                        "expires_at": evidence["expires_at"],
                    }
                )
            )
            return 0

        def reconcile():
            while not stop.is_set():
                runtime.jobs.reconcile_all()
                stop.wait(2)

        thread = threading.Thread(target=reconcile, daemon=True)
        thread.start()
        def retain():
            import logging
            while not stop.is_set():
                try: runtime.jobs.retention.sweep(limit=4, stop=stop)
                except Exception as error:
                    logging.getLogger(__name__).warning('Retention sweep deferred (%s)', type(error).__name__)
                stop.wait(2)
        retention_thread = threading.Thread(target=retain, name="factory-retention", daemon=True)
        retention_thread.start()
        import uvicorn

        class Server(uvicorn.Server):
            def handle_exit(self, sig, frame):
                runtime.config["admission_enabled"] = False
                return super().handle_exit(sig, frame)

        Server(
            uvicorn.Config(
                runtime.app,
                host="0.0.0.0",
                port=8788,
                workers=1,
                access_log=False,
                log_level="warning",
                proxy_headers=False,
                server_header=False,
                timeout_keep_alive=2,
                timeout_graceful_shutdown=2,
                limit_concurrency=16,
            )
        ).run()
    finally:
        stop.set()
        if thread:
            thread.join(timeout=2)
        if retention_thread:
            retention_thread.join(timeout=2)
        if runtime:
            try:
                if not maintenance:
                    runtime.shutdown()
            finally:
                runtime.close()
        os.close(fd)
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception:
        raise SystemExit("Executor startup/health failed")
