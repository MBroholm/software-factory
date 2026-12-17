# Refinement reliability follow-ups — 2026-12-16

This file tracks outstanding tasks and dated resolution updates; each section
distinguishes open work from adopted corrections. The owner explicitly asked
that the Gemini 503 failure be retained for follow-up after the recovery of
execution 18964 / issue #57. Reporting remains parked.

## Gemini retry exhaustion — correction adopted; live fallback observation pending

Execution 18964 failed at Evaluate generation attempt after three generation
responses returned HTTP 503 / UNAVAILABLE. Its only confirmed GitHub effects were
the Ideas → Refining entry-label pair; it published no refinement. The existing
bounded retries exhausted and deliberately retained the global guard and issue
lease. Later successful polls only reported the existing hold, so the changed-
scope answer on issue #49 was not processed. The failed run stopped at
2026-12-16 15:19:54.683 UTC; this was a provider-generation failure, not a coding
agent failure or a missing dictionary file.

The owner authorized a one-time recovery: temporarily unpublish/drain all four
workflows, verify exact stopped ownership and confirmed writes, return #57 to
Ideas without changing its content, retire that lease, change only that guard's
busy flag, then restore the original published versions. This does not authorize
future automatic guard reset or failed-execution replay.

After recovery, fresh execution 19253 refined #49 successfully. Its generation
responses were **503, 503, then 200**. This confirms that bounded retries can help;
the problem identified at that checkpoint was safe exhaustion handling and the unrelated-work blockade,
not an absence of retries. #49's new refinement names the committed ENABLE file,
required updated main and source/licence documentation. The owner subsequently
approved, retried after verification failure, requested a documentation-only QA
correction, and merged final PR #61; Done is verified. See
`evidence/issues-48-49-completion-20261216.json`.
#57 also subsequently reached Ready for approval in a later ordinary cycle.

Implementation and adoption update — 2026-12-16: the owner selected a single fallback
after the three primary calls, plus checked failure completion returning to Ideas.
Implemented, isolated-tested and adopted under owner authorization; see
`evidence/gemini-refinement-adoption-2026-12-16.json`. See `docs/gemini-fallback.md` and
`evidence/gemini-refinement-retry-validation.json`.

- [x] Retain 10/30-second primary backoff and add one fixed Gemini 3.1 Flash-Lite
  attempt after a further 30 seconds, with a separate token count.
- [x] Four confirmed generation 503s post an execution-specific failure notice
  and return to Ideas before completing the lease and normally releasing the owned table guard.
- [x] Keep changed source, conflicting ownership, prior publication, unresolved
  effects, timeouts and uncertain state writes held. No generic reset or replay.
- [x] Cover fallback success/exhaustion, long Retry-After, malformed/non-503 errors,
  source changes during backoff, counting failures and uncertain writes; verify
  later polls can retry Ideas normally, including repeated exhaustion then success.
- [x] Update generated node notes/layout; check generator consistency and pinned
  native n8n expressions and in-process Wait behavior.
- [x] Owner-authorized existing-ID Refine import, rebuild/qualification/resume,
  installed-source and graph readback, and all four fresh successful polls.
- [ ] Observe a controlled or natural fallback response with the deployed credential;
  synthetic tests do not establish live model access or fallback refinement quality.

Affected files: `factory/scripts/refinement-runtime.cjs`,
`factory/scripts/build-refine.cjs`, `factory/scripts/refinement-notes.cjs`,
`factory/runner/factory_runner/broker_policy.py`, and existing refinement/broker
checks. Keep one task at a time, owner approval and merge, and normal history.
Do not add another service, store or mode merely to retry a provider request.

## Question publication authorization — deployed 2026-12-16

Inspection after #50 completed confirmed the original guard in source and the
installed runner. The owner then requested the source fix: it is now implemented
and regression-tested, then adopted under explicit owner authorization with
qualification, installed-source readback and successful fresh polls. #49 used a
manual Waiting-label workaround. See `docs/question-publication-fix.md` and
`evidence/question-publication-fix.json`.

A separate source bug blocked issue #49's Building → Waiting for you transition:
At that checkpoint, `factory/runner/factory_runner/github.py` rejected initial
authorization whenever it saw a later factory question, including publication of that
same already-running attempt. Read-only reproduction passed the trusted Node
planner but failed this Python check. The owner manually set Waiting for you;
Collect independently read it back and released the stopped attempt.

- [x] Narrow the initial-approval guard without permitting a fresh initial task
  to masquerade as an unanswered continuation. Recheck exact question/attempt
  identity, owner, body and current approval/marker lineage.
- [x] Add a full broker question-publication and Waiting-transition regression,
  plus negative tests for stale/foreign questions, source changes and renewed
  initial approval. Do not waive source validation for all publication writes.
- [x] Deploy through normal owner-approved maintenance; see
  `evidence/question-publication-adoption-2026-12-16.json`. No graph import was needed.

Committing a dictionary to main does not update a retained question workspace.
The owner's changed-scope answer requests new refinement and explicit approval
so a future initial attempt can use updated main. No task approval is implied by
this recovery or by the presence of the dictionary.


## Verification failure diagnostics — issue #49 follow-up

The fresh dictionary attempt `04a10e91-f020-5fc2-a02b-3534531747cf` safely reached
Stuck after independent regression reported 584 passed, zero failed and one errored
check (`factory/tests/check-refinement.cjs`). The public reason combines several verifier failure cases; the summary alone
does not establish a timeout or exact cause.
The same check passed against the preserved candidate in the pinned offline image.
The detailed original supervisor log was no longer present in the released job's
workspace, although the exact candidate snapshot and report remained retrievable.

- [ ] Retain bounded, sanitized failure-group diagnostics with stopped verifier
  output before ordinary workspace retention removes its detailed log. Keep
  secrets and raw model responses out of public evidence.
- [ ] Investigate timing sensitivity only if reproduced or supported by retained
  diagnostics; do not describe an unproven VM timeout as the established cause.
- [ ] Preserve independent verification and normal owner-approved retry. A manual
  diagnostic pass must not promote the failed attempt or bypass publication gates.


The full diagnostic rerun against the same candidate also passed: 16 groups,
585 passed, no failed/errored/skipped checks. See
`evidence/issue-49-verification-error-20261216.json`. This does not overwrite the
original failed attempt, establish its precise root cause, or grant a retry.
The owner subsequently used Stuck → Approved; the retry and final documentation
QA revision each passed 587 checks, and PR #61 merged/reached Done. This later
success does not establish the original error's precise cause or remove the
need for better failure diagnostics.


## Historical closed-task tracking — newly observed

Track execution 19451 failed at Read attach ledger while processing closed issue
#35, then labelled Stuck. Its historical referenced attempt returned HTTP 404 /
unknown attempt from the current ledger. The owner subsequently moved #35 to Done;
Track execution 19527 succeeded and inspection was clear after #50 completed.
This operational symptom is resolved; generic archived-task handling remains open.

- [x] Owner moved closed #35 to Done; latest Track poll succeeded and inspection
  became clear. No archive reconstruction or generic source fix is claimed.
- [ ] Review how tracking should handle explicitly archived historical tasks
  without silently forgetting uncertain ownership or blocking unrelated tracking.
- [ ] Record any owner-approved reconciliation; no automatic deletion, fabricated
  result, label reset or new task approval is authorized by this note.


## Closed, never-started task tracking — observed 2026-12-16; confirmed 2026-12-17

Track alternated between current work (#51, then #52) and closed issue #63,
“run instructions”, which retained Ready for approval. #63 had a refinement marker
but no coding-attempt marker. The candidate filter admits closed non-Done tasks;
association produced `runner_id=null`, and `/v2/attempts/null` returned HTTP 422
`invalid attempt UUID`. The failure surfaced at Read attach ledger.

The owner changed #63 to Done at 2026-12-16 19:03:26 UTC. Eleven retained later
Track executions that day succeeded (19829–19869); #63 was no longer selected.
This is label cleanup, not a generic source fix. See
`evidence/track-issue63-label-resolution-20261216.json`.

- [x] Verify owner label correction and successful subsequent polls.
- [ ] Design/test closed never-started task handling before requesting a runner
  attempt. Preserve conservative handling of actual or unknown attempt ownership;
  do not infer stopped work or fabricate a result from issue closure.
- [ ] Owner review/import any eventual Track graph change. No graph, scheduling,
  guard, task approval or ledger-history change was made during this diagnosis.

This differs from historical #35's unknown archived attempt (HTTP 404). A separate
2026-12-17 discovery connection failure, execution 19872, returned typed-read HTTP
503 before selecting an issue. Track 19876 subsequently succeeded and inspection
was clear; this does not establish a root cause for that transient connection error.


## Issue #53 verifier heap exhaustion — correction adopted, 2026-12-17

The stopped/released attempt cb74df7e-d7b1-5459-9bdb-3763942d6fbd reported 618
passed and one errored refinement-harness check, with no pushed candidate. Unlike
#49's diagnostic, its original protected payload log was available: V8 exhausted
its JavaScript heap. Native-expression snapshots were being retained even in
ordinary verifier mode. Capture is now explicitly gated by `--native-fixtures`.

- [x] Reproduce the original OOM under a bounded heap using retained output.
- [x] Keep all 45 behavioral scenarios and explicit native export; validate the
  one-file memory fix under the same cap and pinned native n8n engine.
- [x] Diagnostic full regression: 619 passed, no failed/errored/skipped checks,
  16 groups; only the harness file changed and product files remained unchanged.
- [x] Source correction entered newly approved scope after the Ready-stage
  comment; the QA revision aligned it exactly with main and passed 619 checks.
  Owner merge d12666f/Done is recorded in
  `evidence/issue-53-endgame-completion-20261217.json`. Original failed runs remain.

See `docs/refinement-harness-memory.md` and
`evidence/issue-53-refinement-harness-oom-20261217.json`. The original failed run
remains evidence; this is not an accepted PR or another genuine task. Earlier
#49's precise failure cause remains unproven.


## Issue #53 repair comment excluded on retry — 2026-12-17

The owner followed the assistant's comment-then-Ideas instructions. The deployed
`analyze` filter excluded the comment because it was created 16 seconds before
Ideas. It reused the old marked refinement; the second frozen task still had no
captured comments, identical candidate content and the same verifier OOM. Both
attempts stopped and released safely. This is a guidance/order failure, not proof
that the local harness correction failed.

- [x] Verify exact comment/event times, frozen source, retained OOM log and equal
  candidate content hashes; correct the recovery instructions.
- [x] Offline source planning reproduces exclusion before Ideas and capture of a
  new comment while Ready, requiring a new refinement rather than reuse.
- [x] Owner completed the corrected Ready-stage comment/review/approval sequence;
  refinement captured 7799752538, followed by successful build and QA revision.
- [ ] Consider simplifying explicit re-refinement comment selection while retaining
  source integrity and deliberate exclusion of old QA/session discussion. No
  filter, graph import or scheduling change is implemented here.

See `evidence/issue-53-retry-comment-capture-20261217.json` and
`docs/refinement-harness-memory.md`. No label, comment, approval or task retry was
performed by the assistant.


## Issue #54 remaining VM heap growth — adopted, 2026-12-17

Snapshot gating alone was insufficient: the second #54 attempt hit a confirmed
intermittent V8 OOM. Compiled-script caching and one fresh VM context per scenario
passed three stricter 128 MiB runs and native checks. The explicitly refined and
owner-approved retry passed 623 official checks, and PR #67 was owner-merged and
labelled Done. Both earlier failures remain recorded. See
`docs/refinement-harness-memory.md` and
`evidence/issue-54-save-resume-completion-20261217.json`. No live retry, guard
reset or workflow change was performed by this completion recording.
