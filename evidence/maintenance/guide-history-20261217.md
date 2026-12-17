# Guide history separated from current documentation

Historical excerpts preserved during the 17 December documentation cleanup.
These are dated observations and superseded guide passages, not current commands,
readiness claims or authorization to repeat a recovery. Follow
[the current guide index](../../docs/README.md) for maintained procedures.

Source revision: [83917d1](https://github.com/MBroholm/software-factory/tree/83917d14577d87469f11bd292db9ea8d0a00aa2b).
Existing issue/PR links, failed runs, validation results and observations are
retained. Local links inside excerpts point to that source revision so old
procedures are not confused with today's guides. Original repository-relative
paths in prose/code describe the layout at the time.

## docs/architecture.md — Opening deployment and task snapshots

**Latest recorded product completions, 17 December:** [#57–59 / PRs #70–72](https://github.com/MBroholm/software-factory/blob/83917d14577d87469f11bd292db9ea8d0a00aa2b/evidence/issues-57-59-completion-20261217.json)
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
See [the session handoff](https://github.com/MBroholm/software-factory/blob/83917d14577d87469f11bd292db9ea8d0a00aa2b/evidence/session-handoff.md) and
[the adoption history](https://github.com/MBroholm/software-factory/blob/83917d14577d87469f11bd292db9ea8d0a00aa2b/evidence/maintenance/adopt-combined-runner.md).

This describes the current implementation. See [the submission checklist](https://github.com/MBroholm/software-factory/blob/83917d14577d87469f11bd292db9ea8d0a00aa2b/docs/simplification-plan.md)
for current checks and known limits, and [the English report](https://github.com/MBroholm/software-factory/blob/83917d14577d87469f11bd292db9ea8d0a00aa2b/docs/report.md) for the exam draft.

## docs/architecture.md — Coding-prompt extraction adoption

This extraction was deployed and fully native-qualified on 2026-12-15. Installed
source hashes matched; see `evidence/maintenance/adoption-2026-12-15.md` for the adoption record.

## docs/architecture.md — Local stage-handoff implementation and adoption

`task_files.stage_bundle` shares the ordinary archive writer and preserves the
previous bundle bytes, including normalized implicit parent directories. The
remaining output-side extraction/capture steps and input registration are current
implementation, not declared redundant by this change. Existing database formats,
container mounts and isolation controls are unchanged. All sixteen offline regression
groups passed (450 events); see [the dated source evidence](https://github.com/MBroholm/software-factory/blob/83917d14577d87469f11bd292db9ea8d0a00aa2b/evidence/local-stage-handoff.json).
Installed source hashes match commit `4bdac40`; all four workflows are owner-published
and runner health is HTTP 200. See [adoption evidence](https://github.com/MBroholm/software-factory/blob/83917d14577d87469f11bd292db9ea8d0a00aa2b/evidence/local-stage-handoff-adoption.json).
A genuine task observation remains open.

## docs/architecture.md — Refinement-only coordination adoption introduction

## Refinement guard versus runner coordination

**Owner-published and scheduled polling verified, 2026-12-09:** only Refine reads/writes the n8n
control row. The existing table and `key: global` are retained as stored names;
the row now belongs to refinement alone. No extra row or database is introduced.
An uncertain refinement failure keeps its row held for inspection, stopping further
refinement without stopping Reserve, Collect or Track. The adopted provider-only
exception handles four confirmed generation 503s: post an execution-specific
failure notice, confirm Refining → Ideas, complete the issue lease and release the
owned table guard after readback. Later polls may retry Ideas. Other errors and
unknown writes remain held; see [refinement fallback](https://github.com/MBroholm/software-factory/blob/83917d14577d87469f11bd292db9ea8d0a00aa2b/docs/gemini-fallback.md).

## docs/architecture.md — Coordination rollout, discovery and maintenance changes

A failed read ends its poll. For Refine, failure after guard acquisition can leave
that guard held: later polls may take the already-held branch and report success
without discovering new work. Execution `10727` demonstrated this; its specific
owner-authorized release is recorded in [the stability evidence](https://github.com/MBroholm/software-factory/blob/83917d14577d87469f11bd292db9ea8d0a00aa2b/evidence/stability-window-2026-12-13.json).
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
[the adoption steps](https://github.com/MBroholm/software-factory/blob/83917d14577d87469f11bd292db9ea8d0a00aa2b/docs/operations.md#runner-coordination-update--2026-12-09).

## Initial discovery ordering — adopted 2026-12-14

Refine places initial read-only discovery and candidate validation
before conditional guard acquisition. It still skips an existing hold. Successful
discovery is restored after acquisition for the unchanged candidate loop; current
issue/source/history checks still run before writes. An initial read failure stops
without acquiring or releasing anything. Failures after acquisition retain the
current conservative hold behavior. Owner import/publication and fresh polls are
recorded in [adoption evidence](https://github.com/MBroholm/software-factory/blob/83917d14577d87469f11bd292db9ea8d0a00aa2b/evidence/discovery-before-guard-adoption.json).
See [the current procedure](https://github.com/MBroholm/software-factory/blob/83917d14577d87469f11bd292db9ea8d0a00aa2b/docs/operations.md#discovery-read-failure-fix--adopted-2026-12-14).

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

## docs/architecture.md — Snapshot consolidation adoption and next-increment narrative

The current source shares task snapshot handling through
`factory/executor/task_files.py`; the runner's duplicate implementation has been
removed. This increment does not change stored formats or require history
migration. It is deployed, natively qualified and resumed as of 2026-12-08;
the owner has published all four workflows and subsequent polls succeeded. Details are in
the session handoff and [snapshot evidence](https://github.com/MBroholm/software-factory/blob/83917d14577d87469f11bd292db9ea8d0a00aa2b/evidence/shared-task-snapshots.json).

The [standalone SVG](https://github.com/MBroholm/software-factory/blob/83917d14577d87469f11bd292db9ea8d0a00aa2b/docs/architecture.svg) shows the same service boundaries. The
remaining design questions concern the local stage handoff, recovery/inspection,
record responsibilities and startup procedure. Their current implementations are
not permanent requirements; see [known limits](https://github.com/MBroholm/software-factory/blob/83917d14577d87469f11bd292db9ea8d0a00aa2b/docs/simplification-plan.md#remaining-limits).

## docs/architecture.md — Earlier maintenance contract, qualification and correction snapshots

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
is introduced. Legacy evidence requires full probes. See the [operator procedure](https://github.com/MBroholm/software-factory/blob/83917d14577d87469f11bd292db9ea8d0a00aa2b/docs/operations.md#qualification-reuse--adopted-2026-12-14)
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

## docs/operations.md — Opening adoption status

The source now combines runner and executor. Follow [the adoption checklist](https://github.com/MBroholm/software-factory/blob/83917d14577d87469f11bd292db9ea8d0a00aa2b/evidence/maintenance/adopt-combined-runner.md)
for dated qualification, remount recovery and owner publishing records. This is
the maintained command guide, not a live health dashboard. The source still has
substantial startup/recovery machinery; [remaining limits](https://github.com/MBroholm/software-factory/blob/83917d14577d87469f11bd292db9ea8d0a00aa2b/docs/simplification-plan.md#remaining-limits)
are recorded for submission. A documented responsibility does not require keeping its current implementation.

## docs/operations.md — Terminal-result reconciler adoption example

A completed result can still retain an unresolved Docker hold or publication.
The terminal-result reconciler fix was deployed during the supervised
[issue #56 reboot recovery](https://github.com/MBroholm/software-factory/blob/83917d14577d87469f11bd292db9ea8d0a00aa2b/evidence/maintenance/issue-56-reboot-recovery-20261217.md).
That run required explicit stopped-container and original-request reconciliation;
the fix does not make `recover` release held tasks or replay rejected writes.

## docs/operations.md — Ledger-device recovery deployment history

### Ledger device recovery: deployed 2026-12-12

The installed package required a separate manual ledger reacceptance on
2026-12-11 and 2026-12-12. The updated package was rebuilt, qualified and resumed
on 2026-12-12; installed source hashes match the reviewed files. The same
`recover` plan/apply command now includes the ledger check. No real reboot/remount
was manufactured after adoption, so the device-only path still relies on the
recorded fixture checks until the next genuine recovery. There are no workflow
JSON, database format or host dependency changes.

## docs/operations.md — Earlier ledger device repairs

blessing it. Earlier manual repairs remain recorded in
[December 11](https://github.com/MBroholm/software-factory/blob/83917d14577d87469f11bd292db9ea8d0a00aa2b/evidence/ledger-device-recovery-2026-12-11.json) and
[December 12](https://github.com/MBroholm/software-factory/blob/83917d14577d87469f11bd292db9ea8d0a00aa2b/evidence/ledger-device-recovery-2026-12-12.json).

## docs/operations.md — Maintenance contract selection and adoption

Owner direction, 2026-12-14: pause remembers which of the four bound workflows
were published. Resume preview lists currently saved versions; explicit apply may
publish those owner-reviewed versions for the previously active subset. Imports
remain manual. No task approval or merge is granted. This replaces the earlier
exact-version restoration contract; the `maintenance` prefix remains an alias.

The owner deployed this contract on 2026-12-14. Installed source, completed
publication targets and fresh successful polls were independently read back in
[adoption evidence](https://github.com/MBroholm/software-factory/blob/83917d14577d87469f11bd292db9ea8d0a00aa2b/evidence/current-saved-maintenance-adoption.json).
Historical evidence retains the earlier version-pinned procedure and outcomes.

## docs/operations.md — Coding-prompt extraction deployment

. The 2026-12-15 coding prompt
extraction was deployed with full native qualification and successful fresh polls;
see `evidence/maintenance/adoption-2026-12-15.md`.

## docs/operations.md — Maintenance polling/performance trial

The first operational trial completed with separately approved queue/guard
recovery. During a later two-hour observation gap, health timeouts and unstarted
poll accumulation recurred. The maintenance receipt proves exact-version
restoration, not ongoing service health. Full-history scans remain an observed
performance problem; see [the dated adoption record](https://github.com/MBroholm/software-factory/blob/83917d14577d87469f11bd292db9ea8d0a00aa2b/evidence/scheduling-maintenance-adoption.json).
Do not repeat queue cancellation or guard release automatically.

## docs/operations.md — One-time policy discovery adoption

Only installations predating policy discovery need a one-time adoption import:
rebuild/qualify normally, map workflows and
manually replace the existing unpublished Reserve workflow once with
`factory/local/mapped/operational/reserve.json`. Then resume and publish. This
one-time import introduces the discovery nodes; later runtime-only rebuilds use
the updated runner policy automatically.

## docs/operations.md — Old update-contract comparison

The owner remains responsible for reviewing imported/saved workflows before
apply. The command binds the four existing IDs; it never imports graphs or grants
task approval. The older version-pinned procedure and one-off receipt archival
remain in dated evidence as history, not current update instructions.

## docs/operations.md — Four-workflow coordination rollout and import trial

## Runner coordination update — 2026-12-09

Current recorded status: owner imported all four existing workflows; saved
execution parameters, connections and credential IDs verified against the tested
package using installed node defaults. Resume plan/apply and HTTP 200 health
passed. Owner published all four. Fresh executions `3838`–`3841` succeeded and
used the table only in Refine; later Refine `3842` also succeeded. Runner slot
empty/unheld and refinement row free at readback. The steps below document this
completed adoption and remain the procedure for a future reviewed update.

This package keeps the existing n8n row for Refine alone and removes table-guard
nodes from Reserve, Collect and Track. It includes the earlier Collect polling,
strict closure conditions and canvas layout. The earlier Collect-only import
candidate is superseded; review/import the four graphs together.

Private mapped artifacts are under `factory/local/mapped/operational/`:
`refine.json`, `reserve.json`, `collect.json`, `track.json`. They are generated
for review, never imported automatically. Versioned source is in
`factory/workflows/`; local saved IDs and credential references stay private.

After checks and owner review:

1. Unpublish all four workflows and let current work finish/collect. Confirm no
   active n8n executions, a free existing guard and an empty unheld runner slot.
   Investigate an old held guard/effect before import; do not reset it merely to
   adopt the change.
2. Manually replace the four **existing** workflows using their corresponding
   mapped files. Preserve workflow IDs, runner bearer, Gemini credential and
   Refine's existing table ID. Keep the existing table, row and `global` key.
   Do not add a second row or delete the table/history. Only Refine should have
   Data Table nodes; the other three should have none.
3. Check schedules and strict Boolean validation on Collect's closure branches
   (no loose type conversion). Then publish the four workflows yourself.
4. Observe successful polls. Reserve/Collect/Track must not read or change the
   refinement row. During a task, the runner slot remains occupied; unrelated
   Ideas may still be refined. Record actual issue/PR-linked behavior separately
   from fixture checks.

No runner rebuild, mount change or qualification run is needed to import these
workflow graphs. This applies to the workflow change itself; a host reboot or
missing mount still requires the separate recovery/readiness procedure above. The source helper `recover-failure-publication.py` now checks a
failed Collect workflow identity rather than a Collect table hold; it remains an
explicit owner maintenance tool, not automatic retry. A later source-image rebuild
uses the normal runtime update procedure. No old task approval or retry is granted.

## docs/operations.md — Packaged failed-task recovery adoption

The packaged recovery increment was adopted on 2026-12-13 through regular
pause/build/qualify/resume. Installed source hashes/help and the completed receipt
were independently read back; all four exact workflow versions/graphs were
restored and subsequent polls succeeded. See [adoption evidence](https://github.com/MBroholm/software-factory/blob/83917d14577d87469f11bd292db9ea8d0a00aa2b/evidence/packaged-task-recovery-adoption.json).
The host refuses a runner missing the module; it never uploads Python source or
falls back to the previous implementation. An older installation must adopt the
reviewed image first. No live task recovery was performed to test this.

## docs/operations.md — Packaged refinement-lease recovery adoption

The third case uses the same installed entry. The owner adopted it on
2026-12-13 with regular pause/build/qualify/resume. Read-only follow-up confirmed
matching installed source/help, passed private qualification evidence, exact
workflow version/graph restoration and fresh successful polls for all four
workflows. See [adoption evidence](https://github.com/MBroholm/software-factory/blob/83917d14577d87469f11bd292db9ea8d0a00aa2b/evidence/packaged-refinement-recovery-adoption.json).
No live lease recovery was exercised. Older deployments must rebuild and qualify
this reviewed package first; no workflow import or database migration is needed.

## docs/operations.md — Retired shared-guard coupling

In the earlier shared-guard graphs, a guard held by Reserve could also prevent
Track from observing a merged PR. That coupling is removed by the source update.
Inspect the recorded guard owner's failed execution, rather than assuming the
workflow responsible for the stale label failed. Reserve now skips repository
event history when complete issue discovery finds no eligible Approved work;
orphan Building issues still require reconciliation. Approved work still needs
complete event history before ordering or accepting a task.

## docs/operations.md — Retention scan fix and deployment

The 2026-12-14 source correction also keeps that background notifier alive when
its ledger scan fails before selecting any job. It logs the error class and uses
the existing sixty-second sweep retry; per-job failures retain their separate
backoff. This correction is deployed; installed source matched, qualification reused the
unchanged accepted collection, and resume restored all four reviewed workflows.
See [validation](https://github.com/MBroholm/software-factory/blob/83917d14577d87469f11bd292db9ea8d0a00aa2b/evidence/retention-scan-retry.json) and
[adoption evidence](https://github.com/MBroholm/software-factory/blob/83917d14577d87469f11bd292db9ea8d0a00aa2b/evidence/retention-scan-retry-adoption.json).

## docs/operations.md — One-time archived history reset

The owner authorized one archived fresh-history transition on 2026-12-12. This is
not a general recovery shortcut. Source implementation, reset completion and
post-deployment observation are recorded separately in the simplification plan
and session handoff. Historical task evidence remains valid in GitHub and dated
repository records even when it is no longer present in the new live ledger.

## docs/operations.md — Installed qualification controller adoption

The owner adopted this controller on 2026-12-13 through the normal idle
pause/build/qualify/resume sequence, with installed/native hash readback. See
[adoption evidence](https://github.com/MBroholm/software-factory/blob/83917d14577d87469f11bd292db9ea8d0a00aa2b/evidence/explicit-native-controller-adoption.json).
Run all native stages for changed packages as before; offline equivalence tests
cannot replace them.
No workflow import, credential change, state migration or manual publication is
needed. Older images without the controller must be rebuilt first; no uploaded
controller fallback is provided.

## docs/operations.md — Idle polling observation and discovery-fix adoption

## Polling stability observation — 2026-12-13

A successful scheduled execution can take the already-held branch without doing
new refinement. Inspect the guard owner as well as health and latest poll status.
Execution `10727` failed during read-only discovery before selecting an issue,
leaving busy held. Later polls succeeded but skipped discovery. After terminal
execution/no-writer/no-write checks and explicit owner authorization, only that
row's busy field was released. Fresh Refine cycle `10755` completed and released
normally. This case does not authorize future resets; reconcile each exact case.

The temporary private observation completed three hours with 180 samples on
2026-12-13; assessment on 2026-12-14 passed the sampled idle-polling checkpoint.
There were no sampling gaps/unavailable sources, health failures, new workflow
errors or stranded guards. Median health was 31.6 ms, maximum 97.6 ms; the ledger
remained 110592 bytes / 14 advanced events. Queues of up to two executions were
sampled, then cleared while all four workflows advanced. The final queue was empty.
See [assessed evidence](https://github.com/MBroholm/software-factory/blob/83917d14577d87469f11bd292db9ea8d0a00aa2b/evidence/stability-window-2026-12-13.json).

The collector stopped automatically. Raw status/samples remain private under
`factory/local/stability-20261213/`; no observer is needed for routine operation.
This was sampled idle polling after a specific authorized recovery, not a coding
load trial or proof of general unattended reliability. The original unconfirmed
read/error path remains unexplained. No automatic release, qualification shortcut,
additional history clearing or runtime change follows from this assessment.

## Discovery-read failure fix — adopted 2026-12-14

The adopted Refine graph checks the existing row, skips a held row, then
reads and validates the initial issue pages before acquiring ownership. A timeout,
HTTP error, malformed/incomplete page or conflicting candidate state stops at
that point with the original idle row unchanged. A later fresh poll may attempt
new discovery; it does not replay the failed execution. Acquisition remains a
conditional update with receipt/readback checks. A competing hold is never
replaced or released. Issue-specific reads, source validation and all writes
still require confirmed ownership; failures there retain the hold as before.

Broker read failures now expose only a bounded category (`timeout`, `connection`,
`invalid_response`, `http_status`, `unavailable`), original request identity and
upstream status when known. Refine's failed discovery node includes those safe
fields. Exception text, tokens and arbitrary response bodies are not copied into
that error. Read retention remains bounded in memory and write intents/unknown
results remain durable. Malformed read pages yield an explicit failed-read receipt
rather than an unhandled server exception. No write retry or automatic guard
reset is added.

The owner manually imported Refine under its existing ID and mappings, qualified
and resumed the runner, then published the reviewed graph. Current publication
and fresh polls confirm that the previously reviewed saved Refine version remains
active. See [adoption evidence](https://github.com/MBroholm/software-factory/blob/83917d14577d87469f11bd292db9ea8d0a00aa2b/evidence/discovery-before-guard-adoption.json).
No deliberate live failure was injected; failure cases remain isolated-test
evidence. The other three graphs were unchanged. Future reviewed updates use the
current-saved [pause/import/resume procedure](https://github.com/MBroholm/software-factory/blob/83917d14577d87469f11bd292db9ea8d0a00aa2b/docs/operations.md#intentional-workflow-changes); the
earlier one-off paused-receipt archival is retained only as dated adoption history.

## docs/operations.md — Qualification reuse adoption trial

The first qualification after installing this change runs the full probes:
legacy evidence has no private-input binding. Successful full qualification adds
that binding to its existing private evidence file only after workspace return.
Changed sign-in/bootstrap inputs or invalid native identity require full probes;
uncertain work still blocks progress. Full probes reload the gateway credentials
before observing model access, using `restart --no-deps` so Compose does not restart
the deliberately stopped runner through its dependency rule. No old evidence is retroactively bound or renewed.

Use the existing pause/build/qualify/resume sequence. For adoption, keep workflows
paused after the first successful full qualification and run `manage.py qualify`
again. Expect `native_evidence_reused: true`, `new_model_calls: 0` and unchanged
collection/timestamps, then run resume preview and explicit apply. No workflow
import is needed. The full-then-reuse deployment trial passed; see
[adoption evidence](https://github.com/MBroholm/software-factory/blob/83917d14577d87469f11bd292db9ea8d0a00aa2b/evidence/qualification-reuse-adoption.json).

## docs/operations.md — QA/shutdown/question/fallback adoption and issue 54 incidents

## QA feedback extension — adopted (2026-12-16)

`docs/qa-feedback.md` describes the adopted issue-comment version.
the owner posts corrections on a Your QA issue before replacing Your QA with
Approved. A fresh approved revision reuses the verified branch and PR; current
verification is published in a new issue result comment. Closed/edited PRs,
changed branch heads, missing feedback or changed task source stop processing.
The owner authorized this separate import/rebuild batch on 2026-12-16; full native
qualification and resume passed. See `evidence/qa-feedback-adoption-2026-12-16.json`.
A genuine QA-return demonstration remains. No task approval is implicit.


## Completed-result shutdown correction — adopted 2026-12-16

`evidence/maintenance/completed-task-restart.md` describes the correction selected after issue
#42 / PR #43 recovery. Terminal results retain their outcome and publication
state at shutdown; fresh all-job stop proofs are still required. After startup,
new admission remains paused, but existing Collect publication may drain that
exact completed result if ownership, package readiness and independent GitHub
policy all pass. Owner cancellations, holds and uncertain writes remain blocking.
Owner-authorized idle pause/rebuild/qualify/resume adoption passed, with installed
source matching and all four fresh polls successful. See
`evidence/completed-task-restart-adoption-2026-12-16.json`. No workflow import
was needed. Unpublished
workflows do not run, and the correction never resumes admission automatically.


## Question publication correction — adopted 2026-12-16

`evidence/maintenance/question-publication-fix.md` describes the narrow authorization correction
for a terminal task publishing its own Waiting question. It keeps normal source,
approval, marker, effect and stopped-proof checks; no new task is admitted or
approved. The source change passed 297 runner tests and owner-authorized idle
pause/rebuild/qualify/resume adoption, installed-source readback and fresh polls.
See `evidence/question-publication-adoption-2026-12-16.json`. No graph import was
needed, and old denied requests are not automatically replayed.


## Gemini refinement fallback — adopted 2026-12-16

`docs/gemini-fallback.md` describes the adopted update. Runner rebuild, existing-ID
Refine import, qualification, resume, source/graph readback and fresh polls passed;
see `evidence/gemini-refinement-adoption-2026-12-16.json`. No live fallback call
was injected; qualification reused accepted native evidence.
After three primary generation 503s, it counts and tries Gemini 3.1 Flash-Lite once.
Four confirmed 503s publish an execution-specific notice and return the issue to
Ideas before checked guard release. A later scheduled poll may retry normally,
with the same four-call limit in its new execution. No manual retry request is
needed; prolonged outages can produce repeated calls/comments. Do not approve
an unrefined failure or replay an old execution. Unknown writes, changed source,
counting failures, long Retry-After and other errors still require inspection.
Adoption needs the updated runner and existing-ID Refine import before qualification
and resume; this is not a Compose-only update.


## Issue #54 candidate evidence and later harness failure

The candidate-evidence compaction is observed installed: #54's next retry stored
its candidate and reached verification. It then hit an intermittent refinement
simulator heap OOM (622 passed, one errored). The local test-only correction and
exact retained-work adoption steps are in `evidence/maintenance/refinement-harness-memory.md`.
This repair must be explicitly included in a new refinement and owner approval;
a runner rebuild or simple unchanged retry alone does not update the retained
repository test file. Original failures/history remain intact.


### #54 recovery completed — 2026-12-17

Issue #54 / PR #67 is complete: owner merged verified head
`e750300f4cc759a048672366ecea34593b021e4a` as
`8e8a3c3776460c15cd23f44b31b13fd882fdf9b7` on 2026-12-17 at 12:19:31 UTC.
The final attempt passed 623 checks; Done and retained Flagged were read back.
The owner reported successful real-browser testing; the assistant did not repeat
that browser acceptance. This is one genuine task across three attempts, including
the preserved evidence-size and intermittent harness OOM failures. The new
refinement captured owner repair comment 7805298298 and received fresh approval.
The final harness matches main's exact reviewed patch. See
`evidence/issue-54-save-resume-completion-20261217.json`.

Earlier retry instructions describe the recovery sequence and are no longer
pending adoption for #54.

## docs/compose-setup.md — Retired-deployment clean-install warning

For the combined runner refactor, first read [adoption status](https://github.com/MBroholm/software-factory/blob/83917d14577d87469f11bd292db9ea8d0a00aa2b/evidence/maintenance/adopt-combined-runner.md).

The factory now builds and starts with:

```sh
docker --context factory-isolated compose up -d --build
```

Run commands from this checkout. This is the new **clean-install** design; do not
run it on the current deployment until that deployment has been retired. No state
migration is provided. Keep your GitHub token files and ChatGPT sign-in.

UI and workflow mapping can be tried from the local checkout. Before an ordinary
task trial, put this implementation on the target repository's default branch so
the agent's checkout contains the regression suite. Building local images does
not put source files into GitHub; no commit hash is required by workflow binding.

## docs/compose-setup.md — Image-input and prompt extraction adoption

That image-input increment did not shorten qualification. The later reuse path
below avoids recollection only when protected evidence and private inputs match;
gateway identity, executor code and execution policy retain their admission checks. The owner adopted these image inputs on
2026-12-13; installed artifacts, native evidence, exact publication restoration
and fresh polls were read back. See [validation evidence](https://github.com/MBroholm/software-factory/blob/83917d14577d87469f11bd292db9ea8d0a00aa2b/evidence/independent-image-inputs.json)
and [adoption evidence](https://github.com/MBroholm/software-factory/blob/83917d14577d87469f11bd292db9ea8d0a00aa2b/evidence/independent-image-inputs-adoption.json).

The adopted 2026-12-15 prompt extraction adds `factory/prompts/` to the trusted
runner/initializer image inputs, including the packaged runner build context.
Coding instructions are read from that image, not from the task checkout. This
change passed the Compose rebuild, installed-source readback and full native
qualification. See `evidence/maintenance/adoption-2026-12-15.md`.

## docs/compose-setup.md — Clean-install, controls and verifier deployment observations

## Validation evidence and limits

The clean Compose path was first checked with isolated synthetic inputs, disabled
task admission and no provider/GitHub calls. Cold start and rebuild preserved
service keys, n8n settings/data and runner history. The owner then completed the
volume-based clean-install trial on 2026-12-04: host quota setup, n8n credentials
and manual import, native qualification/resume and issue #29/PR #30 through merge
and Done. See [the dated handoff](https://github.com/MBroholm/software-factory/blob/83917d14577d87469f11bd292db9ea8d0a00aa2b/evidence/session-handoff.md) for the dated clean-install record.
That is evidence of this installation, not portability to an arbitrary host.

The runner/executor consolidation and later Node verifier were adopted on that
installation with separate regression and native checks. Issues #36/PR #37 and
#38/PR #39 predate independent Node game-test discovery; historical results stay
unchanged. Issue #40/PR #41 later reached owner merge and Done with eight Node
product checks in its independent verifier; see [the task evidence](https://github.com/MBroholm/software-factory/blob/83917d14577d87469f11bd292db9ea8d0a00aa2b/evidence/issue-40-turn-score.json).
The 2026-12-13 regular pause/resume cycle restored all four versions and passed
healthy readback; see [controls evidence](https://github.com/MBroholm/software-factory/blob/83917d14577d87469f11bd292db9ea8d0a00aa2b/evidence/regular-pause-resume.json).
Other historical lifecycle/isolation acceptance items are not closed
by the clean trial. Current source updates preserve existing named volumes; they
do not migrate or replace a retired deployment. Follow
[the working plan](https://github.com/MBroholm/software-factory/blob/83917d14577d87469f11bd292db9ea8d0a00aa2b/docs/simplification-plan.md) for further simplification.

## Qualification reuse — adopted (2026-12-14)

After installing this change, the first `manage.py qualify` runs full native probes
because older evidence does not bind private inputs. While still paused, repeat
qualify: unchanged accepted evidence should report `native_evidence_reused: true`
and `new_model_calls: 0`, retaining collection/timestamps. Then preview/apply resume.
No workflow import is needed. See [operations](https://github.com/MBroholm/software-factory/blob/83917d14577d87469f11bd292db9ea8d0a00aa2b/docs/operations.md#qualification-reuse--adopted-2026-12-14)
for invalidation and checks; the full-then-reuse deployment trial passed.

## docs/workflow-review.md — Workflow comprehension and import checkpoint

**QA feedback adopted — 2026-12-16:** owner issue comments plus fresh Approved
authorization continue the same branch and PR. Rebuild, existing-ID imports, full
native qualification and resume passed under explicit owner authorization. See
`qa-feedback.md` and `evidence/qa-feedback-adoption-2026-12-16.json`. Issue #42 / PR #43 later demonstrated a QA revision with supervised publication
recovery; see `evidence/qa-feedback-recovery-2026-12-16.json`. Owner visual QA and
merge remain; older observations below retain their dates.

This 2026-12-14 review addresses the owner's current priority: understanding the
n8n canvases. The revised graphs were imported under owner authorization on
2026-12-15, rebuilt/qualified and resumed with successful fresh polls. Exported
source artifacts remain inactive by default. See `evidence/maintenance/adoption-2026-12-15.md`.

## docs/workflow-review.md — Band rename and removed-copy explanation

Reserve and Track now have named bands for their recovery/cancellation paths and
an explicit **End this poll** band. Their old “Confirm and release” heading implied
that they released the task slot; that was misleading. Collect owns that release
with runner validation. Refine's acquisition/release refers to its separate row.

## docs/workflow-review.md — Canvas increments, counts, candidate work and adoption results

## What changed in this increment

- Reserve/Track use purpose-based numbered bands instead of a creation-order grid.
  Collect keeps its outcome bands but orders nodes by connected traversal.
- Refine presents its ordinary route before the owner-answer branch. Stage names
  explain the different guard and task ownership; the old US2 banner is replaced
  by a route/import guide. Existing node notes remain available on the nodes.
- Track's `Read ledger snapshot`, `Recheck ledger snapshot` and `Final ledger snapshot`
  were pure single-input copies. Their predecessors already produce the same
  authenticated snapshot. The three copies are removed and their consumers,
  including broker expressions, reference those predecessors directly.
- First canvas-pass counts (`c83c37f`): Refine 106 unchanged; Reserve 58 unchanged; Collect 167
  unchanged in the first canvas pass (166 after the follow-up below); Track 79 → 76. Stage notes are additional visual guides, not execution
  nodes. Counts alone do not measure understandability.

This is a first concrete canvas improvement, not a claim that every remaining
node name or all remaining Collect nodes are necessary forever. Existing executable
names are mostly retained to avoid broad expression churn in a presentation pass.
The stage titles now provide the plain-language route around them.

## Further simplification candidates

Review a complete outcome path before deleting more checks. The largest remaining
canvas is Collect; its verified-work path and alternate question/failure paths
are a useful next discussion. Moving them into a single large Code node would
hide the writes and checks rather than explain them.

The adopted empty Refine follow-up lets validated empty discovery
end read-only, while candidates still acquire the guard before inspection.
`evidence/maintenance/refine-empty-poll.md` explains the separate no-work paths and concurrency
checks. A fresh operational poll verified this read-only path on 2026-12-15.

## Review and adoption

See [validation evidence](https://github.com/MBroholm/software-factory/blob/83917d14577d87469f11bd292db9ea8d0a00aa2b/evidence/workflow-clarity.json). Generator checks,
executable comparison, isolated regression and pinned-n8n VM expression checks
are distinct from visual acceptance in n8n and live workflow execution. The local
HTML canvas preview is a review aid; its straight-line edges are not n8n routing.
The initial source-review increment made no operational changes. The owner later
authorized the 2026-12-15 API import batch; existing workflow IDs and bindings
were preserved. Full native qualification, publication and fresh polling passed.
Future graph changes retain owner review/import authorization. Visual feedback on
the new bands remains welcome and is not an outstanding deployment gate.


## Collect successful-build follow-up

The owner had no time for a joint walkthrough and authorized independent review.
`evidence/maintenance/collect-success-path.md` traces one successful task through the revised bands.
One redundant closure branch was removed; fresh reads and all write/receipt/release
checks remain. `Done ready` is now `Successful build ready`. Collect's local source
has 166 executable nodes and ten numbered bands. Import and post-import polling
were completed on 2026-12-15; no immediate owner action is required.


## Remaining-path review completed locally

`evidence/maintenance/collect-other-paths.md` covers questions, failures and closure. Those
execution paths are unchanged; their checks have distinct responsibilities and
notes now explain them. Closure Done records an owner-closed, stopped/reconciled
task; it is not proof of a merged successful build. At that review checkpoint,
Refine had 107 executable nodes after its empty-poll change; Collect had 166.
Those planned reviews, import and post-import polling verification are complete. Owner feedback may identify further work; no
further reduction is currently selected.


## Adopted refinement fallback — 2026-12-16

Refine currently has 124 executable nodes in eight numbered bands. Band 4 includes
three primary generation attempts and one separately counted fallback. Band 5
handles four confirmed 503s through a failure notice and checked return to Ideas;
band 6 publishes successful refinement, band 7 handles owner answers, and band 8
releases acknowledged work. Later polls may retry Ideas normally. Partial or
uncertain effects still hold. Owner-authorized import, installed source/graph
readback, qualification/resume and fresh polls passed. Live fallback provider
access/quality remain unobserved; see `docs/gemini-fallback.md` and
`evidence/gemini-refinement-adoption-2026-12-16.json`.

## docs/qa-feedback.md — QA adoption and completed conflict/rework examples

The extension was adopted under explicit owner authorization on 2026-12-16.
Rebuild, existing-ID workflow imports, full native qualification and resume passed;
see `evidence/qa-feedback-adoption-2026-12-16.json`. A genuine QA revision
subsequently reached Your QA with supervised publication
recovery; see `evidence/qa-feedback-recovery-2026-12-16.json`. Owner visual QA and
merge remain.

A later genuine example, #53 / PR #66, resolved an equivalent harness-fix merge
conflict through owner issue feedback and fresh QA approval. The revised head
9f1df06 passed 619 checks, was owner-merged as d12666f and reached Done. See
`evidence/issue-53-endgame-completion-20261217.json`; earlier OOM attempts and
supervised recovery remain part of that one task's history.

## docs/qa-feedback.md — Compatibility/change framing and adoption/incident records

No database migration, new service, credential or second operating mode is added.
The existing reservation contract gains optional review context and the already
reserved `rework` authorization kind now has concrete validation. Old task payloads
remain valid. Missing or foreign predecessor responses fail closed.

## Adoption and evidence

See `evidence/qa-feedback-extension.json` for isolated tests, real disposable Git
remotes, generated workflow journeys and pinned-n8n parameter evaluation. Fake
execution/GitHub responses in journeys are explicitly fixtures; they are not a real
model implementing a user's review or another genuine task.

For future owner-authorized updates: pause/drain, rebuild the runner, map/check and import the
four updated graphs under their existing IDs, qualify and preview/apply resume.
The coding instructions changed and are part of execution identity, so expect full
native qualification for this package. Existing volumes, task records and branch
history are preserved. The implementation and adoption are separately recorded in the evidence files.

Finally exercise one genuine task: let it reach Your QA, post a small observable
correction and reapprove, verify the same branch/PR receives the tested change,
then perform owner review/merge. Record issue/PR links, both attempt IDs, old/new
verified heads, the captured feedback and any intervention. Claim the extension
as demonstrated only after that run; repeated attempts are not additional tasks.

## First genuine QA return: publication incident (2026-12-16)

Issue #42 / PR #43 captured the owner's feedback and produced an independently
verified descendant on the same branch and PR. Collect then stopped: the broker
serialized the full attempt twice, exceeding its 256 KiB policy-input limit.
The request was denied before GitHub dispatch. Later polls correctly retained the
pending comment rather than blindly repeating it. The source fix removes only the
redundant tracking copy for attempt-scoped writes; guard-scoped tracking still gets
its record. Fifteen offline broker tests and read-only reproduction against the
real attempt passed. The runner fix was subsequently deployed under owner authorization, and occupied
preflight passed with the unchanged executor package. The original blockage is
recorded in `evidence/qa-feedback-publication-incident-2026-12-16.json`.
Deployment readback: `evidence/qa-feedback-broker-fix-deployment-2026-12-16.json`.

The owner then authorized exact result publication and QA handoff, plus temporary
unpublish/drain and exact-version restore of all four workflows. Seven offline
recovery controls passed before application. The original pre-dispatch denial was
preserved, normal broker authorization was rechecked, and comment `7769885587`
was published once and read back exactly. Label transitions and all-job stopped-
proof release returned the issue to Your QA. Normal protected resume restored
admission and the original workflow versions were restored.

Restarting the runner had also applied its service-shutdown cancellation marker to
this already-completed attempt. Recovery preserved that marker in an audit event
and cleared only this exact maintenance marker after fresh stopped-job proofs and
owner authorization to complete publication. Owner cancellation remains refused.
This shutdown behavior remains a follow-up; it was not silently changed here.

`evidence/qa-feedback-recovery-2026-12-16.json` records the real issue/PR-linked
QA revision and its supervised recovery. This demonstrates retained feedback and
the same branch/PR path with intervention, not autonomous end-to-end reliability.
The recovery helper under `evidence/recovery/` is a dated, exact-attempt artifact;
it is not an automatic retry or a general operator command.


The completed-task shutdown correction was subsequently implemented and adopted
on 2026-12-16. See `evidence/maintenance/completed-task-restart.md` and
`evidence/completed-task-restart-adoption-2026-12-16.json`. This supersedes the
pending-shutdown-follow-up status of the recovery account above, without changing
its record of the intervention that was necessary at that time.

## docs/state-records.md — Inventory review checkpoints

The original inventory was checked through `83f34ae`; the 2026-12-14 review below
rechecked the current handoff and recovery code at `0c95845`. No stores were
merged or migrated. This is a source review, not a fresh inspection of live databases. Further simplification is open in
[the working plan](https://github.com/MBroholm/software-factory/blob/83917d14577d87469f11bd292db9ea8d0a00aa2b/docs/simplification-plan.md).

## docs/state-records.md — Issue 36 retry example and consolidation review

## One concrete example

Issue #36 had a failed attempt when the model route returned 502. A later
owner-approved attempt produced the game and passed independent verification.
The failed attempt remains part of its history.

```mermaid
flowchart LR
    Issue[Issue 36: approved task] --> Attempt[Successful retry attempt]
    Attempt --> Agent[Agent job: stopped]
    Agent --> Candidate[Candidate 0471ab2]
    Candidate --> Verifier[Verifier job: stopped, checks passed]
    Verifier --> Push[Confirmed push of 0471ab2]
    Push --> PR[PR 37: owner merged]
    PR --> Done[Track: Done]
```

The attempt links the agent and verifier execution references. The job registry
holds their actual container identities and stopped evidence. The verification
record binds the candidate's tree/content hash to those checks. Publication
receipts bind the push and PR to that candidate. These are complementary records,
not separate implementations of the product task. See the
[incident and successful retry evidence](https://github.com/MBroholm/software-factory/blob/83917d14577d87469f11bd292db9ea8d0a00aa2b/evidence/issue-36-model-and-collection-failure.json).

## Current simplification decision

Retain the existing ledger and job registry formats for this increment. Their
logical responsibilities remain useful even if a future version stores them in
one SQLite file. Changing the schema would require a history/ownership migration. Keeping formats
for a bounded handoff change is not a permanent decision against consolidation;
first identify which duplicate writes, lookups or operator decisions it removes.

The concrete duplication removed here is task snapshot validation and transfer.
Runner preparation, agent capture and verifier input now use one implementation
in `factory/executor/task_files.py`. Receipt formats, IDs, history and publication
rules are unchanged. Fixing nested-directory handling or archive validation now
requires changing one implementation.

A future record consolidation must specify how old completed attempts, unknown
writes, stopped proofs and the history fence survive, and show what code or
operator decisions it actually removes. This inventory is not permission to
rewrite databases or delete records.


Routine GitHub read observations are retained only in the broker's bounded
process-local cache (five minutes / 256 entries / 8 MiB encoded data). They are
not appended to `advanced_events`. Expired or evicted read receipts can return
404, and a repeated GET safely refreshes the observation. External writes and
task evidence retain their durable reconciliation/anti-rewind behavior. The
owner-authorized 2026-12-12 fresh-history transition keeps the previous live
stores and n8n executions in a private archive; dated genuine-run evidence and
GitHub issue/PR links remain historical evidence, not entries in the fresh store.

## Record consolidation review — 2026-12-14

Keep the two current formats for now. Moving tables into one file would remove
one database path, but would leave both state machines, validators and recovery
rules. No current operator action is removed: `manage.py inspect` already joins
their meaning into a bounded diagnostic view. The earlier full-history polling
problem was addressed by keeping read observations in a bounded cache; it is not
evidence that these two remaining stores must be merged.

One task explains the apparent repetition. Before the agent can launch, the worker
records its execution reference in the attempt (`Worker.run`'s registration
callback, then `Ledger.phase`). `StageExecution._stage` subsequently uploads input,
registers the job and asks the local execution adapter to start it. The registry
records the actual container lifecycle. If interrupted between these steps, the
runner must distinguish a recorded intent from an actual launch. The reference
in both stores provides that comparison; copying fewer fields alone would not
remove the uncertain-launch problem.

After tests, the ledger retains which exact candidate was verified and whether
push/comment/PR effects were confirmed. The registry retains job identities and
stopped proofs. Task release checks all registered stopped proofs and confirmed
effects. The retention notifier then conveys that durable release to the job
module; a lost acknowledgement is read back before retrying. This is an ownership
handoff, not a second decision that a task is Done.

| Candidate | Concrete reduction | Remaining cost / current decision |
| --- | --- | --- |
| Put existing tables in one SQLite file | One fewer path/connection target | Both schemas and rules remain; current exact-schema checks and retained identity/fence bindings need migration. No demonstrated operator benefit. |
| Remove attempt execution references | Fewer repeated IDs | Loses the attempt's pre-launch intent and exact stopped-job comparison; not an equivalent replacement. |
| Share one transaction across job and attempt state | Could combine some local writes | Does not make Docker or GitHub effects atomic; launch/write intents, reconciliation and recovery still exist. Requires a specific redesigned handoff, not just moving files. |
| Keep formats with one diagnostic view | Existing `manage.py inspect` answers the operator's questions | Already implemented; no migration or extra store. Retain while a measurable duplication is absent. |

Reopen consolidation when a specific duplicate validator/write path or operator
step can be removed with an explicit preservation strategy for completed attempts,
unknown effects, stopped proofs and the history fence. This is a bounded current
decision, not a claim that the overall factory cannot be simplified further.

The review found one smaller actionable defect: a scan-level retention failure
used an undefined `job` variable in its background exception handler. Source now
logs that failure and waits for the next sweep without inventing a job-specific
backoff. Per-job deferral, durable acknowledgement and eligibility rules remain.
See [retention retry validation](https://github.com/MBroholm/software-factory/blob/83917d14577d87469f11bd292db9ea8d0a00aa2b/evidence/retention-scan-retry.json). The source review itself changed no operational state or history. The owner
subsequently authorized deployment; installed hashes, accepted-evidence reuse and
healthy resumed readback passed. See [adoption evidence](https://github.com/MBroholm/software-factory/blob/83917d14577d87469f11bd292db9ea8d0a00aa2b/evidence/retention-scan-retry-adoption.json).

## docs/gemini-fallback.md — Fallback selection and deployment

Deployed under owner authorization on 2026-12-16 as source `21eb516`.
Idle pause/drain, runner rebuild, mapped existing-ID Refine import, qualification,
resume and fresh polls passed. Saved graph, credential IDs and installed source
were read back; the other three workflow versions stayed unchanged. See
`evidence/gemini-refinement-adoption-2026-12-16.json`. No old execution was replayed
or existing guard reset. Qualification validated reuse of accepted native evidence;
no new native model observations were collected.

The owner subsequently selected Ideas return with ordinary scheduled retries,
replacing the unadopted Stuck design in source commit `2acb234`. The project brief
uses Stuck for coding-agent/verification failures; these remain unchanged.

## docs/gemini-fallback.md — Fallback change checklist and adoption

## Change checklist

- Purpose: reduce transient model failures and stop confirmed exhaustion from
  blocking unrelated work indefinitely.
- Source: `factory/scripts/refinement-runtime.cjs`, `build-refine.cjs`,
  `refinement-notes.cjs`, `broker-policy.cjs`, `broker-workflows.cjs`, and runner
  `broker_policy.py` / `github_broker.py`.
- Packaged artifact: inactive `factory/workflows/refine.json`; other workflow
  artifacts remain unchanged.
- Checks and source hashes: `evidence/gemini-refinement-retry-validation.json`.
- Adoption (completed; procedure for future reviewed changes): review the generated
  Refine workflow, pause/drain while idle,
  rebuild services, map/import the reviewed Refine artifact into its existing bound
  workflow ID while unpublished, qualify, preview resume, then explicitly apply
  resume. Preserve the existing runner/Gemini credentials and table mapping.
  Imports remain manual unless separately authorized for this deployment.
- [x] Adoption readback: fresh polls and installed source/publications verified.
  A controlled provider fixture or natural issue-driven fallback must establish live
  provider compatibility; offline fixtures are not a real Gemini response or genuine task.

## docs/gemini-fallback.md — Provider model references, deployment outcome and evidence limits

## Model choice and evidence limits

Google lists Gemini 3.1 Flash-Lite as a stable model with structured output and
thinking support: https://aistudio.google.com/docs/models/gemini-3.1-flash-lite.
Its bounded retry guidance is https://aistudio.google.com/docs/troubleshooting#retry-strategy.
The fallback is a fixed source choice, not a caller-selected model or provider framework.
Current credential access, live capacity and refinement quality on this fallback
have not been measured. Existing primary-model quality evidence does not establish
fallback quality; every produced refinement still requires owner review.

Deployment updated only the bound Refine graph and restored the previously active
workflow subset. No task approval, credential change, history deletion or old-hold
repair occurred. The separate missing failure-log issue remains open.

## docs/permissions.md — Operational adoption claim

These are the combined-runner source boundaries; operational adoption and owner publishing are
complete as recorded in [the adoption checklist](https://github.com/MBroholm/software-factory/blob/83917d14577d87469f11bd292db9ea8d0a00aa2b/evidence/maintenance/adopt-combined-runner.md). GitHub credentials remain in runner; provider sign-in remains in gateway.

## docs/workflow-mapping.md — Four-workflow import status

There is one workflow format and runner architecture. No mode or generation
variable is required. In current source only Refine uses the existing control
table; Reserve, Collect and Track have runner-owned coordination and no table
references. The owner imported/published all four as one package; saved-version comparison
and fresh scheduled polling passed. Future updates must not mix shared-guard and refinement-only
versions.

## docs/review.md — Product completion snapshot

**Latest recorded product completions, 17 December:** [#57–59 / PRs #70–72](https://github.com/MBroholm/software-factory/blob/83917d14577d87469f11bd292db9ea8d0a00aa2b/evidence/issues-57-59-completion-20261217.json)
reached owner merge and Done. #58 demonstrated same-PR desktop-layout rework;
final verified heads match all three merges. This is task evidence, not a fresh
runtime health or unattended-reliability claim.

## docs/review.md — Historical verifier-discovery and task milestones

Issues #36/PR #37 and #38/PR #39 completed the combined-runner product cycle
through owner merge and Done after supervised recovery. At that time the
independent verifier ran factory regression, but did not discover the Node game
tests; #38 also preceded the corrected JavaScript test-warning patterns. Do not
interpret those historical PRs as evidence that the game tests ran independently.
Current Node verification and warnings were adopted after separate positive and
negative checks; see [the verification record](https://github.com/MBroholm/software-factory/blob/83917d14577d87469f11bd292db9ea8d0a00aa2b/evidence/node-product-verification.json).
Issue #29/PR #30 is earlier separate-executor evidence, and #23/PR #24 belongs to
the retired deployment. See [the evidence index](https://github.com/MBroholm/software-factory/blob/83917d14577d87469f11bd292db9ea8d0a00aa2b/evidence/index.md).

Issue #40/PR #41 subsequently reached owner merge and Done with all eight Node
product tests included by its independent verifier. See
[its dated record](https://github.com/MBroholm/software-factory/blob/83917d14577d87469f11bd292db9ea8d0a00aa2b/evidence/issue-40-turn-score.json), including the exact head
and browser-check limitation. Runtime maintenance and native probes do not add
to the genuine product-task tally.

## docs/refinement-design.md — Local/Gemini model trial summary

The original local Qwen trial produced valid JSON but omitted constraints and
invented policy; the revised trial hit its output cap. Gemini and targeted prompt
revisions were then owner-accepted. These are small fixture evaluations, not a
general model benchmark: [local trial](https://github.com/MBroholm/software-factory/blob/83917d14577d87469f11bd292db9ea8d0a00aa2b/evidence/ollama-evaluation.md),
[Gemini comparison](https://github.com/MBroholm/software-factory/blob/83917d14577d87469f11bd292db9ea8d0a00aa2b/evidence/gemini-evaluation.md) and
[owner review](https://github.com/MBroholm/software-factory/blob/83917d14577d87469f11bd292db9ea8d0a00aa2b/evidence/gemini-v3-review.md).

## docs/refinement-example.md — Public comment retrieval provenance

Issue [#55](https://github.com/MBroholm/software-factory/issues/55) requested an
optional turn timer. Its [actual refinement comment](https://github.com/MBroholm/software-factory/issues/55#issuecomment-7775646071)
uses prompt v3, template v1 and Gemini 3.5 Flash-Lite. The excerpt below decodes
HTML entities and omits the workflow-supplied Source and usage sections; it is
not a new model generation. Read-only GitHub retrieval during submission cleanup
confirmed the comment.

## docs/refinement-example.md — Timer QA and completion outcome

The proposed criteria cover the main behavior but do not carry forward the
previous desktop-fit requirement. Owner QA subsequently requested that the game
still fit without scrolling. A second verified coding attempt updated the same
branch/PR; both attempts passed 627 independent checks. The owner merged the
final verified head and reported completing visual acceptance. See
[the completion record](https://github.com/MBroholm/software-factory/blob/83917d14577d87469f11bd292db9ea8d0a00aa2b/evidence/issue-55-turn-timer-completion-20261217.json).

## docs/simplification-plan.md — Completed submission and task-documentation checklists

# Submission checklist — 17 December 2026

Owner priority: prepare the project and English Markdown report for submission
before noon on 18 December. This pass removes obsolete material and clarifies the
implemented factory; it does not claim that every possible simplification is done.
PDF generation is deferred. Historical increment observations are preserved in
[maintenance evidence](https://github.com/MBroholm/software-factory/blob/83917d14577d87469f11bd292db9ea8d0a00aa2b/evidence/maintenance/README.md).

## Changes and checks

- [x] Remove the superseded report, PDF and renderer; use `docs/report.md` as the only current report.
- [x] Remove obsolete specifications and SpecKit scaffolding; retain constitution, Git history and dated run evidence.
- [x] Separate dated maintenance records from maintained documentation and repair references.
- [x] Review code dependencies; remove unused development scaffolding without changing runtime interfaces or workflow behavior.
- [x] Write the English report with diagram, template/prompt rationale, real output, six representative task examples, safety, costs and reflection.
- [x] Run full offline regression after cleanup and record actual results.
- [x] Check document links, removed-file references, deliverable coverage and accidental secrets.

Affected areas of submission cleanup: root navigation/instructions, `docs/`,
historical planning/tooling and evidence navigation. Cleanup does not change runtime
behavior. Separate #56 recovery work has since changed the reconciler and its tests;
its [dated record](https://github.com/MBroholm/software-factory/blob/83917d14577d87469f11bd292db9ea8d0a00aa2b/evidence/maintenance/issue-56-reboot-recovery-20261217.md) is
separate from this cleanup. Product behavior and workflow JSON stay unchanged. See [the cleanup record](https://github.com/MBroholm/software-factory/blob/83917d14577d87469f11bd292db9ea8d0a00aa2b/evidence/submission-cleanup-20261217.md)
for the exact removal basis, preserved work and results.

## Latest task documentation

- [x] Record #57–59 owner merges, Done transitions and final verified heads; distinguish #58 QA rework from a new task.
- [x] Update current project/product summaries and the six-example report; preserve earlier refinement and reboot recovery evidence.
- [x] Retain full GitHub URLs in the report for later PDF conversion.

See [the three-task completion record](https://github.com/MBroholm/software-factory/blob/83917d14577d87469f11bd292db9ea8d0a00aa2b/evidence/issues-57-59-completion-20261217.json).
Existing product instructions cover medium/hard opponents, duplicate-safe local
statistics and local unofficial ratings; no runtime or workflow change is needed
for this documentation update.

## Remaining limits

The implemented scope is Basic B plus independent verification and isolated coding,
with owner-approved QA feedback. Neo4j, MCP tools and AI review are absent.
Startup, storage and recovery remain substantial. Tests and completed tasks do not
establish unattended reliability or portability to arbitrary hosts.

- A live Gemini fallback response/quality check remains unobserved; a prolonged outage can generate repeated calls/notices.
- Generic tracking of closed never-started or archived tasks needs improvement; recorded owner label repairs were workarounds.
- #56 documents supervised post-reboot recovery of a terminal result, not automatic recovery or a restart during active coding. The task subsequently reached owner merge and Done, followed by #57–59 completions. No fresh exact publication or health inspection is claimed.
- Stage-dependent revision-comment capture and bounded diagnostic retention remain usability/reliability limitations.
- Browser QA is separate from automated tests. The owner confirms review, including visual browser acceptance, before merging tasks from Your QA; this is separate from automated browser coverage.
- Local Codex usage records are partial and cannot establish account-wide usage, marginal project cost or cost per task.

See [reliability follow-ups](https://github.com/MBroholm/software-factory/blob/83917d14577d87469f11bd292db9ea8d0a00aa2b/evidence/maintenance/refinement-reliability-follow-ups.md)
and [current dated handoff](https://github.com/MBroholm/software-factory/blob/83917d14577d87469f11bd292db9ea8d0a00aa2b/evidence/session-handoff.md). These are disclosed
limits for the prototype, not a new pre-submission implementation campaign.

## Owner review and submission

- [ ] Fill name/student details and review the report, especially personal reflection and cost wording.
- [ ] Review the cleanup diff and decide how to commit/push the submission revision; local changes are not yet visible to examiners.
- [ ] When ready, render the Markdown report and verify the final maximum of five pages.
- [ ] Submit the report and public repository link through WISEflow; ZIP is not accepted.

No deployment, workflow import/publication, scheduling change, task approval,
merge or runtime-history deletion is required or authorized by this cleanup.


## factory/AGENTS.md — Implementation and completion snapshots

Preserved when agent guidance was aligned with the documentation-maintenance
rules. Original source: [factory/AGENTS.md](https://github.com/MBroholm/software-factory/blob/fb229c5d31d0d6e35d164956b62d3e56fd0d164f/factory/AGENTS.md).
These statements are historical observations, not current live readiness.

## Current implementation documentation

Latest product completions are issues #57–59 / PRs #70–72, all owner-reviewed,
merged and Done. Final candidates passed 639, 645 and 649 independent checks;
#58 includes same-PR desktop-fit QA rework. See
`../evidence/issues-57-59-completion-20261217.json`. Earlier deployment observations
below retain their dates; these task results do not certify current live health.

The current Fedora Compose coding MVP is documented in `README.md`,
`../docs/installation.md`, `../docs/operations.md` and `../docs/architecture.md`.
The current volume-based deployment completed issue #29 / PR #30 through merge
and Done. Issue #23 / PR #24 is evidence from the retired earlier deployment.
The source now combines GitHub custody and Docker job authority in the runner;
gateway owns provider sign-in and initializer handles private startup inputs.
The combined runner is deployed, qualified, resumed and owner-published. Readback
confirmed successful scheduled polls and an idle healthy runner. Issues #36/PR #37
and #38/PR #39 are later combined-runner product runs with supervised recovery;
their earlier verifiers did not discover the Node game tests. The corrected Node
verifier and JavaScript Flagged paths are adopted separately; see
`../evidence/maintenance/adopt-combined-runner.md` for current checks, remount recovery and limits.
The 2026-12-09 workflow source keeps the existing table row for Refine alone;
Reserve/Collect/Track coordinate through runner records. The owner imported and saved readback verified all four graphs. Runner resume,
health, owner publishing and fresh scheduled polls passed. Traces `3838`–`3841`
confirmed that only Refine accessed the table. Issue #40 / PR #41 later reached
owner merge and Done on these graphs and the adopted stage-handoff package.
No live refinement/build overlap is claimed.
See the current plan and operations guide before adoption.
Automatic released-job retention and runtime policy discovery are adopted;
`../evidence/session-handoff.md` records the latest observed state and limits.
These accepted tasks are not evidence of unsupervised reliability.
Factory backup/restore and retired-state migration are removed; normal persistence and completed history remain.
Keep current instructions separate from historical evidence and preserve the
owner approval, manual operational import and owner merge gates below.


## Agent guidance — superseded scope and authorization wording

These working-tree excerpts were preserved when current instructions were
clarified. They do not grant new authority or override the current AGENTS files.
The active rule remains owner control, reviewed current-saved publication for the
previously active subset, and no reusable history-reset authorization.

### AGENTS.md — Superseded maintenance authorization wording

Local edits and isolated checks may proceed within the authorized scope. Do not
change operational workflows, activate scheduling, approve tasks or merge on the
owner's behalf without explicit session authorization. On 2026-12-12 the owner
authorized the explicit maintenance pause/resume command to unpublish and restore
only previously published versions of the four bound workflows, including its
trial during the recovery-package deployment. This does not authorize graph
imports, task approval or merging. On 2026-12-13 the owner requested folding
this behavior into regular pause/resume; the same publication boundary applies.
On 2026-12-14 the owner replaced the exact-version restoration contract: regular
pause remembers which bound workflows were published; resume preview lists current
saved versions, and explicit resume apply may publish those currently saved,
owner-reviewed versions for the previously active subset. Imports remain manual.
Keep publication intents/exact outcome readback for uncertainty, not old graph or
version pins that block reviewed imports. No task approval or merge is granted.
Report remaining manual adoption actions.
Do not delete deployment volumes, completed history or evidence as part of source
simplification. An uncertain old run must be confirmed stopped before new admission.

Owner direction on 2026-12-12 additionally authorizes a one-time archived reset
of factory runtime history and old n8n executions for the polling-retention
transition. Stop all old work first, verify no unresolved effects, preserve a
private archive, credentials, workflow definitions, GitHub issues/PRs and Git
history. This exception does not add an automatic reset or authorize future
history deletion. Record the reset and distinguish archived from live evidence.

### factory/AGENTS.md — Dated submission-pass scope

Constitution v3.1.0 and `../project-brief.md` govern current work. The target is a
small advanced factory with independent verification and a model-only isolated
agent. For the 2026-12-17 submission pass, use `../docs/submission-checklist.md` as
the checklist and `../docs/report.md` as the English report source. Obsolete
SpecKit tooling/plans and the old report have been removed. Keep dated evidence;
historical task lists are not implementation obligations. PDF generation is
deferred. Do not change operations or add features during submission cleanup.

### factory/AGENTS.md — Historical adoption permissions and consumed reset exception

Only the owner grants initial task approval. Unchanged-scope work may resume after the owner's
answer; expanded scope requires renewed explicit owner approval. This is accepted project
policy and requires no instructor confirmation. Preserve the earlier manual stage’s answer and
recovery evidence. The owner retains review and merge authority. Preserve completed tasks and
valid evidence and run missing or change-affected checks. On 2026-12-07 the owner
approved the reviewed combined-runner package for adoption after local and native
validation. Check the manual recovery and adoption steps in
`../evidence/maintenance/adopt-combined-runner.md` before changing services. This does not authorize
volume/history deletion, unrelated resource removal or automatic guard reset.
Operational workflow import, credentials and initial task approval remain owner
actions. Owner direction on 2026-12-12 permits the explicitly invoked maintenance
pause/resume command to unpublish and restore the exact previously published
versions of the four bound workflows, including its deployment trial. It does
not import graphs, publish changed/unreviewed versions or grant task approval.
Owner direction on 2026-12-13 folds this exact-version maintenance behavior into
regular `manage.py pause` and `resume`; initial adoption without a pause receipt
still leaves publishing manual. On 2026-12-14 the owner superseded exact-version
restoration: pause remembers the active subset; resume preview shows current saved
versions and explicit apply publishes those owner-reviewed versions for that subset.
Manual imports remain owner actions. Keep bound IDs, admission/drain checks and
exact per-attempt publication receipts/readback; remove old graph/version pins as
an import barrier. No automatic task approval, merge or guard reset is authorized.
Keep isolated test resources separate from the
operational instance; this is an environment boundary, not a software mode.

Owner direction on 2026-12-12 additionally authorizes a one-time archived reset
of factory runtime history and old n8n executions for the polling-retention
transition. Stop all old work first, verify no unresolved effects, preserve a
private archive, credentials, workflow definitions, GitHub issues/PRs and Git
history. This exception does not add an automatic reset or authorize future
history deletion. Record the reset and distinguish archived from live evidence.
