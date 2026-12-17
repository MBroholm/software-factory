# Software Factory operations

The source now combines runner and executor. Follow [the adoption checklist](../evidence/maintenance/adopt-combined-runner.md)
for dated qualification, remount recovery and owner publishing records. This is
the maintained command guide, not a live health dashboard. The source still has
substantial startup/recovery machinery; [remaining limits](simplification-plan.md#remaining-limits)
are recorded for submission. A documented responsibility does not require keeping its current implementation.

Use the dedicated rootless `factory-isolated` Docker context. See [Compose setup](compose-setup.md)
for the clean installation. The retired server and earlier host-configured laptop
deployments are not initialization inputs; there is no state-migration procedure.

## Ordinary task work

For the normal idea → approval → build → PR → owner merge path, start with
[the task walkthrough and owner decisions](architecture.md#follow-one-task).
Review the latest refinement before replacing Ready for approval with Approved;
runtime resume is not task approval. A verified runner result opens a PR in
Your QA, while the issue's Done label follows the associated owner merge.

When a task asks a question, use the exact answer identifier/template from its
comment and state whether scope changed. When it fails, read the reported cause
and use [inspection](#read-only-inspection) before choosing
[observed-state recovery](#held-workflows-or-uncertain-submissions). Rebuild and
resume do not retry an uncertain task or authorize a guard release. Check guard
ownership as well as successful polls: an already-held Refine poll can report
success while skipping discovery.

## Workspace storage after a reboot

The loop-backed workspace filesystem is not mounted through fstab. Recovery now
has a supported owner command; it uses the existing backing file, never the
first-time provisioning tool. A planned shutdown should begin with regular
`pause`, preserving the publication receipt for later resume. After an unplanned
outage, the runner may be unavailable, so that command cannot finish: leave n8n
running, manually unpublish all four workflows, and reconcile any old work before
recovery. If n8n is stopped, start only that existing container to inspect/unpublish
its workflows. The rootless Docker service must be available.

```sh
python3 factory/scripts/manage.py recover
```

This command only inspects state. It refuses an occupied/held slot, unreleased
attempts, uncertain GitHub writes, active containers, active n8n executions or a
busy refinement guard. Read the refusal and investigate; do not clear a guard or
replay its execution merely to make recovery pass.

A completed result can still retain an unresolved Docker hold or publication.
The terminal-result reconciler fix was deployed during the supervised
[issue #56 reboot recovery](../evidence/maintenance/issue-56-reboot-recovery-20261217.md).
That run required explicit stopped-container and original-request reconciliation;
the fix does not make `recover` release held tasks or replay rejected writes.

After reviewing the plan:

```sh
python3 factory/scripts/manage.py recover --apply
# Check the saved pause receipt as described below before continuing.
python3 factory/scripts/manage.py qualify
python3 factory/scripts/manage.py resume
python3 factory/scripts/manage.py resume --apply
```

Run as the factory owner, not under sudo. Only a missing mount invokes the fixed
`sudo mount` command and may request your password. Recovery stops the idle runner
and gateway, checks the exact loop-backed btrfs mount, and checks every original
slot is present, empty, privately owned and has the recorded inode and kernel
subvolume ID. If only device numbers changed, it proves each affected quota with
EDQUOT, retains the previous receipts in `.remount-rebind-*.json`, and atomically
refreshes the device receipts. Unchanged receipts require no rewrite. A failed
check leaves admission stopped; partial mounts/audits remain for inspection.

The stack restarts paused. Qualification/resume are separate runtime checks,
not replacements inside recovery. Inspect `manage.py maintenance status` after
recovery. A `paused` receipt from the planned shutdown supports ordinary resume
and restoration of the previously active subset. If there is no receipt, or only a `complete` receipt
from an earlier cycle, run regular `pause` once after recovery and before qualify:
it records the currently unpublished set. Resume will then leave those workflows
unpublished; the owner must manually publish the reviewed versions after success.
An `entering`, `restoring` or `restore_failed` receipt needs inspection rather than
replacement. Never discard an uncertain publication intent to force recovery.
Recovery never approves tasks, releases held jobs, resets guards,
formats storage or changes quota limits. It does not repair copied/rewound ledger
history: if resume reports an ownership/history mismatch, preserve it for explicit
inspection. First-time provisioning is not a reboot recovery command.

### Ledger device recovery: deployed 2026-12-12

The installed package required a separate manual ledger reacceptance on
2026-12-11 and 2026-12-12. The updated package was rebuilt, qualified and resumed
on 2026-12-12; installed source hashes match the reviewed files. The same
`recover` plan/apply command now includes the ledger check. No real reboot/remount
was manufactured after adoption, so the device-only path still relies on the
recorded fixture checks until the next genuine recovery. There are no workflow
JSON, database format or host dependency changes.

The plan uses a short-lived instance of the existing runner image to read the
protected config, ledger and history fence without starting the serving runner.
It reports `ledger.device_reacceptance_required`, old/current identity, paused
state and a snapshot digest. The helper is `factory/setup/ledger_recovery.py`;
this is owner maintenance, not another service or a startup reset. The container
is removed afterward; the plan does not write retained state or call the model.

On `--apply`, recovery stops runner/gateway, restores the original workspace
mount and quota receipts, rechecks idle workflows/jobs, then acquires the shared
deployment lease. It requires the same planned snapshot, unchanged ledger inode,
complete committed history, lineage, accepted package and ownership record
(including inode/content/timestamps); only device numbers may differ. No pending
history or uncertain external write is accepted. An empty stopped ledger is
paused before repair. The helper saves and syncs a private `.device-reaccept-*.json`
audit before calling the existing ownership-acceptance function under that lease.
A repeat with unchanged identity adds no acceptance or audit. Restart remains
paused. Qualification and resume remain separate; publication restoration uses
a successful `paused` receipt, while a manually unpublished baseline requires owner
publication as described above.

A different inode, copied/rewound database, missing acceptance/fence, changed
package or owner record, active task/lease, uncertain write, or changed snapshot
stops recovery. Failure never removes the fence or rolls back history. If apply
is interrupted after fence transfer but before acceptance, preserve its audit and
inspect explicitly; the next plan refuses that partial state rather than silently
blessing it. Earlier manual repairs remain recorded in
[December 11](../evidence/ledger-device-recovery-2026-12-11.json) and
[December 12](../evidence/ledger-device-recovery-2026-12-12.json).

## Routine controls

```sh
python3 factory/scripts/manage.py status
python3 factory/scripts/manage.py inspect
python3 factory/scripts/manage.py pause
python3 factory/scripts/manage.py stop
```

Metadata is discovered from the named settings volume, not a local pointer file.
Pause unpublishes and drains the bound workflows, then pauses the idle runner.
It refuses owned or uncertain work; it does not cancel a task. Stop retains volumes,
history and host quota storage. Startup alone never imports/publishes workflows,
approves tasks, clears a guard or merges a PR.

## Read-only inspection

```sh
python3 factory/scripts/manage.py inspect
python3 factory/scripts/manage.py inspect --json
```

The default is a plain-language report with identities and next actions; `--json`
returns structured snapshots under `sources` plus findings. This host-side command
can read retained ledger/job state when the runner is stopped. It does not construct
writable runner objects, initialize missing stores, run recovery or call GitHub/the
model. It needs the existing dedicated Docker Engine to locate the settings volume,
but no n8n API key. The shared n8n readback also uses the existing private
Compose configuration; a configuration failure leaves that source unknown.
A stopped n8n leaves its guard/execution state explicitly
unknown; inspect does not start a helper container or change service state.

The report combines service/container health, task slot and unreleased attempts,
unconfirmed task/GitHub effects, active broker issue leases, recorded job/stop/output
state, retained orphan inventory, pause/restore receipt, and available n8n guard,
queue and latest finished poll results. Latest successful polls supersede older
failed polls in this view. A single queued snapshot does not prove a stalled queue.
The report shows at most ten records per category, with full counts in JSON;
guard ownership and queue counts use the complete n8n snapshot before truncation.

Unavailable, busy, private-path/identity or unsupported-schema sources are unknown,
not empty or safe. Other readable sources remain visible. Missing deployment
metadata/Engine access produces a concise error rather than a runner traceback.
The internal `python -m factory_runner inspect` JSON remains unchanged for existing
maintenance callers; the owner JSON report is a different diagnostic shape.

Inspection does not verify history/ownership integrity, native readiness freshness,
GitHub approval/effect readback or actual kernel-level stopped proofs. Sources are
sampled separately, not as one atomic cross-service transaction. A successful
command exit means a report was produced, not that admission or maintenance is
safe. Use the existing pause/resume/recovery checks; never use this report to clear
a guard, release a slot, discard a receipt or replay a write automatically.

## Owner-invoked scheduling maintenance

Owner direction, 2026-12-14: pause remembers which of the four bound workflows
were published. Resume preview lists currently saved versions; explicit apply may
publish those owner-reviewed versions for the previously active subset. Imports
remain manual. No task approval or merge is granted. This replaces the earlier
exact-version restoration contract; the `maintenance` prefix remains an alias.

The owner deployed this contract on 2026-12-14. Installed source, completed
publication targets and fresh successful polls were independently read back in
[adoption evidence](../evidence/current-saved-maintenance-adoption.json).
Historical evidence retains the earlier version-pinned procedure and outcomes.

Create an owner n8n API key through Settings → n8n API, with workflow read,
publish/activate and unpublish/deactivate permissions. Save it privately to
`factory/local/operational/n8n-api-key` and `chmod 600` that file. This ignored
file is used only by the owner-side loopback API client; it is not passed to the
runner, agent or verifier images. No proxy or HTTP redirect is followed.

For an idle factory, run one command at a time and stop on failure:

```sh
python3 factory/scripts/manage.py pause --plan
python3 factory/scripts/manage.py pause
```

The first command plans without changing publication/admission state. Regular
`pause` applies immediately, as the previous runner-only pause did. It saves
a private receipt in the existing settings volume. It unpublishes Refine, lets
its existing execution finish and requires its guard to be free. It then pauses
the runner in the same SQLite transaction that checks the task slot and unresolved
effects, unpublishes the other three workflows and waits for executions to drain.
An in-flight task is not cancelled. A busy/uncertain slot or held guard stops the
command; never rebuild until it returns `maintenance_paused: true`.

If a task races with entry, only Refine has been unpublished and Collect remains
available to finish it. Let the task collect, then retry the same maintenance
pause. A timed-out execution or held guard needs inspection, not an automatic
reset. `maintenance status` reports the retained receipt phase. Publication
intents are saved before POST; lost acknowledgements require exact readback.
Unknown writes are not blindly repeated. Authentication/authorization refusals
may be explicitly retried after correcting the key.

Coding prompt edits in `factory/prompts/coding-agent.md` follow this same runtime
update procedure. The prompt is packaged in the runner image and included in
executor package identity; changed bytes require fresh qualification rather than
reuse of old package-bound evidence. A coding-only prompt edit requires no n8n
workflow import. Refinement prompt edits instead require regenerating and checking
`factory/workflows/refine.json`, then owner review/manual import. See the
[prompt editing guide](../factory/prompts/README.md). The 2026-12-15 coding prompt
extraction was deployed with full native qualification and successful fresh polls;
see `evidence/maintenance/adoption-2026-12-15.md`.

After a successful pause, rebuild and qualify as below, then resume:

```sh
docker --context factory-isolated compose up -d --build
python3 factory/scripts/manage.py qualify
python3 factory/scripts/manage.py resume
python3 factory/scripts/manage.py resume --apply
```

The preview runs the existing resume checks and lists saved version IDs to publish
(`null` means leave unpublished). Review saved imports and this preview before
apply; do not edit workflows while apply runs. Apply validates/resumes the runner,
requires health HTTP 200, then publishes the currently saved versions of only the
previously active workflows, with Reserve last. Imports and saved edits while
paused do not invalidate the receipt. Originally inactive workflows stay inactive.
No graph hashes or previous saved-version pins are used as approval gates.

Publication targets are recorded for that apply attempt so a lost response can be
reconciled by exact readback. An uncertain attempt cannot be replaced with a newer
draft or blindly retried. Repeating completed resume verifies its publication
outcome without publishing another saved edit; begin another pause cycle for a
new update. Completed receipts remain archived when the next cycle begins.

Without a saved pause receipt (initial adoption), resume validates/resumes only
the runner and leaves publication manual; it cannot infer a previous active set.
No n8n API key is needed for that initial runner-only resume.

A restoration failure records the cause, attempts to pause admission and
unpublish any restored versions, and leaves its receipt for inspection. Do not
assume scheduling is off if the API was unreachable. An uncertain request remains
blocked; inspect its actual outcome. Qualification failure leaves workflows
unpublished. `maintenance.json` and archived `maintenance-<id>.json` files are
private owner records, not task-run evidence or a new database.

The first operational trial completed with separately approved queue/guard
recovery. During a later two-hour observation gap, health timeouts and unstarted
poll accumulation recurred. The maintenance receipt proves exact-version
restoration, not ongoing service health. Full-history scans remain an observed
performance problem; see [the dated adoption record](../evidence/scheduling-maintenance-adoption.json).
Do not repeat queue cancellation or guard release automatically.

## Rebuild or update

Let owned tasks finish normally. Regular pause handles workflow unpublishing,
draining and the free-guard/empty-slot checks. Never clear a guard just to proceed.
Run one command at a time from the checkout and stop on failure:

```sh
python3 factory/scripts/manage.py inspect
python3 factory/scripts/manage.py pause
docker --context factory-isolated compose up -d --build
python3 factory/scripts/manage.py qualify
python3 factory/scripts/manage.py resume
python3 factory/scripts/manage.py resume --apply
```

Run apply only after the resume plan succeeds. It restores only the originally
published versions; no manual republishing is needed for this runtime-only cycle.
No `bind`, host provisioning or workflow import is needed with unchanged saved
n8n references.

Runtime settings are regenerated for the built images while stable identity,
service keys and histories are retained. The initializer refuses package changes
while a task is owned. n8n stores its own configuration/credentials/workflows in
its volume. Never use `down -v` as an upgrade command.

Changed packages/gateway identities need native qualification and owner resume.
Workflow changes still require mapping and owner manual import/publishing; setup
does not enforce commit/hash/graph comparisons of imported workflows. Follow the
ordered mapping, binding and qualification steps in [setup](compose-setup.md).
The generic regression policy needs no per-task acceptance baseline regeneration. Reserve
reads the current policy from the runner when freezing a new attempt; runtime-only
rebuilds need no remapping/reimport of unchanged workflows. Workflow behavior or
credential/table/origin mapping changes still need owner review and manual import.

Only installations predating policy discovery need a one-time adoption import:
rebuild/qualify normally, map workflows and
manually replace the existing unpublished Reserve workflow once with
`factory/local/mapped/operational/reserve.json`. Then resume and publish. This
one-time import introduces the discovery nodes; later runtime-only rebuilds use
the updated runner policy automatically.

### Intentional workflow changes

Use the same pause/resume cycle for runtime and workflow updates:

1. Run regular pause with idle/reconciled work. All four workflows must be
   unpublished/drained and the runner paused before importing changes.
2. Rebuild if runtime/source changed; map the reviewed workflows and manually
   import only changed graphs into their existing IDs. Preserve credential/table
   mappings and leave all four unpublished.
3. Run qualification when required by the changed package/boot, then regular
   `resume`. Review the listed currently saved versions and inactive subset.
4. Run `resume --apply`. It resumes the validated runner and publishes current
   saved versions of the workflows that were active before pause.
5. Verify fresh scheduled executions and normal guard release.

No receipt retirement, extra publication flag or manual republishing is needed
for a normal paused update. Existing legacy paused receipts also derive their
previously active set and allow reviewed imports; they need no migration or
manual archival. Already-started publication attempts keep their recorded target
for exact reconciliation rather than silently switching versions. Incomplete or
uncertain receipts still block normal resume. Initial adoption without a pause
receipt still uses manual publishing.

The owner remains responsible for reviewing imported/saved workflows before
apply. The command binds the four existing IDs; it never imports graphs or grants
task approval. The older version-pinned procedure and one-off receipt archival
remain in dated evidence as history, not current update instructions.

## Runner coordination update — 2026-12-09

Current recorded status: owner imported all four existing workflows; saved
execution parameters, connections and credential IDs verified against the tested
package using installed node defaults. Resume plan/apply and HTTP 200 health
passed. Owner published all four. Fresh executions `3838`–`3841` succeeded and
used the table only in Refine; later Refine `3842` also succeeded. Runner slot
empty/unheld and refinement row free at readback. The steps below document this
completed adoption and remain the procedure for a future reviewed update.

This package keeps the existing n8n row for Refine alone and removes table-guard
nodes from Reserve, Collect and Track. It includes the earlier Collect polling,
strict closure conditions and canvas layout. The earlier Collect-only import
candidate is superseded; review/import the four graphs together.

Private mapped artifacts are under `factory/local/mapped/operational/`:
`refine.json`, `reserve.json`, `collect.json`, `track.json`. They are generated
for review, never imported automatically. Versioned source is in
`factory/workflows/`; local saved IDs and credential references stay private.

After checks and owner review:

1. Unpublish all four workflows and let current work finish/collect. Confirm no
   active n8n executions, a free existing guard and an empty unheld runner slot.
   Investigate an old held guard/effect before import; do not reset it merely to
   adopt the change.
2. Manually replace the four **existing** workflows using their corresponding
   mapped files. Preserve workflow IDs, runner bearer, Gemini credential and
   Refine's existing table ID. Keep the existing table, row and `global` key.
   Do not add a second row or delete the table/history. Only Refine should have
   Data Table nodes; the other three should have none.
3. Check schedules and strict Boolean validation on Collect's closure branches
   (no loose type conversion). Then publish the four workflows yourself.
4. Observe successful polls. Reserve/Collect/Track must not read or change the
   refinement row. During a task, the runner slot remains occupied; unrelated
   Ideas may still be refined. Record actual issue/PR-linked behavior separately
   from fixture checks.

No runner rebuild, mount change or qualification run is needed to import these
workflow graphs. This applies to the workflow change itself; a host reboot or
missing mount still requires the separate recovery/readiness procedure above. The source helper `recover-failure-publication.py` now checks a
failed Collect workflow identity rather than a Collect table hold; it remains an
explicit owner maintenance tool, not automatic retry. A later source-image rebuild
uses the normal runtime update procedure. No old task approval or retry is granted.

## Targeted failed-task recovery

The packaged recovery increment was adopted on 2026-12-13 through regular
pause/build/qualify/resume. Installed source hashes/help and the completed receipt
were independently read back; all four exact workflow versions/graphs were
restored and subsequent polls succeeded. See [adoption evidence](../evidence/packaged-task-recovery-adoption.json).
The host refuses a runner missing the module; it never uploads Python source or
falls back to the previous implementation. An older installation must adopt the
reviewed image first. No live task recovery was performed to test this.

Use `manage.py inspect` first and retain the original attempt, job, request and
n8n execution IDs. These are narrow owner procedures, not general repair/retry:

| Kind | Required case | Preserved checks |
| --- | --- | --- |
| `not-started` | One held agent registration with a current-daemon immutable proof that container create was never issued | Paused runner, free refinement guard, unpublished/drained workflows, no uncertain effects, exact held generation, no candidate/push/partial work, current source/approval and quiescent inventory. |
| `failure-publication` | A terminal Stuck result with exactly one pending failure comment, before any failure broker intent existed | Exact failed Collect execution, free refinement guard, no writers, exact pending body/source/result, complete stopped-job proofs and retained output, no prior failure intent or uncertain effects. Apply also requires unpublished workflows. |

A held task makes normal maintenance pause refuse. For an actual targeted task
recovery, manually unpublish the four workflows in n8n, let executions drain and
inspect the existing guard. Do not stop/rebuild an owned or uncertain task to make
this pass. The no-create case additionally needs runner admission paused; its
existing lower-level control can preserve the held slot:

```sh
docker --context factory-isolated compose exec -T runner python -m factory_runner pause --config /run/factory/runner.toml
```

This does not unpublish workflows or release/cancel the task. A held refinement
guard or unknown write requires its own observed-state reconciliation first;
neither task helper clears it.

Replace `ATTEMPT_UUID` and `FAILED_COLLECT_ID` with the original identities, choose
the applicable kind explicitly, and verify without `--apply`:

```sh
python3 factory/scripts/manage.py recover-task not-started --attempt ATTEMPT_UUID --owner-record 'Owner reviewed the original no-create evidence'
python3 factory/scripts/manage.py recover-task failure-publication --attempt ATTEMPT_UUID --execution FAILED_COLLECT_ID --owner-record 'Owner reviewed the original unissued failure publication'
```

Run only the applicable command. Review the verified Stuck plan before repeating
it with `--apply`. Apply uses the same durable failure publisher and releases the
reservation only after confirmed comment/state receipts. Lost acknowledgements
retain original intents; do not generate a fresh request or replay a workflow.
Verification can refresh ordinary job-inventory evidence; it does not publish to
GitHub, retry coding, grant approval or silently reset history. The runtime entry
uses only protected config and existing current-package readiness checks.

The original `recover-not-started.py` and `recover-failure-publication.py` paths
remain aliases with their existing flags, using the same installed implementation.
Actual recovery needs explicit owner review of its concrete observed state; the
source refactor is not authorization to apply a helper to a live task.

### Refinement lease retirement

The third case uses the same installed entry. The owner adopted it on
2026-12-13 with regular pause/build/qualify/resume. Read-only follow-up confirmed
matching installed source/help, passed private qualification evidence, exact
workflow version/graph restoration and fresh successful polls for all four
workflows. See [adoption evidence](../evidence/packaged-refinement-recovery-adoption.json).
No live lease recovery was exercised. Older deployments must rebuild and qualify
this reviewed package first; no workflow import or database migration is needed.

```sh
python3 factory/scripts/manage.py recover-task refinement-lease --issue ISSUE_NUMBER --previous-execution PREVIOUS_FAILED_REFINE_ID --failed-execution CURRENT_FAILED_REFINE_ID --owner-record 'Owner reviewed the original unpublished refinement and confirmed entry effects'
```

This verifies one unresolved old refinement lease against two exact failed Refine
executions. Manually unpublish all four workflows and let executions drain first;
regular pause refuses a busy guard. The coding slot must be empty/unheld. The
current busy row must still identify the current failed execution and issue;
only the old execution may own the active lease/plan. Fresh GitHub reads and the
trusted planner must confirm unchanged Ideas source with no published factory
comments. Exactly the old confirmed entry label pair and its original intents
are permitted; pending or unknown effects block retirement.

After reviewing the concrete verified result, explicit `--apply` records the
retirement audit and abandons that old ledger lease. It leaves n8n's busy row
unchanged, makes no GitHub write, replays no workflow and grants no task approval.
Any subsequent busy-row release needs separate stopped-work/effect reconciliation
and owner authorization. This case does not create an executor or require coding
native readiness; it still validates retained history and attaches its history
fence. The original `recover-refinement.py` path remains an alias with the same
flags. Missing installed support refuses without uploading Python source.

## Held workflows or uncertain submissions

The adopted runner-coordination package reserves `busy` for refinement only.
Inspect Refine's recorded execution for that row. Reserve/Collect/Track errors
are investigated through their failed executions and runner attempt/effect
receipts; they must never clear the refinement row. Shared-row instructions in
older evidence describe retired graphs, not this deployment.


Inspect the failed execution, runner slot and durable broker receipts before
changing anything. Preserve execution/issue/time context. Unknown writes are not
retried blindly. Owner recovery is specific to the observed state; it is not
part of initialization. Clear `busy` only after the original execution/effect
is proven stopped and reconciled; there is no automatic guard reset.

Inspect an interrupted submission's same attempt and every registered execution;
keep the slot owned until exact stopped evidence is established. Source rebuilds
and service health are not proof that an external write or task completed.

Owner task approval, scope changes, PR review and merge remain manual decisions.

| Observation | Next step |
|---|---|
| Reserve reports admission not ready; runner paused | Inspect the slot, guard and pause receipt. A `paused` receipt supports resume plan/apply with publication of current saved versions for the previously active subset. An incomplete receipt or uncertain work requires reconciliation first. Initial/manual adoption still requires owner publishing. |
| Stuck with released slot and stopped jobs | Read the issue's latest failure; repair the cause before fresh owner approval. Retries preserve the original baseline; use a new issue when a fix on current main must be included. |
| Held slot, unknown write or busy guard after an error | Preserve execution/job IDs and reconcile exact effects/stopped proof. Do not retry the execution or clear the guard blindly. |
| Done label but GitHub issue still open or Flagged | Done tracks the verified merge; it does not automatically close the issue or erase review warnings. |

In the earlier shared-guard graphs, a guard held by Reserve could also prevent
Track from observing a merged PR. That coupling is removed by the source update.
Inspect the recorded guard owner's failed execution, rather than assuming the
workflow responsible for the stale label failed. Reserve now skips repository
event history when complete issue discovery finds no eligible Approved work;
orphan Building issues still require reconciliation. Approved work still needs
complete event history before ordering or accepting a task.

For fresh broker GETs, one transient network failure or HTTP 500/502/503/504 may
be retried once within the existing per-call deadline. Permission errors, rate
limits, redirects and malformed responses are not retried. Durable write
receipts stay immutable; read observations are cached temporarily as described
below. POST/DELETE writes are never automatically retried.
Two failed reads still stop the workflow with its guard retained for inspection.

Runner SQLite connections wait up to ten seconds for a lock. Generated workflow
requests to the runner allow sixty seconds for that wait, GitHub reads and durable
receipt recording. A lock timeout returns JSON HTTP 503 with
`reconcile_required: true`; it does not prove that an external write was unissued.
Inspect the original request receipt before recovery. Never replay a failed
execution or automatically clear its guard. The longer wait handles observed
worker/poll contention; retained-history hashing still grows with history size.

If the coding container exits unsuccessfully, the result reports its exit code
and memory status and directs you to the retained task log. A model gateway 502
does not by itself establish exhausted allowance. No automatic model or write
retry follows from either error.


## Automatic job cleanup

Normal cleanup runs in the services without an owner command or shutdown:

- After an attempt is released, the runner notifies its local job module. That module
  removes its exact stopped task containers, normally within a few seconds.
- Bundles and payload logs remain downloadable for seven days from the attempt's
  stop time, then expire automatically. The sweep also runs while admission is
  paused and catches up after restart. Notifications have a sixty-second retry
  poll; failures are deferred and logged without launching replacement work.
- Every job needs matching released/stopped proof and an acknowledged returned
  workspace. Active, held, unknown, unreturned and question work stays protected.
  Native qualification jobs are not ordinary released tasks and are excluded.
- Compact history, artifact manifests/hashes, verification summaries, stop
  proofs and Git candidates remain for history and retries. Settings, credentials,
  images and quota slots are preserved. Metadata/Git/n8n history can still grow;
  automatic retention is not a total disk-usage cap.

The 2026-12-14 source correction also keeps that background notifier alive when
its ledger scan fails before selecting any job. It logs the error class and uses
the existing sixty-second sweep retry; per-job failures retain their separate
backoff. This correction is deployed; installed source matched, qualification reused the
unchanged accepted collection, and resume restored all four reviewed workflows.
See [validation](../evidence/retention-scan-retry.json) and
[adoption evidence](../evidence/retention-scan-retry-adoption.json).

The runner's job module owns deletion and receives release receipts by direct
method calls. There is no separate executor control connection. No storage mounts or credentials are shared
with task containers. Per-job locks isolate cleanup from live work. Network and
capability retirement precede container removal. Deletion never uses force; a
lost Engine acknowledgement is read back rather than automatically replayed.
Unknown cleanup remains deferred with its proof/history intact.

Retention starts with the updated services and discovers previously released
jobs. It needs no workflow import, credential change or routine shutdown.

### Inspect retained storage

```sh
python3 factory/scripts/manage.py cleanup
python3 factory/scripts/manage.py cleanup --older-than-days 0
```

The default preview is a short count/size summary for data older than seven days.
Zero shows all eligible released attempts, including recent ones. Nothing is
removed. Add `--verbose` for full job IDs, paths and file identities.

### Optional early manual cleanup

Use this only to discard retained diagnostics before their automatic expiry.
Wait for the current task to finish, then let regular pause drain the workflows
and confirm the refinement row is free:

```sh
python3 factory/scripts/manage.py pause
python3 factory/scripts/manage.py stop
python3 factory/scripts/manage.py cleanup --older-than-days 0
python3 factory/scripts/manage.py cleanup --older-than-days 0 --apply
```

Use the same age on preview/apply. Apply rechecks stopped control services, owner
locks, empty paused ownership and resolved writes, as well as exact job/container
and file identities. Interrupted cleanup can be repeated. Expired raw bundles/logs
cannot be downloaded again. Do not reset an uncertain guard to permit maintenance.

Restart with `docker --context factory-isolated compose up -d`, run `manage.py resume` then
`manage.py resume --apply` to restore the saved publication set. If the restart adopts
rebuilt images, qualify before resume. Normal automatic cleanup requires none of
these manual maintenance steps.


### Poll response and execution retention

Routine GitHub GET responses use a process-local broker cache bounded to five
minutes, 256 entries and 8 MiB encoded data. Within that window, an exact request ID
returns the same observation. On eviction, expiry or restart, readback can return
404 and a repeated GET observes GitHub again. Reads have no external effect;
write intents, outcomes and task evidence remain durable and are never served
from this cache. Existing durable receipts from older packages still read back.

The Compose defaults prune finished n8n execution history after 72 hours and keep
at most 500 records, subject to n8n's asynchronous pruning. Active executions are
not cleared by this policy. The imported workflows explicitly save successful
execution data; this overrides the global save-none default and is unchanged.
These settings bound retained debugging history by count/age, not byte size.

The owner authorized one archived fresh-history transition on 2026-12-12. This is
not a general recovery shortcut. Source implementation, reset completion and
post-deployment observation are recorded separately in the simplification plan
and session handoff. Historical task evidence remains valid in GitHub and dated
repository records even when it is no longer present in the new live ledger.

## Qualification controller packaging

The source now runs `factory.executor.native_controller` from the reviewed runner
image rather than rewriting the isolated fixture's Python on the host. A trusted
qualification adapter retains service locking, exact protected profile/context
selection and the fixed verifier command after normal production context checks.
Deadlines, native receipt checks, canary cleanup and verified workspace returns
remain in the existing qualification sequence. No task API selects this adapter.

The owner adopted this controller on 2026-12-13 through the normal idle
pause/build/qualify/resume sequence, with installed/native hash readback. See
[adoption evidence](../evidence/explicit-native-controller-adoption.json).
Run all native stages for changed packages as before; offline equivalence tests
cannot replace them.
No workflow import, credential change, state migration or manual publication is
needed. Older images without the controller must be rebuilt first; no uploaded
controller fallback is provided.

## Polling stability observation — 2026-12-13

A successful scheduled execution can take the already-held branch without doing
new refinement. Inspect the guard owner as well as health and latest poll status.
Execution `10727` failed during read-only discovery before selecting an issue,
leaving busy held. Later polls succeeded but skipped discovery. After terminal
execution/no-writer/no-write checks and explicit owner authorization, only that
row's busy field was released. Fresh Refine cycle `10755` completed and released
normally. This case does not authorize future resets; reconcile each exact case.

The temporary private observation completed three hours with 180 samples on
2026-12-13; assessment on 2026-12-14 passed the sampled idle-polling checkpoint.
There were no sampling gaps/unavailable sources, health failures, new workflow
errors or stranded guards. Median health was 31.6 ms, maximum 97.6 ms; the ledger
remained 110592 bytes / 14 advanced events. Queues of up to two executions were
sampled, then cleared while all four workflows advanced. The final queue was empty.
See [assessed evidence](../evidence/stability-window-2026-12-13.json).

The collector stopped automatically. Raw status/samples remain private under
`factory/local/stability-20261213/`; no observer is needed for routine operation.
This was sampled idle polling after a specific authorized recovery, not a coding
load trial or proof of general unattended reliability. The original unconfirmed
read/error path remains unexplained. No automatic release, qualification shortcut,
additional history clearing or runtime change follows from this assessment.

## Discovery-read failure fix — adopted 2026-12-14

The adopted Refine graph checks the existing row, skips a held row, then
reads and validates the initial issue pages before acquiring ownership. A timeout,
HTTP error, malformed/incomplete page or conflicting candidate state stops at
that point with the original idle row unchanged. A later fresh poll may attempt
new discovery; it does not replay the failed execution. Acquisition remains a
conditional update with receipt/readback checks. A competing hold is never
replaced or released. Issue-specific reads, source validation and all writes
still require confirmed ownership; failures there retain the hold as before.

Broker read failures now expose only a bounded category (`timeout`, `connection`,
`invalid_response`, `http_status`, `unavailable`), original request identity and
upstream status when known. Refine's failed discovery node includes those safe
fields. Exception text, tokens and arbitrary response bodies are not copied into
that error. Read retention remains bounded in memory and write intents/unknown
results remain durable. Malformed read pages yield an explicit failed-read receipt
rather than an unhandled server exception. No write retry or automatic guard
reset is added.

The owner manually imported Refine under its existing ID and mappings, qualified
and resumed the runner, then published the reviewed graph. Current publication
and fresh polls confirm that the previously reviewed saved Refine version remains
active. See [adoption evidence](../evidence/discovery-before-guard-adoption.json).
No deliberate live failure was injected; failure cases remain isolated-test
evidence. The other three graphs were unchanged. Future reviewed updates use the
current-saved [pause/import/resume procedure](#intentional-workflow-changes); the
earlier one-off paused-receipt archival is retained only as dated adoption history.

## Qualification reuse — adopted (2026-12-14)

`manage.py qualify` first checks that workflows are unpublished and drained, the
Refine guard is free, the runner is paused with an empty unheld slot, and managed
jobs are stopped. It can then reuse the exact existing owner-accepted native
collection when current preflight and recorded private inputs still match.
Reuse preserves the original observation/acceptance times; it performs no model
call, container launch or service restart. Resume preview/apply remains separate.

The first qualification after installing this change runs the full probes:
legacy evidence has no private-input binding. Successful full qualification adds
that binding to its existing private evidence file only after workspace return.
Changed sign-in/bootstrap inputs or invalid native identity require full probes;
uncertain work still blocks progress. Full probes reload the gateway credentials
before observing model access, using `restart --no-deps` so Compose does not restart
the deliberately stopped runner through its dependency rule. No old evidence is retroactively bound or renewed.

Use the existing pause/build/qualify/resume sequence. For adoption, keep workflows
paused after the first successful full qualification and run `manage.py qualify`
again. Expect `native_evidence_reused: true`, `new_model_calls: 0` and unchanged
collection/timestamps, then run resume preview and explicit apply. No workflow
import is needed. The full-then-reuse deployment trial passed; see
[adoption evidence](../evidence/qualification-reuse-adoption.json).


## QA feedback extension — adopted (2026-12-16)

`docs/qa-feedback.md` describes the adopted issue-comment version.
the owner posts corrections on a Your QA issue before replacing Your QA with
Approved. A fresh approved revision reuses the verified branch and PR; current
verification is published in a new issue result comment. Closed/edited PRs,
changed branch heads, missing feedback or changed task source stop processing.
The owner authorized this separate import/rebuild batch on 2026-12-16; full native
qualification and resume passed. See `evidence/qa-feedback-adoption-2026-12-16.json`.
A genuine QA-return demonstration remains. No task approval is implicit.


## Completed-result shutdown correction — adopted 2026-12-16

`evidence/maintenance/completed-task-restart.md` describes the correction selected after issue
#42 / PR #43 recovery. Terminal results retain their outcome and publication
state at shutdown; fresh all-job stop proofs are still required. After startup,
new admission remains paused, but existing Collect publication may drain that
exact completed result if ownership, package readiness and independent GitHub
policy all pass. Owner cancellations, holds and uncertain writes remain blocking.
Owner-authorized idle pause/rebuild/qualify/resume adoption passed, with installed
source matching and all four fresh polls successful. See
`evidence/completed-task-restart-adoption-2026-12-16.json`. No workflow import
was needed. Unpublished
workflows do not run, and the correction never resumes admission automatically.


## Question publication correction — adopted 2026-12-16

`evidence/maintenance/question-publication-fix.md` describes the narrow authorization correction
for a terminal task publishing its own Waiting question. It keeps normal source,
approval, marker, effect and stopped-proof checks; no new task is admitted or
approved. The source change passed 297 runner tests and owner-authorized idle
pause/rebuild/qualify/resume adoption, installed-source readback and fresh polls.
See `evidence/question-publication-adoption-2026-12-16.json`. No graph import was
needed, and old denied requests are not automatically replayed.


## Gemini refinement fallback — adopted 2026-12-16

`docs/gemini-fallback.md` describes the adopted update. Runner rebuild, existing-ID
Refine import, qualification, resume, source/graph readback and fresh polls passed;
see `evidence/gemini-refinement-adoption-2026-12-16.json`. No live fallback call
was injected; qualification reused accepted native evidence.
After three primary generation 503s, it counts and tries Gemini 3.1 Flash-Lite once.
Four confirmed 503s publish an execution-specific notice and return the issue to
Ideas before checked guard release. A later scheduled poll may retry normally,
with the same four-call limit in its new execution. No manual retry request is
needed; prolonged outages can produce repeated calls/comments. Do not approve
an unrefined failure or replay an old execution. Unknown writes, changed source,
counting failures, long Retry-After and other errors still require inspection.
Adoption needs the updated runner and existing-ID Refine import before qualification
and resume; this is not a Compose-only update.


## Issue #54 candidate evidence and later harness failure

The candidate-evidence compaction is observed installed: #54's next retry stored
its candidate and reached verification. It then hit an intermittent refinement
simulator heap OOM (622 passed, one errored). The local test-only correction and
exact retained-work adoption steps are in `evidence/maintenance/refinement-harness-memory.md`.
This repair must be explicitly included in a new refinement and owner approval;
a runner rebuild or simple unchanged retry alone does not update the retained
repository test file. Original failures/history remain intact.


### #54 recovery completed — 2026-12-17

Issue #54 / PR #67 is complete: owner merged verified head
`e750300f4cc759a048672366ecea34593b021e4a` as
`8e8a3c3776460c15cd23f44b31b13fd882fdf9b7` on 2026-12-17 at 12:19:31 UTC.
The final attempt passed 623 checks; Done and retained Flagged were read back.
The owner reported successful real-browser testing; the assistant did not repeat
that browser acceptance. This is one genuine task across three attempts, including
the preserved evidence-size and intermittent harness OOM failures. The new
refinement captured owner repair comment 7805298298 and received fresh approval.
The final harness matches main's exact reviewed patch. See
`evidence/issue-54-save-resume-completion-20261217.json`.

Earlier retry instructions describe the recovery sequence and are no longer
pending adoption for #54.
