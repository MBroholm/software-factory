# Validation Guide: Advanced Agent Foundations

> **Fresh deployment scope:** No retired server state or old n8n volume is required.
> Follow the current task plan and the owner scope correction below. Earlier
> dated migration/probe notes are archived observations, not active prerequisites.


This is the target validation procedure for implementation. The new files, commands and suites below are planned interfaces and do not exist merely because this design is complete. Run no operational import, provisioning or task from this guide without the applicable owner adoption steps.

## Prerequisites

- Reviewed feature implementation on `004-advanced-agent-foundations`, with full source SHA, locked dependency receipts and exact runner/executor/agent/verifier/gateway image digests.
- Dedicated isolated Linux host/account and explicit Docker context, rootless Engine, Compose v2, delegated cgroup v2 limits and quota-backed task storage. Verify real limit enforcement, not just option acceptance.
- Separate n8n data/control table, test repository/issues and scoped test GitHub credentials held only by the test runner. No ordinary factory task, operational table or volume is a test fixture.
- Private owner configuration, reviewed verification policy, broker bearer, executor bearer, dedicated model configuration/auth and current-format recovery bundles under ignored `factory/local/advanced-test/`. Real GitHub/model/host writes require the corresponding owner-provisioned designated resources.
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

Expected: startup never imports operational workflows or resumes a paused ledger. Recovery reads remain available while admission is denied. Verify deployment and volume IDs, daemon rootless/cgroup/quota support, separate destinations, restrictive secret mounts, no job socket/host mounts, executor-only Engine access and no n8n GitHub token. Follow [lifecycle](contracts/lifecycle.md) for admission and recovery gates.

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

For the US1 collector parameter checks, use the locked Python environment and the
designated local `factory-isolated` rootless daemon with the pinned n8n image:

```sh
python factory/tests/advanced/prepare-native-fixtures.py
python factory/tests/advanced/check-native-expressions.py
```

These checks evaluate synthetic contexts with n8n 2.48.8's VM in disposable,
network-disabled containers. They start no editor, import no workflows, and use
no credentials. They do not establish the real execution isolation or native
four-workflow journey required by the later acceptance sections.

The executor registry/API component checkpoint uses disposable private state
and a fake Engine, with no socket or task-code execution:

```sh
node factory/tests/advanced/check-executor.cjs --python /path/to/locked-venv/bin/python
```

This checks ownership, concurrent starts, deadline preservation, lost
acknowledgements, artifact restaging, stopped snapshots and API authentication.
It does not complete the real Docker profile or isolation checkpoint.

The real Unix transport can be checked with metadata-only requests on the
previously prepared `factory-isolated` daemon and pinned Python image:

```sh
python factory/tests/advanced/probe-engine.py
```

This checks the explicit socket, API version, rootless/cgroup identity and image
digest naming. It never creates, starts, stops or pulls a container, and does
not establish launch-profile, storage-quota or supervisor readiness.

The gateway component checks use synthetic authentication and a fake upstream:

```sh
node factory/tests/advanced/check-gateway.cjs --python /path/to/locked-venv/bin/python
python factory/tests/advanced/probe-implemented-gateway.py
```

The second command runs the pinned CLI through a disposable local gateway and
synthetic response. Add `--live` only for an authorized bounded request using
the existing ChatGPT sign-in. Provider authentication stays in the trusted
gateway process; the fresh child home receives only a job capability. These
compatibility checks do not establish container isolation or tool execution.

The broker contract checkpoint uses a fake GitHub transport and injected test
source/effect policy. It does not enable a broker endpoint or move credentials:

```sh
node factory/tests/advanced/check-broker.cjs --python /path/to/locked-venv/bin/python
```

It checks role/target/operation rejection, explicit pagination, durable intent,
exact receipts, unknown writes, and owner-answer continuation guards. The real
source/effect authorizer and four-workflow custody integration are implemented
(T036–T038); native isolated journey and operational custody adoption remain pending.

## 4. Real Docker isolation and lifecycle acceptance

The harness currently implements target verification and the reviewed probe
inventory. Its execution driver is pending; it refuses execution and cannot
report an isolation/lifecycle pass. Check its refusal boundary locally without
contacting Docker:

```sh
node factory/tests/advanced/check-isolated-boundary.cjs
```

Use only the prepared isolated Docker context and synthetic fixtures:

```sh
node factory/tests/advanced/run-isolated.cjs --context factory-isolated --env factory/local/advanced-test/acceptance.env --suite isolation
node factory/tests/advanced/run-isolated.cjs --context factory-isolated --env factory/local/advanced-test/acceptance.env --suite lifecycle
node factory/tests/advanced/run-isolated.cjs --context factory-isolated --env factory/local/advanced-test/acceptance.env --suite deadline
```

The harness must verify the target identity/resources before any mutation and refuse unknown environments. It must never accept an operational target or use ordinary issues. Model requests use the explicitly approved test account/model; no provider or billing fallback.

- **Isolation:** prove one allowed model interaction and task edit; exercise every forbidden destination/file/privilege probe in [execution](contracts/execution.md) for both agent and tests. Verify routes, filtering, IPv6/DNS denial, gateway path/redirect restrictions, job capability expiry, no GitHub tokens and no access to supervisor receipts. Test malicious dependencies/test scripts and resource exhaustion.
- **Lifecycle:** cancel during agent/tests/publication, kill runner/executor, restart daemon, interrupt acknowledgements and test plain Compose down. Verify stopped descendants, retained receipts, no reset deadline, no duplicate launch/publication, and held unknowns. Confirm static services and dynamically created jobs stop on normal down while private data remains.
- **Deadline:** include one actual elapsed full-duration attempt with a background descendant and the API unavailable. Useful execution stops by 1,790 seconds and descendants by 1,800; shortened fake-clock tests supplement rather than replace this observation. Also exercise OOM, supervisor death and clock uncertainty.
- **Retained-state safety:** stop/restart the fresh Docker deployment and verify current/completed history and exclusive ownership without duplicate work. Refuse missing, incompatible or rewound state. Factory backup/restore is out of scope.

For explicit normal teardown after evidence collection:

```sh
docker --context factory-isolated compose --env-file factory/local/advanced-test/compose.env -p factory-advanced-test -f factory/compose.yaml -f factory/compose.advanced.yaml -f factory/compose.advanced-test.yaml down
```

Do not add `-v`. Inspect executor receipts and daemon inventory for all registered jobs; service disappearance alone is not stopped proof. Restart with the same configuration and verify original records and paused/held state.

## 5. Isolated workflow journey and owner adoption

Run the four newly generated workflows only in the freshly verified designated test n8n with separate scoped mappings. Demonstrate broker reads/pagination, refinement, owner approval, reserve, model execution, runner checks, PR publication, Flagged, question/answer, failure and tracking using designated test issues. Record imported hashes and exact mapping deltas. Fake HTTP success and parameter VM evaluation alone do not prove these journeys.

Prepare the review bundle: source/image/policy hashes, four workflow fingerprints, test outcomes, permission custody changes, current-state recovery receipts and unchecked criteria. Owner provisions and reviews credential movement, manually imports the matching operational artifacts, verifies mappings and current readback, and deliberately activates/resumes the coherent set. No command in this planning guide performs that adoption.

After those gates, run one genuine owner-authored approved task through advanced isolation and independent checks. Preserve issue/PR links, exact pushed/verified SHA, actual PR results, review outcome, failures/retries/interventions and environment. Distinguish this run from all synthetic cases. SC-007 and operational acceptance remain pending until this evidence exists.

### Short supervisor component fixtures

Run `node factory/tests/advanced/check-executor.cjs --python /path/to/locked/python`
for fake-Engine contracts and pure supervisor policy checks. On the verified
Fedora rootless `factory-isolated` target, run
`/path/to/locked/python factory/tests/advanced/probe-supervisor.py`. The latter
creates six short synthetic verifier containers using the pinned Python image,
checks exact generated IDs and labels before cleanup, and saves private receipts
under ignored `factory/local/advanced-test/supervisor-probe-<uuid>/`. It requires
the image locally and never pulls or changes the default context.

This is component evidence for UID/capability separation, protected receipts,
background descendants, output bounds, a three-second deadline, supervisor
SIGKILL and refusal of expired context. The fixture uses bounded Docker logging
and receipt printing; production profiles use logging `none` without receipt
printing. The trusted observer reads host proc/cgroup-v2; deployed executor
mounting and startup validation remain to be integrated. Missing kernel evidence
retains ownership. These fixtures do not satisfy the full elapsed deadline, OOM,
quota, agent networking, lifecycle or genuine-run acceptance gates.

### Synthetic agent network component probe

Build the test-only image on the designated daemon:

```sh
docker --context factory-isolated build --pull=false -t factory-network-fixture:t031 -f factory/tests/advanced/fixtures/network/Dockerfile factory/containers
/path/to/locked/python factory/tests/advanced/probe-network.py
```

The pinned Python base is required locally. The test image installs nftables
from Debian repositories; its exact resulting image ID and source hashes are
recorded per run. It is a fixture, not the reviewed production agent image.
The probe rejects stale baked supervisor/filter source, creates a credential-free
fake gateway and an internal job network through the real network adapter,
then runs the actual supervisor and synthetic payload. It verifies the allowed
port and rejects the fake gateway's second listening port, DNS, host bridge,
loopback and IPv6 loopback probes. It checks removal of NET_ADMIN from both
process identities. Private receipts go under ignored
`factory/local/advanced-test/network-probe-<uuid>/`. Containers and the job
network are removed by exact ID plus deployment label. The gateway uses the
isolated daemon's infrastructure bridge and makes no upstream requests.

This component check does not replace T040's full cross-job/control-service,
public egress, resource exhaustion and lifecycle matrix. Production image and
service wiring are implemented in subsequent tasks.

### Offline job and control image builds

Prepare a **new** explicit context using the reviewed CLI artifacts. No host
authentication, home, checkout or Git metadata is copied. `--fetch` permits
Python dependency acquisition using the existing requirements hash lock; omit
it once the wheel cache is complete. OS assets have exact versions and SHA-256
in `factory/containers/os-packages.lock` and `os-artifacts.json`.

```sh
python factory/containers/prepare-image-context.py --fetch --output /tmp/factory-image-context --codex-bin /path/to/0.172.0-x86_64-unknown-linux-musl/bin
python factory/containers/fetch-image-packages.py --context-dir /tmp/factory-image-context
for role in agent verifier executor gateway; do
  docker --context factory-isolated build --network=none --pull=false -f /tmp/factory-image-context/$role.Dockerfile -t factory-$role:advanced-dev /tmp/factory-image-context
done
python factory/tests/advanced/check-images.py
python factory/tests/advanced/probe-network.py --image factory-agent:advanced-dev
python factory/tests/advanced/probe-network.py --image factory-agent:advanced-dev --launcher
```

The base images must already be present. Context preparation verifies the three
CLI binary checksums and writes an inventory manifest; final package/image
identities are recorded in `versions.json`. Native launcher mode intentionally
returns a synthetic HTTP 400 and verifies exactly one gpt-6.1-sol/low gateway
request with the synthetic job capability. It makes no inference request.

Gateway starts with private read-only TOML/authentication/registry mounts.
Executor starts from private read-only JSON, separate writable state/storage/
capability mounts, and trusted read-only daemon/proc/cgroup mounts. The latter
provide control-plane authority and are never job mounts. The native executor
check uses a synthetic session marker, network-none, no jobs, host cgroup view
and SELinux label disabling for those read-only kernel mounts; this is a
component-test delta, not operational acceptance. Health checks distinguish
liveness from readiness; executor admission cannot open from configuration
alone. T039 must supply deployment preflight. Full lifecycle/shutdown, runner
construction and real quota acceptance remain pending.

### Runner dispatch/recovery component checkpoint

`AdvancedRunner` in `factory_runner.worker` now constructs the protected policy,
DockerCodex/StageExecution client, verification, quick asynchronous dispatch,
DockerServices recovery and advanced API graph. It starts paused, holds an
exclusive private controller lock and requires independently supplied readiness.
GitHub source and Git transport adapters now default to separate scoped runner
roles with independent source/effect authorization. Service entry-point and
deployment readiness wiring remain pending. Calling the legacy host Codex
interface through the advanced adapter is refused.

Run focused graph checks with the locked Python:

```sh
python -m unittest discover -s factory/runner/tests -p test_docker_recovery.py -v
python -m unittest discover -s factory/runner/tests -p test_advanced_executor_journey.py -v
python -m unittest discover -s factory/runner/tests -p test_broker_transport.py -v
```

These use synthetic GitHub/Engine transports and disposable Git stores. Restart
recovery gathers every durable job reference and never dispatches a replacement.
Missing proofs retain ownership; late proofs append stop recovery while retaining
Stuck/question outcomes and effect holds. A stopped namespace never reconstructs
success. Verifier outputs now carry context-bound supervisor timing/exit/log
receipts; identical snapshots cannot acquire changed receipts on replay.

T036's optional typed broker API supports authenticated POST operations and GET
receipt readback, with fixed role/repository and bounded fixed-TLS transport.
New writes pause with admission, and source/effect authorization defaults denied.
The production runner graph now constructs the broker and independent policy;
generated workflows use the typed broker route with only the runner bearer.
This source change does not import workflows or move operational credentials.
Native isolated end-to-end execution and owner adoption remain pending.

Executor preflight accepts only current, package/boot-bound, complete positive
probe evidence from a private owner-only file (`preflight_file`). Missing, expired
or mismatched evidence closes admission while recovery health remains available.
No positive host evidence is generated by configuration or unit tests. The
Runner readiness now compares the authenticated executor package against the
independently loaded policy, exact image digests, suite commands, limits and all
four workflow hashes. It uses no host systemd or host Codex checks. The trusted
native probe producer and positive host acceptance remain open under T039.

If the owner-provisioned quota pool is unavailable, inspect the laptop filesystem
before preparing isolated resources:

```sh
sudo btrfs qgroup show /home
```

This command only reads status. Do not enable quotas across the shared home
filesystem as an incidental test setup change. A prepared pool must provide the
private `.deployment.json` slot manifest expected by `factory/executor/storage.py`,
real enforced limits, matching device/inode identities and sufficient host reserve.
Kernel quota acceptance requires actual EDQUOT from the protected bounded probe;
a mount type, declared limit or configuration receipt alone is insufficient.

## Paused Compose packaging checkpoint

The owner authorized paused packaging before the remaining native isolation gate.
T044–T045 are implemented; T039–T041 and real dynamic-job lifecycle/migration
acceptance remain open. The operational base `factory/compose.yaml` is unchanged.

```sh
python factory/tests/advanced/check-compose.py
python factory/tests/advanced/probe-compose.py
```

Use the locked Python environment. The first command checks actual operational
and isolated merges without an Engine connection. The second requires prepared
reviewed images on `factory-isolated` and creates a fresh synthetic paused test
project. It checks startup/down/restart, retained runner history and executor
shutdown observations. All service containers are stopped/removed afterward;
private state, receipts and the separately named n8n volume remain retained.
No coding jobs, workflow imports or real upstream credentials are used.

The next host prerequisite has a read-only planning tool:

```sh
python3 factory/scripts/provision-test-quota.py --owner broholm --deployment 2b21b576-0dde-45ce-8c37-544a327432c3
```

Its explicit owner-run `--apply` mode requires sudo. It creates a new 2 GiB
loop-backed btrfs filesystem below `/var/lib/factory-isolated-quota-<deployment>`,
eight independently limited 64 MiB job slots and private provisioning receipts.
It enables quotas only on that new filesystem, labels only its own mount for
SELinux, and changes no shared-home quotas, fstab or service. It refuses existing
paths and retains partial preparation for inspection. Apply has not been run by
the agent. The mount is not persisted across reboot; a changed/missing filesystem
identity must be revalidated. Provisioning alone is not EDQUOT or isolation proof;
admission stays disabled until the trusted native probes pass.

## Owner-provisioned quota/native component checkpoint

The owner applied the dedicated test filesystem provisioner successfully. The
protected bounded helper returned EDQUOT below 64 MiB. The native job driver now
supports these fixed standalone synthetic cases on that explicit deployment:

```sh
python factory/tests/advanced/probe-quota-job.py --case boundary --storage-root /absolute/provisioned/workspaces
python factory/tests/advanced/probe-quota-job.py --case oom --storage-root /absolute/provisioned/workspaces
python factory/tests/advanced/probe-quota-job.py --case shutdown --storage-root /absolute/provisioned/workspaces
python factory/tests/advanced/probe-quota-job.py --case agent --live --storage-root /absolute/provisioned/workspaces
```

Use the locked Python. Each run consumes one fresh provisioned slot and retains
its workspace plus immutable artifacts/events; it does not recycle or overwrite
slots. The native component fixtures support explicit test-only slot retirement after
immutable output and protected receipts are retained. The successful approved
task and earlier attempts retain their own workspaces. Avoid unnecessary reruns;
never delete an unresolved workspace or recycle its slot. `--live` uses existing ChatGPT sign-in only
in a temporary trusted gateway, removes its authentication copy afterward, and
never gives provider credentials to the job. The fixed synthetic agent writes one
fixture file; it is not an ordinary factory issue or a genuine approved task.

These drivers use explicit fixture-only admission in a trusted network-none
controller, not the production admission API. Boundary, OOM, shutdown, exact model
edit and stopped-capability denial passed. Whole-suite network canaries, daemon
interruption with work in flight, production probe aggregation and copied-state
migration remain pending. The legacy `run-isolated.cjs` full-suite driver is still
incomplete; these component receipts do not make it an acceptance pass.

Daemon session markers are now version 2: bootstrap captures the actual Unix
socket peer PID/start ticks/command and boot ID, then hashes that identity.
Executor rechecks the kernel process through `/host/proc`; random session strings
or stale markers after a daemon restart are refused. `probe-daemon-restart.py`
checks the empty designated rootless daemon and requires explicit `--restart` for
its bounded restart test. That empty-daemon identity test passed; it does not
substitute for interrupted live-job recovery.

Live broker/workflow journeys next require two distinct repository-scoped GitHub
role files. Follow `factory/tests/advanced/credentials.md`; never send token values
through chat or reuse the broad GitHub CLI OAuth token for both roles.


## Native merge tracking and additional interruption probes

The fixed approved isolated issue #4 completed seven independent tests and PR #5
was merged by the owner. Its source branch may be deleted after merge; the trusted
tracking planner uses the retained PR and exact verified SHA, not a live branch.
`track-approved-task.py` uses persisted broker request UUIDs, validates the owner's
merged PR and performs only Your QA → Done on this one test issue. It does not
merge, approve, run coding or process ordinary tasks.

The following component drivers still do not constitute full-suite acceptance:

```sh
python factory/tests/advanced/probe-network.py --image factory-agent:advanced-dev
python factory/tests/advanced/probe-live-daemon-restart.py
# Explicit isolated-daemon mutation; refuses any pre-existing container:
python factory/tests/advanced/probe-live-daemon-restart.py --restart
```

The network fixture uses actual credential-free gateway/control/peer canaries
with trusted positive controls. It preserves the exact agent+gateway-only job
network; no operational services or host firewall are changed. Its control-plane
endpoints are stand-ins, not live operational APIs. The live restart driver
verifies the actual rootless socket peer belongs to the exact user docker.service,
then launches one bounded synthetic supervisor with a child. It proves old-session
refusal, no job restart/new launch and no deadline reset. It deliberately retains
uncertain registry ownership and the stopped test container for forward recovery;
that hold must not be deleted merely to make admission pass. It never uses the
default/rootful daemon or changes ordinary task history.


## Fixed standalone isolation batches

`run-isolated.cjs` now supports a private JSON batch configuration. Planning is
read-only; execution requires `--run`. Use the locked Python explicitly:

```sh
export FACTORY_TEST_PYTHON=/tmp/factory-advanced-venv/bin/python
node factory/tests/advanced/run-isolated.cjs --standalone-config /absolute/private/batch.json
node factory/tests/advanced/run-isolated.cjs --standalone-config /absolute/private/batch.json --run
```

The owner-only, nonsymlink JSON file has exactly these fields (replace the daemon
ID and paths with independently verified designated values):

```json
{
  "version": 1,
  "context": "factory-isolated",
  "deployment_id": "2b21b576-0dde-45ce-8c37-544a327432c3",
  "daemon_id": "verified-isolated-daemon-id",
  "storage_root": "/absolute/owner-provisioned/workspaces",
  "cases": ["boundary", "clock", "network"],
  "reuse_full_deadline": null
}
```

Fixed cases: network, clock, boundary, oom, shutdown, controller-loss,
supervisor-death, agent, output, background, deadline, daemon-restart and
full-deadline. An agent case additionally requires explicit `--live-model`;
provider credentials remain confined to the temporary trusted gateway.
Daemon-restart refuses any pre-existing container and retains uncertain test
ownership. Do not remove held fixtures to force it to run.

Each driver independently rechecks resource identity before mutation. The batch
also checks the actual isolated daemon and pinned images. It stops on the first
failed execution or uncertain retirement, retains private logs and never retries
a launch. Quota-backed component jobs return their exact original slot only
after immutable output and protected receipts are retained; approved task and
unresolved workspaces are not recycled. Arbitrary commands/URLs are unsupported.

`full-deadline` requires `reuse_full_deadline` pointing to an existing owner-only
`evidence.json` with matching current supervisor source/base image, an actual
1785–1790 second receipt and independent termination evidence. Shortened clocks
never qualify. If source changes invalidate it, use the separate explicit
`probe-supervisor.py --long-deadline` driver. Valid unchanged elapsed evidence is
not repeated just because other fixtures changed.

Partial batch receipts explicitly list selected/unrun probes and remain
`full_isolation_tested=false`, `admission_opened=false`. They cannot substitute
for the production readiness producer or full lifecycle/migration acceptance.
The original shared-service CLI mode still refuses unfinished full acceptance.


## Readiness producer packaging checkpoint

`factory/tests/advanced/probe-readiness-producer.py` runs the trusted producer in
an isolated, network-disabled container with synthetic input documents and
admission fixed off. It verifies private service locking, raw-artifact tamper
rejection, stale-input rejection and zero job launches. It proves packaging and
fail-closed aggregation, not native isolation or task-admission readiness.

The executor now supports `--readiness-plan` (read-only metadata) and
`--refresh-readiness` (exclusive maintenance). See `docs/operations.md` for the
protected input protocol. Full real native issuer integration remains pending;
do not manually turn fixture assertions into production proof receipts.


## Real verifier receipt issuer checkpoint

The fixed native component driver can exercise real issuance and the owner-only
collector CLI against the same stopped execution:

```sh
python factory/tests/advanced/probe-quota-job.py \
  --case http-boundary --issue-native-receipts \
  --storage-root /absolute/owner-provisioned/workspaces
```

This produces six verifier-backed checks from actual observed native results,
then reads them through the production collector CLI with zero additional job
launches. The fixture still has explicit private-controller admission; no ordinary
runner API or factory task is enabled. Missing agent checks prevent sealing and
readiness publication. Artifacts, source/inspection/quota/kernel provenance and
collection history stay private and are preserved through component slot return.
The generic batch remains partial acceptance, not a production probe campaign.


The remaining native agent issuers can be exercised separately with
`probe-quota-job.py --case agent --live --issue-native-receipts` and
`--case agent-boundary --issue-native-receipts`, each with the explicitly
provisioned `--storage-root`. The network case uses synthetic gateway credentials
and no upstream request. The model case uses only existing ChatGPT sign-in.

The combined fixed campaign is:

```sh
python factory/tests/advanced/probe-native-campaign.py --live \
  --storage-root /absolute/provisioned/workspaces
```

It requires one free owner-provisioned slot, returns only proven-stopped native
slots between stages, and retains failed allocations without retry. It checks all
nine facts under one unchanged dual-profile test package and validates the sealed
evidence with ordinary admission still disabled. It does not replace full T040
acceptance or approve an operational policy. The first combined run stopped on a
quota-preparation timeout before model container creation; its held allocation
must remain intact. See operations.md for the owner-only fresh-slot addition.


Agent-stage resource/loss fixtures accept `probe-quota-job.py --stage agent` for
fixed boundary, OOM, shutdown, controller-loss and supervisor-death cases only.
They use synthetic gateway authentication and never call a model. The closed
batch aliases agent-oom, agent-shutdown, agent-controller-loss and
agent-supervisor-death run those stage-specific probes and return only proven
stopped slots. Native capability expiry/revocation is independently checked by
`python factory/tests/advanced/probe-capability-expiry.py` using network-none and
synthetic authentication. The last restart case uses
`probe-live-daemon-restart.py --restart --stage agent` and requires an empty
dedicated daemon; do not delete an earlier held test to satisfy that condition
without owner disposition. Historical verifier-only restart evidence is not a
substitute for the prepared agent-stage case.


### Current lifecycle component rehearsal

```sh
FACTORY_TEST_PYTHON=/absolute/locked/venv/bin/python node factory/tests/advanced/run-isolated.cjs --paused-compose
```

This mode creates a fresh paused four-service project, verifies retained fenced
history across two start/down cycles, then removes only its scoped containers and
networks. It retains current state and the separate fresh n8n volume. It does not
import workflows or run ordinary tasks. Dynamic-job down/restart and current-state
recovery still require combined native acceptance; smoke checks do not substitute
for T050–T051.

### Owner scope correction: fresh deployment

This section supersedes earlier migration-related prerequisites and status notes
in this evolving validation log. The previous server and its backup are gone.
Retired systemd state, old worktrees, legacy export/rollback, stopped old n8n volume
copy and old credential/encryption migration are out of scope. Their earlier
receipts remain historical only. The removed `--migration-image` driver is not an
active command. Use fresh private storage and ordinary persistent task/effect history. Factory backup/restore is removed.
Remaining acceptance focuses on sign-in/model access, fresh Compose lifecycle,
bounded task execution, a complete isolated workflow journey and owner adoption.
