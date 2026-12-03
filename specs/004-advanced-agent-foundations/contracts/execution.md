# Contract: Restricted execution and model access

## Runner → executor

Private authenticated API, inaccessible from n8n, agent, tests and gateway. Use a separate executor bearer, never the orchestrator bearer. Bound JSON control metadata to 256 KiB, reject duplicate/unknown keys and unsupported versions, and do not expose general Docker APIs. Artifact content uses the separately bounded streaming interface below; it is not embedded in control JSON.

| Request | Contract |
|---|---|
| `PUT /v1/jobs/{job_uuid}` | Version, deployment, attempt/generation, stage, approved image/policy IDs, accepted input artifact ID, assigned workspace ID, bounded context reference, original attempt deadline. Executor resolves images/volumes/argv/network profiles from reviewed configuration. No caller-supplied bind path, Docker command, capability, network or arbitrary environment. |
| `POST /v1/jobs/{job_uuid}/start` | Registered immutable configuration hash. One launch claim only. Duplicate exact request returns current state; altered content conflicts. Persist intent before Engine create/start; lost acknowledgement is unknown. |
| `GET /v1/jobs/{job_uuid}` | Identity, configuration/inspection hashes, state, bounded sanitized result summary, stopped receipt when proven, and immutable output artifact ID only after stopped proof and snapshot validation. A missing/foreign container is unknown unless a prior durable terminal receipt proves the exact job stopped. |
| `POST /v1/jobs/{job_uuid}/stop` | Exact immutable identity and cancellation/deadline/owner reason. Stops all job descendants, never removes receipt/state. Idempotent observation of an already stopped exact job is allowed. |
| `POST /v1/jobs/{job_uuid}/acknowledge-output` | Exact execution, immutable output artifact ID and bundle SHA-256 after runner download/validation. Require a proven stopped, currently non-running exact container, retired model capability and validated immutable output. Archive protected receipt files and return only the original quota subvolume, retaining inode/quota identity. Never remove registry/artifact history or follow task symlinks. Repeated acknowledgement cannot clear a reused workspace. Partial cleanup stays unavailable for manual reconciliation. |
| `GET /v1/health` | Daemon/session identity, isolation-policy/image/limit readiness and reconciliation state. Process liveness is distinct from admission readiness. |

A malicious runner client cannot select unrelated mounts or daemon resources through these fields. The executor itself remains trusted and holds powerful daemon authority; review its source/configuration as control-plane code. Persist registrations before external Engine effects and reconcile exact labels/container IDs before any replacement. Never restart an execution container or adopt an unrelated container merely sharing a name.

Native proof collection and sealing retain their five-minute freshness window.
An explicit owner-side `--qualify-readiness` command may accept the complete,
fresh, confirmed collection while ordinary admission is disabled and the entire
deployment is stopped/reconciled. This qualification binds the original evidence
hash to the exact package, boot, daemon/session, gateway and authority-directory
identities; it does not change observation timestamps or activate admission.
It remains valid for that unchanged package and boot. Each admission still checks
live daemon/gateway identity; each job enforces reviewed profiles, kernel quota
denial and fixed network/capability rules. Package/configuration/boot/session or
collection changes require new qualification; expired unqualified evidence is
always refused. No HTTP caller can create or refresh a qualification.

## Runner ↔ executor artifact transfer

Use the same private runner authentication and deployment/attempt/job authorization as the job API. The runner has no Engine socket and does not require shared writable repository storage with the executor.

| Request | Contract |
|---|---|
| `PUT /v1/artifacts/{artifact_uuid}` | Register deployment, attempt, job, direction (`input`/`output`), manifest, declared byte/file counts and bundle SHA-256. Runner may register inputs only; executor creates output registrations from stopped jobs. IDs are immutable: identical registration returns existing state; differing identity/content conflicts. |
| `PUT /v1/artifacts/{artifact_uuid}/content` | Runner streams an uncompressed tar input bundle within the registered and deployment byte/file limits. Validate manifest/digest and safe paths before atomic acceptance. Partial or invalid input stays unavailable to jobs. An identical interrupted upload may restart staging without changing the registration or launching work. |
| `GET /v1/artifacts/{artifact_uuid}` | Authorized immutable manifest, digest, byte/file counts, direction, identity binding and state (`staging`/`accepted`/`rejected`). No host storage paths or secrets. |
| `GET /v1/artifacts/{artifact_uuid}/content` | Authorized accepted bundle only. Output becomes downloadable only after exact-job stopped proof and an executor-owned immutable snapshot. Runner independently validates the digest, manifest and file safety before importing. |

Executor derives task volumes from accepted input IDs. It snapshots outputs only after all writers have stopped, validates them, and atomically publishes the output bundle and its digest. Reject task `.git`, absolute/traversal paths, duplicate archive paths, escaping symlinks/hardlinks, devices/FIFOs/sockets and unsupported archive extensions; enforce actual streamed size/file limits rather than trusting declared sizes. Never extract directly into runner repositories or follow an archive link while creating later entries. Candidate and verification exports use the same interface.

Bind every transfer to deployment, attempt and job; cross-attempt reads/writes fail. Preserve original partial-work/output provenance across continuations. Retention cleanup must not remove artifacts referenced by retained or unresolved attempts, and must never delete uncertain execution evidence. No caller-supplied host bind path or unrestricted filesystem endpoint is introduced.

## Execution profiles

| Property | Agent | Verification |
|---|---|---|
| Network | Dedicated internal bridge and namespace filter allowing only model-gateway IP/port | `none`, task-local loopback fixtures permitted |
| Files | Validated task-only export, fresh config, bounded scratch/output | Exact candidate copy, read-only trusted harness, bounded scratch/output |
| Credentials | No GitHub/runner/executor/provider credential; gateway accepts job-scoped model capability | None |
| Payload identity | Dedicated unprivileged UID; all capabilities dropped; no-new-privileges | Same |
| Trusted supervisor | Read-only PID 1, distinct UID, fixed policy; minimum initial filter/identity/signal capabilities | Same without network-administration capability |
| Authority | No socket/devices/host namespace/privileged mode/published ports or arbitrary mounts | Same |
| Limits | Reviewed image, CPU/memory/PIDs/tmpfs and writable-volume quotas, output cap, stage/attempt deadline | Same, plus policy suite cap |

Supervisor removes network-administration capability after filter installation. Mounts and read-only root prevent child alteration of supervisor, filter policy or trusted receipt directory. Supervisor receipt is written to a root-owned channel not writable by the payload and collected by executor; agent result files remain untrusted. For supported hosts, preflight must prove descendant teardown through namespace/cgroup inspection and real fixtures; a bare parent exit or PID lookup is insufficient.

Docker stopped proof has two evidence paths. Normal completion requires the protected supervisor receipt plus matching terminal Engine inspection. If supervisor death/OOM prevents that receipt, the executor may append an abnormal recovery receipt containing the exact deployment/daemon/job/container registration, terminal Engine inspection and independently verified termination of the complete process namespace/cgroup. A missing container, name alone, or unavailable descendant evidence cannot establish stopped proof; preserve the hold until evidence is obtained.

An abnormal recovery receipt proves termination only. It cannot certify successful agent completion or verification; without cancellation the attempt produces an interrupted/Stuck result. Cancellation retains the existing cancelled-result path. Release still requires existing effect/publication gates, and no execution is restarted to reconstruct a missing receipt.

Disk limits must cover task writable storage as well as tmpfs. Use quota-backed per-job storage on the acceptance host; unsupported quotas fail preflight rather than allowing unlimited task-volume growth. Aggregate job limits must fit host reserves for runner/n8n. Limit output collection without deadlocking full pipes.

## Deadline and shutdown

Runner records the attempt deadline once before preparation. Each job receives the remaining bounded duration; executor rejects expired or extended deadlines. Trusted supervisor uses a monotonic timer and wall deadline, stops on clock uncertainty and never derives a fresh full budget from API restart. Useful work stops by attempt second 1,790 and full cleanup by 1,800. Do not use Docker restart policy for jobs. API/executor failure must not disable the in-container timeout.

Executor shutdown rejects new jobs, stops registered jobs and persists terminal inspection before exiting. If it dies unexpectedly, supervisors still enforce deadlines; restart enumerates registrations and refuses new work until exact reconciliation. Daemon/host restart cannot resume jobs with a new budget. Unknown daemon identity, missing receipts or a live unregistered job holds admission.

## Agent → model gateway

Executor registers hashed expiring job capabilities in a dedicated private registry volume mounted read-only by the gateway; agents cannot mount it and no capability-administration HTTP route is exposed on their networks. A fresh Codex configuration targets the internal gateway; repository config cannot add providers, tools, login/refresh paths or alternate base URLs. Gateway accepts a short-lived job capability bound to the registered job/model and expires it at the attempt deadline. It forwards only approved model protocol paths to one fixed TLS-verified upstream and configured model. It owns provider authentication, strips caller destination/auth headers, rejects redirect responses and arbitrary tool/provider overrides, and never exposes generic CONNECT or arbitrary HTTP forwarding. Streaming is bounded by the same deadline. Rotate/invalidate capability after stopped proof.

The pinned CLI/gateway/account combination must pass a real bounded model request and synthetic malicious routing probes on the isolated host before adoption. If the existing account transport cannot use the approved gateway, stay paused and present the compatibility failure to the owner; do not change provider/account mode or billing automatically.

## Required real isolation probes

Allowed model exchange plus task-file edit; denied public DNS/TCP/UDP/IP and IPv6; denied gateway other ports, host gateway/loopback services, runner/n8n/executor and unrelated job addresses; denied socket/SSH/config/other-task access; privilege/setuid/capability and namespace escape attempts; supervisor signal/replacement attempts; malicious test egress and ledger access; background descendants, memory/PID/disk/output exhaustion; controller kill, daemon restart, full elapsed deadline and cancellation. Record source/image/policy/host identities and actual outcomes. Static Compose inspection is necessary but cannot replace these probes.
