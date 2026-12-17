# Issue #56 reboot recovery — 2026-12-17

> Subsequent completion: the owner merged PR #69 and #56 reached Done. See
> [the completion record](../issue-56-completion-20261217.json). Open-PR and
> unpublished-workflow statements below describe the earlier recovery snapshot.

Status: recovered and verified. Issue #56 is in Your QA with PR #69 open. The
reconciler fix is deployed; current-boot native qualification and normal resume
succeeded. Runner is healthy and resumed with an empty unheld slot. All four
workflows remain unpublished, pending the owner restarting polling in n8n.

The owner authorized targeted recovery and completion of the existing task's PR
publication in this session. Keep the existing result and candidate; no fresh
approval, task rerun or merge is authorized by this recovery.

## Observed state

- All four bound workflows are unpublished; no active n8n executions; global
  refinement guard is free.
- Runner and model gateway are stopped. Runner admission is retained as paused.
- Attempt `d84b8507-83f2-5112-8249-c4654c2071de`, generation 23, owns issue #56's
  slot with hold `Docker reconciliation: exact ownership/termination unresolved`.
- The terminal successful result records 632 passing independent checks and
  pushed candidate `228d05b7913ff04260067e3665dacb8f6588528b`.
- Both original job containers remain present and exited with code zero. Registry
  inspection records all 77 jobs stopped, no pending jobs or orphan fingerprints,
  but uncertain deployment inventory. Fresh complete ownership/stop reconciliation
  is still required; an empty live-container listing alone is insufficient.
- The pending PR effect has original broker request
  `8b1c3106-6086-50f3-a8e9-8e7893479635`. Its last retained receipt is
  `definitive_failure`, upstream HTTP 403. No issue-56 PR was found by readback.
  Later inspection established that this was a **local broker authorization
  rejection before transport dispatch**, not a GitHub HTTP response: the rejected
  receipt has no `completed_at` field, matching the installed broker's local
  `Forbidden` branch. No broker authorization existed for the request. The
  underlying readiness failure at that earlier time remains unproven. Current
  runner-token readback succeeds,
  with repository push/admin permissions and unexhausted core API quota.
- Ledger history matches its fence, with no pending fence write. Recorded and
  current ledger identity match (device 56, inode 6111960); ownership content
  matches. Docker daemon ID persists, but the kernel boot/session changed.
- `/var/lib/software-factory/workspaces` is unmounted. The original 2 GiB image
  `/var/lib/software-factory/filesystem.img` is present. `sudo -n true` confirms
  that the owner must enter a password to mount it.

Private pre-recovery SQLite backups and ownership receipts were retained under
the settings volume's `archives/issue-56-reboot-20261217T135405Z`. No history,
container, workspace or volume was deleted.

## Reconciler fix

The reconciler previously returned immediately for every terminal result with a
stopped proof, even if a later Docker hold existed. It now re-observes the original
jobs when a held terminal result is encountered. Existing proof comparison and
the restricted hold-clear predicate remain in force. It cannot change a successful
candidate/result, clear an unrelated unknown-effect hold or replace missing proof.

`test_docker_recovery`: 11 tests passed in the existing runner image, with no
network, read-only source/root filesystem and a temporary tmpfs. Added regression
coverage checks failed readback retains the hold, matching readback preserves the
terminal result and clears the Docker hold, and unknown-effect holds remain held.
Host test invocation could not load `jsonschema`; the container invocation passed.

## Completed supervised recovery

The owner mounted the original image. Writable loop-backed btrfs identity and all
eight original empty quota slots were verified. The deployment workspace directory
was empty; no task workspace deletion was needed.

A one-time maintenance container acquired the deployment ownership lease and
checked all 77 registered jobs had immutable stopped proofs with no held output.
All 36 retained deployment containers matched known registrations and stopped
state. Both original #56 container IDs, labels, generation, completion times,
exit codes and OOM state matched the retained proofs. No ordinary runner was
serving, no workflows were published and no n8n writers were active. The original
approval/source and the exact missing PR plan were independently checked.

After recording `owner_terminal_publication_recovery` and the complete observed
inventory in the fenced ledger, the maintenance process reconciled only the
exact Docker hold. It continued original request
`8b1c3106-6086-50f3-a8e9-8e7893479635` once, with its original body/effect identity,
a fresh authorization and an intent recorded before dispatch. The previous
local refusal receipt remains in history. Normal trusted broker policy authorized
the PR, result comment and Building → Your QA transition. Every write received
a confirmed receipt and independent readback. The normal release validator then
released generation 23. The original successful result is byte-for-byte unchanged
as canonical JSON. No approval or merge was granted.

- [PR #69](https://github.com/MBroholm/software-factory/pull/69), open for owner
  review, head `228d05b7913ff04260067e3665dacb8f6588528b`.
- [Result comment](https://github.com/MBroholm/software-factory/issues/56#issuecomment-7808366127).
- Issue #56: Your QA. Slot: empty/unheld. All task effects confirmed.

The standard `recover` plan then passed. `recover --apply` verified EDQUOT and
refreshed eight device-only quota receipts, retaining audit
`.remount-rebind-a81e72a88f5d4e1db84fd0cdc2043164.json`. Ledger identity required
no reacceptance and history was unchanged by ledger recovery. The existing stack
restarted paused and ordinary pause recorded the currently unpublished set.

Recovery/lifecycle regressions passed: **23 tests** in a network-disabled,
read-only-source container. Normal Compose rebuild/start completed successfully
with the reconciler fix. No workflow graph was edited or imported.

Private recovery script hashes (scripts retained with the pre-recovery archive):

- `issue56-maintenance.py`: `1c09ce84e5e02796ee99208d306da61e99d15b5b5b4514a3e9606903812091fb`
- `issue56-maintenance-launch.py`: `5f059137d1268335dc6d13ddd1bf2884e80ed37626925f516827a6769eb5469f`

## Final checks and owner adoption

- [x] Original issue #56 result preserved; candidate and PR head match.
- [x] Normal effect receipts and release validator confirmed generation 23 release.
- [x] Eight original quota slots verified and device receipts refreshed.
- [x] Recovery and lifecycle regressions: 23 passing tests.
- [x] Installed reconciler hash matches tested source:
  `be5b32460e59a375ff59b256eb126496f8d37ed7e98445f5884b146da3b5e696`.
- [x] Native `boundary`, `agent` and `agent-boundary` stages passed for the new
  package and current boot; immutable probe outputs were returned normally.
- [x] Resume preview passed; normal explicit resume apply completed with no
  published targets, matching the active set captured after manual unpublication.
- [x] Final authenticated runner health: HTTP 200, healthy. Runner admission
  resumed; empty/unheld slot, no unreleased attempts, no unresolved task effects
  or broker writes, reconciled inventory with no pending jobs.
- [x] All four workflows unpublished, no active n8n executions, free guard.
- [ ] Owner manually publishes the four existing reviewed workflows in n8n to
  restart scheduled polling.
- [ ] Owner reviews and decides whether to merge PR #69.

[Final readback](../issue-56-reboot-recovery-20261217.json) records the observed
state. Existing histories, issue/PR links, credentials, workflow definitions and
quota limits are retained. The changes affect the reconciler and its recovery
regressions; this entry and the operations guide describe the recovery limits.

The reconciler fix alone does not resolve cross-boot storage/session state or
definitively rejected publication effects. The supervised actions above were
required for this run; this is not evidence of automatic outage recovery. The
underlying readiness condition behind the original pre-dispatch refusal remains
unproven. No new scheduled polls are claimed while workflows are unpublished.
