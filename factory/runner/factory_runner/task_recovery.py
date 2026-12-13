"""Protected owner CLI for explicit existing recovery cases, not a task API."""
import json
import sys

from factory.setup.task_recovery import arguments, MAX_METADATA


def run(args, metadata):
    from .config import Config, preflight
    from .ledger import Ledger
    from .state_validation import validate_database
    from .state_fence import attach
    from .execution import LocalExecution
    from .github_broker import Broker, GitHubTransport
    from .broker_policy import BrokerPolicy
    from .failure_recovery import recover_not_started, recover_failure_publication

    config = Config.load('/run/factory/runner.toml')
    path = config.paths['ledger']
    if not path.is_file():
        from .ledger import Conflict
        raise Conflict('Retained ledger required; recovery never initializes missing history')
    validate_database(path)
    ledger = Ledger(path); attach(ledger, config)
    policy = BrokerPolicy(ledger, config.repository, config.owner_id,
                          GitHubTransport(config.repository, config.credentials['github_orchestrator']))
    if args.kind == 'refinement-lease':
        # Lease retirement neither launches code nor publishes GitHub effects.
        # Preserve its original gates without creating an executor or requiring
        # coding readiness that is unrelated to these ledger-only writes.
        from .refinement_recovery import recover_refinement_lease
        return recover_refinement_lease(policy, metadata, args.issue,
                                        args.previous_execution, args.failed_execution,
                                        args.owner_record, args.apply)
    client = LocalExecution.from_config(config.execution_config)
    try:
        def ready(): return preflight(config, ledger, client, allow_occupied=True)['ok']
        if not ready():
            from .ledger import Conflict
            raise Conflict('Current accepted deployment and executor package readiness required')
        broker = Broker(ledger, config.repository, config.owner_id, policy.transport,
                        authorize=policy, write_ready=ready)
        if args.kind == 'not-started':
            return recover_not_started(ledger, client, policy, broker, metadata,
                                       args.attempt, args.owner_record, args.apply)
        return recover_failure_publication(ledger, client, policy, broker, metadata,
                                           args.attempt, args.execution, args.owner_record, args.apply)
    finally:
        client.close()


def main(argv=None):
    args = arguments(argv)
    from .ledger import Conflict, Missing
    from .github_broker import Forbidden
    try:
        raw = sys.stdin.buffer.read(MAX_METADATA + 1)
        if len(raw) > MAX_METADATA: raise Conflict('Bounded n8n snapshot required')
        metadata = json.loads(raw)
        if not isinstance(metadata, dict): raise Conflict('Owner n8n snapshot required')
        print(json.dumps(run(args, metadata)))
    except (Conflict, Forbidden) as error:
        raise SystemExit('Task recovery stopped: ' + str(error)[:512]) from None
    except Missing:
        raise SystemExit('Task recovery stopped: original attempt is unknown; inspect retained identities.') from None
    except Exception as error:
        # The host needs only refusal/failure status. Keep private exceptions out
        # of Docker stderr; original durable effects remain available to inspect.
        raise SystemExit('Task recovery stopped (' + type(error).__name__ + '); effects may have been issued; inspect original records and package readiness before retrying.') from None


if __name__ == '__main__':
    main()
