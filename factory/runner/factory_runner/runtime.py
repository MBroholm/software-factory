"""Container CLI. Recovery health is independent of task admission."""

import http.client
import json
from .config import Config, preflight, secret
from .ledger import Ledger
from .execution import LocalExecution
from .lifecycle import pause, inspect, shutdown


def main(args):
    config = Config.load(args.config)
    if args.command == "health":
        connection = http.client.HTTPConnection("127.0.0.1", 8787, timeout=2)
        try:
            connection.request(
                "GET",
                "/v2/health",
                headers={
                    "Authorization": "Bearer "
                    + secret(config.credentials["orchestrator_bearer"])
                },
            )
            response = connection.getresponse()
            raw = response.read(4097)
            value = json.loads(raw) if len(raw) <= 4096 else {}
            return (
                0
                if response.status in (200, 503)
                and value.get("protocol_version") == 2
                and value.get("alive") is True
                else 1
            )
        finally:
            connection.close()
    if config.paths["ledger"].exists():
        from .state_validation import validate_database

        validate_database(config.paths["ledger"])
    ledger = Ledger(config.paths["ledger"])
    if config.ownership_file is not None:
        from .state_fence import attach

        attach(ledger, config)
    if args.command == "pause":
        pause(ledger)
        print(json.dumps(inspect(ledger)))
        return 0
    if args.command == "inspect":
        print(json.dumps(inspect(ledger)))
        return 0
    if args.command == "serve":
        return serve(config)
    client = LocalExecution.from_config(config.execution_config)
    try:
        return maintain(args, config, ledger, client)
    finally:
        client.close()


def maintain(args, config, ledger, client):
    if args.command == "resume":
        from pathlib import Path
        from .config import private
        from .contracts import strict_json
        from .ownership import accept_deployment, resume_deployment

        pause(ledger)
        if not args.owner_record or not 1 <= len(args.owner_record.strip()) <= 512:
            raise ValueError("explicit bounded owner resume record required")
        if args.deployment_proof:
            path = Path(args.deployment_proof)
            if (
                not path.is_absolute()
                or any(p.is_symlink() for p in (path, *path.parents))
                or any(
                    path.is_relative_to(config.paths[k])
                    for k in ("work", "checkout", "candidates", "verification")
                )
            ):
                raise ValueError(
                    "deployment proof must be a protected owner file outside task/candidate storage"
                )
            private(path)
            if path.stat().st_size > 16384:
                raise ValueError("bounded deployment proof required")
            accept_deployment(
                ledger, config, strict_json(path.read_bytes()), args.owner_record
            )
        report = preflight(config, ledger, client, for_resume=True)
        if not report["ok"]:
            print(json.dumps(report))
            return 1
        resume_deployment(
            ledger, config, report["executor_package_hash"], args.owner_record
        )
        print(json.dumps(inspect(ledger)))
        return 0
    if args.command == "preflight":
        report = preflight(config, ledger, client)
        print(json.dumps(report))
        return 0 if report["ok"] else 1
    if args.command == "drain":
        from .services import DockerServices
        from .reconciler import Reconciler

        pause(ledger)
        Reconciler(ledger, DockerServices(ledger, client)).reconcile()
        print(json.dumps(inspect(ledger)))
        return 0
    raise ValueError("unsupported factory command; admission remains paused")


def serve(config):
    from .worker import Runner

    runner = Runner(config)
    import uvicorn

    class Server(uvicorn.Server):
        def handle_exit(self, sig, frame):
            pause(runner.ledger)
            return super().handle_exit(sig, frame)

    try:
        runner.reconciler.reconcile()
        runner.retention.start()
        Server(
            uvicorn.Config(
                runner.app,
                host="0.0.0.0",
                port=8787,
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
        try:
            shutdown(runner)
        finally:
            try:
                runner.client.runtime.shutdown()
            finally:
                runner.close(timeout=0)
    return 0
