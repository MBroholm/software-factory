# Prepare isolated workflow fixtures

Use a new private config based on `factory/config/test.env.example`; retain existing mappings.
Fill all isolated mapping fields, including operational IDs to exclude, separate test role credential IDs,
and separate loopback fixture service ports. The mapper accepts only `factory-guard-test` on
loopback editor 5679. It rewrites GitHub/model/runner HTTP bases to explicit loopback simulators,
leaves all four copies inactive and records source/mapped hashes and exact node deltas privately.
It does not import, execute, provision, or prove live isolation. Verify container identity,
separate storage/table and actual saved credential scope before any later import.

```bash
node factory/tests/check-isolated-preparation.cjs
node factory/tests/check-test-preparation.cjs
node factory/tests/prepare-test-artifacts.cjs --isolated --env factory/local/isolated-fixtures.env
node factory/tests/prepare-test-artifacts.cjs --isolated --env factory/local/isolated-fixtures.env --check
node factory/tests/run-runner-validation.cjs
# Read-only VM checks using a local installed n8n 2.48.8:
node factory/tests/run-runner-validation.cjs --n8n-root /path/to/n8n
# Or existing designated test container over the established SSH alias:
node factory/tests/run-runner-validation.cjs --remote-vm
```

The combined command runs fake-adapter US1–US4 graphs, retained affected policy checks and all
four generators. Native mode explicitly initializes the VM and checks actual core Wait behavior.
Results/hashes are in `factory/local/runner-native/validation.json`. Before scheduled tests,
verify workflow concurrency=1 in the target instance; exported JSON cannot establish that setting.
Missing native installation/access fails native mode and does not select an operational fallback.

## Historical fixtures

Earlier story-specific bridge, schedule and tracking tools preserve the manual
factory's routes and evidence formats. Use the source revision in the relevant
[validation record](../../evidence/index.md) to reproduce those checks. The old
aggregate preparation mode depended on the manual reservation graph.
The [historical guard archive](historical/t008/README.md) also has its own revision requirements.

## Preserve validation evidence

Before rerunning validation, copy any cited receipt from
`factory/local/runner-native/validation.json` to a private archive under
`factory/local/evidence/`. Verify the copy's SHA-256 against its audit record,
retain mode 0600, and record the archive path and hash. Every validation run,
including local-only mode, overwrites the output receipt. The project audit's
historical native receipt is archived at the path recorded in
[the audit record](../../evidence/project-audit.md).

## Paused advanced Compose fixture

Use the locked Python environment for
`factory/tests/advanced/check-compose.py` (configuration only) and
`factory/tests/advanced/probe-compose.py` (native isolated smoke/restart).
The native driver verifies `factory-isolated` resolves to the current user's
rootless socket and cgroup-v2 daemon, uses a fresh UUID-derived test project and
volume, and refuses implicit image pulling. Prepare the five reviewed local
`factory-ROLE:advanced-dev` images and the pinned n8n image first.

All role credentials and ChatGPT auth in this fixture are synthetic. It imports
no workflows and admits no coding/test jobs. The fixture initializes its private
bare candidate store, starts gateway before recording its immutable ID, and
checks all four service identities before cleanup. Test-only health intervals
are shortened; production resource settings are retained. Receipts and synthetic
state stay under ignored `factory/local/advanced-test/compose-probe-*`; plain down
preserves the dedicated n8n volume. This does not substitute for the full isolation,
dynamic-job lifecycle, current-state recovery or genuine-task acceptance suites.

For the fresh Compose deployment, use new private volumes and current Docker state.
Do not require old systemd worktrees, legacy export or retired n8n credential-copy
fixtures. Historical results remain archived. Native dynamic-job shutdown/restart,
current-state recovery and a complete approved task remain acceptance gates.
