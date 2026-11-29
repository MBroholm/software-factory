# Software Factory project audit

Baseline `674b24cad688ef2919e6955f2f8b77b9183ceb35` on review branch `003-audit-factory-project`. Validate generated workflows and mappings locally with synthetic inputs, runner behavior in its local Python environment, and public run provenance against GitHub. Use read-only deployment evidence for installed state. Any native execution requires fresh isolation verification. Owner review, operational import and readback apply to the resulting workflow package.

## Inventory and findings

The baseline inventory used `git ls-files` and searches for stage terms, legacy filenames, Markdown links, mapping paths, generated artifacts, and installed consumers across the following areas.

| Area | Baseline sources and purpose | Finding and disposition |
|---|---|---|
| README and docs | Entry point, architecture, operations, review, permissions, setup, mapper and prior model trials | A01: current entry point still described a manual-only architecture. Reconcile with the four builders, runner and observed adoption receipt. Keep dated bootstrap procedures and links for historical evidence. |
| factory scripts, config, workflows | Builder sources, generated JSON, placeholder IDs, mapping examples and local generated directories | A02: active display names and mapper output paths used stage names. Normalize active names and separate output targets. Keep issue/comment marker formats and graph identities. |
| factory runner and Compose | Compose project, volumes, user units, account, configuration and tests | A03: Compose name is a storage namespace. Keep it and verify available read-only evidence before considering migration. Unit filenames already describe their roles. |
| factory tests and setup | Current offline checks, native fixture scripts, retained trial and guard records | A04: retire redundant maintained entry points only after consumer search. Preserve historical fixture IDs, routes and export provenance where existing test consumers depend on them. |
| factory prompts, templates and schemas | Embedded runtime refine inputs and runner result contract | Retain stable, versioned contracts. Builder checks verify packaging. |
| product | Product boundary and task ideas | Verify current entry points and preserve product content. |
| evidence and previous specs | Run evidence, adoption records, implementation snapshots and requirement history | A05: contextualize historical snapshots and trace five public issue/PR pairs. Preserve original outcomes, fingerprints and completed statuses. |
| project brief, .agents, .specify and ignore files | Assignment stages, development skills/templates/integrations, constitutional approval and adoption rules | Preserve governing requirements and historical diagrams. Existing ignore rules cover local credentials, build outputs, caches and mapped artifacts. |

## Documentation walkthrough

Reviewed the README paths against builders, Compose, runner service and CLI, the tracked
test and mapping entry points, constitutional policy and the adoption record. The historical
operations material now follows the current runbook. The current Mermaid diagram replaces the
obsolete manual-only diagram in the architecture guide. The three assignment diagrams retain
their original stage descriptions.

| Environment and revision | Procedure | Outcome and evidence |
|---|---|---|
| Local audit working tree over baseline above | Trace README through lifecycle, permissions, setup, import, review and recovery | Four workflow roles, two independent ownership records, explicit approval and owner merge/import align with the maintained sources and v2.0.0. |
| Operational, last recorded Phase 8 | Compare documentation with retained owner rollout and readback | Four active workflows and successful schedule executions were recorded on 2026-11-28. Current deployment and the audit package require separate readback. See [adoption](basic-b-adoption.md). |

## Installed identifiers and compatibility

| Finding | Retained identifier or contract | Consumer and verification | Retirement condition |
|---|---|---|---|
| A03 | Compose project `software-factory-basic-a` and resulting container/volume namespace | NAS Docker readback on 2026-11-29 showed operational `software-factory-basic-a-n8n-1` on loopback 5678 mounted to `software-factory-basic-a_n8n_data`. The designated test container used `factory_guard_test_data` and loopback 5679. Source matches the installed operational storage namespace. | Rehearse with a stopped-volume backup and matching n8n encryption configuration, confirm restored workflows, credentials and state using the new project name, and demonstrate rollback to the original namespace before renaming. |
| A03 | `factory-runner.service`, `factory-attempt@.service`, private account, ledger and work paths | Service descriptions now name the Software Factory. Unit filenames, executable directives and runner configuration/storage remain stable. Prior rollout readback is in the adoption record. | Treat a future identity or path migration separately. Demonstrate stopped units, retained attempt and effect history, and rollback with representative state before switching. |
| A02 | Deployed workflow identities and saved credential display names/IDs | Portable workflow and credential placeholder display names changed. Existing credential IDs, settings, parameters, graph links, node IDs and workflow version metadata compare equal against baseline. Instance-owned names and IDs stay in private mappings. | Owner matches the reviewed artifacts to existing workflows and credential IDs in the manual import, then verifies published IDs, schedules, settings and mappings. Any optional credential rename needs a before/after reference check. |
| A02 | Comment markers, runtime fingerprint and Refine metadata key `basicA` | Existing task provenance, exact-output/refinement lineage and historical source fingerprints. Generator comparison checks runtime bytes. | Preserve for historical lineage. Change versioned formats only with explicit compatibility for older issues, exports and manifests. |
| A04 | Historical fixture names and routes, source hashes and story IDs | Earlier bridge/schedule/export sources and evidence collectors reference these identifiers. Current fixture preparation uses the four portable workflows instead. | Preserve with the recorded revision while cited. |
| A02 | Old local mapper copies and historical scripts under ignored `factory/local/` | Prior manifests and local operator records use the original paths. They remain private. New check mode ignores them. | Regenerate and verify the current target copies, preserve any import receipts needed for provenance, and have the owner update private callers before optional cleanup. |

## Historical material and removals

- The brief and constitutional stage rules remain the assignment and governance authorities.
  Prior feature specs and their completed tasks describe the revisions in which they were
  carried out. Historical command lines and asset filenames in these records refer to the
  indicated revisions. The evidence index distinguishes its November 26 snapshot from its
  later five-run tally. The archived trial guides and bootstrap procedures remain linked.
- Removed the superseded standalone US1 expression checker. The later VM checker covers
  its synthetic parameter checks plus workflow notes, version validation and real Wait
  method/pagination checks. Consumer search found only historical source-fingerprint records
  for the older file.
- Removed the recovery command wrapper. Its only effect was to append `--recovery` and run
  the same workflow suite. The current suite and guide run the underlying command directly.
  The prior completed task retains the then-current wrapper name.
- Retired aggregate manual-factory fixture preparation. The clean-checkout baseline check
  failed because current Reserve has no `Post handoff` node. The existing clean-checkout
  check now exercises both current mapper CLIs, including fixed-path rejection regressions.
  The earlier bridge/schedule tests remain tied to their recorded source revisions.
- The product README and product ideas remain product-facing. The product README now points
  to the existing issue/PR loop and evidence, replacing the pre-bootstrap status.

## Five genuine runs

Public GitHub issue, timeline and PR readback on 2026-11-29 confirmed matching cross-references,
`issue-N` branches, accepted head SHAs, explicit Approved events, merges by MBroholm and Done
labels. This readback records later issue states independently of the dated run snapshots.

| Stage and observed environment | Issue and PR | Accepted head and outcome | Intervention or provenance gap |
|---|---|---|---|
| Manual stage, Fedora Codex and operational n8n | [#1](https://github.com/MBroholm/software-factory/issues/1) · [#5](https://github.com/MBroholm/software-factory/pull/5) | `d0101c4`, merged, issue currently closed/Done | Owner supplied the localhost/placeholder decision in comment 7170400632. The original snapshot did not observe automated QA/Done. |
| Manual stage, Fedora Codex and operational n8n | [#9](https://github.com/MBroholm/software-factory/issues/9) · [#10](https://github.com/MBroholm/software-factory/pull/10) | `b84bfef`, merged, issue currently closed/Done | Owner clarified README scope in comment 7197318202, paused and recovered Track after execution 133. Later QA/Done evidence lacks full successful node-level traces. |
| Runner stage, operational runner `5b9bdc3` and workflow cutover `70beef6` | [#13](https://github.com/MBroholm/software-factory/issues/13) · [#14](https://github.com/MBroholm/software-factory/pull/14) | `e1b316c`, merged, issue currently closed/Done | Owner corrected a PR-creation permission denial and reconciled execution 7828. Private logs supplement public evidence. |
| Runner stage, operational environment | [#15](https://github.com/MBroholm/software-factory/issues/15) · [#16](https://github.com/MBroholm/software-factory/pull/16) | `53e9e52`, merged, issue currently closed/Done | Owner added a scope constraint before explicit approval. The agent reported pre-commit checks. |
| Runner stage, operational environment, agent checked from `9149de1` | [#19](https://github.com/MBroholm/software-factory/issues/19) · [#20](https://github.com/MBroholm/software-factory/pull/20) | `5bea51c`, merged, issue open/Done | Prior Track failure on #17 is recorded. Exact guard reset was unavailable, and #17/PR #18 were excluded from the tally. |

Run details and original claims remain in the [evidence index](index.md) and
[operational run record](basic-b-real-run.md).

## Review validation

The 2026-11-29 local rerun used a disposable copy of 126 factory input files from the audit working
tree over baseline `674b24cad688ef2919e6955f2f8b77b9183ceb35`. The source snapshot SHA-256
is `2c7debb508e7ce8f251052056eba1b6eb5b2c3cb27fdb92143922915cb1d9a33`.
To reproduce the fingerprint, take the byte-sorted unique paths from
`git ls-files -z --cached --others --exclude-standard -- factory`. Keep existing files,
excluding Markdown outside `factory/prompts/` and `factory/templates/`. Feed SHA-256 the
concatenated records `path + NUL + lowercase SHA-256 hex of file contents + LF` in that order.
The Markdown prompt and task template are generator inputs. The snapshot excludes ignored
local state, including private mappings and generated copies.

The rerun used Node.js 24.19.0 and Python 3.15.2 on Fedora Linux x86-64, with the existing
runner dependency environment and `PYTHONPATH` pointed at the copied `factory/runner`.
The workflow suite used that same interpreter via `FACTORY_TEST_PYTHON`. The commands
were run from the snapshot root:

```sh
node factory/tests/check-workflow-mapping.cjs
node factory/tests/run-runner-validation.cjs
python -m unittest discover -s factory/runner/tests
```

The **local mapping, generators, workflow behavior and runner** rows below report this
rerun. The structural comparison, reference audit and deployment observations are retained
from the original audit. The native result is also historical. Its private
`factory/local/evidence/project-audit/native-c17ba837093f4b97aa870c042272ad2bcb9c54989a23a04dde097bdaa60861e5.json` receipt (SHA-256
`c17ba837093f4b97aa870c042272ad2bcb9c54989a23a04dde097bdaa60861e5`)
identifies the tested inputs with 101 per-file hashes, including the four workflow hashes
below. The saved validation script hash differs from the local rerun's script. Native VM
checks were not rerun. Operational adoption and readback remain pending.

| Target | Check and result |
|---|---|
| Operational and isolated local mapping, synthetic inputs in a disposable checkout | Passed both new target paths, four inactive files per full manifest, selected Collect and its manifest, both source and mapped hashes, mode 0600, secret canary exclusion, role/target rejection, and old-only and stale-output failures without writes. The targets were verified independently. `check-workflow-mapping.cjs` passed 10 groups and `check-isolated-preparation.cjs` passed its destination checks. |
| Portable work package | All four generators passed `--check`. Structural comparison with baseline found only workflow and credential display names changed. Executable parameters, code and fingerprints, IDs, node notes, transitions, settings, and inactive export state matched. |
| Local workflow behavior | Passed 35 refinement groups, 19 reservation policy groups, 25 tracking groups, attempt/question/review checks, and 32 full runner workflow scenarios using SQLite and fake external effects. The combined command was rerun with process permissions after sandbox subprocess errors. |
| Designated test n8n 2.48.8 | NAS readback verified separate Docker storage and loopback port. Read-only VM checks used synthetic contexts with no saved credentials, HTTP calls, table access or workflow import. Passed 2,670 checks across Reserve (1,135), Collect (1,009), Track (354) and Refine (172). Core Wait checks passed at 10 and 30 seconds and on cancellation. The audit changes display names only, so no scheduled end-to-end import or execution was required or run. |
| Local runner | Python unittest discovery ran 97 tests. 96 passed and the opt-in isolated systemd deadline test was skipped with `FACTORY_ISOLATED_DEADLINE_TEST=no`. The audit did not change worker execution or supervision behavior. |
| Repository references | The baseline covered 249 tracked paths. Compared current and baseline Markdown file targets and headings. No new unresolved relative links were found. Old source names survive only in historical references, installed compatibility records, or regression cases. |
| Operational installation | Verified Docker volume separation by read-only NAS inspection. Reviewed prior rollout and execution receipts. Fresh scheduled execution and active workflow readback for this audit revision remain pending owner review and import. |

| Artifact | SHA-256 |
|---|---|
| `factory/workflows/refine.json` | `ad9c0c9baac12a605bffc32ec8ae1c93a93dbc9fff89760dc159a6509168ebd2` |
| `factory/workflows/reserve.json` | `4d8cedb12768c001556ccd74ac795d93816ed16d4d6a462dc464681f7eb1d5c5` |
| `factory/workflows/collect.json` | `9f704b913ac75a93ef9e4ce014f56087e11c357d23c62158163030f1d849246f` |
| `factory/workflows/track.json` | `6f333dcc63086bb196c8e2f4e467dfe2485214b0da86be947d715a0b872de73b` |

The owner reviews these artifacts on the separate review branch, generates and verifies the
matching private operational package, and manually imports it into the existing workflows.
Read back the mapped and published revisions and record workflow identity, credentials/tables,
schedules, settings and the first scheduled outcomes. Review, import, activation and readback
for this audit revision are pending. No operational changes were made during this audit.


## Success criteria

| Criterion | Disposition |
|---|---|
| SC-001 · Inventory | All tracked areas have a disposition. Findings A01–A05 link to the documentation, compatibility, removal and validation records above. |
| SC-002 · Naming | Current entry points, supported tooling and generated workflow display names use role-based names. Retained stage terms describe assignment stages, dated evidence, historical fixtures, provenance formats, compatibility namespaces or old-path regression inputs. |
| SC-003 · Operator journeys | Walkthrough covered setup, approvals, mapping, review, recovery and upgrades. Relative link and heading comparison found no new unresolved targets. |
| SC-004 · Genuine runs | Public GitHub readback confirmed five exact issue/PR pairs and owner merges. The original evidence retains its interventions and provenance gaps. |
| SC-005 · Verification and adoption | Local mapping, generator, graph, runner and read-only native outcomes are recorded above. Owner review, matching manual import and operational readback remain pending. |

## Convergence follow-up verification

T020 verified the README → source/setup → operations journey against the maintained
refinement runtime, Refine/Track repository URLs and runner configuration example.
Current setup now lists the nine managed labels and requires alignment of repository,
numeric owner identity and runner destination. This was a local source walkthrough;
fresh operational configuration confirmation remains an owner action.

T021 preserved the historical native receipt in the private archive path cited above.
Its bytes match the recorded SHA-256. The archive is ignored by Git and separate from
the validation command's output directory. Local-only validation also overwrites that
output directory's receipt, so preserve cited receipts before subsequent runs.
