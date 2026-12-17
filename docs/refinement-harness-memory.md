# Refinement test-harness memory correction — 2026-12-17

Source correction committed as `d1ae9dc`; the first two #53 attempts did not
include it in retained retry input. The third attempt implemented the repair and
passed all 619 checks, publishing PR #66. An implementation-layout conflict with
main remains; see `docs/pr-66-conflict-feedback.md`. No service, workflow, runtime isolation, resource limit or task
approval changed. See `evidence/issue-53-refinement-harness-oom-20261217.json`.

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

## Adoption and retry

This is a repository test fix, not a workflow or service change. Future task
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
that ordering excluded it. This diagnosis did not post another comment. Retained work must not be silently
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
