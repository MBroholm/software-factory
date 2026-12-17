# Software Factory permissions

These are the combined-runner source boundaries; operational adoption and owner publishing are
complete as recorded in [the adoption checklist](../evidence/maintenance/adopt-combined-runner.md). GitHub credentials remain in runner; provider sign-in remains in gateway.

| Component | Private authority | Authorized behavior |
|---|---|---|
| n8n reserve/collect/track | Runner bearer only; no control table in current source | Typed orchestration requests. No GitHub/provider token or Engine socket. |
| Trusted runner, orchestration role | Repository-scoped Issues read/write, Pull requests read/write, Contents read and Metadata read | Independently validate owner/source/effects and publish issue/PR outcomes. No merge or initial task approval. |
| Trusted runner, Git role | Separate repository-scoped Contents read/write and Issues read | Fetch and push the verified issue branch without force. No merge. |
| Owner inspection CLI | Read-only retained databases/receipt, dedicated owner Docker context, read-only SQL in existing n8n | Report diagnostic state and next actions, including when runner is stopped. No API key, recovery action, publication change, task approval or readiness grant. Unknown sources remain unknown. |
| Owner targeted task recovery | Protected runner config, current package readiness, original ledger/job/GitHub evidence | Explicit verify/apply for no-create or unissued failure publication only. Recovery code is shipped in the runner image; the host sends bounded snapshot data, never Python source. Unknown effects remain held; no coding retry, new approval or guard reset. |
| Owner maintenance CLI | Private owner n8n API key on the host; owner Docker context | Explicit regular pause unpublishes/drains bound workflows; resume previews and explicitly publishes the current saved, owner-reviewed versions for the previously active subset. No graph import, new task approval, merge or automatic guard reset. The key stays out of runtime/task images. |
| Owner initializer | Input token/auth files, settings volume, read-only host process evidence, dedicated Engine socket | One-time settings and build-image discovery using read-only Engine requests; preserve identity/history. No task launch, model/GitHub request or workflow publication. Runs only during owner startup/update. |
| Trusted runner, Docker job module | Dedicated rootless Engine socket, private registry/storage, read-only host process/cgroup evidence | Launch/stop only registered fixed profiles; enforce quotas/isolation; preserve immutable stopped output; return acknowledged quota slots; retire exact released stopped containers and expire acknowledged payloads after seven days. Shares the runner process and its GitHub custody; no ChatGPT sign-in. |
| Trusted model gateway | Owner-provisioned ChatGPT sign-in; fixed GPT-6.1-Sol low model | Serve only job-bound approved model requests. No GitHub or Engine authority. |
| Coding container | Job workspace and bounded job capability to gateway | Work only on approved source. No provider/GitHub credentials, push, PR, merge or service management. |
| Independent verifier | Frozen candidate and bounded output mount | Run the reviewed verification suite offline. No model, GitHub or Engine access. |

Keep the two GitHub roles separate and restricted to the chosen repository.
n8n stores neither GitHub credential. Only the gateway uses ChatGPT sign-in for provider requests; the trusted initializer
copies the owner input into its private role subvolume.
Task source and model interactions may be sent to that provider, but credentials
and runner control files must not be included. Gemini refinement uses its own n8n credential. Combined-runner product examples
include issues #36 and #38; issue #23 is historical retired-deployment evidence.

The owner grants initial approval, approves expanded scope and decides merges.
The runner retains current and completed history to prevent duplicate work. It
serves authenticated policy metadata and passes release receipts directly to its
local job module for retention. It owns the dedicated Engine socket and job storage.
The agent and verifier still receive neither authority.
Ordinary restart/reconciliation is supported; factory backup/restore is removed.
A lost or rewound history is not permission to rerun published work.

Paused task admission permits only independently verified merged Your QA → Done
tracking for a released verified result, with current package acceptance, valid
exclusive ownership, an empty unheld slot and reconciled effects. Other writes
remain blocked. This API permission does not keep Track scheduled during owner
maintenance: regular pause also unpublishes/drains the workflows. Guard recovery
still requires owner review; no automatic reset
or failed-write replay is permitted.

## Isolated testing and operational adoption

Use designated test n8n, separate storage and control tables, scoped test credentials, and
explicit test destinations. Verify these before executing native tests. The owner reviews the
versioned JSON, manually imports the matching workflow package into operational n8n, verifies
the mappings and published revision, and controls activation. See the [workflow mapping guide](workflow-mapping.md)
and [constitution](../.specify/memory/constitution.md).

The maintenance API key is created by the owner in n8n Settings → n8n API and saved
to ignored `factory/local/operational/n8n-api-key` with mode 0600. It needs workflow
read and publish/activate/unpublish/deactivate scopes. The CLI uses loopback only,
with no redirects or environment proxy. It journals publication intent and exact
readback in the existing settings volume. Initial adoption without a pause receipt
still leaves first publication manual; there is no automatic new-version approval.
