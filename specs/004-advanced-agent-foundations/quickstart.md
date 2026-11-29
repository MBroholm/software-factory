# Validation Guide: Advanced Agent Foundations

This is the target validation procedure for implementation. The new files, commands and suites below are planned interfaces and do not exist merely because this design is complete. Run no operational import, provisioning or task from this guide without the applicable owner adoption steps.

## Prerequisites

- Reviewed feature implementation on `004-advanced-agent-foundations`, with full source SHA, locked dependency receipts and exact runner/executor/agent/verifier/gateway image digests.
- Dedicated isolated Linux host/account and explicit Docker context, rootless Engine, Compose v2, delegated cgroup v2 limits and quota-backed task storage. Verify real limit enforcement, not just option acceptance.
- Separate n8n data/control table, test repository/issues and scoped test GitHub credentials held only by the test runner. No ordinary factory task, operational table or volume is a test fixture.
- Private owner configuration, reviewed verification policy, broker bearer, executor bearer, dedicated model configuration/auth and read-only representative migration bundles under ignored `factory/local/advanced-test/`. Real GitHub/model/host writes require the corresponding owner-provisioned designated resources.
- Existing historical tests remain assessed against their source/environment. Do not reset completed tasks or claim old fixture results prove new Docker isolation.

Record actual commands, source/image/policy hashes, host/kernel/Engine/Compose versions, environment identity, failures/interventions and pending checks in `evidence/advanced-foundations.md`. Raw logs/configuration and receipts remain private. Preserve cited receipts outside any rerun-overwritten output directory.

## 1. Local contracts and generated artifacts

From the repository root, using the reviewed runner environment:

```sh
python -m unittest discover -s factory/runner/tests
node factory/tests/advanced/check-contracts.cjs
node factory/tests/advanced/check-workflows.cjs
node factory/tests/check-workflow-mapping.cjs
node factory/tests/check-test-preparation.cjs
for workflow in refine reserve collect track; do
  node "factory/scripts/build-${workflow}.cjs" --check || exit 1
done
```

Expected: legacy approval/question/retry/marker/recovery coverage remains valid; advanced strict contracts reject wrong versions and fake stopped/verification receipts; four exports match generators and remain inactive. Test both mapper targets and private broker/internal-service mapping rejection. Verify no GitHub-token credential references remain in the advanced package. Run whitespace/reference checks without printing secrets.

## 2. Start only the designated isolated deployment

The explicit context and env file below must identify the prepared test host; replace `factory-isolated` only with its reviewed actual context name. Validate resolved configuration privately with `config --quiet`, never dump secrets.

```sh
docker --context factory-isolated compose --env-file factory/local/advanced-test/compose.env -p factory-advanced-test -f factory/compose.yaml -f factory/compose.advanced.yaml -f factory/compose.advanced-test.yaml config --quiet
docker --context factory-isolated compose --env-file factory/local/advanced-test/compose.env -p factory-advanced-test -f factory/compose.yaml -f factory/compose.advanced.yaml -f factory/compose.advanced-test.yaml up -d --wait
docker --context factory-isolated compose --env-file factory/local/advanced-test/compose.env -p factory-advanced-test -f factory/compose.yaml -f factory/compose.advanced.yaml -f factory/compose.advanced-test.yaml exec -T runner python -m factory_runner preflight --config /run/factory/config.toml
```

Expected: startup never imports operational workflows or resumes a paused ledger. Recovery reads remain available while admission is denied. Verify deployment and volume IDs, daemon rootless/cgroup/quota support, separate destinations, restrictive secret mounts, no job socket/host mounts, executor-only Engine access and no n8n GitHub token. Follow [lifecycle](contracts/lifecycle.md) for admission and migration gates.

## 3. Independent verification fixtures

```sh
node factory/tests/advanced/check-verification.cjs
```

This suite uses local fake transports and designated disposable files only. Verify:

| Scenario | Expected outcome |
|---|---|
| Qualifying change, required positive-count tests pass | Exact candidate can proceed; runner records actual tests |
| No change, empty commit, fabricated agent tests | Stuck, no successful review handoff |
| Failed/missing/no-test/all-skipped/expired required suite | Stuck with exact reason and retained partial evidence |
| Enough passed tests plus an approved skip | May pass only with reconciled counts and stable allowed skip ID |
| Enough passes plus an unapproved skip; discovery meets minimum but passes do not | Verification fails |
| Invalid count totals or unknown skip IDs | Verification incomplete; no successful review handoff |
| Interrupted/oversized/digest-conflicting/cross-attempt artifact transfer | Rejected or staged only; no premature job start or import |
| Supervisor death/OOM without its receipt | Exact executor recovery proof permits failure/cancellation handling only; missing descendant proof holds |
| Agent edits policy or trusted harness path | Override rejected; trusted policy unchanged |
| Source changes during/after checks | Passing evidence invalidated; no stale push |
| Existing tests modified/deleted/renamed/type-changed, or `.github/` changed | Issue Flagged; PR warning; ordinary state preserved |
| Unknown flag, push or PR acknowledgement | Hold and exact reconciliation; no blind replay/duplicate PR |
| Question, scoped answer continuation, cancellation | Existing authorization/state behavior preserved; no inferred pass |

Inspect actual runner-owned candidate/test receipts and rendered PR/failure text against [verification](contracts/verification.md) and [data model](data-model.md). A suite's own success line cannot substitute for review of the security-specific outcomes.

## 4. Real Docker isolation and lifecycle acceptance

Use only the prepared isolated Docker context and synthetic fixtures:

```sh
node factory/tests/advanced/run-isolated.cjs --context factory-isolated --env factory/local/advanced-test/acceptance.env --suite isolation
node factory/tests/advanced/run-isolated.cjs --context factory-isolated --env factory/local/advanced-test/acceptance.env --suite lifecycle
node factory/tests/advanced/run-isolated.cjs --context factory-isolated --env factory/local/advanced-test/acceptance.env --suite deadline
node factory/tests/advanced/run-isolated.cjs --context factory-isolated --env factory/local/advanced-test/acceptance.env --suite migration
```

The harness must verify the target identity/resources before any mutation and refuse unknown environments. It must never accept an operational target or use ordinary issues. Model requests use the explicitly approved test account/model; no provider or billing fallback.

- **Isolation:** prove one allowed model interaction and task edit; exercise every forbidden destination/file/privilege probe in [execution](contracts/execution.md) for both agent and tests. Verify routes, filtering, IPv6/DNS denial, gateway path/redirect restrictions, job capability expiry, no GitHub tokens and no access to supervisor receipts. Test malicious dependencies/test scripts and resource exhaustion.
- **Lifecycle:** cancel during agent/tests/publication, kill runner/executor, restart daemon, interrupt acknowledgements and test plain Compose down. Verify stopped descendants, retained receipts, no reset deadline, no duplicate launch/publication, and held unknowns. Confirm static services and dynamically created jobs stop on normal down while private data remains.
- **Deadline:** include one actual elapsed full-duration attempt with a background descendant and the API unavailable. Useful execution stops by 1,790 seconds and descendants by 1,800; shortened fake-clock tests supplement rather than replace this observation. Also exercise OOM, supervisor death and clock uncertainty.
- **Migration:** use representative stopped systemd-era configuration, ledger, questions, partial work, failure/effect receipts and run links. Demonstrate explicit path relocation and n8n encryption continuity, exclusive ownership, successful compatible rollback and safe refusal after incompatible advanced effects. Do not write to the original bundles.

For explicit normal teardown after evidence collection:

```sh
docker --context factory-isolated compose --env-file factory/local/advanced-test/compose.env -p factory-advanced-test -f factory/compose.yaml -f factory/compose.advanced.yaml -f factory/compose.advanced-test.yaml down
```

Do not add `-v`. Inspect executor receipts and daemon inventory for all registered jobs; service disappearance alone is not stopped proof. Restart with the same configuration and verify original records and paused/held state.

## 5. Isolated workflow journey and owner adoption

Run the four newly generated workflows only in the freshly verified designated test n8n with separate scoped mappings. Demonstrate broker reads/pagination, refinement, owner approval, reserve, model execution, runner checks, PR publication, Flagged, question/answer, failure and tracking using designated test issues. Record imported hashes and exact mapping deltas. Fake HTTP success and parameter VM evaluation alone do not prove these journeys.

Prepare the review bundle: source/image/policy hashes, four workflow fingerprints, test outcomes, permission custody changes, migration/rollback receipts and unchecked criteria. Owner provisions and reviews credential movement, manually imports the matching operational artifacts, verifies mappings and current readback, and deliberately activates/resumes the coherent set. No command in this planning guide performs that adoption.

After those gates, run one genuine owner-authored approved task through advanced isolation and independent checks. Preserve issue/PR links, exact pushed/verified SHA, actual PR results, review outcome, failures/retries/interventions and environment. Distinguish this run from all synthetic cases. SC-007 and operational acceptance remain pending until this evidence exists.
