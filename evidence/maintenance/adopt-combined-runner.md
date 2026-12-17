# Combined runner: validation and adoption history

**How to read this record:** the sections below are dated increment snapshots;
"unpublished", "uncommitted" and "no ordinary task" refer to those snapshots,
not today's deployment. For maintained commands use [operations](../../docs/operations.md).
The [session handoff](../session-handoff.md) records later #36/PR #37,
#38/PR #39 and #40/PR #41 completion, the Node verification correction, archived
fresh-history transition and the 2026-12-13 regular pause/resume cycle. All four
recorded versions were restored and resumed health passed in that latest cycle.
That is dated evidence, not a fresh inspection performed by this documentation
update. Submission work now follows [the checklist](../../docs/submission-checklist.md);
the report is maintained in [Markdown](../../docs/report.md).

This source change merges Docker job management into the runner. It removes the
executor service, HTTP API/client, private service bearer and control network.
Agent/verifier containers, model gateway, run histories and human review remain.
The combined runner is deployed, qualified and resumed as of 2026-12-07.
The owner republished all four workflows; subsequent scheduled polls succeeded.
Records/recovery simplification
is separate work. The first ordinary task, issue #35, exposed the nested snapshot
permission bug described below.

## Snapshot fix after issue #35 — deployed 2026-12-07

Issue #35 reached independent verification, which rejected an incomplete tree;
no branch or PR was published. The runner's private umask made imported nested
directories unreadable after ownership handoff, and snapshot traversal silently
omitted their contents. Commit `b1ea617` normalizes imported directory modes,
hands off ownership bottom-up and makes snapshot read errors fatal.

The owner unpublished all four workflows before adoption. The installed image
passed the native reproducer and preserved all 469 task entries from the retained
issue input exactly. Installed module hashes matched the reviewed source. Native
qualification passed verifier boundaries, a real model edit and agent network
denial; all three workspaces were returned. Resume succeeded. Final readback:
healthy idle runner, free guard, no active n8n executions, eight empty quota slots
and all four workflows still unpublished. No workflow reimport is required.

Issue #35 remains Stuck with its failed evidence intact. Its partial candidate is
incomplete; ordinary retry would reuse it and the original baseline. Use a new
owner-approved issue from current main for the product task. This deployment is
not evidence of a successful ordinary task. See
[the incident record](../issue-35-snapshot-failure.json).

## Checked

- All 16 offline regression groups passed on the final source (412 passing
  check events; one explicit skip for absent product tests). Tests of
  the retired HTTP protocol were replaced with direct job-boundary tests.
- Direct worker → job registry → fake Docker → stopped output → verification →
  exact candidate push passed; abnormal verifier termination returned Stuck.
- Added supervision-lock and unknown-inventory tests. One runner owns the job
  store; uncertain inventory blocks admission.
- Real Docker Compose rehearsal with synthetic credentials passed: paused startup,
  repeated up/recreate, retained n8n settings/keys and runner history, and workflow
  mapping/check. No task, GitHub write or model request ran in that rehearsal.
- The rehearsal used project `factory-test-volumes-12a682c0`; its containers and
  networks were removed by the rehearsal, with its synthetic volumes retained.
  Private receipt: `factory/local/factory-test/compose-volumes-k4w241ax/evidence.json`.

Selected native isolation, resource and termination checks now pass as recorded
below. They do not prove an ordinary factory task on the new operational package.
Operational qualification and owner-authorized resume subsequently passed,
as recorded below. The earlier real-task
records still describe their original deployment, not this source change.

Source fingerprints and final check counts are recorded in
[the consolidation evidence](../runner-consolidation.json). Earlier sandbox
runs could not bind local sockets and did not pass; the final run used the locked
Python environment outside that sandbox. A fresh Compose rehearsal and native probes used the rebuilt
`factory-test-volumes-d80933fc` images. Seven image-owned runtime source fingerprints
matched the offline-tested local source.

## Native checks — completed 2026-12-07

The owner provisioned the separate 2 GiB test pool at
`/var/lib/factory-isolated-quota-7ecdfdc3-95d8-468b-bc2f-f94fd19d6551/workspaces`.
Do not repeat provisioning. The operational pool was not used for these tests.

| Scenario | Actual result |
| --- | --- |
| Direct runner calls to offline verifier | Seven checks passed: identity, privileges, network, CPU, PID, disk quota and task-file output; image-owned runner code used. |
| Agent network denial | Allowed gateway route reached; other destinations/ports, host paths and privileges denied, with positive-control canaries checked. |
| Agent resource profile | Seven boundary/resource checks passed, with its expected model-route interface. |
| Memory exhaustion | Agent and verifier both stopped under real limits; failure could not certify success. |
| Normal shutdown | Both profiles stopped, including descendants. |
| Supervisor killed | Independent abnormal stopped proof obtained; no successful verification inferred. |
| Controller killed | Job expired independently at its shortened test deadline; original job recovered with zero new launches. |
| Real coding-model route | Existing ChatGPT sign-in, pinned model and CLI produced the exact one-file edit through the gateway. Job capability was denied after stop. |

These are ten successful synthetic scenarios, not ten genuine factory tasks.
All eight quota slots were returned and are empty, test containers were removed,
and the temporary copy of model authentication was deleted. The earlier paused
Compose project and its synthetic volumes are separate from this test pool.

One agent resource run failed before correction: a fixture adapted a single-quoted
loopback assertion, while the actual source used double quotes. The untouched
verifier assertion was therefore incorrectly applied to the agent's network
interface. The correction first requires the expected source assertion to exist,
then adapts only that resource fixture. The separate network-denial probe remains
unchanged. The failed output, stopped proof and successful rerun are retained in
[the evidence record](../runner-consolidation.json).

No ordinary task admission, GitHub writes, operational qualification, workflow
publishing, approval or merge occurred. The broader historical seventeen-case
shared-service lifecycle matrix is not claimed complete.

## Review the change

Start with these responsibilities, rather than reading every helper:

1. `factory/runner/factory_runner/worker.py`: the task sequence is still prepare →
   code → candidate → independent checks → push. Its dependency is now local.
2. `factory/runner/factory_runner/execution.py`: `LocalExecution` calls job methods
   directly. URL handling, HTTP acknowledgements and service bearer are gone.
3. `factory/executor/runtime.py`: job supervision is owned by the serving runner;
   a lock prevents two supervisors and uncertain inventory blocks admission.
4. `compose.yml`: n8n, runner and gateway are the long-running services. The runner
   owns the Docker socket and job storage previously held by executor.

The tradeoff is deliberate: one trusted process now has GitHub and Docker
permissions. Untrusted agent/test payloads remain in separate containers. The two
local databases and historical storage names are retained for this increment so
consolidation does not also require a storage migration. They can be reviewed in
the next simplification step after this package is understood.

No workflow JSON changed, so this increment alone needs no n8n workflow reimport.
Initial task approval, review/merge and workflow publishing remain owner actions.

## Adoption precheck — owner review approved

The owner approved the package review. Read-only inspection found the existing
runner paused, empty and unheld, with three released attempts, eighteen jobs with
stopped proofs, and no unresolved GitHub writes. At that precheck all four n8n workflows were
published. The `factory_control` row was held by Factory Track execution `1239`.
That execution ended in error at `Select tracked issue` during initial read-only
issue discovery, before any issue context or GitHub mutation node.

Before the upgrade, the owner completed these actions:

1. Open n8n at `http://localhost:5678` and unpublish **Factory Refine**, **Factory
   Reserve**, **Factory Collect** and **Factory Track**. Leave them unpublished.
2. In Data tables → `factory_control`, find the row with `key = global` and
   `execution_id = 1239`. Change **only `busy` to false**. Preserve `execution_id`,
   `started_at`, `issue_number`, and the saved execution record for diagnostics.
   Do not retry/replay execution `1239`.

This recommendation follows inspection, not an automatic age-based reset. If the
row has a different execution ID, do not edit it; inspect the new owner first.
Readback confirmed all four workflows unpublished, no active executions, the free
guard, the empty runner and stopped jobs before restarting.

## Operational adoption — completed 2026-12-07

The owner-approved package is deployed on `factory-isolated`, project
`software-factory`, retaining deployment `532e4ce3-3e53-4955-a556-166f4e5407f8`.
The old stopped executor container was retired. Named volumes, the backing
filesystem and history were retained. n8n, runner and gateway are healthy.

Startup exposed two reboot-related problems:

- The original workspace filesystem was unmounted. The owner remounted its existing
  backing file, and the original deployment marker was confirmed.
- Linux device numbers changed after remount. The ledger inode and complete retained
  history hash matched exactly. The existing stopped owner-acceptance mechanism
  rebound it without resetting history. All eight empty quota slots had unchanged
  inodes and kernel subvolume IDs; each quota was proven again with EDQUOT before
  refreshing only its receipt. Original receipts and a repair audit were retained.

These are recorded recovery steps, not permission to clear holds after any restart.
A future remount may need the same inspected ledger reacceptance. The guarded
`manage.py recover` command handles workspace quota device receipts, but the
settings-ledger identity needed a separate inspected repair again on
2026-12-11 and 2026-12-12. A source update now integrates that repair into the
existing recovery command; it was rebuilt, qualified and resumed on 2026-12-12.
No post-adoption remount was manufactured. See [the current reboot procedure](../../docs/operations.md#workspace-storage-after-a-reboot).

Installed-package native qualification passed verifier boundaries, a real model
edit and agent network denial. All three qualification workspaces were returned.
The resume plan passed and owner-authorized resume succeeded. Readback before
owner publishing:

- Runner health HTTP 200, admission enabled, empty unheld slot.
- Four workflows unpublished, no active n8n executions, global guard free.
- All eight quota slots empty and available.
- Three previous attempts retained as released; twenty-one job records proven stopped.
- Approved issue queue empty; zero ordinary tasks run since consolidation.

The installed images' 66 Python modules have the same syntax trees as the isolated
native-tested images. Five runner modules had formatting-only byte changes. Image
references and source fingerprints are in [the evidence](../runner-consolidation.json).

## Workflow publishing — owner completed, 2026-12-07 snapshot

The owner republished **Factory Refine**, **Factory Reserve**, **Factory Collect**
and **Factory Track**. Readback confirmed all four active versions. Scheduled
executions `1885`–`1892` succeeded (two executions per workflow), followed by an
idle runner, no active n8n executions and a free global guard. Runner health was
HTTP 200. No workflow reimport was needed because the JSON did not change. Initial task approval and review/merge remain manual.
The source changes are still uncommitted; save/review them in GitHub before using a
new ordinary task to evaluate the refactored source. Then run one small product
task and record its issue, PR, checks and owner review.
