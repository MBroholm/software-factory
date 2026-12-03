# Advanced isolated GitHub credential preparation

The existing designated repository is `MBroholm/software-factory-test` (owner ID
202449424). Keep the operational `MBroholm/software-factory` repository excluded.
The advanced runner uses two separate fine-grained tokens, each restricted to
**Only select repositories → software-factory-test** and a bounded expiration.
The current GitHub CLI login is available for read-only discovery but its broad
OAuth token is not substituted for these two scoped runner roles.

Create two tokens at https://github.com/settings/personal-access-tokens/new:

| Role | Repository permissions | Private file |
| --- | --- | --- |
| `factory-test-orchestrator` | Contents: read; Issues: read/write; Pull requests: read/write; Metadata: read | `factory/local/advanced-test/github-roles/orchestrator.token` |
| `factory-test-git` | Contents: read/write; Metadata: read | `factory/local/advanced-test/github-roles/git.token` |

Leave other permissions unset. These test journeys do not require editing Actions
workflow files. Tokens must have different values. GitHub's token permission model
is documented at https://docs.github.com/en/rest/authentication/permissions-required-for-fine-grained-personal-access-tokens
and token creation at https://docs.github.com/en/authentication/keeping-your-account-and-data-secure/managing-your-personal-access-tokens.

From the project directory, enter each token at the hidden terminal prompt. The
value is not a shell command or chat message:

```bash
umask 077
mkdir -p factory/local/advanced-test/github-roles
chmod 700 factory/local/advanced-test/github-roles
read -rsp 'Orchestrator token: ' factory_orchestrator_token
printf '%s\n' "$factory_orchestrator_token" > factory/local/advanced-test/github-roles/orchestrator.token
unset factory_orchestrator_token
read -rsp 'Git transport token: ' factory_git_token
printf '%s\n' "$factory_git_token" > factory/local/advanced-test/github-roles/git.token
unset factory_git_token
chmod 600 factory/local/advanced-test/github-roles/*.token
```

Tell the implementation agent the files are ready, or provide existing private
file paths containing equivalent distinct scoped credentials. Never paste token
values into chat. Only the trusted runner receives these files; n8n receives its
runner bearer, and gateway alone receives ChatGPT authentication. Preparing the
test role files does not authorize operational import, approval or merge.
