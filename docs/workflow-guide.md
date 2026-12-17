# Workflow guide

Use this guide with the exported n8n canvases. It explains routes and checks;
[operations](operations.md) covers running the factory and
[workflow mapping](workflow-mapping.md) covers instance-specific references.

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
| Collect | Read reserved attempt → inspect stopped outcome → publish verified work, question or failure → confirm/release task | Running work ends the poll and keeps the slot. Closure records cancellation; cancellation acknowledgement alone is not stopped proof. The question/failure/closure bands are alternative outcomes, not later steps of every task. The successful path separates warning, PR, comment, QA and release bands. |
| Track | Choose tracked issue → read current result → recheck planned write → publish marker/state → verify final result | Unchanged results end without write rechecks. Closed issues first request cancellation. Owner merge of the verified PR is required for Done; Track never merges. |

Reserve and Track end their poll without releasing a build reservation. Collect
owns release, subject to runner validation. Refine's guard is a separate row.

## What the extra nodes are doing

| Repeated-looking element | Why it remains |
| --- | --- |
| Plan, recheck, final readback | Plan what should change; check that owner/source/result evidence still matches before writing; then verify what actually changed. Track skips the latter stages when there is no planned write. |
| Journal intent, HTTP write, receipt, readback, confirmation | A network timeout can occur after GitHub committed a write. Retained intent and exact readback prevent duplicate comments/PRs or forgetting an uncertain effect. |
| Add target label before removing source | Avoid losing the visible task state. Partial transitions stop for inspection. |
| Runner attempt reference and stopped-job proof | An acknowledged start is different from a container that has actually stopped. Safe task release needs the latter, plus reconciled external writes. |
| Refine guard update receipt and separate table read | Check both the response and persisted ownership; never release another execution's hold. |
| Track's final result join | Its detailed-PR and no-result paths converge there before the final outcome is checked. |

## Read a complete outcome path

For a successful build, follow Collect through stopped outcome, verified candidate,
warning, PR association, result comment, Your QA and release. A PR body may describe
the original attempt; QA rework publishes current verification in the latest issue
result comment. The release requires confirmed effects and stopped-job proof.

Questions, failures and closure are alternative outcomes, not later steps of every
successful task. Closure requests cancellation and still needs exact termination
and reconciled effects before release. It does not prove a successful merged build.
Empty Refine discovery ends read-only; failure after guard acquisition can retain
the guard. A green poll on the held branch does not establish new refinement.

For bounded Gemini retry/exhaustion routes, see [fallback](gemini-fallback.md).
For issue-comment revisions, see [QA feedback](qa-feedback.md).

## Editing and review

Maintain node notes, canvas bands and connections in the generators, then rebuild
and check the four JSON exports. Follow [authoring guidance](../factory/AGENTS.md)
and run checks appropriate to the changed routes. Generator consistency,
expression fixtures and native workflow tests establish different things; a canvas
preview is a visual aid, not live n8n execution evidence.

Use [the paused workflow-update procedure](operations.md#intentional-workflow-changes)
for reviewed imports under the existing IDs. Generated exports are inactive by
default. Importing, publishing or resuming a workflow never approves an issue.
[Dated canvas reviews and adoption checks](../evidence/maintenance/README.md) remain
separate from this reading guide.
