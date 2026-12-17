# Collect: from a verified build to owner review

This source review followed `c83c37f`; the reviewed graph was subsequently imported
and verified on 2026-12-15. See `docs/adoption-2026-12-15.md`.
Collect reads a task the runner already owns. The coding and independent tests
have finished before successful publication starts. Collect does not run those
tests, approve the task, merge the PR or decide that the issue is Done.

## Follow one successful task

| Canvas band | What happens | Why the extra checks remain |
| --- | --- | --- |
| 1. Read the reserved task and choose its outcome | Read the runner slot and attempt, check the exact issue and closure, then inspect stopped-result readiness. Only a stopped result needs comment/PR history and publication planning. | A start acknowledgement is not stopped proof. A closed issue goes to cancellation before publication; running work keeps its slot. |
| 2. Preserve any Flagged warning | For a flagged result, recheck the issue, record warning intent, add Flagged only if needed, independently read it back and confirm it. Otherwise skip this band. | A successful build can still need owner scrutiny because existing tests or repository automation changed. The warning must survive the QA handoff. |
| 3. Create or reconcile the verified PR | Reuse the exact existing PR, or recheck the issue and record intent before a single create request. Read back the exact candidate head, body, base and actor; confirm the PR in the runner. | A timeout may happen after GitHub creates the PR. It must not cause another POST. A different branch head is not the verified candidate. |
| 4. Publish or reconcile the result comment | Reuse an exact association comment, or recheck the issue, record intent and post once. Read back the exact unedited comment and confirm its identity. | The marker links the issue, attempt, verification and PR. It is machine-readable evidence, not owner approval. |
| 5. Move Building to Your QA | Recheck the issue, current labels and required Flagged warning. Record the state intent, add Your QA before removing Building, then verify the final issue and PR association. Already-QA skips mutation, not readback. | Concurrent owner edits or a changed PR must not be overwritten. Receipt checks and persisted readback answer different questions. |
| 6. Release the completed build slot | Ask the runner to validate generation, every stopped job and confirmed effects before releasing the slot. Validate that release succeeded. | A workflow reaching its last node cannot itself prove the task safe to release. |
| 10. End this poll | Return acknowledged success. | The issue remains Your QA. The owner reviews/merges; Track later verifies the merge before Done. |

Bands 7–9 are alternatives or interruptions: owner question, stopped failure and
issue closure. They are not later steps of every successful result. Refine's
separate guard is never read, reset or released by Collect.

## Removed duplication

`Issue closed`, immediately after `Plan collection`, checked the same initial
issue snapshot already checked by `Closed at Read result issue`. There was no
new issue read between those checks. A closed snapshot had already taken the
cancellation branch; an open snapshot could not become fresh closure evidence
by testing it again. The later branch was removed.

This does not remove any fresh closure read. Each write path still checks its
current target, and final readback still validates publication. A new regression
closes the issue after the initial snapshot and verifies that the fresh pre-write
read reaches cancellation before any GitHub publication. Another covers an
initially closed issue with a stopped result. Existing running/uncertain result,
wrong target/owner, lost acknowledgement and removed-Flagged cases remain.

## Naming and notes

`Done ready` is now `Successful build ready`. “Done” was the runner's internal
result wording and could be mistaken for the issue's final Done label. Its
condition is unchanged. Notes now spell out the true/false PR/comment/QA routes
and distinguish planning, intent, mutation, readback and task release.

The previous single successful-result band contained warning, PR, marker, QA and
release work. Those are now separate numbered bands. This adds visual notes;
it does not add execution steps. Executable Collect nodes decrease from 167 to
166. Every other executable field/connection is unchanged after the explicit
branch removal and condition rename.

## Further reductions

No additional node was removed merely because it looks repetitive. Planning,
write intent, response acknowledgement, independent readback and runner release
still have different failure responsibilities. Hiding them in one large Code
node would make the canvas smaller without making the task easier to explain.
Question/failure/cancellation routes were subsequently reviewed in
`docs/collect-other-paths.md`; their validation and release rules were retained.

See `evidence/collect-success-path.json` for isolated and pinned-n8n checks.
The reviewed graph is adopted; dated isolated evidence remains distinct from the
2026-12-15 deployment record. The local canvas preview at
`factory/local/workflow-clarity-20261214/review.html` includes this follow-up;
it is a source review aid with straight-line edges, not the live n8n canvas.
