# Simplifying the advanced factory

Owner-selected scope, 2026-12-07: Basic B plus both advanced foundations from
`project-brief.md`. This is a walkthrough and implementation checklist. The runner/executor consolidation is implemented in source and has passed
offline, Compose and native checks. Operational qualification and owner-authorized
resume and owner publishing are complete. Issue #36 / PR #37 subsequently
completed coding, independent checks, owner merge and Done, with supervised
recovery documented in the session handoff.
See [adoption status](adopt-combined-runner.md). SpecKit is optional.

## Start with one task

A task has two kinds of state. GitHub labels tell the owner where the task is.
The runner's local records tell the program whether work is still running and
whether a result has already been published. Labels alone cannot prove that a
container stopped or prevent a repeated poll from opening duplicate PRs.

Issue #29 / PR #30 is the recorded example in
[the dated session handoff](../evidence/session-handoff.md). That record reports
refinement, approval, coding, verification, owner merge and Done. It also reports
Flagged after existing product tests were deleted. This walkthrough maps those
stages to today's source; it is not a replay or fresh live-service inspection.

| Stage | What happens | Start reading here |
| --- | --- | --- |
| Refine | n8n sends the rough issue through the refinement prompt and posts the proposed task. The owner approves it. | `factory/scripts/build-refine.cjs`, `factory/scripts/refinement-runtime.cjs` |
| Reserve | n8n checks eligibility, obtains the current runner policy, reserves the single slot and marks Building. | `factory/scripts/build-reserve.cjs`, `factory/scripts/reservation-runtime.cjs` |
| Start | The runner accepts a start request and schedules background work. n8n does not wait for coding to finish. | `factory/runner/factory_runner/api.py`: `accept_start`, `factory_start` |
| Prepare | Worker checks authorization, fetches the source and exports task files. Its private Git metadata and credentials stay outside the task workspace. | `factory/runner/factory_runner/worker.py`: `Worker.run`; `git.py`: `CandidateRepository` |
| Code | StageExecution calls the local Docker-job module, which creates the agent container. The agent reaches the model through the gateway. | `factory_runner/execution.py`: `StageExecution`; `factory/executor/runtime.py`, `engine.py`; `factory/gateway/app.py` |
| Capture | After the agent stops, the runner imports its output and creates a candidate commit. A question retains partial work; a done claim proceeds to verification. | `worker.py`: `Worker.run`; `git.py`: `candidate` |
| Verify | The runner checks for a qualifying change, runs its configured checks in an offline verifier container, checks outcomes and detects existing-test or automation changes. | `factory_runner/verification.py`: `VerificationService.verify`; `factory/verification/regression.py` |
| Push | Only a passing candidate is eligible. The runner pushes that verified commit to the issue branch. | `worker.py`: `_push_guard`; `git.py`: `ScopedGitTransport.push_candidate` |
| Collect | n8n polls the runner. Done creates a PR with verification results; question posts a comment; failure becomes Stuck. Flagged accompanies relevant changes. | `factory/scripts/build-collect.cjs`, `collection-runtime.cjs`, `publication-runtime.cjs` |
| Review | The owner reviews and merges or sends work back. Track observes the outcome and updates the task. | `factory/scripts/build-track.cjs`, `tracking-runtime.cjs` |

Paths abbreviated as `factory_runner/` above are under `factory/runner/`.
The runner's GitHub broker performs authenticated GitHub effects requested by n8n;
n8n remains responsible for orchestration. This preserves runner-only GitHub
credential custody. Passing regression checks do not prove that the requested
product works; the owner still checks acceptance criteria in QA.

The central function is `Worker.run`. Read its main stages before following the
helper implementations. Runner initialization below it mainly wires dependencies
together; it is not another task flow.

## Target responsibilities

```mermaid
flowchart LR
    H[Owner: approve and review] <--> GH[GitHub: issues and PRs]
    N[n8n: refine, reserve, collect, track] <-->|task and result API| R[Runner: GitHub, run records, Docker jobs]
    R <--> GH
    R --> A[Agent container]
    R --> V[Offline test container]
    A <--> G[Model gateway]
    G <--> M[Model]
```

The runner is trusted and holds both Docker authority and GitHub credentials.
The agent and test payloads remain untrusted. Neither receives the runner's
credentials, metadata, state directories or Docker socket. Combining trusted
services increases the authority of the runner process; the assignment does not
require those trusted responsibilities to be separate services.

| Existing mechanism | Decision | Replacement or reason to keep |
| --- | --- | --- |
| Four n8n workflows | Keep | Clear correspondence to the brief; keep GitHub effects behind runner credential custody. |
| Worker and independent verification | Keep | Already express the required task sequence. |
| Separate executor service | Merged in source | Docker execution becomes a runner module using direct method calls. |
| Runner-to-executor HTTP and bearer | Removed from source | No network boundary remains between these modules. Do not retain loopback HTTP as the final design. |
| Agent and verifier containers | Keep | They isolate untrusted coding and tests from credentials. |
| Model gateway | Keep initially | Supports current ChatGPT sign-in and model-only agent access. |
| Exported files and frozen candidate | Keep initially | Prevent private Git/credential exposure and bind tests to the pushed result. |
| Two job/attempt stores | Keep during first change; then review | First remove the service boundary without simultaneously changing crash recovery and data formats. Aim for one run store containing stage/container IDs and outcomes. |
| Package qualification and deployment identity machinery | Simplify later | Retain actual isolation checks and refuse uncertain jobs; avoid routine ceremonies unrelated to a changed boundary. |
| Rootless Docker and resource limits | Keep initially | Already configured; not the first place to spend refactoring effort. |
| Init and image-preparation services | Review later | Short-lived setup jobs, not extra runners. Remove only if setup becomes clearer. |
| Workflow generators | Keep initially | Editing source and regenerating JSON is safer than maintaining two versions by hand. |
| Historical specs and evidence | Preserve | Design history and genuine-run evidence; no longer an active backlog. |

## Ordered change checklist

### 1. Align guidance and understand the existing flow

- [x] Amend constitution to v3.1.0: simplified advanced scope, optional SpecKit.
- [x] Add repository-wide agent guidance and align `factory/AGENTS.md`.
- [x] Trace a recorded real task against the source, as above.
- [x] Record target responsibilities and retain/merge/remove decisions.
- [x] Record baseline regression results before changing runtime behavior.

### 2. Consolidate execution into the runner

- [x] Introduce direct Docker-job calls behind the existing worker stage interface.
  Reuse reviewed container/network/termination code rather than rewriting isolation.
- [x] Have runner own execution startup, background supervision and shutdown.
  Acquire the job-store lock before using it. On startup, refuse admission if an
  earlier job's stopped state is uncertain. Stop child jobs on normal shutdown.
- [x] Replace executor HTTP and artifact endpoints with local file/method operations.
  Preserve candidate snapshots, path validation and no task access to runner files.
- [x] Update startup configuration and Compose: move socket, job storage, capability
  writes and required host inspection mounts to runner; remove executor service,
  network, bearer and client. Keep gateway credentials in the gateway.
- [x] Update management scripts, dependency packaging, Compose checks and current
  architecture/setup instructions in the same increment. No operational mode switch.
- [x] Exercise the combined runner with fake Docker/GitHub/model transports: success,
  question/continuation, failed tests, deadline, cancellation, restart uncertainty and
  repeated collection without duplicate publication.
- [x] Run real isolated container probes: model-only coding access, offline tests,
  absent secrets/socket/private state, resource limits and process termination.

### 3. Reduce state and recovery complexity

The first bounded increment replaces improvised reboot repairs with
`python3 factory/scripts/manage.py recover`: inspect first, then explicit apply.
It reuses the existing mount, quota probe, records, startup and readiness checks;
it does not merge databases or weaken uncertain-write handling. The implementation
is `factory/setup/recovery.py`; `docs/operations.md` describes the owner sequence.

- [x] Add an owner recovery command for original mounts and device-only quota
  receipt changes, with retained audit and refusal of active/uncertain work.
- [x] Add regression coverage for wrong mounts, changed/occupied slots, failed
  quota proofs, unresolved effects, read-only planning and paused restart.
- [x] Complete native adoption checks with scheduling off. No reboot/remount is
  performed against the operational filesystem merely to manufacture evidence.
  The separate eight-slot pool passed real EDQUOT recovery and a repeated no-op;
  the operational command passed its unchanged-storage paused restart and resume
  plan. See [the recovery evidence](../evidence/reboot-recovery-command.json).

- [x] Inventory each record against a concrete question: what is running, what
  source was checked, what result was published, and is it safe to start again?
  See [the state inventory](state-records.md). Retain both database formats in
  this increment; no history migration is needed for the duplication below.
- [x] Remove the runner's duplicate task snapshot implementation. Runner and job
  code now import `factory/executor/task_files.py`; archive/receipt formats remain
  unchanged. Remove the obsolete copy-comparison assertion and retain snapshot
  behavior, attack and nested-directory regressions.
- [x] Adopt the shared snapshot implementation after source/native validation.
  Installed hashes/imports matched, native qualification passed, and the runner
  resumed healthy and idle. Owner workflow publishing remains separate; no
  workflow reimport is needed. See [the evidence](../evidence/shared-task-snapshots.json).
- [ ] Consolidate run/stage records where useful. Preserve existing durable history;
  choose a specific history strategy before changing database formats.
- [ ] Replace automatic recovery branches with owner inspect/stop/retry where this
  reduces code. Keep uncertain external writes visible and require readback before
  retry; do not silently repeat pushes or PR creation.
- [ ] Remove qualification procedures only alongside replacement startup checks
  and retained evidence that isolation works. Passing fake tests is insufficient.
- [ ] Review startup-only services and old helper scripts after the task path is
  simpler. Remove tests for deleted protocols; retain tests of required behavior.

### 4. Adopt and evaluate

- [x] Prepare a concrete adoption checklist after isolated validation. Identify
  affected workflows, storage, active jobs and deployment changes.
- [x] Owner reviews the changed package; owner manually imports/publishes changed
  workflow JSON. No reimport is needed merely because internal Python code changed.
- [x] Deploy through the existing rootless context after old work is confirmed
  stopped and scheduling is paused; preserve stores. Resume only after checks pass.
- [x] Run a small product task through refinement, approval, build, verification,
  PR and owner review. Record failures and interventions.
- [ ] Complete the architecture diagram, evaluation and five-page report using
  the implementation actually demonstrated, with limitations stated plainly.

## Owner actions

No owner action is needed for local guidance edits, code inspection or isolated
offline checks. Before operational changes, the agent must present the exact
package, validation results and manual steps. Workflow import/publishing, initial
task approval and PR merge remain owner actions. This checklist does not authorize
volume deletion, evidence removal, ordinary task approval or an operational cutover.

## Baseline checks — 2026-12-07

Runtime source at `59db01a`, with only guidance/documentation edits in the working
tree: all 16 offline regression groups passed using CPython 3.12.14 and the locked
dependencies from `factory/runner/requirements.lock`. The report contains 416
passing check events and one explicit skip for absent product tests. No native
container isolation or live task check was performed.

The first attempt using the host Python lacked dependencies and had subprocess
failures; it is not passing evidence. A temporary environment with the locked
dependencies and a run outside the restrictive command sandbox resolved those
failures. No production service was changed. Equipped-run reports are temporary
local files at `/tmp/factory-simplification-baseline-equipped-report.json` and
`/tmp/factory-simplification-baseline-equipped-summary.json`; they are not required
for reading this summary and will not persist across machine cleanup.
