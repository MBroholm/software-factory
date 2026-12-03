# Daily health checklist

The operational Fedora deployment targets `MBroholm/software-factory`, with n8n
at <http://localhost:5678>. The separate isolated deployment targets
`MBroholm/software-factory-test` at <http://localhost:5680>. Keep their pointers,
credentials, tables, workflows and evidence separate.

1. Run `python3 factory/scripts/compose-operational.py status` and `inspect`.
   Correlate any occupied slot with its exact issue, attempt and executor jobs.
   A healthy service does not mean admission is enabled; startup is paused.
2. Inspect the singleton global control row and recent Refine/Reserve/Collect/Track
   executions. A held guard needs [state-specific recovery](real-repository-setup.md#recovery-by-observed-state).
   Preserve diagnostic context; never replay a failed write or reset busy automatically.
3. Review the current repository main revision, approved scope, immutable verifier
   and policy. The utility policy is task-specific. After a merge, prepare/review
   the new baseline before resuming further coding; do not broaden policy silently.
4. After owner review, run `python3 factory/scripts/resume-operational.py` to
   inspect the plan; `--apply --owner-record 'Reviewed deployment'` is explicit
   owner resume. Changed mappings require matching reviewed owner import first.
   Deliberately activate the four operational workflows in n8n. Resume itself
   does not activate workflows or grant task approval.
5. Review Ready for approval, Waiting for you, Stuck, Building and Your QA issues.
   Check exact PR/head, approved scope, independent verification and agent checks.
   The owner grants initial approval/retries and decides merges. Track should
   move a verified merged result to Done.
6. Outputs return quota slots only after immutable download/acknowledgement.
   Use `recycle-operational.py` for retained validated stopped workspaces. With
   network hardening installed, job bridges retire after acknowledgement; foreign
   endpoints or uncertain writes remain for reconciliation. Never use global prune.
7. A changed execution package or host boot requires qualification with the runner
   paused, workflows inactive, guard free and slot empty/unheld. Use
   `qualify-operational.py`; this includes a real model probe. Preserve original
   proof timestamps. Do not rerun an unchanged qualified package just due to age.
8. Pause with `compose-operational.py pause`; stop with `stop`; restart with `up`.
   State, outputs and histories remain retained. Do not delete volumes as shutdown.
   Restart remains paused. Workflow activation and approval remain owner actions.

For the isolated deployment, use `compose-test.py`, `qualify-test.py` and
`recycle-test.py` with its separate mapped resources. Its earlier MVP used manual
specification capture. Full instructions: [operations](operations.md) and
[real-repository setup/recovery](real-repository-setup.md).
