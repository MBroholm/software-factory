# Restarting with a completed task awaiting publication

This correction was deployed under explicit owner authorization on 2026-12-16.
Rebuild, qualification, resume, installed-source readback and fresh scheduled polls
passed; see `evidence/completed-task-restart-adoption-2026-12-16.json`.
It follows the service-shutdown complication encountered while recovering issue
#42 / PR #43; see `evidence/qa-feedback-recovery-2026-12-16.json`.

## Intended behavior

Shutdown pauses new admission. It selects the owned task and decides whether to
cancel within one ledger transaction, serialized with worker completion/release.
Unfinished work still receives the service-shutdown cancellation and bounded stop
and reconciliation. An already-terminal result keeps its outcome, approved payload,
manifest, verification, pending publication and any existing owner cancellation.
The task slot is retained. Nothing is silently released or retried.

Every registered job must still have exact stopped evidence. Shutdown checks fresh
Docker observations against all retained proofs. Missing, changed or unknown proof,
or an undrained controller, retains a blocking hold. A failure proven never
dispatched needs no fabricated container proof. Existing owner cancellation is
never cleared by this correction.

Startup still pauses admission. To avoid a circular requirement (Collect needs the
slot, while ordinary resume requires an empty slot), the broker permits only the
publication of that already-completed task while admission is paused. It requires:

- The current deployment ownership lease and accepted execution-package readiness.
- The exact occupied slot/generation, a terminal result, no cancellation or hold,
  no active controller, and fresh matching proof for every registered job.
- Normal independent GitHub source/effect authorization, journals and exact readback.

The permitted operations are existing verified PR publication, result/question/
failure comments, additive Flagged, and the corresponding Building-to-result state
transition. This does not open refinement, attempt markers, answer approval, new
reservations or task execution. A per-request observation adapter avoids sharing
observation deadlines with concurrent reconciliation.

If the existing Collect workflow remains published, its next ordinary poll can
finish the preserved task after an unchanged-package restart. Admission stays
paused after release until the owner uses the normal resume process. Regular
maintenance pause still unpublishes all bound workflows; unpublished Collect will
not run. Changed package/readiness, owner cancellation, existing publication
uncertainty or an old shutdown cancellation still require their existing review
or recovery. This correction does not reconstruct or replay old effects.

## One task through the code

`factory/runner/factory_runner/lifecycle.py` preserves its terminal result and
checks stopped evidence. After startup, Collect reads that same result. Its typed
broker request passes a narrowly limited completed-publication check in
`github_broker.py`, wired to current ownership/readiness and fresh Docker proof
through `worker.py`. The normal planner still proves the exact intended write.
Collect reads the publication back and releases through the ordinary all-proof
predicate. The owner can then resume admission; no new task was approved.

No new service, operating mode, database schema, credential or workflow graph is
introduced. Proof checks remain necessary because a terminal label alone does not
establish that every job is stopped.

## Checks and adoption

See `evidence/completed-task-restart.json` for isolated test scope and limitations.
Tests use real SQLite/candidate records and trusted Node publication planning with
fake Docker/GitHub responses. They are not a real service-restart demonstration.

For adoption, use the normal owner maintenance procedure while idle: pause/drain,
rebuild, qualify, preview/apply resume. No workflow import is needed because graph
parameters and connections are unchanged. A real occupied-restart demonstration
should use a designated isolated test environment; do not interrupt a genuine
live task merely to collect evidence. Idle adoption completed on 2026-12-16; no occupied live task was interrupted.
