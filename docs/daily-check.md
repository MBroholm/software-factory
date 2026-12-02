# Daily health checklist

Use this checklist for the prepared Fedora Compose MVP. The current target is
`MBroholm/software-factory-test`, not an operational project repository.

1. From the repository root, run `python3 factory/scripts/compose-test.py status`.
   Services should be healthy. Open n8n at <http://localhost:5680>.
2. Run `python3 factory/scripts/compose-test.py inspect`. Correlate any occupied
   slot with its issue, immutable attempt and executor jobs. Startup is paused;
   a healthy process does not mean task admission is enabled.
3. Before deliberate resume, check the shared `global` control row and recent
   reserve/collect/track executions. A held guard needs the
   [reviewed recovery procedure](operations.md#5-reset-and-resume-deliberately).
   Never clear it automatically or retry a failed write.
4. Review the current repository, approved task scope and verification policy.
   The demo policy is specific to `bounds.py` in the test repository; review new
   policy/credentials/workflow mappings before using another repository or scope.
5. For a reviewed, qualified deployment, resume with
   `python3 factory/scripts/compose-test.py resume --owner-record 'Reviewed deployment'`.
   Then deliberately activate the three mapped workflows in n8n. Resume does not
   grant task approval or activate workflows. Specification capture remains manual.
6. Review Waiting for you, Stuck, Building and Your QA issues. Compare the exact
   PR/head, approved scope, independent verification and agent-reported checks.
   The owner decides merges. Tracking should move the verified merged PR to Done.
7. Routine outputs return quota slots after immutable download/acknowledgement.
   For retained stopped workspaces, pause and use
   `python3 factory/scripts/recycle-test.py`; live/unknown/held jobs are refused.
   For a changed package/configuration or host boot, deactivate workflows, confirm
   a free guard and paused empty unheld slot, then run
   `python3 factory/scripts/qualify-test.py`. This makes a real model probe.
8. Pause task admission with `python3 factory/scripts/compose-test.py pause`.
   For shutdown use `python3 factory/scripts/compose-test.py stop`; restart with
   `python3 factory/scripts/compose-test.py up`. State and service identities are
   retained, and startup remains paused. Do not use volume deletion or pruning
   as shutdown. Keep failures and interventions private and record their outcome.

Full instructions: [current operation](operations.md#current-fedora-compose-mvp)
and [source/setup commands](../factory/README.md).
