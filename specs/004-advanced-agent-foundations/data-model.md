# Data Model: Advanced Agent Foundations

Extend the existing SQLite model transactionally; do not rewrite historical payloads, result bodies or receipts. Canonical JSON and SHA-256 continue to identify immutable objects. Unknown fields/versions fail closed on admission, while supported historical versions remain readable.

## Verification policy

- `version`, `policy_id`, `policy_sha256`, `repository`, `target_kind`, reviewed revision.
- Qualifying path globs, baseline existing-test path globs, excluded generated/runtime paths.
- Ordered required suites: stable suite ID, executable/argument vector, relative working directory, approved verifier image digest, count/report adapter, positive `minimum_tests`, `allowed_skipped_tests` (stable test identifiers, empty by default), stage timeout, bounded environment and offline prerequisites.
- CPU, memory, PIDs, scratch/output quotas and overall stage ceiling; all validated positive and no larger than deployment ceilings.
- Model/agent image references are separate execution policy fields, not task-selectable arguments.

Loaded from a private owner-reviewed read-only configuration outside candidate files. Resolve repository-relative paths with no traversal. No shell command strings, arbitrary URLs, credential expansion, or executable policy hooks. Every supported target has at least one required positive-count suite. Policies for documentation-only tasks still require an actual change and a meaningful owner-selected validation suite; tests are not waived by the agent.

`Verification policy.Ordered required suites.minimum_tests` is the minimum number of passed tests per suite. It does not count discovery, failures, errors or skips. `allowed_skipped_tests` is a duplicate-free list of stable test IDs explicitly approved in the protected policy; no wildcard or agent override is accepted. Unknown/unstable skip IDs make the report incomplete. A suite with enough passing tests and only approved skips may pass; every unapproved skip fails.

## Change baseline and candidate

- Attempt UUID, repository, issue, branch, approved base SHA, predecessor and imported partial-work fingerprint.
- Baseline test inventory: path, file mode, content hash. Derived from trusted Git objects using configured test globs.
- Candidate commit SHA and Git tree ID; canonical SHA-256 manifest of path, mode, content/link target, including qualifying changed paths.
- Changed existing-test paths and `.github/` paths; include old and new paths for renames, deletion and file-type changes. No dependence on rename similarity alone: deletion of a baseline test is independently flagged.
- Import receipt links source task-volume identity, stopped agent job, validated path manifest and candidate. `.git` entries, escaping links, hardlink escapes and device/FIFO/socket entries are rejected.

The runner creates the candidate without running hooks, external diff/textconv/filter helpers or repository-supplied configuration. Candidate export is a safe regular-file snapshot, with explicitly validated safe symlinks. Candidate files never share writable storage with the runner's repository metadata. Continuations keep the approved base and original baseline, so accumulated edits remain detectable.

## Verification record

- Immutable `verification_id`, attempt UUID, candidate SHA/tree/content manifest, policy hash, verifier image digest, target/environment identity.
- Ordered suite receipts: argv, cwd, start/end, exit status/signal, timeout, adapter, discovered/executed/passed/failed/skipped counts, errored count, skipped test IDs, output hash and bounded private log reference.
- Source manifests before/after tests, all execution job IDs, stopped proof, verdict and failure reason.
- `verdict`: `pending`, `running`, `passed`, `failed`, `incomplete`, `cancelled`; once terminal, append a new record rather than overwrite evidence.
- Public summary contains allowlisted commands/counts/outcomes/revision/environment, no secrets or unrestricted raw logs. Agent-reported checks stay a separate field.

Pass requires qualifying diff, successful command completion for every required suite, passed count meeting that suite's minimum_tests, zero failed/errored tests, only policy-approved skipped test IDs, no source mutation, and normal stopped proof for all jobs. Counts are nonnegative integers over unique stable test IDs: executed = passed + failed + errored; discovered = executed + skipped; skipped test IDs must exactly account for the skipped count. Missing/inconsistent counts or identities, zero passed/all-skipped tests, missing report, discovery-only execution, output truncation hiding required evidence, unknown exit state, and time exhaustion are not pass. Tests are still task code: runner execution does not prove test quality or defeat a deliberately weakened test; Flagged and owner review address that limitation.

## Execution registration and stopped proof

- Deployment UUID, daemon identity, daemon boot/session generation, attempt UUID, stage (`agent`/`verification`), job UUID and immutable Engine container ID.
- Image digest, policy hash, task-volume ID, configuration hash, created/started timestamps, persisted attempt deadline and maximum monotonic duration.
- Expected UID/capabilities/mount/network/filter fingerprints; actual inspection evidence and pre-execution probe receipt.
- State: `intent → created → running → stopping → stopped`; `unknown` retains ownership and forbids replacement. Duplicate create key returns the same registration; conflicting identity fails.
- Stopped proof is a tagged union: `systemd-v1` retains original unit/boot/invocation/cgroup fields; `docker-v1` carries deployment/daemon/job/container identities, terminal inspection, finished time, exit status, evidence path (`normal`/`abnormal`), supervisor receipt for the normal path or executor recovery receipt for the abnormal path, and descendant-termination confirmation. Normal proof requires matching supervisor and Engine evidence. Abnormal proof requires an executor-owned recovery receipt bound to the exact immutable registration, terminal Engine inspection and independently verified termination of the complete process namespace/cgroup. Absence of a container alone is not stopped proof. An abnormal receipt cannot certify successful completion or verification; it permits only interrupted/Stuck or the existing cancellation path after effect/publication gates.

The executor durably records creation intent before Engine calls. Unknown acknowledgements require discovery by immutable registration labels and confirmation, not duplicate launch. Keep stopped containers until the receipt is committed and acknowledged; explicit retention cleanup never deletes uncertain jobs or task history. The runner checks every execution belonging to the attempt before release, including multiple verification suites.

## Artifact transfer

- Artifact UUID, deployment UUID, attempt UUID, job UUID and direction (`input`/`output`); immutable identity binding, no cross-attempt access.
- Manifest, bundle SHA-256, byte count and file count; actual content must match these values and configured positive deployment limits. File/path constraints are the same as Change baseline and candidate.Import receipt.
- State (`staging`/`accepted`/`rejected`); only atomically accepted bundles can start jobs or be downloaded. Interrupted input may restage identical content but cannot change identity or launch a job.
- Output stopped-proof reference and snapshot receipt; output acceptance requires exact-job termination and immutable executor snapshot. Runner validates again before import. Cleanup cannot remove artifacts referenced by retained or unresolved attempts.

## Attempt phase and result

Keep existing reservation/generation and authorization identities. Add `execution_backend`, `protocol_version`, `phase`, execution references and verification reference as versioned additions. A candidate is not a new approval or attempt.

`reserved → accepted → preparing → agent_running → agent_stopped` then:

- `question/stuck → awaiting_stop → terminal → released` through existing exact publication/effect gates.
- `done_claim → candidate_ready → verifying → verified → pushing → awaiting_stop → terminal → released` only on passing exact-source verification.
- Any verification failure/incomplete result becomes a stopped Stuck result; cancellation retains existing cancellation publication semantics and never produces successful QA.
- An unknown process, source import, push or remote effect holds the slot, regardless of phase. Recovery may observe and record stopped work but never redispatch the same execution.

Advanced result includes source/candidate identity, immutable verification reference, runner check summary, agent-reported summary, flag decision and tagged stopped proof. Existing v1/v2 marker payloads remain byte-preserved. Advanced `factory:result:v3` metadata binds attempt/source/result/PR/head plus verification and policy hashes. Tracking dispatches by marker version and rejects cross-version evidence reuse.

## Orchestration operation receipt

- Scoped caller role, request UUID, operation enum, fixed configured repository, issue/PR identifiers, optional attempt/generation or guard execution reference.
- Canonical request hash, immutable intended effect, dispatch state (`intent`, `confirmed`, `unknown`, `definitive_failure`), sanitized HTTP outcome, exact remote receipt and timestamps.
- Same request UUID plus identical content returns existing status/receipt; different content is conflict. An unknown write cannot be resent. Attempt-associated operations link to the existing effect journal; nonattempt refinement/guard operations have their own durable receipts.
- `flagged` is an additive issue-label effect; it is never inserted into the exclusive state-label enumeration. Its warning binds to the same result and verification record.

## Lifecycle and migration record

Deployment identity; schema version; accepted runner image/policy/workflow hashes; persisted paused state; private path/volume map; exclusive ownership lock; source and destination manifest identities; bundle hashes; original legacy backend receipts; migration/rollback owner reference and actual outcomes.

Migration copies coherent stopped state and validates repository/worktree registrations at new paths with explicit old/new path mapping. Preserve original manifests and append relocation receipts; do not silently regenerate history. Rollback without a compatible export of later advanced history is refused. Unknown old worker/process state prevents advanced resume. State schema migrations have transactional checks and a pre-migration backup; an older binary refuses newer writable schemas.
