# Software Factory permissions

These are the volume-based Fedora Compose boundaries. GitHub credentials remain in runner; provider sign-in remains in gateway.

| Component | Private authority | Authorized behavior |
|---|---|---|
| n8n reserve/collect/track | Runner bearer only; isolated control table | Typed orchestration requests. No GitHub/provider token or Engine socket. |
| Trusted runner, orchestration role | Repository-scoped Issues read/write, Pull requests read/write, Contents read and Metadata read | Independently validate owner/source/effects and publish issue/PR outcomes. No merge or initial task approval. |
| Trusted runner, Git role | Separate repository-scoped Contents read/write and Issues read | Fetch and push the verified issue branch without force. No merge. |
| Owner initializer | Input token/auth files, settings volume, read-only host process evidence, dedicated Engine socket | One-time settings and build-image discovery using read-only Engine requests; preserve identity/history. No task launch, model/GitHub request or workflow publication. Runs only during owner startup/update. |
| Trusted executor | Dedicated rootless Engine socket, private registry/storage, read-only host process/cgroup evidence | Launch/stop only registered fixed profiles; enforce quotas/isolation; preserve immutable stopped output; return acknowledged quota slots; retire exact released stopped containers and expire acknowledged payloads after seven days. No GitHub or ChatGPT credential. |
| Trusted model gateway | Owner-provisioned ChatGPT sign-in; fixed GPT-6.1-Sol low model | Serve only job-bound approved model requests. No GitHub or Engine authority. |
| Coding container | Job workspace and bounded job capability to gateway | Work only on approved source. No provider/GitHub credentials, push, PR, merge or service management. |
| Independent verifier | Frozen candidate and bounded output mount | Run the reviewed verification suite offline. No model, GitHub or Engine access. |

Keep the two GitHub roles separate and restricted to the chosen repository.
n8n stores neither GitHub credential. Only the gateway uses ChatGPT sign-in for provider requests; the trusted initializer
copies the owner input into its private role subvolume.
task source and model interactions may be sent to that provider, but credentials
and runner/executor control files must not be included. Gemini refinement uses its own n8n credential and passed the real issue #23 cycle.

The owner grants initial approval, approves expanded scope and decides merges.
The runner retains current and completed history to prevent duplicate work. It
serves authenticated public policy metadata and sends exact release receipts to
the executor for retention; it receives no additional Engine/filesystem authority.
Ordinary restart/reconciliation is supported; factory backup/restore is removed.
A lost or rewound history is not permission to rerun published work.

Paused task admission permits only independently verified merged Your QA → Done
tracking for a released verified result, with current package acceptance, valid
exclusive ownership, an empty unheld slot and reconciled effects. Other writes
remain blocked. Guard recovery still requires owner review; no automatic reset
or failed-write replay is permitted.

## Isolated testing and operational adoption

Use designated test n8n, separate storage and control tables, scoped test credentials, and
explicit test destinations. Verify these before executing native tests. The owner reviews the
versioned JSON, manually imports the matching workflow package into operational n8n, verifies
the mappings and published revision, and controls activation. See the [workflow mapping guide](workflow-mapping.md)
and [constitution](../.specify/memory/constitution.md).
