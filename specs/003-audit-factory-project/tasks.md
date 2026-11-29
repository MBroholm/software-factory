---
description: "Implementation tasks for the Factory Project Audit"
---

# Tasks: Factory Project Audit

**Input** — [Specification](spec.md), [plan](plan.md), [research](research.md), [data model](data-model.md), [mapper contract](contracts/workflow-mapping.md), and [validation guide](quickstart.md).

**Format** — `[ID] [P?] [Story?] Description`. Tasks marked `[P]` can run in parallel after their listed prerequisites. Paths are relative to the repository root.

## Phase 1 — Setup

- [X] T001 Establish the separate review branch described in `specs/003-audit-factory-project/plan.md` and create `evidence/project-audit.md` with the baseline revision and planned validation environments. Use an issue-specific branch and linked PR if executed through the factory.

## Phase 2 — Foundation

- [X] T002 Build the tracked-area inventory and pre-change reference baseline in `evidence/project-audit.md`. Search names, contents, generated outputs, documentation links, and consumers of installed identifiers. Use `data-model.md` definitions `Project area.Tracked path or grouping`, `Project area.current or historical purpose`, `Project area.reviewed sources`, and `Project area.disposition`.
- [X] T003 Record candidate discrepancies, removals, and renames in `evidence/project-audit.md` using `data-model.md` definitions `Audit finding.Stable reference`, `Audit finding.affected paths or claims`, `Audit finding.supporting basis`, `Audit finding.disposition`, `Audit finding.verification outcome`, and `Audit finding.follow-up or owner action`. Associate each finding with its project area and identify the authoritative source for each operational claim.

## Phase 3 — User Story 1 · Understand and operate the current factory (P1)

**Goal** — A reader can follow accurate current guidance from the README.

**Independent test** — Walk from README through architecture, setup, task lifecycle, permissions, review, and recovery. Check commands and prerequisites against maintained sources and compare deployment claims with available evidence.

- [X] T004 [P] [US1] Rewrite the current entry point and architecture description in `README.md`, `docs/architecture.md`, and the current architecture diagram identified by T002. Show the supported workflows, runner, and owner responsibilities.
- [X] T005 [P] [US1] Reconcile the operator guides in `docs/operations.md`, `docs/daily-check.md`, `docs/review.md`, `docs/manual-coding.md`, `docs/permissions.md`, `factory/README.md`, and `factory/runner/README.md` with the current setup, approval, testing, review, adoption, and recovery behavior. Check any remaining current guides from T002. Use the existing mapper paths for this increment and update them in US2.
- [X] T006 [US1] Perform the README walkthrough in `specs/003-audit-factory-project/quickstart.md` and record discrepancies, checks, and pending deployment confirmation in `evidence/project-audit.md`. Use `data-model.md` definitions `Verification.Target or environment`, `Verification.checked revision`, `Verification.procedure`, `Verification.outcome`, and `Verification.evidence or reason the check remains pending`.

## Phase 4 — User Story 2 · Recognize one factory across the project (P2)

**Goal** — Stage-neutral names are consistent across maintained entry points, tooling, and generated artifacts.

**Independent test** — Generate and verify both mapped targets with synthetic inputs, check associated paths and references, and verify representative installed state for affected identifiers or review recorded exceptions.

- [X] T007 [P] [US2] Update `factory/scripts/map-workflows.cjs` to write and check `factory/local/mapped/operational/` for current workflows. Preserve destination validation, full and selected generation, inactive exports, permissions, and manifests per `specs/003-audit-factory-project/contracts/workflow-mapping.md`.
- [X] T008 [P] [US2] Update `factory/tests/prepare-test-artifacts.cjs` and `factory/tests/test-artifacts.cjs` to use `--isolated` and `factory/local/mapped/test/`. Preserve isolated destinations, mapping checks, inactive outputs, and offline evidence per `specs/003-audit-factory-project/contracts/workflow-mapping.md`.
- [X] T009 [US2] Update mapper callers and fixtures found by T002, including `factory/tests/check-workflow-mapping.cjs` and `factory/tests/check-basic-b-preparation.cjs` or their renamed successors. Update `docs/workflow-mapping.md`, `docs/operations.md`, `factory/README.md`, `factory/tests/test-preparation.md`, and both mapping examples under `factory/config/` with the correct commands, target paths, and guidance for superseded local copies.
- [X] T010 [US2] Normalize remaining active stage branding found by T002 across current docs, `factory/scripts/`, `factory/tests/`, `factory/config/`, `factory/runner/`, and `product/`. Update dependent references and applicable instructions in `factory/AGENTS.md` while preserving its governing requirements. Edit workflow generator sources and notes before regenerating affected files in `factory/workflows/`. Preserve behavior and continuity of existing workflow identities and issue or PR markers.
- [X] T011 [US2] Review installed dependencies starting with `factory/compose.yaml` and `factory/runner/systemd/`. Verify representative existing configuration, storage continuity, and rollback before an installed identifier changes. Document any retained identifier in `evidence/project-audit.md` using `data-model.md` definitions `Compatibility exception.Finding reference`, `Compatibility exception.retained identifier`, `Compatibility exception.dependent consumer or state`, `Compatibility exception.verification status`, and `Compatibility exception.measurable retirement condition`.
- [X] T012 [US2] Run mapper validation in `specs/003-audit-factory-project/quickstart.md` for both targets, wrong-target inputs, stale and old-only copies, and selected operational workflow output. Verify generated workflow consistency and compare affected behavior and active references. Record outcomes in `evidence/project-audit.md`.

## Phase 5 — User Story 3 · Retire obsolete material while keeping evidence traceable (P3)

**Goal** — Remove confirmed obsolete assets and keep retained historical records identifiable and verifiable.

**Independent test** — Trace each removal to its dependency check, then follow retained evidence to at least five genuine issue and PR pairs and compare recorded outcomes and interventions.

- [X] T013 [P] [US3] Review and contextualize retained records from `evidence/index.md`, `evidence/acceptance.md`, prior `specs/`, `project-brief.md`, and `.specify/memory/constitution.md`. Preserve completed statuses and original claims. Record retained evidence in `evidence/project-audit.md` using `data-model.md` definitions `Historical record.Retained path or link`, `Historical record.applicable stage`, `Historical record.recorded revision and environment`, `Historical record.linked issue and PR`, and `Historical record.provenance`.
- [X] T014 [US3] Remove assets identified in `evidence/project-audit.md` only after checking remaining consumers, evidence links, governance needs, and regression coverage. Update affected references, including any evidence index links. Coordinate shared paths with T009–T011 before removal.
- [X] T015 [US3] Verify no supported references depend on removed assets and trace at least five genuine runs from `evidence/index.md` and the linked evidence to their original issues and PRs. Record results and any provenance gaps in `evidence/project-audit.md`.

## Phase 6 — Cross-cutting validation

- [X] T016 Run the final reference, naming, and affected regression checks in `specs/003-audit-factory-project/quickstart.md`. Verify affected native workflow behavior only after checking designated test instance isolation, destinations, and credentials. Record verified, failed, and pending results in `evidence/project-audit.md`.
- [X] T017 Close the inventory in `evidence/project-audit.md` against SC-001–SC-005 in `specs/003-audit-factory-project/spec.md`. Prepare review evidence and workflow fingerprints where applicable. Record required owner review, manual import, and readback status, along with any check still pending.

## Dependencies and execution order

- T001 → T002 → T003. All stories start from this baseline.
- US1 goes first for the MVP. T004 and T005 can run in parallel. T006 follows both.
- In US2, T007 and T008 can run in parallel. T009 updates their consumers. Finish US1 edits to shared docs before editing the same paths in US2. T012 follows T009–T011.
- T013 can start once the baseline is ready. US3 removals can proceed when the affected dependency checks are complete. Coordinate edits with active naming and documentation work before touching shared files. T015 follows T013 and T014.
- T016 and T017 follow all story checkpoints, in that order.

## Parallel execution examples

- **US1** — Update the reader entry point and architecture (T004) while another developer checks and updates operator guidance (T005).
- **US2** — Update the operational mapper (T007) and isolated fixture preparer (T008) independently before integrating consumers.
- **US3** — While updating historical context (T013), independently check consumers for the removal candidates in T014. Apply removals and any shared index changes after agreeing on disposition.

## Implementation strategy

Deliver the current README and operating guidance first (US1 MVP). Then verify stage-neutral names and both mapper targets (US2), retire confirmed obsolete material and verify retained evidence (US3), and close the audit with the combined checks.

## Phase 7: Convergence

- [X] T018 CRITICAL: In `evidence/project-audit.md`, identify the exact tested source revision or reproducible source snapshot for mapper, workflow regression and runner results. Recover that identity from the original evidence where possible, or rerun affected checks from an identifiable revision and record the commands, environments, outcomes and any pending checks per Constitution V, FR-008, SC-005 and T016–T017 (contradicts)
- [X] T019 Mark `factory/tests/refinement-bridge.md` and `factory/tests/reservation-bridge.md` as historical at the top of each guide. Link each guide to its recorded source revision or evidence and to `factory/tests/test-preparation.md` for current preparation. Verify the retained commands are clearly scoped to their original revision and existing evidence links still resolve per FR-005, US3/AC2 and T013–T015 (partial)

## Phase 8: Convergence

- [X] T020 Document the repository and GitHub state-label prerequisites in the current setup section of `docs/operations.md`. Check the fixed workflow repository target, owner identity, runner allowlist, and exact managed label names against maintained sources. Verify the README-to-setup walkthrough and record its outcome in `evidence/project-audit.md` per FR-002, US1/AC2, SC-003, and T005-T006 (partial)
- [X] T021 Preserve the native validation receipt cited by `evidence/project-audit.md` in a private, ignored location outside the output overwritten by `factory/tests/run-runner-validation.cjs`. Verify the preserved copy against the existing recorded SHA-256 and update the audit reference and validation guidance so later runs preserve access to the original evidence per FR-006, FR-008, SC-005, and T016-T018 (partial)
