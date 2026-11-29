# Research: Advanced Agent Foundations

Research date: 2026-11-29. Sources describe capabilities; proposed controls below are design decisions, not claims of completed validation. Research-agent dispatch was attempted as required by the planning skill; both agents failed with a usage-limit error. Research was completed directly against maintained source and primary documentation.

## 1. Preserve the runner core and replace its execution adapter

**Decision:** Retain Python 3.12+, FastAPI, SQLite and the existing approval/effect ledger. Introduce versioned execution identities and a Docker executor adapter. Keep the legacy systemd adapter for historical receipt interpretation and rollback tooling; advanced mode never falls back to it. Use pinned Python/Node/Codex image builds and lockfiles, with image digests recorded at admission.

**Rationale:** `worker.py` currently launches Codex under systemd; `services.py`, `config.py`, `ledger.py`, and `reconciler.py` hardcode user-unit identity and cgroup proof. Merely packaging the API would leave the host worker dependency and would misinterpret container exits as legacy stopped proof.

**Alternatives considered:** systemd inside the runner container adds host/user-manager coupling; running the agent beside the runner retains same-account credential exposure. A full runner rewrite would risk established approval and recovery behavior.

## 2. Independent verification on immutable candidate content

**Decision:** Stop the agent, transfer its immutable task-only output through an authenticated manifest/digest-validated executor artifact interface, and safely import it into a runner-owned repository, create a local candidate commit, and verify an exported copy of that exact candidate. Required commands, image digests, test inventory and success adapters come from an owner-reviewed policy outside the candidate. A pass requires at least one qualifying change, passed counts meeting each protected suite minimum, zero failed/errored tests and only policy-approved stable skip IDs, all required commands passing, stopped test descendants, and unchanged tracked source. Push only that candidate SHA after existing approval/cancellation rechecks.

**Rationale:** Existing `git.py` checks ancestry/diff/cleanliness and owns pushes, but `worker.py` trusts `result.checks`; `collection-runtime.cjs` explicitly calls these agent-reported. Exclude `.git` from untrusted mounts; importing files must reject traversal, escaping symlinks, special files and submodule surprises. A task may alter its tests; warning is mandatory and must not be mistaken for independent test authorship.

**Alternatives considered:** rerunning agent-suggested commands lets the task choose a weaker check; running tests in the credentialed runner executes arbitrary task code with trusted privileges; checking a mutable shared worktree creates a publication race. Disallowing every test change would exceed the brief, which requires Flagged and a warning.

## 3. Two trust levels, one Compose lifecycle

**Decision:** Use an owner-provisioned dedicated rootless Docker Engine on Linux with cgroup v2 resource delegation. Compose manages n8n, runner, executor and model gateway on that engine. Only the small trusted executor receives its Unix socket; the runner sends bounded execution requests over a private authenticated control channel. The executor validates fixed image/policy identifiers, derives task volumes itself, and rejects arbitrary Docker parameters. Neither agent nor tests receive the socket. Rootless mode is a host prerequisite, not a nested privileged daemon.

**Rationale:** Separate runner credential custody from container-management authority. The executor still has powerful authority within that daemon and is trusted code, never repository-supplied code. A dedicated daemon/account reduces blast radius but is not a claim of protection against a compromised executor or kernel.

**Alternatives considered:** passing the host's rootful socket directly to the agent is unacceptable; directly giving the runner a socket combines secrets and daemon authority; Docker-in-Docker with privileged mode defeats the intended boundary. Rootless support and enforced limits must be measured on the acceptance host, never assumed.

**Sources:** [Rootless mode](https://docs.docker.com/engine/security/rootless/), [rootless operating tips](https://docs.docker.com/engine/security/rootless/tips/), [daemon access](https://docs.docker.com/engine/security/protect-access/).

## 4. Model-only network access requires enforced filtering

**Decision:** Give each agent job a separate internal bridge joined only by that agent and the trusted model gateway. The gateway exposes only the configured model request paths and forwards to a fixed HTTPS upstream; no arbitrary proxy, CONNECT, redirect-following, tools, or user-selected destination. Enforce packet filtering in the execution network namespace: only the gateway's model port, established replies, and loopback are allowed; drop other IPv4/IPv6 and outbound DNS. Pin the gateway address locally, so the agent does not need external DNS. The trusted job supervisor installs and verifies rules before dropping the child's privileges. Startup probes must cover gateway/host addresses, other services, IPv6, DNS and external IPs. Tests use `network_mode: none` with task-local loopback fixtures only.

**Rationale:** Compose `internal: true` creates an externally isolated network; it is not by itself an application-level model allowlist. Namespace filtering also denies host/gateway reachability. The agent child has no network-administration capability and cannot alter the rules. The gateway is not a route into runner or n8n.

**Alternatives considered:** hostname-only allowlists do not address IP traffic or redirects; a shared factory bridge exposes controls; unrestricted dependency installation defeats model-only access. Provision tools/dependencies into reviewed images before execution.

**Sources:** [Compose networks](https://docs.docker.com/reference/compose-file/networks/), [bridge networking](https://docs.docker.com/engine/network/drivers/bridge/), [no-network driver](https://docs.docker.com/engine/network/drivers/none/), [seccomp](https://docs.docker.com/engine/security/seccomp/).

## 5. Deadline enforcement survives API failure

**Decision:** A reviewed supervisor is PID 1 in each execution container. It launches repository code as a separate unprivileged UID, drops all child capabilities and sets no-new-privileges. Supervisor capabilities are limited to initial namespace filtering and child identity/signal management; no socket, GitHub token or host mounts. It independently enforces the lesser of the persisted attempt remainder and stage limit, kills/reaps descendants, and exits. PID 1 termination tears down that PID namespace. Containers have restart disabled; a restart never grants a new deadline. Executor reconciliation uses immutable container ID, daemon identity, generation and persisted receipts, not container names alone. If supervisor death prevents its receipt, an executor-owned recovery receipt may prove exact-container terminal state and full descendant termination, but can authorize only interrupted/Stuck or cancellation recovery, never a passing result.

**Rationale:** Docker CPU/memory limits are not wall-clock timeouts. A watchdog only in the runner API fails with that API. An unprivileged payload must not be able to kill, replace, or reconfigure its trusted supervisor. Actual PID-namespace teardown, OOM, daemon restart and time-change behavior are acceptance gates.

**Alternatives considered:** shell `timeout` alone can leave descendants; a deadline only in API polling extends work during API downtime. A trusted supervisor adds code but preserves the existing independent runtime boundary.

**Sources:** [Resource limits](https://docs.docker.com/engine/containers/resource_constraints/), [Compose startup/shutdown](https://docs.docker.com/compose/how-tos/startup-order/).

## 6. Runner-only GitHub tokens with n8n orchestration preserved

**Decision:** Move the existing separate repository-scoped orchestrator and Git transport credentials into the runner, retaining distinct permission sets. n8n uses a scoped runner bearer and a typed GitHub-operation broker. It still decides refinement, reservation, collection and tracking, while the runner validates destinations and authorized effects and executes credentialed GitHub calls. Agents, tests, executor, gateway, and n8n hold no GitHub tokens. Broker operations cannot approve tasks, merge, alter repository settings, or execute arbitrary URLs.

**Rationale:** FR-009 explicitly includes factory custody. Leaving the old n8n GitHub credential installed would fail that requirement. Existing marker formats, receipts and approval authorship remain intact; moving token custody grants no independent approval authority.

**Alternatives considered:** interpret “only runner” as only relative to the agent, leaving n8n tokens, contradicts this feature's explicit assumption. One broadly privileged token would lose existing role separation.

## 7. Preserve the chosen model without silently changing billing

**Decision:** Retain Codex and the owner-selected model. Configure a reviewed Responses-compatible model gateway with fixed upstream/model and trusted-side authentication. No login, refresh, package download, provider fallback, browser tools or external tools occur inside the agent. Validate the pinned Codex CLI against the gateway with the selected existing account mode; unsupported authentication blocks adoption. A change to provider, model, account mode or billing requires explicit owner review, rather than an automatic API-key fallback.

**Rationale:** Existing `codex.py` checks CLI flags and receives a dedicated auth store. The new child needs only a fresh task-scoped configuration pointing to the gateway; provider credentials stay on the gateway. Planning chooses this interface; actual owner account compatibility is an operational acceptance check.

**Alternatives considered:** copy the host Codex home exposes unrelated configuration and sessions; expose broad provider proxying to retain every possible client feature expands egress unnecessarily.

**Sources:** [Codex configuration](https://developers.openai.com/codex/config-reference/), [Codex authentication](https://developers.openai.com/codex/auth/). Review installed CLI capabilities as the first implementation check; do not infer compatibility solely from current web documentation.

## 8. Durable lifecycle and reversible migration

**Decision:** New advanced Compose overlay plus isolated acceptance override; existing base Compose storage names remain unchanged. Import a paused, coherent copy of old runner state into a separately versioned advanced store. Preserve old bundles read-only. Expose tagged historical systemd receipts alongside new Docker receipts; never fabricate one from the other. Move n8n storage between daemon ownership domains only through verified stopped backup/restore, retaining the encryption key. Rollback after advanced work requires a compatible paused export; do not restore stale history.

**Rationale:** `recovery.py` currently validates path-specific coherent bundles. SQLite changes need explicit schema versions and transactional migrations. Compose service removal does not automatically clean dynamically created execution jobs, so executor shutdown must stop and inspect registered jobs before gateway removal, while job supervisors bound unexpected orphan lifetimes.

**Alternatives considered:** reusing old absolute worktree metadata without validation breaks Git registrations; switching Compose names can select an empty volume; `down -v` destroys state; old database restore after new effects forgets history.

All research choices are resolved. Host support, image/CLI compatibility, credential provisioning, measured isolation and operational adoption are explicit implementation/acceptance gates rather than assumed passing results.
