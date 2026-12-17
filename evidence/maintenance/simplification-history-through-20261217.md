> Historical development record preserved on 2026-12-17 before submission cleanup.
> Status statements and unchecked items below are dated observations, not the current backlog.
> See [the submission checklist](../../docs/submission-checklist.md) for current work.

# Simplifying the advanced factory

Owner-selected scope: Basic B plus both advanced foundations from
`project-brief.md`. SpecKit is optional. This is the current working plan, not a
completed-project checklist. **Owner direction, 2026-12-08: keep documentation
accurate, continue simplifying the factory, and consider optional advanced
features only when the core is understandable and stable. Report writing is
paused.** The existing report is a parked draft, not evidence of readiness.

Implemented so far: the separate executor service was merged into the runner,
snapshot handling was shared, guarded reboot recovery was added, and Node product
test discovery/Flagged paths were corrected. Issues #36/PR #37 and #38/PR #39
reached merge and Done with supervised recovery. Their earlier verifiers did not
independently discover the Node game tests. See [current architecture](../../docs/architecture.md),
[verification evidence](../node-product-verification.json) and
[dated deployment observations](../session-handoff.md).

## Issue #54 evidence and harness corrections — adopted, 2026-12-17

- [x] Diagnose candidate record exceeding 256 KiB before verification: three
  manifest copies total at least 263,202 bytes; safely released Stuck, work retained.
- [x] Persist one candidate inventory, existing immutable baseline identity/hash
  and receipt metadata; preserve the full in-memory verification context, all
  publication checks and original evidence/body ceilings. No history deletion.
- [x] Validate a large real Git/SQLite candidate through verification/publication,
  refusal of the oversized old form, and refusal of conflicting import manifests.
- [x] Subsequent retry confirms installed worker hash and compact evidence;
  verification started. No assistant deployment is claimed.
- [x] Diagnose subsequent intermittent refinement VM OOM; cache scripts and share
  one context per scenario. Three 128 MiB runs, native checks and 623 full checks pass.
- [x] Owner reviewed/refined/approved the exact test repair in retained #54 work;
  final head e750300 passed 623 checks, owner merged PR #67 as 8e8a3c3 and Done
  was verified. Owner reported successful browser acceptance. One genuine task
  across three attempts, both failures preserved. See
  `evidence/issue-54-save-resume-completion-20261217.json`.
- Evidence: `evidence/issue-54-candidate-evidence-limit-20261217.json`.

## Outstanding reliability follow-ups — 2026-12-16

The owner explicitly requested retaining the Gemini 503 problem for follow-up.
Items below distinguish completed adoption from observations still pending; see
`docs/refinement-reliability-follow-ups.md`.

- [x] Owner-authorized recovery of exact failed Refine execution 18964 / issue #57:
  unpublish/drain, verify stopped unpublished ownership and confirmed writes,
  return the stranded issue to Ideas, retire only that lease, change only its
  guard's busy flag, and restore the original workflow publications.
- [x] Implement bounded Gemini fallback and checked four-503 failure completion,
  returning to Ideas for normal scheduled retries while retaining holds for
  uncertainty. See `docs/gemini-fallback.md`.
- [x] Adopt Gemini source `21eb516`: runner rebuild, existing-ID Refine import,
  qualification/resume and fresh polls verified. See
  `evidence/gemini-refinement-adoption-2026-12-16.json`.
- [ ] Observe a live fallback response; deployment/readback and offline checks do
  not establish fallback credential access or semantic quality.
- [x] Fix initial-authorization question detection locally for the same terminal
  attempt's exact question; retain initial-admission, source and marker checks.
  See `docs/question-publication-fix.md` and `evidence/question-publication-fix.json`.
- [x] Adopt question-publication correction 925b1a1 through owner-authorized idle
  maintenance: pause/drain, rebuild, qualify, resume, installed-source readback
  and fresh polls passed. No graph import needed; see
  `evidence/question-publication-adoption-2026-12-16.json`. No live question was injected.
- [x] Verify #49 reached Ready for approval with ENABLE file, updated-main and
  source/licence constraints; fresh run 19253 retried 503 twice, then succeeded.
- [x] Owner reviewed and approved #49, retried the safely stopped verifier failure,
  requested the documentation QA correction and merged PR #61. Final head
  5bf1727 passed 587 independent checks and reached Done; see
  `evidence/issues-48-49-completion-20261216.json`.

## Issue #49 verification diagnostic — 2026-12-16

- [x] Inspect safely released failed attempt 04a10e91: 584 passed, one errored
  factory refinement check, no pushed result. Preserve its work and failure.
- [x] Reproduce the exact candidate in the pinned offline verifier: the individual
  refinement checker and all 16 regression groups pass (585 passing events).
- [x] Owner authorized the normal retry; it passed 587 checks and published PR #61.
  A subsequent documentation-only QA revision also passed 587 checks; owner merge
  687f7c8 and Done are recorded separately from the original failure.
- [ ] Improve bounded, sanitized failure-log retention; original detailed error
  was unavailable after workspace cleanup. Exact cause remains unproven.
  See `evidence/issue-49-verification-error-20261216.json` and
  `docs/refinement-reliability-follow-ups.md`.

## Latest completion and tracking observations — updated 2026-12-17

- [x] Record #55 / PR #68 optional turn timer through owner merge edac14d and
  Done/Flagged: one task across initial build and desktop layout QA rework, both
  with 627 independent passing checks. Final verified head 8612c88 matches the
  merged head; the owner confirmed completing visual acceptance in this session. See
  `evidence/issue-55-turn-timer-completion-20261217.json`.
- [x] Record #48 / PR #60: placement validation, 580 passing checks, owner merge
  2cbedf4 and Done. One genuine task, one coding attempt.
- [x] Record #49 / PR #61: dictionary validation, stopped question, refined input,
  failed verification, successful retry and documentation QA return. Owner merged
  final head 5bf1727 as 687f7c8; Done verified. One genuine task across four attempts.
- Evidence: `evidence/issues-48-49-completion-20261216.json`.
- [x] Observe owner state correction of closed #35 to Done: Track recovered and
  current inspection is clear. No code change or archived-proof reconstruction
  was performed; generic archived-task handling remains a review item.
- [x] Record #50 / PR #62 through owner merge eb71850 and Done: one released
  attempt, 596 passing independent checks. See
  `evidence/issue-50-complete-scoring-20261216.json`.
- [x] Record #51 / PR #64 Add blank tiles: one released coding attempt, 601
  independent passing checks, verified candidate 2412104, owner merge e7a6098
  and Done with Flagged retained. See `evidence/issue-51-blank-tiles-20261216.json`.
- At that final inspection #52 was already running; recording #51 grants no task
  approval and does not change current work. Live fallback and occupied-restart
  observations remain separate outstanding checks.

- [x] Record #53 / PR #66 through owner merge d12666f and Done: final verified
  head 9f1df06 passed 619 checks, including the owner-approved QA conflict repair.
  One task across four attempts; both initial OOM failures remain evidence.
  See `evidence/issue-53-endgame-completion-20261217.json`.

## Issue #53 refinement-harness memory — correction adopted, 2026-12-17

- [x] Identify original verifier V8 heap OOM: 618 passed, one errored factory group,
  safely released Stuck with no pushed candidate.
- [x] Gate native fixture/history capture behind explicit export, preserving all
  scenarios and operational memory limits. Diagnostic candidate plus this single
  harness correction passes 619 checks/16 groups and native n8n checks.
- [x] Correction entered newly approved task scope, then the QA revision matched
  main exactly. Final verified candidate was owner-merged; normal retries retain
  their original baseline and all approval steps remain recorded.
- Evidence: `evidence/issue-53-refinement-harness-oom-20261217.json`.
- [x] Diagnose the second failed retry: earlier assistant comment-before-Ideas
  guidance missed the deployed stage filter, so the old refinement was reused.
  See `evidence/issue-53-retry-comment-capture-20261217.json`.
- [x] Owner posted a new repair comment while Ready, reviewed the new refinement
  and approved the retry; captured comment 7799752538 is recorded.
- [ ] Consider simplifying the comment/stage ordering dependency.


## Issue #53 QA handoff and conflict — 2026-12-17

- [x] New refinement captures repair comment 7799752538; third attempt passes 619
  independent checks and publishes verified head 0e94998 to PR #66/Your QA.
- [x] Identify the sole conflict: equivalent harness memory fixes on main and the
  task branch. Prepare an exact main-version patch, preserving all product work.
- [x] Owner posted the prepared feedback on #53 and granted fresh QA approval;
  runner verified 9f1df06 with 619 checks before owner merge and Done.
- Evidence: `evidence/pr-66-conflict-review-20261217.json`. No comment, task approval,
  remote branch change or merge was performed by this conflict review.

## Track follow-up — confirmed 2026-12-17

- [x] Verify owner changed closed Ready issue #63 to Done, followed by eleven
  successful retained Track polls. This resolves the observed alternating errors.
  See `evidence/track-issue63-label-resolution-20261216.json`.
- [ ] Handle closed never-started tasks without requesting `/v2/attempts/null`,
  while retaining checks for real/unknown attempt ownership. No source fix or
  workflow import was performed by the label-cleanup observation.

## Latest product-load observations — 2026-12-16

- [x] Record issue #44 / PR #46 and issue #45 / PR #47 through owner merge and Done:
  one attempt per task, 574 passing independent checks each, no recorded task
  recovery and 100 successful polls across the retained run window.
- Evidence: `evidence/product-runs-44-45-2026-12-16.md` and the linked per-task JSON.
- The owner reported no issues. Final inspection was idle/unheld with no blockers;
  browser acceptance was not independently rechecked during evidence collection.
- Actual occupied-restart observation remains deferred until a natural occurrence,
  as requested by the owner. These runs do not exercise that condition. No new
  task or speculative infrastructure work is selected by this evidence update.

## Current owner focus — workflow comprehension (2026-12-14)

Review unnecessary workflow elements and improve naming, layout and notes before
further infrastructure work. The [workflow reading/review guide](../../docs/workflow-guide.md)
traces all four routes, distinguishes useful repeated checks from copy-only nodes,
and records the first local canvas increment. This is the owner's selected next
core improvement; reporting remains parked.

- [x] Review all four generators, canvas stages and current notes.
- [x] Replace Reserve/Track creation-order grids with named purpose bands; follow
  connections within Collect's existing outcome bands and clarify Refine's main
  versus owner-answer route.
- [x] Remove Track's three redundant single-input snapshot copies, preserving the
  authenticated predecessor and redirecting all consumers, including broker writes.
- [x] Independently trace Collect's successful-build path after the owner deferred
  the joint walkthrough. Remove its redundant second closure test of the same
  initial snapshot, retain all fresh reads, clarify successful-build versus issue
  Done, and split warning/PR/comment/QA/release into named bands. See
  `docs/collect-success-path.md` and `evidence/collect-success-path.json`.
- [x] Review Collect question/failure/cancellation branches. Retain their distinct
  publication, stopped-proof and uncertain-effect responsibilities; clarify their
  notes and the meaning of closure Done in `docs/collect-other-paths.md`.
- [x] Implement the read-only empty Refine discovery exit without guard updates;
  retain owned no-work release for inspected candidates, held-row semantics,
  discovery validation and conditional competing acquisition. See
  `docs/refine-empty-poll.md` and `evidence/workflow-remaining-paths.json`.
- [x] Owner authorized the batch import on 2026-12-15. All four existing IDs
  were preserved, rebuild/full native qualification/resume passed, and fresh
  polls plus the read-only empty Refine path were verified. See
  `docs/adoption-2026-12-15.md`. Visual feedback can follow when the owner has time.
- [ ] Choose any further simplification from owner feedback or a demonstrated
  problem. No additional speculative workflow reduction is currently selected.

## Owner-selected extension — QA feedback (2026-12-16)

The owner selected the brief's review-comments extension under time pressure.
Scope: owner issue comments followed by fresh Your QA → Approved authorization;
same verified branch and PR, with changed/closed PR or external branch updates
refused. Inline PR comments, automatic approval and rebasing remain outside scope.
See `docs/qa-feedback.md`.

- [x] Bind fresh owner approval and captured feedback to the current safely released
  QA predecessor; preserve source, history, stopped proofs and immutable attempts.
- [x] Use a bounded per-issue predecessor lookup, preserving the existing retry queue.
- [x] Continue from the verified snapshot and publish only a proven descendant with
  an exact remote-head lease; retain independent tests and Flagged warnings.
- [x] Reconcile the existing PR and publish a new result comment with current evidence.
- [x] Complete final isolated regression (16 groups / 565 passing events), native VM
  and installed-image checks; see `evidence/qa-feedback-extension.json`.
- [x] Owner authorized adoption/import of this new package on 2026-12-16; rebuild,
  existing-ID imports, full native qualification and explicit resume passed.
  See `evidence/qa-feedback-adoption-2026-12-16.json`.
- [x] Record a genuine QA revision on issue #42 / PR #43 through Your QA, with
  supervised publication recovery; see `evidence/qa-feedback-recovery-2026-12-16.json`.
- [x] Owner merged the corrected PR #43 as `3440d59`; the final revision preserves
  the bag display and adds the separate rack count. Behavioral rendering checks
  passed; no browser visual check is claimed.
- [x] Implement completed-result preservation at shutdown and narrowly gated Collect
  publication while admission stays paused. Running work still cancels/stops;
  readiness loss, owner cancellation and unknown proofs remain blocking.
  See `docs/completed-task-restart.md`.
- [x] Adopt the completed-task restart correction on 2026-12-16: idle pause/drain,
  rebuild, qualification, explicit resume, exact installed-source/readback and
  fresh polls passed. See `evidence/completed-task-restart-adoption-2026-12-16.json`.
  No genuine occupied task was interrupted for validation.

The broader simplification plan stays open. This selected extension supersedes the
previous statement that no further implementation was selected; reporting is parked.

## Next simplification increments

The previous closeout recommendation was premature. Owner direction keeps this
plan open. Retaining a mechanism in the deployed package is not a permanent design
decision. Work one bounded change at a time; update these notes as code changes.

### Current: refinement guard and runner-owned coordination — 2026-12-09

Owner-selected direction: retain a dedicated refinement row; remove the shared
n8n guard from Reserve, Collect and Track once runner coordination is verified.
This supersedes the earlier Collect-only polling/layout adoption candidate.

- [x] Keep the existing refinement table/row and `global` key; no row migration,
  automatic reset or new service. Only Refine has Data Table nodes in source.
- [x] Remove guard acquisition, context and release stages from the other three
  generators. Reserve uses the atomic runner slot; Collect uses durable effects;
  Track requires a released verified result. Completion validates the poll result
  without modifying the refinement row or implicitly releasing a task slot.
- [x] Preserve closure checks, stopped-output identity, Flagged, publication
  journaling/readback, issue-specific ownership and uncertain-write refusal.
  Running Collect polls skip unnecessary comments/PR history after checking closure.
- [x] Update failure-publication recovery: require a free refinement row and an
  exact failed execution belonging to the configured Collect workflow, rather
  than a former Collect-owned busy row. Retain all pending-body, no-prior-POST,
  source, owner-review, quiescent-job and stopped-proof checks.
- [x] Source counts: Refine 113 nodes (unchanged); Reserve 62 (was 82), Collect
  173 (was 200 before both increments), Track 83 (was 101). Collect now has 167
  executable nodes and six outcome/completion notes. The workflow is still large;
  no monolithic Code node or hidden publication service was introduced.
- [x] Complete checks for independent held refinement, atomic competing reservation,
  repeated/lost-ack publication, partial Collect versus Track, mapping and native
  n8n expressions. All sixteen groups passed with 447 passing events; native
  counts were Refine 142, Reserve 54, Collect 184 and Track 95. Retain the failed
  resource-pressure/sandbox trials separately in [the evidence](../runner-owned-workflow-coordination.json).
- [x] Owner imported all four mapped graphs after recovery/drain and free old
  guard/empty slot. Saved code, branches, strict validation, credential IDs and
  connections matched after installed-default normalization. Workflow IDs and
  the existing table/history were preserved. Current-boot qualification and
  runner resume passed; health HTTP 200 and empty unheld slot verified.
- [x] Owner published all four. Fresh scheduled executions `3838`–`3841`
  succeeded; their saved traces show table access only in Refine. Later Refine
  `3842` succeeded and released its row. No real build/refinement overlap is
  inferred from these polls. Further simplification and task evaluation remain open.
- [x] Verify adoption and a relevant genuine task separately from fixtures:
  issue #40 / PR #41 reached owner merge on 2026-12-12. Its released attempt
  passed 449 verifier checks, including eight product tests. Done label
  verified at 17:19:11 UTC; further structural simplification stays open.

Purpose/files/checks/adoption details are in
[architecture](../../docs/architecture.md#refinement-guard-versus-runner-coordination),
[tests](../../factory/tests/README.md#collect-polling-and-guard-regression) and
[operations](https://github.com/MBroholm/software-factory/blob/83917d14577d87469f11bd292db9ea8d0a00aa2b/docs/operations.md#runner-coordination-update--2026-12-09).

### Current source increment: simplify the local stage handoff — 2026-12-11

**Purpose:** remove the temporary filesystem round trip used only to add trusted
stage context. Owner rebuilt, qualified, resumed and republished on 2026-12-12;
installed source hashes match commit `4bdac40`. Issue #40 / PR #41 subsequently
reached owner merge and Done, supplying the relevant genuine-task observation.

- [x] Trace `StageExecution._stage`, `LocalExecution`, `Registry`, and
  `Storage.prepare`/`snapshot`. See the responsibility table in
  [architecture](../../docs/architecture.md#local-stage-handoff).
- [x] Replace `_stage`'s temporary directory, task import, context file write and
  directory export with `task_files.stage_bundle`. It validates the existing
  task bundle, prefixes entries with `task/`, adds trusted `context.json`, and
  uses the same bounded archive writer as ordinary exports. Implicit directories
  are retained. No database or workflow changes.
- [x] Retain durable input acceptance, launch identity/context checks, complete
  stopped capture, exact-job output receipts and acknowledgement before workspace
  return. A direct mutable task-directory handoff would need new ownership and
  restart rules; removing those receipts is outside this increment.
- [x] Complete offline regression: all sixteen groups passed, with 450 passing
  events (196 runner and 211 executor). Checks include malformed bundles,
  private/nested directories, wrong-job output, question/continuation,
  deadline/cancellation and pending workspace return. New wrapping checks compare
  exact bytes with the old path and cover implicit parents, empty tasks and
  envelope limits. Retain dependency/sandbox failures and interrupted attempts in
  [the evidence](../local-stage-handoff.json).
- [x] Owner reviewed and saved commit `4bdac40`, rebuilt, qualified, reviewed the
  resume plan, applied resume and manually republished all four workflows.
  Installed runtime source hashes match; health HTTP 200, admission resumed and
  empty/unheld slot verified. All three native qualification probes passed and
  returned their workspaces. Fresh scheduled polls `7419`–`7422` passed on normal
  paths. No workflow reimport was needed. See
  [adoption evidence](../local-stage-handoff-adoption.json).
- [x] Observe a relevant genuine issue-driven task: [issue #40 / PR #41](../issue-40-turn-score.json)
  reached owner merge on the updated runtime. All 449 verifier checks passed;
  all eight product tests also passed during independent review. GitHub Done label
  event `39137374122` was verified at 17:19:11 UTC.

Changed files: `factory/executor/task_files.py`,
`factory/runner/factory_runner/execution.py`, snapshot regressions and current docs.
This removes a host extraction/reinventory step, not the snapshot format or job
registry. Container launch, mounts, capture and isolation are unchanged; this
source validation used offline checks. The later owner rebuild passed the
existing native qualification probes; it is not a genuine issue-driven task.

### Current source work: ledger device recovery — 2026-12-12

Purpose: eliminate the separate inspected ledger-device repair after a legitimate
restart. Changes stay in the existing recovery command and ownership acceptance
path; no database format, workflow, service or startup-admission change.

- [x] Add read-only ledger identity/history inspection to the recovery plan.
- [x] On explicit apply, stop services and recheck the planned identity under the
  deployment lease, audit device-only reacceptance, and restart paused.
- [x] Test no-op and device-only recovery, changed/copied/rewound history,
  ownership replacement, pending writes, active work, races and interrupted apply.
- [x] Update recovery docs and evidence. All sixteen regression groups passed
  with 468 passing events in an offline verifier container; protected-config CLI,
  SQLite and OS lease behavior were exercised. Prior-boot device numbers were
  simulated in fixture receipts. See [the source validation](../ledger-device-recovery-command.json).
- [x] Review the tested source and evidence at owner request; no blocking findings.
  Runtime/test hashes match the final 468-event regression run.
- [x] Package `4573055` adopted with maintenance commit `bf29c73`: rebuilt,
  native-qualified, resumed and original workflow versions restored. Installed
  source hashes match. No actual reboot/remount was manufactured after adoption.
  The assisted maintenance trial and later health degradation are recorded in
  [adoption evidence](../scheduling-maintenance-adoption.json).

Affected files: `factory/setup/recovery.py`, `factory/setup/ledger_recovery.py`,
`factory/runner/factory_runner/ownership.py`, affected tests and current docs.
One task still follows the same build path; only stopped owner maintenance changes.

### Owner-invoked scheduling maintenance — original increment, 2026-12-12

Owner requested trying an API-driven maintenance pause/resume during adoption of
commit `4573055`. This is explicit authorization to unpublish and restore only
previously published versions of the four bound workflows. Manual graph import,
initial task approval and owner merge remain unchanged.

- [x] Add `manage.py maintenance pause|resume|status`; default is a plan and
  `--apply` performs the owner-requested actions. Initially regular pause/resume
  retained their runner-only scope; the 2026-12-13 increment below replaces that
  distinction.
- [x] Keep a private synced maintenance receipt in the existing settings volume,
  remembering original published versions and journaling publication requests.
  A shared lock serializes maintenance commands. No new service or database.
- [x] Unpublish/drain Refine before pausing the runner broker; atomically refuse
  an occupied/uncertain task slot before pausing; then unpublish/drain the other
  schedules. Never reset a guard or cancel an execution to pass maintenance.
- [x] Resume only after existing qualification/readiness checks; restore exact
  previously published versions, including when a newer draft exists. Preserve
  originally inactive workflows. Unknown API writes require readback, not replay.
- [x] Real isolated n8n API probe passed version restoration and inactive-state
  preservation. Owner created the operational API key privately; it is not in Git.
- [x] Complete regression and review: sixteen groups / 484 passing events,
  final 16 maintenance checks and real isolated n8n API probe passed. See
  [source validation](../scheduling-maintenance-command.json).
- [x] Complete the owner-authorized operational trial: API pause, rebuild,
  qualification, resume and exact-version restore succeeded. The trial required
  separately approved queued-poll recovery and n8n restart/one-field guard release;
  it is not unattended reliability evidence. See [adoption](../scheduling-maintenance-adoption.json).
- [x] Complete a longer post-fix idle-polling observation. After the separately
  authorized guard 10727 release, the three-hour window completed with 180 samples,
  no sampling gaps/unavailable sources, no health failures/new workflow errors or
  stranded guards. Median health was 31.6 ms, maximum 97.6 ms; ledger remained
  110592 bytes / 14 advanced events. Queues peaked at two and cleared, with all four
  workflows advancing. See [assessed window](../stability-window-2026-12-13.json).
  This is sampled idle operation, not coding-load or general unattended reliability
  proof. The earlier discovery-read failure remains unexplained; no additional
  history clearing or guard reset is authorized by this checklist.


Affected files: `factory/setup/maintenance.py`, the host CLI wrapper/dispatcher,
maintenance tests and owner guidance. The receipt is needed because n8n clears
activeVersionId when unpublishing; it cannot otherwise tell resume which reviewed
versions to restore or whether an API acknowledgement was lost.

### Publish saved workflows on owner resume — adopted 2026-12-14

Owner replaced the exact-version restoration promise with a simpler one: pause
remembers the active subset; preview lists saved publication versions; explicit
apply publishes currently saved owner-reviewed workflows for that subset.

- [x] Remove graph-hash and saved-version pins as an import gate; retain bound
  workflow IDs/names, safe pause/drain/readiness and prior active/inactive status.
- [x] Keep exact per-apply targets/intents/readback for lost responses and failure
  cleanup. Uncertain actions must block retry even when another draft is saved.
- [x] Read old receipt status without migration/archival; continue an already
  started old publication attempt using its exact targets, not a new draft.
- [x] Update inspection to allow saved edits and detect actual publication drift.
- [x] Validate all 16 offline groups plus final 46 affected checks, and real
  isolated n8n edit-while-paused preview/publication with inactive preservation.
  Update current instructions/agent boundaries; preserve dated historical evidence.
  See [source validation](../current-saved-maintenance.json).
- [x] Owner adoption with ordinary pause/build/full qualify/resume passed. Readback
  matched installed control sources, completed publication targets and all four
  fresh successful polls; runner resumed with an empty slot and free guard.
  See [adoption evidence](../current-saved-maintenance-adoption.json).
  No operational draft edit was manufactured; edited-import publication was
  exercised by the isolated real API fixture.

Affected files: maintenance owner control, inspection, CLI help, tests/native API
fixture and current docs. No new service, state store, mode switch or approval flag.
Version IDs remain only as API/publication-attempt data, not a previous-graph pin.

### Discovery before refinement ownership — adopted 2026-12-14

Purpose: prevent the demonstrated initial discovery-read failure from stranding
an idle refinement guard, and retain bounded useful diagnostics. No automatic
reset or new cleanup/retry mechanism is introduced.

- [x] Respect an existing hold before HTTP work; complete initial discovery and
  candidate validation before preparing/conditionally acquiring the guard.
- [x] Restore discovered candidates after acquisition; retain every subsequent
  source/history/write check and conservative post-acquisition failure hold.
- [x] Classify read timeout/connection/invalid-response/HTTP/unavailable outcomes
  without exception text; retain request identity in the dispatch and failed node.
  Keep bounded retry/cache retention and every write rule unchanged.
- [x] Complete 38 local workflow scenarios, all 16 offline regression groups,
  generator consistency and 388 pinned-n8n expression/pagination/timer checks.
  See [source evidence](../discovery-before-guard.json) for exact counts,
  synthetic/live limits, concurrency/write refusals and manual adoption steps.
- [x] Owner reviewed/imported Refine under its existing ID, rebuilt and passed
  native qualification/resume. The fully confirmed paused old receipt was archived
  under the then-current version-pinned procedure. Owner publishing and fresh
  polls were verified; current saved-subset maintenance readback confirms the
  same reviewed Refine version is published. See
  [adoption evidence](../discovery-before-guard-adoption.json).
  This is normal polling evidence, not deliberate live failure injection. New
  workflow updates now use the simplified current-saved procedure above.

Affected files: broker read/dispatch, Refine builder/notes/JSON, affected tests and
current docs. No new service, credential, state format, generic guard reset or
changed admission authority. Deployment remains unchanged by source validation.

### Explicit installed native controller — adopted 2026-12-13

Purpose: remove qualification's brittle string rewriting/upload of a test fixture.
Share one installed controller between isolated fixtures and owner qualification;
keep fixed synthetic jobs and the current qualification/admission requirements.

- [x] Move shared probe behavior into `factory/executor/native_controller.py`;
  retain the isolated fixture path as a thin installed-module alias.
- [x] Replace host text substitutions with an explicit qualification adapter for
  service locking, protected profile/context selection and fixed verifier command.
  Only the trusted entry selects it; no task-context flag or API route is added.
- [x] Refuse missing/ambiguous/mismatched profiles and unsupported qualification
  selections. Preserve current deadlines, observation/reconciliation, receipts,
  canary cleanup, stopped proofs and workspace return.
- [x] Complete isolated tests, installed packaging and equivalence comparisons.
  All 16 offline groups passed / 535 events. Eight new tests cover protected context,
  refusal and service locks; old patched/new installed registrations match for
  two verifier policies and agent. Four probe functions retain identical ASTs.
  See [source validation](../explicit-native-controller.json).
- [x] Owner adoption: idle pause/build/full qualify/resume preview/apply passed.
  Installed controller hash matched the source and recorded native controller hash;
  all stages and workspace returns passed, exact workflow restoration completed.
  See [adoption evidence](../explicit-native-controller-adoption.json).
  A subsequent read-only discovery failure held Refine's guard despite successful
  later polls; its separately authorized release and observation are recorded below.

Affected files: installed controller, fixture alias, qualification launcher,
focused tests, current docs and evidence. No new service, store or credential.

### Independent verifier/gateway image inputs — adopted 2026-12-13

Purpose: stop runner/setup/workflow edits from rebuilding verifier and gateway
artifacts. Keep the existing dependency release and all qualification gates.

- [x] Give verifier and gateway explicit source inputs after the cleaned, checked
  dependency layer; retain full trusted source and Docker tooling for initializer/runner.
- [x] Keep runtime image references stable by disabling timestamped automatic
  build attestations in Compose. These were never admission proof; retain immutable
  artifact digests, source evidence and all native checks.
- [x] Build installed targets and run the offline suite from the mounted checkout.
- [x] Prove a synthetic runner-only edit changes runner image identity while
  leaving verifier/gateway identities unchanged; probe their own input changes too.
- [x] Check real isolated verifier execution and installed gateway behavior.
- [x] Record source validation, limitations and the owner's normal native adoption
  sequence. No live service changes, proof reuse or skipped qualification.

Affected files: Compose Dockerfile, validation evidence and current docs. No new
service, dependency release, state format, workflow graph or credential.

- [x] Owner adoption with the existing idle pause/build/qualify/resume sequence.
  All three native stages passed, workspaces returned and all four workflow versions/
  graphs were restored. Installed files/native evidence and fresh successful polls
  were read back. See [adoption evidence](../independent-image-inputs-adoption.json).
  Full native qualification remains required for changed packages. Source validation passed all 16
  groups / 527 events, final Compose rendering, actual image-reference comparisons
  and real supervised verifier/gateway probes. These do not replace quota/model
  native checks. See [validation evidence](../independent-image-inputs.json).

### Packaged refinement lease retirement — adopted 2026-12-13

Purpose: remove the last recovery helper's Python source upload and reuse the
installed recovery launcher. This case only retires one unpublished old lease;
it must not acquire coding readiness or clear n8n's busy row.

- [x] Move the existing refinement validator without changing its proof checks.
- [x] Reuse bounded owner parsing, paired n8n execution reads and installed entry;
  require both exact failed records to belong to Refine before handing them over.
- [x] Add explicit `refinement-lease` kind and preserve the original helper alias.
  Keep this branch independent of executor construction/native readiness and the
  failure publisher; --apply changes only the existing lease/audit records.
- [x] Test cross-case argument refusal, wrong workflow/ID/status, preserved
  stale-source/unknown-effect refusals, no GitHub write/busy reset and installed
  packaging. Record adoption separately; no live lease recovery is authorized.

Affected files: shared owner launcher/reader, runner recovery entry and refinement
validator, old helper alias, regression/docs. No new store, service or credential.
This shares transport and packaging, not the proof rules for unrelated recovery
cases. Source validation and operational adoption are recorded separately.

- [x] Owner adoption: idle regular pause, rebuild, qualify and resume preview/apply.
  Readback confirmed matching installed source/help, qualification evidence,
  completed exact-version/graph restoration and fresh successful polls for all
  four workflows. No workflow import, migration or live lease recovery occurred.
  See [source validation](../packaged-refinement-recovery.json) and
  [adoption evidence](../packaged-refinement-recovery-adoption.json).

### Packaged failed-task recovery — adopted 2026-12-13

Purpose: remove copied Python source and script-to-script `runpy` coupling from
not-started and unissued-failure publication recovery. Their callers are the two
owner scripts and affected regression suites; no workflow calls these helpers.

- [x] Move both existing validators, failure planner and shared failure publisher
  into trusted runner modules, retaining every proof/ownership/effect check.
- [x] Share owner parsing, n8n snapshots and runner invocation; send JSON data to
  the installed module, never Python source. Keep old script paths as aliases.
- [x] Expose `manage.py recover-task not-started|failure-publication`; verify by
  default, apply only with explicit owner record/flag. No auto-case selection.
- [x] Re-run existing no-create/stopped-publication/lost-ack tests and exercise
  transport, parser, protected-config/preflight and installed-image packaging.
- [x] Record source/test-image validation and the owner runtime adoption step.
  All 16 offline groups passed with 521 events. Installed review-image entry
  and source hashes match. No live task recovery, issue write or guard change
  occurred. See [packaging evidence](../packaged-task-recovery.json).
- [x] Owner adopted the reviewed image with an idle reconciled slot: regular
  pause, Compose rebuild, native qualification and resume plan/apply all passed.
  Installed module/help and four source hashes match; the pause receipt completed
  with all original saved/published versions and graph hashes restored. All four
  workflows then had successful polls after the new resume. No reimport, store
  migration or live task recovery. See [adoption evidence](../packaged-task-recovery-adoption.json).

Affected files: two owner aliases/new dispatcher, shared setup launcher/n8n read
projection, installed runner recovery modules and regression/docs. The two
recovery cases remain separate validators because their acceptable job/result
proofs differ. Refinement lease retirement now shares transport with its own
validator; all three cases are adopted as recorded above. The common path adds no service, state store or
credential; a smaller source-injection wrapper would retain the host/runtime code
mismatch that this change removes. The updated runner image is now installed;
missing packaged support on another/older installation still fails closed.

### Owner-facing inspection — implemented 2026-12-13

Purpose: make `manage.py inspect` useful when the runner is stopped and explain
which task, execution, write or maintenance state needs attention. The previous
host inspect required a running runner and otherwise printed a subprocess traceback.

- [x] Read retained ledger/job snapshots in SQLite read-only mode without
  constructing writable runtime objects or requiring a running runner.
- [x] Combine service state, available n8n guard/execution/publication state and
  the existing pause receipt, showing identities and plain-language next actions.
- [x] Keep unavailable/unsupported/busy data explicitly unknown. Do not infer
  admission readiness or stopped work from health, labels or missing records.
- [x] Test stopped services, held work, unknown writes, stale guards, failed polls,
  receipt mismatches and unchanged retained database/receipt bytes.
- [x] Exercise the read-only command against the current deployment and record
  source/observations separately. All six live sources were available without
  findings. No rebuild or workflow import is needed. See
  [inspection evidence](../owner-inspection.json).

Affected source: host inspection script/module, owner-command dispatcher and the
existing maintenance n8n read projection, plus focused tests and owner guidance.
One task still follows the existing runtime path. Inspection only reads the stores
that path already uses; it neither reconciles nor releases work. This adds no
service, database, API credential or automatic recovery policy.

### Regular owner pause/resume — 2026-12-13

Purpose: remove the extra maintenance command choice that confused normal
shutdown/rebuild usage. Owner requested regular pause/resume manage schedules.

- [x] Route regular `pause` through the existing exact-version maintenance engine;
  apply by default, with `pause --plan` for a read-only preview.
- [x] Route regular `resume` / `resume --apply` through that same restoration path.
  Keep legacy `maintenance` calls as compatibility aliases.
- [x] Call the internal runner resume validator directly, avoiding dispatcher
  recursion. Retain initial adoption without a receipt/API key: validate and
  resume the runner only, with initial workflow publication still manual.
- [x] Update affected command, recursion and initial-adoption regression checks.
- [x] Verify a regular-command pause/resume cycle and record exact publication
  readback. Twenty affected tests passed; the live plan/pause/plan/resume cycle
  restored all original versions and graphs with healthy resumed readback.
  This is a host-side CLI change; no runtime image rebuild is required.
  See [regular-command evidence](../regular-pause-resume.json).

Affected files: `factory/scripts/manage.py`, `factory/setup/maintenance.py`,
maintenance regressions and owner docs. A poll/task still follows the same code;
only owner maintenance routing changes. The existing receipt/lock/API client,
drain/free-guard checks, unresolved-write blocking and native resume checks stay
in use. No new store, service, workflow import or task approval is added.

### Poll retention and fresh-history transition — owner authorized 2026-12-12

Purpose: routine reads account for roughly 240 MB of ledger history and repeated
full-history scans delay health/polling. Owner explicitly permits clearing runtime
and old n8n execution history after private archive.

- [x] Keep fresh GET observations only in a process-local cache: 5 minutes,
  256 entries and 8 MiB encoded data. Expiry/eviction/restart permits a fresh GET;
  its old receipt becomes unavailable. No read intent or result is appended.
- [x] Retain durable write intents, authorization, exact outcomes, task evidence,
  and existing history-fence digest/format. Read receipts never authorize writes.
- [x] Reconcile only registered write-request receipts, preserving missing and
  unknown outcome blocking and the current-request exclusion.
- [x] Move blocking health and broker admission checks off the HTTP event loop.
- [x] Bound n8n automatic execution pruning to 500 records / 72 hours (pruning
  is asynchronous and active executions are excluded). Saved workflow settings
  retain successful data, overriding the global default; definitions stay intact.
- [x] Complete full offline regression and retained-history/reset probes.
- [x] Stop old work, archive, reset runtime state and old n8n executions; verify
  workflow/credential preservation and database integrity.
- [x] Rebuild, qualify, resume and observe fresh scheduled polls with ledger size
  and health latency measured. Record actual deployment separately from source.

Adoption completed after the owner separately authorized replacing the Stuck
label on already-closed issue #26 with Done. Its obsolete attempt reference had
blocked Track after the fresh-history reset. The original Track version was
restored without graph changes; subsequent fresh scheduled polls succeeded for
all four workflows. Health remained around 25–32 ms and the ledger stayed at
98,304 bytes with no durable polling receipts. This is a short observation, not
long-term reliability proof. See [transition evidence](../poll-retention-transition.json).

Affected source: `github_broker.py`, `ownership.py`, `api.py`, broker/lifecycle
regressions and Compose retention settings. One-time reset is an owner-supervised
operation, not a new maintained reset service/command. The reset preserves the
workspace quota mount/slots and private owner inputs. A new history lineage is
created only after old writers are stopped; the old lineage remains archived.

The simpler option now selected is to stop durably recording routine reads, then
use the owner-authorized fresh history. An incremental hash cache would introduce
cross-connection invalidation and commit-recovery complexity. It is deferred unless
retained task/write history demonstrates another performance problem. Full fence
checks remain in place; no database schema or digest migration is introduced.

### Then: choose the next demonstrated source of complexity

The ledger-device recovery, scheduling-maintenance and poll-retention packages
are deployed. Before the transition, a 251 MB ledger held about 240 MB of routine
broker responses; repeated full-history scans coincided with CPU saturation and
health timeouts. The change above removes that polling-driven growth. Further
hash caching or readiness consolidation should follow new measurements of the
retained task/write history, preserving unknown-write blocking and anti-rewind
checks. Short successful observations do not establish unattended reliability.

Read-only follow-up on 2026-12-12 measured full-history hashes at 1.15–1.17
seconds on a consistent copy. Every transaction does two hashes. Write-effect
reconciliation parsed all polling bodies in 1.04 seconds; a targeted SQL prototype
read only the 86 write-request receipts in 0.015 seconds with the same result.
The initial candidate was verified append-only hash reuse with strict
invalidation and full-scan fallback. After the owner authorized fresh history,
the smaller change above was selected: stop persisting read observations, target
write receipts and move health checks off the event loop. Hash caching and
duplicate-preflight consolidation remain unimplemented; existing digest/fence
formats and full validation remain. See [investigation evidence](../ledger-performance-investigation-2026-12-12.json).

The owner inspection view now connects retained task/write/job, n8n guard/poll
and maintenance state with next actions. Actual recovery still uses separate
publication/not-started/guard validators. All three targeted helpers now share
installed transport; they retain distinct proofs. The inspection report does
not reconcile or authorize any repair.
History hashing remains linear in retained task/write history, although routine
polls no longer append to it. Any further change there must
preserve unknown-write blocking and the anti-rewind behavior; deleting the fence
or retaining only labels is not an acceptable shortcut.

Revisit records and startup only with a specific reduction in maintained code,
manual steps or concepts. Rename-only cleanups and deleting valid evidence do not
satisfy that purpose. Keep current database formats and native checks in use until
an alternative passes the relevant checks.

## When to consider additional advanced features

These are working readiness checkpoints, not new assignment requirements:

- The owner can explain one task from idea to reviewed PR and identify who owns
  approval, coding, verification, publication and failure handling.
- Current docs agree with the source and distinguish recorded deployment state
  from proposals. Ordinary operation does not require reading historical plans.
- A small product task can be evaluated through the current verifier, with any
  owner intervention and unresolved limitation recorded honestly.
- The next feature addresses a concrete need, and the owner chooses it after a
  short comparison of benefit, new dependencies, permissions and maintenance.

Possible later choices include small run metrics, advisory AI review, task memory
or an MCP tool. None is selected or authorized for implementation by this list.
Start with the least additional machinery that solves the chosen problem; graph
storage or another model call is not a prerequisite for continued simplification.

## Start with one task

A task has two kinds of state. GitHub labels tell the owner where the task is.
The runner's local records tell the program whether work is still running and
whether a result has already been published. Labels alone cannot prove that a
container stopped or prevent a repeated poll from opening duplicate PRs.

Issue #40 / PR #41 is the later recorded example: the current-turn score change
passed independent verification including eight Node product tests, then reached
owner merge and Done. See [the dated task evidence](../issue-40-turn-score.json).
Earlier issue #29 / PR #30 remains evidence from the separate-executor deployment,
including Flagged after existing product tests were deleted. This walkthrough maps
the stages to today's source; it is not a replay or fresh live-service inspection.
For the compact owner-facing path, see [owner decisions](../../docs/architecture.md#owner-decisions-along-that-path).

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

## Implemented responsibilities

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
| Model gateway | Retain | Supports current ChatGPT sign-in and model-only agent access. |
| Exported files and frozen candidate | Retain | Prevent private Git/credential exposure and bind tests to the pushed result. |
| Two job/attempt stores | Retain formats during the next bounded change; review remains open | Distinct attempt/effect and stopped-container facts remain necessary. Consolidate only if it removes code or operator decisions and preserves existing history. |
| Package qualification and deployment identity machinery | Keep safety checks; simplify procedure remains open | Native isolation evidence and uncertain-job blocking remain required. Compare the current ceremony with a smaller startup/update procedure before removing steps. |
| Rootless Docker and resource limits | Keep initially | Already configured; not the first place to spend refactoring effort. |
| Init and image-preparation services | Current implementation; review remains open | These exit after private-input/image preparation and are not extra runners. Review whether startup and helper code can express the same responsibilities more simply. |
| Workflow generators | Keep initially | Editing source and regenerating JSON is safer than maintaining two versions by hand. |
| Historical specs and evidence | Preserve | Design history and genuine-run evidence; no longer an active backlog. |

## Implementation record and open reviews

### 1. Align guidance and understand the existing flow

- [x] Amend constitution to v3.1.0: simplified advanced scope, optional SpecKit.
- [x] Add repository-wide agent guidance and align `factory/AGENTS.md`.
- [x] Trace a recorded real task against the source, as above.
- [x] Record target responsibilities and retain/merge/remove decisions.
- [x] Record baseline regression results before changing runtime behavior.
- [x] Review the ordinary task documentation against approval, question, worker,
  verification and tracking source on 2026-12-13. Clarify runner `done` versus issue
  Done, task approval versus runtime resume, exact question replies, Flagged/QA
  and failed-read guard behavior. This is a documentation review, not owner
  acceptance of overall understandability or new live-task evidence.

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
  plan. See [the recovery evidence](../reboot-recovery-command.json).

- [x] Inventory each record against a concrete question: what is running, what
  source was checked, what result was published, and is it safe to start again?
  See [the state inventory](../../docs/state-records.md). Retain both database formats in
  this increment; no history migration is needed for the duplication below.
- [x] Remove the runner's duplicate task snapshot implementation. Runner and job
  code now import `factory/executor/task_files.py`; archive/receipt formats remain
  unchanged. Remove the obsolete copy-comparison assertion and retain snapshot
  behavior, attack and nested-directory regressions.
- [x] Adopt the shared snapshot implementation after source/native validation.
  Installed hashes/imports matched, native qualification passed, and the runner
  resumed healthy and idle. Owner workflow publishing remains separate; no
  workflow reimport is needed. See [the evidence](../shared-task-snapshots.json).
- [x] Review record consolidation against a concrete code/operator benefit.
  [The updated inventory](https://github.com/MBroholm/software-factory/blob/83917d14577d87469f11bd292db9ea8d0a00aa2b/docs/state-records.md#record-consolidation-review--2026-12-14)
  traces pre-launch intent, actual job state, stopped-proof release and retention.
  One-file storage would retain both state machines and external-effect recovery;
  the existing inspect view already removes separate operator lookups. Keep formats
  for now and reopen against a specific removable write/validator/operator step.
- [x] Fix the smaller demonstrated retention scan exception-handler defect.
  A sweep-level failure must log and retry instead of referencing an undefined
  job and terminating the background notifier. Eligibility/history rules remain.
- [x] Adopt the retention scan retry correction through owner-authorized
  pause/build/qualify/preview/resume. Installed source matched, protected evidence
  was reused unchanged beyond its initial freshness window, and healthy resumed
  readback and all four fresh scheduled polls passed. No workflow import or schema
  migration. See
  [adoption evidence](../retention-scan-retry-adoption.json).
- [x] Review and simplify the targeted recovery helpers. Publication/not-started
  and refinement lease retirement now share installed data-only transport with
  their distinct original validators. Reboot recovery and read-only inspection
  remain separate because their purposes differ. No automatic replay, busy reset
  or generic repair was introduced. Further recovery work needs a concrete problem.
- [x] Review existing qualification reuse and invalidation. The deployed preflight
  already accepts exact owner-qualified evidence after the initial five minutes;
  three recent collections share the same execution identity. See
  [review evidence](../qualification-reuse-review.json).
- [x] Implement the bounded reuse decision inside qualify using existing protected
  acceptance, paused/drained/quiescent checks and private-input binding. Legacy
  proofs require one full run; no acceptance or timestamp is refreshed.
- [x] Adopt qualification reuse: full probes passed, then a paused repeat kept
  the same collection/timestamps with zero model calls and no service restarts.
  Resume restored all four expected versions; native checks remain for changed inputs.
- [x] Review startup services, wrappers and helper scripts. The
  [startup/qualification review](startup-qualification-review.md) traces callers,
  necessary responsibilities, image coupling and the probe source rewriting.
- [x] Implement explicit verifier/gateway image inputs and stable artifact builds
  with isolated validation; source checks and adoption status are recorded above.
- [x] Complete owner native adoption of the image-input changes.
- [x] Adopt the explicit installed native controller after isolated validation;
  native stages passed as recorded above. Qualification gates remain.
- [x] Assess the three-hour stability window before changing qualification rules.
  The sampled idle-polling checkpoint passed as recorded above; no timeout, queue
  accumulation or ledger growth justified more performance work.
- [x] Review and fix the demonstrated Refine discovery-read failure/error
  diagnostics. Initial discovery now precedes guard acquisition; diagnostics and
  owner import/publication/fresh polls are verified in
  [discovery evidence](../discovery-before-guard-adoption.json).
  The earlier unchecked entry was stale. Later uncertain failures still retain
  their holds; no automatic recovery was introduced.

### 4. Validate and adopt each increment

- [x] Prepare a concrete adoption checklist after isolated validation. Identify
  affected workflows, storage, active jobs and deployment changes.
- [x] Owner reviews the changed package; owner manually imports/publishes changed
  workflow JSON. No reimport is needed merely because internal Python code changed.
- [x] Deploy through the existing rootless context after old work is confirmed
  stopped and scheduling is paused; preserve stores. Resume only after checks pass.
- [x] Run a small product task through refinement, approval, build, verification,
  PR and owner review. Record failures and interventions.
- [x] Demonstrate an owner-approved product task through the updated Node
  verifier: issue #40 / PR #41 reached owner merge and Done with eight Node product
  checks included in the independent verifier. Exact head, test results and QA
  limits are recorded in [the task evidence](../issue-40-turn-score.json).
  Another task is useful only to exercise a later meaningful change, including
  the fresh-history runtime when genuine product work is needed; do not create
  tasks merely to inflate the existing task count.
- [ ] Revisit reporting after the simplification/understanding checkpoints above.
  A five-page draft and diagram exist, but report writing and submission readiness
  are not the current work.

## Evidence and parked deliverables — 2026-12-08

The brief requires at least five real issue/PR-linked tasks and a report of at
most five pages. The evidence index already records five historical genuine
runs; product issues #36 and #38 add newer examples on the combined runner.
Do not count repeated attempts, native probes or maintenance sessions as extra
tasks. Keep the older deployment contexts and supervised recoveries explicit.

| Deliverable | Current material | Remaining work |
| --- | --- | --- |
| Architecture and permission explanation | `docs/architecture.md`, `docs/state-records.md` | Select a readable diagram and explain the actual three-service design orally. |
| Specification template | `factory/templates/task.md` | Explain why goal, constraints, observable criteria and questions are separated. |
| Refinement prompt and example | `factory/prompts/refinement.md`, `docs/refinement-example.md` | Distinguish historical examples from the latest product runs and explain the owner's design choices. |
| Five genuine tasks | `evidence/index.md` and linked issue/PR records | Select five concise examples and include failures/interventions rather than synthetic counts. |
| Evaluation | Incident records for #35, #36 and #38; native and regression evidence | Explain successful builds, capture/model/read failures, manual recovery and limits. |
| Report draft (parked) | `docs/report.html`, `docs/build-report.py`, `output/pdf/software-factory-report.pdf` | Reference material only. Owner deferred report writing while simplification continues; do not treat it as the current design authority. |

One concrete verification gap was found during this review: the then-deployed
runner discovered only Python product tests, while the game uses
`product/game.test.mjs`. The old default test warning paths also omitted that file. Issue #38 changed
the existing Node tests. An explicit local Node invocation passed six named
tests; the earlier factory runs must not be described as having independently
run those game tests. The update below resolves the discovery gap for the current package; it does not
retroactively change earlier verification results or establish complete coverage.

- [x] Add source support for named Node product tests alongside Python tests,
  with failure/skip/zero-test refusal and real test identities in the report.
- [x] Add existing JavaScript test patterns to the default Flagged policy and
  check changed/deleted versus newly added tests.
- [x] Complete native positive/negative verifier checks: six real game tests
  passed offline; changing letter A's value in a separate copy failed two game
  tests while the other factory groups passed. The test file was unchanged.
- [x] Adopt the updated package: installed source/policy verified, native
  qualification and explicitly owner-authorized resume passed. At the recorded
  readback the runner was healthy and idle. The owner published all four
  workflows; subsequent polls succeeded. Earlier issue results are not
  retroactively reverified. See
  [the verification evidence](../node-product-verification.json).

## Latest recorded controls observation — 2026-12-13

Regular pause/resume passed 20 affected offline tests and an operational cycle:
preview left state unchanged, pause unpublished/drained workflows and paused the
idle runner, resume preview kept it paused, and apply restored all four original
versions/graphs with healthy resumed readback. The owner separately reported a
successful Compose down/up and native qualification. See
[regular-command evidence](../regular-pause-resume.json). These are dated
observations, not a new inspection by this documentation update or proof of
long-term stability.

## Earlier deployment observation — 2026-12-08

Read-only post-publication inspection at source `83f34ae` found all four workflows
active, executions `3360`–`3367` successful, the global guard free at `3367`,
and runner admission enabled with an empty unheld slot. This is a dated polling
snapshot, not a live health claim or a new task through the Node verifier.
Documentation edits in this pass do not change the deployed runtime.

## Owner actions

No owner action is needed for local guidance edits, code inspection or isolated
offline checks. Before operational changes, the agent must present the exact
package, validation results and manual steps. Initial/manual graph import and
publication, task approval and PR merge remain owner actions. Explicit regular
pause/resume may unpublish the recorded active subset and explicitly publish its
current saved owner-reviewed versions under the owner's 2026-12-14 authorization; this grants no new graph or task approval. This checklist does not authorize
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

## Qualification reuse increment — 2026-12-14

Purpose: avoid recollecting unchanged, already accepted isolation observations.
Affected source: `factory/setup/qualification.py`, `factory/scripts/qualify-test.py`
and focused executor tests. A task still passes through owner approval, singleton
reservation, isolated execution/testing and owner merge; this change only reduces
repeated operator checks before admission. No new store, service or mode is added.
Checks and limits: see [qualification reuse evidence](../qualification-reuse.json).
The owner-authorized full-then-reuse trial passed; see
[adoption evidence](../qualification-reuse-adoption.json).

Validation for qualification reuse: all 16 offline groups passed, with 555 passing events and 12 new reuse/refusal tests. Installed helper hash matched and missing deployment configuration safely refused reuse. Live full-then-reuse adoption passed.

## Next owner checkpoint

The selected workflow changes were imported and verified on 2026-12-15; the
prompt extraction was committed and pushed as `c5b9d1e` on 2026-12-16. The selected QA-feedback extension is adopted with full native qualification;
a genuine QA revision reached Your QA with supervised recovery. Owner review/merge
is complete, and the completed-attempt shutdown correction is now adopted.
An actual occupied-restart demonstration remains unperformed; see the checklist
and adoption evidence for the isolated validation and limits.
Reporting remains parked; overall simplification stays open.

## Prompt source extraction (2026-12-15)

- [x] Move the unchanged coding instructions into `factory/prompts/coding-agent.md`;
  keep refinement instructions in the existing `factory/prompts/refinement.md`.
- [x] Share coding prompt assembly between execution and native verification;
  package the prompt with the runner and include its bytes in package identity.
- Checks passed: all 235 executor unit tests, refinement generator consistency,
  unchanged coding instruction bytes and `git diff --check`.
- [x] Owner-authorized adoption completed on 2026-12-15: Compose rebuild, full
  native qualification, installed-source readback and resume passed. Pending
  workflow updates were imported in the same batch, and all four fresh polls
  succeeded. See `docs/adoption-2026-12-15.md`.

One task flows from its approved payload to the executor, which reads the coding
instructions, appends the payload JSON and sends the combined text to the coding
launcher. The approved payload and independent verification boundaries are unchanged.
