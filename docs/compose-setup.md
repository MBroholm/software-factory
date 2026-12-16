# Compose setup

For the combined runner refactor, first read [adoption status](adopt-combined-runner.md).

The factory now builds and starts with:

```sh
docker --context factory-isolated compose up -d --build
```

Run commands from this checkout. This is the new **clean-install** design; do not
run it on the current deployment until that deployment has been retired. No state
migration is provided. Keep your GitHub token files and ChatGPT sign-in.

UI and workflow mapping can be tried from the local checkout. Before an ordinary
task trial, put this implementation on the target repository's default branch so
the agent's checkout contains the regression suite. Building local images does
not put source files into GitHub; no commit hash is required by workflow binding.

## 1. Prepare the host once

Use Fedora with Docker, Compose, rootless cgroup v2, and the dedicated context:

```sh
docker context use factory-isolated
```

The packaged runner/agent dependency layers must be available. On this laptop
they already exist. Register their verified build aliases once:

```sh
python3 factory/containers/package-dependencies.py ensure
```

For a different host, import the supplied image-only dependency release first;
see **Dependency distribution** below. This step does not build application code,
install Python packages on the host or update runtime services.

Provision the bounded host workspace filesystem once:

```sh
sudo python3 factory/scripts/provision-storage.py --owner broholm --apply
```

Wait for `"provisioned": true`. It creates `/var/lib/software-factory/workspaces`
with its own deployment identity and quota slots. It does not enable quotas on
`/home`. Do not repeat this command for restarts or updates.

## 2. Fill the owner environment

Create a new `.env` from the example once; do not overwrite it later:

```sh
cp .env.example .env
chmod 600 .env
```

Set the two private GitHub token-file paths. For your preserved laptop inputs:

```dotenv
FACTORY_GITHUB_ORCHESTRATOR_FILE=./factory/local/operational/github-roles/orchestrator.token
FACTORY_GITHUB_GIT_FILE=./factory/local/operational/github-roles/git.token
```

Leave `FACTORY_CHATGPT_AUTH_FILE` empty to use your existing `~/.codex/auth.json`,
or set its file path. Leave the other three IDs blank until step 4. Tokens remain
in private files; never put their values in `.env`, Git or chat.

There is no generated block to maintain in `.env`. Image references, private
configuration and service keys are managed inside the settings volume.

## 3. Build and start

```sh
docker --context factory-isolated compose up -d --build
docker --context factory-isolated compose ps -a
```

Expect `agent-image`, `verifier-image` and `initialize` to exit successfully.
They are image/preparation jobs, not failed runtime services. n8n, gateway,
combined runner should become healthy. Initialization is automatic and starts
ordinary task admission disabled; it does not import or publish workflows.

Open <http://localhost:5678>. n8n uses its named volume for its encryption settings,
users, credentials, workflows, control tables and execution history. Factory
identity, service bearers, configurations and ledgers use a separate named volume.
Rebuilds reuse those volumes; they do not generate replacement keys or erase history.

If startup fails, retain the volumes and inspect:

```sh
docker --context factory-isolated compose logs --tail 60 initialize runner model-gateway
```

Do not use `docker --context factory-isolated compose down -v`, delete storage or rerun provisioning as a fix.

## 4. Create n8n credentials and control table

Current source reserves this table for Refine alone. Its `global` key is a retained
storage name; Reserve, Collect and Track use runner coordination without table
nodes. Existing installations must adopt all four graphs together as described in
[operations](operations.md#runner-coordination-update--2026-12-09).

Create the new n8n owner account. Create two **Header Auth** credentials:

| Suggested name | Header | Value |
|---|---|---|
| `Factory Runner Bearer` | `Authorization` | `Bearer ` followed by the runner bearer below. |
| `Factory Gemini x-goog-api-key` | `x-goog-api-key` | Your refinement Gemini API key. |

Read the generated runner bearer locally with:

```sh
docker --context factory-isolated compose exec runner cat /run/factory/orchestrator_bearer
```

Copy it directly into n8n; do not send it in chat. Follow [the control-table
instructions](../factory/setup/README.md) to create the five typed columns and one
initial row. The initial String context cells must contain `setup`, not null.

Put the three saved **IDs**, not credentials, into the same `.env`:

```dotenv
FACTORY_CONTROL_TABLE_ID=your_saved_table_id
FACTORY_RUNNER_CREDENTIAL_ID=your_saved_runner_credential_id
FACTORY_GEMINI_CREDENTIAL_ID=your_saved_gemini_credential_id
```

## 5. Map and import

```sh
docker --context factory-isolated compose run --rm map-workflows
docker --context factory-isolated compose run --rm map-workflows --check
```

The mapper reads the saved IDs and runner origin. It has no network or Engine
socket. Reserve reads the current policy from the authenticated runner when
preparing an attempt; no policy hash is embedded in mapped workflows. Manually import these four files into n8n, leaving all
workflows inactive and unpublished:

- `factory/local/mapped/operational/refine.json`
- `factory/local/mapped/operational/reserve.json`
- `factory/local/mapped/operational/collect.json`
- `factory/local/mapped/operational/track.json`

Record the resulting workflow/table IDs after runtime checks:

```sh
python3 factory/scripts/manage.py bind
python3 factory/scripts/manage.py bind --apply
```

Run the second command only after the first succeeds. No commit hash or workflow
content comparison is required; uncommitted workflow trials remain supported.
The checks require an empty paused runner, no active n8n executions, one free
typed guard and four inactive unpublished workflows with the expected names.

## 6. Qualify, resume and publish

```sh
python3 factory/scripts/manage.py qualify
```

This checks native quota/isolation and provider compatibility, including a model
request using your ChatGPT sign-in. It preserves output/history and leaves the
runner paused. There is no separate quota-connection command.

After qualification succeeds:

```sh
python3 factory/scripts/manage.py resume
python3 factory/scripts/manage.py resume --apply
```

Run apply only after the plan succeeds. Then manually publish the four workflows
in n8n. Initial task approval and PR merge remain your actions.

Verification runs all repeatable factory checks and supported Python/Node
product tests for every task. An absence of both product test types is explicit;
modified/deleted existing tests
or `.github/` files are flagged for your review. No hardcoded text-statistics
acceptance suite remains. See [the test guide](../factory/tests/README.md).

## Scheduling maintenance helper

For a runtime-only update, regular `manage.py pause` and `manage.py resume`
replace manual unpublishing/republishing. They preserve the original
published versions and require an idle task slot, drained executions and free
refinement guard. See [the complete maintenance procedure](operations.md#owner-invoked-scheduling-maintenance)
for API-key setup, `pause --plan`, `resume --apply` and failure handling. The old
`maintenance` prefix remains a compatibility alias. Graph imports remain manual.

## Image build inputs

The source now builds verifier and gateway from a cleaned, dependency-checked
base rather than the full runner source layer. Verifier adds its immutable
supervisor, harness and regression entry, plus Docker CLI/Compose for offline
configuration rendering. Test source comes from the mounted checkout. Gateway
adds only its own Python modules. Initializer and runner retain the full trusted
source and Docker tooling; agent inputs are unchanged.

A runner-only source edit therefore leaves verifier/gateway image artifacts
unchanged. Compose disables automatic build attestations: their timestamps changed
otherwise identical image references, and the factory never used them as admission
proof. Immutable artifact digests and native evidence checks remain required.
That image-input increment did not shorten qualification. The later reuse path
below avoids recollection only when protected evidence and private inputs match;
gateway identity, executor code and execution policy retain their admission checks. The owner adopted these image inputs on
2026-12-13; installed artifacts, native evidence, exact publication restoration
and fresh polls were read back. See [validation evidence](../evidence/independent-image-inputs.json)
and [adoption evidence](../evidence/independent-image-inputs-adoption.json).

The adopted 2026-12-15 prompt extraction adds `factory/prompts/` to the trusted
runner/initializer image inputs, including the packaged runner build context.
Coding instructions are read from that image, not from the task checkout. This
change passed the Compose rebuild, installed-source readback and full native
qualification. See `docs/adoption-2026-12-15.md`.

## Updating code later

Let any owned task finish normally; do not rebuild during an active task.
Regular pause unpublishes the bound workflows, drains executions and checks the
free guard and empty unheld runner slot before reporting success. Stop if it
fails; never rebuild while a task or uncertain guard is held.

```sh
python3 factory/scripts/manage.py inspect
python3 factory/scripts/manage.py pause
docker --context factory-isolated compose up -d --build
```

The initializer preserves identity, credentials and history. Changed image/policy
configuration is regenerated, task admission is closed and existing histories
remain. If a task is still reserved/held, initialization refuses the update rather
than discard it. An unchanged repeat startup preserves existing configuration.

After a package or gateway replacement, run `manage.py qualify`,
`manage.py resume` and then `manage.py resume --apply`. Runtime-only updates
need no remapping/reimport: Reserve discovers the current policy automatically.
If workflow behavior or saved-reference mappings changed, remap and manually
replace the existing workflows, keeping them unpublished until resume succeeds.
For workflow edits, map/import the reviewed changed graphs under their existing
IDs while paused, then review `resume` and apply. The new current-saved maintenance
contract restores the previous active subset using saved versions; no receipt
retirement or manual republishing is needed. See [workflow updates](operations.md#intentional-workflow-changes)
for source/adoption status and uncertainty handling.
`--force-recreate` is not normally needed.

The target repository must contain the test suite/source changes before an
ordinary task can run them. A local image rebuild does not merge code into GitHub.

## Stopping and restarting

```sh
python3 factory/scripts/manage.py pause
python3 factory/scripts/manage.py stop
docker --context factory-isolated compose up -d
python3 factory/scripts/manage.py resume
python3 factory/scripts/manage.py resume --apply
```

A restarted runner starts paused. Resume validates and publishes current saved
versions for the workflow subset that was active before pause. Requalify before resume if package, gateway identity or host
boot changed; the resume checks refuse stale qualification.

Stopping retains both named volumes and host workspaces. Do not repeat host setup
or provisioning. Never remove volumes as part of an ordinary update.

## Dependency distribution

Only when preparing another host: export the pinned dependency layers from a
host that has them, to a fresh directory of your choice:

```sh
python3 factory/containers/package-dependencies.py export --directory /path/to/factory-images
```

Transfer `images.tar` and `manifest.json` together from the trusted source, then:

```sh
python3 factory/containers/package-dependencies.py import --directory /path/to/factory-images
```

Import verifies the versioned references and archive size/checksum and registers
the fixed runner/agent dependency aliases. No application services, credentials,
volumes or task history are exported. Source application images are built by
Compose. Changed locked dependencies require a refreshed dependency release; the
build checks installed package versions and refuses a stale layer. Public registry
distribution/source-only dependency bootstrap is not
provided by this project.

## Validation evidence and limits

The clean Compose path was first checked with isolated synthetic inputs, disabled
task admission and no provider/GitHub calls. Cold start and rebuild preserved
service keys, n8n settings/data and runner history. The owner then completed the
volume-based clean-install trial on 2026-12-04: host quota setup, n8n credentials
and manual import, native qualification/resume and issue #29/PR #30 through merge
and Done. See [the dated handoff](../evidence/session-handoff.md) and
[the recorded T084 completion](../specs/004-advanced-agent-foundations/tasks.md).
That is evidence of this installation, not portability to an arbitrary host.

The runner/executor consolidation and later Node verifier were adopted on that
installation with separate regression and native checks. Issues #36/PR #37 and
#38/PR #39 predate independent Node game-test discovery; historical results stay
unchanged. Issue #40/PR #41 later reached owner merge and Done with eight Node
product checks in its independent verifier; see [the task evidence](../evidence/issue-40-turn-score.json).
The 2026-12-13 regular pause/resume cycle restored all four versions and passed
healthy readback; see [controls evidence](../evidence/regular-pause-resume.json).
Other historical lifecycle/isolation acceptance items are not closed
by the clean trial. Current source updates preserve existing named volumes; they
do not migrate or replace a retired deployment. Follow
[the working plan](simplification-plan.md) for further simplification.

## Qualification reuse — adopted (2026-12-14)

After installing this change, the first `manage.py qualify` runs full native probes
because older evidence does not bind private inputs. While still paused, repeat
qualify: unchanged accepted evidence should report `native_evidence_reused: true`
and `new_model_calls: 0`, retaining collection/timestamps. Then preview/apply resume.
No workflow import is needed. See [operations](operations.md#qualification-reuse--adopted-2026-12-14)
for invalidation and checks; the full-then-reuse deployment trial passed.
