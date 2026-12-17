# Refinement test-harness memory correction — 2026-12-17

Implemented and tested locally; not pushed or applied to issue #53's retained
retry input. No service, workflow, runtime isolation, resource limit or task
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
Before reapproving, choose an owner-reviewed backport into the authorized retry
scope or a fresh task from updated main. For the existing issue, the ordinary owner-controlled route is to add an issue
comment explicitly including the factory harness repair in scope, return #53 to
Ideas for fresh refinement, review the resulting Ready task and explicitly approve.
The retry preserves the prior product work and baseline; the agent must apply the
newly authorized harness repair to that retained checkout. A suitable owner comment:

> Keep the retained endgame work. Also fix the blocking factory test harness in
> factory/tests/check-refinement.cjs: collect native expression fixtures and cloned
> native run history only when --native-fixtures is explicitly supplied. Keep all
> behavioral checks and memory limits unchanged. Include this repair in the refined
> task before I approve a retry.

This comment is a draft only and was not posted. Retained work must not be silently
edited, its fingerprint bypassed, or its failed verification rewritten. No retry, new task,
GitHub comment or label change was performed by this diagnosis.

The earlier issue #49 failed in the same factory group, but its original detailed
log was unavailable. #53's confirmed OOM does not establish #49's original cause.
