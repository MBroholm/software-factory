# Refinement reliability follow-ups — 2026-12-16

These are outstanding tasks, not implemented fixes. The owner explicitly asked
that the Gemini 503 failure be retained for follow-up after the recovery of
execution 18964 / issue #57. Reporting remains parked.

## Gemini retry exhaustion blocks unrelated work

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
the open problem is safe exhaustion handling and the unrelated-work blockade,
not an absence of retries. #49's new refinement names the committed ENABLE file,
requires updated main and source/licence documentation, and awaits owner approval.
#57 also subsequently reached Ready for approval in a later ordinary cycle.

Next implementation checklist:

- [ ] Review the existing three-attempt 503 policy and backoff with observed data.
  Increasing retries alone leaves the eventual global-blocking failure unresolved.
- [ ] Decide with the owner how a proven unpublished transient failure should be
  surfaced and recovered without blocking unrelated questions indefinitely.
- [ ] Keep ambiguous GitHub writes, changed source, active executions, conflicting
  ownership and published-output cases held for explicit reconciliation.
- [ ] Test retry exhaustion, long Retry-After, malformed/non-503 errors, source
  changes during retry, uncertain writes, and subsequent unrelated question handling.
- [ ] Update affected node notes/layout and documentation in generator sources;
  run generator checks and pinned-n8n parameter/timer checks before adoption.
- [ ] Owner review/import and controlled observation of the chosen behavior.

Likely affected files: `factory/scripts/refinement-runtime.cjs`,
`factory/scripts/build-refine.cjs`, `factory/scripts/refinement-notes.cjs`,
`factory/runner/factory_runner/broker_policy.py`, and existing refinement/broker
checks. Keep one task at a time, owner approval and merge, and normal history.
Do not add another service, store or mode merely to retry a provider request.

## Question publication authorization

A separate source bug blocked issue #49's Building → Waiting for you transition:
`factory/runner/factory_runner/github.py` rejects initial authorization whenever
it sees a later factory question, including when completing publication of that
same already-running attempt. Read-only reproduction passed the trusted Node
planner but failed this Python check. The owner manually set Waiting for you;
Collect independently read it back and released the stopped attempt.

- [ ] Narrow the initial-approval guard without permitting a fresh initial task
  to masquerade as an unanswered continuation. Recheck exact question/attempt
  identity, owner, body and current approval/marker lineage.
- [ ] Add a full broker question-publication and Waiting-transition regression,
  plus negative tests for stale/foreign questions, source changes and renewed
  initial approval. Do not waive source validation for all publication writes.
- [ ] Deploy through the normal owner-approved maintenance process.

Committing a dictionary to main does not update a retained question workspace.
The owner's changed-scope answer requests new refinement and explicit approval
so a future initial attempt can use updated main. No task approval is implied by
this recovery or by the presence of the dictionary.
