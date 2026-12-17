# Submission checklist — 17 December 2026

Owner priority: prepare the project and English Markdown report for submission
before noon on 18 December. This pass removes obsolete material and clarifies the
implemented factory; it does not claim that every possible simplification is done.
PDF generation is deferred. Historical increment observations are preserved in
[maintenance evidence](../evidence/maintenance/README.md).

## Changes and checks

- [x] Remove the superseded report, PDF and renderer; use `docs/report.md` as the only current report.
- [x] Remove obsolete specifications and SpecKit scaffolding; retain constitution, Git history and dated run evidence.
- [x] Separate dated maintenance records from maintained documentation and repair references.
- [x] Review code dependencies; remove unused development scaffolding without changing runtime interfaces or workflow behavior.
- [x] Write the English report with diagram, template/prompt rationale, real output, six representative task examples, safety, costs and reflection.
- [x] Run full offline regression after cleanup and record actual results.
- [x] Check document links, removed-file references, deliverable coverage and accidental secrets.

Affected areas of submission cleanup: root navigation/instructions, `docs/`,
historical planning/tooling and evidence navigation. Cleanup does not change runtime
behavior. Separate #56 recovery work has since changed the reconciler and its tests;
its [dated record](../evidence/maintenance/issue-56-reboot-recovery-20261217.md) is
separate from this cleanup. Product behavior and workflow JSON stay unchanged. See [the cleanup record](../evidence/submission-cleanup-20261217.md)
for the exact removal basis, preserved work and results.

## Latest task documentation

- [x] Record #57–59 owner merges, Done transitions and final verified heads; distinguish #58 QA rework from a new task.
- [x] Update current project/product summaries and the six-example report; preserve earlier refinement and reboot recovery evidence.
- [x] Retain full GitHub URLs in the report for later PDF conversion.

See [the three-task completion record](../evidence/issues-57-59-completion-20261217.json).
Existing product instructions cover medium/hard opponents, duplicate-safe local
statistics and local unofficial ratings; no runtime or workflow change is needed
for this documentation update.

## Remaining limits

The implemented scope is Basic B plus independent verification and isolated coding,
with owner-approved QA feedback. Neo4j, MCP tools and AI review are absent.
Startup, storage and recovery remain substantial. Tests and completed tasks do not
establish unattended reliability or portability to arbitrary hosts.

- A live Gemini fallback response/quality check remains unobserved; a prolonged outage can generate repeated calls/notices.
- Generic tracking of closed never-started or archived tasks needs improvement; recorded owner label repairs were workarounds.
- #56 documents supervised post-reboot recovery of a terminal result, not automatic recovery or a restart during active coding. The task subsequently reached owner merge and Done, followed by #57–59 completions. No fresh exact publication or health inspection is claimed.
- Stage-dependent revision-comment capture and bounded diagnostic retention remain usability/reliability limitations.
- Browser QA is separate from automated tests. The owner confirms review, including visual browser acceptance, before merging tasks from Your QA; this is separate from automated browser coverage.
- Local Codex usage records are partial and cannot establish account-wide usage, marginal project cost or cost per task.

See [reliability follow-ups](../evidence/maintenance/refinement-reliability-follow-ups.md)
and [current dated handoff](../evidence/session-handoff.md). These are disclosed
limits for the prototype, not a new pre-submission implementation campaign.

## Owner review and submission

- [ ] Fill name/student details and review the report, especially personal reflection and cost wording.
- [ ] Review the cleanup diff and decide how to commit/push the submission revision; local changes are not yet visible to examiners.
- [ ] When ready, render the Markdown report and verify the final maximum of five pages.
- [ ] Submit the report and public repository link through WISEflow; ZIP is not accepted.

No deployment, workflow import/publication, scheduling change, task approval,
merge or runtime-history deletion is required or authorized by this cleanup.
