# Factory runner

Runner serves the authenticated orchestration API, owns the durable singleton
slot, and independently checks approvals, source identity and publication effects.
It directly manages Docker jobs for coding/offline verification, using separate scoped GitHub roles
for orchestration and Git transport. Task code runs in separate agent/verifier containers, never in the trusted runner process.

The supported deployment is root `compose.yml`. See
[single-file setup](../../docs/compose-setup.md), [owner setup](../../docs/real-repository-setup.md)
and [operations](../../docs/operations.md). For routine owner maintenance use the
host commands `python3 factory/scripts/manage.py pause`, `resume` and
`resume --apply`. Pause manages both workflow scheduling and runner admission;
resume preview lists current saved versions; apply publishes them for the subset
that was active before pause. Imports remain manual and inactive workflows stay
inactive. `pause --plan` previews. This current-saved contract was adopted on
2026-12-14; see the operations guide for dated adoption evidence.

Host `manage.py inspect` combines read-only retained ledger/job snapshots with
service, n8n and pause-receipt diagnostics, including when this container is stopped.
Use `inspect --json` for structured details; unknown sources are not readiness.

The following container CLI is for internal diagnostics/recovery. Its low-level
pause affects runner admission only; it is not the regular owner pause:

```sh
python -m factory_runner inspect --config /run/factory/runner.toml
python -m factory_runner pause --config /run/factory/runner.toml
python -m factory_runner drain --config /run/factory/runner.toml
python -m factory_runner preflight --config /run/factory/runner.toml
```

Run these inside the reviewed runner container. Startup remains paused; HTTP
health does not imply task admission. Resume requires the owner's bounded record,
accepted exact package and readiness. Initial acceptance additionally requires a
protected `--deployment-proof` file. No command grants task approval, imports
workflows, resets the n8n guard or merges a PR.

Persist runner state, private deployment ownership and retained output metadata.
Released raw bundles/logs have a seven-day retention period; history and Git
candidates persist. Local release notifications allow the runner's job module to clean up exact stopped jobs.
The combined runner now owns both Engine access and GitHub custody.

`GET /v2/policy` returns authenticated repository/owner/protocol/policy metadata.
Reserve reads it before freezing a new attempt; the reservation API still rejects
stale or conflicting policies. Runtime-only updates need no workflow reimport.
The `ownership_file` holds canonical deployment/nonce UUIDs; sibling history and
lock files prevent concurrent ownership and stale-history reuse. Completed jobs
remain recorded after stopped workspace reuse. Only current ledger format is
writable; older/partial schemas are refused without migration. Physical SQL table
identifiers remain stable for current task history.

## Development checks

Run `python3 factory/tests/run.py` from a dependency-equipped environment to run
all offline factory and product checks, regardless of changed paths. See
[the test guide](../tests/README.md) for included suites, prerequisites, report
options and the separate native/deployment probes. The runner dispatches this
same suite in the isolated verifier; task tests never run in the runner itself.


Owner failed-task recovery is packaged in `failure_recovery.py` with the protected
`python -m factory_runner.task_recovery` entry. The host launcher reads n8n metadata
and sends JSON through stdin; it cannot select a config path or upload recovery
code. The two existing proof validators share the existing failure planner and
publisher. Use the [targeted recovery guide](../../docs/operations.md#targeted-failed-task-recovery),
not this internal module as a general retry API. The module was adopted and its
installed source hashes checked on 2026-12-13; no live task recovery was exercised.
Future adoption on an older deployment requires the normal rebuild/qualification,
not workflow import or store migration. See [adoption evidence](../../evidence/packaged-task-recovery-adoption.json).

Refinement lease retirement now shares that installed entry as `refinement-lease`,
with its original validator in `refinement_recovery.py`. It validates retained
history, reads GitHub source and retires only an old unpublished ledger lease;
it never clears the n8n busy row. It does not construct an executor or require
coding native readiness. The host checks both exact failed executions belong to
Refine. This third case was adopted on 2026-12-13 with installed-source readback;
see [adoption evidence](../../evidence/packaged-refinement-recovery-adoption.json).
No live lease recovery was exercised.
