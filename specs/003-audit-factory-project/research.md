# Research: Factory Project Audit

## Current documentation and evidence

- **Decision** — Use maintained sources and the constitution for supported behavior, the project brief for assignment terminology, and revision-specific evidence for deployment claims. Use the README as the current entry point and the evidence index to find retained historical records.
- **Rationale** — The README still introduces the manual iteration. The repository also contains Collect and runner-backed workflows alongside valid manual-stage evidence. These artifacts answer different questions about current operation and project history.
- **Alternatives considered** — A global replacement would alter historical citations. A README-only correction would leave commands, diagrams, and operational examples inconsistent.

## Mapper output location

- **Decision** — Use `factory/local/mapped/operational/` for the operational mapper and `factory/local/mapped/test/` for isolated fixture preparation. Rename the fixture mode to `--isolated` and update path consumers, verification, and owner import instructions together.
- **Rationale** — The operational mapper rejects test configurations for the current runner-backed workflows. The separate fixture mapper writes to `factory/local/basic-b-test/` and enforces isolated destinations. Preserve both guards and correct the documentation that directs test users to the operational mapper. Existing copies can be regenerated and checked in the new location.
- **Alternatives considered** — Dual writes and automatic migration would create ambiguous import locations or modify machine-local files during generation. Keep historical paths as migration references.

## Installed names and generated artifacts

- **Decision** — Trace source names through generator outputs, environment inputs, service installation, persistent data, and consumers. Rename active identifiers when affected references and representative existing state can be verified. Record justified compatibility exceptions.
- **Rationale** — A display name, a mapped path, a saved workflow ID, and a service/data identifier have different dependencies. Changing a generator requires checking the resulting committed export. The Compose project name can determine the existing n8n data volume and network names. Treat it as a compatibility dependency until representative storage continuity and rollback are verified. Existing workflow IDs and recorded issue or PR markers also require continuity.
- **Alternatives considered** — Blanket renaming risks disrupting imports or existing records. Keeping every internal legacy name would leave maintained entry points inconsistent.

## Validation approach

- **Decision** — Use tracked-file inventory, targeted source and reference searches, local fixtures, generator checks, affected regressions, and evidence walkthroughs. Use isolated native checks for affected runtime behavior where needed and record any unavailable readback.
- **Rationale** — Existing checks cover mapper output and workflow generation. Targeted validation preserves prior evidence and makes pending owner review or operational adoption visible.
- **Alternatives considered** — Replaying all historical runs adds little for path and prose changes. Operational workflow execution is governed by the owner's adoption process.
