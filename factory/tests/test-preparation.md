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
