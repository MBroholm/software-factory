# Submission checklist

Prepare the existing prototype and English report for the assignment. This pass
changes documentation only: current guides explain the implemented factory;
dated observations belong in [evidence](../evidence/index.md). Keep the editable
report in `docs/report.md` and generated PDF previews in ignored `output/pdf/`.
No new feature or operational change is part of submission preparation.

## Maintained documentation

Use [the guide index](README.md) to find architecture, setup, operations, permissions
and review instructions. Keep commands and their prerequisites in those guides;
record tests, deployments, incidents and completed increments separately under
`evidence/`. A guide describes supported behavior, not current live readiness.

For documentation changes, check local links/section references, command and
permission consistency, and preservation of unique historical observations.
Runtime or workflow changes require their own affected checks and owner adoption.
No deployment or publication is required for this documentation pass.

## Remaining limits

The scope is Basic B plus independent verification and isolated coding, with
owner-approved QA feedback. Neo4j, MCP tools and AI review are absent. Startup,
storage and recovery remain substantial; tests and completed tasks do not prove
unattended reliability or portability to arbitrary hosts.

- Live Gemini fallback access/quality remain unobserved; a prolonged outage can repeat calls and notices.
- Generic tracking of some closed never-started or archived tasks needs improvement; recorded label repairs were workarounds.
- Supervised post-reboot recovery of a terminal result does not establish automatic recovery or restart during active coding.
- Stage-dependent comment capture and bounded diagnostic retention remain usability/reliability limitations.
- Owner-confirmed visual browser acceptance is separate from automated browser coverage.
- Partial local usage records cannot establish unique project tokens, marginal cost or cost per task.

See [reliability evidence](../evidence/maintenance/refinement-reliability-follow-ups.md)
and [the dated handoff](../evidence/session-handoff.md) for observations supporting
these limits. They are disclosed prototype limitations, not a new implementation
campaign before submission.

## Before submission

- [ ] Review the report, especially personal reflection, costs and the six selected task examples.
- [ ] Commit and push the reviewed revision; verify that every report link is publicly accessible.
- [ ] Regenerate the PDF after final report edits; check the maximum of five pages, diagram/caption spacing, tables and clickable links.
- [ ] Confirm the submitted PDF matches the reviewed Markdown; generated PDFs are local artifacts, not tracked repository files.
- [ ] Submit the final report and public repository link through WISEflow; ZIP is not accepted.

Only actual issue-driven tasks count toward run evidence. Keep failures, retries,
owner intervention and completed history. Submission cleanup grants no workflow
import/publication, scheduling change, task approval, merge or runtime-history reset.
