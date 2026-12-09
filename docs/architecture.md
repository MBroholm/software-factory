# Software Factory architecture

The source now uses three long-running services: n8n, runner and model gateway.
The executor is a Python module inside the runner, rather than a separate service.
Agent and verifier containers are created for each task. Initialization and image
preparation are short-lived setup jobs.

**Last recorded adoption state, 2026-12-08:** the combined runner and corrected
Node verifier are installed and qualified. The owner resumed admission and
published all four workflows; subsequent polling succeeded. Issues #36/PR #37
and #38/PR #39 reached owner merge and Done with supervised recovery before the
Node discovery correction. Issue #29/PR #30 is earlier separate-executor evidence.
These are dated observations, not a live health dashboard. See
[the session handoff](../evidence/session-handoff.md) and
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
