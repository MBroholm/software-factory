# Software Factory architecture

```mermaid
flowchart LR
    Owner["Owner: explicit approval, answers, review, merge"]
    GitHub["Public GitHub: issues, labels, comments, branches and PRs"]
    subgraph n8n["Private n8n, serialized production execution"]
        Refine["Refine: Ideas → Ready for approval"]
        Reserve["Reserve: Approved → Building"]
        Collect["Collect: Building → Your QA, Waiting for you or Stuck"]
        Track["Track: review, closure and cancellation"]
        Guard["Shared fail-stop control row"]
        Refine --- Guard
        Reserve --- Guard
        Collect --- Guard
        Track --- Guard
    end
    Gemini["Gemini: bounded task refinement"]
    Runner["Private runner: SQLite ledger and single attempt slot"]
    Codex["Supervised Codex process in an issue worktree"]
    Owner <-->|approval, answers and merge| GitHub
    Owner -.->|reviewed manual workflow import| n8n
    Refine <--> Gemini
    n8n <--> GitHub
    n8n <--> Runner
    Runner --> Codex
    Runner -->|push verified issue branch| GitHub
```

Refine evaluates owner-authored issues using the versioned [prompt](../factory/prompts/refinement.md),
[task template](../factory/templates/task.md) and [schema](../factory/templates/refinement.schema.json).
The owner explicitly approves the refined scope. Reserve validates the approval
and journals the handoff before starting a supervised attempt asynchronously.
Collect publishes the exact review PR, question, or failure and reconciles the
associated effects. An owner answer can resume previously approved unchanged
scope. Scope changes return to refinement and require renewed explicit approval.
Track follows the exact PR and issue and records cancellation on closure.
See [review](review.md) for the manual QA path.

The n8n guard serializes orchestration and holds on ambiguous writes. The runner
ledger independently records attempt and effect ownership, including across
restarts. An idle guard, a closed issue, or a Done label alone cannot establish
that a worker stopped. See [operations](operations.md) for pause, drain, and
reconciliation.

The [adoption record](../evidence/basic-b-adoption.md) records the operational
four-workflow rollout and scheduled execution readback. The tracked JSON is
portable and inactive. The owner reviews and manually imports matching mapped
copies. The [permissions guide](permissions.md) describes private access and
the isolated test boundary.
