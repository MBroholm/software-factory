# Software Factory

Root `compose.yml` builds the factory images and runs n8n, runner, executor and
model gateway. Agent/verifier image jobs prepare task images; initialization
creates missing settings once in persistent volumes. There is one factory codebase.

Start with [the setup walkthrough](../docs/compose-setup.md). After the one-time
rootless Docker/dependency/storage prerequisites and owner `.env` inputs:

```sh
docker compose up -d --build
```

n8n keeps its own settings/credentials/history volume; factory keys, configuration,
ledgers and output history use another named volume. Quota-backed task workspaces
remain on the host. An update preserves stores and never migrates retired state.

Owner commands:

```sh
python3 factory/scripts/manage.py status
python3 factory/scripts/manage.py inspect
python3 factory/scripts/manage.py pause
python3 factory/scripts/manage.py stop
```

Mapping/import/publishing, native qualification/resume, task approval and merge
remain explicit owner actions. Startup alone does not grant ordinary task admission.
Do not use `down -v` to update or troubleshoot the factory.

## Development checks

```sh
python3 factory/tests/run.py
```

See [the test guide](tests/README.md) for dependencies, included offline checks and
separate native probes. The same full regression suite runs in the isolated task
verifier for every task. Missing product tests are reported explicitly; existing
test or `.github/` changes are flagged. The previous task-specific verifier and
host-generated runtime/image setup scripts are removed.

Maintain workflow JSON through the four `factory/scripts/build-*.cjs` generators,
including node notes following [authoring guidance](AGENTS.md). Generator `--check`
commands are included in the unified test suite. Private inputs, mapped outputs and
local probe receipts stay under ignored `factory/local/`; they are not Docker build
inputs. Runtime identity/settings now live in volumes, not a local pointer file.

A previous deployment completed issue #23 / PR #24 through owner merge and Done.
That remains evidence of one accepted task, not new-package native qualification
or unsupervised reliability. The clean-install volume design is validated separately
in [cleanup evidence](../evidence/factory-cleanup.md).

Released jobs clean up automatically: stopped containers promptly, bundles/logs
after seven days. Active/unresolved work, questions, compact history and Git
candidates stay protected. `python3 factory/scripts/manage.py cleanup` shows a
short read-only storage preview; add `--verbose` for details. See
[retention instructions](../docs/operations.md#automatic-job-cleanup) for adoption
and optional early manual expiry.
