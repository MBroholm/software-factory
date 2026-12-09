# Current direction — documentation and continued simplification

Owner correction, 2026-12-08: report writing was premature. Keep documentation
current, continue simplifying the factory and consider optional advanced features
when the core is understandable and stable. The earlier recommendation to close
the overall simplification plan is superseded; completed implementation and run
evidence remain valid. The report stays parked as reference material.

Use [the working plan](../docs/simplification-plan.md) for next work,
[architecture](../docs/architecture.md) for the current design and
[operations](../docs/operations.md) for owner commands. Next candidate: trace and
simplify the local stage handoff before attempting a database migration or
removing native checks. No runtime/workflow changes or new live checks were made
for this documentation correction. The last deployment observation is the
post-publication readback below, not a fresh health claim.

The documentation review corrected stale task examples, product-test discovery
limits and clean-install/adoption wording. Both AGENTS files now preserve this
owner priority. Stores, recovery and startup reviews remain open; their existing
implementations are not permanent requirements. Future changes still need
proportional checks and explicit owner operational adoption where applicable.

# Previous closeout recommendation — superseded on 2026-12-08

The owner committed the Node verification update as `83f34ae` and published all
four workflows. Read-only inspection found all four active, executions
`3360`–`3367` successful, global guard free at `3367`, runner unpaused and its
slot empty with no hold. This updates the earlier awaiting-publication snapshot
below; it does not retroactively reverify #36 or #38 or add a new product run.

The simplification checklist now records explicit retain/defer decisions for
stores, recovery, qualification and startup helpers. No runtime or workflow change
was made during this closeout. Architecture SVG, editable report HTML and a
rendered/visually checked five-page PDF draft are prepared. Owner reflection,
identity, actual cost information, manual QA confirmation and final submission
review remain. See [the working plan, since reopened](../docs/simplification-plan.md)
and [report draft](../docs/report.html). No import/rebuild/publishing is required
for these documentation edits. Earlier evidence below remains dated history.

# Session handoff — 2026-12-07

This is a dated observation. The combined runner is now deployed, native-qualified
and owner-resumed on `factory-isolated`, project `software-factory`, deployment
`532e4ce3-3e53-4955-a556-166f4e5407f8`.

- n8n, runner and model gateway are healthy. The separate executor service was
  removed; Docker jobs are managed inside the runner.
- Runner HTTP health is 200, admission enabled, empty unheld slot. The owner republished all
  four workflows. Scheduled executions `1885`–`1892` succeeded, two per workflow.
  Readback found no active n8n executions and a free global guard at `1892`.
  The earlier `1239` failure record is retained.
- Eight quota slots are available and empty. Three historical attempts remain
  released; twenty-one job records are proven stopped. No ordinary task has run
  on the refactored deployment. The Approved issue queue was empty at readback.
- The owner remounted the original workspace backing file after reboot. Exact
  ledger history/inode checks and all eight kernel quota probes preceded the
  device-number receipt rebind. History was preserved; no filesystem was formatted.
- Package qualification and resume passed. Installed Python modules match the
  isolated-tested modules semantically; five files had formatting-only updates.
- Source changes remain uncommitted. The owner completed workflow publishing; task approval and merge
  remain owner actions. No workflow reimport is needed for this runtime-only change.

Start with [adoption and recovery details](../docs/adopt-combined-runner.md),
[architecture](../docs/architecture.md) and [checks/evidence](runner-consolidation.json).
Do not repeat provisioning or automatically reset a held guard. Device-number
coupling after remount remains part of the next recovery simplification.

## Previous handoff — historical 2026-12-04 snapshot

The following record describes the earlier separate-executor deployment. Its
published-workflow status is historical and does not override the current snapshot.

This is a dated observation, not a live health dashboard. Start future work with
[operations](../docs/operations.md) and `manage.py status` / `manage.py inspect`.
Fresh installation instructions are [Compose setup](../docs/compose-setup.md).

## Last verified operational state

- Repository: `MBroholm/software-factory`; dedicated rootless context
  `factory-isolated`; project `software-factory`; n8n <http://localhost:5678>.
- Deployment: `532e4ce3-3e53-4955-a556-166f4e5407f8`.
- Policy-discovery runtime rebuilt and native-qualified for the current package
  and boot. Its authenticated policy endpoint matched the installed config.
- Owner imported the updated Reserve into its existing bound workflow.
  Resume succeeded; all four services were healthy, with an empty unheld slot.
- Final read-only n8n check: Refine, Reserve, Collect and Track were all published
  and active; the runner was unpaused. No further publishing step is outstanding
  in this snapshot. The saved setup status string still says workflows inactive
  because publishing is manual; the live n8n readback above is authoritative.

## Implemented and adopted this session

- [PR #28](https://github.com/MBroholm/software-factory/pull/28): enforce private
  settings-volume root permissions; separate the installed host `losetup` probe
  from mandatory offline task regression.
- [PR #31](https://github.com/MBroholm/software-factory/pull/31): explicit owner
  preview/early expiry command with exact stopped/returned ownership checks.
- [PR #32](https://github.com/MBroholm/software-factory/pull/32): automatic released
  container cleanup and seven-day bundle/log retention. Live receipts confirmed
  six released task containers removed automatically. Recent bundles/logs
  (158.8 MiB at that observation) remained; seven-day expiry was tested using
  synthetic clocks/stores, not by aging operational data or forcing deletion.
- [PR #33](https://github.com/MBroholm/software-factory/pull/33): Reserve discovers
  the current runner policy at reservation time. Its one-time adoption import
  is complete; future runtime-only rebuilds need no workflow reimport.

The runtime-only update sequence is: finish work, unpublish and check guard/slot,
pause, `docker compose up -d --build` on `factory-isolated`, qualify, verify/apply
resume, then owner publishing. Credentials, settings and histories persist.
Routine automatic cleanup needs no maintenance commands or shutdown.

## Task evidence and limits

[Issue #29](https://github.com/MBroholm/software-factory/issues/29) completed
refinement/approval/coding/verification and produced [PR #30](https://github.com/MBroholm/software-factory/pull/30),
which the owner merged. Track applied Done. It also retained Flagged after deleting
existing product tests, and GitHub's issue remained open; neither is a failed
handoff. Missing product tests remain explicit and require owner QA.

Issue #26 retained its original pre-fix baseline on retry and returned Stuck.
The successful new issue used current main. Do not automatically rebase old
attempts, replay failed executions, reset guards, reapprove tasks or count
synthetic probes as genuine factory tasks.

The latest implementation regression runs passed all sixteen offline groups;
policy discovery also passed authentication, malformed-response, mapping-stability
and immutable/stale-reservation checks. Native boundary, agent and agent-boundary
probes passed, returned their quota slots and kept admission paused until explicit
owner resume. These checks do not establish unsupervised reliability.

Compact history, Git candidates, native evidence, images and n8n history remain
outside bulk-payload retention and can still grow. There is no backup/restore or
migration from retired installations. Historical plans/evidence are not commands
or authorization to delete current deployment resources.

The owner clean-install trial (T084) is complete. Other unchecked lifecycle and
isolation acceptance items in [the feature task list](../specs/004-advanced-agent-foundations/tasks.md)
remain open; the clean trial does not close those broader criteria.

## First product task after consolidation — 2026-12-07

Issue #36 produced [PR #37](https://github.com/MBroholm/software-factory/pull/37),
merged by the owner at 15:30:54 UTC. Read-only GitHub verification confirmed
merged status and head `0471ab2c40007bb2fe5f6e104fb2156260f43151`, the exact
independently verified candidate. All sixteen factory groups passed; the
verifier did not discover the agent's new product tests. The successful retry
followed a model gateway failure and inspected manual guard recoveries for
database-lock failures. This is a genuine task with owner merge, with supervised
recovery; it does not demonstrate unattended reliability.

Only Collect remains published. Reserve, Refine and Track are unpublished.
Issue #36 remains open with Your QA because Track is off. The database-lock
handling remains unfixed. Full incident and recovery details are in
[the issue #36 evidence](issue-36-model-and-collection-failure.json).

## Database contention maintenance — adopted 2026-12-08

The ten-second SQLite wait and JSON busy response passed real contention
regressions, including preservation of an uncertain write without redispatch.
Final offline checks passed all sixteen groups (418 passing events; one
product-test discovery skip). Model failures now report agent exit/memory status
before attempting to parse the result JSON. History hashing still grows with
retained data; this change adds bounded contention tolerance.

The owner imported all four mapped workflows. Readback verified their original
IDs, sixty-second runner request budgets and unpublished state. After reboot,
the owner remounted the original backing file. All eight empty quota slots had
unchanged inodes/subvolume IDs but new device numbers. Each limit was proven
again with EDQUOT before refreshing only its device receipt; the original
receipts and full repair audit were retained. Ledger identity was unchanged.
The first refused qualification launch has a retained not-started proof.

Current-boot native qualification passed verifier boundaries, a real model edit
and agent network denial; all three probe workspaces were returned. Binding,
resume plan and owner-authorized resume passed. Final readback: HTTP 200 healthy
idle runner, free guard, no active n8n executions and eight empty quota slots.
All four workflows remain unpublished, awaiting owner publishing. Issue #36's
merged PR can then be tracked to Done. No ordinary issue approval or merge was
performed by maintenance. Source/evidence edits remain local and uncommitted.
See [the fix evidence](database-contention-fix.json).

## Supported reboot recovery — 2026-12-08

`manage.py recover` now provides a read-only plan; explicit `--apply` checks
quiescence, restores only the existing mount if missing, checks original empty
subvolumes, and refreshes only changed device receipts after real EDQUOT probes.
It retains original receipts in an audit and restarts the stack paused. Existing
qualification/resume checks and manual workflow publishing remain separate.

All sixteen offline groups passed with nine initial recovery tests; the final
ten recovery tests also passed separately. The isolated pre-provisioned pool
passed native eight-slot device recovery, real EDQUOT checks and a repeated
no-op. Its original provisioning was unchanged. The privileged missing-mount
invocation is covered by a fixed-command regression; the owner mounted the test
filesystem manually. Operational storage was not unmounted or artificially
modified for this test.

The operational command passed its plan and unchanged-storage paused restart.
Existing qualification matched the current package/boot, so resume succeeded
without an additional model request. Final readback: healthy HTTP 200 runner,
empty unheld slot, free guard, no active n8n executions, eight empty quota slots
and all four workflows unpublished. GitHub readback confirmed issue #36 Done.
Owner may publish all four without reimport. This increment's source and evidence
remain uncommitted locally. See
[the recovery evidence](reboot-recovery-command.json).

## Shared task snapshots — adopted 2026-12-08

The runner's 216-line duplicate task snapshot implementation is removed. Runner
preparation, Git candidate capture and stage execution now import
`factory.executor.task_files`; its implementation is unchanged. Old/new archive
bytes and receipts matched, including cross-import under umask 077. All sixteen
offline groups passed (428 passing check events, one product-test discovery skip).
A separate networkless image passed CHOWN-only nested-file capture, shared imports
and absence of the deleted module. The first graph-test run found a test-helper
import path omission; its correction passed the full rerun.

`docs/state-records.md` inventories approval, task, job, verification, publication,
capability, quota and ownership records. Existing database formats/history are
retained. The owner unpublished all workflows before package adoption. Installed
module hashes and shared imports matched validated source; the deleted module
was absent. Qualification passed verifier boundaries, a real model edit and agent
network denial; all three workspaces were returned. Resume plan/apply passed.
Final readback: HTTP 200 healthy idle runner, free guard, no active n8n executions,
eight empty quota slots and all four workflows unpublished. Owner may republish
all four without reimport. This increment's source/evidence remain uncommitted
locally. See [the evidence](shared-task-snapshots.json).

## Issue #38 — tracking recovered to Done

Issue #38 produced PR #39, merged at 09:56:52 UTC on 2026-12-08. Read-only GitHub
and runner checks confirmed merged head `6acdc03683341b3d547127884a7db32683884aa1`
matches the verified/pushed result and its attempt is released. Reserve execution
`2590` failed on repository event page 4 before candidate selection and retained
the shared guard. No upstream status or transport exception type was retained.
Later Track polls therefore skipped work and the issue stayed Your QA.

After stopped/effect inspection, the owner unpublished all workflows, cleared
only the inspected guard's busy field, and imported updated Reserve into its
original workflow. Readback verified gate code and the complete connection graph;
the editor omitted only the Code mode's verified default. No execution replay or
coding retry occurred. Original execution evidence and unknown read receipt remain.

The deployed broker retries a fresh GET once on network/server failure, never a
write or cached receipt. Reserve skips event discovery without eligible Approved
work; orphan Building and complete approval history for actual candidates remain.
All sixteen regression groups passed (432 passing events, one product-test skip),
as did four image-owned retry tests. Installed source hashes matched. Native
qualification passed verifier boundaries, a real model edit and agent network
denial; all three workspaces were returned. Resume plan/apply passed. Final
readback: healthy HTTP 200 idle runner, free guard, no active n8n executions,
eight empty quota slots and all workflows unpublished. The owner then published
all four. Fresh Reserve execution `2774` completed via Check approved queue →
No work without reading repository events. Track `2776` completed successfully
and GitHub readback confirmed #38 Done. Later polls `2778`–`2781` succeeded; the
latest observed guard belonged to actively running Reserve `2782`, not the old
failed execution. Runner reconciliation found no unresolved writes/jobs. No task
retry or execution replay occurred. Source/evidence edits remain uncommitted locally.
See [the incident evidence](issue-38-tracking-blocked.json).

## Product verification audit — adopted, awaiting owner publishing

The audit found that the earlier generic verifier discovered only Python product
tests, while Scrabble uses `product/game.test.mjs`. The old default test warning
patterns omitted that file, which issue #38 modified. Historical reports/labels
remain unchanged and must not be described as having run the game tests.

The installed update discovers named `.test.js`, `.test.cjs` and `.test.mjs`
product tests, normalizes Node JUnit into existing event JSON and includes
existing JavaScript test edits/deletions in Flagged patterns. Python and Node
both run when present. Optional no-tests skip applies only when neither exists;
empty, skipped, failing, symlinked or broken-report Node suites cannot certify
success. No dependency, service or workflow JSON was added.

All sixteen local groups passed with 444 passing events and no skips. A separate
immutable offline verifier at UID 2000, with no network, credentials, socket or
capabilities, passed all 444 including six named game tests. A copied game with
only letter A's value changed failed two game tests/product group while all
factory groups passed; its test file was unchanged. Image-owned policy checks
flagged existing test edits/deletions. These are fixtures, not extra genuine runs.

Adoption found old Refine execution `2959` holding the global guard after read-
only discovery failed. Owner unpublished all workflows and cleared only busy
after stopped/effect inspection. No replay or task retry occurred. The update
was installed; active policy and protected verifier hashes matched tested source.
Qualification passed verifier boundaries, a real model edit and agent network
denial; all three workspaces were returned.

Automatic approval review initially rejected the resume command, classifying
resume as enabling admission without explicit owner authorization. The rejected
command did not execute. The owner then explicitly authorized resume checks and
runner admission while keeping workflows unpublished; plan and apply passed.
Final readback: HTTP 200 healthy idle runner, empty unheld slot, free guard, no
active n8n executions, eight empty quota slots and all four workflows unpublished.
Owner may publish all four without reimport. Source/evidence remain uncommitted;
commit before another ordinary build. Historical runs are not retrospectively
reverified. See [the evidence](node-product-verification.json).
