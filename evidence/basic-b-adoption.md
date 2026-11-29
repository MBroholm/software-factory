# Basic B adoption preparation

Prepared against US4 commit `ff14865` plus the validation-tooling working changes identified
in `basic-b-results.json`. This is a review record, not approval or evidence of deployment.

## Source artifact fingerprints

| Inactive source artifact | SHA-256 |
| --- | --- |
| `factory/workflows/refine.json` | `a68f9d0c160c816e6cc04a3367af01ec6d2382f3b23a1b37a7180a5b2a2a8aa0` |
| `factory/workflows/reserve.json` | `ed8ad287ef70ef1def944a52530ec79afe087810f80941aeaad1e6e845bdcf59` |
| `factory/workflows/track.json` | `77d3bc2b59a3805716eea2f5203b37d8adbaf975d58016786329e64a7e312650` |
| `factory/workflows/collect.json` | `abd0dd6cf78118491bdaf064e5d2f5d625b1dbe0614022e785c9903ce43e84f1` |

## Owner review and gates

- Pending: owner PR review of all four JSON fingerprints and Basic B permission expansion.
- Pending: owner-provisioned dedicated Ubuntu account/user manager, private runner bind/network,
  separate API/worker secrets and owner-selected model/auth. No provisioning performed here.
- Passed on the isolated host: real Codex smoke through owner merge and the elapsed descendant deadline (T042).
- T041 passed with scheduled fake HTTP, outage and redaction fixtures, scratch backup/restore,
  and separate Ubuntu runner restart and duplicate-dispatch tests. Review the recorded test limits.
- Pending: verify production workflow concurrency=1 and 60-second schedules in the instance.
- Pending: pause/drain Basic A; inspect and manually reconcile every manual Building task and
  owner-started process. An idle workflow guard does not establish stopped execution.
- Pending: owner manually imports this matching four-artifact revision after review, reads back
  fingerprints/mapping deltas, then explicitly enables schedules. No operational import observed.
- Pending: genuine approved owner-authored task through automated PR and owner acceptance.

## Permission and mapping review

Runner receives its own GitHub credential for scoped repository reads/push; orchestrator uses
separate saved GitHub, model and runner bearer credential references. Agent-reported checks
remain attributed. No merge permission or advanced isolation/verification is introduced.
See `docs/permissions.md`, `docs/operations.md` and `docs/manual-coding.md` for exact boundaries.

Private mapping records belong under ignored `factory/local/`; do not publish credential IDs,
instance exports or secrets. `factory/local/basic-b-test/manifest.json` currently describes only
synthetic offline loopback copies, with exact node deltas and `live_isolation_verified=false`.
It is not an operational mapping or import receipt. Record actual private mapping location and
source/imported fingerprints after owner action; keep those fields pending until observed.

Rollback requires pause/drain and stopped/effect reconciliation. Preserve the current ledger,
worktrees, manifests and unresolved intents; never restore an old ledger to forget a live attempt.

## Observed operational cutover

The owner configured the dedicated operational account and credentials, paused
Basic A, and manually imported the four inactive artifacts mapped at `70beef6`.
Readback verified the code, node mappings, connections, schedules and production
concurrency of one. The editor omitted some workflow settings; the owner restored
those settings before staggered activation. The four Basic B schedules were then
verified active; Basic A remained inactive. See [operational run evidence](basic-b-real-run.md)
for the credential denial and recovery in the first run, and the subsequent
run through owner merge and Done. The rollback details stay in the local NAS log.

## Operational import receipt

The source SHA-256 values in the preparation table match the four versioned
workflow files at `70beef6`. The private mapping manifest and retained import
files independently agree on the following mapped package fingerprints.

| Imported package file | Mapped SHA-256 |
| --- | --- |
| `refine.json` | `0d85d8faa3c8dc628169b00f2d05fa381e67ce74a77869a6b1499cfaa7757e6e` |
| `reserve.json` | `a7c3399da18e2a21536b399ff9d8b3f9c81503a6936c620b6efadaa20128f1d1` |
| `track.json` | `ad3acccd10107f411ed3724c78a3f5161cdde14883e508a471c6f7e415158d1d` |
| `collect.json` | `bb06f23a7b6af7bd38c461a82376536f9dcd18bdade986b399debe98cc0fa8c5` |

The owner manually imported the reviewed package. At readback, all three
Basic A workflows and all four Basic B workflows were inactive. After the
owner restored timezone and execution retention settings, the readback showed
matching code, mappings, schedules, connections and settings. Production
concurrency was one. There were no pending, running or waiting executions, no
Building issues, and the runner passed preflight with an empty slot. Activation
and subsequent successful trigger executions are recorded in the operational
run evidence. [Operational run evidence](basic-b-real-run.md)

The editor normalized the import. The hashes above identify the mapped files
presented for import. A bytewise hash of the normalized n8n export and the
active version IDs were unavailable in the retained receipt. The retained
records for this cutover are `factory/local/archive/basic-b-operational-70beef6/manifest.json`
and the operational cutover entries in `factory/local/nas-basic-b-changes.md`.
Separate stopped-process proof for any pre-cutover owner-started Basic A coding
session and a standalone permission-review receipt were unavailable in those
records.

## Phase 8 workflow import

The owner reported importing the refreshed Phase 8 package. Read-only
operational n8n readback verified that Refine, Reserve, Track, and Collect
were active and that their published graphs matched the saved graphs. The
mapped package and the published workflows agreed on executable code,
connections, schedules, URLs, credential IDs, Data Table mappings, and
the explicitly configured settings. n8n retained editor metadata, runner
credential display names, and additional default settings. All referenced
credentials existed. Basic A remained inactive, concurrency was one, and
there were no new, running, or waiting executions at readback. Runner
deployment was outside this workflow readback.

## Phase 8 runner rollout

The owner drained the operational runner with no attempt or hold, installed
the Phase 8 wheel, and restarted the API service. The owner reported a passing
dependency check and operational preflight. The wheel build reported SHA-256
`c0d43120fb1367595c9e064a92b2fccbd50297b69fc48e3e27607bce1c1af649`.
Read-only NAS process inspection showed the runner started at 13:18:45 UTC.
Operational n8n readback verified that all four workflows were active and
their scheduled executions succeeded on 2026-11-28, with Collect 8120,
Track 8121, Reserve 8122, and Refine 8123. This schedule check adds no
genuine factory task to the run tally.
