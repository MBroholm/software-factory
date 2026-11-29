# Data Model: Factory Project Audit

The audit record is maintained in Markdown alongside existing evidence.

| Entity | Fields and validation |
|---|---|
| Project area | Tracked path or grouping, current or historical purpose, reviewed sources, and disposition. Cover all tracked areas. |
| Audit finding | Stable reference, affected paths or claims, supporting basis, disposition, verification outcome, and follow-up or owner action when applicable. Every finding belongs to at least one area. |
| Compatibility exception | Finding reference, retained identifier, dependent consumer or state, verification status, and measurable retirement condition. |
| Historical record | Retained path or link, applicable stage, recorded revision and environment where available, linked issue and PR when applicable, and provenance. Preserve recorded outcomes and interventions. |
| Verification | Target or environment, checked revision, procedure, outcome, and evidence or reason the check remains pending. |

Findings move from identified to resolved, retained with rationale, or pending with a named action. A resolution requires verification. A later operational readback may close a pending action while preserving the earlier evidence. Mapped workflow files and manifests remain machine-local outputs governed by the [mapping contract](contracts/workflow-mapping.md).
