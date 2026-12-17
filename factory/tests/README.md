# Factory regression tests

Run all repeatable offline checks, regardless of which files changed:

```sh
python3 factory/tests/run.py
```

Use a Python environment containing the locked dependencies in
`factory/runner/requirements.lock`, plus Git, Node and Docker CLI with Compose.
Docker CLI is used only for offline `compose config` rendering: no Engine or
socket is required. No credentials, model requests or GitHub calls are needed.
The task verifier image provides these tools; do not install them in the runner
container to execute task tests there.

Optional machine-readable reports (new paths only):

```sh
python3 factory/tests/run.py --report /tmp/regression.json --summary /tmp/regression-summary.json
```

The command exits nonzero if any required group fails, times out, is missing or
discovers no tests. It continues through remaining groups so the summary records
all failures. Python suites run in separate processes to avoid module-name
collisions. Its implementation is `factory/verification/regression.py`, also
installed in the verifier image; the public entry point is this folder's `run.py`.
The verifier's source build now installs just its supervisor, harness and regression
entry rather than the trusted runner/setup code. It retains Git, Node, locked
Python dependencies and Docker CLI/Compose; test code is read from the mounted
checkout. Installed-entry regression and supervised-container probes validate this
image before the normal native qualification/adoption step.

## What runs every time

JavaScript product tests must register named cases using `node:test` and use
`.test.js`, `.test.cjs` or `.test.mjs` filenames under `product/`. The verifier
runs one Node test process with file isolation disabled inside its existing
offline container. Node's JUnit output is converted to the same test-event report
as Python results; both product suites run when both are present. Failed,
skipped, empty, missing/malformed reports and unsuccessful processes cannot
certify a passing Node product suite. No package install, npm script or network
access is introduced. Test-file symlinks are refused.

The optional `product.no-tests-available` skip applies only when neither
supported Python nor Node tests are found. Existing JavaScript test-file edits
and deletions are included in the default Flagged warning paths. Adding tests
does not itself trigger the existing-test warning. Passing game logic tests is
not a browser/UI acceptance check; owner QA remains required.

For native reboot-recovery testing, use only a separately provisioned test pool
whose deployment UUID appears in `/var/lib/factory-isolated-quota-<UUID>`.
After the owner mounts that pool's existing backing file, run:

```sh
python3 factory/tests/host/probe_recovery.py --deployment <UUID>
```

This opt-in probe never mounts or provisions storage. It checks the original
loop-backed filesystem, refuses occupied/changed slots or running test jobs,
exercises device-only recovery with real EDQUOT proofs when devices changed,
then repeats to verify a no-op. It cannot select operational storage. Default
regression tests use temporary directories and fake kernel replies instead.

| Group | Location | Execution |
|---|---|---|
| Runner | `factory/runner/tests/test*.py` | Structured unittest discovery |
| Executor | `factory/executor/tests/test*.py` | Structured unittest discovery |
| Gateway | `factory/gateway/tests/test*.py` | Structured unittest discovery |
| Product | `product/tests/test*.py` and `product/**/*.test.js`, `.test.cjs`, `.test.mjs`, when present | Python unittest and named Node test results |
| Compose configuration | `integration/check-compose.py` | Offline CLI render/boundary checks |
| Four workflow generators | `factory/scripts/build-*.cjs --check` | Source/export consistency |
| Refinement scenarios | `check-refinement.cjs` | Synthetic Node scenarios |
| Mapper CLI and mappings | `check-setup-mapping.cjs`, `integration/check-mapping.cjs` | Synthetic Node checks |
| Workflow requests/isolation | `integration/check-workflows.cjs`, `integration/check-isolated-boundary.cjs` | Synthetic Node checks |
| Publication/collector | `integration/check-publication.cjs`, `integration/check-collector-journey.cjs` | Fake transports and temporary SQLite/Git |

If neither supported Python nor Node product tests are present, this is reported as
`product.no-tests-available`, the only allowed skip in the repository policy.
It does not bypass the required factory suites. Zero discovered tests in a
required factory directory fails the run. A present failing or broken
product test suite fails verification. Changing/deleting existing tests or
`.github/` files remains flagged for human review, including intentional removal
of the product tests. Passing regression checks is not proof that every task
acceptance criterion is satisfied; owner QA remains required.

## Ledger device recovery checks

`runner/tests/test_ledger_device_recovery.py` uses real temporary SQLite stores,
file locks and a protected-config CLI subprocess. Prior-boot device numbers are
simulated in fixture receipts, not by remounting operational storage. It checks
read-only planning, audited device-only acceptance, repeat/no-op behavior,
paused restart prerequisites, copy/rewind and ownership refusals, active leases,
plan/audit races and interrupted acceptance. Existing state-fence/ownership tests
still cover ordinary history transfer and anti-rewind behavior.

`executor/tests/test_recovery.py` checks orchestration with fake Docker/mount
commands: a rejected plan never stops services; rejected apply never restarts
services; the original mount/quota checks remain. No test approves a task,
publishes a workflow or operates against the live deployment. The real container
run validates Python/CLI execution and OS locks, not a manufactured reboot.

## Packaged failed-task recovery checks

`runner/tests/test_not_started_recovery.py` and
`runner/tests/test_failure_publication_recovery.py` now import the packaged
validators directly. Their existing real SQLite/source-verifier/broker-policy
fixtures retain no-create proof, stopped-output, prior-intent, changed-source,
lost-ack and single-publication/refusal checks. The four moved functions were
compared against their previous script ASTs; only validator names changed.

`runner/tests/test_task_recovery_cli.py` checks explicit kinds, canonical IDs,
owner records, data-only JSON stdin, no `python -c`/source fallback, exact failed
Collect selection, bounded metadata, missing package/missing ledger refusal,
protected config, readiness-before-dispatch and client cleanup. No live GitHub
writes are made by these fixtures. An isolated review image verifies the actual
installed module/help and source fingerprints; full offline regression results
are recorded separately from operational adoption in
[recovery packaging evidence](../../evidence/packaged-task-recovery.json).

## Owner inspection checks

`runner/tests/test_inspection.py` uses real temporary ledger/registry databases
and private receipts, with fake read-only Docker/n8n projections. It verifies
unchanged retained bytes/mtimes and SQL write refusal, stopped services, unbound
initial setup, missing/busy/symlink/unsupported/foreign sources, held tasks,
unknown effects and issue leases, orphan/descendant/output uncertainty, stale guard
context, queue truncation, latest poll failure/success and publication mismatch.
Raw error payloads and private task/response contents must not appear in reports.
The owner dispatcher test ensures `inspect --json` reaches the host diagnostic
script, while low-level runtime inspect stays unchanged.

The complete runner suite passed 253 tests during this increment. That final suite includes 18 inspection checks, with malformed-receipt/inventory
isolation and concise metadata failure handling. The live read-only owner command separately
read all six sources without findings. No operational service was stopped to
manufacture a failure; stopped-service behavior is isolated fixture evidence.
See [inspection evidence](../../evidence/owner-inspection.json).

## Scheduling maintenance checks

`runner/tests/test_maintenance.py` covers plans, atomic idle pause/rollback,
original version/inactive-set restoration, drain timeouts, held guards, API
refusals, lost acknowledgements, unknown-write refusal, graph changes and partial
restoration cleanup. It also checks regular pause's applying default and read-only
preview, regular/legacy resume routing, direct internal validation without
recursive dispatch, and initial adoption without a receipt/API key. Twenty
checks passed for the 2026-12-13 increment; the independently exercised regular
command cycle is recorded in [its evidence](../../evidence/regular-pause-resume.json).
The loopback HTTP test verifies private-key handling, no
proxy forwarding and no redirect credential forwarding.

`integration/probe-maintenance-api.py` is an explicit isolated n8n probe, not an
automatic regression group. It refuses an unlabelled/operational container,
non-internal networks, operational settings volumes or incorrect port bindings.
It creates inert fixture webhooks and scoped synthetic credentials, tests a
published version with a newer unpublished draft, restores the exact set, then
leaves fixture workflows unpublished. Runner/qualification and free-guard inputs
are synthetic in this probe; the n8n publication API is real. Rootless internal
networks use docker-exec loopback HTTP transport instead of a host-published port.
Operational trial evidence is separate.

## Files that are not independent test commands

Fixtures (`task-fixture.cjs`, `broker-fixtures.cjs`, `fixtures/`), API bridges,
fake services, report parsers and artifact builders support the above checks.
Do not execute every file in this directory. New Python tests are discovered in
the listed suite directories. Add independent Node checks to `NODE_CHECKS` in
`factory/verification/regression.py`; do not add another wrapper that reruns a
whole Python suite.

Existing `check-contracts`, `check-broker`, `check-executor`, `check-gateway` and
`check-verification` wrappers are targeted development entry points. Their covered
suites already run above, so the aggregate command does not run them twice.
`check-workflow-mapping.cjs` is likewise a compatibility wrapper for mapping.

## Separate native/deployment checks

`probe-*.py`, `batch-isolation.py`, `check-images.py`,
`check-live-credentials.py` and operational qualification/maintenance scripts need
explicitly identified isolated Docker resources and sometimes provider credentials.
They are not ordinary regression tests and must never run automatically against
the operational instance. The installed-n8n expression/wait checks
(`check-*-native*.cjs`) also require the pinned n8n runtime and synthetic fixture
inputs; run them separately when that integration changes. Before
`probe-workflow-vm.py`, explicitly generate its saved synthetic fixtures with
`node factory/tests/integration/check-workflows.cjs --native-fixtures`. The default
workflow check uses temporary files and leaves the source checkout unchanged.

The closed verifier has no Engine socket, host credentials or provider/network
access. Existing job limits and stopped-output verification continue to apply.

## Compose builds and task verification

Compose builds the generic verifier alongside the runtime services. It inherits
the locked Python dependencies, Node, Git and offline Docker/Compose CLI tooling;
it never receives an Engine socket or credentials in a task job. There is no
separate source-image release build script anymore. See [the setup guide](../../docs/compose-setup.md).

The volume-based design is a clean-install change. It does not migrate the old
host-configured deployment. Current n8n settings, keys and ledger history are
preserved on future `docker compose up -d --build` operations. Exact-package
native qualification remains required. Initial workflow import/publication stays
manual; routine pause/resume restores only previously published versions without
reimport. Intentional graph changes still need owner review and manual adoption.
The target repository must contain the test suite/source changes before an
ordinary task can run them; local image builds do not merge source into GitHub.

Host quota-tool compatibility is checked separately from task-container regression:

```bash
python3 factory/tests/host/test_quota_tools.py
```

This checks the host's installed `losetup` without mounting or modifying storage.
The offline verifier does not provision host storage; quota planning and ownership
unit tests remain in its mandatory executor suite.

Retention checks live in `factory/runner/tests/test_retention.py`; they use
synthetic SQLite records and temporary payloads. They verify age filtering,
released/stopped/returned ownership, question and native-job exclusion, refusal
of active work or unresolved writes, exact stopped container identity, symlink
and hardlink rejection, and interrupted/repeated cleanup. Executor storage tests
also check that expired artifact downloads are explicitly reported as missing.
No test deletes real deployment storage.

Automatic-retention coverage is in runner `test_automatic_retention.py` and executor
`test_job_retention.py`. Synthetic stores exercise release notification, authenticated
API receipts, lost acknowledgement readback, prompt container removal, seven-day
expiry, restart recovery, and refusal of held/live/foreign/uncertain jobs. Engine
deletes are fake; no test prunes live Docker storage or changes real workflows.

## Collect polling and guard regression

`integration/check-collector-journey.cjs` exercises the generated graph with a
real temporary SQLite/API fixture and fake GitHub transport. Running/uncertain
result polls must skip comments/PR history and keep the task reservation, even
with a held refinement row. Collect never reads or changes that row. Closed issues reach cancellation first. Invalid target
reads, lost acknowledgements and removed Flagged labels must not bypass runner
publication checks or task-slot ownership.
`check-refinement.cjs` also refines an Ideas issue while another issue is Building.
These are fixtures, not a genuine simultaneous operational build/refinement run.

`integration/check-workflows.cjs --native-fixtures` includes every combined
Collect closure branch with open/closed, failed-status, wrong-issue/owner and null
read cases. `integration/probe-workflow-vm.py` runs those in disposable offline
n8n containers. The native checker exercises strict If execution for invalid
values: throwing inside an expression is insufficient because the VM may return
undefined and route false. Preserve explicit invalid-type refusal and native
coverage when changing these combined gates.

The structural/mapping checks require zero Data Table nodes in Reserve, Collect
and Track, and retain them in Refine. Runner tests cover competing task
reservations, distinct poll request IDs for the same logical write, issue-scoped
ownership and failure-publication recovery tied to the configured Collect ID.
Publication fixtures ensure Track refuses an unreleased or partially confirmed
Collect result. These replace the old global table interlock's responsibilities;
they do not grant permission to replay unknown writes.

## Trusted native probe controller

The source now shares `factory/executor/native_controller.py` between owner native
qualification and isolated probes. The old fixture `executor_driver.py` is an
installed-module alias. Qualification invokes the module from its reviewed runner
image; it no longer rewrites or uploads controller Python. The explicit adapter
keeps the service lock, exact protected policy/context and fixed verifier command.
Only fixed qualification selections are accepted; ordinary task contexts cannot
select the adapter. Normal fixture defaults and resource/recovery cases still
use the fixture entry without the qualification adapter.

The controller was adopted with all native stages on 2026-12-13. Rebuild
a selected isolated runner image before using the updated fixture alias; an old
image missing the module fails rather than receiving a host-code fallback. Offline
adapter/lock/equivalence tests are not proof that model, quota and isolation stages
passed natively. Qualification's real stages and stopped-workspace acknowledgement
remain required; this change adds no skip or receipt reuse.

The Refine discovery-before-acquisition increment adds cases for transport/HTTP/
malformed/incomplete discovery, a healthy subsequent poll and a competing hold
between discovery and acquisition. Existing post-acquisition unknown-write and
foreign-guard tests remain. Its separate pinned-n8n VM check now supplies the
broker body pagination context (parameters and per-page request ID) and keeps the
legacy negative-run-index regression. Native parameter checks use synthetic data;
they do not import or execute the operational graph.


Qualification reuse tests in `executor/tests/test_qualification_reuse.py` use
synthetic private inputs and an actual SQLite owner-acceptance fixture. They check
unchanged timestamps/acceptance count, missing acceptance, changed native/private
inputs, held work, host pause/guard refusal, no launches on reuse, and gateway
reload before fresh probes. They do not prove a live native reuse cycle. The first
owner-authorized deployment passed full qualification, immediate paused reuse and
resume, with exact unchanged identity/timestamps and fresh scheduled polls. This
does not substitute for a delayed live trial beyond the freshness window. No
operational graph import was part of this change.


`test_automatic_retention.py` now exercises a scan-level SQLite failure in the
actual notifier thread, followed by a successful sweep and duplicate-ack refusal.
It uses synthetic state and a stubbed wait; it does not inject operational failures
or authorize deletion. See [retention scan retry evidence](../../evidence/retention-scan-retry.json)
for the passing runner suite; [adoption evidence](../../evidence/retention-scan-retry-adoption.json)
records installed-source and healthy resumed readback. No live scan failure was injected.


Workflow clarity validation distinguishes presentation from execution. Refine,
Reserve and Collect compare exactly after removing notes/positions; Track compares
after bypassing three single-input identity nodes and redirecting references to
their unchanged predecessors. All four generator checks, the isolated regression
and pinned n8n VM checks passed. The native broker fixtures use
`integration/check-broker-native.cjs`, which supplies fixture-specific execution
IDs; the refinement-only evaluator is not interchangeable. See
[workflow clarity evidence](../../evidence/workflow-clarity.json). Actual n8n canvas
review and owner import remain separate from these synthetic checks.


Collect's successful-build follow-up adds two generated-graph closure scenarios:
an initially closed issue with stopped work, and closure after its initial read
before publication. The latter must be detected by fresh pre-write evidence.
See `evidence/collect-success-path.json` and `evidence/maintenance/collect-success-path.md`. These
fixtures do not operate n8n or prove new live cancellation/termination behavior.


The empty Refine poll follow-up moves the candidate gate before acquisition and
adds a validated read-only terminal. Forty final scenarios cover empty/ignored
queues, malformed/missing rows, existing holds, competing acquisition and retained
owned release for unchanged candidates. Collect's other-path follow-up changes
notes only. See `evidence/workflow-remaining-paths.json`. Native VM counts fall for
the empty path because it no longer visits guard-update/readback expressions;
this is not reduced coverage of those nodes on candidate-work paths.


QA-return tests in `runner/tests/test_rework.py` exercise immutable authorization,
feedback edits/deletions, predecessor/PR identity and reservation replay. The
`test_rework_git.py` tests use real disposable bare Git remotes to prove descendant
publication and refusal of foreign heads, sibling commits and a rewind during the
push guard. `integration/check-collector-journey.cjs` adds a two-attempt same-PR
journey with real SQLite/candidates and explicit fake execution/push; `--qa-only`
is a focused test entry, not a workflow operating mode. No test approves a real task
or contacts GitHub. Adoption and a genuine review-comment run remain separate.


## Gemini fallback and scheduled refinement retries — 2026-12-16

`node factory/tests/check-refinement.cjs` covers primary retries, separately counted
fallback, four-503 Ideas return, repeated exhausted cycles followed by success,
execution-specific notices, source changes and uncertain effects. The independent
runner broker tests in `factory/runner/tests/test_broker_policy.py` verify exact
lease/notice ownership, confirmed prior writes and refusal of old-cycle notices.
Run them with the locked runner dependencies or the pinned isolated verifier.
Generator consistency uses `node factory/scripts/build-refine.cjs --check`.

The adopted source passed 303 runner tests and 45 local workflow scenario groups.
Pinned native n8n checks covered 401 VM parameter contexts, pagination and the
in-process Wait boundary, plus typed broker parameters for all four graphs. These
synthetic checks do not establish live fallback credential access or quality.
`evidence/gemini-refinement-retry-validation.json` records tested hashes;
`evidence/gemini-refinement-adoption-2026-12-16.json` separately records import,
installed-source readback, qualification/resume and fresh successful polls.
No live four-503 cycle was injected and no additional genuine task is claimed.


## Ordinary refinement checks versus native fixture export

Ordinary `node factory/tests/check-refinement.cjs` runs all behavioral scenarios
without retaining native expression snapshots. Only `--native-fixtures` enables
those snapshots and their cloned per-node run history. The explicit export is
for the separate native n8n checks, not the ordinary memory-limited verifier.

Issue #53 exposed a heap OOM from keeping this unused export during ordinary
checks. The local correction passed the same 45 scenarios under a 256 MiB Node
heap and the retained candidate plus that one-file correction passed 619 checks.
See `evidence/maintenance/refinement-harness-memory.md` and
`evidence/issue-53-refinement-harness-oom-20261217.json`. This diagnostic pass does
not replace the failed original verification or authorize a task retry.


## Large candidate evidence

`test_worker.FactoryJourney.test_large_candidate_reaches_verification_without_duplicate_manifest_evidence`
uses real candidate Git objects and SQLite with the fake offline execution
boundary. A candidate exceeding the old duplicated 256 KiB representation must
still pass verification and exact publication checks with one stored inventory;
the unchanged cap must still reject the old oversized representation.
`test_candidate_evidence_refuses_conflicting_import_manifest` refuses loss of
receipt/manifest identity. See `evidence/maintenance/candidate-evidence-size.md` and the dated #54
evidence. These tests are isolated fixtures, not a new successful product run.

#54 later exposed remaining intermittent heap growth despite snapshot gating.
Code scripts are now compiled once and VM contexts are reused within each
scenario, with a fresh context for the next scenario. Three 128 MiB heap runs,
all 623 candidate regression checks and native VM checks passed. See the #54
section of `evidence/maintenance/refinement-harness-memory.md`; these diagnostic results do not
replace its failed factory receipt.

The owner-approved #54 retry subsequently passed all 623 official factory checks
and was merged in PR #67. The final harness is byte-identical to the reviewed
repair; Done, retained Flagged and owner-reported browser acceptance are recorded
in `evidence/issue-54-save-resume-completion-20261217.json`.
