# Map factory workflows

There is one workflow format and runner architecture. No mode or generation
variable is required. In current source only Refine uses the existing control
table; Reserve, Collect and Track have runner-owned coordination and no table
references. The owner imported/published all four as one package; saved-version comparison
and fresh scheduled polling passed. Future updates must not mix shared-guard and refinement-only
versions.
All use runner bearer references; Refine also uses Gemini. GitHub tokens belong
only to runner, ChatGPT sign-in only to gateway.

Use the [Compose mapper](compose-setup.md#5-map-and-import) with the saved n8n
IDs in the private `.env`. Initialization stores the runner origin in its mapping
subvolume; no generated `.env` block is needed. Reserve discovers the current
policy from `GET /v2/policy` on the authenticated runner and freezes that value
into each new attempt. Runtime-only rebuilds do not change mapped workflow JSON. Regular pause/resume
unpublishes and restores the recorded versions without remapping or reimport.
Intentional graph or reference changes still need owner review and manual adoption.
Existing attempts and continuations retain their pinned policy; stale reservations
are rejected rather than silently moved to another policy.

```sh
docker compose run --rm map-workflows
docker compose run --rm map-workflows --check
```

Four inactive JSON files and their manifest are written to
`factory/local/mapped/operational/`. Nothing is imported or published. The owner
reviews and manually imports the matching package, verifies saved references,
then deliberately publishes it. Missing settings are reported together before
writing output. The manifest contains hashes/reference changes, never secrets.

The container command combines owner IDs with runtime settings automatically.
The lower-level Node mapper can also use an explicitly complete synthetic
fixture environment for offline development; owner setup should use Compose.

`--workflow refine|reserve|collect|track` selects one workflow; normal setup maps
all four. Keep generated files private under ignored `factory/local/`.
The reviewed operational source targets `MBroholm/software-factory`, owner
202449424. Another repository requires matching source, policy and identities.

## Isolated tests

Tests use the same factory format with separate resources. Copy
`factory/config/test.env.example` to a private fixture environment and fill its
explicit test identity, table, credential IDs and destinations. Fixture mapping
rejects operational tables/credentials, public destinations and the operational
repository. JSON generation alone does not certify live isolation.

```sh
node factory/tests/prepare-test-artifacts.cjs --isolated --env factory/local/test.env
node factory/tests/prepare-test-artifacts.cjs --isolated --env factory/local/test.env --check
```

Inactive copies are under `factory/local/mapped/test/`. Verify live identity,
storage and destinations before native tests. See [owner setup](real-repository-setup.md).
