# Software Factory architecture

**Latest recorded product completions, 17 December:** [#57–59 / PRs #70–72](../evidence/issues-57-59-completion-20261217.json)
reached owner merge and Done. #58 demonstrated same-PR desktop-layout rework;
final verified heads match all three merges. This is task evidence, not a fresh
runtime health or unattended-reliability claim.

**QA feedback adopted — 2026-12-16:** owner issue comments plus fresh Approved
authorization continue the same branch and PR. Rebuild, existing-ID imports, full
native qualification and resume passed under explicit owner authorization. See
`qa-feedback.md` and `evidence/qa-feedback-adoption-2026-12-16.json`. Issue #42 / PR #43 later demonstrated a QA revision with supervised publication
recovery; see `evidence/qa-feedback-recovery-2026-12-16.json`. Owner visual QA and
merge remain; older observations below retain their dates.

The source now uses three long-running services: n8n, runner and model gateway.
The executor is a Python module inside the runner, rather than a separate service.
Agent and verifier containers are created for each task. Initialization and image
preparation are short-lived setup jobs.

**Earlier recorded controls check, 2026-12-13:** regular owner pause/resume passed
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
[the adoption history](../evidence/maintenance/adopt-combined-runner.md).

This describes the current implementation. See [the submission checklist](simplification-plan.md)
for current checks and known limits, and [the English report](report.md) for the exam draft.

```mermaid
flowchart LR
    Owner[Owner: approve, review and merge] <--> GitHub[GitHub: issues, branches and PRs]
    n8n[n8n: refine, reserve, collect and track] <-->|authenticated task/result API| Runner[Runner: run records, GitHub and Docker jobs]
    n8n <-->|refinement only| Gemini[Gemini API]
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
See [the source walkthrough](#source-entry-points) for workflow entry points.

## Model instructions

In current source, `factory/executor/prompts.py` reads
[`factory/prompts/coding-agent.md`](../factory/prompts/coding-agent.md), appends
canonical approved-task JSON and supplies the combined text through standard
input to `agent_launcher.py`. The native model issuer uses the same assembly.
The runner image contains the prompt, and its bytes contribute to executor
package identity, so editing it invalidates previous package-bound readiness.
This extraction was deployed and fully native-qualified on 2026-12-15. Installed
source hashes matched; see `evidence/maintenance/adoption-2026-12-15.md` for the adoption record.

Refine's builder embeds [`factory/prompts/refinement.md`](../factory/prompts/refinement.md)
in generated workflow JSON. Its request builder adds the trusted task layout,
untrusted-input framing and output schema. The coding launcher also supplies
Codex settings and a result schema; repository `AGENTS.md` guidance is not
loaded automatically because it uses `--ignore-rules` and `--ignore-user-config`.
See the [prompt editing guide](../factory/prompts/README.md) for adoption steps.

## Owner decisions along that path

Keep one managed state label on the issue; retain unrelated labels such as
`Flagged`. The runner's records independently establish approval, job ownership,
stopped work and publication. A label alone cannot establish those facts.

| Issue state | What the owner does | What the factory checks or does next |
| --- | --- | --- |
| Ideas → Refining | Describe the desired change and acceptance criteria. | Refine captures the source and produces a task proposal. Its separate guard prevents overlapping refinement. |
| Refining → Ideas after four confirmed generation 503s | No new approval or manual retry request is needed. | Refine confirms its failure notice and state writes, releases ownership, and leaves Ideas eligible for a later poll. Uncertain effects retain the hold; coding failures still use Stuck. |
| Ready for approval | Read the latest refinement. If it is acceptable, replace the state label with Approved. | Reserve requires an actual owner approval event after the refinement, with unchanged captured issue/comments. Arbitrary or stale labels are refused. |
| Approved → Building | Let the queued task run; do not edit the approved source to expand scope. | Reserve claims the single task slot, captures the approved baseline and starts background work. Paused admission can leave approved work queued. |
| Waiting for you | Read the question and use its exact reply template. Declare whether scope changed. | An unchanged-scope answer can authorize continuation of the already approved task and retained partial work. Changed scope requires refinement and renewed explicit owner approval. |
| Your QA | Review the PR diff, actual verification results, Flagged warnings and acceptance criteria before deciding whether to merge. | Collect publishes the verified candidate; Track checks the exact associated result and owner merge. Passing checks do not merge the PR. |
| Done | Confirm the intended outcome was delivered. | Track records the associated verified merge. Done does not itself close an issue or remove Flagged. |
| Stuck | Read the failure and inspect stopped/released state before deciding on a retry. | A retry needs fresh owner approval and retains the original base commit. Use a newly refined/approved issue if a fix on current main must be included. A held slot or unknown effect requires reconciliation first. |

For a coding question, copy the identifier from the published question. The reply
has this form; replace `QUESTION_ID` and the answer text:

```text
answer QUESTION_ID: Your answer
scope: unchanged
```

Use `scope: changed` when expanding scope. An answer is not permission for unrelated
work. Editing an already claimed answer or the approved source can invalidate the
handoff; inspect the reported refusal instead of trying additional label changes.

The 30-minute limit applies to a started attempt, including its stages. Restarting
a service does not renew that attempt's budget. A valid answer continuation is a
new recorded attempt linked to its predecessor and partial-work manifest; it does
not rewrite the old attempt or its deadline.

## What the checks mean

| Check | What it establishes | What still needs owner judgment |
| --- | --- | --- |
| Native qualification | Fixed synthetic jobs establish evidence about the installed execution package, model route, container boundaries and stopped-workspace handling. | It does not approve an issue or test the requested product change. |
| Task verification | An independent offline container runs the configured suite against the captured candidate. The runner requires passing outcomes and exact candidate identity before pushing. | Supported test discovery is finite. Passing tests do not establish every acceptance criterion or browser behavior. |
| Flagged warning | An existing protected test path or `.github/` path changed. | Review why the tests/automation changed and whether the results remain credible. A warning is retained for review; it is not automatic rejection or permission to merge. |
| Owner QA and merge | The owner accepts the product behavior and reviewed diff. | A merge decision remains with the owner even when every automated check passes. |

The agent's self-reported `done` is a claim requiring verification. The runner's
successful `done` result becomes a PR in Your QA; the issue reaches Done only
after the associated owner merge is observed. No stage can substitute a new commit
for the candidate that actually passed verification.

For failures, start with [read-only inspection](operations.md#read-only-inspection)
and [the recovery decision table](operations.md#held-workflows-or-uncertain-submissions).
Task approval, runtime resume and a specific recovery authorization are separate
owner decisions: none grants the others.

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
An uncertain refinement failure keeps its row held for inspection, stopping further
refinement without stopping Reserve, Collect or Track. The adopted provider-only
exception handles four confirmed generation 503s: post an execution-specific
failure notice, confirm Refining → Ideas, complete the issue lease and release the
owned table guard after readback. Later polls may retry Ideas. Other errors and
unknown writes remain held; see [refinement fallback](gemini-fallback.md).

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

A failed read ends its poll. For Refine, failure after guard acquisition can leave
that guard held: later polls may take the already-held branch and report success
without discovering new work. Execution `10727` demonstrated this; its specific
owner-authorized release is recorded in [the stability evidence](../evidence/stability-window-2026-12-13.json).
Reserve/Collect/Track do not own that row; inspect their attempt/effect records.
A possibly issued write remains recorded and must not be blindly repeated.
Removing the shared table guard from those workflows did not remove runner
publication safety. Operator startup/rebuild
checks still require all workflows unpublished, stopped work and a free refinement
row before maintenance.

All four saved workflows now match this package after normalization of installed
node defaults and credential display names. IDs, credential IDs and execution
behavior match; only Refine has table nodes. The dated adoption readback found the runner healthy and resumed,
and owner publishing plus fresh scheduled polls passed for all four. Traces
`3838`–`3841` show table access only in Refine; this is normal polling evidence,
not a real-task/build-overlap demonstration. The earlier
Collect-only import candidate is superseded. Follow
[the adoption steps](operations.md#runner-coordination-update--2026-12-09).

## Initial discovery ordering — adopted 2026-12-14

Refine places initial read-only discovery and candidate validation
before conditional guard acquisition. It still skips an existing hold. Successful
discovery is restored after acquisition for the unchanged candidate loop; current
issue/source/history checks still run before writes. An initial read failure stops
without acquiring or releasing anything. Failures after acquisition retain the
current conservative hold behavior. Owner import/publication and fresh polls are
recorded in [adoption evidence](../evidence/discovery-before-guard-adoption.json).
See [the current procedure](operations.md#discovery-read-failure-fix--adopted-2026-12-14).

## Current-saved workflow maintenance — adopted 2026-12-14

The owner selected a simpler contract on 2026-12-14: pause records which bound
workflows were active, and resume apply publishes their currently saved versions
after owner review. Previously inactive workflows stay inactive. Graph/old-version
pins no longer block a reviewed paused import. Per-attempt target IDs and receipts
still reconcile exact API outcomes; unknown publication is not retried blindly.
This does not import graphs, approve tasks or merge PRs. Initial adoption without
a pause record still leaves publishing manual. Operational adoption of this
increment passed installed-code, publication and fresh-poll readback;
earlier exact-version restoration is dated history.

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
not permanent requirements; see [known limits](simplification-plan.md#remaining-limits).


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

## Qualification reuse — adopted (2026-12-14)

The host qualifier keeps pause/drain/guard/slot/job checks, then asks the installed
`factory.setup.qualification` helper to validate existing protected acceptance.
An exact native identity plus unchanged sign-in/bootstrap inputs can reuse that
collection without launching jobs or renewing timestamps. Binding is added to the
existing private full-run evidence after workspace return; no new store or service
is introduced. Legacy evidence requires full probes. See the [operator procedure](operations.md#qualification-reuse--adopted-2026-12-14)
for the verified full-then-reuse deployment trial.


The completed-task restart correction in `evidence/maintenance/completed-task-restart.md`
was adopted on 2026-12-16; installed-source readback, qualification, resume and
fresh polls passed. It preserves terminal outcomes at shutdown and separates
paused task admission from narrowly gated completion publication. It retains
current deployment/package readiness, fresh stop proofs and normal broker policy;
no new execution or approval becomes available while paused.


## Candidate evidence compaction — observed installed

`evidence/maintenance/candidate-evidence-size.md` describes the #54 worker correction. The full
candidate remains available to verification, but persisted evidence keeps one
candidate inventory and references the immutable baseline; import metadata no
longer repeats that same inventory. This preserves existing identity/proof checks
and the 256 KiB entry limit without deleting history. The subsequent #54 retry confirms the corrected worker hash and compact records;
no workflow graph or public API changed. Its later test-harness failure is
tracked separately in `evidence/maintenance/refinement-harness-memory.md`.

The subsequent owner-approved #54 repair passed 623 checks and was merged in
PR #67; Done and owner-reported browser acceptance are recorded in
`evidence/issue-54-save-resume-completion-20261217.json`.

## Source entry points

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
| Collect | n8n polls the runner. A verified `done` result creates a PR in Your QA with check results; a question posts a comment; failure becomes Stuck. Flagged accompanies relevant changes. | `factory/scripts/build-collect.cjs`, `collection-runtime.cjs`, `publication-runtime.cjs` |
| Review | The owner reviews and merges or sends work back. Track observes the outcome and updates the task. | `factory/scripts/build-track.cjs`, `tracking-runtime.cjs` |

Paths abbreviated as `factory_runner/` above are under `factory/runner/`.
The runner's GitHub broker performs authenticated GitHub effects requested by n8n;
n8n remains responsible for orchestration. This preserves runner-only GitHub
credential custody. Passing regression checks do not prove that the requested
product works; the owner still checks acceptance criteria in QA.

The central function is `Worker.run`. Read its main stages before following the
helper implementations. Runner initialization below it mainly wires dependencies
together; it is not another task flow.
