# Returning a QA task to the agent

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

## Owner steps after adoption

1. On an open issue in **Your QA**, write the requested corrections as issue
   comments. Keep the issue body and approved refinement unchanged.
2. After posting the feedback, replace Your QA with **Approved**. This fresh owner
   approval authorizes the captured revision; the factory never grants it itself.
3. The next eligible Reserve poll starts another attempt on the same `issue-N`
   branch, using the previous verified workspace. The runner tests the new candidate
   independently and updates the existing PR through the branch.
4. Collect posts a new issue result comment with the revision summary, current
   verified head, runner tests, agent-reported checks and unchecked criteria, then
   returns the issue to **Your QA**. You still decide review and merge.

Only comments by the configured owner, posted after the prior QA entry and before
its new approval, are captured (one to twenty comments, subject to existing payload
limits). Edits must precede that approval; edits/deletions afterward stop processing.
Inline PR review comments and PR discussion are not inputs in this first version.
Put the feedback on the issue before moving the label. Changed task/refinement
content requires the ordinary refinement path or a separate task.

The existing PR description remains the historical first-run description. Read the
latest issue result comment for the new summary and verification evidence. Flagged
warnings remain additive; a rework that changes existing tests or automation must
retain Flagged and the current result comment's warning before QA release.

## Stop conditions

The predecessor must be the current, safely released, independently verified
successful attempt, with confirmed push, PR and QA publication. The PR must still
be open with the exact recorded body, title, branch, repository, base and head.
A merged/closed/edited PR or independently changed branch stops the revision.
There is no automatic rebase, replacement PR, force rewrite or recovery reset.

Each revision is a distinct attempt with its own 30-minute limit and owner approval.
The issue branch and PR are retained; earlier attempts, feedback, questions and
verification records remain history. Questions or stopped failures during rework
continue to use their existing scoped-answer or fresh-approval retry paths, retaining
the frozen review context. Repeated polls or reservation requests do not create a
second attempt from the same authorization.

## One task through the implementation

Reserve reads `GET /v2/issues/{issue_number}/qa-predecessor` only after selecting an
Approved issue. The authenticated route returns that issue's current released
success, or explicit null; it does not scan or return all successful history in
the retry queue. `factoryReworkPayload` freezes the new approval, QA event, exact
owner feedback, predecessor manifest, existing PR identity and expected head.

The runner checks that claim against its ledger and independently rereads GitHub
approval, feedback and PR state. The agent receives the previous exported workspace
and captured feedback in its approved payload. It gets model-only networking,
without GitHub credentials or the Docker socket. Trusted Git creates the verified
candidate as a descendant of the prior branch head, with the original approval
baseline retained for verification and Flagged policy.

Publication checks both ancestry and the exact expected remote head. Git's explicit
head lease makes that comparison atomic, including if another actor rewinds the
branch between observation and push. Although the Git option is named
`--force-with-lease`, proven ancestry is mandatory: the allowed update is a
fast-forward and cannot replace history. A changed head or a non-descendant is
rejected before publication. This is separate from task code, which cannot push.

Collect records intent for associating the existing PR, reads it back against the
new verified head and confirms the association without another PR-create request.
Its existing result-comment/state journals and all-job stopped-proof release remain.
Track understands that the historical PR body and new verified issue marker belong
to the same retained PR; it still verifies the owner's merge before successful Done.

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
