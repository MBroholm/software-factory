# Collect: questions, failures and closed issues

This completes the local source review of Collect's alternative outcomes after
`docs/collect-success-path.md`. Execution rules in these paths are unchanged;
notes now explain the branches and retained evidence more directly. The graph
was imported and verified on 2026-12-15; see `docs/adoption-2026-12-15.md`.

## A stopped question

Band 7 starts only for a trusted stopped question. Collect either reconciles the
exact existing question or reads the current open Building issue, records intent
and posts it once. It reads the comment back before confirming it in the runner.
Then it adds Waiting for you before removing Building, verifies the final state
and exact question again, confirms the state effect and asks for safe slot release.

The slot can become available to another task while the original question and
partial work remain. The question ID and answer grammar are meaningful: Refine
later validates one exact scoped owner answer against the original approved work.
Changed scope returns to refinement and renewed approval. A question comment,
label change or owner-owned factory marker is not initial task approval.

## A stopped failure

Band 8 preserves Stuck and retained-work context. It reuses an exact failure
comment, or rechecks the issue and records intent before a single POST. Readback
confirms the comment; a fresh issue read permits only current Building or already
Stuck. Collect records the state intent, adds Stuck before removing Building,
checks final persisted state, confirms the effect and requests safe release.

A failure does not approve an automatic retry. A new owner approval is required;
the later attempt retains its predecessor and partial-work provenance. Unknown
comment, push, PR or label effects cannot be discarded to get a free slot.

## A closed issue

Any fresh closure check may enter band 9. Collect first records cancellation with
the runner, then reads the attempt again and checks every registered job's stopped
proof. If work is running or uncertain, this poll ends while retaining the slot.
An acknowledgement that cancellation was requested is not proof of termination.

Once stopped evidence is available, Collect checks prior publication state.
A pending earlier transition can be confirmed only if its exact target is already
persisted remotely. Mixed or ambiguous labels stop for inspection. It refreshes
the closed issue before planning the closure transition, verifies final state and
confirmed effects, then requests release with the original stopped proofs.

A closed issue may be reconciled to Done here. In this branch Done means the
owner-closed task is stopped and reconciled; it does not claim that a build
succeeded or a PR was merged. The normal open successful-build route still ends
at Your QA, with owner merge and Track's verification required for successful Done.

## Why the remaining steps stay

| Element | Responsibility |
| --- | --- |
| Fresh issue read and closure branch | Stop publishing to a target that the owner closed or changed. |
| Allowed-state validation | Refuse an old question/failure overwriting a renewed approval. Closure alone does not check this. |
| Intent / HTTP / receipt / independent readback / confirmation | Handle a write that may have committed even if its response was lost. |
| Cancellation acknowledgement and later stopped-proof read | Distinguish a stop request from observed termination. |
| Prior-effect reconciliation before closure | Preserve uncertain earlier writes; closing a task is not permission to forget them. |
| Runner release and acknowledgement | Require generation, stopped jobs and confirmed effects before freeing the singleton slot. |

No further copy-only nodes or safe-to-delete duplicate reads were identified in
these paths. Combining their stages into large Code nodes would hide external
writes and recovery decisions. This is a current review decision, not a permanent
claim that no smaller equivalent design is possible.

Validation is recorded in `evidence/workflow-remaining-paths.json`. Collect's
executable fields and connections compare exactly with the preceding source;
only notes changed. Existing scenario/VM checks remain synthetic, not new live
question, failure or termination evidence.
