# Validation Guide: Factory Project Audit

## Prerequisites

From the repository root, use the Node.js runtime required by the current tools and Python 3.12 or newer with the runner installed for affected runner tests. Use a disposable checkout or worktree for local generated files. Prepare private, synthetic mapping inputs using the configuration examples and fixture checks. Use distinct test and operational identifiers, an inert private-network runner address for operational mapping, and loopback fixture addresses for isolated mapping.

## Verify tracked artifacts

```sh
git diff --check
for workflow in refine reserve track collect; do
  node "factory/scripts/build-${workflow}.cjs" --check || exit 1
done
node factory/tests/check-workflow-mapping.cjs
```

Run `node factory/tests/check-isolated-preparation.cjs` and `node factory/tests/check-test-preparation.cjs` for isolated mapping and both CLI targets. If affected, also run the existing workflow regression suites and `python -m unittest discover -s factory/runner/tests` from the repository root using the runner environment. Compare generated workflow execution settings, connections, and transitions for behavior-preserving renames.

## Verify both mapper paths after implementation

```sh
node factory/scripts/map-workflows.cjs --env factory/local/audit-operational.env
node factory/scripts/map-workflows.cjs --env factory/local/audit-operational.env --check
node factory/tests/prepare-test-artifacts.cjs --isolated --env factory/local/audit-test.env
node factory/tests/prepare-test-artifacts.cjs --isolated --env factory/local/audit-test.env --check
node factory/scripts/map-workflows.cjs --env factory/local/audit-operational.env --workflow collect
node factory/scripts/map-workflows.cjs --env factory/local/audit-operational.env --workflow collect --check
```

Verify four inactive copies and a full manifest in each current target directory. Verify the operational selected-workflow manifest, source and output hashes, restricted local permissions, and separation of both targets. In the disposable checkout, make one copy stale and separately leave a copy only under its old path. Check that verification fails without rewriting either copy. Check that the operational mapper rejects test input for the current workflow set and the isolated preparer rejects operational mappings. See the [mapper contract](contracts/workflow-mapping.md).

## Verify documentation and evidence

1. Review tracked areas with `git ls-files` and search names and content for stage terms with `git ls-files | rg -i 'basic[ _-]?[ab]'` and `git grep -inE 'basic[ _-]?[ab]([^[:alnum:]]|$)'`. Match each remaining finding to its rationale in the audit record, including legacy form variants discovered during inventory.
2. Follow current setup, architecture, permissions, review, operations, and recovery links from the README. Verify commands and paths, including generated files, against supported tooling. Compare the reference scan with the baseline and fix references broken by the cleanup.
3. Follow at least five real-run records to their issues and PRs. Compare outcomes, interventions, revisions, and environments with recorded evidence.
4. If workflow execution validation is needed, verify the designated isolated instance, storage, control tables, destinations, and scoped credentials before running affected scenarios. For operational adoption, record the owner's review, matching manual import and readback when available.
5. Record verified outcomes and pending checks or owner actions using the [audit record model](data-model.md).
