# Session handoff — 2026-12-04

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
