# Understanding the factory's records

The factory records three different facts: what the owner approved, what the
containers actually did, and what was published. The shared `execution` reference
links an attempt to a container job. It contains deployment, attempt and job IDs,
stage, generation and configuration hash. A GitHub label is a view of progress;
it is not permission to forget an unfinished local operation.

Regular `manage.py inspect` now projects these existing records into one read-only
owner view, including retained ledger/job state when the runner is down. It adds
no store or readiness authority. `--json` contains source availability, bounded
details/counts and findings; missing n8n or unreadable files remain unknown.
See [inspection](operations.md#read-only-inspection) for limits and next actions.

## Four questions to ask

| Question | Authoritative records | What to read first |
| --- | --- | --- |
| What is running? | The single runner reservation, attempt phase, registered stage references, job registry and current Docker inventory. | `Ledger.slot`, `Ledger.get`, `Registry.all`, job reconciliation |
| What source was checked? | Frozen approval/base, candidate Git commit and tree, manifest/content hash, independent verification record and stopped verifier proof. | `Worker.run`, candidate/verification events, `VerificationService.verify` |
| What was published? | Intent and confirmed receipt for each push, comment, PR and label transition; current GitHub readback when an acknowledgement is missing. | attempt effects, broker request receipts, collection |
| Is it safe to start again? | Paused/admission state, empty unheld reservation, stopped jobs, no unresolved writes, available quota and current runtime readiness. | preflight and resume checks; never infer readiness from Done alone |

## Where each record lives

Paths below are relative to the existing settings volume unless another location
is named. `executor` in a directory name refers to the Docker-job module inside
the runner, not another running service.

| Record | Purpose and writer | Lifetime or recovery rule |
| --- | --- | --- |
| GitHub issue labels, refinement and owner answer/approval events | Owner decisions and visible progress; n8n orchestrates runner-authorized GitHub writes. | Preserve source references. A new task approval is an owner action. |
| n8n `factory_control` row and execution history | Refine alone owns the row, using its `global` key. Other workflows coordinate through runner records. | After acquisition, an unresolved refinement failure keeps its hold; the checked four-503 route can release it. Maintenance requires drained executions and a free row. |
| `runner-state/ledger.sqlite3`: `control`, `reservation` | Admission pause and one durable task slot, generation, hold and release evidence. | Release requires the original terminal result and stopped/effect evidence. |
| Ledger `tasks`, `authorizations`, `attempts`, `questions` | Issue/branch association, frozen approved input, attempts, stage references, result and owner questions. | Retry is a new attempt retaining the original baseline and partial-work provenance. |
| Ledger `effects`, `push_recovery`, `rejected_pr_recovery` | Task publication intents/receipts and narrowly scoped recovery evidence. | Unknown writes block progress until exact readback. A timeout does not authorize another write. |
| Ledger `advanced_events` | Candidate, verification, baseline, stage references, broker write intents/receipts/effect identities, ownership lifecycle and retention acknowledgements. | Append-only evidence. Some task summaries refer to these records rather than carrying their full bodies. |
| Ledger `schema_migrations` | Accepted schema version history. | Existing history is preserved; no automatic migration from retired installations is provided. |
| Private Git candidates/checkout configured in `paths` | Original bases and candidate commits, including partial work associated with questions/failures. | Exact verified candidate is pushed. This is outside the untrusted task workspace. |
| `executor-state/registry.sqlite3`: `identity`, `jobs`, `events` | Deployment identity, immutable job registration, container/deadline state, launch/stop evidence, quota leases and cleanup events. | Reconcile against Docker. A worker claim and a container launch are different events. |
| Registry `artifacts` and `executor-state/artifacts` | Input/output bundle metadata, receipt hashes and bounded bundle files. | Output must belong to the exact stopped job. Bulk payload retention is separate from compact history. |
| Retired job payload logs | Diagnostics such as model errors and command output. | Existing seven-day payload retention applies; preserve useful sanitized incident evidence separately. |
| `capabilities/jobs`, `tokens`, `revoked` | Job-scoped model access; runner issues/revokes, gateway reads. | No provider credentials enter the job. A stopped/expired job must not regain access. |
| `gateway-audit` | Gateway-owned bounded evidence of completed/denied model requests. | Contains identities and hashes, not prompt text or provider credentials. |
| Workspace `.deployment.json`, `.provisioning.json`, quota slots and remount audits | Original bounded storage, quota/subvolume identities and owner-authorized device receipt refreshes. | No formatting or new quotas during reboot recovery. Occupied or changed subvolumes are refused. |
| `ownership/*.json`, history fence and deployment proof | Deployment ownership and protection against replacing retained state with older/copied history. | Recovery must not clear the fence to bless missing history. Device-only quota repair is a different operation. |
| `maintenance.json` and archived `maintenance-<id>.json` in settings | Previously active subset, pause/resume phase and exact per-apply publication intents/readbacks. Legacy receipts may also contain old graph/version fields. | Regular pause/resume share this receipt and lock. Preserve unknown publication outcomes; explicit apply publishes current saved owner-reviewed versions for the previously active subset. Originally inactive workflows stay inactive. |
| Private runtime configuration, policy, workflow binding and native readiness evidence | Which package, profiles, credentials and workflows belong to this deployment; whether required native checks match the current package/boot. | Readiness must match what is installed. No automatic workflow publishing follows startup. |

## How one task connects the records

Before launch, the worker records a stage execution reference in the attempt.
The job registry then records the actual container lifecycle. If interrupted
between these steps, reconciliation can distinguish a launch intent from a
created or stopped job. The same execution identity provides that comparison;
it is not a second implementation of the task.

After coding, the candidate manifest and verification record bind checks to exact
source. The registry holds actual container identities and stopped evidence.
Publication receipts bind the push, PR and comments to that candidate. Release
requires both stopped-job proofs and confirmed effects. Retention receives that
durable release; a lost acknowledgement is read back before retrying.

## Persistence boundaries

The ledger and registry answer different questions. Putting their tables in one
file would not make Docker or GitHub operations atomic. The current implementation
keeps both formats, joined for the owner by `manage.py inspect`. Completed history,
unknown effects, stopped proofs and the history fence must survive any future
storage change; this guide is not authorization to migrate or delete them.

Snapshot validation is shared in `factory/executor/task_files.py` for preparation,
capture and verification input. Routine GitHub reads use a bounded process-local
cache (five minutes / 256 entries / 8 MiB), not append-only events. An expired
read receipt can return 404 and a repeated GET observes current GitHub state.
External write receipts and task decisions remain durable.

Scan-level retention failures are logged and retried on the next sweep; per-job
failures keep their separate backoff. Normal cleanup never discards unresolved
history. Follow [retention](operations.md#automatic-job-cleanup) for eligibility
and exclusions. [Dated state and maintenance reviews](../evidence/maintenance/README.md)
record earlier decisions and incidents without changing these current rules.
