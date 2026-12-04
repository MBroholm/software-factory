# Software Factory architecture

Root `compose.yml` builds and runs n8n, runner, executor and model gateway on
the dedicated rootless `factory-isolated` Docker context. Named volumes preserve
n8n settings and private factory state; host quota-backed storage holds temporary
workspaces. Coding uses GPT-6.1-Sol low through ChatGPT sign-in; Gemini handles
refinement. The current deployment completed issue #29 / PR #30 through owner
merge and Done. This demonstrates the cycle, not unattended reliability.

```mermaid
flowchart LR
    Owner["Owner: specification, approval, review and merge"]
    GitHub["GitHub: issues, branches and PRs"]
    n8n["n8n: refine, reserve, collect, track; shared fail-stop guard"]
    Runner["Trusted runner: persistent ledger; one attempt slot; GitHub credentials"]
    Executor["Trusted executor: rootless Engine socket; job registry; quota slots"]
    Agent["Untrusted coding container"]
    Verifier["Independent offline verifier container"]
    Gateway["Trusted gateway: ChatGPT auth; fixed model; job-bound capabilities"]
    Model["ChatGPT model service"]
    Owner <-->|specification, approval and merge| GitHub
    n8n <-->|private authenticated typed API| Runner
    Runner <-->|scoped reads, publication and push| GitHub
    Runner <-->|private authenticated job and artifact API| Executor
    Executor -->|fixed reviewed profile| Agent
    Executor -->|separate fixed reviewed profile| Verifier
    Agent <-->|only approved model route| Gateway
    Gateway <--> Model
```

n8n uses a runner bearer for orchestration and a Gemini credential for refinement. The runner separately
holds GitHub orchestration and Git transport credentials. Only the gateway holds
ChatGPT sign-in. Executor receives the task Engine socket and host process/cgroup evidence, with
no GitHub or provider credential. The trusted startup initializer also reads the
Engine and copies owner inputs into private role storage; it never launches tasks. Tasks cannot select arbitrary
mounts, Docker commands or network destinations. Tests execute offline in their
own container, separately from coding.

The owner explicitly approves the exact task scope. Reserve reads the current
policy from the authenticated runner, freezes it into the attempt, and journals the
Approved → Building handoff before starting an attempt. Runner validates source,
executes coding, freezes the resulting candidate, independently verifies it and
pushes the exact verified SHA. Collect publishes the PR or the matching question/
failure outcome. Track verifies the exact PR/head and owner merge before Done.
Changes to existing tests or repository automation produce the review warning;
passing tests alone do not prove the implementation is correct.

The n8n guard serializes workflow writes and remains held on ambiguity. The
runner ledger separately owns the durable attempt slot and effect receipts.
Restarting containers, closing an issue or setting Done does not prove a job
stopped. Unknown effects require readback/reconciliation, not replay or guard
reset. Only the owner performs a reviewed guard reset.

Current and completed attempt/publication history persists across restarts.
After a validated immutable output download, runner acknowledges the exact output;
executor archives protected receipts and returns only the original proven-stopped
quota workspace. After confirmed release, stopped task containers are removed
automatically; raw bundles/logs expire after seven days. Compact histories, proofs
and Git candidates remain. Held/question/native jobs are protected; see
[retention details](operations.md#automatic-job-cleanup). Factory backup/restore
and retired-server migration have been removed.

Fresh native probes may be explicitly owner-qualified for the exact executor
package/configuration and host boot, without changing their original timestamps.
Live identity and per-job isolation/quota enforcement remain checked. Changed
package/boot/session/collection requires fresh qualification. Startup is paused;
qualification, task approval and workflow activation are separate actions.

See [current operation](operations.md),
[permissions](permissions.md), [review](review.md) and
[recorded MVP evidence](../evidence/advanced-foundations.md).
The earlier [Basic B adoption record](../evidence/basic-b-adoption.md) is historical
server evidence, not proof of current operational adoption.
