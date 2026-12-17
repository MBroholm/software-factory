# Submission status and retained limitations

The owner has confirmed that the report is submitted. The editable English source
is [report.md](report.md); generated PDFs are local artifacts under ignored
`output/pdf/`. Preserve the report as submitted unless a revision is explicitly
requested. Submission confirmation is owner-reported; no WISEflow receipt or
uploaded-file identity was independently inspected.

The report evaluates six selected issues from eighteen completed game tasks.
The [evidence index](../evidence/index.md) links the complete game-task list and
supporting validation, maintenance and recovery records.

## Maintained documentation

Use [the guide index](README.md) to find architecture, setup, operations, permissions
and review instructions. Keep commands and their prerequisites in those guides;
record tests, deployments, incidents and completed increments separately under
`evidence/`. A guide describes supported behavior, not current live readiness.

For documentation changes, check local links/section references, command and
permission consistency, and preservation of unique historical observations.
Runtime or workflow changes require their own affected checks and owner adoption.
Documentation maintenance does not require deployment or publication.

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
these limits. They are disclosed prototype limitations, not authorization for a new
implementation campaign.

## Subsequent maintenance

Keep operating guides and new evidence current without silently changing the
submitted report. If the owner requests a report revision, regenerate its PDF and
check the five-page limit, diagram/caption spacing, table layout and clickable
links. Report links must remain public absolute URLs; generated PDFs stay ignored.

Only actual issue-driven tasks count toward run evidence. Keep failures, retries,
owner intervention and completed history. Documentation maintenance grants no
workflow import/publication, scheduling change, task approval, merge or
runtime-history reset.
