# Evidence

The [game-task inventory](game-task-completions-20261217.json) lists eighteen
completed game issues and their merged PRs. The owner has submitted the report;
see [submission status](../docs/submission-checklist.md).

Latest product completions: [#57–59 / PRs #70–72](issues-57-59-completion-20261217.json),
including #58 same-PR QA rework. See the [six-example report](../docs/report.md#4-evaluation)
for the selected task evaluation; recorded check counts remain revision-specific.

## Review and acceptance

All tasks merged from Your QA underwent manual review, including visual browser
acceptance, before merging, as clarified by the owner. Relevant completion records
carry this acceptance directly, including retrospective clarification where it was
not recorded at the time. This applies to earlier merged tasks too; it is not
inferred solely from a merge event.

Statements that an agent or evidence collector did not perform browser checks
describe that actor's scope. They do not mean the owner omitted acceptance. Keep
original agent checklists, test results and failed-attempt records unchanged;
manual acceptance must not be presented as automated or independently repeated
browser testing. No new viewport-specific checks or test results are invented.

## Recording evidence

Commit only sanitized observations and links; distinguish planned, passed, failed and unrun checks.
Synthetic fixture exercises do not count as real issue/PR-linked task runs. The assignment minimum is five real runs. The evidence index records the
historical Basic A/B tally and later combined-runner tasks separately; setup,
maintenance and synthetic probes do not count as additional genuine runs.

Keep raw model responses, memory samples and server-local secrets under ignored `factory/local/`.
Review them before publishing any excerpts. Never commit database/volume backups or credentials.

[The evidence index](index.md) traces the dated genuine tasks and separates native fixtures, actual
checks, failures/interventions and retained limitations.

The historical model decision and owner acceptance are complete; see [Gemini evaluation](gemini-evaluation.md)
and [v3 owner review](gemini-v3-review.md). Historical local failures remain in
[Ollama evaluation](ollama-evaluation.md). Guard-only native tests are recorded in
[guard validation](guard-validation.md).

[US1 refinement validation](refinement-validation.md) records completed revision-specific native/live exercises and their limits.
The index links its real issue/PR evidence separately from synthetic checks.
See [operations](../docs/operations.md) for the owner-controlled import/recovery boundaries.

[The local-file dependency audit](local-evidence-audit.md) classifies private references,
links the committed substitutes and records remaining verification limits. Published claims
must include sanitized methods, identity, outcomes and limits or durable public references.
Private paths are optional supporting records or regeneration destinations, never the sole
published justification for a PASS. Historical operator observations must be labeled as such;
retaining a hash alone does not make an unavailable record independently verifiable.

[Maintenance records](maintenance/README.md) are dated development history, separate
from current guides. [Submission cleanup](submission-cleanup-20261217.md) records
removed scaffolding, preserved evidence and current checks. Historical links to
retired documents use fixed Git revisions; file paths and hashes inside original
JSON observations retain their original meaning.
