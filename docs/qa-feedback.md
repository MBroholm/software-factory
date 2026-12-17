# Returning a QA task to the agent

Owner issue comments and fresh approval can return a successful task from Your QA
to the agent on the same branch and PR. The owner still reviews and decides merge.

## Owner steps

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

Missing or foreign predecessor responses fail closed. Review context is frozen
with the authorization; it is not editable agent authority.

## Updating and supporting evidence

Changes to this path can affect the runner, coding prompt and workflow generators.
Use [the update procedure](operations.md#intentional-workflow-changes), preserve
existing volumes and task history, and qualify when package identity changes.
Rebuilds or workflow imports do not approve a revision.

[Dated task evidence](../evidence/index.md) includes genuine same-PR revisions,
failures and supervised recovery. Those records retain their original attempt
IDs and verified heads; an extra attempt is not an extra task.
