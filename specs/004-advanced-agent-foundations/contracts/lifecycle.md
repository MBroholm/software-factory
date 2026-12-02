# Contract: Fresh Compose lifecycle, persistence and recovery

## Deployment identity and resources

Advanced deployment uses `factory/compose.yaml` plus `factory/compose.advanced.yaml` on the reviewed dedicated rootless Docker context. Isolated validation adds `factory/compose.advanced-test.yaml` and an explicit isolated project name. Never point isolated overrides at operational volumes, repository, control table, saved credentials or runner ledger.

Provision a fresh explicitly named n8n volume and new private runner/executor storage. The retired server and discarded backup are not inputs. Preserve new storage identities across restarts; ordinary shutdown never deletes volumes or encryption configuration.

| Service | Persistent state and authority | Network |
|---|---|---|
| n8n | Fresh persistent n8n data, Gemini credential and scoped runner bearer; no GitHub token after cutover | Private control plus existing approved refinement egress; editor loopback only |
| runner | Private SQLite/repositories/candidates/verification/bundles; read-only policies and separate GitHub secrets | Control, executor-control and trusted GitHub egress; no public published API |
| executor | Private job registry and bounded task volume root; dedicated rootless Engine Unix socket | Executor-control only; no GitHub secrets |
| model-gateway | Read-only approved upstream policy and model authentication; minimal job capability registry | Trusted model egress and executor-attached per-job internal networks; no control-plane membership |
| agent/verifier jobs | Only per-job export/scratch/output | Agent model-only; verifier none |

Set fixed project/deployment labels and explicit approved image digests. The executor must never consume arbitrary repository Dockerfiles at runtime. CI/trusted preparation builds reviewed images; registry/network fetching occurs before acceptance with owner-reviewed configuration. Persistent directories use restrictive ownership/modes; Compose file-backed secrets must pass actual mode/ownership checks, not rely on assumed remapping.

## Readiness and admission

Startup orders executor/gateway before runner, runner before n8n using health dependencies. Avoid a circular health dependency: executor/gateway process readiness is distinct from runner admission readiness. Runner starts recovery reads while paused/held and reports admission false until reconciliation and boundary probes succeed.

Preflight checks daemon/context/deployment identity, rootless/cgroup delegation, policy/image hashes, quota enforcement, private paths/secrets, Git target/owner, gateway transport, namespace filtering, ledger schema/lock, exclusive current deployment ownership, and exact supported workflow protocol. It never starts ordinary tasks. The owner verifies the Flagged label plus existing state labels before activation.

Compose startup does not import/publish workflow JSON, grant Approved, migrate operational credentials, or resume an owner-paused ledger. n8n schedules remain the owner's adopted saved state; paused runner admission and unchanged-source validation must safely reject them before cutover gates pass.

## Commands to implement

Use existing `python -m factory_runner` CLI with private absolute `--config` inside the runner container. Retain `preflight`, `pause`, `drain`, `inspect`, `resume` and effect reconciliation for retained state. Factory backup/restore and automatic database snapshots are removed. Retired host import/export and old-worktree conversion are unsupported.

- `pause`: durable admission stop; leaves active work owned.
- While paused, the broker may only finalize `Your QA` to `Done` for an independently verified merged PR belonging to a released advanced attempt. Require the current owner-accepted deployment/package, exclusive valid ownership, an empty unheld slot and reconciled broker effects. Recheck source, exact head, merge and durable verification on each label write. This exception cannot refine, approve, launch or publish work and does not reset workflow guards.
- `drain`: bounded reconciliation/inspection, not proof all work has stopped. Command outcome explicitly lists live/unknown jobs/effects.
- `inspect`: slot, protocol/schema/deployment identity, phase, execution identities, verification and effect status; no secrets.
- `resume`: explicit owner action, denied until live/unknown ownership, effects, schema and readiness gates are resolved.

## Shutdown

Ordinary `docker compose ... down` must trigger n8n stop, then runner pause and bounded cancellation/reconciliation, then executor stop/reap of dynamically registered jobs, then gateway removal. Configure dependency order and sufficient `stop_grace_period` for each bounded handler. Executor must not depend on runner acknowledgement to terminate jobs. Retain durable control state before exit. Jobs are not ordinary Compose services; test their cleanup explicitly.

Expected controlled stop target: each job receives at most five seconds graceful termination followed by forced namespace teardown and inspection within ten seconds; give executor 20 seconds of Compose stop grace to persist receipts. Runner stop handler pauses immediately and has at most 15 seconds to persist ownership/cancellation; unresolved effects remain unknown. A host/daemon crash may bypass handlers: supervisors still impose the original runtime bound, and startup reconciliation holds ambiguous work.

Do not auto-remove job containers before terminal receipts are persisted. Never use `down -v`, volume prune, stale ledger restore, or automatic guard reset as ordinary shutdown/recovery. If plain down times out or cannot inspect jobs, report uncertain shutdown and leave next startup paused. No new task may start merely because Compose shows no running service.

## Fresh deployment and recovery acceptance

1. Record the reviewed source/image/policy/workflow package and provision separate private isolated storage and scoped credentials.
2. Start the fresh Compose project paused. Verify rootless context, UID/GID, labels, secrets, ownership and recovery availability before deliberate resume.
3. Run designated execution and interruption cases. Ordinary down must stop dynamic jobs and retain all history; restart must not duplicate jobs or publications.
4. Exercise stop/restart with retained current/completed task history. Reject mismatched deployment/schema, incomplete publication, duplicate ownership and rewound history. Keep uncertain state paused for reconciliation.
5. Verify the fresh n8n volume and encryption configuration persist across restart. Old-server volume transfer and synthetic old credential migration are not required acceptance cases.
6. Owner reviews the coherent package, manually imports matching inactive operational workflows, verifies scoped credentials/mappings, and deliberately resumes/activates it. Preserve review/merge authority and never create initial approval.

Archived legacy migration results are historical evidence, not prerequisites or claims of fresh-deployment acceptance. Changes to lifecycle/recovery code invalidate affected package evidence; rerun the relevant current checks rather than retired migration suites.
