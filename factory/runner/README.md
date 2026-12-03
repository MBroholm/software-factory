# Private factory runner

For the current Fedora Compose MVP, use the
[container entry point](#advanced-container-entry-point-paused-development),
[current lifecycle commands](../README.md) and
[real-repository setup guide](../../docs/real-repository-setup.md).
The systemd/unit/worktree setup below describes the retired host runner;
its adoption record is historical. Current completed-task history remains
persistent, but factory backup/restore has been removed.

## Historical host runner

The material below documents the retired systemd runner, not current setup.
Its [adoption record](../../evidence/basic-b-adoption.md) remains historical;
current Compose evidence is in [advanced foundations](../../evidence/advanced-foundations.md).

The orchestrator publishes stopped questions, claims exact unchanged-scope owner answers and starts fresh
continuations with retained work/history. Stopped question publication releases the slot at
confirmed Waiting for you. The runner reconciles named units at API startup and authenticated status reads,
records active cancellation, publishes stopped failures and permits a distinct explicit owner
retry after safe Stuck release. Unknown process/effect state retains the slot. Live workers
retain their original deadline across API restart; interrupted workers are never redispatched.

From the repository root, Python 3.12+:

```bash
python3 -m venv factory/local/runner-venv
factory/local/runner-venv/bin/pip install --require-hashes -r factory/runner/requirements.lock
factory/local/runner-venv/bin/pip install --no-deps --no-build-isolation ./factory/runner
factory/local/runner-venv/bin/python -m unittest discover -s factory/runner/tests
node factory/tests/check-attempt-protocol.cjs
node factory/tests/check-questions.cjs
node factory/tests/check-runner-workflows.cjs
node factory/scripts/build-reserve.cjs --check
node factory/scripts/build-collect.cjs --check
node factory/scripts/build-track.cjs --check
```

The dependency lock includes the tested build backend. It was resolved/tested on Python 3.15;
The [historical integrated validation](../../evidence/basic-b-validation.md) records the isolated Ubuntu/Codex and deadline tests. Lock
regeneration uses pip-tools 7.7.0 with `--allow-unsafe --all-build-deps --strip-extras --generate-hashes`.
The name `--allow-unsafe` is pip-tools' switch to include setuptools in the hash lock.

Copy `config.example.toml` outside the checkout, set mode 0600 and replace every owner placeholder.
The API model configuration identifier selects exactly one private configured model; neither
HTTP clients nor prompts can override it. Point Git's owner-provisioned executable credential
helper at the separate runner credential, never a URL token. Keep state directories 0700 and
credentials 0600. No GitHub credential or runner bearer is passed to Codex. A same-account
agent is not adversarial isolation. The account, model auth, helper, user manager/linger, private
bridge/firewall and service installation are owner-managed. Use the [upgrade and rollback guide](../../docs/operations.md#upgrade-an-existing-runner-and-workflow-package) for an existing deployment.

`python -m factory_runner preflight --config /absolute/private/config.toml` is read-only except
initializing the dedicated ledger schema. It checks Ubuntu, private paths, explicit model,
auth availability, CLI options, user manager/linger, reviewed worker policy, designated target
and an empty/reconciled slot for standalone preflight; it never starts work or prints credentials. The API provides authenticated question reads and answer
claims; claim acknowledgement precedes derived Approved. Answers and current issue/source are
independently rechecked before launch and push; a changed/deleted/competing consumed answer holds. `serve` runs reconciliation and deployment preflight, then exposes recovery reads even when
an occupied/held slot blocks new reservations. `worker --attempt UUID` can claim only a committed dispatching attempt once.
Systemd templates are provided for manual review; no install command is executed by this repo.
Workers retain named-unit evidence with `RemainAfterExit=yes`; stopped proof additionally requires
an empty complete cgroup. API reads finalize that proof only for the recorded boot/invocation.
Runtime includes preparation: RuntimeMaxSec 1795 seconds plus stop grace 5 seconds, group kill,
no worker restart.

Map the inactive Refine, Reserve, Collect and Track package using the
[workflow mapping guide](../../docs/workflow-mapping.md). Set the configured model identifier
in the private mapping input. Preserve the shared control table and production concurrency
of one. The independent runner slot has no TTL or reset endpoint. The owner reviews and
manually imports the matching package before activation.

For read-only n8n VM checks, `node factory/tests/check-runner-workflows.cjs --native-fixtures` writes
synthetic contexts under ignored `factory/local/runner-native/`. The separately authorized
`python3 factory/tests/run-runner-native-expressions.py` verifies the designated n8n 2.48.8 test
container and evaluates parameters there, without importing workflows, reading tables or making
HTTP calls. These checks are not full native workflow or real-task evidence.


Local recovery fixtures: `node factory/tests/check-runner-workflows.cjs --recovery`. Python discovery includes
fault, cancellation and restart checks. The actual 30-minute process-tree test is skipped unless
`FACTORY_ISOLATED_DEADLINE_TEST=yes` is explicitly set on the provisioned isolated Ubuntu account.
It launches only a uniquely named deadline-test unit with a sleep descendant. Do not use this
opt-in on an unknown account/manager. Record elapsed results against the exact tested revision.

## Private recovery

Private recovery CLI (with the same absolute `--config`): `pause`, `drain`,
`inspect` and `resume`. Pause blocks new reservations; drain reconciles once
without waiting or abandoning work. Resume requires fully reconciled stopped
ownership. These commands never clear workflow guards or replay unknown effects.
Factory backup/restore commands and automatic schema snapshots are removed.
Normal database/state persistence remains required, including completed task and
publication history used to prevent duplicate work after restarts.

A definitive GitHub credential denial can be reconciled with
`reconcile-rejected-pr --attempt UUID --receipt /private/verified-receipt.json
--owner-record "recorded decision"`. Use it only after pausing schedules and
draining executions. The receipt must come from the failed n8n execution and
contain its execution ID, attempt UUID, journal intent hash, exact HTTP 403
status and GitHub credential-denial message. The runner verifies the stopped
result, unchanged repository branch and SHA, and absence of a PR. It keeps an
audit copy of the denied intent and permits one new collector submission for
that attempt. Use the normal collector and verify release after recovery.

## Advanced container entry point (paused development)

The advanced image uses `python -m factory_runner --advanced` with private
`AdvancedConfig` TOML. It runs the Docker adapter graph and typed GitHub broker;
it does not call host systemd or host Codex. The runner image contains pinned
Node, Git and hash-locked Python dependencies, but no provider authentication.
GitHub orchestrator and Git transport credentials remain separate read-only files.

Implemented commands inside the runner container:

```sh
python -m factory_runner --advanced inspect --config /run/factory/runner.toml
python -m factory_runner --advanced preflight --config /run/factory/runner.toml
python -m factory_runner --advanced pause --config /run/factory/runner.toml
python -m factory_runner --advanced drain --config /run/factory/runner.toml
```

`serve` acquires exclusive controller ownership and starts paused. `health`
checks authenticated process/recovery availability even when admission is closed;
`preflight` independently checks whether the deployment boundary is ready.
`drain` pauses and reconciles; inspect its live/unknown ownership rather than
assuming that a successful command proves all work stopped. Container shutdown
pauses immediately, records cancellation, and bounds controller cleanup. Unknown
jobs/effects remain retained. Legacy CLI behavior remains separate.

The current advanced owner commands are `pause`, `drain`, `inspect`, `preflight`
and explicit `resume`. This deployment starts with fresh state; it has no factory
backup, restore or automatic database snapshot functionality.

Provision one private `ownership_file` outside runner state, shared by every
runner for the deployment. Its exact JSON is `{"version":1,"deployment_id":"UUID",
"nonce":"UUID"}`; both UUIDs must be canonical, and mode must be 0600. The sibling
`.history.json` and `.history.lock` records retain deployment lineage. Preserve
these files with ordinary persistent state: missing or rewound history cannot
silently erase completed attempts/effects. Startup never creates a missing
ownership nonce, and concurrent runners cannot acquire the same lease.

The initial `--deployment-proof` remains an owner record of reviewed package
identity, stopped workers and disabled launch path. It is not a restore command.

`resume --owner-record 'Reviewed deployment'` requires accepted current ownership,
matching runner/policy/workflow identities and the exact executor package with
fresh evidence or its valid owner-qualified current-boot evidence.
Initial acceptance additionally uses `--deployment-proof /private/proof.json`.
It never grants task approval. Rebuilt-image/native checks and owner-reviewed
adoption remain separate gates; archived migration results do not satisfy them.
