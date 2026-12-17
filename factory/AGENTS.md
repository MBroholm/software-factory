# Factory development instructions

## Scope and development priorities

Constitution v3.1.0 and `../project-brief.md` govern the maintained scope: a small
advanced factory retaining Basic B, independent verification and model-only
isolated coding. Use `../docs/submission-checklist.md` for submission checks and
`../docs/report.md` as the English report source. Follow the root priorities;
generated PDF previews belong in ignored `../output/pdf/` and must match the
reviewed Markdown before submission. Superseded specifications
are design history, not an active backlog. Do not recreate SpecKit scaffolding,
add features or change operations as part of submission preparation.

Keep the two trust boundaries that matter for this scope: trusted runner versus
untrusted coding, and trusted runner versus untrusted tests. The runner includes
the Docker-job supervision module in the same process. Keep a model gateway where it is needed to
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

Follow the root `../AGENTS.md` documentation-maintenance rules. Use
`../docs/README.md` to locate current architecture, installation, operations,
permissions, workflow and review guides. Update the relevant guide with a changed
behavior; keep deployment/run observations in `../evidence/` and its index/handoff.
Do not infer live health or publication state from source or old successful runs.

The runner combines GitHub custody and Docker job authority. The model gateway
owns provider sign-in; the initializer prepares private startup inputs. Refine
uses its n8n control-table row; Reserve, Collect and Track coordinate through
runner records. Agent and independent verifier jobs remain isolated from trusted
credentials and Docker authority. Current commands belong in the operations guide,
not duplicated deployment snapshots here.

These AGENTS files govern interactive repository maintenance. The isolated coding
agent receives `prompts/coding-agent.md` plus the approved task; its launcher uses
`--ignore-rules` and does not load repository AGENTS files. Changing that prompt
is a separate runtime change requiring the checks/adoption described in
`prompts/README.md`. Editing AGENTS files alone does not update that agent.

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
During interactive development, automated workflow imports, updates and execution
are permitted only in a designated isolated development/test n8n instance, using
test data and scoped test credentials. This does not grant the isolated task agent
credentials or service-control access.
External writes must target designated test resources. Testing must not replace or activate
operational workflows or process ordinary factory tasks. Verify instance identity, separate
storage/control tables, destinations and credential mappings before testing; an unknown
boundary stops the test. Reuse an existing fixture instance only after verifying
its current identity and isolation; a historical instance name is not proof.

Operational adoption requires owner review of versioned JSON in its pull request and owner
manual import of that reviewed revision into operational n8n. Record necessary instance-specific credential/table/workflow mappings. Per the
owner-authorized simplification, setup/binding/resume do not enforce commit, hash
or graph comparisons for manually imported workflows; uncommitted workflow trials
are supported. Retain the runtime readiness checks and manual import/publish gates.
Subsequent changes require renewed review and manual operational import. This may occur before
merge for final acceptance testing or after merge. Manual import does not require manual
execution of every test. Record tested source revision/hash, imported revision, environment,
actual outcomes and test-copy deltas; distinguish fixture results from real factory runs.

Only the owner grants initial task approval. An answer can resume unchanged-scope
approved work; expanded scope needs renewed owner approval. Preserve earlier
questions, failures and valid evidence, and run missing or change-affected checks.
The owner retains PR review and merge authority. Native qualification and workflow
tests do not substitute for those decisions.

Use `../docs/operations.md` for current recovery and update procedures, not old
adoption records. The root AGENTS file defines the existing narrow pause/resume
publication authorization: preserve the prior active subset, preview current saved
versions and require explicit apply for their reviewed publication. Manual imports,
initial approval and merges remain owner actions. Keep bound IDs, admission/drain
checks, exact per-attempt publication targets and outcome readback; uncertain
publication or work blocks progress rather than silently switching versions.

Preserve deployment volumes, completed history, credentials and evidence. The
completed one-time history reset is historical, not permission to repeat it.
Keep test resources separate from the operational instance; this is an environment
boundary, not a second software mode.
