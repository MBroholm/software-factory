# Reading the four workflows

**QA feedback adopted — 2026-12-16:** owner issue comments plus fresh Approved
authorization continue the same branch and PR. Rebuild, existing-ID imports, full
native qualification and resume passed under explicit owner authorization. See
`qa-feedback.md` and `evidence/qa-feedback-adoption-2026-12-16.json`. Issue #42 / PR #43 later demonstrated a QA revision with supervised publication
recovery; see `evidence/qa-feedback-recovery-2026-12-16.json`. Owner visual QA and
merge remain; older observations below retain their dates.

This 2026-12-14 review addresses the owner's current priority: understanding the
n8n canvases. The revised graphs were imported under owner authorization on
2026-12-15, rebuilt/qualified and resumed with successful fresh polls. Exported
source artifacts remain inactive by default. See `evidence/maintenance/adoption-2026-12-15.md`.

Each workflow performs one part of a task. A scheduled poll may find nothing;
that is a normal end, not a completed product task.

```mermaid
flowchart LR
    Idea[Owner's idea] --> Refine[Refine: clarify the task]
    Refine --> Ready[Ready for owner review]
    Refine -->|four confirmed generation 503s; checked release| Idea
    Ready --> Approval[Owner approves]
    Approval --> Reserve[Reserve: claim and submit one task]
    Reserve --> Worker[Runner: code and independently test]
    Worker --> Collect[Collect: publish the stopped result]
    Collect --> QA[Your QA: owner reviews the PR]
    QA --> Merge[Owner merges]
    Merge --> Track[Track: verify merge and mark Done]
```

Questions and failures branch out of this route. Collect may ask the owner a
question or report Stuck. Refine handles exact scoped answers to previously
approved work; changed scope returns to refinement and renewed owner approval.
Neither importing a graph nor resuming the runner approves a task.

## Follow the numbered bands

Read along connections within a band. The canvas follows connected traversal
rather than the order in which the generator happened to create nodes. A branch
may jump to cancellation, recovery or the final completion band. Refine's question
route is separate from the ordinary refinement route.

| Workflow | Main route | Separate branches / meaning of completion |
| --- | --- | --- |
| Refine | Check hold and discover → claim guard → choose revision → recheck → Gemini or existing output → publish Ready → verify/release guard | Waiting tasks use the owner-answer band. Four confirmed generation 503s use the checked exhaustion band: notice, Ideas return and normal owned release; later polls may retry. Other failures after acquisition keep the hold; discovery failure occurs before acquisition. Empty discovery ends read-only; completion of owned work releases this refinement guard, not a build reservation. |
| Reserve | Check runner slot → choose Approved task → freeze input/reserve → publish Building and attempt marker → recheck/start worker | An occupied slot permits only exact interrupted-submission recovery. Completion acknowledges submission; the task is still running. |
| Collect | Read reserved attempt → inspect stopped outcome → publish verified work, question or failure → confirm/release task | Running work ends the poll and keeps the slot. Closure records cancellation; cancellation acknowledgement alone is not stopped proof. The question/failure/closure bands are alternative outcomes, not later steps of every task. The successful path now has separate warning, PR, comment, QA and release bands; see the follow-up below. |
| Track | Choose tracked issue → read current result → recheck planned write → publish marker/state → verify final result | Unchanged results end without write rechecks. Closed issues first request cancellation. Owner merge of the verified PR is required for Done; Track never merges. |

Reserve and Track now have named bands for their recovery/cancellation paths and
an explicit **End this poll** band. Their old “Confirm and release” heading implied
that they released the task slot; that was misleading. Collect owns that release
with runner validation. Refine's acquisition/release refers to its separate row.

## What the extra nodes are doing

| Repeated-looking element | Why it remains |
| --- | --- |
| Plan, recheck, final readback | Plan what should change; check that owner/source/result evidence still matches before writing; then verify what actually changed. Track skips the latter stages when there is no planned write. |
| Journal intent, HTTP write, receipt, readback, confirmation | A network timeout can occur after GitHub committed a write. Retained intent and exact readback prevent duplicate comments/PRs or forgetting an uncertain effect. |
| Add target label before removing source | Avoid losing the visible task state. Partial transitions stop for inspection. |
| Runner attempt reference and stopped-job proof | An acknowledged start is different from a container that has actually stopped. Safe task release needs the latter, plus reconciled external writes. |
| Refine guard update receipt and separate table read | Check both the response and persisted ownership; never release another execution's hold. |
| Track's final result join | Its detailed-PR and no-result paths converge there. It is an explicit join, unlike the removed single-input copy nodes below. |

## What changed in this increment

- Reserve/Track use purpose-based numbered bands instead of a creation-order grid.
  Collect keeps its outcome bands but orders nodes by connected traversal.
- Refine presents its ordinary route before the owner-answer branch. Stage names
  explain the different guard and task ownership; the old US2 banner is replaced
  by a route/import guide. Existing node notes remain available on the nodes.
- Track's `Read ledger snapshot`, `Recheck ledger snapshot` and `Final ledger snapshot`
  were pure single-input copies. Their predecessors already produce the same
  authenticated snapshot. The three copies are removed and their consumers,
  including broker expressions, reference those predecessors directly.
- First canvas-pass counts (`c83c37f`): Refine 106 unchanged; Reserve 58 unchanged; Collect 167
  unchanged in the first canvas pass (166 after the follow-up below); Track 79 → 76. Stage notes are additional visual guides, not execution
  nodes. Counts alone do not measure understandability.

This is a first concrete canvas improvement, not a claim that every remaining
node name or all remaining Collect nodes are necessary forever. Existing executable
names are mostly retained to avoid broad expression churn in a presentation pass.
The stage titles now provide the plain-language route around them.

## Further simplification candidates

Review a complete outcome path before deleting more checks. The largest remaining
canvas is Collect; its verified-work path and alternate question/failure paths
are a useful next discussion. Moving them into a single large Code node would
hide the writes and checks rather than explain them.

The adopted empty Refine follow-up lets validated empty discovery
end read-only, while candidates still acquire the guard before inspection.
`evidence/maintenance/refine-empty-poll.md` explains the separate no-work paths and concurrency
checks. A fresh operational poll verified this read-only path on 2026-12-15.

## Review and adoption

See [validation evidence](../evidence/workflow-clarity.json). Generator checks,
executable comparison, isolated regression and pinned-n8n VM expression checks
are distinct from visual acceptance in n8n and live workflow execution. The local
HTML canvas preview is a review aid; its straight-line edges are not n8n routing.
The initial source-review increment made no operational changes. The owner later
authorized the 2026-12-15 API import batch; existing workflow IDs and bindings
were preserved. Full native qualification, publication and fresh polling passed.
Future graph changes retain owner review/import authorization. Visual feedback on
the new bands remains welcome and is not an outstanding deployment gate.


## Collect successful-build follow-up

The owner had no time for a joint walkthrough and authorized independent review.
`evidence/maintenance/collect-success-path.md` traces one successful task through the revised bands.
One redundant closure branch was removed; fresh reads and all write/receipt/release
checks remain. `Done ready` is now `Successful build ready`. Collect's local source
has 166 executable nodes and ten numbered bands. Import and post-import polling
were completed on 2026-12-15; no immediate owner action is required.


## Remaining-path review completed locally

`evidence/maintenance/collect-other-paths.md` covers questions, failures and closure. Those
execution paths are unchanged; their checks have distinct responsibilities and
notes now explain them. Closure Done records an owner-closed, stopped/reconciled
task; it is not proof of a merged successful build. At that review checkpoint,
Refine had 107 executable nodes after its empty-poll change; Collect had 166.
Those planned reviews, import and post-import polling verification are complete. Owner feedback may identify further work; no
further reduction is currently selected.


## Adopted refinement fallback — 2026-12-16

Refine currently has 124 executable nodes in eight numbered bands. Band 4 includes
three primary generation attempts and one separately counted fallback. Band 5
handles four confirmed 503s through a failure notice and checked return to Ideas;
band 6 publishes successful refinement, band 7 handles owner answers, and band 8
releases acknowledged work. Later polls may retry Ideas normally. Partial or
uncertain effects still hold. Owner-authorized import, installed source/graph
readback, qualification/resume and fresh polls passed. Live fallback provider
access/quality remain unobserved; see `docs/gemini-fallback.md` and
`evidence/gemini-refinement-adoption-2026-12-16.json`.
