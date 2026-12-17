# Refinement test-harness memory correction — 2026-12-17

Source correction `d1ae9dc` was incorporated into owner-reviewed #53 scope.
The first two attempts did not contain the repair. The third passed 619 checks
and published PR #66; a subsequent owner-approved QA revision aligned the harness
with main exactly and again passed 619 checks. Owner merge d12666f and Done are
verified. See `evidence/issue-53-endgame-completion-20261217.json`.
No service, workflow, runtime isolation or resource limit changed in the harness
repair. The steps below preserve the original failure and recovery rationale.

## What failed

Issue #53, “End the game and calculate final scores”, reached independent
verification. It reported 618 passing checks and one errored group:
`factory/tests/check-refinement.cjs`. The protected verifier payload log survived
workspace return and shows a V8 JavaScript heap out-of-memory crash. Product tests
passed, but overall verification correctly failed, so nothing was pushed or
published as a reviewable PR. The stopped attempt was released to Stuck normally.

The harness used `nativeLabel` on ordinary scenario runs to collect large native
expression fixtures. Each fixture retained a cloned execution snapshot; ordinary
verification never consumed these snapshots. The added fallback/repeated-retry
scenarios increased retained data and crossed the verifier's available Node heap.

## One run through the correction

`factory/tests/check-refinement.cjs` now captures native snapshots and their
per-node run-data clones only when `--native-fixtures` is explicitly supplied.
Ordinary verification still runs every behavioral scenario and assertion, using
its existing in-memory outputs; it does not keep the unused native export data.
Explicit native fixture preparation retains its original behavior. No check was
removed and no resource ceiling increased.

A diagnostic copy of #53's retained verifier output reproduced the original OOM
with a 256 MiB Node heap in the original pinned image. With only this harness file
changed, all 45 refinement scenarios passed under the same cap. The full isolated
regression then passed all 619 checks across 16 groups, with unchanged product
files, 512 MiB container memory, one CPU and no network. Explicit native export
still produced 401 VM contexts; pinned n8n checks passed. Native export remains a
separate diagnostic mode that intentionally retains snapshots.

The original verification remains failed. The corrected diagnostic copy is a
new input and does not become an official factory verification receipt, approved
candidate or publication authorization. Browser acceptance remains separate.

## Adoption and retry — completed #53 example

The #53 adoption/QA revision is complete. This is a repository test fix, not a
workflow or service change. Future task
checkouts need the committed fix on their approved source. No Compose rebuild,
workflow import or model-boundary qualification is required for this file alone.

Regular Stuck retries preserve their original baseline and partial workspace.
Pushing the fix to main alone therefore does not insert it into #53's retry input.
Before reapproving, the retained checkout must receive the authorized harness
repair. The deployed refinement filter excludes ordinary owner comments posted
before entry into the current Ideas/Ready stage. The earlier comment-before-Ideas
instructions were wrong for that filter and caused #53's second failed attempt.

Use this order on the existing issue:

1. Replace Stuck with Ideas.
2. Wait for Ready for approval. This first pass may reuse the old refinement.
3. While Ready, post the repair request below as a **new comment**. Editing the
   earlier comment does not give it a new creation timestamp.
4. Wait for a **new refinement comment** and return to Ready. Check that the task
   text explicitly includes both the endgame work and the harness repair.
5. Only then move it to Approved. The retained product work/baseline is preserved;
   the agent must apply the newly approved repair to that checkout.

A suitable owner comment:

> Keep the retained endgame work. Also fix the blocking factory test harness in
> factory/tests/check-refinement.cjs: collect native expression fixtures and cloned
> native run history only when --native-fixtures is explicitly supplied. Keep all
> behavioral checks and memory limits unchanged. Include this repair in the refined
> task before I approve a retry.

The owner posted this request at 07:14:57 UTC, before applying Ideas at 07:15:13;
that ordering excluded it. The owner later posted a new Ready-stage repair comment, which was captured.
The assistant did not post either comment. Retained work must not be silently
edited, its fingerprint bypassed, or its failed verification rewritten. No retry, new task,
GitHub comment or label change was performed by this diagnosis.

The earlier issue #49 failed in the same factory group, but its original detailed
log was unavailable. #53's confirmed OOM does not establish #49's original cause.


## Second retry diagnosis

Attempt `64a063f7-00ec-5451-98cf-68f757da01b8` again reported 618 passed and one
errored check. Its retained log confirms the same harness OOM, and its frozen
source contains no captured owner comments and the original refinement ID.
Candidate content is identical to the first failed attempt. See
`evidence/issue-53-retry-comment-capture-20261217.json`, including a read-only
source-planner reproduction and a synthetic Ready-stage comment capture check.
This corrects the instructions; it does not change deployed filtering behavior.


## Final completion

Owner feedback applied the prepared conflict patch through the normal QA-return
flow. Final head `9f1df06543f3b6f309c2364c97f22fd08a77048b` passed 619 independent
checks and was owner-merged in PR #66 as `d12666faa3654ade887a5c5b5bc8416f13d27bfd`.
The merged harness is byte-identical to main's repair; Done and retained Flagged
are recorded. Four attempts count as one genuine issue-driven task, including
the two failures. No new browser review is claimed by this record.


## Issue #54: remaining intermittent VM heap growth (2026-12-17)

The snapshot correction above was incomplete. #54's second attempt reached
verification after the candidate-evidence fix, but its unchanged refinement
harness exhausted V8's 256 MiB heap: 622 passed, zero failed, one errored.
A separate unchanged diagnostic passed, so this is intermittent rather than a
reliable failure on every invocation. It does not show a gameplay assertion failure.

The simulator previously compiled the large exported runtime into a fresh VM
for every node execution and expression. It now compiles each Code body once
and uses one fresh context per scenario, updating inputs before each execution.
All exported bodies, scenario assertions, fault cases, step/time limits and
explicit native exports remain. No production workflow or resource limit changed.

Three independent runs passed all 45 scenario groups with a stricter 128 MiB
Node heap (about 49–50 MiB final heap, maximum RSS about 127–129 MiB).
The corrected retained-candidate copy passed all 623 checks / 16 groups in the
512 MiB, one-CPU verifier with a 256 MiB heap. Native checks passed: 542 checks,
401 contexts and all 496 typed broker parameters. These are isolated diagnostics;
the original failed factory receipt remains failed. See
`evidence/issue-54-refinement-vm-memory-20261217.json`.

### Applying the repair to retained work — completed #54 example

No Compose rebuild or workflow import is needed for this test-only change.
However, a normal retry retains #54's old checkout: pushing main alone will not
insert this repair. Use the existing issue and preserve its product work:

1. Replace Stuck with Ideas; wait for Ready for approval.
2. While Ready, post a NEW owner comment requesting the retained save/resume work
   plus the exact harness repair from `docs/issue-54-harness-repair.patch`.
   Paste that patch into the comment so the model-only agent receives the bytes;
   a path alone is unavailable in its old checkout.
3. Wait for a new refinement explicitly including both changes, then review and
   approve it. Do not approve the first reused refinement without the repair.
4. Review the new verified PR normally; independent verification must pass again.

Suggested comment introduction: “Keep the retained save/resume implementation.
Also apply the exact test-harness patch below to factory/tests/check-refinement.cjs.
Preserve all assertions, native fixture exports and resource limits. Include this
repair in the refined task before I approve a retry.” Append the patch in a diff
code block. This explicit scope update needs owner review and renewed approval.
No comment, label change, task retry or approval was performed during diagnosis.


### #54 completion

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

The instructions and patch above are retained as the completed recovery example,
not a pending request to retry #54. No further rebuild/import is needed for it.
