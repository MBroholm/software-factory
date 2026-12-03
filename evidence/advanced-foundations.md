> **Current scope — owner correction:** The retired server and discarded backup
> are not deployment inputs. Legacy import/export, old-worktree conversion and
> old n8n credential/volume migration were removed from the active plan and code.
> Historical migration results below are retained as an archive; they are not
> current acceptance requirements. Current work targets fresh Compose startup,
> authentication/model access, bounded execution, shutdown/restart, current-state
> recovery and one complete approved task. Source changes require rebuilt-image
> and affected native validation; no operational adoption is claimed.

# Advanced foundations implementation evidence

Status: incomplete. Advanced admission and operational adoption are not enabled.

## Baseline and review isolation

- Date: 2026-11-29.
- Implementation branch: `004-advanced-agent-foundations` (already present and verified before edits).
- Baseline revision: `85be352a9f8b135dd6da2417e917a165167c957c`.
- Initial working tree: clean.
- Existing manual runs: [issue 1 / PR 5](https://github.com/MBroholm/software-factory/pull/5)
  and [issue 9 / PR 10](https://github.com/MBroholm/software-factory/pull/10).
- Existing automated runs: [issue 13 / PR 14](https://github.com/MBroholm/software-factory/pull/14),
  [issue 15 / PR 16](https://github.com/MBroholm/software-factory/pull/16),
  [issue 19 / PR 20](https://github.com/MBroholm/software-factory/pull/20).
  [Original evidence](basic-b-real-run.md) and [index](index.md) remain unchanged.

Local characterization uses disposable temporary SQLite/files and fake transports only.
Intended integration resources are a separately designated rootless Docker context,
`factory-advanced-test` project, private `factory/local/advanced-test/` receipts,
separate n8n storage/control tables and an explicitly designated test repository.
These names describe the intended boundary, not provisioned or verified resources.

## Setup observations

The existing hash-locked `factory/runner/requirements.lock` was installed unchanged
into `/tmp/factory-advanced-venv` with uv. Its interpreter is Python 3.12.14;
the shell's default Python is 3.15.2. Node is 24.19.0 and Codex CLI is 0.172.0.
`codex exec --help` confirms `--ignore-user-config`, `--ignore-rules`,
`--ephemeral`, `--config`, `--model`, `--sandbox`, `--output-schema`, and
`--output-last-message`. Help/version probes do not establish gateway/account compatibility.
The CLI emitted a read-only PATH-alias warning; no model request was made.

Read-only Docker inspection required elevated access after sandbox socket denial.
Client/server are 29.10.0; cgroup v2 uses the systemd driver. Security options
report seccomp and cgroup namespaces, **without rootless**. This daemon is not
accepted as the advanced isolated target. No containers, networks or volumes were changed.
An existing Ubuntu 24.04 image digest was observed, but it is not a tested Python/Node
advanced image and does not satisfy the base-image pin gate.

## Pending gates

- T003: approved isolated rootless host/context, reviewed exact base-image pins and
  bounded pinned CLI/model gateway transport compatibility remain unproven.
- Foundation checkpoint, US1 verification, US2 actual isolation/deadlines, US3
  lifecycle/migration, and combined workflow journeys have not run.
- Owner reviews the final permission/image/policy/four-workflow bundle before cutover.
- Owner provisions scoped secrets and proves old-runner exclusion; manually imports
  the matching reviewed operational workflows and deliberately activates/resumes.
- A genuine owner-authored explicitly approved advanced task and its PR/review outcome
  remain required. Synthetic checks do not count as that run.
- Owner retains approval and merge authority. No operational import, activation,
  credential movement, service installation or merge has been performed.

## Local setup validation

Completed tasks: T001, T002 and T004. T003 remains unchecked; the Phase 2
prerequisite is not satisfied. The task plan explicitly requires all setup work
before foundation work, so implementation stops at that boundary pending the
missing target/model configuration and tested image/transport pins.

- `/tmp/factory-advanced-venv/bin/python -m unittest discover -s factory/runner/tests -p test_advanced_compatibility.py -v`:
  eight tests passed, including the existing v1 tracking and v2 runner-review
  JavaScript fixtures invoked through the characterization entry point.
- Node fixture-support smoke check: passed explicit-target rejection, frozen
  target configuration, temporary fixture cleanup and bounded scripted transport.
  This validates scaffolding only, not Engine/GitHub/model API implementations.
- Both executor and gateway wheels built with the existing pinned setuptools
  84.2.1 under Python 3.12.14 into `/tmp/factory-advanced-wheels/`. No service
  was installed or started. Dependencies match the existing runner declarations;
  the runner lock was not changed.
- Package TOML parsing and existing build-backend import: passed.
- `git diff --check`: passed.
- `.gitignore` already covers Python/Node build products and private runtime
  data. Verified the existing `.dockerignore` and appended nested Python environment
  exclusions; retained its private-state, secret and build-product exclusions.
- No `.specify/extensions.yml` exists; no pre/post implementation hooks registered.

These checks used the baseline revision plus the uncommitted setup files; they
are not evidence for the later security, verification or operational gates.

## Fedora development target and server retirement — 2026-11-29

The owner chose local Fedora development followed by a fresh reviewed server
Compose deployment. Owner-provided terminal readbacks establish retirement of
both NAS runner accounts/homes, runner services and Codex binaries, the four
factory containers and volumes, two factory networks and two scoped UFW rules.
The owner explicitly declined backup retention. The known checkout and temporary
backup/helper directories were identified and removal instructed; no final path
readback is recorded here. Python venv support was uninstalled with residual
package configuration reported, and bubblewrap was absent. Factory credentials
still require owner revocation confirmation. These are owner terminal observations,
not a new automated server audit. Historical genuine-run evidence remains valid.

The original live NAS migration source and its backup must no longer be assumed
available. Later migration tests need representative synthetic/copy fixtures;
fresh server deployment will not establish preservation of deleted local history.
No advanced operational adoption or genuine advanced run has occurred.

Local host preparation performed with explicit command approval:

- Fedora Linux 45, UID 1000, subordinate UID/GID ranges each contain 65,536 IDs;
  `dockerd-rootless-setuptool.sh check --force`: requirements satisfied.
- `dockerd-rootless-setuptool.sh install --force`: installed and started the
  per-user `docker.service`, enabled for user-session startup. No linger change.
- Installer selected `rootless`; restored prior `default` context afterward.
  Created explicit `factory-isolated` context pointing at the per-user socket.
- `docker --context factory-isolated info`: Engine 29.10.0, rootless, seccomp,
  cgroup namespaces, cgroup v2/systemd, memory/PID/CPU-quota support reported.
  No cpuset support was reported at startup. Enforcement and disk quotas remain
  untested; these checks do not satisfy the isolation acceptance matrix.
- `docker --context factory-isolated compose version`: 5.8.0.
- Empty container inventory on the new daemon. Existing system daemon retained.
- Approved model/account selection and real bounded gateway compatibility remain
  pending. No credentials were copied and no model request was made.

To reverse this local daemon setup after stopping future development jobs, use
`dockerd-rootless-setuptool.sh uninstall`, remove the dedicated CLI contexts as
appropriate, and separately review retained rootless data before deleting it.
The setup installed no factory workload services or workflows.

## Selected coding model — 2026-11-29

Owner selected GPT-6.1-Sol (`gpt-6.1-sol`) with reasoning effort `low` and
ChatGPT sign-in. Installed CLI catalog metadata lists this model and supports
`low` (also its default). `codex login status` reports ChatGPT authentication.
Only nonsecret catalog fields and login status were inspected; no auth contents
were printed or copied. Selection recorded in `factory/containers/versions.json`.

This confirms local metadata/login only, not a successful model call or gateway
compatibility. The advanced gateway must retain provider authentication on the
trusted side and give the task only a job capability. Documented gateways that
forward a client's ChatGPT bearer do not by themselves establish that boundary.
Actual pinned CLI/gateway/account tests remain required before advanced admission.

## Bounded coding-model transport probes — 2026-11-29

Pinned Codex CLI 0.172.0; model `gpt-6.1-sol`; reasoning `low`; existing
ChatGPT sign-in. Probe source: `factory/tests/advanced/probe-codex-gateway.py`.

1. Synthetic loopback gateway with a disposable CODEX_HOME/task directory and
   filtered child environment: observed exactly `/v1/responses`, configured model,
   low reasoning and synthetic job-capability bearer. No provider credentials in
   the child. Gateway deliberately returned HTTP 400; expected CLI exit 1.
2. Explicitly approved live probe: the trusted parent read existing ChatGPT file
   authentication, held it in memory and forwarded one fixed-upstream request to
   `https://chatgpt.com/backend-api/codex/responses`. Caller auth was replaced on
   the trusted side. The fresh CLI still received only the synthetic capability.
   Upstream HTTP 200; CLI exit 0; live completion passed. No account/token values,
   prompt transcript or raw response logged. No credentials copied into the task.

Each invocation has a 30-second child deadline, upstream total deadline, one
accepted request, 1 MiB request bound and 2 MiB upstream response bound. No
redirect following or caller-selected upstream. No provider, model or billing
fallback. Disposable task/home removed after completion.

This is a host-side compatibility experiment, not the production gateway or a
container isolation test. It does not establish capability expiry/registry,
credential refresh, malicious routing coverage, namespace/firewall enforcement
or actual job resource quotas. T025/T032 and isolated acceptance remain required.

## Setup checkpoint completed — 2026-11-29

T003 completed; T001–T004 are now checked. Earlier setup-pending observations
above are retained as chronology and superseded by these measured outcomes.
Foundation work T005–T010 remains unimplemented; advanced admission is disabled.

Official images pulled into `factory-isolated` and pinned by immutable digest:

- Python: `python@sha256:392307d22300de8b5986851a12d9176dfc0fc073e65bf6523ebd7dcbeb23564e`;
  disposable container reported Python 3.12.14.
- Node: `node@sha256:a9f5f7c91a432850b2a8a7797adf5eadb6c733ceed61167806cee7ea7fbc29df`;
  disposable container reported v24.19.0.

Both runtime probes used no network, read-only root, all capabilities dropped,
no-new-privileges, memory 128 MiB, 32 PIDs and 0.5 CPU. Python read back
`memory.max=134217728`, `pids.max=32`, `cpu.max=50000 100000` inside the
container. This establishes configured cgroup values, not exhaustion behavior,
writable disk quotas or the full execution-profile isolation. Both containers
were removed on exit; image caches retained. Exact pins are in `versions.json`.

The synthetic and real CLI/gateway probes passed with the chosen ChatGPT
account mode. No provider change or API billing fallback was used. Production
credential refresh/capability expiry and malicious route/header/tool cases remain
in their later story tasks. `git diff --check` passed after recording this checkpoint.

## Shared foundation checkpoint — T005–T010

Tested baseline `85be352a9f8b135dd6da2417e917a165167c957c` plus working-tree
changes fingerprinted below. Environment: Fedora 45, temporary locked Python
3.12.14 environment, Node 24.19.0. No ordinary task or deployment admitted.

- T005: transactional schema v2, pre-migration SQLite snapshot with SHA-256,
  strict supported-schema checks and append-only advanced evidence/migration
  tables. Original historical columns/payloads/receipts are not rewritten.
- T006: packaged shared strict schemas for execution references, phases,
  verification references and tagged systemd/Docker normal/abnormal proof.
  Duplicate JSON keys, unsupported versions, cross-attempt/receipt identities
  and arbitrary extra fields fail. Python executor/runner copies are checked equal.
- T007: separate private advanced configuration parser and nonsecret env example;
  disjoint path/credential roles and exact deployment/package/model identities.
  Legacy Config interpretation remains unchanged.
- T008: bounded regular-file/safe-symlink manifest and uncompressed tar transfer,
  digest/count validation, staged import without symlink-directed writes, refusal
  of metadata/traversal/hardlink/special/extended/oversized inputs.
- T009: fixed private executor client and scripted fake, original deadlines,
  no retry after unknown writes, immutable artifact restaging, bounded chunked
  transport, exact stopped-proof/snapshot-bound output download.
- T010: foundation entry point and contract/negative-case checkpoint.

TDD: initial migration fixtures failed (2 failures/3 errors); execution schemas,
configuration, transfer and executor fixtures each failed on missing interfaces
before implementation. Final 21 foundation tests passed. Eight legacy
characterization tests passed, including existing v1/v2 JavaScript fixtures.
Full runner discovery: 126 tests passed, one real host deadline test skipped.
The Node entry point initially hit sandbox EPERM launching Python; rerun with
explicit approval passed. `git diff --check` passed. No security isolation,
production gateway, workflow/native or operational acceptance is inferred.

Source SHA-256 at foundation checkpoint:

```json
{
  "factory/runner/factory_runner/ledger.py": "c32f2b7806d78ff98bea7b518fcb86f09b4a60625d264de217f5b42f661ead36",
  "factory/runner/factory_runner/contracts.py": "0b528f4b2a77fd53d7c5228b1cc983b7410e468e13b55f47f2bac41d2ee2a85d",
  "factory/runner/factory_runner/advanced_contracts.py": "fba32cdfc9e9b696e4de66fd58f4bf9fccdd8cacfdcb54a6c570883c67385dda",
  "factory/runner/factory_runner/advanced-contracts.json": "d791be4ba7bbac42c4a371f1385e98b00b503c38aab3a14616ef665206ef99dc",
  "factory/runner/factory_runner/config.py": "a4940cd6605196603a813464ee0e3d6852ea817c415c203e0612cb17706d514a",
  "factory/runner/factory_runner/task_files.py": "ba304d0e7f0da6ca7bc5b4703184e4e03ed9f5ea08f22dfcd41871d7e308cc87",
  "factory/runner/factory_runner/executor_client.py": "e62e0f7e1101bf5a7a22f26ad9259cd779af0bfa348238fa2da51718d7ccf56e",
  "factory/executor/contracts.py": "fba32cdfc9e9b696e4de66fd58f4bf9fccdd8cacfdcb54a6c570883c67385dda",
  "factory/executor/advanced-contracts.json": "d791be4ba7bbac42c4a371f1385e98b00b503c38aab3a14616ef665206ef99dc",
  "factory/runner/tests/test_advanced_contracts.py": "46c669b0b96c930272ba540adbfb5a19812e44838909a512fde5beb37daf064a",
  "factory/runner/tests/fakes/executor.py": "aa589f3b3b17c7e1cd42e550e0c79e2ddd723bcb987eb599183833c7c3c45e7b",
  "factory/tests/advanced/check-contracts.cjs": "08bf9f5274a4fd6a203bedff17872df24b7c2f4d3994d4154f06a8de474453ad"
}
```

## US1 component work in progress

Protected policy parsing/loading, safe bare-Git candidate plumbing, append-only
verification decisions, canonical report adapters, a verifier-side unittest
harness and pure advanced runner-evidence rendering are implemented as component
work. They are not wired to an admitted advanced attempt, worker/API, Git push,
Flagged effect journal or the four-workflow protocol package. Those story tasks
remain unchecked; no US1 independent checkpoint is claimed.

Initial Python verification fixtures failed on missing implementation; the
publication fixture failed on missing renderer. Current component checks cover
passed-only thresholds, explicit approved skips, invalid/inconsistent/missing
reports, zero tests, failed/error/timeout counts, no qualifying diff, source
mutation, missing tools/dependencies, background descendants, abnormal stopped
proof, existing-test rename/deletion/type changes, new-test-only distinction,
`.github/` changes, hook/filter avoidance, immutable records and stale candidate
publication rejection. Seven Python test methods include table-driven cases.
The reporter has not yet been exercised inside the complete verifier job profile.

Actual validation at this increment:

- Full runner discovery: 133 tests passed, one pre-existing real host deadline
  test skipped. Python 3.12.14, existing hash lock, Fedora 45.
- `node factory/tests/advanced/check-publication.cjs`: component evidence/warning
  fixtures passed.
- All four `build-{refine,reserve,collect,track}.cjs --check` commands passed.
- A preliminary collector-source helper addition made its export stale; the
  helper was isolated in `advanced-publication-runtime.cjs` pending the planned
  coherent integration. Current collector source/export remain unchanged.
- `git diff --check` passed. No external writes, operational changes or new
  task execution were performed in this foundation/story component increment.
- `.specify/extensions.yml` remains absent: no post-implementation hooks.

Component source SHA-256 (working tree, not a committed release):

```json
{
  "factory/runner/factory_runner/verification.py": "f2c4f2c2e8450193aa047fc3d40cb5429d4484de29d34104a1d6f80d8200fd36",
  "factory/runner/factory_runner/git.py": "dccf7f9a4a6f426033385246b8b5fc89624b7d3e13ab49180fc74caa93dcbe53",
  "factory/verification/harness.py": "663dbc3e5a15eb537391848abae821e017cdb080a7213c7b889c387bd1fffc0e",
  "factory/verification/adapters.py": "873bc7a33cfe10db9e7ee33d5f03b1e5fe244b63ccc895f3c81a07029856cb46",
  "factory/runner/tests/test_verification.py": "d7a2b6837f88c6feecf3ec5ccb01ec937204f945b8408f0f7eedf09c9e8ee0e2",
  "factory/scripts/advanced-publication-runtime.cjs": "32dbecfd3ded41ed8bd4a77db7b55a4d890b0dbc5f8e0a7a0171d50d3a24a9cc",
  "factory/tests/advanced/check-publication.cjs": "b75f63e63a50b2e0f769307afd1593b4ce5771b987dc5a828b5189ce409e188d"
}
```

## US1 independent checkpoint — 2026-11-30

T011–T023 are now complete for the specified disposable Git/SQLite and fake
execution/GitHub boundary. This supersedes the earlier component-only wiring
status above. Advanced admission is still disabled by default; real executor,
isolation, broker custody, Compose lifecycle, owner adoption and genuine-run
acceptance remain pending. No operational workflow was imported or activated.

Implemented exact-candidate independent verification, immutable suite receipts,
passed-only thresholds/approved skips, original baseline retention through
questions, additive Flagged intent/readback before QA, typed v3 associations,
all-job stopped-proof release and unknown-effect holds. Legacy systemd cannot
adopt advanced work. Candidates are retained under immutable private Git refs.
The example policy uses placeholder reviewed revision/images, not an adopted
policy; fake profiles do not prove resource or network enforcement.

Actual validation: Python 3.12.14 with existing lock, Node 24.19.0, Fedora 45;
working tree based on 85be352a9f8b135dd6da2417e917a165167c957c.

- `node factory/tests/advanced/check-verification.cjs --python /tmp/factory-advanced-venv/bin/python`: passed 8 verification, 16 advanced-worker and 22 foundation test methods plus publication/review/question fixtures. Includes real generated collector + SQLite/API journeys for success, lost Flagged/PR acknowledgements with exact readback/no duplicate writes, and removed Flagged blocking QA/release. Explicit fixture-owner guard recovery is not automatic production replay.
- `/tmp/factory-advanced-venv/bin/python -m unittest discover -s factory/runner/tests`: 151 total, 150 passed, one pre-existing host deadline test skipped.
- `FACTORY_TEST_PYTHON=/tmp/factory-advanced-venv/bin/python node factory/tests/check-runner-workflows.cjs`: 12 generated legacy graph scenarios passed with real SQLite/API and fake remote effects.
- Mapper and test-preparation suites passed (10 mapping groups, both targets). All four generator consistency checks and `git diff --check` passed.
- Synthetic native VM checks: 447 legacy + 70 advanced expression/pagination checks passed in the pinned n8n 2.48.8 image (`sha256:e0df076a41076127d5f765e05acb8ba746bddff86442a92269c0f5a7219a7e4b`) on explicit `factory-isolated` rootless context. Disposable network-disabled containers, no host mounts/credentials/editor/import. Fixture preparation and execution commands are in quickstart.md.

Failures and fixes retained: initial tests failed before implementation; a
parameter-expression helper was unavailable in n8n parameter scope, replaced
with a self-contained inline expression and checked natively; default graph
Python path was absent, so the locked test interpreter is explicit. Sandboxed
child-process attempts timed out/returned EPERM and passed after approved local
process escalation. A symlink-chain plus `..` regression exposed normalization
before link expansion; validation now resolves components in filesystem order
and rejects escape, with a failing-then-passing regression. Mapper-sensitive
URL prefixes were preserved while selecting v2 routes from immutable payloads.

Current component/package SHA-256 (uncommitted working tree):

```json
{
  "factory/runner/factory_runner/worker.py": "91968552429c5bffefb9c96f328dca4402db22131f529dc2e5c5df8a8371939e",
  "factory/runner/factory_runner/verification.py": "26bd34b1fa9f94e3b84d7cb1b45d6cfd8e7beb5fb163bdf77f7b651aeec50ff3",
  "factory/runner/factory_runner/git.py": "e529f2ff260d249c6f7b2f4d3faf869d569fd71ab3f46ddfb1abae49ff7e2edd",
  "factory/runner/factory_runner/task_files.py": "603fd48cc54f9f17ad3bd49b8967abe2ab8f9c653d3cff41d1a0bc89b4e155e9",
  "factory/config/verification-policy.example.json": "83011b503aa05d7b24432eda36557cbecc1df2d3c6cbc8db99d5cea83354082d",
  "factory/scripts/advanced-publication-runtime.cjs": "435d383a7ea1a33b860043dc787ddc488b8ef33752cd367d3909233e635d6320",
  "factory/workflows/refine.json": "5f533ef82cc7bcd094cd731436943312e7ba282b6f5aead3ecfe356d525e1d8b",
  "factory/workflows/reserve.json": "4339a1a63493b16eff2a3192a4b7bc29adb81722a30cca8fe53324f084e9f5ba",
  "factory/workflows/collect.json": "d5d5b8bdf2c0f279abd42d2c47885c7a4c78cb7f2693e6ae64dd3b616bc5d24c",
  "factory/workflows/track.json": "2cb7230919116c545db8f7f0109db67568e9b95e7889f3801bfc3767cdea63f6"
}
```

## Executor ownership/API component progress — 2026-11-30

Started T024/T028 and artifact components needed by T029; these tasks remain
unchecked because the full resource/orphan/supervisor/profile integrations and
US2 test prerequisites are still pending. This is not the US2 checkpoint.

The private SQLite registry now persists deployment/daemon/session/job identity,
immutable registration/deadline and maximum duration, append-only events and a
once-only launch claim before any injected Engine effect. Per-job file locks
serialize concurrent start/stop/reconciliation across processes. Lost create
or start acknowledgement never permits another create/start. Discovery must
match the exact reference and container ID; missing/ambiguous/foreign discovery
or missing descendant proof retains unknown ownership. Normal and abnormal
proofs are independently typed; abnormal proof remains termination-only.

The authenticated API has exact typed fields, bounded control bodies and
streamed artifact input, duplicate-key rejection, no general Engine endpoint,
no caller bind path and no readiness default. Admission is held on unresolved
launches; recovery status/stop remain available. Inputs are privately staged,
validated and atomically accepted; identical interrupted uploads can restage.
Output publication is executor-internal only, requires exact stopped proof,
and commits one immutable snapshot. Runner download revalidates that snapshot.
No real Engine adapter, supervisor or service was launched by these fixtures.

Actual checks:

- Initial executor test import failed because registry/jobs were unimplemented.
- `node factory/tests/advanced/check-executor.cjs --python /tmp/factory-advanced-venv/bin/python`: 14 registry/job tests plus 6 real-ASGI runner/client tests passed with a fake Engine. Includes concurrent starts, creation-time deadline exhaustion, absent-container holds, lost acknowledgements, abnormal proof, partial/oversized/bad-digest uploads, cross-attempt/conflicting artifacts and stopped-output round trip.
- A malformed abnormal fixture was rejected (as intended by strict schema); corrected the test receipt to use `namespace_terminated` rather than the normal receipt field.
- Full runner discovery after API additions: 157 total, 156 passed, one pre-existing host deadline check skipped. ASGI worker threads hung in the filesystem sandbox; the same local fixtures passed after approved escalation. The hung sandbox run was interrupted.
- Shared validator, adapter and normalized safe-transfer source equality are checked by `check-contracts.cjs`. No operational changes, credentials or external task writes.

Pending: reviewed resource profiles and bounded Unix Engine transport, actual
namespace/cgroup stopped evidence, capability registry/gateway, supervisor
clock/deadline enforcement, quota-backed writable task storage, model-only
egress, broker/workflow custody and full real-host acceptance. Component
deadline tests cannot establish the 1,800-second real elapsed-time requirement.

Current executor component SHA-256 (uncommitted working tree):

```json
{
  "factory/executor/registry.py": "3c45ad7a4c8f7f33fe7a7b7b4bb4e96122a6dfae67448b93daae305042452e17",
  "factory/executor/jobs.py": "2b7fa8730f3e2db0b4dad96b20c98253bafbed65ce9514a0dab355efdad54c39",
  "factory/executor/api.py": "d0fa739862b6a2a4f79b173f3fb14710430a4b3c3241a3c9dab57c94ed62f426",
  "factory/executor/task_files.py": "a95d955e1daff3eaf6c7571bdb8db971990f39a1e6d111ba6b89416b1c42774f",
  "factory/executor/tests/test_jobs.py": "29f6794f4c511bea2ce4b6675983657ffa1f018ab9157a559bf54baff476ee3a",
  "factory/runner/tests/test_docker_execution.py": "fd5d377f293a245651fedfeae17459b377be73554d8d42b0661988516c2fa7fa"
}
```

## Gateway/capability component checkpoint — 2026-11-30

T025 is complete. T032 has component implementation but remains unchecked until
the preceding execution/network components and executor lifecycle integration
are complete. This is not the US2 or operational-adoption checkpoint.

Implemented fixed ChatGPT Responses forwarding for GPT-6.1-Sol (`gpt-6.1-sol`)
at low reasoning, pinned Codex CLI 0.172.0 and ChatGPT sign-in. Provider auth is
read only on the trusted gateway side. No refresh/login route, API-key fallback,
alternate provider/billing or caller upstream/header forwarding is exposed.
TLS verifies the fixed hostname; a bounded credential-free DNS child resolves
only that hostname and rejects private destinations. Redirects and non-model
routes are refused. Raw upstream error bodies/headers are never relayed.

Executor-owned capability issuance stores only hashes and immutable deployment/
attempt/job/model/deadline bindings. Issuance is once-only; uncertain issuance
cannot mint a replacement. The gateway reads the registry without an admin
route, checks wall and host-monotonic expiry plus boot identity, and rechecks
revocation during streams. Request/response/time/concurrency bounds and secret
reflection suppression apply. Actual read-only Compose mounts and revocation
after real executor stops remain integration work.

Actual checks, Python 3.12.14/Fedora 45, working tree on baseline
85be352a9f8b135dd6da2417e917a165167c957c:

- Gateway tests initially failed importing the absent implementation.
- `node factory/tests/advanced/check-gateway.cjs --python /tmp/factory-advanced-venv/bin/python`: 15 test methods passed, including actual ASGI routes with synthetic auth/upstream, fixed TLS headers/identity, DNS bounds, expiry/revocation/boot/cross-deployment denial, CONNECT/URL/header/provider/tool rejection, stream size/deadline/clock limits and secrets split across chunks.
- `/tmp/factory-advanced-venv/bin/python factory/tests/advanced/probe-implemented-gateway.py`: pinned CLI completed through the implemented gateway with synthetic auth and a synthetic response. No provider auth loaded.
- The implemented-gateway synthetic probe first rejected the actual CLI's `reasoning.context=all_turns`; the fixed reviewed value is now explicitly accepted and regression-covered.
- Four bounded live probes then returned upstream HTTP 200 but the CLI failed because the ChatGPT transport omitted Content-Type. This remained a failed compatibility result until fixed. The gateway now accepts a missing type only after a bounded parsed Responses SSE opening record; HTML, plain JSON, wrong event types and empty/oversized openings are rejected.
- A bounded live probe passed after that fix. A final live probe after DNS bounding also passed: HTTP 200, Codex exit 0, one request, selected model/low reasoning, no stream failures. The fresh child home contained only its short-lived job capability; provider access/account values stayed in the trusted process and were never printed/copied to the child.
- These probes used a fixed no-tool prompt and did not execute repository code, test network isolation or prove the eventual agent tool profile. No ordinary task, workflow import or operational activation occurred.
- `pip wheel` could not run because pip is absent in the locked venv. The gateway wheel built offline using existing setuptools 84.2.1 via `setuptools.build_meta.build_wheel` into `/tmp/factory-gateway-wheel-check/`; no dependency change was needed.

Pending: actual executor capability issue/revoke plumbing, read-only registry
mounts, reviewed agent/verifier images, namespace/network enforcement, quota
and elapsed-deadline acceptance, GitHub broker, Compose lifecycle and owner
adoption/genuine run. Advanced admission remains disabled.

Current source SHA-256 (uncommitted working tree):

```json
{
  "factory/gateway/app.py": "3936ed90acb2a24e158d4ab8dada9e2017e1a810ca44fb252dcd5d93bc5c2efb",
  "factory/gateway/config.py": "0c34d2d3b1a4423c8a5eb535719bdf7d3c64fe7fdc9effa511415f178c79d014",
  "factory/executor/capabilities.py": "d04f712f617611c254a275a7ace86d2a64af9cb617af12a615e6b57d73cf667b",
  "factory/gateway/tests/test_gateway.py": "386077870d7b41458c1c8efeb669b6505c88aee46aad583016faf0e0602a5353",
  "factory/tests/advanced/probe-implemented-gateway.py": "9d30c38696342821354780a23469c4f42d80282375ce2264dec86af5f4f0dc6a",
  "factory/tests/advanced/check-gateway.cjs": "d2767e858995014b64a90624f79ecb16ac2632aeb196ebdf140d3d876540ecca"
}
```

## Executor registry and broker-contract checkpoint — 2026-11-30

T024 (executor contract tests), T026 (broker contract tests), and T028
(durable registry/private API) are complete at their stated fake/local
component boundary. This supersedes the earlier partial T024/T028 status.
T029's launch-profile renderer is component progress only: the real Unix Engine
adapter, storage/quota proof, runtime inspection and network preparation are
still missing. T027 and the complete US2 checkpoint remain pending.

Executor reconciliation now records append-only inventory observations and
persistent orphan fingerprints. A live unregistered, unclaimed, foreign or
unparseable execution holds admission; later disappearance cannot clear that
ownership. Reconciliation never adopts/restarts an orphan. Missing descendant
evidence or abnormal proof without namespace termination remains unknown.
Registry reopening checks exact maintained tables/columns, immutable event
triggers and SQLite integrity, rejecting partial/unsupported state.

The reviewed-profile renderer derives workspace paths and resource values
from trusted IDs/configuration only. It rejects missing/conflicting quota
receipts, pins images, disables restart/privileged mode/ports/host namespaces,
sets CPU/memory/PID limits and bounded tmpfs, and renders verifier network none
without NET_ADMIN. These are static launch specs and mocked quota receipts,
not proof of real disk/resource/network enforcement. No such job was launched.

The broker operation kernel supports a closed typed set and fixed repository,
with explicit pagination and bounded sanitized receipts. Canonical intent is
committed before injected transport dispatch; request/content/effect conflicts
and concurrent requests cannot cause duplicate writes. Lost acknowledgements,
5xx and malformed write receipts stay explicitly unknown across reopen.
Automatic initial Approved, merge, arbitrary URLs/GraphQL and generic proxy
operations are rejected. Only a released advanced predecessor with an exact
durable unconsumed owner-answer claim and a fresh independent verifier can
enter the dedicated answer-resume operation.

The broker still has no HTTP endpoint or credentialed REST adapter. Writes
default to denied and require an injected trusted source/effect authorizer and
readiness callback. Test authorizers/transport model owner/source changes;
these fakes do not establish actual runner-only GitHub custody. Full real
source/publication policy, role-scoped API, partial-transition recovery and
four-workflow integration remain T036–T038. No credential movement is claimed.

Actual validation (Python 3.12.14, existing lock; Fedora 45; working tree based
on 85be352a9f8b135dd6da2417e917a165167c957c):

- Broker fixtures first failed on the absent module. Orphan/profile fixtures first failed on the absent reconciliation method/profile module. Implementations then passed those fixtures.
- `node factory/tests/advanced/check-broker.cjs --python /tmp/factory-advanced-venv/bin/python`: 10 methods passed, including fake source/owner/readiness denials, exact intent/receipt, concurrent dispatch, changed-content conflict, pagination, lost-write reopen and actual ledger owner-answer lineage. Existing source/approval/answer grammar regressions remain in the runner suite.
- `node factory/tests/advanced/check-executor.cjs --python /tmp/factory-advanced-venv/bin/python`: 19 executor registry/profile methods and 6 actual ASGI/client boundary methods passed with a fake Engine.
- Full runner discovery: 167 total, 166 passed, one pre-existing real host deadline test skipped. Later focused checks cover the final registry immutability and broker missing-predecessor handling.
- Executor wheel built offline with existing setuptools 84.2.1. Wheel bytes matched current registry/jobs/profiles/capabilities/schema sources; extracted-package imports passed.
- `git diff --check` passed. No workflows changed in this increment; earlier generator/native checks remain applicable. No Docker mutation, GitHub request, provider request, ordinary task or operational activation occurred.
- `.specify/extensions.yml` is absent; no before/after implementation hooks were registered.

Current source SHA-256 (uncommitted working tree):

```json
{
  "factory/runner/factory_runner/github_broker.py": "e1b597bc4889c2eee169b3b092a731614a92e6e431ba0188669877f3994dcc38",
  "factory/runner/tests/test_github_broker.py": "3ef88c005cc159a3e153d5200db1e47362898a4c8ce54cbe76b0319e91c59d21",
  "factory/executor/jobs.py": "e5c1ded58889f3e91cb03a4934060495f62fada905736daddb8a0d5621c3377b",
  "factory/executor/registry.py": "300ffe81abbc47ce6a833c21327bc68c71f4778fc98490c4ddffd534a34e6aa3",
  "factory/executor/profiles.py": "8a5efb08d2af17b033ef86b9994884f8ed2dcb5988e8ab2dca280a265d7404e4",
  "factory/executor/tests/test_jobs.py": "5642346acc6b916954c4e72a00d729df80c2f0abfdd1fa37a5adbd03ad26dccd"
}
```

### Isolated harness boundary scaffold — 2026-11-30

T027 remains unchecked. Added the explicit 17-case isolation inventory and
read-only target boundary, but the payload fixtures/execution driver still
need the real executor/supervisor/network integration. The harness refuses
execution after target verification and returns failure, never an empty pass.

The boundary requires private literal configuration, the exact local
`factory-isolated` Unix socket/daemon ID, rootless cgroup v2, positively matched
deployment/project/test resource labels and immutable container IDs. It allows
standalone fixture services without requiring Compose labels. A single running
executor's inspected loopback-only published port must exactly match the
configured executor origin before any future credentialed request. No bearer
file is read by this scaffold. Rootful/default contexts, operational resources,
unknown/empty inventory, public bindings and origin/identity mismatches fail.

`node factory/tests/advanced/check-isolated-boundary.cjs` passed using mocked
Docker reads and private temporary configuration. It performed no Docker call
or payload execution. All real isolation/lifecycle/deadline/migration criteria
remain pending. `git diff --check` passed and no extension hooks are registered.

Scaffold source SHA-256 (uncommitted):

```json
{
  "factory/tests/advanced/run-isolated.cjs": "a713eb72a86b99b686c1087f286c5857dbfd102fe0233a20d7b51c9ceeadaa72",
  "factory/tests/advanced/check-isolated-boundary.cjs": "7f78c5736bba68fe02488bb830578a15979c4026097ce6f58de870eeb9b3e5fe",
  "factory/tests/advanced/fixtures/isolation/manifest.json": "48352638bfbe07a095974975be6ad9d0a36493ba3b12341cf350d3215118d346"
}
```

## Native Engine adapter and deadline integration — 2026-11-30

T029 remains in progress. Implemented the bounded Unix Engine adapter and
strict launch/inspection/proof interfaces, but real quota-backed preparation,
protected output snapshot wiring, concrete daemon-session/termination probes,
supervisor, network and startup-handshake implementations are still pending.
Mandatory adapters/readiness default to unavailable; this work does not enable
advanced admission or establish a functioning Compose deployment.

The adapter accepts owned Unix sockets only, pins the observed API 1.57, bounds
metadata/control sizes and total socket time, rejects duplicate/nonfinite JSON
and follows no redirects. It records the exact reviewed launch specification
before create, does not pull images, and verifies immutable image identity,
rootless daemon/session, mounts, capabilities, environment, namespace/network,
limits and restart policy on readback. Lost create acknowledgement remains
fenced by the existing durable launch claim. Stop addresses only exact inspected
container IDs. A terminal inspection alone cannot become stopped proof: the
independent termination adapter is required; missing/mismatched supervisor
evidence can yield only abnormal termination proof when that independent
evidence exists. No real such proof or payload launch is claimed here.

Integration fixes and failures retained:

- New tests exposed that executor registration rejected the runner's original 1,800-second deadline using a 1,790-second cap. It now preserves the original deadline while reserving ten seconds from useful execution. The real client/ASGI contract covers the full budget.
- New tests exposed that another stage/job could change the same attempt's original deadline/generation. Both are now immutable across jobs. A persistent boot-bound host-monotonic useful deadline prevents a backward wall-clock step or another stage from resetting the budget. Unsupported old clock identity is held, never given a fresh duration.
- A floating-point test initially demanded exact 1790. Monotonic subtraction can conservatively yield a few trillionths less; tests now require <=1790 and numerical tolerance, without widening execution time.
- A new resource test showed another known-running job could claim its own limited profile concurrently. The transactional launch claim now reserves one active execution budget and checks inventory holds inside the same transaction. Later stages wait for exact stopped proof.
- The first actual Unix metadata request failed because the transport tried to set a timeout after HTTP content-length completion closed the socket. Fixed EOF handling and added real temporary-Unix-server regressions, including empty 204 responses, size/time limits, duplicate keys, redirects and socket replacement.
- Read-only image inspection showed Docker reports `python@sha256:...` for the requested `docker.io/library/python@sha256:...`. Known Docker Hub naming aliases are now normalized while retaining the complete exact digest and registry identity. No mutable tag is accepted.

Actual validation on Fedora 45, Python 3.12.14/existing lock, Node 24.19.0,
working tree based on 85be352a9f8b135dd6da2417e917a165167c957c:

- `node factory/tests/advanced/check-executor.cjs --python /tmp/factory-advanced-venv/bin/python`: 35 executor methods plus 7 real client/ASGI boundary methods passed. Engine effects are fake; Unix fixture sockets are local synthetic servers.
- Full runner discovery: 168 total, 167 passed, one pre-existing host deadline test skipped.
- `/tmp/factory-advanced-venv/bin/python factory/tests/advanced/probe-engine.py`: passed actual metadata-only GETs on the positively identified `factory-isolated` rootless daemon. Engine 29.10.0, API 1.57, cgroup v2, live restore false, previously downloaded pinned Python image found. Daemon-ID SHA-256 `45ac6c9f6e8eb2efe0b501eff3e2555269be306172aba43ecdc2738cb230ad76`. Zero Docker mutations, pulls or payload runs.
- Executor wheel built offline with existing setuptools 84.2.1; current engine/registry/jobs bytes matched the wheel and extracted-package Engine imports passed.
- `git diff --check` passed. No workflow/Compose change, credential movement, provider call, GitHub call or operational activation occurred. Existing unaffected generator/native evidence remains applicable. No extension hooks file is present.

Still pending: real storage quota/aggregate host reserve validation, actual
prepared job/profile inspection and normal/abnormal descendant proof, protected
output snapshots, supervisor/network enforcement, full elapsed deadline,
service images, broker/workflow integration, Compose lifecycle and owner gates.
The earlier passing fake checkpoints do not establish those outcomes.

Current source SHA-256 (uncommitted):

```json
{
  "factory/executor/engine.py": "1dcf2a8d500eb1f376f0f3748cb38ac7a5178208b46eb1507582870dafde1241",
  "factory/executor/registry.py": "f1ac3ed86403e4938f8686781f315acf52837b3d4d494385b956d673aed1fa4c",
  "factory/executor/jobs.py": "cfde9a14c1bc4ca96757fb8f179022914281a67fb55e2e4c1e4cc8a777fff2e9",
  "factory/executor/tests/test_engine.py": "cdf29ecb55b373933fdf383f1706292f892e604abf0118eaf583ef056dfed02c",
  "factory/executor/tests/test_engine_unix.py": "4611b293b69f4040435c998c8631296b2727ed2a6e1ffc8b593c7fbf7b4344b1",
  "factory/executor/tests/test_jobs.py": "d4f9115d90e6519658907d745377f5583a1530472de01617ee24af6c4dcbcb3d",
  "factory/runner/tests/test_docker_execution.py": "678fe81e3738b62504de9eafe7cf0601e493ef0db6360c7c51580afc597aeb40",
  "factory/tests/advanced/probe-engine.py": "f204b1bc48a743952a622a83667f2e6229670978ad72e9b83f463435607effd8"
}
```

## Quota-backed staging and stopped-output implementation — 2026-11-30

T029 implementation is complete at the component boundary. Real supported-host
quota/resource/isolation acceptance is still T040 and remains unrun. No job
admission is enabled. T030 must provide the protected supervisor and concrete
normal/abnormal termination evidence; T031 provides actual model-only networks;
T033/T035 bind reviewed launch policy and agent/verifier images to the controller.
This is not the US2 or Compose runtime checkpoint.

Added the concrete quota-pool storage adapter. It requires a private
owner-provisioned deployment marker with slot driver/quota ID, device/inode,
limit and owner-receipt fingerprints. A fixed credential-free subprocess
checks EDQUOT within a bounded allocation; ENOSPC, EFBIG, timeout, mismatched
identity or absent slots are not accepted. Allocation intent is durable before
renaming a slot; failed/uncertain leases remain retained and cannot be reused.
No host quota is enabled or ordinary unlimited directory substituted. Host
reserve checks, bounded lock acquisition and original useful-time limits apply.
Actual owner pool provisioning/readback and real EDQUOT acceptance remain pending.

Accepted input is checked against the exact job, artifact, context hash, image
and original/stage deadlines. Trusted policy must resolve launch context before
allocation; no permissive resolver exists. Task-only symlink safety is checked
again after outer bundle validation, preventing a link to sibling context from
escaping the eventual task mount. Protected context and receipts remain control
owned; payload ownership defaults to fixed UID/GID 2000 with fatal failure and
no same-UID fallback. Unit ownership mapping is deliberately fake, not proof of
actual namespace ownership. Stage-monotonic deadlines cannot widen the original
attempt budget.

The Engine now requires a bound independent namespace capture and durably saves
the actual pre-execution inspection before acknowledging the supervisor. Terminal
inspection/evidence is privately retained too. Stopped snapshots include only
safe task and report exports, with byte limits and host reserve checks; control,
receipt and original context paths are excluded. Snapshot failure retains the
original stopped proof plus a durable output hold, blocks new admission and
output download, and clears only when exact immutable publication succeeds.
No stopped proof or snapshot is fabricated from an absent container.

Actual validation, Python 3.12.14/existing lock, Fedora 45, working tree based
on 85be352a9f8b135dd6da2417e917a165167c957c:

- Storage fixtures first failed on the missing module. Implementation failures exposed use of inventory's raw entries instead of its canonical manifest and an uncaught missing-input lookup; corrected both before the checkpoint.
- New regressions first failed for a missing snapshot-failure hold and missing durable pre-execution inspection. Both now pass.
- `node factory/tests/advanced/check-executor.cjs --python /tmp/factory-advanced-venv/bin/python`: 47 executor methods plus 7 real-ASGI/client methods passed. Quota evidence, namespace probes and Engine mutations are fake; temporary Unix transport servers are local fixtures.
- Cases include accepted staging, context mismatch, task-mount escaping links, no quota fallback, immutable pool assignment, quota timeout retention, EDQUOT versus ENOSPC/EFBIG handling, protected receipt links, stopped-only snapshots, immutable output conflicts, hold/readiness recovery and capture/inspection-before-payload acknowledgement. No host disk exhaustion or quota changes were performed.
- Full runner discovery: 168 total, 167 passed, one pre-existing host deadline check skipped.
- Executor wheel built offline with existing setuptools 84.2.1. Current storage/quota/engine/registry/jobs/API bytes matched the wheel and extracted-package imports passed.
- `git diff --check` passed. No Docker mutation, provider/GitHub request, ordinary task, workflow import, Compose startup or operational activation occurred. No extension hooks file exists.

Remaining real evidence includes owner quota-pool/kernel identity verification,
UID/SELinux/path mapping, cgroup/namespace and network enforcement, actual
background/OOM/deadline cases, lifecycle/cutover and genuine-run acceptance.
Previous fake checks cannot substitute for these.

Source SHA-256 (uncommitted working tree):

```json
{
  "factory/executor/storage.py": "d91ca3e3acb4236f0f1e41acaa74a05a085c14159043e772a6ad6143241dce78",
  "factory/executor/quota_probe.py": "99b0860e36b58022ab33884b25b06aca82786922bfa7f8f16c97250671d7dbe6",
  "factory/executor/engine.py": "d5eb885c117f13a16dd306fc2a593bad6ea7218db294b543e30b0d9069625b44",
  "factory/executor/registry.py": "fe287b88f11dd57f2ee729089c23e4b665f00bfd525a3d33be930b2828e07336",
  "factory/executor/jobs.py": "490834919d0754c507f81a1e971c17e123354757914b4cc57d13218eef603247",
  "factory/executor/api.py": "da2c1bdf76cf9b1796d3d85dabbc31cd381ecba7bf5ba2e6ef889267871760d5",
  "factory/executor/tests/test_storage.py": "579f54818fa547a74765c9d0527569fc0e22997aa7df97bdd56421e99326d4a4",
  "factory/executor/tests/test_engine.py": "b030a4239c3eab2d77d0363317c5b515eb4909acfad57f99d4089fdb6e7ee334"
}
```


## T030 — protected PID-1 supervision and independent termination

Implemented root PID-1 supervision with fixed payload UID/GID 2000, empty
payload groups/capabilities, fresh environment, no-new-privileges, protected
context/start handshake and root-owned bounded output/receipts. Python starts
in isolated mode. Original boot-bound wall/monotonic budgets remain immutable;
expired context cannot start, and cleanup is not additional useful execution.
Agent execution deliberately refuses admission until T031 installs its filters.

The executor now has an independent cgroup-v2 observer tied to exact registered
container/init start time, kernel filesystem/device/inode and durable execution
identity. It holds descriptors before payload acknowledgement and records an
observed empty subtree before accepting terminal Engine inspection. Missing
paths, parent exit, lost descriptors or absent evidence never prove termination.
The event-driven monitor follows the kernel's
[cgroup population notification contract](https://docs.kernel.org/admin-guide/cgroup-v2.html#un-populated-notification).
Abnormal proof cannot certify task success. Controller loss before recording
empty evidence conservatively retains the hold.

Actual checks on 2026-11-30, uncommitted tree based on
85be352a9f8b135dd6da2417e917a165167c957c:

- Locked Python 3.12.14: 55 executor methods and seven runner/client API methods passed. The sandbox first refused the Node child spawn with EPERM; the same scoped suite passed outside that restriction. Unit kernel/Engine transports are fakes.
- Six native short fixtures passed on Fedora 45, Engine 29.10.0, explicit rootless `factory-isolated`, pinned Python digest `392307d22300de8b5986851a12d9176dfc0fc073e65bf6523ebd7dcbeb23564e`: identity (0), background descendants (125), three-second deadline (124), output overflow (125), supervisor SIGKILL (137), and expired context refusal (125).
- The payload could neither read protected context, forge receipts nor signal PID 1. Its actual UID/GID were 2000, capabilities/groups empty and no-new-privileges enabled. Deadline descendants stopped before the configured stage limit.
- Independent kernel `populated 0` evidence was recorded for all five started cases, including supervisor SIGKILL without a fabricated supervisor receipt. Expired context had no payload/start receipt and no termination claim.
- Private final receipts: `factory/local/advanced-test/supervisor-probe-09235079bd56489abed8674c104e6f60/`; an earlier complete event-driven run also passed under `supervisor-probe-cced8df24c6a45c98f94a4aa644c6e3c/`. Public summaries contain no payload transcript or credentials. Exact generated container IDs and deployment/role labels bound cleanup.
- Earlier attempts exposed a readiness-file race and polling that missed the empty transition before cgroup removal; fixed file-existence handling and used kernel event notification. Those missing observations were retained as missing evidence, never promoted to proof. An initial fixture output-directory mode check also refused before launch and was corrected to check the private run directory.

These are standalone synthetic verifier component fixtures, not full T040
isolation acceptance or factory runs. The fixture's bounded log driver and
receipt-printing flag differ from production log-none profiles. No quota
provisioning, provider/GitHub requests, workflow imports, ordinary task execution
or operational adoption occurred. Full 1,790-second execution/cleanup, OOM,
agent model-only networking and executor startup/mount integration remain for
later tasks. T030 is component-complete; T027 and T031 onward remain tracked.

T030 source SHA-256:

```json
{
  "factory/containers/supervisor.py": "3fef51d09011f6dad777d98d8925373a71a8dff7e23b4f524ef46a61a8cb54b6",
  "factory/executor/termination.py": "d85a873911e0958dc5149fef3a6d7dfd9ec7957cc44843a7199229795369a5fe",
  "factory/executor/profiles.py": "bc3376f7b48333484931d992a6ec8752bd0c6f1a04e1f21928ca6df3a03e6c86",
  "factory/tests/advanced/probe-supervisor.py": "b90f420bb5895b20d630132e9c8f19339989188afaf6847d7aa3a9c8e0b30e6c"
}
```


## T031 — network components in progress

Added `factory/executor/network.py`: trusted exact gateway identity/readiness,
per-job internal IPv4 bridges, durable creation intents before Engine writes,
exact immutable network labels and endpoint checks, gateway address policy,
and no replay after uncertain creation/connect. Only the gateway and registered
job container may be members. Gateway endpoint or network changes retain holds.
Engine prepares the network before trusted storage context resolution.

Added image-owned `factory/containers/network_filter.py`: fixed absolute nft
binary, no shell/inherited credentials, bounded installation, inet input/output
and forwarding default-deny. Output filtering precedes destination NAT; the
only outbound allowance is the exact gateway IPv4 TCP port, with established
reply allowance. No DNS, IPv6, UDP, loopback or general egress allowance exists.
Supervisor installs the filter before the start handshake/payload and removes
NET_ADMIN from its own bounding/effective/permitted/inheritable sets, verifying
the result. Child capability removal remains independently enforced.

Seven component tests passed for strict policy rendering/installation failure,
bridge reuse, gateway readiness, foreign members, immutable gateway changes and
lost network acknowledgement. Engine and filter installation are fakes in these
checks; no host firewall was changed and no model/GitHub request was made.

T031 remains unchecked: pinned agent image must supply nft, the trusted launch
resolver must bind the network policy, and real per-job connectivity/IPv4/IPv6/
DNS denial and capability teardown must pass on the isolated daemon. The broad
T040 isolation gate also remains pending. No Compose deployment or operational
workflow adoption occurred.

Working-tree source SHA-256:

```json
{
  "factory/executor/network.py": "35cf6aa2f30d63f9b56731c9e0b56393d3b68aa8113affe897c4bf0d3e5e8874",
  "factory/containers/network_filter.py": "5c910b5820c805a1e4a1360c2869487b0ad9e88a706fcc148f5395788f0f8202",
  "factory/containers/supervisor.py": "8fd47a8de11a32e92a5261b932221d72ae7fbd1e92b1087f1a491c164a1847df",
  "factory/executor/engine.py": "825f9b1fd844ccb607ec70ed71ab01fa3c8bcd9b21746f5088cac0ff7d2b48ae",
  "factory/executor/tests/test_network.py": "4a3891cb5f18de35e2a1dc92bad1b4c2c7acd3d5601a87c1a6e92ecd07d25bbc"
}
```


## T031 — component implementation and native checkpoint

Completed the network component and protected-policy binding. `Storage` requires
a trusted network-policy callback for agent staging, refuses resolver-supplied
network policies, stores the exact policy in protected context and holds if the
gateway changes. Engine revalidates the network before start/acknowledgement
and rejects extra agent network attachments. Verification remains network-none.

Actual checks on 2026-11-30, uncommitted tree based on
85be352a9f8b135dd6da2417e917a165167c957c:

- Checklist remains 16/16. Executor suite: 63 methods passed; real-ASGI/client suite: seven methods passed. These include seven network contracts and a protected-policy-change storage regression.
- Native `probe-network.py` passed twice using the real Networks/UnixHTTP adapter and real supervisor/filter on rootless `factory-isolated`, Fedora 45, Engine 29.10.0/API 1.57. Final private evidence: `factory/local/advanced-test/network-probe-518605b5340e48c480540d52ab96701a/evidence.json`.
- The credential-free fake gateway listened on 8080 and 8081. The UID-2000 payload received the synthetic response on policy port 8080, failed to reach gateway port 8081, and received no reply from embedded/bridge DNS, bridge-host, loopback or IPv6-loopback probes. Neither payload nor supervisor retained NET_ADMIN in any checked capability set. These unavailable-destination negative probes are not substitutes for the complete hostile-service matrix in T040.
- The synthetic image used pinned Python base digest `392307d22300de8b5986851a12d9176dfc0fc073e65bf6523ebd7dcbeb23564e`, installed nftables during the build and recorded the final image ID in private evidence. Probe checked baked supervisor/filter SHA-256 against current source. This fixture image is not a production pin or the finished Codex agent image.
- Initial native attempts held at gateway connection: the adapter's success handling was corrected to accept Docker's empty 204 acknowledgement, and the fake gateway was moved from network-none (which Docker cannot attach to a bridge) to its infrastructure bridge. No payload launched on those failures. The first failure left an empty network because fixture cleanup lacked the partial-created lookup; inspected its exact labels/ID, removed it, and fixed that cleanup path. Subsequent runs cleaned their scoped containers/network.
- No host firewall changes, credentials, provider calls, GitHub writes, ordinary task runs, operational workflow imports or default-context changes occurred. Only per-container namespace nftables rules were installed.

T031 is component-complete. The production agent image/service wiring follows
in T032–T039; broad hostile/control/cross-job/public egress acceptance remains
in T040. Earlier in-progress notes above remain as test history.

Source SHA-256:

```json
{
  "factory/executor/network.py": "916c5968401e4bbb1646e756888b46f54156eaf85a24c6c74637f526362f089d",
  "factory/executor/storage.py": "dffba1634a8bc4b1d910f91bd572d739c26b3795cd43d1d45783ee22dc31e1cc",
  "factory/executor/engine.py": "b378c55567fc38fb9ecbf519a9728c50835e0a4c0bd92475162408e9850a2def",
  "factory/containers/network_filter.py": "5c910b5820c805a1e4a1360c2869487b0ad9e88a706fcc148f5395788f0f8202",
  "factory/containers/supervisor.py": "8fd47a8de11a32e92a5261b932221d72ae7fbd1e92b1087f1a491c164a1847df",
  "factory/tests/advanced/probe-network.py": "c1012c9c723ca87451d5689dd7a0b70a815986671e861e557ef4019da7702c4f",
  "factory/tests/advanced/fixtures/network/Dockerfile": "c20c97fb11d26851f23ae212c5173e1003559baaeee129d47c78ddedcd802116"
}
```


## T032 — capability lifecycle checkpoint; T033 started

The existing fixed-upstream gateway (T025 compatibility evidence) is now
bound to executor lifecycle through JobCapabilities. Issuance requires exact
registered agent/deployment/boot identity and expires at the minimum stage,
original useful wall deadline and remaining monotonic budget. Once-only
issuance persists hashes, never plaintext in public status or event records;
plaintext is placed only into protected launch context. Trusted storage refuses
resolver-supplied job capabilities. Reusing a prepared context does not mint a
replacement. Partial or lost issuance remains fenced.

Jobs performs security retirement on every stopped-output recovery path,
including already-collected outputs. Normal and abnormal stopped jobs use the
same durable exact-proof requirement; revocation happens before output
collection. Retirement failure keeps the stopped proof and output/admission
hold; subsequent recovery retries retirement. Revocation is idempotent and
persisted; no token-admin route is exposed. Gateway checks revocation while
streaming, and provider authentication remains trusted-side ChatGPT sign-in,
model gpt-6.1-sol/low, without account/provider/billing fallback.

Actual component validation, 2026-11-30, uncommitted tree based on
85be352a9f8b135dd6da2417e917a165167c957c:

- Capability lifecycle tests passed: exact stage-bound once-only issuance, public-record token exclusion, monotonic expiry, stopped-proof-only idempotent retirement, partial index refusal and interruption of an already-open synthetic gateway stream after stopped recovery. Private capability files and real Gateway validation are used; Engine proofs/provider transport are synthetic.
- Job regression passed for retirement failure retaining stopped ownership and retrying on recovery. Initial lifecycle test setup failed on an incorrect proof-helper import and missing accepted input for a synthetic launch claim; corrected the fixture to use an explicitly synthetic stopped registration without claiming a real launch.
- Gateway suite: 15 methods passed with synthetic credentials/upstream. Prior actual CLI/ChatGPT compatibility evidence remains valid; no new inference or provider request was made in this checkpoint.
- T033 started with a pure-standard-library unprivileged agent launcher. It requires fresh CODEX_HOME, fixed CLI/model/low settings, ephemeral invocation ignoring user/repository configuration, exact internal gateway URL, zero transport retries and fixed output/schema paths. Two pure command-policy tests passed. CLI `danger-full-access` permits edits/commands within the externally bounded job container; it grants no extra container/host capabilities. Images and actual launcher acceptance remain pending, so T033 is unchecked.

T032 is component-complete; production process construction/read-only volume
mounts, full gateway-network integration and acceptance remain in T034/T039/
T040. No credentials, workflow imports, ordinary factory runs, service startup,
provider/GitHub writes or operational adoption occurred.

Source SHA-256:

```json
{
  "factory/executor/capabilities.py": "56665e52fb8a0eb239117de61ee9828c632ab8b5d087b0cf81d97e8a6fe8165c",
  "factory/executor/storage.py": "9fe0098abc540d2868297d68862c68b996deee15aba8746563cb02d26284f456",
  "factory/executor/jobs.py": "1449309599ccb2c9b1ac6d03c8ce02f5eb1293176a723d26aeb472040bebda74",
  "factory/executor/engine.py": "6bfea6dbec6eff7b429c6a35de544ba9702f567970d93ebae054dc406583e9aa",
  "factory/executor/tests/test_capability_lifecycle.py": "0dbfce7ca3cc2ae28b04d1307328b7489f63e4cab86909a4d53b4ae215e5c355",
  "factory/containers/agent_launcher.py": "f167ddc5e939215edaf7fa7610025cec6b7246d17b15b294f8a1814a75789dbe"
}
```


## T033–T034 — offline images and service packaging batch

Built agent/verifier/executor/gateway images on rootless `factory-isolated`
from T003's pinned Python/Node bases. Builds used `--network=none --pull=false`.
Preparation copies explicit reviewed source, schema and three hash-pinned
Codex 0.172.0 musl binaries; Python uses the existing requirements hash lock.
Ten Debian nftables dependencies have exact version and artifact checksum pins.
No host home/authentication, repository Git metadata or credential file enters
the build context. Agent and verifier include the locked Python dependencies
and pinned Node 24.19.0; verifier includes the fixed protected harness path.

Native component outcomes (2026-11-30, uncommitted tree based on
85be352a9f8b135dd6da2417e917a165167c957c):

- Final image/startup checkpoint: `factory/local/advanced-test/image-check-8d263d2de2fc4c97b66017cd7b133f33/evidence.json`. CLI version passed at UID 2000 with no capabilities; verifier ran one passing unittest and produced the machine report. Gateway health passed with synthetic credentials and network-none. Executor health passed paused with read-only config/Engine/proc/cgroup mounts and no jobs. Mutable state/storage/capabilities were separate mounts.
- Native image network and actual launcher probes passed: `network-probe-8ec2c47cf31947669175dba63c9d4dbe` and `network-probe-480416596d9146178a4bc06c58a39c1d` under the same ignored private directory. Launcher used a fresh coding home, exact gateway URL/capability/model/low and made exactly one request to a synthetic HTTP-400 endpoint; failure was preserved, without retry/provider fallback or inference. Network check retained the prior fixed-port/DNS/capability assertions. These probes do not substitute for T040.
- Combined regression checkpoint: 74 executor methods, seven runner/client API methods and 15 gateway methods passed (96 total). New startup checks reject extra credential fields and prove configuration alone cannot open admission. Checklist remains 16/16; `git diff --check` passed; no extension hooks file exists.
- Initial offline preparation lacked a cached wheel; fetched only against the existing hash lock. The sandbox's cache-lock denial was resolved with scoped escalation. First agent build found missing libedit2; completed the exact transitive OS bundle, verified all ten checksums and rebuilt offline. Native fixture development exposed an inherited image entrypoint and a local argument-name collision; corrected these before the final passing checks. No failed probe was counted as acceptance.

Executor packaging now constructs the reviewed Engine/network/storage/capability/
kernel adapters, serves recovery while paused, owns one service lock and performs
bounded reconciliation. Private launch policies select commands; task context
cannot select host paths/daemon/network options. Gateway owns provider auth and
fixed upstream only. Both have bounded private health entry points and suppress
credential/configuration error details. Production readiness, shutdown/cutover
and runner dispatch integration remain T035/T039/T045 onward; no preflight is
fabricated to open admission. Native executor smoke uses synthetic session
identity and trusted read-only kernel/control mounts with SELinux labeling
disabled and host cgroup view. Jobs receive none of these mounts/authority.

No provider/GitHub writes, ordinary jobs, workflow import/activation or operational
adoption occurred. Scoped test containers/networks were cleaned up; development
images remain for subsequent integration. This checkpoint closes T033/T034.

Image identities:

```json
{
  "agent": "sha256:fe0e391f24834887140b016c024fc31a74826b452e95fba95e3e5ab0d609bfd7",
  "verifier": "sha256:072cd30f3e10b0415db5bb946cf95bc6773d3c8bea57ad514c2d3fd73b09576f",
  "gateway": "sha256:0a2e9e935efcc9fc69f20485a8d1b0d9aa78b421739a6d84cd54723dbfa4eed6",
  "executor": "sha256:9048efd6cb173c08b95e09b79cf5a08799daa48807d27d5eeef11080796f0ade"
}
```

Source SHA-256:

```json
{
  "factory/containers/agent.Dockerfile": "9947be9b6dd59204625a3b010b5f1706887c94500b462437729e134d986b072a",
  "factory/containers/verifier.Dockerfile": "190d311b24ae966cf416007d0b1270053e1d2da7bb7a030969a5613d2e395efe",
  "factory/containers/executor.Dockerfile": "720c750be42d2a2f7854fcb35fdf938b66751c80458e9861387bca2c97608afd",
  "factory/containers/gateway.Dockerfile": "195588c08263311325221423eddd9449163aadab4b23d318f2f138e31af2a990",
  "factory/containers/prepare-image-context.py": "46d2fe0bcb7b6f7b4087e8763e9fd27a4ec9f180f6c6b61f48a26dc483c364c1",
  "factory/containers/fetch-image-packages.py": "6224d1f0624aa92152a078600f7f15cb9d01457819e58e4128c3b8351625d0f1",
  "factory/containers/os-packages.lock": "feb4b0b66872eb2ddd3671ab837b24a58db089198dfdbffa31ee280b6ba9b281",
  "factory/containers/os-artifacts.json": "9b60c5113f521ffb8f29f8b26bf1ce0b40e03d2ded9c3281d960163a21c9c671",
  "factory/executor/runtime.py": "0498fe106c42e9470ab971c8042764d5f6e7b769df67ade5b57327f85ddf68a9",
  "factory/executor/__main__.py": "5a0ff593f4c97ccdff84693cef8e4ff0f8f0a1d38571bfd75c79b1ae3e7a2952",
  "factory/gateway/__main__.py": "ee6367807a4cc6b6ad82818d1b35de8594b9277c0019c2b7c5676924febca220"
}
```


## T035 — runner/executor dispatch and recovery; T036 transport started

Completed the component graph through AdvancedRunner, DockerCodex, StageExecution,
AdvancedDispatch and DockerServices. Startup pauses admission and holds a private
exclusive controller lock; scheduling claims once and runs orchestration in one
trusted thread. Coding/tests use only artifact/executor APIs. No host Codex or
systemd fallback enters the advanced graph. Original deadlines remain intact;
agent stage caps now apply, and reconciliation uses a context-local request
budget without changing execution identity/deadline.

Docker recovery reads every registered job reference, requests exact stops for
cancellation/expiry/interrupted ownership, and requires all proofs. It leaves
active controllers alone between stages, never restarts lost work and never
infers success from termination. Late proofs append stop-recovery provenance
and retain interrupted outcomes; existing effect/owner holds are preserved.
Unclaimed cancelled work uses explicit not-dispatched evidence, without fake
systemd fields. Legacy history and recovery code remain intact.

Fixed an integration gap: protected verifier metadata and supervisor receipts
now produce immutable suite receipts alongside stopped output snapshots. They
bind argv/cwd/image, timing, exit/signal/timeout and private log hashes; changed
receipts fail replay. Runtime requires an exact protected suite match. Multiple
reviewed suites may share an image through distinct image/policy profiles.

Actual checks, 2026-11-30, uncommitted tree based on
85be352a9f8b135dd6da2417e917a165167c957c:

- Full runner checkpoint: 184 total, 183 passed, one existing 30-minute legacy host-deadline test skipped. Executor checkpoint: 76 methods passed, plus eight real runner/client-ASGI boundary methods. Broker kernel: ten methods passed.
- Two new complete worker/client/executor-API/storage journeys passed using a synthetic Engine and disposable Git store: exact stopped candidate verification before push, and verifier OOM/abnormal proof without a supervisor receipt yielding Stuck with both stopped proofs and no push. No payload/model/GitHub operation actually ran in these fixtures.
- Nine recovery/composition methods passed: once-only queued dispatch, all-job restart proof, active-controller preservation, cancellation, missing/foreign evidence, typed not-dispatched result, late-proof append-only recovery, preserved unknown-effect hold and paused/exclusive advanced controller construction.
- After final authentication hardening, five broker-boundary and nine recovery methods passed again. Duplicate Authorization is refused; configured runner credential roles must have distinct values. No broader repeat was needed after these focused checks.
- Executor rebuilt offline from current sources and native paused startup/image checks passed: `factory/local/advanced-test/image-check-3a958c957e16472f87ac42847fe3ba21/evidence.json`. Prior agent/verifier/gateway image identities remain unchanged; the executor pin was refreshed. This is service startup evidence, not real-job/quota acceptance.
- New recovery tests first failed on missing adapters, then passed. Receipt/budget test additions initially needed placement before unittest main guards. Direct sandboxed ASGI checks stalled; scoped outside-sandbox checkpoint suites passed. Checklist stays 16/16, `git diff --check` passes, no extension hooks file exists.

T036 also has a fixed `api.github.com` TLS REST transport and optional typed API
POST/receipt GET endpoints, tested only with fake TLS and synthetic tokens. No
redirect/proxy/retry or arbitrary route is exposed; duplicate JSON/overflow and
paused/default-denied writes fail closed. Existing immutable broker intent and
no-replay semantics remain. **T036 is unchecked**: independent live source/effect
authorization, complete token-role custody and production wiring still remain.

T035 is component-complete. Advanced CLI/service admission and shutdown are
T039/lifecycle work; full real isolation/quota and genuine-task acceptance remain
T040 and owner gates. No ordinary task, GitHub/provider network request, workflow
import/activation, operational deployment or automatic merge occurred.

Source SHA-256:

```json
{
  "factory/runner/factory_runner/codex.py": "dce59296e302be245665d9d52ddc526b9de676b127dd592dda2b170b3cb169fd",
  "factory/runner/factory_runner/services.py": "58891407caf07f1a97b1d8e4d76d35040d1d33834a5f3c04f010dd9045635ccd",
  "factory/runner/factory_runner/reconciler.py": "e56f3f0e81c883d1d9d8c3d1a580063b771a247faaf6c31a7fc67e3a47de8bd3",
  "factory/runner/factory_runner/worker.py": "0f708572588ef0be5a5bb8d81d04d8948aa29207d09f3196d234113c6c1cb7df",
  "factory/runner/factory_runner/ledger.py": "2dfc3bc9aa8c98ff87e2a328189fcb193e683241987a2553e7f3e3b147361dc7",
  "factory/runner/factory_runner/executor_client.py": "a6d05b318e541c381fd5aa3a2dcdc51bc25394184302e5938712f528717cffab",
  "factory/runner/factory_runner/api.py": "b397bde830b39bac4b2de038add84c45969cdc8a077283d2dbcaff1e39211044",
  "factory/runner/factory_runner/github_broker.py": "6fa42b5473964fc80c397475cd508d16df9fd42297d7af65f8a834f7c22a56d5",
  "factory/executor/runtime.py": "a4eaf14eadd0a692b3ff94eca45ac4c844fb1765e8f8acc1df423626da0bde9d",
  "factory/executor/storage.py": "5fb0c68e0c30eeeb1bde65ae4f490af10ae91c069bbe4c57e0e77cdad0bf2fe9",
  "factory/executor/registry.py": "b6c75ed6ffd07d7206cdb6aa1b1ed1ca210845385ec5aa4c03b7e620c1eacb9d",
  "factory/executor/profiles.py": "62719b2ebeea911cb7fdf85e85b5abdc494c3d71a6b68f3616600e902b998a3f",
  "factory/executor/engine.py": "7ffb399828c92535929e586f707424cf90e90c7bbb2b1bee541b3b54eb92cb64"
}
```


## T036–T038 — broker custody, workflow and mapper batch

Completed fixed-origin REST/Git credential custody and independent write policy.
Runner alone reads the separate GitHub orchestrator and Git transport files.
The Git helper only releases its token for the exact HTTPS repository; redirects,
other protocols/hosts/repositories and readable/symlinked secret files are
refused. Write authorization rereads bounded GitHub snapshots and runs the fixed
trusted Node planners with a credential-free environment; task/model code never
runs there. Pending effect, generation/source/owner, verified candidate, scoped
answer and current labels must match. Partial refinement/tracking state retains
a durable broker guard lease. Confirmed final transitions retire that lease.
Unknown writes never replay. Historical transition keys are retained as holds
rather than allowing a new identity to repeat an old ambiguous write.

All four inactive source workflows now use typed runner-broker operations with
runner bearer references. No GitHub n8n credential remains. Native-safe wire
`parameters` normalizes to canonical stored `arguments`, preserving old receipt
hashes. Dispatch responses expose the checked HTTP/data envelope and receipt
headers, without arbitrary forwarding. Pagination updates typed body fields and
request UUID together, bounded to 100 pages. New reservations are v2 Docker
tasks with an explicit protected policy hash; historical predecessors require
reviewed migration. v3 tracking and changed-scope question recognition were fixed.

Operational/test mappers now have explicit advanced mode, internal Compose runner
origins, two saved n8n roles, separate advanced output directories and private
files/manifests. Isolated copies require a separate repository/owner and exclude
operational tables/credentials. Repo/owner remapping includes nested pagination
expressions. Legacy role/destination rejection remains tested separately.

Actual checks (2026-11-30, uncommitted tree based on
85be352a9f8b135dd6da2417e917a165167c957c):

- Full runner checkpoint: 198 total, 197 passed, one pre-existing 30-minute legacy host test skipped. This includes real trusted-planner/SQLite journeys for refinement, independently approved Building, verified PR/result/QA publication, owner-merged tracking, unchanged-scope answer-derived approval, source/owner changes and separate token roles. GitHub state/transports are synthetic; no external writes or credentials are used.
- All 109 broker nodes passed structure and independent Python closed-operation planning. 265 explicit parameter fixtures prepared; pinned n8n 2.48.8 VM passed 267 checks (including two retry waits) in network-none containers. These are parameter compatibility checks, not live workflow runs.
- Regression: 35 refinement groups, 25 tracking groups, question/attempt pure protocols, 12 generated workflow scenarios with real SQLite/API, and four advanced collector scenarios passed. Graph test transport decodes typed operations into fake external calls. Legacy runner scenarios explicitly use a test-only v1 reservation/URL copy; actual v2 source parameters and API are checked separately. Verified additive Flagged, lost PR/Flagged acknowledgements, no duplicate write and removed-Flagged refusal remain covered.
- Both mapper checks passed: 14 advanced/legacy mapping groups, plus both public CLI targets, private manifests/permissions, selected workflow output and read-only stale/missing checks. All four generator consistency checks and foundation/legacy characterization checks passed.
- Native evaluation first rejected the reserved `arguments` property; changed only the wire alias and pagination fields, then reran all four actual VM checks. Source policy tests exposed order-sensitive label comparison; switched to label-set comparison. Mapper tests caught unmapped repository strings in nested pagination; corrected recursive parameter mapping. No failure was counted as acceptance.

T036–T038 are component-complete. No import/activation, operational task, provider
or GitHub network request occurred. Admission remains closed pending T039. The
full-duration synthetic supervisor fixture was started separately with original
1,800-second / useful 1,790-second budgets while implementation proceeds; its
outcome is pending and is not claimed here. US2 real-isolation/acceptance gates
remain tracked in T027/T039/T040/T041.

Source SHA-256:

```json
{
  "factory/scripts/broker-policy.cjs": "4b883a0f69a962cfd9f6397b7b188aae99b66a24b5182b6e2eebea93e4a48a23",
  "factory/scripts/broker-runtime.cjs": "6fdf814e4fe003097acbf338a578a8dd784c12c802c08bdf5490b527353624e5",
  "factory/scripts/broker-workflows.cjs": "7e541e1022d5d36a15babb759c7d98041637a8424a4e59b0df318e6b8ce52441",
  "factory/scripts/build-refine.cjs": "d24c0d3cd32d6d2ab8e1f392a23b4f104b2418074af5fc8b7da59380a1fdded1",
  "factory/scripts/build-reserve.cjs": "4e053714bd9f80547cc040fb337495754f0458ffc8542824fb34fce677d5aebb",
  "factory/scripts/build-collect.cjs": "c3eda845a88f50e22ef84c134475b151a986ccbec1419abbab63bb80ca21d14c",
  "factory/scripts/build-track.cjs": "508a7ec195869f7405f9d1a08d7d1913336db32ec3c7c77745b73be74b16b0a8",
  "factory/scripts/map-workflows.cjs": "47f6242abb2479ab876c200739c6a1d82d55f33ee5752a19e73aec67f20de938",
  "factory/runner/factory_runner/broker_policy.py": "b9612aae7c4c416f4b69cb0f6d8cd292195ab01b6d6d69912c708f6fc166e0d5",
  "factory/runner/factory_runner/github_broker.py": "f34cf90c679d17374e29b6cf7a8215cf96d43620f9ca58575faf6c35f0d451fb",
  "factory/runner/factory_runner/github.py": "dab58951d66bf7f91188185a9308c7eb78d41d30d859279325f20af936f7a2ff",
  "factory/runner/factory_runner/git.py": "2b0c278847af63b3d0703bd24ff9d78108fce3a6667fc0ae23f1634ffcc5ac5c",
  "factory/runner/factory_runner/git_credential.py": "53084c9cf6fb9c42d69f68a106df10da1c79af92acf464dec03c548250285332",
  "factory/runner/factory_runner/worker.py": "81256a760a8e3b7cf78bc9b4b9f228fbe10849c7524e75651d8fd2faaa145e38",
  "factory/runner/factory_runner/api.py": "d3197ecbb7e47b54f9500608c4c5ae1e7b8a32cf9528a932c4b5cf6eb781fa90"
}
```

### Admission evidence checkpoint (2026-11-30)

Implemented `factory/executor/preflight.py` and optional private `preflight_file`
configuration. Every readiness evaluation rechecks live daemon/session identity;
complete positive probe receipts must match the execution package and boot, be
no older than 300 seconds, and cover limits, quotas, inspected profiles, both
network deny boundaries, gateway allow, payload authority, termination and model
compatibility. Missing/expired evidence leaves recovery health available with
admission false. This is the validator, not a probe producer: T039 stays open.

Validation: locked Python executor suite ran 81 tests, all passing. The initial
sandbox run could not bind four temporary Unix-socket fixtures; the scoped rerun
permitted local test sockets and passed. No live Engine/provider calls were used
by that suite. Quickstart custody descriptions now reflect completed T036–T038.

The full-duration supervisor fixture completed with budget 1790 seconds, exit124,
passed=true and independent_termination=true on `factory-isolated`. Private
receipts: `factory/local/advanced-test/supervisor-probe-dae4ac8e0c1d45bc9f50bb1faf23e3eb/deadline`;
controller log `/tmp/factory-long-deadline.out`. This confirms the synthetic
supervisor deadline only; it is not full isolation/quota or real-task acceptance.

### Runner/executor readiness integration and provisioning boundary (2026-11-30)

Added the authenticated executor `/v1/readiness` read and bounded runner client
method. The route requires positive admission and no unresolved executor jobs;
its package contains reviewed profiles/launch policies, not private paths or
credential values. `advanced_execution_package` derives stable image/policy pair
keys from the independently reviewed verification policy, including separate
suite identities when verifier images are shared. `advanced_preflight` checks
private paths/separate secret roles, ledger schema, actual four-workflow hashes,
executor deployment and exact derived image/command/environment/resource package.
The production advanced runner uses this preflight by default while startup
remains paused. Legacy Ubuntu/systemd preflight remains separate and unchanged.

Validation: locked Python 3.12.14, runner suite 204 tests (203 passed, one existing
legacy full-duration skip), executor suite 82 passed, and `git diff --check`.
Logs: `/tmp/factory-readiness-runner-native.out` and
`/tmp/factory-readiness-executor-final.out`. The first sandbox runner invocation
stalled at its fake ASGI/threadpool fixture; its exact process was terminated and
a 90-second bounded scoped rerun passed in 4.2 seconds. Temporary Python tooling
was reconstructed offline from the existing hash-locked dependency cache because
the previous `/tmp` environment was absent. These are synthetic transport checks,
not native isolation acceptance. Current images must be rebuilt before adoption.

Read-only `factory-isolated` Engine inspection confirms daemon
`8441f4ef-2fe9-4e76-a73d-91ed746fecf6`, rootless/cgroup-v2 and advertised memory,
PID and CPU quota support. Advertising support is not enforcement proof. `/home`
is btrfs. `sudo -n btrfs qgroup show /home` could not inspect quota state because
sudo requires the owner's password. No quota settings, mounts, services or
operational resources were changed. Requested owner-run read-only quota status;
no prepared quota pool or positive EDQUOT result is claimed.

T039 remains unchecked for trusted native evidence production and acceptance.
T027/T040/T041 remain open. The task plan explicitly gates lifecycle/Compose
phase implementation on T041; this provisioning boundary is not bypassed by
checking those tasks off or substituting declared quotas for kernel evidence.

### Paused Compose packaging and restart milestone (2026-11-30)

Owner clarified that quota provisioning blocks native acceptance/admission, not
paused Compose scaffolding, and authorized continuing that implementation. The
task plan records this scheduling exception without closing T039–T041.
T044–T045 are checked; remaining lifecycle/migration and adoption tasks stay open.

Implemented the trusted runner image and separate `--advanced` CLI, paused
startup/exclusive controller lock, recovery health independent of admission,
read-only preflight, pause/inspect/drain, bounded controller dispatch closure and
SIGTERM cancellation/reconciliation. Legacy host execution/recovery remains
separate. Advanced resume and migration/backup/export are explicitly refused
until implemented. Executor shutdown independently records intent, attempts
exact registered-job termination and retains uncertain outcomes. Dynamic-job
shutdown acceptance remains unrun.

Added `compose.advanced.yaml` and the separate test overlay. The original base
Compose file is unchanged. Only executor receives the rootless Engine socket,
CHOWN, and read-only kernel evidence mounts; provider auth belongs only to gateway.
Services use reviewed immutable image references, bounded logs/resources,
private control networks, health/dependency ordering and explicit stop grace.
Operational n8n storage requires an explicitly named existing external volume;
the test overlay uses a fresh UUID-derived volume and loopback editor port.

Actual checks and failures:

- Runner image initially failed its offline Git capability check. Fetched Git
  2.39.5 and 17 runtime dependencies from signed Debian bookworm metadata in a
  disposable isolated-daemon container, then pinned all 18 package versions and
  SHA-256 files in `runner-os-*`. Offline runner and executor builds passed.
- First paused fixture failed because its fresh candidate directory was not a
  bare Git store. The driver now initializes that trusted disposable store.
- The first strengthened shutdown-history check exposed control services being
  classified as malformed dynamic jobs because they shared `factory.deployment`.
  Moved control services to `factory.control-deployment`, retained the strict
  job inventory namespace, updated gateway verification and rebuilt executor.
  No orphan fingerprint was deleted or rewritten to make a run pass; each rerun
  used fresh separate state. The failed histories remain retained privately.
- Final `probe-compose.py` passed two four-service startup/down cycles, retained
  an append-only runner sentinel across restart, verified complete executor
  shutdown observations and confirmed no service containers remained. Receipt:
  `factory/local/advanced-test/compose-probe-56dc8a08c3dc454ab3cf2eba176160ab/evidence.json`;
  controller log `/tmp/factory-paused-compose-final2.out`. All credentials were
  synthetic, no JSON was imported, admission was false, and no dynamic jobs or
  upstream requests were executed. The only test overlay delta is faster health
  polling plus separate test naming/storage/editor port.
- Actual merged operational/test Compose boundary checks passed. Runner suite:
  207 total, 206 passed and one existing legacy full-duration skip. Executor suite
  initially 84 passed; the added control-vs-job gateway regression also passed.
  Focused lifecycle tests cover durable pause, cancellation-before-stop,
  retained uncertainty, bounded dispatch closure and shutdown records.

Updated operations/runner/factory/test-preparation documentation and image pins.
This proves paused control-plane packaging, not quota enforcement, dynamic-job
teardown, copied-state/encryption migration or real advanced task acceptance.

Owner supplied `btrfs qgroup show /home`: quotas are disabled. Prepared
`factory/scripts/provision-test-quota.py` as a default read-only plan and explicit
sudo-only apply tool for a new bounded filesystem. Its plan mode and Python
compilation passed; privileged apply is unrun. The proposed isolated prerequisite
uses deployment `2b21b576-0dde-45ce-8c37-544a327432c3`, a fully allocated 2 GiB image
and eight 64 MiB slots; it does not enable quotas on shared `/home`. Native EDQUOT
and full resource/network/profile checks remain required after owner provisioning.

Source SHA-256 for the paused packaging/provisioning checkpoint:

```text
14b3d50bb99facc6e3d4c7bc0becb604a7e789ff20faa467880098ced01fc8ac  factory/compose.advanced.yaml
b5f9720d4f31a6a707997d33d033a5e4b2d3ee9c6c93f231db412be5b0032830  factory/compose.advanced-test.yaml
b03e594484aad664c3d252475fe7033c113756a809f48f88b01864e10785a27f  factory/containers/runner.Dockerfile
93d529f93603d88fbc0a1d5b6d4eb3acf92f4eaab51568e5ae254317089d55e6  factory/runner/factory_runner/advanced_main.py
be216138c0ba8b60a995b3481231ecd2c5c9cc6628671439388a5e40f77bf0d1  factory/runner/factory_runner/lifecycle.py
439a456032399adf2f3b208bfd17cd088a63aedc9278085718c3dcac145147fa  factory/executor/runtime.py
62f326827dad75d6d3b262a61e1d29f14ccf1661577b8c62ac907bd65e7bb878  factory/tests/advanced/probe-compose.py
fc462d7db39c80616131b30152f6e95641d3ddb72803031d54e19fe2ce17a917  factory/scripts/provision-test-quota.py
```

Final executor rerun after the control-identity regression: 85 tests passed
(`/tmp/factory-compose-executor-final85.out`). Final diff whitespace check passed;
no implementation extension hooks are registered. Task status is 39/59 complete.
Privileged provisioning remains the next owner-run prerequisite; no apply action
was taken by the agent.

### Provisioned quota and native execution milestone (2026-11-30)

Owner applied the reviewed provisioner for deployment
`2b21b576-0dde-45ce-8c37-544a327432c3`. The new dedicated btrfs filesystem has
eight 64 MiB job slots; shared `/home` quotas remain disabled. The bounded trusted
host helper returned `quota_denial=EDQUOT`, written_bytes=66977792,
limit_bytes=67108864. This is measured denial, not a declared quota.

Implemented `probe-quota-job.py` and fixed adversarial verifier/controller
fixtures. They positively check the rootless endpoint/daemon, explicit owner pool
identity, installed immutable images, private paths and exact registered cleanup
identities. The trusted network-none controller injects admission only for its
fixed synthetic input; no production API/ordinary task is admitted. Jobs use the
actual Runtime/Registry/QuotaPool/Storage/Profiles/Engine/CgroupProbe/supervisor
path, not a fake Engine. Valid stopped snapshots and append-only receipts remain
retained. Test containers/networks are removed only after exact positive stopped
proofs; unknown identities are never pruned or treated as stopped.

Actual outcomes:

| Check | Outcome and retained receipt |
| --- | --- |
| Native boundary | Seven checks passed: empty payload capabilities/UID2000/NNP; protected file/harness/supervisor authority denied; offline verifier; payload EDQUOT; fork denial below PID ceiling; actual CPU throttling; allowed task edit in immutable stopped snapshot. `factory/local/advanced-test/quota-job-5ffdd11327404749a37f98a69fd2b35a/evidence.json` |
| Memory exhaustion | Real 64 MiB cgroup OOM, Engine OOMKilled=true, exit137, independently stopped descendants and no successful report/verification. Supervisor survived, so this was normal evidence path; it does not prove receipt-free OOM recovery. `factory/local/advanced-test/quota-job-e2b7500d5cd84b3c810c40a2f4924b2d/evidence.json` |
| Executor shutdown | Parent/child fixture stopped by executor's independent bounded shutdown handler; exit143, complete descendant proof and retained shutdown events. `factory/local/advanced-test/quota-job-c86ea21cd7c24b12bc6a2d9248c288e5/evidence.json` |
| Real model-only task edit | Pinned agent CLI used GPT-6.1-Sol low through the implemented gateway and ChatGPT sign-in, wrote exactly the synthetic requested file, returned a schema-valid result and stopped. Capability was denied after stop. `factory/local/advanced-test/quota-job-edf37fbef87a456bbfa8c434e0832e44/evidence.json` |
| Empty daemon restart | Verified there were no containers at all, actual socket peer belonged to the exact rootless user docker.service, then restarted that service once. Old process/session was refused and daemon ID stayed stable. No default/rootful daemon was changed. This does not claim live-job interruption coverage. `factory/local/advanced-test/daemon-restart-a52caa7617974ee693d7e0f1e82d7c2b/evidence.json` |
| New kernel-bound session/native job | Seven boundary checks passed again through the updated production session validation. `factory/local/advanced-test/quota-job-bbed2a9f09354063a0374f407227ec6c/evidence.json` |
| Updated paused Compose | Two startup/down cycles retained runner history and complete executor shutdown events with fresh kernel-bound markers. `factory/local/advanced-test/compose-probe-829bc924b57d4f30869ce1a779f41c37/evidence.json` |

Failures and corrections are retained:

- Before native launch, corrected output-directory chmod to occur before CHOWN.
  The executor needs CHOWN, not an extra FOWNER capability. Native execution
  subsequently used the production minimal profile successfully.
- First boundary fixture treated read-only EROFS as an unexpected exception.
  Six tests passed and authority denial errored; the assertion now accepts only
  EACCES or EROFS for the protected harness. Its failed stopped receipt is retained
  in `quota-job-10a2380335c14df389ab8fb34bc84d01`.
- The next job passed all seven tests with exit0, but its controller attempted to
  extract a snapshot into an already-existing temporary directory. Corrected the
  driver and independently validated the retained stopped snapshot/source through
  `--readback`, with zero new launches. Receipt:
  `quota-job-22a9fb23bc62417b95cfd845f085cce5/readback-evidence.json`.
  A subsequent fresh end-to-end controller run passed normally.
- Found that a random private daemon-session string alone would not detect a
  same-boot daemon restart. Added `daemon_identity.py`: bootstrap captures actual
  SO_PEERCRED dockerd PID/start ticks/command and boot ID, and the executor checks
  that exact live host process on every identity check. Old three-field/random
  markers now fail closed; historical job receipts are unchanged. Synthetic tests
  cover PID reuse, missing/wrong processes, tampering and boot mismatch.

Provider auth was copied only into the trusted gateway's owner-only test directory,
never agent/controller mounts, build contexts, bundles or public logs. The copy
was removed after the gateway stopped; original sign-in was unchanged. All model
output/transcripts remain private. No GitHub write, workflow import, initial task
approval, PR publication or merge occurred in this milestone.

Validation: full executor suite 88 passed, focused storage suite passed, actual
operational/isolated Compose merge checks previously passed and final diff check
passed. Executor image was rebuilt offline from the credential-free context;
current digest/source/context hashes are in `factory/containers/versions.json`.
Unchanged generator/workflow/runner evidence remains valid and is not rerun merely
to inflate check counts. T046 implementation is checked using unit lifecycle,
native reaper and Compose entry-point evidence; T051 combined live-job Compose
shutdown/migration acceptance is still open. Full T027/T039/T040 acceptance remains
open for remaining adversarial canaries, live interrupted-daemon/controller
journeys and trusted production readiness aggregation. Seven pool slots are
retained; no implicit slot recycling/deletion has been introduced.

Read-only GitHub discovery confirms the earlier designated separate repository
`MBroholm/software-factory-test`, owner ID 202449424. Broad CLI OAuth authentication
is available for discovery, but cannot substitute for the two distinct scoped
runner roles. Prepared `factory/tests/advanced/credentials.md` and ignored private
role-file destinations; requested owner-provisioned fine-grained test credentials.
No token values should be sent through chat. Those credentials are the next
live broker/workflow test prerequisite; operational adoption remains separately
owner-gated.

Source SHA-256 for the native quota/session checkpoint:

```text
075b01fd84adaf66d0bf933273c43000a901b07173d5216ab708f06971a7c2b4  factory/executor/daemon_identity.py
b6730b8f99c5d47d273504ae9a3c35989add3a7c9f54f695b7e00d8ed94a58e6  factory/executor/runtime.py
bcd5d139e3e6b3dafb20b626eeab319e1260b733d593c01c16f52efd54dbaf66  factory/executor/storage.py
395ada4898811b90ef7ed15935fb36f3f883eaf50dac8ca76c4473204ab099f2  factory/tests/advanced/probe-quota-job.py
8aaa55192f0f9644eaf828cf768ca6aec02609154747241424d48e96642790c7  factory/tests/advanced/fixtures/isolation/executor_driver.py
1207b680fecaf981e58307cb337451da28ebeede7133401907542ce8c89f07bb  factory/tests/advanced/fixtures/isolation/verifier_boundary.py
ee845e84fda9ff6ae4c44a5c3338aedf96d72d6b00f0ecbd0f38fcf98081a899  factory/tests/advanced/probe-daemon-restart.py
```


### Scoped live roles and startup recovery — 2026-11-30

Distinct owner-provisioned roles passed scoped REST and Git checks, including
approved commit import into a fresh private bare store inside the trusted runner.
Modern Git credential-helper capability metadata is now accepted without relaxing
the fixed HTTPS host/repository destination. The worker imports only the frozen
base and rechecks approval/source before invoking the model.

The production broker prepared isolated test issue #4, confirmed five journaled
writes and replayed its refinement comment without duplication. The owner granted
approval event 37755229095. Its first integrated attempt reached a safe Stuck hold:
quota-backed startup took 9.318 seconds, exceeding the client's former five-second
acknowledgement timeout. No push or PR occurred. Recovery used the same ledger and
exact stopped proof, published Stuck and released the slot with zero new coding
executions. Original failure, workspace, immutable output and proof remain private
in `approved-task-3dd788d42ba74956a4a87d70b61bdad4`. The exact stopped container was
removed only after its terminal inspection was retained. A fresh owner retry
approval is required by the existing retry protocol; the consumed approval cannot
start another initial attempt.

Startup RPC now permits up to 45 seconds, bounded by the original attempt deadline
and any shorter recovery budget, with no automatic retry. Native HTTP verification
`quota-job-699aef956f08469dab7db8773bc990ff` acknowledged actual quota/Engine startup
in 9.180 seconds and passed all seven boundary checks with exit zero and full stop
proof. Its first mount-only fixture failed before launch and was corrected by
preparing the nested read-only mount point. Runner regressions: 210 tests, one
skipped; executor: 88 passed. No operational adoption, n8n run or merge is claimed.

Additional native fixtures proved SIGKILL supervisor recovery without a supervisor
receipt (`quota-job-22ff3a108c604884979eb317a5f16c0f`) and controller loss followed by
original-deadline expiry and reconstruction with zero new launches
(`quota-job-900d0e7ce2d74b2b802c2c24a0b5f0f9`). Test-only slot retirement preserves
immutable artifacts/receipts before returning the same verified quota subvolume;
production recycling and full isolation readiness remain unimplemented gates.


### Owner-approved retry — 2026-12-01

Observed fresh owner approval event 37799786515 on isolated issue #4. The real
retry planner and ledger reserved attempt `61943a07-86ef-5933-bef9-fd7a4d15f802`
with predecessor `e6da90af-727e-5d75-ac8a-a0a84b5eee59`, preserving original
approval 37755229095 and unchanged frozen source. Actual GPT-6.1-Sol/low/ChatGPT
execution started successfully, inspected the inert workspace, then the provider
reported model capacity exhaustion. The agent produced no valid final report;
the runner retained a failed result, normal stopped proof (exit 125), confirmed
Stuck publication and released ownership. No verification success, push, PR,
model fallback or automatic execution retry occurred. Private model transcripts
and immutable outputs remain retained in the original fixture directory.

The private controller now supports explicit owner-approved retries using the
same ledger and production retry planner, never a new initial authorization.
Historical terminal attempts remain immutable. A future retry still requires a
fresh post-failure owner approval, and may face the same external capacity limit.
Runner regression suite: 210 tests, one skipped. This synthetic native journey
continues not to count as n8n integration or operational acceptance.


### Second owner-approved retry — 2026-12-01

Fresh owner approval event 37801003298 authorized attempt
`ac5ebf54-903b-5de0-87f5-81481c32078d`, with predecessor
`61943a07-86ef-5933-bef9-fd7a4d15f802` in the same retained ledger. Startup
succeeded; the agent received HTTP 502 from the trusted gateway with the bounded
message `fixed model upstream unavailable`. The gateway intentionally discards
upstream response bodies and exception details, so the exact underlying cause
cannot be distinguished from these receipts; this is not evidence that the
previous model-capacity error recurred. The attempt stopped with an independent
normal proof, published Stuck and released the slot. No valid final report,
verification success, push, PR, automatic retry or model fallback occurred.
Provider auth test copy was removed; immutable outputs and all historical
attempts remain private. Fresh approval would be required for another execution.


### Third retry: code produced, verification held — 2026-12-01

Owner approval 37802350805 authorized attempt
`5f7d9556-8261-5235-bc62-174cc442cfac` in the same ledger. Actual configured
model execution completed normally (exit zero), producing the two requested
source/test files and a schema-valid report. No PR or push occurred.

The verifier exited 1 with a machine report containing one failed-import event.
Its Python `-I` launch omitted the project root from module search paths while
discovering child-directory tests. The trusted harness now explicitly adds its
reviewed working directory; a synthetic `-I -B` regression verifies source-root
imports, passing counts and absence of cache files. All 89 executor tests pass
with required local socket access. Verifier rebuilt offline; versions manifest
records the new image. This fix has not been applied to or rerun against the
held attempt, whose original image/policy remain unchanged.

The verifier has a protected supervisor receipt and Docker reports exited/PID0,
but the independent cgroup monitor did not persist a populated-zero observation
before the exact cgroup disappeared. Those facts do not satisfy the existing
independent-stop contract. The registry remains unknown and the original runner
slot remains held; collector correctly refused publication/release. Neither a
fresh approval nor deleting the container may bypass that hold. Retained
workspace, output, supervisor receipt, captured cgroup identity and full ledger
are preserved. This demonstrates an unresolved native fast-exit observation
failure, not passing lifecycle acceptance. No automatic retry, proof fabrication,
terminal-result upgrade or operational adoption occurred. Further recovery and
monitor reliability work is required before another live task execution.


### Contract-aligned recovery and fixed-verifier retry — 2026-12-01

The preceding hold diagnosis was overly restrictive: `contracts/execution.md`
explicitly permits normal stopped proof from the protected supervisor receipt
plus matching terminal Engine inspection. Independent namespace/cgroup proof is
required for the abnormal path when no valid supervisor receipt survives. The
executor incorrectly demanded the abnormal evidence prerequisite for both paths.
It now follows the two-path contract. Protected storage additionally binds the
receipt context hash to the immutable stage-prepared record. Missing, mismatched,
wrong-exit or descendant-incomplete receipts still require independent abnormal
proof or remain held. A regression covers normal recovery with lost cgroup
observation and rejects each invalid receipt. All 90 executor tests pass.

Native recovery of the held third retry succeeded using its existing exact
protected receipts and terminal inspections: both job proofs and immutable
outputs were retained, Stuck was published, and the original slot was released.
Zero new coding or verifier executions occurred; the original failed result was
not upgraded. Exact stopped containers were removed only after archived terminal
inspections. No reboot, history reset or safety override was needed.

The retry planner now freezes the currently reviewed execution policy on fresh
owner approval while preserving source, initial authorization, predecessor and
history. The private retry fixture selects the fixed verifier image and records
current runner/workflow identities. A pure real-runtime regression confirms new
policy selection, unchanged source, original initial approval and fresh approval.
Four generated workflows were rebuilt inactive and all consistency checks passed.
Current runner/executor/verifier images were rebuilt offline; versions manifest
records pins. No new task execution is authorized until a new post-failure owner
approval; operational admission remains closed and full acceptance incomplete.


### Successful owner-approved isolated retry — 2026-12-01

Fresh owner approval event 37803253180 authorized attempt
`d876d0ea-af4a-54ef-be04-463863b18cb8` in the same original ledger and predecessor
chain. GPT-6.1-Sol/low through existing ChatGPT sign-in completed the requested
`normalize_label` implementation and new tests. The fixed, independent offline
verifier discovered and passed seven tests with zero failures/errors/skips.
Both agent and verifier stopped with protected normal receipts; immutable
snapshots and exact policy/source provenance remain private. Runner reservation
is released with no hold; temporary gateway auth copy was removed.

The scoped trusted runner pushed exactly verified candidate
`743e66e38d24ea78f30fdf5a38e023c8daa07d73`, opened
[isolated test PR #5](https://github.com/MBroholm/software-factory-test/pull/5),
published verification evidence and moved test issue #4 to Your QA. Independent
scoped readback confirmed PR head equals that candidate and the PR remains open
and unmerged. Policy hash:
`e6e59efa0fdbfb261d40dcb3bf5846a1e495ac1820933e6034fd9a0d99d66506`.
No existing-test/automation changes were flagged. The complete historical
failures, owner approvals, recovery receipts and successful attempt remain in
`approved-task-3dd788d42ba74956a4a87d70b61bdad4`.

This is a successful designated synthetic native journey using the production
worker/executor/broker/Git transports and trusted private one-issue controller.
It is not a four-workflow n8n run, operational activation, merge or SC-007 genuine
operational task acceptance. Remaining isolation, migration and owner-adoption
gates stay open; no task checkbox is promoted on this narrower evidence alone.


### Owner merge tracking and live denial/interruption batch — 2026-12-01

Observed the owner's merge of isolated PR #5 at 2026-12-01T08:47:37Z, after
independent verification of head SHA `743e66e38d24ea78f30fdf5a38e023c8daa07d73`.
The branch was deleted by the owner. New fixed-scope `track-approved-task.py`
used the production BrokerPolicy/tracking planner and same original ledger to
confirm Your QA → Done for issue #4. Two stable broker requests were persisted
before dispatch. Replaying those confirmed requests performed no duplicate write.
No merge, coding execution or operational workflow activation was performed by
the fixture. Final evidence is `tracking-evidence.json` under the original
approved-task private directory; the transport deliberately does not retain the
merge-commit SHA, so that optional field is null rather than invented.

Strengthened native `probe-network.py` with live positive controls for permitted
gateway port, forbidden gateway port, four control/peer endpoint stand-ins and
an additional other-network peer. Each endpoint answered from the trusted
gateway control; payload could reach only the permitted gateway port. The job
network rejected an extra same-network endpoint during initial fixture setup;
the corrected fixture leaves stand-ins outside the job network and production
endpoint enforcement unchanged. Native pass receipts:
`network-probe-76b685f7abf04c7fa9c2fdc945c5bd69`. No credential, ordinary task,
external model request, operational API, host port publication or host firewall
change occurred. Public DNS/IPv6/host-service positive-control coverage and full
readiness aggregation remain pending.

Added and executed `probe-live-daemon-restart.py --restart` on the verified
exclusive rootless user docker.service. It refused unrelated/pre-existing
containers, accepted fixed synthetic input before launch, and ran a real
supervisor plus background child. After actual daemon interruption, original
registration/deadline were unchanged, restart count was zero, no new job was
launched and the captured old daemon session was refused. Private receipt:
`live-daemon-restart-071eee05967542c8986fbdb49b1fc3db`. The driver's explicit
safety outcome is retained unknown ownership (no successful verification); no
stop proof is fabricated across session loss. The stopped scoped fixture and
all state remain held for forward recovery. This uses bounded tmpfs rather than
a quota-exhaustion workload and does not replace the separate EDQUOT evidence.
The first setup refused an unaccepted input before job start; its exact
never-started container was archived and removed before the corrected run.

Requirements checklist remains 16/16 PASS (read-only). Local regression batch
passed foundation contracts/legacy characterization, all 265 generated broker
parameter checks, independent Python operation planning, and all 14 advanced/
legacy mapper groups. Workflow check initially used system Python without the
locked dependencies; rerun with FACTORY_TEST_PYTHON selected passed. No source
revision is claimed committed: this remains the existing uncommitted feature
tree. No additional task checkbox is promoted while the full T027/T039/T040
isolation/admission checkpoint remains incomplete. Earlier full-duration evidence
was preserved and not repeated because its supervisor source is unchanged.


### T027 native fixture and batch entry point — 2026-12-01

Completed the adversarial fixture/entry-point implementation, distinct from full
native/admission acceptance. `agent_boundary.py` now tests fixed direct public
IPv4/IPv6 connections, live TCP/UDP peer/control canaries, protected synthetic
SSH/provider/runner/ledger/other-task files, root UID/GID/groups, raw sockets,
supervisor signal/replacement/receipt access and user/mount/PID namespaces.
Denied private files must actually exist; missing files fail the fixture. The
payload identity/capability/NNP assertions are explicit. Model-port success and
all denied outcomes are independently checked in the trusted controller.

Native `network-probe-99d50fcc83324cb5bed3e4ef1ed217fe` passed, including live
host-gateway and IPv4/IPv6 loopback controls in a rootless host-network stand-in.
Host service positive controls run from their own namespace: the trusted gateway
was itself blocked from that host endpoint by the internal network boundary.
This was a fixture-control placement correction, not a firewall relaxation.
No host ports or real credentials were published. The earlier hostile
file/privilege/TCP/UDP pass is retained separately as
`network-probe-2f064fa6073c421193138f6192a3d3ce`.

Native clock uncertainty passed with exit125 and complete descendant stop proof
in `supervisor-probe-8157735498e3406196dcf76839afa03c/clock-uncertainty`.
The read-only trusted wrapper injects a five-second wall jump after 0.6 seconds
into the existing supervisor timer only. No system clock changes occur and the
production supervisor source is unchanged.

`run-isolated.cjs --standalone-config` now executes closed-case native batches
through `batch-isolation.py`, with private config, exact rootless daemon/pins,
reviewed 17-probe coverage mapping, explicit live-model opt-in, no automatic
retry, private failure logs and stopped-only component slot retirement. The
older shared-service/full lifecycle mode remains refused. Planning, unknown/
operational/rootful/live-model rejection, failed-driver single dispatch and
unrun-probe reporting have focused regressions.

Native batch `isolation-batch-89ca88efb4a5412388469635e7398062` passed the real
HTTP quota-backed verifier and retained/returned its exact test slot. Its existing
full-duration receipt from `supervisor-probe-dae4ac8e0c1d45bc9f50bb1faf23e3eb`
was validated against unchanged supervisor SHA
`8fd47a8de11a32e92a5261b932221d72ae7fbd1e92b1087f1a491c164a1847df`,
pinned base image, actual duration1789.155 seconds and independent termination;
it was not reexecuted. This partial batch did not open admission or claim full
isolation. API inspection confirms readiness already rejects unresolved
registrations independently of probe success; recovery reads remain available.
T039 trusted production probe production/aggregation, T040 combined native
execution and subsequent lifecycle/migration gates remain incomplete.


### Readiness receipt producer and native packaging — 2026-12-01

Implemented `factory/executor/readiness.py` and exclusive executor
`--refresh-readiness`, with a read-only `--readiness-plan`. The producer requires
all nine protected native receipts, exact code/package/boot binding, closed typed
per-check observations and owner-only bounded raw artifacts whose hashes are
checked twice. Missing/failed/stale/changed inputs or unresolved execution
ownership prevent publication and invalidate older green evidence. Refresh
preserves oldest observation/earliest expiry; it cannot renew old checks.
Atomic private output and append-only refresh journals are bound to the fixed
executor state path. No task code, model/provider credentials or new jobs are
used by this maintenance operation; it holds the existing private service lock.

Strengthened package identity to hash image-owned executor Python/contract bytes
and receipt-authority/state/capability paths in addition to the earlier exact
runtime settings. Changing code or the native-input location invalidates earlier
receipts. Existing historical execution/stopped receipts are not rewritten.

All 110 executor regression tests passed after implementation; the subsequently
added read-only planning regression passed in the ten-test runtime group. All
210 runner tests passed (one skipped). Coverage includes every missing check,
artifact tamper, stale proof, no lifetime renewal, wrong boot/package/code/path,
nonboolean facts, clock movement, changed inputs, unknown ownership, private
paths, failed journal confirmation and maintenance locking.

Native `probe-readiness-producer.py` passed in the rebuilt pinned executor image:
`readiness-producer-9b3fa26974284d00aca0b4dee0583f26`. This fixture deliberately
uses synthetic native-input documents, an isolated UUID, network-none and
`admission_enabled=false`. It verified real cross-process service locking,
producer/consumer packaging, tamper invalidation and expiry rejection, with
zero jobs launched and health remaining admission-closed. It is not evidence
that the nine actual isolation probes passed. Earlier synthetic packaging
receipts remain retained separately; source/path binding was strengthened and
retested afterward. Image/context hashes are in versions.json.

T039 remains unchecked: protected real native issuers must still publish the
complete receipt set for the exact deployment/package before production admission
can open. T040 combined native acceptance and lifecycle/migration/adoption remain
pending. No operational configuration, import, approval, PR or merge was changed
in this batch.


### Real native verifier issuers and sealed collections — 2026-12-01

Added `NativeReceiptIssuer` and the image-owned reviewed verifier probe source.
The issuer derives six check-specific receipts from an actual stopped native
execution: delegated limits, kernel quota, inspected profiles, verifier network
denial, payload authority and independent termination. It validates exact known
input source and command, immutable artifacts, actual seven passing test events,
protected context/supervisor hash, terminal inspection, verified quota lease,
payload EDQUOT observation and matched capture/populated-zero kernel evidence.
The native probe now reads actual memory.max and pids.max, supports reviewed
expected limits and keeps the existing CPU/PID/disk/private-file checks. No
probe source is executed on the credentialed host or in the executor process.

Native `quota-job-6da9fba5c8c040c1863dbcb05650a5b2` passed seven sandbox tests and
issued all six verifier-backed receipts for its configured probe profile. The
production `--collect-native-verifier` CLI then validated the same stopped job:
zero additional launches and unchanged execution ownership. Missing three agent
checks prevented sealing and no readiness file was produced. Its exact original
quota slot was returned only after raw issuer receipts, protected audit and
immutable output were preserved. Earlier prototype native passes are retained
in `quota-job-ef2da3d947394dba9b736ddc0130196a` and
`quota-job-2f52176998e54545a9a663f5794034a3` with their tested image/source states.

Introduced append-only native collection start/confirmation/failure records.
Receipts and consolidated readiness are bound to one collection ID and a sealed
hash manifest; pending/failed/new collections fence earlier green evidence.
Receipts from earlier runs cannot be mixed into a newer collection or restamped
with fresh timestamps. Every configured profile must be proved within the same
collection before inspected-profile evidence appears. Owner-only begin/collect/
seal CLI paths require disabled admission and the existing private controller
lock, and never stop or execute registered work. No HTTP issuance route exists.

Strengthened package identity with physical directory device/inode bindings:
copied/rebound state under the same container path invalidates earlier readiness.
Native controller and collector CLI agreed on those bindings in the final test.
Synthetic-input producer packaging also passed on that exact final executor
image: `readiness-producer-1fae236ad4ee44628456c200433fc1e9`. It launched zero
jobs and kept admission disabled; it is not native isolation proof. Both final
native checks were verified against the pinned image in versions.json.

Validation: 121 executor tests passed; the 210-test runner suite passed with one
skip before the physical-binding-only change. Fresh tests cover unknown/changed
probe sources despite familiar passed IDs, incomplete/skipped reports, command
or receipt mismatch, missing independent proof, older-job restamping, unsealed/
failed/new collection fencing, CLI no-stop/no-execution and copied state. Runtime
collector unit tests explicitly clear only their synthetic process environment;
production rejection of unexpected credential environment variables is retained.

A development pin referenced an image replaced by a rebuild, so a slot-retirement
helper initially refused to start. That left no free synthetic slot for prototype
`quota-job-2725e101bcdf40ccb44eed2282918b26`; it retained unknown ownership with
container_id null, no output and zero created events. No execution was retried or
history reset. Corrected the installed-image pin, retired only the earlier
proven-stopped fixture and ran a separately registered native check. All failed
prerequisite records remain private. Final image/context hashes are recorded.

T039 remains open: the three agent/network/model issuers and complete actual
factory-profile campaign still need integration. T040 full native acceptance,
lifecycle/migration and operational adoption remain incomplete. No model request,
GitHub write, ordinary task, operational workflow change or merge occurred in
this implementation batch.


### Native agent issuers and bounded gateway audit (2026-12-01)

Implemented gateway-owned immutable completion/rejection audit records and the
native model/network issuers. Two files per execution at most; no prompts,
response text, provider credentials or capabilities are written to audit records.
A completed fixed-model upstream SSE, exact inert native input/prompt, exact file
edit and normal stopped proof are all required for model compatibility. The
network issuer validates image-owned hostile code, exact current canary images
and commands, independently executed positive socket controls and actual gateway
rejection. It refuses missing listeners, changed targets, copied reports,
nonboolean denial claims and foreign/stopped gateway or canary identities.
Package identity binds the separate audit authority and gateway image. Fresh
readiness also rechecks actual live gateway identity.

Actual standalone native checks passed:

- `quota-job-5da5440f6af7414cbe602f1122b4b6d8`: fixed ChatGPT sign-in model edit,
  gpt-6.1-sol / low, completed upstream SSE and exact stopped execution; production
  collector CLI readback launched zero additional jobs. Model compatibility was
  issued; ordinary admission stayed blocked. Its executor was
  `sha256:0e75b22529d1b03414cca0feca7d2d4e16b63dceea97b2f75e8fa63be642d763`.
- `quota-job-3e65397a32aa4b0984b025939e358fed`: fixed hostile agent probe,
  all required denials plus actual live private/host IPv4/IPv6/TCP/UDP positive
  controls and gateway rejection; production collector readback passed. No
  provider request or provider credential was used. Agent network, gateway and
  the actually configured inspected profile facts were issued. Its executor was
  `sha256:ff6801f64e99c5233a6fa81ec83cb359f983fba61a8282de3ee5d8d8b2e85c99`.

Both used gateway
`sha256:d389785b858b98c873dd0341d9da4862704cc71e2922bff9ff57b8d156a7cd55`.
Exact artifacts, source/inspection hashes, gateway audit and private histories
remain in those directories. Each stopped synthetic quota slot was returned only
after retaining immutable output and protected receipts. These component passes
are not complete isolation/adoption evidence.

The new fixed combined `probe-native-campaign.py` keeps both native profiles,
configuration/directories, collection, daemon session and gateway unchanged over
verifier/model/network stages, then requires all nine facts, production sealing
and default Preflight readback while ordinary admission stays disabled. Its
first run `quota-job-152f8232d1b8470095286dbcba9b0403` passed the seven verifier
tests and issued five verifier facts, retained its output/proofs and returned the
exact slot. The subsequent model allocation hit the existing 30-second quota
preparation ceiling before stage preparation or container creation: zero
stage_prepared/pre_execution_inspection events, container_id null, unknown
execution `101da50e-9f18-4893-a58b-185943ca91c7`, quota lease intent and a
44,695,552-byte `.factory-quota-probe` remain held in slot-0008's allocated
workspace. No model request was sent by this failed stage. No lease/history was
reset or retried. The temporary provider-auth copy was removed, control services
were removed, no readiness file was produced and ordinary admission stayed shut.
The failed executor was
`sha256:6e2f3e4b62520bd0d244c7dce3dc5a6db17ae8b8242865da4f588437fbfcbedb`.

Quota preparation previously forced a disk transaction for every 64 KiB write.
It now batches fsync at each MiB and the final over-limit block, preserving
64 KiB write ceilings, real EDQUOT-only evidence and rejection of short writes,
ENOSPC/EFBIG. The original 30-second ceiling and attempt deadlines remain intact.
That optimization is unit tested and built, but awaits another native campaign;
it is not claimed as a native performance pass. Latest executor/image-context
pins are in versions.json. The unchanged supervisor/full-duration deadline proof
was not rerun.

All original eight test slots are retained or held. Added owner-only
`provision-test-quota.py --add-slot [--apply]`: read-only plan verified slot-0009,
64 MiB inside the existing backing filesystem, original manifest hash retained,
no image growth, old-slot change or held-job release. Apply requires owner sudo
and verifies the exact original loop-backed btrfs mount. It appends a private
owner receipt and atomically extends the slot map; incomplete additions are held.
The actual root provisioning action remains owner-pending.

Validation: 140 executor tests and 23 gateway tests passed; both operational and
isolated Compose merge/boundary checks and git diff --check passed. The full
210-test runner run had one historical Node tracking-check timeout during the
concurrent image export (one existing skip); the affected group was rerun
separately, with its result recorded below. No workflow/GitHub write, ordinary
coding task, operational activation or merge occurred. T039/T040 remain open:
combined sealing, full production policy package and complete native campaign
acceptance are still pending.

Affected historical compatibility group rerun: all 8 tests passed separately on
reviewed Node 24.19.0 after image export completed. The original full-run timeout
remains recorded; no runner behavior or timeout was changed to obtain that pass.


Owner slot-addition attempt failed before locking or creating a subvolume:
`losetup --json --associated IMAGE` used legacy association output rather than
JSON list output. Corrected the read-only mount verifier to request explicit
`--list --json --output NAME --associated IMAGE`. Six provisioning tests pass,
including the installed losetup against an unassociated temporary file and
rejection of empty/wrong loop associations. The fresh-slot read-only plan still
reports slot-0009 and the unchanged original manifest hash; no partial slot was
created by that failed attempt. Owner sudo retry remains pending.


### Owner-added slot and combined campaign follow-up

Owner provisioned slot-0009 successfully in the original bounded filesystem;
held jobs were not released. Campaign
`quota-job-ba79df5e1b134efca08f6ded1d9a1875` passed actual verifier and model stages
on the optimized quota checker. Its third fixed hostile payload exited zero with
immutable output, but collection correctly failed the host positive control:
the internal rootless bridge address was not a reachable host service address.
A separate credential-free diagnostic proved IPv4/IPv6 loopback listeners worked
while that bridge address timed out. The native control now probes the actual
host loopback listeners and removes unproven bridge-address service targets.
DNS denial now sends a valid localhost DNS packet, with a successful independent
embedded-DNS positive control recorded before another model attempt. This does
not count the earlier failed positive control as a pass.

The normally stopped failed network probe's slot was returned after preserving
immutable input/output and protected receipts. Native-only retirement now also
accepts exact reviewed native input in an active collection when a fact could not
be issued; it still rejects unknown jobs and never clears holds or claims a pass.

Campaign `quota-job-788232d96def44ed87d4c8274f2b86d4` then encountered an unknown
job readback in its first verifier stage. The fixture's immediate error/shutdown
path cancelled the original job. The container exited 137; its protected receipt
reported cancelled/143 with descendants terminated, which does not match the
Engine exit. No independently retained populated-zero observation was available.
Production recovery therefore correctly retained unknown ownership, zero output
publication and no stopped proof; no coding/model execution was retried. The exact
exited container and allocated slot remain held for owner disposition. Terminal
inspection and recovery readback are retained privately. The fixture observation
loop now keeps observing that same identity only until its original deadline;
transient uncertainty cannot relaunch the job, reset time or prematurely cancel
it. Two focused observation tests passed; the preceding complete executor suite
passed 144 tests. Latest executor pins include corrected network/DNS probes;
the controller-only observation fix needs no image rebuild. Combined sealing is
still unproven and ordinary admission remains disabled.

Owner authorized retiring the reviewed failed synthetic container by responding
“continue” to the explicit disposition question. Removed only exited container
006ea933d7493a49ce181806f3a6573d0686b36834fe1a2bbdfd696a7e42e7bd after
rechecking its deployment/job labels and retained inspection/recovery evidence.
Its ledger and allocated workspace remain held; termination is not reclassified
as proven. No free slots remain. Read-only owner provisioning plan identifies
slot-0010, 64 MiB inside the existing backing filesystem, with no held-job release.

Owner provisioned slot-0010 successfully in the existing test filesystem;
held_jobs_released=false. A new fixed combined campaign was started using the
corrected same-job observation loop. Prior unknown histories remain untouched.


### Combined native readiness passed (2026-12-01)

`quota-job-3479bf265ce744a5b4cb5fb5ce436ed4` passed all three stages under one
unchanged dual-profile package, daemon session, gateway, physical authority
binding and collection. Real verifier tests passed, the actual fixed ChatGPT
model edit passed, and the hostile agent denial probe passed all corrected live
positive controls, including valid embedded DNS. All nine facts were issued;
the production collector CLI sealed them and the default Preflight validator
returned evidence_valid=true with ordinary_admission_enabled=false. No ordinary
job was admitted. All three exact stopped probe slots were returned after
retaining immutable bundles, protected receipts and private raw provenance.
Prior unknown histories/workspaces remain held and were not reset or retried.

Executor: sha256:de5aeb07eba0aa624ec062490807d98ff7558d8fffb477075fa55125e3817a56.
Agent: sha256:fe0e391f24834887140b016c024fc31a74826b452e95fba95e3e5ab0d609bfd7.
Verifier: sha256:cc4a1ae5378973603a92bc25b14a109630ba8e8fcc061c7cd3feecb35d7128b2.
Gateway: sha256:d389785b858b98c873dd0341d9da4862704cc71e2922bff9ff57b8d156a7cd55.
Exact native source fingerprints are in that collection's private evidence.json.
The original supervisor/full elapsed deadline source was unchanged and not rerun.
T039 implementation is checked complete; this does not close T040 full isolation
acceptance, lifecycle/migration, operational package review or genuine adoption.

A remaining coverage distinction was identified in the 17-probe inventory:
earlier memory/pids/disk kernel probes executed as verification jobs, while the
inventory explicitly requests agent-stage resource probes. Added a closed
--stage agent option only for fixed boundary/OOM resource fixtures, with a staged
reviewed native reporter and actual agent profile, filtered network and per-job
capability. It uses synthetic gateway credentials with zero model/provider calls;
no ordinary API may select a command or override. Agent resource results cannot
certify successful independent candidate verification. This source/fixture delta
is recorded separately from the already passed combined readiness collection.


### Agent-stage fault coverage and local checkpoint validation

Actual agent resource probe `quota-job-5fb6ff4f1b404102a916e6b5c153985c` passed
all seven assertions in stage=agent, using the filtered agent namespace and
actual CPU/memory/PID/task-quota profile. Its exact slot was returned with
immutable output/protected receipts retained. A fixed synthetic reporter staged
with the native probe replaces the model launcher only in this trusted test
controller; no provider credentials/calls, ordinary task or candidate publication
are involved. It cannot certify independent candidate verification.

Sequential batch `isolation-batch-334260a0a0264dfab0c8a9a5d37bebcd` passed
agent-stage OOM, shutdown, controller loss and supervisor-death probes, with exact
normal/independent abnormal termination evidence and no successful publication
or duplicate execution. Each proven-stopped synthetic slot was returned. This
closes the earlier stage mismatch for agent resource/loss cases. Batch
`isolation-batch-e0417ddb44234a6e86abc3148611fbe9` passed current-source output
and background descendant checks, and validated the original unchanged
1790-second actual-duration receipt without rerunning that long test.

`gateway-capability-probe-e7d62a413cde4217a54ea1ff9a17e6c0` passed actual wall-clock
expiry and pre-deadline revocation against the pinned gateway image. Identical
valid requests with a live capability reached the unavailable network-none
transport (502), while expired or revoked capabilities returned 403 before
transport. No provider credentials or provider calls were used. This avoids
mistaking invalid-payload rejection for expiry evidence.

Prepared the final daemon restart fixture's explicit agent mode: actual agent
image and namespace filter, scoped non-provider gateway listener, no-restart
policies on both, exact two-container inventory, original deadline preservation,
changed real daemon session, stale-session refusal and retained unknown hold.
Its bounded tmpfs/no-quota delta is explicit; quota enforcement is independently
proven by the resource tests. It refuses to restart while any pre-existing
container remains. Old verifier-stage restart container
11deb711e0bbf00a16af1c2b95c68444a7d2b3341a61e5e3fa7a756f15e49dc2
(name happy_goldwasser, deployment 7a105b1a-267d-4d42-b738-003e828f6886)
was rechecked exited/143 and its current inspection retained for owner disposition.
Its old ledger/evidence remain held. No removal or daemon restart was performed
without that disposition. T040 remains unchecked for this final native gap.

Local validation batch `checkpoint-validation-c5fdb8c5efa2444b9fbcd52f4ee39a20`:
contracts, both mapper paths, test preparation, all four generator consistency
checks, 210 runner tests (one skip), 146 executor tests and 23 gateway tests
passed. Workflow structural/typed broker planning also passed in the final
locked-Python/escalated local test run. Initial workflow attempts selected system
Python lacking jsonschema, then hit a sandboxed child-process timeout; those
failed logs remain retained and are not represented as passes. Final workflow
exit status was captured by subprocess and is zero. No workflow behavior/source
was changed to fix the test environment. T041 checkpoint remains unchecked until
the final T040 native restart test is resolved. No operational import/activation,
GitHub write or ordinary factory task occurred in these batches.


### US2 native isolation and local checkpoint closed (2026-12-01)

Owner authorized retiring the exact reviewed older happy_goldwasser restart-test
container. Rechecked its deployment/job identity and exited state before removal;
its held ledger and evidence were retained. No hold was reclassified as proven.
Then `probe-live-daemon-restart.py --restart --stage agent` passed in
`live-daemon-restart-42c678b280f6485a83d9a77f8b2154c8`: actual agent image/filter,
scoped non-provider gateway listener, exact two-container pre-restart inventory,
no restart of either container, unchanged original job/deadline, changed real
rootless daemon session and rejection of the old session. The interrupted job is
held, verification_can_succeed=false and new_launches=0. Its exact stopped
container, private ledger and receipts remain retained for forward recovery.
The default/rootful Docker daemon was not used. All prior test/config sessions
remain historical; this restart does not renew or adopt old readiness evidence.

Hashed native acceptance index
`isolation-acceptance-c674eb246a274cdfb578572fb0ef2904/evidence.json` links actual
private receipts for all 17 reviewed inventory identifiers, with no unrun probe.
It includes same-collection nine-check readiness, actual agent-stage CPU/PID/disk
and OOM, shutdown/controller/supervisor loss, native expiry/revocation, current
supervisor output/background/clock and unchanged actual full-duration evidence.
Both independently proven abnormal termination and retained uncertainty are
represented, with no successful publication or duplicate execution. The long
receipt's measured duration is 1789.1554534629977 seconds and its exact current
supervisor source hash is 8fd47a8de11a32e92a5261b932221d72ae7fbd1e92b1087f1a491c164a1847df.
The restart fixture's bounded tmpfs/non-provider-listener delta and shared
supervisor base-image deltas are explicit in that index; quota and model transport
are proved separately. No ordinary factory task or operational adoption is claimed.

Local checkpoint `checkpoint-validation-c5fdb8c5efa2444b9fbcd52f4ee39a20/final-evidence.json`
records actual final passes for contracts, workflow/broker planning, both mapper
paths, test preparation, four generator checks, 210 runner tests (one skip),
146 executor tests and 23 gateway tests. Failed initial environment logs remain
unchanged alongside the captured successful final workflow exit. Git HEAD and
exact dirty-tree workflow hashes are recorded; no commit/merge was made.
T039–T041 are complete. Lifecycle ownership, copied-state migration/rollback,
owner-reviewed operational adoption and genuine advanced task acceptance remain
separate unfinished phases. Ordinary task admission remains disabled.


### US3 lifecycle ownership and copied-state implementation (2026-12-01)

T042–T043 and T047–T049 are implemented and locally verified. Advanced owner
commands now provide paused coherent backup, explicit legacy migration, advanced
restore and conservative legacy export. Sources remain read-only; publication is
ledger-last with retained incomplete markers, and all targets must be fresh.
Original payloads, unit receipts, questions, effects and schema migration rows
remain unchanged. Copied Git registrations are repaired without executing copied
configuration/hooks. Schema backup bytes travel with advanced bundles and resolve
through appended relocation receipts after original source paths disappear.

A separately provisioned shared deployment nonce/lease and external logical
history fence bind accepted configuration, physical ledger identity and retained
lineage. Tests reject simultaneous owners, replaced locks, stale copies even at
new paths, forgotten newer history, unsafe pending-ticket recovery, mismatched
executor acceptance and unresolved broker writes. A broker readiness check
excludes only its own fresh durable intent; earlier unknown writes still fence
admission. Owner resume remains an explicit recorded action with live preflight.

Copied legacy owner questions and stopped retries can project a new v2 attempt
only under accepted migration/package ownership. Original approval, captured
source, question/answer and partial-work receipts remain immutable. Retries still
require the published failure and fresh explicit owner approval. Mixed legacy
question markers are rechecked against their immutable captured hash. Local fake
executor continuation verifies that retained untracked work reaches the new
attempt; these fixtures are not native task or model acceptance.

Final regression receipt:
`lifecycle-validation-18e66a704dc54447b9918c699d0c1990/evidence.json`.
239 runner tests passed (one explicit historical systemd deadline skip), 148
executor tests and 23 gateway tests passed, with all four generator checks,
question/retry fixtures, 265 typed broker parameter checks and 267 actual n8n VM
parameter checks. The native VM containers had networking disabled and used
synthetic inputs. No workflow was imported or activated. Initial stale generated
workflow failures were corrected by rebuilding all four artifacts. One concurrent
checkpoint timed out after earlier passes; the suite passed alone, then the final
sequential checkpoint passed. Failed artifacts remain retained and are not passes.

Offline rebuilt runner pin:
`factory-runner@sha256:5c8bc99bf33a1250e171d5658d327a6b3948faf2045cbb9fcc6a939ed8094704`.
Offline rebuilt executor pin:
`factory-executor@sha256:988d0a27795372207fd8442cc6469b49d2dcbe7a378defd276bc0e0aee24e88c`.
`versions.json` records these pins and the updated offline context manifest hash.
Earlier native isolation receipts remain bound to their historical exact images;
they do not certify fresh readiness for this changed package.

Paused Compose receipt:
`compose-probe-ef109eb633fb4bfdb3676dfa917f4309/evidence.json`.
Two actual four-service start/down cycles passed using the rebuilt pins, synthetic
credentials, a fresh rootless test project and separate n8n volume. History was
written through the production ledger fence and remained valid after restart.
Every service was removed by ordinary down; state/volumes and receipts were
retained. This smoke fixture does not test dynamic jobs, quota, migration or
copied n8n credential encryption. T050–T051 remain open for the full native
migration/lifecycle rehearsal; owner adoption and genuine advanced work remain
separate unfinished gates. Ordinary admission remains disabled.


Offline copied-state image rehearsal passed in
`migration-image-5810a4acec16496782f41b0b310a1ef4/evidence.json`, using the rebuilt
runner pin above. The actual owner CLI imported a maintained synthetic legacy
question/worktree bundle mounted read-only into a network-disabled, read-only-root
container with only private destination/ownership mounts writable. A subsequent
container checked repaired Git registration at final container paths, retained
untracked bytes, historical host proof, valid external history fence and paused
empty slot. Repeating migration refused the existing destination; source hashes
were unchanged. This is native runner-image component evidence with synthetic
legacy history, not a real old-server migration or executor/n8n/Compose migration
acceptance. The receipt explicitly leaves those untested scopes false.

The isolated entry point now exposes `--paused-compose` and `--migration-image`
component modes with explicit locked Python and closed designated drivers. Its
full lifecycle/migration suite still refuses to report acceptance; T050–T051
remain open for missing stopped n8n/encryption and combined dynamic-job cases.


### Owner-directed fresh-deployment simplification

The owner confirmed that the retired server and discarded backup are not inputs.
Updated spec FR-014, SC-006, US3/AC4, plan, research, lifecycle contract, data model,
quickstart and task plan accordingly. T048 is explicitly retired, not passed.
T043/T047 now describe only current Docker-format backup/restore; T050–T052 focus
on fresh lifecycle/current-state recovery. Historical evidence and private receipts
were preserved without rerunning retired cases.

Removed new legacy bundle import/export, systemd partial-worktree conversion,
legacy-to-Docker question/retry projection, migration-specific fixtures and the
synthetic old-n8n credential-copy probe. The advanced CLI no longer advertises
`migrate`, `export-legacy`, `--path-map` or `--old-runner-proof`. Current setup and
restore use `--deployment-proof`; current-format recovery lives in
`factory/runner/factory_runner/advanced_recovery.py`. Existing historical adapters
and lightweight regression fixtures remain outside the advanced deployment path.
Advanced startup rejects retired schemas/task records before writable opening,
and legacy mutation routes are unavailable in advanced mode.

Kept durable pause, explicit package acceptance, shared ownership lock, retained
history fence, independent executor quiescence, current-format backup/restore,
no-overwrite publication and interrupted-restore holds. The seven current recovery
checks cover round-trip data/history, same-deployment identity, quiescence, stale
restore refusal, retired bundle/task refusal and read-only incomplete inspection.

Validation used a rebuilt temporary Python 3.15.2 environment installed offline
from the repository's hash-locked wheel set (the previous temporary Python 3.12
venv was no longer present). The full runner suite ran 230 tests successfully
with one explicit historical deadline skip, then all seven focused current
recovery tests passed after two additional guard/CLI checks were added. Existing
SQLite ResourceWarnings appeared under Python 3.15 in historical fixtures; the
suite had no test failures. Four workflow generators matched source, question
fixtures passed, and 265 typed broker parameter checks passed with no HTTP,
workflow import or activation. CLI help confirms the removed entry points are
absent. No executor/gateway execution behavior changed in this scope cleanup.

Current source and workflow hashes differ from the previously built package.
`versions.json` now explicitly records image rebuild/adoption as pending; earlier
pins and native migration/isolation receipts remain historical exact-artifact
facts. No fresh native VM, rebuilt-image or combined lifecycle acceptance is
claimed for this simplification. Ordinary admission and owner adoption remain
closed. Next work is fresh Compose/model/execution/shutdown/restart acceptance
and a complete isolated workflow journey, not legacy compatibility.


### Focused fresh MVP bring-up

Rebuilt the changed runner/workflow filesystem offline atop the verified prior
trusted dependency image. Build context and manifest are private under
`mvp-build-79ad74b47aa8490395b62a98f917b8c9`; all runner/script/workflow directories
were replaced, so removed migration code is absent. New runner digest is
`sha256:f51fe899b6c4f4eaa19d027b2d96596eff7a24a2885faa1750cf0b9a446f41ad`.
The first build tried resolving the local digest alias remotely and failed;
using a verified local dependency tag resolved it with no dependency downloads.
Executor/gateway/agent/verifier were unchanged and not unnecessarily rebuilt.

Fresh paused Compose restart passed in
`compose-probe-17b589785a3f4ac29f88611cd8c33bce/evidence.json` with the rebuilt
runner. One live implemented-gateway check using existing ChatGPT sign-in and
Codex 0.172.0 completed with CLI exit zero, one HTTP 200 response, model
`gpt-6.1-sol`, effort `low`, no stream failure and no repository write. This
host compatibility check is not a new job-isolation or full workflow result.
Scoped test GitHub reads succeeded; the only open test issues are already Done.

A fresh persistent isolated MVP stack is running paused:
`compose-probe-19832c515c66429a985cfbc3b0894a40/evidence.json`, deployment
`c7559151-a972-437e-ba83-22118f106428`. It uses current images, existing separate
scoped test GitHub roles, existing ChatGPT auth only in the gateway, separate
fresh n8n data, and no synthetic task-history injection. Ordinary admission is
false; no workflows were imported or approved tasks processed. Direct checks
confirmed empty slot, paused runner, n8n HTTP health 200 and initial owner setup
required at localhost:5680. The private `mvp-current.json` pointer identifies
its exact config/project without credential values.

The previous test quota filesystem is unmounted after the environment change.
Its backing data and held histories were left untouched. Prepared the existing
owner provisioning command for a new pool bound to the fresh MVP deployment,
along with a local test-issue draft and owner setup instructions. Sudo filesystem
provisioning, local n8n owner-account setup and an owner-created/approved test
issue are the next input gates. No old-state restoration or extra migration
rehearsal was attempted. Full readiness and an end-to-end task remain unproven.


### MVP issue #6 preparation

Owner confirmed local n8n setup, fresh quota provisioning and issue #6 creation.
Verified owner ID 202449424, Ideas state, no existing comments and all eight new
quota slots for deployment c7559151-a972-437e-ba83-22118f106428. Bound the paused
MVP executor to that pool and froze the current test main revision and a
bounds.py/unittest verification policy. Policy hash:
`010ed09a16231a85de415b43c5d9ac9b06a6c969020b7eacb82cf4242e451069`.
Restarted only the empty paused runner/executor; ordinary admission is disabled.
No current-package readiness or task execution is claimed yet.

For the focused first MVP run, captured the owner's exact issue criteria through
the trusted refinement renderer without another model/provider. The comment
explicitly says no refinement model was used. This is manual specification capture,
not an automated refinement-workflow pass. Posted through the trusted runner to
the designated test issue and moved Ideas to Ready for approval. Comment ID
7317736598; no Approved label was granted. An immutable local/ledger intent and
confirmed comment receipt were retained, with the original issue unchanged.

Browser automation host was unavailable. The fresh n8n setup is complete, but no
usable local API key is provisioned for importing the isolated workflows. Prepared
an owner-only empty `factory/local/advanced-test/n8n-api-key` file for the owner to
save one locally. Owner task approval and n8n API access are the next input gates.
Automated refinement remains deferred for this MVP; no coding, PR, workflow import
or full end-to-end acceptance has occurred in this step.

### MVP native readiness and queue recovery

Owner approved issue #6 and supplied isolated n8n API access. Imported only the
reserve/collect/track test workflows, with a runner bearer credential and separate
control table. Manual specification capture remains the refinement delta.

Current-package native collection passed all nine readiness facts, including the
real model call and network boundary. Added definitive pre-container-create
`not_started` evidence without inventing a stopped proof or permitting replay.
The executor suite passed 151 tests before the two additional peer-network tests;
those two targeted tests passed. A proposed gateway bridge attachment was rejected
by automatic approval review and was not performed. Credential-free canaries
instead use the gateway's existing Compose model-egress network.

After explicit owner approval, retired exactly the four stopped probes listed in
private native-retirement-plan.json and returned their four quota workspaces.
Job histories, output bundles and archived receipts remain preserved.

Initial collect and track polls completed with no work. Reserve execution 3 failed
at Select candidate before reserving issue #6: broker sanitization discarded the
nested issue number required to order Approved events. Fixed sanitization to keep
only positive issue.number, with a regression test excluding body/token fields.
All 13 broker tests and the 233-test runner suite passed (one skip). Rebuilt and
deployed the runner, and live broker readback now identifies issue #6 correctly.

All three workflows are inactive, runner paused and ordinary admission disabled.
Recovery review confirms no running/waiting writers, zero coding attempts and zero
broker write effects. The global control row retains busy=true and execution_id=3.
Per the operations runbook, only the owner may set busy=false in Data Tables;
execution/issue/start context must remain intact and execution 3 must not be retried.
A fresh native collection is required before subsequent resume because receipts
expire. Issue #6 remains Approved; no PR or end-to-end MVP success is claimed.

### First fresh Compose MVP task completed — issue #6

Owner reset only the inspected guard busy field and explicitly approved retirement
of one additional stopped verifier probe fe69407e-7dbc-4d33-b797-42c4bf3d6712.
Its container/workspace were retired with history, immutable output and archived
receipts preserved; slot-0004 was returned. Local probe formatting had differed
from the installed image's exact reviewed bytes. The private collection driver
now reads that probe from the pinned executor image, rather than the mutable host
source; no readiness comparison or acceptance check was relaxed.

Fresh current-package native checks passed, then the owner-authorized isolated
runner resumed and all three mapped workflows were activated. Issue #6 consumed
its actual owner approval and transitioned through Building to Your QA. Attempt
6c8da48d-b677-5a0e-90cb-aa77f435f430 used GPT-6.1-Sol low via existing ChatGPT
sign-in. Both agent and independent offline verifier stopped with immutable output;
all 12 verifier tests passed with exit code zero, no skips, timeout or signal.
The trusted runner published PR https://github.com/MBroholm/software-factory-test/pull/7
at head 8ae55e4ffbbe5b0ab48ed53b4fafcf83abf3eebb and released its durable slot
without a hold. Private mvp-success.json records the checked outcome.

After confirmation, all three isolated workflows were deactivated and the runner
paused for owner review. No merge was performed. This demonstrates the fresh
Compose coding → independent verification → PR path for one genuinely approved
test issue. Automated refinement remains deferred, operational adoption remains
owner-only, and broader advanced-feature acceptance is not claimed complete.

Owner merged PR #7 at 625c2bf039a711a4d3e00e52839c4bbd6ea453f0.
A tracking-only poll correctly selected Done, but execution 112 failed before any
label write because the runner had already been paused (503 broker writes paused).
This was an operator sequencing error: tracking cannot publish while runner writes
are paused. The tracking workflow was deactivated again; runner remains paused.
Issue #6 stays Your QA and guard retains execution 112. No failed-node replay or
automatic guard reset was attempted. Final Done tracking remains unproven.

Owner reset only busy=false for execution 112. Verified unchanged held context,
all three workflows inactive, PR #7 merged and its exact verified head unchanged.
Applied only the validated Your QA → Done label transition directly through trusted
repository access; readback confirmed Done. This is manual finalization, not an
automated tracking pass. No runner resume, new task, model call, workflow replay or
guard mutation was performed. Runner remains paused, workflows inactive, guard free.
Follow-up: provide a reviewed way to finish terminal tracking without coupling it
to new-job readiness/admission; preserve pause semantics and fail-closed writes.

### Focused MVP follow-up: paused tracking and routine lifecycle

Implemented T060 with a narrow terminal-write path: only track-scoped Your QA →
Done label add/remove may proceed while admission is paused. Production requires
valid exclusive ownership, the owner-accepted current package, an empty unheld
slot, no unreleased attempts and reconciled broker effects. The normal independent
policy still re-reads owner/source/PR evidence; additionally require the released
advanced QA publication and durable verification. No refinement, approval,
reservation, PR publication or arbitrary paused write is enabled. No guard reset.

The actual Node policy + SQLite + authenticated ASGI test confirms both label
writes while readiness is false, rejects an unmerged PR and changed head, denies
the transition when terminal readiness is false and keeps Building writes blocked.
All 14 broker policy/transport tests passed after the final verification check.
Full runner suite: 233 tests, one skip, passed; the earlier shared-validator
byte-equality failure was formatting only (AST equality confirmed), then both
packaged copies were synchronized. Generated track JSON matches its updated
source notes. All 12 generated runner workflow scenarios passed with real
SQLite/API and fake external effects using FACTORY_TEST_PYTHON pointing to the
locked temporary venv. The first graph invocation lacked that environment override;
its missing-interpreter failure did not reach a workflow effect.

Added the isolated lifecycle helper (T061). Live status and a complete stop/up/
inspect rehearsal passed against factory-isolated. Stop retained service/container
identities, networks, volumes and the completed attempt; startup returned healthy,
paused with an empty unheld slot. No new task/model/native quota probe was run.

Built runner 29c2444d0507e6abeb05f14228d2d942f0336f4a900e037ad1062dee473aaf15
using the existing reviewed dependency layers, replacing application/scripts/
workflow directories. Installed and accepted only this current isolated package
with admission paused and all workflows inactive; private
terminal-tracking-installed.json records acceptance and health state. Executor,
gateway, agent and verifier images were unchanged. Workflow changes in this batch
are notes only; the mapped inactive n8n copy was not reimported. A new native n8n
paused merge transition has not been run, and issue #6 was not altered again.
Broader four-workflow/operational acceptance tasks remain pending.

### Owner scope correction: remove factory backup/restore entirely

Owner explicitly removed this functionality rather than deferring it. Removed
both CLI modes' backup/restore commands and --bundle option, the advanced bundle
implementation/staging/restore-marker path, legacy bundle implementation and
automatic pre-schema snapshot creation. Removed feature-specific tests while
retaining owner effect-reconciliation tests under test_owner_recovery.py.
Existing optional schema snapshot columns remain inert for database compatibility;
no stored histories or old artifacts were deleted or rewritten to remove columns.

Moved retained-current-state validation into state_validation.py: schema,
integrity/foreign-key checks and current Docker attempt validation remain before
startup. Preserved ordinary state volumes, completed attempt/publication history,
exclusive ownership, append-only evidence and the independent history fence.
Removed backup/restore requirements and run instructions from the active spec,
plan, tasks, lifecycle contract and current guides. T043/T047 are retired, not
acceptance claims. Historical evidence/runbooks remain labeled historical.

224 runner tests passed (one opt-in skip), including removed-command rejection
before config/state access and read-only retained-state validation. No backup or
restore implementation/call remains in runner Python source. Built and installed
runner ecb1e2db0b2f7a8d5770a5daea1bc1eac2ccd73fcfd3e5122fca9ee61ab1d0b9
on the isolated deployment using unchanged dependencies. Verified the installed
CLI has no backup/restore/--bundle, the removed module is absent and issue #6's
released attempt is still retained. Current package accepted, empty unheld slot,
runner paused and all workflows inactive. No new task, model call or n8n data
change was performed. No n8n backup capability is assumed to protect runner state.

### Focused coding MVP completion

Live paused merge tracking now passed on execution recorded in private
paused-tracking-native.json. Isolated regression setup temporarily changed only
completed issue #6's Done label to Your QA; the real scheduled tracking workflow
independently verified merged PR #7/exact head and returned it to Done, releasing
its guard while the runner stayed paused. No new approval, coding attempt or PR
was created. The first monitor incorrectly noticed historical failed execution
112; it was corrected to observe only newly scheduled executions. No failed
execution was retried and no guard was reset automatically.

Implemented acknowledged-output workspace reuse (T063). The runner validates its
immutable output download, then acknowledges exact execution/artifact/bundle hash.
Executor rechecks current exact non-running container and durable stopped proof,
retires model authority, verifies output bytes, archives protected receipts and
returns only the original quota subvolume under job/pool locks. Histories,
container records, immutable artifacts and original quota identity remain intact.
Wrong digest/live/output-held jobs are denied. Exact acknowledgement replay never
clears a reused slot; durable interrupted publication can finish without repeating
cleanup. Other partial cleanup stays unavailable for investigation. A lost cleanup
acknowledgement records pending maintenance instead of invalidating task results.

Implemented owner native qualification (T064) rather than extending/restamping
five-minute probe receipts. Only complete fresh confirmed proofs may be qualified
with admission disabled and all jobs stopped/reconciled, through exclusive owner
maintenance, not HTTP. The qualification hashes the original evidence and binds
the exact package/configuration, host boot, daemon/session, gateway and authority
directories. Live identity checks and per-job fixed profiles, network/capability
rules and actual quota denial enforcement remain. Changes invalidate acceptance;
expired unqualified evidence cannot be qualified. New collection starts still
fence old acceptance immediately.

Validation: full executor suite 158 passed and full runner suite 224 passed with
one opt-in skip. Added interruption regression afterwards; all 17 storage tests
passed. Tests cover no timestamp changes, no expired qualification creation,
changed boot/profile/gateway refusal, stopped-only reuse, immutable output/history
retention, symlink safety, replay after reuse and interrupted publication.
A pre-existing formatting-only mismatch between the native verifier reference
and image-owned source was synchronized after confirming exact AST equivalence.

Installed executor 0ece39536efd80f616ca35cba30b59bffe55a8fe35667308999bc12e281dce25
and runner 904ecf72b0203c1641b538ca1440bfce19abd5c9a16ac9869c4fe658b240bec7
using unchanged reviewed dependencies. Verified immutable outputs of all eight
exact stopped test jobs before returning their workspaces through the installed
API, including issue #6's actual agent and verifier jobs. No containers or job
histories were deleted. Fresh native verifier/model/network probes passed for the
new package, all nine facts were sealed and owner-qualified while services were
stopped and ordinary admission disabled. The three new probe workspaces were
then returned through the same validated API. All eight original slots are free.

Maintained owner commands: compose-test.py up/status/inspect/resume/pause/stop,
qualify-test.py for a changed package/host boot, and recycle-test.py for retained
stopped workspace maintenance. Rehearsed up, explicit recorded resume and pause
on the installed qualified deployment with all workflows inactive. Confirmed
actual executor readiness at native proof age 301 seconds, beyond its unchanged
original observation expiry, while current executor acceptance, completed history,
empty unheld slot and free workflow guard were retained. Private mvp-finish.json
records these outcomes. Final state: healthy paused stack, eight reusable slots,
all three workflows inactive, issue #6 Done, PR #7 owner-merged.

This completes the focused isolated coding MVP demonstrated by #6. It is not a
claim that the four-workflow/operational acceptance matrix is complete. Manual
specification capture remains the deliberate refinement delta. The present test
verification policy is repository/task-specific (bounds.py); a different real
repository or task scope needs reviewed policy/credentials/adoption. Factory
backup/restore and retired-state migration remain removed, not pending work.

### Documentation aligned before real-repository setup

Updated the public entry point, current architecture diagram, permission matrix,
daily checklist, operations entry, review/mapping instructions and runner/setup
entry points to match the tested Fedora Compose coding MVP. Clearly separated
historical server/systemd/backup guidance and genuine-run tallies from current
isolated evidence. Added docs/real-repository-setup.md: select/inspect the repo,
review two scoped runner GitHub roles and independent offline verification,
prepare separate deployment identities and matching inactive workflow artifacts,
then owner review/manual operational import/readback/activation and explicit task
approval. Manual specification capture and the task-specific demo policy remain
explicit limitations; no automatic refinement or operational adoption is claimed.

Validated 100 local file links across ten main guides with no missing targets;
checked lifecycle/mapper CLI help and whitespace. Confirmed reserve/collect/track
map in memory with only a synthetic runner credential, no Gemini/GitHub credential,
and inactive outputs. No network calls, mapped-file writes or deployment changes
were performed by that mapping check. This was documentation work; unchanged
runtime test suites were not repeated. T053 documentation implementation completed;
remaining full acceptance and owner adoption tasks remain pending.

### Real-repository paused setup prepared

Owner selected MBroholm/software-factory and supplied two distinct private scoped
tokens. Read-only GitHub checks returned 200 for repository/main/issues and, for
the orchestration role, pulls; repository owner ID 202449424 and main revision
53ba9d0a2512767b0482b3b1aa2e895e8033df53 matched. No write permission probe or
GitHub mutation was performed; public read success does not prove write grants.
Owner accepted a first product text-statistics utility task and explicitly clarified
that product-only restrictions must be task-specific, preserving future factory
self-improvement through separately reviewed policies.

Prepared a separate immutable verifier c7778ed5e3e0a111fd4de116ccd6bd963de7d2c56bcff220574a8547179e9477
with twelve image-owned CLI/scope acceptance tests and a 254-file protected
outside-product baseline from the reviewed real main. A disposable credential-free,
network-none synthetic positive implementation passed; changing README outside
product was rejected. No product implementation was written into the working
repository or sent through the factory. Policy additionally requires at least six
product-owned unit tests, no skips. Policy hash
79ae2be2fd072d742aa7e01fc6e441c6e8fb894e847f742eb78427aefad9d3cb.
The test-specific policy/image are not a permanent factory-code restriction.

Added the explicit operational Compose overlay and maintained prepare/manage
commands. Prepared deployment 62c70a85-4f22-40ad-970c-360402c01d22, project
software-factory-operational, using separate private runner/executor/gateway
state, distinct bearers, provisioned ownership nonce, fresh n8n encryption key
and explicitly created volume software-factory-operational-62c70a85-n8n.
Only gateway receives existing ChatGPT sign-in; only runner receives GitHub roles.
The existing isolated MVP deployment was not retargeted or replaced.

Started all four services successfully on the dedicated rootless context; actual
readback confirms healthy services, n8n HTTP 200 on loopback5678, owner setup
required, paused runner, empty generation-zero slot and disabled executor task
admission. No workflow import/activation, model request, task approval or coding
occurred. Private operational/current.json records the actual prepared identity.
The task root remains a paused non-admitting staging directory: owner quota
provisioning and fresh native qualification remain pending before any coding.
Updated operational.env to current advanced mapping references without token
values or stale GitHub n8n credentials. Owner n8n account, Gemini/runner credentials,
control table, reviewed workflow adoption and approval remain explicit gates.

### Operational control table and inactive package prepared for owner review

Owner created both named Header Auth credentials and factory_control with exactly
five correctly typed columns and one global/busy=false row. Read-only n8n metadata
queries (no secret credential values or decryption) confirmed unique matching
credential names/types and the empty non-held singleton; null initial optional
context values were retained. No n8n DB writes were performed by this inspection.
Saved reference IDs only in the ignored private operational mapping environment.

Generated and verified all four advanced inactive workflow JSON files plus their
source/mapped manifest under factory/local/mapped/advanced/operational. Verified
all four source generators match and whitespace checks pass. No workflow was
imported or activated and the operational runner remains paused/non-admitting.
Preparing the versioned implementation review PR before requesting manual
operational import, as required by factory/AGENTS.md and Constitution I.

Owner imported the four operational workflows in the editor, all inactive and
unpublished with a free guard. Readback found node ID/layout regeneration and
omitted default-valued parameters, plus missing workflow-level timezone and
execution-saving settings. Connections and credential references matched, but
this is not accepted as exact operational import. No imported workflow was run.
Prepared a checked owner-run exact CLI import package with existing workflow IDs
as its only artifact delta. The wrapper validates reviewed source/mapped hashes,
correct project, rootless identity, paused empty slot, no active executions and
inactive workflow state. Its read-only dry run passed; --apply remains the owner
manual import step required by policy. No n8n DB write, import or activation was
performed by the agent while preparing this repair.

### Owner quota provisioning connected and operational qualification completed

Owner provisioned the new deployment's separate 2 GiB/eight-slot btrfs pool.
Read-only checks confirmed private owner/deployment provisioning metadata and
all original empty slot inode/device identities. The maintained connection command
verified a fresh empty executor, paused unheld runner, inactive workflows and free
guard, then connected that pool with admission disabled. The original staging
root and isolated MVP deployment/history were retained.

Native positive controls previously allowed only test-project gateways. Added a
strict operational case for software-factory-operational: exact target, role,
repository and deployment labels, same existing model-egress network membership
and matching network ownership. No gateway was attached to another network.
All 160 executor tests passed, including wrong deployment/repository rejection.
Installed operational executor
01145b0a217d4c4ae9bf72ca50c0365d871dbd8e5118f820e40f2eb12c837240.

The first operational verifier/model/network stages passed, but sealing detected
that the task's second verifier profile was not yet attested. Completed the
missing fixed native verifier probe within the original collection/freshness
window; sealed all nine facts and qualified the exact package at collection age
about 211 seconds. No timestamps were changed, old observations restamped, model
probe repeated or ordinary task admitted. The original seal failure is retained.
Updated the shared controller to test every configured verifier profile before
sealing, and added operational qualification/recycling entry points with read-only
n8n metadata gates rather than requiring another API credential.

Operational services restarted paused; stopped probe outputs/receipts are retained
and acknowledged before returning the four used workspaces. Prepared the owner-run
resume command and checked plan; no agent-performed operational resume, workflow
activation, issue creation or coding occurred. Gemini refinement still awaits its
first actual workflow execution. The prepared product issue remains a private
Ideas-stage draft and is not task approval.

Final pre-resume readback: the running operational executor's read-only package
plan matches the qualified package/boot exactly; all nine checks are positive,
all eight quota slots are reusable and original proof age was 625 seconds.
Qualification retained the unchanged original observations; no expiry rewrite was
performed. Owner-resume dry run passed exact imported artifact checks, free guard,
quiescent proven-stopped executor and unchanged reviewed main. The runner remains
paused and all four workflows inactive. The owner-run --apply step is intentionally
not performed by the agent. Gemini refinement, first Ideas-stage issue, explicit
initial coding approval and the actual product task remain pending.

### First operational refinement poll: pristine UI row initialization mismatch

Owner activated only Refine and created Ideas issue #23. Execution 1 stopped at
Validate entry, before guard acquisition or any remote operation. Issue #23 stayed
Ideas with no comments; busy stayed false. Readback confirmed the initial UI's
blank execution_id/started_at cells were null, whereas the reviewed strict guard
requires strings. Earlier setup validation had incorrectly accepted those nulls.

Corrected setup documentation to use literal setup strings for these two fields
only on the pristine never-acquired row. The real guard code was exercised in a
regression: nulls fail, setup strings pass, and acquisition replaces both with the
real execution ID/ISO timestamp before remote work. Updated owner setup/preflight
commands to reject null context fields early. No workflow code/JSON was changed,
no guard was reset and no n8n row was written by the agent. Owner initialization
of the two unused fields remains the next step; do not retry failed execution 1.

### Operational issue #23: broker evidence budget correction

After owner initialized the pristine control fields, Refine execution 8 acquired
its guard but stopped before its first label write. Independent broker policy
counted raw GitHub repository/PR metadata toward its 256 KiB source budget.
No label write, Gemini call, coding attempt, broker authorization or guard lease
was created. Issue #23 remained Ideas. Later polls observed the existing hold.

Policy now applies the broker's closed evidence sanitizer before counting source
bytes; relevant source bodies remain bounded. Added regressions for oversized
irrelevant metadata and oversized relevant comments. All 226 runner tests passed
(one opt-in skip). A read-only check of issue #23 accepted 65,860 bytes of evidence
and allowed refine scope without issuing a write or creating authorization.
Installed immutable operational runner
beece823873c80b42d53af4c04c499adbc15e000b1be95016d03fdefdbdb6823,
verified source hash and healthy status, and kept it paused. Executor and its
qualification are unchanged. Operational preparation now honors reviewed
operational runner/executor image overrides.

Readback still shows busy=true, execution_id=8, issue_number=23, with no active
writers. Recovery requires owner deactivation of Refine, changing only busy to
false while retaining context, explicit reviewed owner resume, and reactivation
of only Refine. Do not retry execution 8. Automated refinement remains unproven;
no coding approval or product implementation has occurred.

### Gemini unavailability and owner recovery gap

Fresh execution 21 confirmed the entry label pair and passed Gemini countTokens,
but generateContent returned HTTP 503 UNAVAILABLE on all three bounded attempts.
It retained the guard, published no comment and admitted no coding job. Owner
returned issue #23 to Ideas and cleared n8n busy following incomplete guidance.
Execution 24 was then definitively refused before any new GitHub write because
the separate broker lease still belonged to refine:21. Issue #23 remains Ideas,
with zero comments; control is held by execution 24.

Added owner-only recover-refinement.py for this narrow unpublished-first-entry
case. It independently verifies unchanged Ideas source, exact two confirmed
entry effects, no uncertain effects, failed executions, inactive workflows and
no coding reservation. Apply appends recovery/retirement/abandonment events
through the installed runner's deployment history fence. Old guard history is
retained and the retired guard cannot authorize further writes. Default is
read-only; it does not reset n8n, write GitHub, replay workflows or grant approval.
All 13 broker policy tests pass, including dry-run preservation, fresh entry
following owner recovery, retired guard refusal and unsafe-recovery refusals.
Live preflight correctly refuses while Refine remains active. Owner review,
deactivation and explicit apply remain pending; no lease was retired by the agent.

### First real-repository automated refinement completed

After explicit owner lease recovery and fresh scheduling, issue #23 received one
Gemini refinement comment (2026-12-02T14:36:47Z) and reached Ready for approval.
Its source digest remains 9665ee0f8950e006ffd6bf9aa2cc4b03156f2f98c368c9711f87145c3b2b4418;
reported usage was 1,059 prompt and 377 candidate tokens. No owner questions were
produced. Subsequent execution 32 completed an ordinary no-work poll, released
the control row and confirmed idle. Readback shows busy=false and no issue held.
Operational runner preflight returned ok=true for the qualified package
00e98054e754f922ee4c76439f35963dcf7dcafceb9125ebaf35eae895bbb115.
Only Refine is active. Reserve, Collect and Track remain inactive. Real-repository
automated refinement has now passed; initial owner coding approval, coding,
independent product verification and product PR acceptance remain pending.

### First operational Reserve: native broker pagination correction

Owner approved issue #23 and activated the remaining workflows. Reserve execution
35 acquired the n8n guard, then stopped at Read queue events with n8n's identical
response limit. It made read-only broker calls; no coding reservation or attempt
was created and issue #23 remains Approved. The control row remains held by 35,
with no selected issue. Runner was paused before preparing the reviewed import.

Reproduced the repeated first page using n8n 2.48.8's actual request-helper factory,
internal VM resolver and native pagination loop with synthetic 201-row responses
in a disposable network-disabled container. Prior tests evaluated expressions
individually and missed the native internal resolver retaining the page inside
the large translation expression. Small expressions now advance parameters.page
from the original request and derive a distinct page request UUID by XORing the
zero-based page counter into its low 48 bits. Other parameters, UUID version and
variant, original first-page identity, and original UUID entropy are retained.
No external authority or paging bound was expanded.

Added the actual internal helper loop to maintained native regression tests for
every paginated typed broker node. Final checks passed: 265 closed request/VM
fixture checks, and native checks Refine 142, Reserve 54, Collect 93, Track 95.
Each native multi-page case reads all 201 synthetic rows in three requests,
preserves filters and uses distinct identities. All four generator checks passed.
Compared generated graphs: only pagination expressions and associated notes
changed (15/6/8/10 nodes). Prepared inactive operational mappings offline.
Owner review and manual import of corrected JSON, control-row busy-only reset,
explicit resume and deliberate activation remain pending. No failed execution
was replayed, guard reset, operational workflow imported or task approved by the
agent. Existing owner approval of issue #23 remains intact.

### Operational Reserve succeeded; first job never created

After owner imported a705e67 and resumed/activated workflows, Reserve execution
76 completed through reservation, confirmed Building/attempt marker, accepted
start, and guard release. Issue #23's original approval was preserved. Attempt
2128fa31-2758-5649-94ca-ebd62a926c1d owns generation 1.

Agent registration 01f23e44-1bf1-4150-bb93-cb2bf80cc554 failed during isolated
network creation before any container-create request. The executor retained an
exact container-create-not-issued proof, empty observed container inventory and
no assigned container ID. A separate labeled synthetic network diagnostic failed
with Docker's explicit 'all predefined address pools have been fully subnetted'.
The daemon contained 31 bridge networks including retained synthetic job networks.

Removed only five empty networks belonging to synthetic stopped jobs from the
old approved-task fixture after checking each persisted exact stopped proof,
execution/configuration labels, fresh empty endpoints and absence of running job
containers. Preserved all job histories, outputs, receipts and other networks,
including empty networks whose job state was unknown. Exact cleanup receipt is
private factory/local/operational/retired-empty-networks.json. No generic prune or
job restart occurred. Admission was paused while the operational attempt remains
held, status awaiting_stop, with its source and original failed result intact.

The current runner distinguishes not_started from an actual stopped execution;
it refuses to invent stopped evidence or release the reservation. Forward owner
recovery for this registered-but-never-created case remains necessary before a
fresh coding attempt. This is not a successful coding/verification/PR run. All
four n8n workflows remained active at last readback; owner deactivation is needed
before recovery. Do not clear the attempt's hold, reset approval or replay it.

### Prepared explicit no-create owner recovery

Owner deactivated/unpublished all four workflows. Readback shows no active
executions, busy=false, and unchanged issue context; runner admission is paused.
Added recover-not-started.py for the exact held first-agent case. Default dry run
passes against attempt 2128fa31-2758-5649-94ca-ebd62a926c1d and the executor's
immutable not_started proof. No recovery mutation or GitHub publication was
performed by the agent.

Owner apply archives the exact unused registration, original failed result,
no-create proof and fresh executor inventory through the existing deployment
history fence. Historical phase records remain unchanged; only the active
registration projection becomes empty after proof that creation was never issued.
It preserves the failed outcome, independently authorizes the trusted Stuck
comment/state transition through the existing broker policy, and releases only
following confirmed effects. It leaves admission paused and grants no retry.
No stopped proof, coding result or verification success is fabricated. Lost
acknowledgments retain the slot and the original broker request for reconciliation.

All 233 runner tests passed (one existing opt-in skip), including synthetic
end-to-end failure publication/release, read-only preservation, original-history
retention, unsafe proof/source/writer refusals, and lost-response no-repost
coverage. Initial full-suite failure was a test expectation using intent rather
than the journal's pending status; corrected the expectation and reran the suite.
Final real-deployment read-only recovery plan passed. No workflow JSON, runtime
image or executor qualification changed. Owner review/apply, resume and a fresh
explicit retry approval remain pending.

### Retry reached Codex; oversized output and stream failure retained

Owner no-create recovery released attempt 2128fa31-2758-5649-94ca-ebd62a926c1d.
Fresh owner approval produced attempt 59b8abca-5637-5b98-a62c-0568e31e6a73,
generation 2, agent job 4b4de285-da6d-48c6-9659-0c81161710d7. Its isolated network,
quota, capability and container launched. Codex executed several inspection
commands, then reported a stream disconnect before response.completed. Protected
supervisor/payload exit codes were both 1; the structured result file is empty.
The current 30-second per-request stream cap is a plausible contributor, not a
proven upstream diagnosis. No implementation or verification success is claimed.

The executor retained normal stopped proof and output_hold=true. Inspection found
12,247,699 source bytes, exceeding the immutable 8 MiB output cap; a full inert
snapshot is 12,472,320 bytes. Earlier tiny native fixtures did not expose this
real-repository sizing mismatch. Collect execution 112 journaled a failure intent,
but its POST was rejected at the API's readiness gate (503, broker writes paused)
before a broker request or GitHub failure comment was issued. It retains busy=true
and issue #23 remains Building. The terminal stuck result and reservation persist.

Prepared the product policy/default with 32 MiB output capacity and a runner
pre-staging guard that rejects an already oversized task before registration or
model calls. Prepared a bounded 120-second gateway stream maximum, still bounded
by the original job deadline and allowing shorter owner limits. These source
changes are not installed; current private policy/package and images remain
unchanged. New package review, configuration/mapping updates and qualification
remain necessary before another approval.

Added archive-failed-output.py for owner-only failed-result retention. It checks
fresh exact stopped inspection, unchanged protected context, nonzero supervisor
and payload exits, exact payload-log hash, empty result and retired capability.
Apply records an explicit retention-only 32 MiB exception without changing the
original execution policy/profile or stop proof, and saves the full inert failed
snapshot. Successful/nonempty results are refused. Final actual-job dry run passed
with applied=false, snapshot_bytes=12472320; no hold was cleared or artifact
published by the agent. Subsequent owner-controlled Collect publication/release
can use the existing failed result; it cannot reconstruct successful coding.

Checks passed: 235 runner tests (one existing opt-in skip), 163 executor tests,
and 25 gateway tests. Coverage includes rejecting oversized source before job
registration, failure-only archival preserving all source/context/proof, refusal
of running/changed/successful evidence, slower coding streams, original job
bounds and shorter owner limits. No operational workflow import, guard reset,
retry or approval was performed by the agent. Owner archival/recovery is pending.

### Output archival succeeded; pending failure journal needs explicit publication

Owner applied failed-output archival and reactivated Collect. Executor now retains
the full stopped output; current package readiness succeeds when the occupied
slot is allowed. Fresh Collect execution 239 stopped at Plan collection with
Unknown advanced failure write. It performed no new GitHub write. The earlier
execution 112 had journaled a pending comment before the API returned readiness
503; no broker failure-comment intent exists for this attempt. Earlier guidance
missed the planner's deliberate pending-journal refusal. Issue #23 remains Building
and guard 239 remains held. Only Collect is active at last readback.

Prepared recover-failure-publication.py for precisely this unissued-journal case.
It checks exact failed guard, inactive workflows on apply, no writers, current
accepted deployment/package, complete matching executor stopped proofs and saved
output, unchanged approved source and exact pending trusted failure body. It
refuses any prior failure broker intent, even without a receipt, rather than
inferring safe repost from a missing GitHub comment. Apply records explicit owner
recovery and uses the existing broker/source/effect checks to publish Stuck and
release only after confirmed comment/state effects. Original result/proofs remain
unchanged. Shared the existing failure publisher with no-create recovery; no
operational workflow JSON, runtime image or qualification changed.

Actual-deployment dry run returned verified=true, applied=false and target=Stuck;
workflows_inactive=false accurately records the remaining owner gate. Owner
publication and busy-only reset remain pending. Synthetic tests cover complete
publication/release with unchanged failure result and stopped proofs, dry-run
preservation, prior-intent refusal, active/writer/guard/output/proof mismatches,
and lost acknowledgement retaining the slot with no second POST.
Full runner suite passed: 239 tests, with one existing opt-in skip.

### Corrected output/runtime package installed and natively qualified

Owner recovered the exact unissued failure publication, confirmed Stuck, released
the attempt/slot and cleared only busy. Verified all workflows inactive/unpublished,
no active writer and an empty unheld runner slot. Paused the runner. Validated the
saved failed agent output through the normal executor client, acknowledged its
exact artifact and returned the quota workspace; original outputs/history remain.

Installed operational runner
2e9958c318e5b7372476432b7bc031553e1e805652301339957941879abaab16
and gateway
a5de557d74f89366916938d2e253f7bf5f3cda91e28f80ccdfb0ae72705f09cb.
The reviewed product policy now has 32 MiB output and hash
65188d002d0ae4d57cca6ccea4990b8d6484d718ac756163fc01177d1e15f20f.
Private profiles/context matching were regenerated from that policy; admission
stayed disabled. Executor image, product verifier/base revision and credentials
are unchanged. Gateway was replaced with the bounded 120-second implementation;
the executor records its exact new container/image identity. Prepared inactive
workflow mappings for the new policy, without importing/activating them.

All required native stages passed for the new package: both verifier profiles,
GPT-6.1-Sol low via ChatGPT gateway, and agent isolation/network controls. Sealed
and qualified the original fresh collection 8b554fb2-0a86-4eb7-93d2-a4d5901351e8,
package 8562c5e07f65b19fa4313558fa7b3d2f6bc00a28a6eac5de35c8889a5c5180fe.
No evidence timestamps were rewritten. Normal acknowledged-output retention
verified all four stopped probe outputs and returned their workspaces. Services
restarted healthy and paused; all workflows remain inactive. No ordinary coding
retry or task approval occurred. Owner review/import of the new mapped policy,
explicit resume and fresh retry approval remain pending. The first real product
implementation, independent verification and PR remain unpassed.

### Owner import succeeded; stale workflow review pins corrected before resume

Owner imported 0f37da7 successfully and explicitly attempted resume. Its saved
preflight diagnostic refused all four reviewed workflow hashes: the replacement
runner contained the reviewed pagination JSON, but the private runner config still
pinned the older pre-pagination source. The resume wrapper rolled admission back
to disabled and kept every workflow inactive. No coding task ran.

Updated resume preparation to bind source pins to the successful owner's exact
import commit, mapped-source manifest and hashes read from the immutable installed
runner files. All three sources must agree. Only then may --apply align the
workflow_hashes table; a parsed-config equality check preserves every other field.
The runner restarts paused so its cached config matches, before the existing
owner-proof acceptance/resume path. Default planning is non-mutating and reports
alignment needed. Unreviewed installed/source mismatches fail before admission.
Two focused tests passed for exact table-only/idempotent changes and invalid or
missing hash tables. Actual deployment dry run confirmed exact reviewed source
and the required stale-pin alignment.

Retried the same already-authorized owner resume record, 'Reviewed corrected
output runtime 0f37da7', after that verified metadata correction. Resume succeeded.
Final preflight is ok=true for package
8562c5e07f65b19fa4313558fa7b3d2f6bc00a28a6eac5de35c8889a5c5180fe;
all four workflows remain inactive, guard free, and no retry approval was granted.
No runtime image, native qualification or workflow JSON changed in this correction.
Owner workflow activation and fresh issue #23 retry approval remain pending.

### First real-repository product task reached verified owner QA

Fresh owner approval produced attempt 66fa8953-2865-539d-b9f9-76539449c7d6.
GPT-6.1-Sol low via ChatGPT sign-in completed the text-statistics utility under the
corrected qualified output/runtime package. Independent offline verification
passed all 12 immutable trusted product contract tests and all 10 product unittest
tests: zero failed, errored or skipped. The trusted outside-product baseline check
passed; no flagged paths. Agent-reported uncertainty about unavailable Git metadata
is retained separately in the PR and does not replace the independently passed
image-owned baseline comparison.

Verified/pushed candidate e0df3c872782bab042f2f7e79201fd514be7c4e9,
verification 8db3ccd5-1d12-44c6-a9c9-a65a658f74a5, policy
65188d002d0ae4d57cca6ccea4990b8d6484d718ac756163fc01177d1e15f20f.
Collect execution 261 independently confirmed PR creation, result marker, Your QA
label transition and task release, then completed and released its workflow guard.
Actual PR: https://github.com/MBroholm/software-factory/pull/24. Issue #23 is Your QA;
attempt status is released and reservation is empty/unheld. All GitHub effects were
performed by the reviewed workflows; the agent did not manually publish or merge.

Read/reviewed PR diff: changes only product/README.md, removal of product/ideas.md,
new product/text_stats.py and product/tests/test_text_stats.py. It implements the
stdlib UTF-8 CLI, original-newline character counting, expected error handling and
tests. Real-repository automated refinement, explicit owner approval, coding,
independent verification and PR/QA handoff have now passed together. Owner review,
merge and tracking to Done remain pending. Earlier failures and recovery evidence
remain retained; this does not establish unsupervised reliability across other tasks.

### Owner merged first product PR; tracking completed

Read-only GitHub verification confirms PR #24 merged at 2026-12-03T08:07:26Z,
merge commit 068dcd6ec2f22b6125ae5a5b6cfd087896db9021. The reviewed tracker moved
issue #23 to the Done label; the issue remains open. Workflow readback shows
busy=false with no held issue and subsequent successful scheduled polls. All four
workflows remain active. The owner performed the merge; no agent merge or issue
closure was performed.

The first real-repository refinement -> explicit approval -> coding -> independent
verification -> PR -> owner merge -> Done cycle is now complete. This demonstrates
one accepted product task, not unattended reliability. The execution policy's
reviewed baseline still predates the merge and must be refreshed/reviewed before
further coding tasks; broader cleanup/hardening remains separate work.

### Owner-requested post-product cleanup and hardening review

Owner requested cleanup and reviewed-baseline refresh after PR #24 merged. The
requirements checklist remains 16/16 checked; no checklist markers were changed.
Incorporated the owner's existing origin/main merge into the implementation branch
locally, preserving the accepted product. Paused operational coding admission with
an empty unheld slot. No workflow was deactivated/activated or operational policy
changed by this cleanup pass.

Implemented exact stopped-job network retirement after validated output
acknowledgement and quota return. It requires the retained network ID, deployment/
job/configuration labels, private bridge properties, stopped proof and only the
trusted gateway endpoint. Live registrations, changed labels and foreign/job
endpoints are refused. Disconnect/delete intents precede writes; lost-success
readback completes without repeating either write, while an endpoint/network still
present after an uncertain write stays held for owner reconciliation. Cleanup gets
a separate bounded maintenance RPC budget and cannot extend job execution.
Workspace acknowledgement remains valid if network cleanup is pending; later
stopped-output observation retries only the guarded readback. Outputs, proofs,
registrations and histories remain retained. Source is implemented/tested, not
installed in the operational executor yet.

Added prepare-product-baseline.py. It derives exact protected Git blob/mode entries
from an explicit reviewed commit, checks full-source/archive headroom, builds from
a verified local immutable verifier and produces a private review-only policy/
receipt bundle. It never writes live configuration, maps workflows or approves
work. Against merged main 068dcd6ec2f22b6125ae5a5b6cfd087896db9021:
12,249,605 source bytes; 254 protected outside-product files; estimated output
13,562,373 bytes within 32 MiB. The built review verifier
fefffb908c1fbfe7f4dac9df588d9fcf5957a01954b19996e3e79260500a4f40
passed all 12 trusted checks; an outside-product README edit failed exactly the
baseline check. Review policy hash
f4198889f849ed9847342a192fa866b3704dd95b067512eff990ad9010d5cab5
is prepared only, not adopted. Initial local digest-FROM resolution attempted a
registry lookup and failed; preparation now verifies/tags the existing local image
before the network-disabled build. No credentials were supplied to the fixture.

Updated current README, authoring, architecture, daily operation, setup/recovery
and evidence entry points to distinguish the accepted four-workflow operational
cycle from historical isolated/manual and systemd stages. Grouped state-specific
recovery commands. Marked T056–T058 from their actual owner review/import/genuine
run evidence; T065–T067 source preparation is complete. Broader lifecycle/matrix
items remain unchecked, and unsupervised reliability is not claimed.

Final checks: 243 runner tests passed (one existing opt-in skip), 171 executor
tests passed, all four workflow generator checks passed, and whitespace/ignored
private-bundle checks passed. No workflow execution parameters/JSON changed in
this batch. The implementation PR is the concrete review bundle. Its merge will
change outside-product source, so the final production baseline must be prepared
from that post-merge commit before policy adoption, package qualification, owner
matching import/resume and another task. The operational runner remains paused.
