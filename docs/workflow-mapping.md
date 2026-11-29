# Map workflow packages locally

Use Node.js 20.12 or newer and run these commands from the repository root.
The mappers read explicit dotenv files, write inactive copies, and make no network calls.
Keep the input files, mapped copies and manifests private under ignored `factory/local/`.

## Operational package

Copy `factory/config/operational.env.example` to `factory/local/operational.env`.
Set `FACTORY_TARGET=operational`, the shared control table ID, saved n8n credential
IDs, the private IPv4 HTTP runner origin with port, and the runner's allowlisted
model configuration name. Keep credential values in their respective stores.

```sh
node factory/scripts/map-workflows.cjs --env factory/local/operational.env
node factory/scripts/map-workflows.cjs --env factory/local/operational.env --check
```

Use `factory/local/mapped/operational/` for the four JSON files and `manifest.json`.
The manifest records source and mapped SHA-256 hashes and mapping changes.
For inspection, `--workflow collect` selects that workflow and its own manifest.
Generate and verify the full package for owner review and manual import. Compare
the saved and published workflow against the matching review and mapping,
including credential IDs, shared table, runner address, connections and settings.
See the [upgrade procedure](operations.md#upgrade-an-existing-runner-and-workflow-package).

## Isolated fixture package

Copy `factory/config/test.env.example` to a private test file. Use
`FACTORY_TARGET=test`, distinct test credentials and control table, and dedicated
loopback fixture origins. Follow the [test preparation guide](../factory/tests/test-preparation.md).

```sh
node factory/tests/prepare-test-artifacts.cjs --isolated --env factory/local/isolated-fixtures.env
node factory/tests/prepare-test-artifacts.cjs --isolated --env factory/local/isolated-fixtures.env --check
```

The four inactive copies and their offline manifest are in `factory/local/mapped/test/`.
Verify live instance identity, storage, table, credentials and destinations before
any native test. The fixture manifest reports `live_isolation_verified: false`.

## Existing local copies

Regenerate and verify the matching target in its current directory before using a
bundle. Copies under `factory/local/mapped/operational/basic-b/` and
`factory/local/basic-b-test/` are superseded. Keep any needed for private provenance.
The owner can remove unused old copies after verifying the replacement.
