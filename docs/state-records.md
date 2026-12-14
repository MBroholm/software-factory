# Understanding the factory's records

The factory records three different facts: what the owner approved, what the
containers actually did, and what was published. The shared `execution` reference
links an attempt to a container job. It contains deployment, attempt and job IDs,
stage, generation and configuration hash. A GitHub label is a view of progress;
it is not permission to forget an unfinished local operation.

The original inventory was checked through `83f34ae`; the 2026-12-14 review below
rechecked the current handoff and recovery code at `0c95845`. No stores were
merged or migrated. This is a source review, not a fresh inspection of live databases. Further simplification is open in
[the working plan](simplification-plan.md).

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
| n8n `factory_control` row and execution history | Current source: Refine alone owns the row, preserving its legacy `global` key. Other workflows coordinate through runner records. | A failed refinement keeps its hold. Maintenance still requires drain/free row. Owner imports/publishing and fresh scheduled polls verified table access only in Refine. |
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

## One concrete example

Issue #36 had a failed attempt when the model route returned 502. A later
owner-approved attempt produced the game and passed independent verification.
The failed attempt remains part of its history.

```mermaid
flowchart LR
    Issue[Issue 36: approved task] --> Attempt[Successful retry attempt]
    Attempt --> Agent[Agent job: stopped]
    Agent --> Candidate[Candidate 0471ab2]
    Candidate --> Verifier[Verifier job: stopped, checks passed]
    Verifier --> Push[Confirmed push of 0471ab2]
    Push --> PR[PR 37: owner merged]
    PR --> Done[Track: Done]
```

The attempt links the agent and verifier execution references. The job registry
holds their actual container identities and stopped evidence. The verification
record binds the candidate's tree/content hash to those checks. Publication
receipts bind the push and PR to that candidate. These are complementary records,
not separate implementations of the product task. See the
[incident and successful retry evidence](../evidence/issue-36-model-and-collection-failure.json).

## Current simplification decision

Retain the existing ledger and job registry formats for this increment. Their
logical responsibilities remain useful even if a future version stores them in
one SQLite file. Changing the schema would require a history/ownership migration. Keeping formats
for a bounded handoff change is not a permanent decision against consolidation;
first identify which duplicate writes, lookups or operator decisions it removes.

The concrete duplication removed here is task snapshot validation and transfer.
Runner preparation, agent capture and verifier input now use one implementation
in `factory/executor/task_files.py`. Receipt formats, IDs, history and publication
rules are unchanged. Fixing nested-directory handling or archive validation now
requires changing one implementation.

A future record consolidation must specify how old completed attempts, unknown
writes, stopped proofs and the history fence survive, and show what code or
operator decisions it actually removes. This inventory is not permission to
rewrite databases or delete records.


Routine GitHub read observations are retained only in the broker's bounded
process-local cache (five minutes / 256 entries / 8 MiB encoded data). They are
not appended to `advanced_events`. Expired or evicted read receipts can return
404, and a repeated GET safely refreshes the observation. External writes and
task evidence retain their durable reconciliation/anti-rewind behavior. The
owner-authorized 2026-12-12 fresh-history transition keeps the previous live
stores and n8n executions in a private archive; dated genuine-run evidence and
GitHub issue/PR links remain historical evidence, not entries in the fresh store.

## Record consolidation review — 2026-12-14

Keep the two current formats for now. Moving tables into one file would remove
one database path, but would leave both state machines, validators and recovery
rules. No current operator action is removed: `manage.py inspect` already joins
their meaning into a bounded diagnostic view. The earlier full-history polling
problem was addressed by keeping read observations in a bounded cache; it is not
evidence that these two remaining stores must be merged.

One task explains the apparent repetition. Before the agent can launch, the worker
records its execution reference in the attempt (`Worker.run`'s registration
callback, then `Ledger.phase`). `StageExecution._stage` subsequently uploads input,
registers the job and asks the local execution adapter to start it. The registry
records the actual container lifecycle. If interrupted between these steps, the
runner must distinguish a recorded intent from an actual launch. The reference
in both stores provides that comparison; copying fewer fields alone would not
remove the uncertain-launch problem.

After tests, the ledger retains which exact candidate was verified and whether
push/comment/PR effects were confirmed. The registry retains job identities and
stopped proofs. Task release checks all registered stopped proofs and confirmed
effects. The retention notifier then conveys that durable release to the job
module; a lost acknowledgement is read back before retrying. This is an ownership
handoff, not a second decision that a task is Done.

| Candidate | Concrete reduction | Remaining cost / current decision |
| --- | --- | --- |
| Put existing tables in one SQLite file | One fewer path/connection target | Both schemas and rules remain; current exact-schema checks and retained identity/fence bindings need migration. No demonstrated operator benefit. |
| Remove attempt execution references | Fewer repeated IDs | Loses the attempt's pre-launch intent and exact stopped-job comparison; not an equivalent replacement. |
| Share one transaction across job and attempt state | Could combine some local writes | Does not make Docker or GitHub effects atomic; launch/write intents, reconciliation and recovery still exist. Requires a specific redesigned handoff, not just moving files. |
| Keep formats with one diagnostic view | Existing `manage.py inspect` answers the operator's questions | Already implemented; no migration or extra store. Retain while a measurable duplication is absent. |

Reopen consolidation when a specific duplicate validator/write path or operator
step can be removed with an explicit preservation strategy for completed attempts,
unknown effects, stopped proofs and the history fence. This is a bounded current
decision, not a claim that the overall factory cannot be simplified further.

The review found one smaller actionable defect: a scan-level retention failure
used an undefined `job` variable in its background exception handler. Source now
logs that failure and waits for the next sweep without inventing a job-specific
backoff. Per-job deferral, durable acknowledgement and eligibility rules remain.
See [retention retry validation](../evidence/retention-scan-retry.json). The source review itself changed no operational state or history. The owner
subsequently authorized deployment; installed hashes, accepted-evidence reuse and
healthy resumed readback passed. See [adoption evidence](../evidence/retention-scan-retry-adoption.json).
