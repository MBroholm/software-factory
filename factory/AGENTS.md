# Factory development instructions

## Simplification scope

Constitution v3.1.0 and `../project-brief.md` govern current work. The target is a
small advanced factory with independent verification and a model-only isolated
agent. For the 2026-12-17 submission pass, use `../docs/submission-checklist.md` as
the checklist and `../docs/report.md` as the English report source. Obsolete
SpecKit tooling/plans and the old report have been removed. Keep dated evidence;
historical task lists are not implementation obligations. PDF generation is
deferred. Do not change operations or add features during submission cleanup.

Keep the two trust boundaries that matter for this scope: trusted runner versus
untrusted coding, and trusted runner versus untrusted tests. Runner and executor
are now modules in one process. Keep a model gateway where it is needed to
provide model-only access without putting provider credentials in the agent.
Keep GitHub tokens in the runner; n8n's GitHub effects may use a runner API.

Do not preserve a separate executor service, bearer, HTTP client, artifact transfer
protocol or deployment qualification ceremony merely to satisfy an old plan.
Replace each removed responsibility explicitly and test changed behavior before
removing the old path. Retain uncertainty blocking, normal persistence and history.
Do not introduce a second maintained implementation or an operational mode switch.

Explain meaningful changes to the owner using purpose, task flow, checks and limits.
Use proportional checks. Generated workflow changes still need their generator
consistency checks and affected behavior tests; documentation-only edits do not
need the full factory regression. Isolation changes require real container probes
before operational use; fake transports alone cannot demonstrate isolation.

## Current implementation documentation

Latest product completions are issues #57–59 / PRs #70–72, all owner-reviewed,
merged and Done. Final candidates passed 639, 645 and 649 independent checks;
#58 includes same-PR desktop-fit QA rework. See
`../evidence/issues-57-59-completion-20261217.json`. Earlier deployment observations
below retain their dates; these task results do not certify current live health.

The current Fedora Compose coding MVP is documented in `README.md`,
`../docs/installation.md`, `../docs/operations.md` and `../docs/architecture.md`.
The current volume-based deployment completed issue #29 / PR #30 through merge
and Done. Issue #23 / PR #24 is evidence from the retired earlier deployment.
The source now combines GitHub custody and Docker job authority in the runner;
gateway owns provider sign-in and initializer handles private startup inputs.
The combined runner is deployed, qualified, resumed and owner-published. Readback
confirmed successful scheduled polls and an idle healthy runner. Issues #36/PR #37
and #38/PR #39 are later combined-runner product runs with supervised recovery;
their earlier verifiers did not discover the Node game tests. The corrected Node
verifier and JavaScript Flagged paths are adopted separately; see
`../evidence/maintenance/adopt-combined-runner.md` for current checks, remount recovery and limits.
The 2026-12-09 workflow source keeps the existing table row for Refine alone;
Reserve/Collect/Track coordinate through runner records. The owner imported and saved readback verified all four graphs. Runner resume,
health, owner publishing and fresh scheduled polls passed. Traces `3838`–`3841`
confirmed that only Refine accessed the table. Issue #40 / PR #41 later reached
owner merge and Done on these graphs and the adopted stage-handoff package.
No live refinement/build overlap is claimed.
See the current plan and operations guide before adoption.
Automatic released-job retention and runtime policy discovery are adopted;
`../evidence/session-handoff.md` records the latest observed state and limits.
These accepted tasks are not evidence of unsupervised reliability.
Factory backup/restore and retired-state migration are removed; normal persistence and completed history remain.
Keep current instructions separate from historical evidence and preserve the
owner approval, manual operational import and owner merge gates below.

## Workflow documentation

When implementing or changing n8n workflows in this directory:

- Give every operational node a concise, plain-language `notes` explanation of its purpose.
  Explain important inputs/checks, branch destinations, external writes and failure behavior
  where applicable. Explain why repeated checks exist rather than repeating the node name.
- Update affected notes in the same change as node behavior, conditions, connections,
  permissions or recovery expectations. Remove or rename documentation entries when nodes
  are removed or renamed. Review note accuracy before reporting the change complete.
- Use numbered stage sticky notes to explain the overall flow. Keep their summaries and
  grouping consistent with the current nodes and connections. Enable `notesInFlow` selectively
  for short, useful subtitles so the canvas remains readable.
- For generated workflows, maintain notes and layout in the generator's source, then rebuild
  the JSON. Do not make documentation changes only in generated JSON or the n8n editor.
  Refinement documentation lives in `scripts/refinement-notes.cjs` and is packaged by
  `scripts/build-refine.cjs`.
- Run the relevant generator consistency check after changes. From the repository root,
  refinement uses `node factory/scripts/build-refine.cjs --check`. Its builder rejects missing,
  duplicate, stale or empty node-note entries; human review must still check their meaning.
- When guiding an owner workflow import, give the artifact as a project-relative plain path
  in code formatting, not a clickable file link (links open an inconvenient side panel).
- For parameter-expression changes, check compatibility with the deployed expression engine.
  Importing `n8n-workflow` alone selects a different expression evaluator; this deployment uses the VM engine.
  `tests/check-refinement.cjs --native-fixtures` generates synthetic contexts for
  `tests/check-refinement-native-expressions.cjs`, which explicitly initializes VM evaluation.
  In n8n 2.48.8, omit the redundant negative run index in `.first(1)`; explicit `.first(1, -1)`
  returns undefined in VM parameter expressions. Keep the native regression when changing this.

- Generation backoff must remain below the deployed native in-process wait threshold, with
  `acceptsResumeRequest=false`. Retain native Wait/threshold checks; never introduce durable
  waiting, external resume, automatic guard reset or failed-execution replay.

Documentation/layout changes alone do not require new behavior tests. When intended to be
documentation-only, verify that execution parameters and connections remain unchanged.
## Isolated testing and operational adoption

Constitution v3.1.0 and `../project-brief.md` version 2 (2026-11-25) govern this work.
The coding agent may automatically import, update, and execute workflow JSON only in a
designated isolated development/test n8n instance, using test data and scoped test credentials.
External writes must target designated test resources. Testing must not replace or activate
operational workflows or process ordinary factory tasks. Verify instance identity, separate
storage/control tables, destinations and credential mappings before testing; an unknown
boundary stops the test. Existing `factory-guard-test` fixtures may be reused after verification.

Operational adoption requires owner review of versioned JSON in its pull request and owner
manual import of that reviewed revision into operational n8n. Record necessary instance-specific credential/table/workflow mappings. Per the
owner-authorized simplification, setup/binding/resume do not enforce commit, hash
or graph comparisons for manually imported workflows; uncommitted workflow trials
are supported. Retain the runtime readiness checks and manual import/publish gates.
Subsequent changes require renewed review and manual operational import. This may occur before
merge for final acceptance testing or after merge. Manual import does not require manual
execution of every test. Record tested source revision/hash, imported revision, environment,
actual outcomes and test-copy deltas; distinguish fixture results from real factory runs.

Only the owner grants initial task approval. Unchanged-scope work may resume after the owner's
answer; expanded scope requires renewed explicit owner approval. This is accepted project
policy and requires no instructor confirmation. Preserve the earlier manual stage’s answer and
recovery evidence. The owner retains review and merge authority. Preserve completed tasks and
valid evidence and run missing or change-affected checks. On 2026-12-07 the owner
approved the reviewed combined-runner package for adoption after local and native
validation. Check the manual recovery and adoption steps in
`../evidence/maintenance/adopt-combined-runner.md` before changing services. This does not authorize
volume/history deletion, unrelated resource removal or automatic guard reset.
Operational workflow import, credentials and initial task approval remain owner
actions. Owner direction on 2026-12-12 permits the explicitly invoked maintenance
pause/resume command to unpublish and restore the exact previously published
versions of the four bound workflows, including its deployment trial. It does
not import graphs, publish changed/unreviewed versions or grant task approval.
Owner direction on 2026-12-13 folds this exact-version maintenance behavior into
regular `manage.py pause` and `resume`; initial adoption without a pause receipt
still leaves publishing manual. On 2026-12-14 the owner superseded exact-version
restoration: pause remembers the active subset; resume preview shows current saved
versions and explicit apply publishes those owner-reviewed versions for that subset.
Manual imports remain owner actions. Keep bound IDs, admission/drain checks and
exact per-attempt publication receipts/readback; remove old graph/version pins as
an import barrier. No automatic task approval, merge or guard reset is authorized.
Keep isolated test resources separate from the
operational instance; this is an environment boundary, not a software mode.

Owner direction on 2026-12-12 additionally authorizes a one-time archived reset
of factory runtime history and old n8n executions for the polling-retention
transition. Stop all old work first, verify no unresolved effects, preserve a
private archive, credentials, workflow definitions, GitHub issues/PRs and Git
history. This exception does not add an automatic reset or authorize future
history deletion. Record the reset and distinguish archived from live evidence.
