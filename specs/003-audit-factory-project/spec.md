# Feature Specification: Factory Project Audit

**Feature Branch**: `main` (current branch at specification time)
**Created**: 2026-11-29
**Status**: Draft

**Input**: Audit the project, correct outdated documentation, remove obsolete remnants of earlier iterations, and present the factory under one name.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Understand and operate the current factory (Priority: P1)

A reader can start at the project README and find an accurate description of how the factory works today. The project owner can follow the current setup, operation, review, and recovery instructions without needing to interpret superseded procedures.

**Why this priority**: Incorrect guidance can lead an operator to use an obsolete workflow or skip a required approval or recovery step.

**Independent Test**: Walk through the current documentation from the README and check the described task lifecycle and operational procedures against the maintained factory and confirmed deployment evidence.

**Acceptance Scenarios**

1. **Given** a new reader opens the README, **When** they follow the architecture and task lifecycle documentation, **Then** they can identify the current workflows, runner, and owner responsibilities.
2. **Given** an owner follows setup, testing, adoption, review, or recovery guidance, **When** they check its prerequisites, commands, paths, and expected outcomes, **Then** those details correspond to supported procedures and the governing approval rules.
3. **Given** an operational claim cannot be verified from available evidence, **When** the audit is reviewed, **Then** the claim is identified as unverified and the evidence needed to confirm it is recorded.

---

### User Story 2 - Recognize one factory across the project (Priority: P2)

A reader or operator encounters the Software Factory as a single project, with names that explain what its components do.

**Why this priority**: Stage labels in current entry points and component names make it unclear which factory a reader should use.

**Independent Test**: Inspect current documentation, workflow and service names, configuration examples, scripts, tests, and generated artifacts for legacy stage labels and follow references affected by any rename.

**Acceptance Scenarios**

1. **Given** an active project surface uses Basic A or Basic B as the factory name, **When** the cleanup is complete, **Then** it uses the Software Factory, the factory, or a name that describes the component's role.
2. **Given** an active identifier is referenced by deployment, integrations, or persisted state, **When** a rename is proposed, **Then** affected references and the transition steps are documented and the supported operation is verified with representative existing state.
3. **Given** an installed identifier must temporarily remain for compatibility, **When** the owner reviews the audit, **Then** the dependency, verification status, and conditions for retiring the identifier are recorded.
4. **Given** the operational mapper writes to a `basic-b` subfolder and isolated fixture preparation writes to `basic-b-test`, **When** mapped copies are generated and verified, **Then** both targets use paths without stage branding, remain separate, and agree with the mapping, validation, and owner import instructions. Existing generated copies have documented transition or cleanup guidance.

---

### User Story 3 - Retire obsolete material while keeping evidence traceable (Priority: P3)

A maintainer can tell which files and procedures are supported today and can still verify prior decisions, test outcomes, and real task runs.

**Why this priority**: Superseded assets can be mistaken for supported entry points, while deleting records can break the project's evaluation and traceability.

**Independent Test**: Review the audit inventory, follow links to retained records, and check that removed assets have no supported references or dependencies.

**Acceptance Scenarios**

1. **Given** an artifact has been superseded, **When** the audit establishes that no supported dependency or evidence requires it, **Then** it is removed and its references are corrected.
2. **Given** an earlier iteration's artifact is needed for evidence, governance, or assignment traceability, **When** a reader opens it from the project, **Then** its purpose and applicability are clear and its original claims and evidence remain verifiable.

### Edge Cases

- An older fixture still exercises a behavior the factory supports. Its coverage determines whether it remains in current verification.
- The tracked definition and the deployed instance disagree. The audit identifies the source and status of each claim and records any owner action needed for adoption.
- A legacy term occurs in an assignment requirement, historical title, issue reference, or revision-specific output. Retain the wording needed to verify the source and make its context clear.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001** — The audit MUST inventory all tracked project areas, including documentation, specifications, governance, evidence, diagrams, templates, source, workflows, generated artifacts, deployment configuration, tests, and product-facing references. Record a disposition and supporting basis for each finding.
- **FR-002** — Current documentation MUST describe the supported factory and distinguish versioned defaults, confirmed deployment facts, and pending verification. Check setup, lifecycle, permissions, testing, review, adoption, and recovery guidance against its authoritative sources.
- **FR-003** — Active project surfaces MUST use a single factory identity and role-based component names. Review titles, filenames, paths, identifiers, examples, displayed names, and generated artifacts for legacy stage branding.
- **FR-004** — Naming changes MUST keep related references and generated artifacts consistent. Where an existing installation or integration depends on a renamed identifier, document and verify the transition with representative existing configuration and history, or record the identifier as a compatibility exception with a retirement condition.
- **FR-005** — Obsolete assets MUST be removed once supported dependencies and evidence needs have been checked. Retained legacy material MUST have a documented purpose and clear historical, governance, or compatibility context.
- **FR-006** — Preserve completed task records, revision and environment provenance, and issue and pull request links for genuine runs. Maintain access to retained records when a path changes.
- **FR-007** — The audit MUST preserve supported behavior, existing records, and approval, review, permissions, and recovery controls. Apply the constitution's review and adoption gates to changes that affect operational workflows or governing policy.
- **FR-008** — The audit record MUST report each finding's resolution, the checks performed and their outcomes, and pending validation or owner actions. The audit MUST verify maintained entry points and affected references, including generated artifacts and supported operational journeys.

### Key Entities

- **Audit finding** — The affected artifact or claim, the evidence used to evaluate it, its resolution, and verification status.
- **Compatibility exception** — A legacy name or artifact with an identified dependency and a documented condition for retirement.
- **Historical record** — Prior evidence or decision material tied to the stage, revision, or environment it describes.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** — Every tracked project area has a recorded audit disposition, and every finding has a verified resolution or a documented dependency or pending action.
- **SC-002** — Zero unexplained Basic A or Basic B references remain on active project surfaces. Every retained occurrence has a documented historical, governance, assignment, or compatibility purpose.
- **SC-003** — All maintained setup, operation, review, and recovery entry points lead to correct guidance. Zero broken project-relative references result from the cleanup.
- **SC-004** — The owner can trace at least five genuine task runs to their original issues and pull requests, with the recorded outcomes and interventions intact.
- **SC-005** — Each affected supported operational journey has a recorded verification outcome. Any outstanding operational confirmation or owner action is visible in the audit record.

## Assumptions

- The tracked repository defines the audit scope. Check operational claims against available readbacks or deployment evidence, and record any gaps where access or evidence is unavailable.
- “Software Factory” is the project name and “the factory” is its ordinary short form. Stage terms required by the assignment, governance, or historical evidence retain their original meaning.
- The audit covers cleanup and documentation accuracy. Feature expansion and changes to governing policy require their own review.
