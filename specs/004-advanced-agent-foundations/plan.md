# Implementation Plan: Advanced Agent Foundations

**Planning checkout**: `main` | **Feature identifier**: `004-advanced-agent-foundations` | **Date**: 2026-11-29 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `specs/004-advanced-agent-foundations/spec.md`

## Summary

Establish both advanced foundations: independently verify each completed candidate and run coding and tests inside bounded containers. Containerize the trusted runner and manage the factory through Docker Compose. Preserve the existing single-slot approval/effect ledger and n8n state machine; introduce a restricted executor, model-only gateway, runner-owned verification records, and a GitHub-operation broker so only the runner holds GitHub tokens. Start with fresh private Compose state; preserve history created by this deployment.

This command produces design artifacts only. No implementation, service installation, credential change, workflow import, activation, or merge is performed.

## Technical Context

**Language/Version**: Python 3.12+ for runner, executor, supervisor and model gateway; existing CommonJS workflow generators/tests on Node.js 24 LTS. Pin exact tested runtime and Codex CLI versions and base-image digests during image implementation, without silently upgrading the existing runner lock.

**Primary Dependencies**: Existing FastAPI, Uvicorn, jsonschema and locked Python build dependencies; Git CLI; Docker Engine/Compose v2; Linux cgroup v2 with rootless resource delegation; pinned Codex CLI. Use Docker Engine's HTTP API over its Unix socket from the trusted executor, keeping Engine transport behind one adapter. Do not add systemd or a nested privileged daemon inside containers.

**Storage**: Existing SQLite attempt/effect ledger with explicit transactional schema versioning; runner-private repositories, immutable candidate/verification artifacts, policies and bundles; executor-private job registrations; existing n8n data and encryption key retained. Task execution volumes contain exported task files without runner `.git` metadata, secrets or ledger.

**Testing**: Python unit/contract tests with fake GitHub/Engine/model transports; current generator and workflow VM suites; new advanced CLI fixtures; designated isolated Linux Docker integration tests exercising real namespace/firewall/descendant/deadline behavior; current-format recovery checks; one genuine advanced approved task after owner adoption. Fake checks do not satisfy isolation or real-run gates.

**Target Platform**: Dedicated Linux host/account with a rootless Docker Engine and verified cgroup v2 delegation. The retired Ubuntu deployment has no migration input and is not a runtime prerequisite. The ordinary host Docker daemon remains infrastructure; all application services are Compose-managed.

**Project Type**: Private orchestration/API and supervised worker services with versioned workflow exports and owner CLI/runbooks.

**Performance Goals**: Preserve quick asynchronous task acceptance and one task at a time. A claimed attempt has a total 1,800-second upper bound including preparation, agent execution, verification, push and cleanup: stop useful execution by 1,790 seconds and reserve at most 10 seconds for kill/reap. Each stage has an owner policy cap and uses only the remaining attempt budget; a continuation or retry is a separately approved/authorized attempt, never a deadline extension to the same execution. Long Docker/model calls must not block cancellation/recovery reads; use bounded calls and asynchronous dispatch.

**Constraints**: No new automatic approval, merge, operational import, provider/billing fallback, general agent internet, agent Docker authority, or untrusted tests in the credentialed runner. Missing isolation, policy, source identity or stopped proof fails closed. Executor daemon access is trusted control-plane authority and must be documented; rootless is defense in depth, not a substitute for syscall and network controls.

**Scale/Scope**: One allowlisted repository/owner and one slot, four n8n workflows, one approved model configuration, bounded agent and verification jobs per attempt. Both P1 foundations plus P2 container lifecycle are required before advanced operational acceptance. Optional advanced extensions remain outside scope.

## Constitution Check

*Pre-research gate evaluated against Constitution v2.0.0; post-design reassessment below.*

| Gate | Design and evidence required | Result |
|---|---|---|
| I · Approval, review and adoption | Preserve initial explicit owner approval and unchanged-scope answer lineage. New scope needs renewed approval. Issue-specific branch and linked PR; owner alone merges. Version workflow JSON and require owner manual matching-revision import. Compose startup must not import or activate changed workflows. | PASS by design; adoption remains an owner gate |
| II · Specifications and traceability | Retain task template, issue decisions, product boundary, historical markers and linked outcomes. Add verification/source identity without rewriting earlier records. | PASS |
| III · Stage and both foundations | Manual validation and three automated genuine runs are linked in `evidence/index.md` and `evidence/basic-b-real-run.md`. Independent tests, Stuck failures, Flagged warnings and agent isolation are required together. Runner-only token custody is implemented through broker mediation. | PASS |
| IV · Least privilege and public evidence | Runner alone holds separate scoped GitHub credentials. Executor alone receives rootless daemon socket; no repository code runs in either. Gateway alone receives coding-model authentication; n8n retains its separate refinement credential. Document new trust boundaries, redact public receipts, retain private diagnostics. | PASS, with owner review of changed permission custody |
| V · Evidence | Record exact image/policy/source identity, real test counts/outcomes, failures/retries and pending criteria. Preserve existing five-run evidence and add one genuine advanced run after adoption. Never treat fake/native fixtures as genuine work. | PASS |
| Testing boundary | Integration work uses separately verified isolated Docker/n8n resources, test repository and scoped credentials. Operational n8n is read-only until owner manual adoption. Unknown resource identity stops tests. | PASS |
| Fresh deployment/review | Use the feature review branch. Provision fresh private state, verify current ownership and persistence, and require owner review/manual adoption of the coherent package. Historical evidence is archived; no retired deployment migration or rollback is required. | PASS |

No constitution amendment or exception is required. Post-design: the contracts retain these gates, including sole runner credential custody, independently bounded untrusted execution and explicit pending owner adoption. All design gates pass; execution gates remain to be demonstrated.

## Project Structure

### Documentation (this feature)

```text
specs/004-advanced-agent-foundations/
├── spec.md
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── checklists/requirements.md
└── contracts/
    ├── verification.md
    ├── execution.md
    ├── orchestration.md
    └── lifecycle.md
```

`tasks.md` is generated later by `$speckit-tasks`.

### Source Code (repository root)

```text
factory/
├── compose.yaml                        # Preserve existing storage defaults
├── compose.advanced.yaml               # New advanced services and private networks
├── compose.advanced-test.yaml           # Explicit isolated resources, no ordinary tasks
├── config/advanced.env.example         # Nonsecret placeholders, explicit target
├── config/verification-policy.example.json
├── containers/
│   ├── runner.Dockerfile
│   ├── executor.Dockerfile
│   ├── agent.Dockerfile
│   ├── verifier.Dockerfile
│   ├── gateway.Dockerfile
│   └── supervisor.py                   # Trusted PID 1, child UID, deadline/filter setup
├── runner/factory_runner/
│   ├── worker.py, git.py, codex.py      # Safe exports/imports, candidate, model config
│   ├── services.py, reconciler.py      # Tagged adapter; Docker identity/stopped proof
│   ├── ledger.py, contracts.py         # Versioned schema, execution/verification receipts
│   ├── config.py, __main__.py          # Container preflight and lifecycle CLI
│   ├── verification.py                # New protected policy and evidence service
│   ├── executor_client.py              # New bounded transport; no Docker socket
│   ├── github_broker.py                # New allowlisted orchestrator operations
│   └── recovery.py, results.py         # Migration, redacted runner checks
├── executor/                           # Trusted job registry, Engine adapter and API
├── gateway/                            # Fixed upstream model transport only
├── scripts/                            # Refine/Reserve/Collect/Track generators and runtime
├── tests/advanced/                     # Verification, broker, isolation/lifecycle fixtures
└── runner/tests/                       # Python contract/unit/current-recovery regressions

docs/{architecture,operations,permissions,review,workflow-mapping}.md
factory/{README.md,runner/README.md,tests/test-preparation.md}
evidence/advanced-foundations.md         # Actual checked revision/environment and owner gates
```

**Structure Decision**: Extend the maintained factory in place. Keep historical fixtures as archives and inexpensive regression coverage; add no new legacy adapters or conversion paths. New Docker jobs and advanced result contracts are separate versions; current workflows are rebuilt from generator sources with updated notes. No optional extension services are added.

## Architecture and trust boundaries

```mermaid
flowchart LR
    N[n8n orchestration] -->|scoped bearer; typed operations| R[Trusted runner: GitHub tokens and ledger]
    R -->|Git transport and allowed API effects| GH[GitHub]
    R -->|fixed execution requests| E[Trusted executor: daemon socket]
    E --> A[Agent container: task files only]
    E --> T[Test container: immutable candidate copy]
    A -->|only permitted model port| G[Model gateway: provider authentication]
    G --> M[Approved model service]
    T --- O[No external network]
```

- n8n retains policy/state-machine decisions and Gemini refinement; GitHub calls become typed runner requests. Gemini refinement credentials are not GitHub tokens and stay in the existing n8n role. The model gateway handles coding-model authentication only.
- Runner and executor exchange task/candidate files through authenticated, bounded artifact bundles with atomic acceptance, immutable manifests and stopped-only output snapshots; no shared writable runner repository is required. Runner never executes candidate scripts, Git hooks, credential helpers supplied by the task, or discovery commands on the trusted side. Its Git configuration and repository metadata are private and controlled. Imports accept bounded regular files and safe in-tree symlinks only; submodules and special files require an explicit owner-supported policy, otherwise fail closed.
- Agent jobs mount only a task export, fresh task config, output volume and scratch. No `.git` directory pointing into runner state, host home, auth store, secrets, or socket is shared. Question continuations re-export attributable retained partial files.
- Verification gets a separate copy of the committed candidate, a read-only policy harness and no model/network credentials. Offline loopback fixtures may run within its own namespace. Trusted result adapters execute outside the untrusted process context and require passed counts meeting protected policy minimums, zero failures/errors and only explicitly permitted stable skip IDs; arbitrary stdout cannot be the sole source of the pass decision.
- Executor chooses image digests, mounts and network membership from reviewed policy. It installs namespace firewall policy before repository code starts. Read-only root filesystems, unprivileged payload UID, no-new-privileges, default seccomp plus reviewed tightening, dropped payload capabilities, PID/memory/CPU/disk/output limits and no published job ports are mandatory.
- Model gateway accepts only the configured protocol routes/model and blocks URL overrides, redirects, CONNECT and extra tools. Executor registers hashed, expiring job capabilities through a dedicated private registry volume read-only to the gateway, without exposing a gateway administration route on agent networks. Model/account compatibility is proven with the pinned CLI before acceptance; failure blocks adoption instead of switching provider or billing.

## Implementation sequence

1. Establish characterization fixtures for existing approval, effects, question/retry, cancellation and historical association behavior. Add versioned schema and protected policy loading; derive a baseline test-path inventory without running task code.
2. Build safe task transfer and immutable candidate creation. Implement verifier and runner-owned records with fake executor tests first; all failed/missing/no-test cases become Stuck. Add exact-source publication gate and Flagged effect/warning handling.
3. Implement executor, trusted supervisor, gateway and image builds. Replace advanced systemd dispatch/preflight with Docker identities with normal supervisor proof or independently verified executor recovery proof for abnormal termination; abnormal proof permits failure/cancellation recovery only. Do not admit retired execution formats into the fresh advanced deployment. Demonstrate real isolation, deadlines and descendant cleanup before enabling advanced task acceptance.
4. Introduce runner GitHub broker and rebuild all four workflows with strict advanced contracts. Preserve historical v1/v2 marker validation; new advanced results require v3 metadata and passing verification. Extend both offline mapping targets and generated consistency checks for broker/model/internal runner references.
5. Package Compose overlay, readiness and safe shutdown, private state layout, pause/drain/inspect/resume CLI. Verify fresh n8n storage, exclusive deployment ownership, current-state persistence and refusal of rewound retained state. No old deployment, stopped-volume transfer or legacy rollback is required.
6. Execute isolated acceptance matrix and document tested source/images/policy/environment and actual failures. Prepare review bundle and owner adoption instructions. Only after reviewed import/provisioning/cutover, run one genuine approved task and record PR/review outcome.

## Requirement coverage and validation gates

| Requirements | Planned evidence |
|---|---|
| FR-001, FR-015 | Existing real-run provenance, approval/continuation/retry and manual adoption regressions; no optional extension path |
| FR-002–FR-006 | Controlled candidate fixtures: change/no-change, required suites, missing tools/no tests, test edits/deletion/rename, `.github/`, source mutation and exact-SHA publication |
| FR-007–FR-011 | Real positive model interaction plus forbidden network/file/privilege probes; malicious test scripts, prepared dependencies, supervisor kill/OOM and descendants |
| FR-012–FR-014 | Compose startup/readiness/down, API/executor/daemon crashes, retained records, exclusive lock, ordinary persistent history and stale-history refusal |
| FR-016, SC-001–SC-007 | `evidence/advanced-foundations.md` with matrix outcomes, fingerprints, pending owner gates and one genuine post-adoption run |

No production changes are authorized by planning. Stop at Phase 1 design; next generate dependency-ordered implementation tasks.
