# Working on this exam project

`project-brief.md` defines the assignment. `.specify/memory/constitution.md` v3.1.0
records the owner's scope: a simplified advanced factory retaining Basic B and
both advanced foundations. Read the applicable `factory/AGENTS.md` before changing
factory code or workflows.

## Development approach

- Current owner priority (2026-12-08): accurate documentation and continued factory
  simplification. Report writing is paused. A completed increment or passing run
  does not close the overall simplification plan. Retain the report as a parked
  draft; consider optional advanced features only after reviewing the core's
  understandability and stability with the owner.

- SpecKit is optional. Do not invoke its workflows or generate new specifications
  unless the owner requests them. Historical `specs/` files explain previous design;
  their extra mechanisms are not current implementation obligations.
- Prefer a short change checklist with purpose, affected files, checks and any
  owner adoption step. Use `docs/simplification-plan.md` for the current refactor.
- Explain one task's path through the affected code in plain language. Introduce
  a service, protocol, store or dependency only for an assignment requirement or
  a demonstrated problem, and document why a simpler option does not suffice.
- Interactive maintenance is allowed. Only actual issue-driven factory tasks count
  toward genuine-run evidence. Preserve existing issue/PR links and dated evidence.
- Distinguish current implementation, target design and verified deployment state.
  Do not describe a proposed simplification as implemented or deployed.

## Boundaries

Retain owner approval, one task at a time, issue branches, questions, the 30-minute
limit, independent containerized tests, exact verified-candidate publication,
Flagged warnings, and owner review/merge. The agent gets model-only network access,
no GitHub credentials and no Docker socket. Only the runner holds GitHub tokens
and pushes branches. Trusted runner and executor code may be consolidated.

Local edits and isolated checks may proceed within the authorized scope. Do not
change operational workflows, activate scheduling, approve tasks or merge on the
owner's behalf without explicit session authorization. On 2026-12-12 the owner
authorized the explicit maintenance pause/resume command to unpublish and restore
only previously published versions of the four bound workflows, including its
trial during the recovery-package deployment. This does not authorize graph
imports, task approval or merging. On 2026-12-13 the owner requested folding
this behavior into regular pause/resume; the same publication boundary applies.
On 2026-12-14 the owner replaced the exact-version restoration contract: regular
pause remembers which bound workflows were published; resume preview lists current
saved versions, and explicit resume apply may publish those currently saved,
owner-reviewed versions for the previously active subset. Imports remain manual.
Keep publication intents/exact outcome readback for uncertainty, not old graph or
version pins that block reviewed imports. No task approval or merge is granted.
Report remaining manual adoption actions.
Do not delete deployment volumes, completed history or evidence as part of source
simplification. An uncertain old run must be confirmed stopped before new admission.

Owner direction on 2026-12-12 additionally authorizes a one-time archived reset
of factory runtime history and old n8n executions for the polling-retention
transition. Stop all old work first, verify no unresolved effects, preserve a
private archive, credentials, workflow definitions, GitHub issues/PRs and Git
history. This exception does not add an automatic reset or authorize future
history deletion. Record the reset and distinguish archived from live evidence.
