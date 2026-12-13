# Software Factory architecture

The source now uses three long-running services: n8n, runner and model gateway.
The executor is a Python module inside the runner, rather than a separate service.
Agent and verifier containers are created for each task. Initialization and image
preparation are short-lived setup jobs.

**Last recorded controls check, 2026-12-13:** regular owner pause/resume passed
an operational cycle with exact workflow-version restoration and healthy resumed
readback. The owner separately reported a successful Compose down/up and native
qualification. Routine read responses are now bounded in memory; the previous
runtime history and n8n executions were privately archived/reset with owner
authorization on 2026-12-12. Task/write evidence remains durable in the fresh store.
Issue #40/PR #41 reached owner merge and Done with eight independently discovered
Node product tests before that reset. Earlier #36/PR #37 and #38/PR #39 predate the
Node discovery correction; #29/PR #30 is separate-executor evidence. These dated
observations are not a live health dashboard or proof of unattended reliability.
See [the session handoff](../evidence/session-handoff.md) and
[the adoption history](adopt-combined-runner.md).

This describes the current implementation. Further simplification is open in
[the working plan](simplification-plan.md); report writing is paused.

```mermaid
flowchart LR
    Owner[Owner: approve, review and merge] <--> GitHub[GitHub: issues, branches and PRs]
    n8n[n8n: refine, reserve, collect and track] <-->|authenticated task/result API| Runner[Runner: run records, GitHub and Docker jobs]
    Runner <--> GitHub
    Runner --> Agent[Untrusted coding container]
    Runner --> Verifier[Independent offline test container]
    Agent <-->|only permitted model route| Gateway[Model gateway: provider sign-in]
    Gateway <--> Model[Model service]
```

## Follow one task

1. n8n refines an idea. The owner approves the resulting task.
2. n8n reserves the runner's only task slot, marks Building and asks it to start.
   The runner responds immediately and works in a background thread.
3. `Worker.run` fetches approved source and exports task files. Its private Git
   metadata, credentials and run records are not exported.
4. `StageExecution` calls `LocalExecution`, which calls the Docker-job module
   directly. It starts the agent with the task and a model-only network route.
5. After the agent stops, the runner captures its files as a candidate commit.
   Questions preserve partial work; failures return Stuck.
6. A done claim triggers independent verification in a separate offline container.
   No qualifying change or failing checks means Stuck. Existing-test or `.github/`
   changes are flagged. Current product discovery covers Python tests under
   `product/tests` and named `.test.js`, `.test.cjs`, `.test.mjs` files under
   `product/`; arbitrary package scripts/browser checks are not auto-discovered.
   The runner pushes only the commit it actually verified.
7. n8n collects the result, opens the PR with real check results and applies Your QA.
   The owner reviews; tracking updates the issue after the review outcome.

The main implementation is `factory/runner/factory_runner/worker.py`. Its
`execution.py` adapts task stages to the job code in `factory/executor/`.
That directory name is retained for now; it no longer means another service.
See [the source walkthrough](simplification-plan.md) for workflow entry points.

## Local stage handoff

**Implemented 2026-12-11; owner rebuilt, qualified and resumed 2026-12-12.** A task reaches the agent as
follows: the worker exports approved source, `StageExecution` validates those
entries and wraps them with trusted context in memory, and `LocalExecution`
passes the bytes to the durable job registry. Storage verifies the job and
context, then unpacks the accepted input into the quota workspace. Only `task/`
is mounted as the payload's source tree. The intermediate runner temporary
directory used solely to add context has been removed.

| Representation or check | Consumer and reason retained |
| --- | --- |
| Source bundle and manifest | Worker/candidate export fixes task content without private Git data; `stage_bundle` validates paths, links, counts and digest before wrapping. |
| Stage bundle with `task/` and `context.json` | Registry records immutable input identity and accepts bytes durably; storage checks context hash, stage, attempt, image and deadlines before preparation. |
| Prepared workspace and private control record | Docker launch consumes reviewed mount/command policy; job storage retains ownership and quota facts. |
| Complete stopped task/report bundle | Storage captures only after exact termination; registry binds output to job and stopped proof. LocalExecution checks that binding and validates the bundle. |
| Output acknowledgement | Jobs confirms exact artifact/digest before workspace quota return; an unconfirmed return stays pending for retention retry. |
| Candidate bundle or machine report | Agent adapter imports captured task files for candidate creation; verifier adapter reads actual reports and compares source manifests. |

`task_files.stage_bundle` shares the ordinary archive writer and preserves the
previous bundle bytes, including normalized implicit parent directories. The
remaining output-side extraction/capture steps and input registration are current
implementation, not declared redundant by this change. Existing database formats,
container mounts and isolation controls are unchanged. All sixteen offline regression
groups passed (450 events); see [the dated source evidence](../evidence/local-stage-handoff.json).
Installed source hashes match commit `4bdac40`; all four workflows are owner-published
and runner health is HTTP 200. See [adoption evidence](../evidence/local-stage-handoff-adoption.json).
A genuine task observation remains open.

## Refinement guard versus runner coordination

**Owner-published and scheduled polling verified, 2026-12-09:** only Refine reads/writes the n8n
control row. The existing table and `key: global` are retained as stored names;
the row now belongs to refinement alone. No extra row or database is introduced.
A failed refinement keeps its row held for inspection, stopping further
refinement without stopping Reserve, Collect or Track.

Reserve asks `GET /v2/slot` and atomically reserves an approved attempt in the
runner's SQLite ledger. Collect reads that attempt, journals each publication
intent, confirms actual GitHub effects and releases the task slot only with
stopped/publication proof. Track requires the exact associated released result
before completing QA/merge tracking. Runner-side issue claims and immutable write
receipts protect retries and competing writes; these are not n8n table rows.

The runner's slot stays occupied while background coding and verification run.
A Collect poll checks closure before skipping publication history for a running
or uncertain result. Refine can process a different Ideas issue during that build.
Production n8n still executes one workflow at a time; the background build is
outside its execution queue. This change does not add parallel builds.

A failed read ends its poll; a later scheduled read can try again. A possibly
issued write remains recorded and must not be blindly repeated. Removal of the
table guard is not removal of runner publication safety. Operator startup/rebuild
checks still require all workflows unpublished, stopped work and a free refinement
row before maintenance.

All four saved workflows now match this package after normalization of installed
node defaults and credential display names. IDs, credential IDs and execution
behavior match; only Refine has table nodes. The runner is healthy and resumed,
and owner publishing plus fresh scheduled polls passed for all four. Traces
`3838`–`3841` show table access only in Refine; this is normal polling evidence,
not a real-task/build-overlap demonstration. The earlier
Collect-only import candidate is superseded. Follow
[the adoption steps](operations.md#runner-coordination-update--2026-12-09).

## Trust and persistence

The trusted runner now holds both GitHub credentials and the dedicated rootless
Docker socket. Combining those authorities is an intentional simplification.
Only the gateway holds model sign-in. n8n holds its runner bearer and separate
Gemini refinement credential; its GitHub changes go through the runner broker.
The agent and test payloads receive neither credentials nor Docker authority.
The agent reaches only the approved model route; tests have no external network.

Run records still use SQLite for attempts/effects and a separate local job registry
for container identities, deadlines and stopped evidence. Keeping these formats
makes service consolidation independent of a later storage refactor. The settings
volume retains `executor-private` and `executor-state` subdirectory names to
preserve history, but only the runner mounts them. No executor URL or service
bearer is used. Old unused bearer files are not automatically deleted.

One supervision lock prevents two serving runners from managing the same job
store. Startup is paused and inspects existing jobs. Missing or uncertain stopped
proof blocks new admission. Normal shutdown pauses admission and stops owned jobs;
restarting a service never grants approval or permission to replay publication.
Per-job locks coordinate worker, supervision, maintenance and retention calls.

Released stopped containers and acknowledged payloads retain the existing cleanup
rules. Compact history and Git candidates remain. Passing tests is evidence about
checks, not a substitute for owner QA or proof of unattended reliability.

See [the state inventory](state-records.md) for what each record answers and how
an attempt, container jobs, verification and publication receipts fit together.
The current source shares task snapshot handling through
`factory/executor/task_files.py`; the runner's duplicate implementation has been
removed. This increment does not change stored formats or require history
migration. It is deployed, natively qualified and resumed as of 2026-12-08;
the owner has published all four workflows and subsequent polls succeeded. Details are in
the session handoff and [snapshot evidence](../evidence/shared-task-snapshots.json).

The [standalone SVG](architecture.svg) shows the same service boundaries. The
remaining design questions concern the local stage handoff, recovery/inspection,
record responsibilities and startup procedure. Their current implementations are
not permanent requirements; see [the next increments](simplification-plan.md#next-simplification-increments).


Routine GitHub polling responses are observations, not permanent factory history.
The broker keeps them in an in-process cache for at most five minutes, 256 entries
and 8 MiB encoded data. An exact retry can read that observation while retained;
after eviction or restart it can safely perform a fresh GET. Permanent ledger
records cover write intents/outcomes and task decisions/evidence. This prevents
idle polls from growing the history fence's input without adding a persistent
cache store. Write reconciliation reads only registered write-request receipts;
missing/unknown results still block admission. Full history-fence validation is
retained, and blocking health validation runs in the HTTP worker pool.

For example, an idle Refine poll asks the broker for issue lists. The broker
validates the typed repository/read request, fetches and sanitizes GitHub data,
and caches the observation without a ledger transaction. If an issue needs a
label or comment, that separate write still records its intent before dispatch,
checks owner/source/effect authorization, and retains the exact outcome. A lost
write acknowledgement remains unknown and cannot be replayed as a fresh read.

Owner controls use the existing scheduling-maintenance engine. Regular `pause`
records the published versions, unpublishes/drains Refine, atomically pauses an
idle reconciled runner, then unpublishes/drains the remaining workflows. `resume`
previews; `resume --apply` validates current qualification/readiness and restores
only those recorded versions, with Reserve last. Initial adoption without a
receipt resumes only the runner and leaves first publication manual. Low-level
runner pause and automatic shutdown do not themselves call the n8n API.
