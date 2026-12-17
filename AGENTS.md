# Working on this exam project

`project-brief.md` defines the assignment. `.specify/memory/constitution.md` v3.1.0
records the owner's scope: a simplified advanced factory retaining Basic B and
both advanced foundations. Read the applicable `factory/AGENTS.md` before changing
factory code or workflows.

## Development approach

- Prepare submission before noon on 2026-12-18. Maintain accurate documentation
  and the English report in `docs/report.md`. Generated PDF previews belong in
  ignored `output/pdf/`; regenerate after report edits and check the five-page
  limit, layout and clickable links before submission. Do not start new features or operational changes as part
  of submission preparation; remove further material only when demonstrably obsolete.
- SpecKit scaffolding and superseded specifications have been removed from the
  working tree. Do not recreate them or invoke SpecKit unless the owner asks.
  Prior design versions remain in Git; dated evidence remains under `evidence/`.
- Prefer a short change checklist with purpose, affected files, checks and any
  owner adoption step. Use `docs/submission-checklist.md` for submission checks.
- Explain one task's path through the affected code in plain language. Introduce
  a service, protocol, store or dependency only for an assignment requirement or
  a demonstrated problem, and document why a simpler option does not suffice.
- Interactive maintenance is allowed. Only actual issue-driven factory tasks count
  toward genuine-run evidence. Preserve existing issue/PR links and dated evidence.
- Distinguish current implementation, target design and verified deployment state.
  Do not describe a proposed simplification as implemented or deployed.

## Documentation maintenance

- Update affected guides in the same change as behavior, configuration, commands,
  permissions or recovery requirements. Use `docs/README.md` as the guide index;
  keep it and the root README accurate without duplicating detailed procedures.
- Keep maintained guides, the root README and agent guidance focused on current
  behavior and instructions. Put dated runs, test counts, deployment/adoption
  updates and recovery narratives in `evidence/`, with navigation in its index
  and handoff. The report's evaluation and illustrative examples may cite history.
- Preserve unique historical observations, issue/PR links, failed attempts and
  source identities when removing log-like text. Distinguish source behavior,
  tested behavior, owner-reported acceptance and observed deployment state.
- After genuine task completion, update evidence and adjust the report only when
  the new result changes its evaluation or product description. Do not turn the
  guides or agent instructions into a running completion log.
- When moving or renaming a guide, update current local references, index entries
  and GitHub URLs. Report links must be absolute public URLs for PDF use. Keep
  fixed-revision historical links and original evidence source identities intact.
- Check affected links, heading anchors, command examples and permission wording.
  Documentation-only edits need these checks, not a full runtime regression;
  executable changes still require their appropriate checks and owner adoption.

## Boundaries

Retain owner approval, one task at a time, issue branches, questions, the 30-minute
limit, independent containerized tests, exact verified-candidate publication,
Flagged warnings, and owner review/merge. The agent gets model-only network access,
no GitHub credentials and no Docker socket. Only the runner holds GitHub tokens
and pushes branches. Docker-job supervision is an internal runner module; preserve
the agent/test isolation boundaries when maintaining it.

Local edits and isolated checks may proceed within the authorized scope. Do not
change operational workflows, activate scheduling, approve tasks or merge on the
owner's behalf without explicit session authorization, apart from the existing
narrow owner-maintenance authorization below. Report remaining owner adoption steps.

When explicitly invoked, regular pause/resume may manage publication of the four
bound workflows: pause records the previously active subset; resume previews the
currently saved versions; explicit resume apply may publish those owner-reviewed
versions for that subset. Imports remain manual. Preserve bound IDs, admission/drain
checks and per-attempt publication intents with exact outcome readback. Old graph
or saved-version pins must not block reviewed imports. This grants no task approval,
merge, automatic guard reset or publication of unreviewed workflows.

Do not delete deployment volumes, completed history or evidence during cleanup.
An uncertain old run must be confirmed stopped before admitting new work. The
owner's one-time archived runtime/n8n history reset for the polling-retention
transition is completed and recorded in `evidence/poll-retention-transition.json`.
It is not a reusable reset command or authorization for future history deletion.
Keep archived and live evidence distinct; preserve credentials, workflow definitions,
GitHub issues/PRs and Git history.
