# Implementation Plan: Factory Project Audit

**Planning checkout** | `main`
**Feature identifier** | `003-audit-factory-project`
**Date** | 2026-11-29
**Input** | [Feature specification](spec.md)

## Summary

Inventory the repository, reconcile current guidance with the maintained factory and available deployment evidence, remove superseded material, and normalize active names. Change the operational mapper and isolated fixture mapper outputs to `factory/local/mapped/<target>/`, with separate test and operational directories. Record verified changes, retained references, and any pending operational confirmation in `evidence/project-audit.md`.

## Technical Context

- **Languages and artifacts** — Markdown, SVG, JSON workflow exports, Node.js CommonJS tooling, Python runner, and shell and systemd deployment instructions on Linux.
- **Dependencies and storage** — Existing n8n workflows, GitHub issue and pull request records, private runner and its attempt history, environment-specific mapping files and generated local copies.
- **Testing** — Local mapper and generator checks, affected workflow and runner regressions, reference and naming scans, and an owner walkthrough. Use isolated workflow execution only where affected behavior requires it.
- **Constraints** — Preserve task behavior, workflow identifiers where required for continuity, recorded evidence, existing installation state, and permission boundaries. Keep machine-local values and generated mapped copies private.
- **Scope and performance** — All tracked project areas and references to ignored mapper output directories. Preserve existing performance and task concurrency behavior.

## Constitution Check

| Gate | Design and acceptance check |
|---|---|
| Applicable stage | Maintenance of the automated factory. Earlier manual-stage validation remains traceable through [manual-build evidence](../../evidence/manual-build-validation.md) and the [evidence index](../../evidence/index.md). |
| Owner approval and review | Preserve initial approval, same-scope continuation, renewed approval on scope expansion, issue linkage, and owner merge authority. Implement on a separate review branch, with an issue-specific branch and linked PR when the work is executed through the factory. |
| Isolated testing | Run local fixtures first. If native workflow execution is needed, use the designated isolated `factory-guard-test` instance only after verifying separate storage, control tables, destinations, and scoped test credentials. Use synthetic or designated test issues and repositories. Record inaccessible checks as pending. |
| Operational adoption | The owner reviews versioned JSON and manually imports the matching revision where workflow artifacts change. Track reviewed fingerprints and import/readback status. Mapper generation and verification are local operations. |
| Least privilege and traceability | Review identifier changes for impact on credentials, records, recovery, and integrations. Retain historical outcomes and evidence for at least five genuine runs. Keep failed and unrun checks visible in the audit and review. |

The gates apply before research and after design. The proposed contract changes a local output path and keeps separate targets, scoped mappings, and manual adoption. No constitution exception is required.

## Project Structure

```text
README.md                       # Current project entry point
docs/                           # Architecture, operation, review, and mapping guidance
evidence/                       # Historical records and proposed project-audit.md
factory/
├── config/                     # Environment examples
├── scripts/                    # Mapper and workflow generators
├── workflows/                  # Versioned workflow exports
├── runner/                     # Runner source, tests, and service definitions
└── tests/                      # Maintained fixtures and checks
product/                        # Product-facing references
specs/003-audit-factory-project/
├── spec.md
├── plan.md
├── research.md
├── data-model.md
├── contracts/workflow-mapping.md
└── quickstart.md
```

Review the remaining tracked areas, including governance, project brief, prior specifications, and agent instructions, in the same inventory. Retain the existing repository layout except where a rename or removal is justified.

## Implementation Sequence

1. Capture the baseline revision and inventory tracked paths, visible terms, generated sources, operational references, and evidence links. Trace each candidate removal or rename to its callers, artifacts, and deployment dependencies.
2. Reconcile current README, diagrams, and runbooks with source, governing policy, and recorded deployment facts. Mark earlier guidance where retained for context and surface gaps in current deployment verification.
3. Change both mapper entry points, fixtures, and documented import paths together. Replace the isolated fixture mode flag with `--isolated` and update supported callers. Inventory other active stage-branded names and update dependent references and generator sources before regenerating affected exports. For installed identifiers, verify a transition with representative state or record the dependency and retirement condition.
4. Retire confirmed obsolete assets, preserving useful tests and evidence provenance. Run the [validation guide](quickstart.md), record results and owner actions, and prepare reviewed artifacts for manual adoption where applicable.
