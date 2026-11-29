# Contract: Compose lifecycle, persistence and migration

## Deployment identity and resources

Advanced deployment uses `factory/compose.yaml` plus `factory/compose.advanced.yaml` on the reviewed dedicated rootless Docker context. Isolated validation adds `factory/compose.advanced-test.yaml` and an explicit isolated project name. Never point isolated overrides at operational volumes, repository, control table, saved credentials or runner ledger.

Preserve the existing base Compose project/storage identity until verified migration deliberately changes it. The overlay must explicitly reuse the intended n8n volume, not rely on an accidental project prefix. Moving between Docker daemons requires stopped backup/restore and UID/GID verification; identical volume names on different daemons do not imply identical data.

| Service | Persistent state and authority | Network |
|---|---|---|
| n8n | Existing encrypted n8n data, Gemini credential and scoped runner bearer; no GitHub token after cutover | Private control plus existing approved refinement egress; editor loopback only |
| runner | Private SQLite/repositories/candidates/verification/bundles; read-only policies and separate GitHub secrets | Control, executor-control and trusted GitHub egress; no public published API |
| executor | Private job registry and bounded task volume root; dedicated rootless Engine Unix socket | Executor-control only; no GitHub secrets |
| model-gateway | Read-only approved upstream policy and model authentication; minimal job capability registry | Trusted model egress and executor-attached per-job internal networks; no control-plane membership |
| agent/verifier jobs | Only per-job export/scratch/output | Agent model-only; verifier none |

Set fixed project/deployment labels and explicit approved image digests. The executor must never consume arbitrary repository Dockerfiles at runtime. CI/trusted preparation builds reviewed images; registry/network fetching occurs before acceptance with owner-reviewed configuration. Persistent directories use restrictive ownership/modes; Compose file-backed secrets must pass actual mode/ownership checks, not rely on assumed remapping.

## Readiness and admission

Startup orders executor/gateway before runner, runner before n8n using health dependencies. Avoid a circular health dependency: executor/gateway process readiness is distinct from runner admission readiness. Runner starts recovery reads while paused/held and reports admission false until reconciliation and boundary probes succeed.

Preflight checks daemon/context/deployment identity, rootless/cgroup delegation, policy/image hashes, quota enforcement, private paths/secrets, Git target/owner, gateway transport, namespace filtering, ledger schema/lock, absence of old runner ownership, and exact supported workflow protocol. It never starts ordinary tasks. The owner verifies the Flagged label plus existing state labels before activation.

Compose startup does not import/publish workflow JSON, grant Approved, migrate operational credentials, or resume an owner-paused ledger. n8n schedules remain the owner's adopted saved state; paused runner admission and unchanged-source validation must safely reject them before cutover gates pass.

## Commands to implement

Use existing `python -m factory_runner` CLI with private absolute `--config` inside the runner container. Retain `preflight`, `pause`, `drain`, `inspect`, `resume`, `backup`, `restore` and effect reconciliation. Add explicit `migrate` and `export-legacy` owner commands; neither is accessible through the orchestrator API. They require paused/stopped state, bundle, path map and owner-record arguments. `export-legacy` must refuse incompatible advanced state; it is not a lossy conversion.

- `pause`: durable admission stop; leaves active work owned.
- `drain`: bounded reconciliation/inspection, not proof all work has stopped. Command outcome explicitly lists live/unknown jobs/effects.
- `inspect`: slot, protocol/schema/deployment identity, phase, execution identities, verification and effect status; no secrets.
- `backup`: coherent paused/stopped snapshot with file hashes, SQLite history and work/candidate/verification artifacts. Configuration/provider/GitHub secrets stay separately owner-managed.
- `restore/migrate`: refuse overwrite/forgotten history; validate full bundle and explicit path mapping, preserve original receipts, append migration receipt and leave paused.
- `resume`: explicit owner action, denied until live/unknown ownership, effects, schema and readiness gates are resolved.

## Shutdown

Ordinary `docker compose ... down` must trigger n8n stop, then runner pause and bounded cancellation/reconciliation, then executor stop/reap of dynamically registered jobs, then gateway removal. Configure dependency order and sufficient `stop_grace_period` for each bounded handler. Executor must not depend on runner acknowledgement to terminate jobs. Retain durable control state before exit. Jobs are not ordinary Compose services; test their cleanup explicitly.

Expected controlled stop target: each job receives at most five seconds graceful termination followed by forced namespace teardown and inspection within ten seconds; give executor 20 seconds of Compose stop grace to persist receipts. Runner stop handler pauses immediately and has at most 15 seconds to persist ownership/cancellation; unresolved effects remain unknown. A host/daemon crash may bypass handlers: supervisors still impose the original runtime bound, and startup reconciliation holds ambiguous work.

Do not auto-remove job containers before terminal receipts are persisted. Never use `down -v`, volume prune, stale ledger restore, or automatic guard reset as ordinary shutdown/recovery. If plain down times out or cannot inspect jobs, report uncertain shutdown and leave next startup paused. No new task may start merely because Compose shows no running service.

## Migration and rollback rehearsal

1. Record source revision, old units/account, configuration, ledger schema, volumes/encryption identity, active workflows/hashes, issue/PR/effect history and private ownership boundaries.
2. Owner pauses/drains all schedules and old runner, reconciles task/effect state, verifies every old worker stopped, then stops and disables the old API/attempt launch path. Keep old read-only bundles and reviewed images. An explicit deployment ownership record prevents resume while the old service can launch.
3. Take coherent stopped runner and n8n backups. Transfer copies into isolated advanced resources and verify hashes, encryption, UID/GID and path/worktree relocation receipts. Preserve old source records and retain their original environment identity.
4. Migrate SQLite transactionally into a new advanced store. Validate all tasks, authorizations, questions, attempts, effects and links, including historical failure/intervention records. No old live attempt is adopted as a new Docker job.
5. On isolated resources, demonstrate startup, genuine preflight boundaries, interruption/restart, broker effects, exact candidate verification and rollback. Negative cases include missing worker proof, differing hashes, altered paths, duplicated ownership and newer unknown schema.
6. For operational cutover, owner reviews all workflow/permission/image/policy artifacts, provisions scoped secrets in runner, manually imports the matching four inactive mapped workflows, verifies broker calls and absence of n8n GitHub tokens, and records readback before deliberate resume/activation.
7. Before any new advanced attempt, rollback may restore the untouched coherent legacy bundle after stopping the new deployment and proving no newer effects. After advanced activity, rollback requires a verified compatible export preserving all newer history and effects. If conversion is unsupported or effects are uncertain, remain paused for forward recovery; do not discard records to boot the old binary.

Acceptance must exercise rollback both before and after representative advanced history, including the expected safe refusal of an incompatible export. A fresh empty Compose installation is not proof of successful migration.
