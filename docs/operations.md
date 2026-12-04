# Software Factory operations

Use the dedicated rootless `factory-isolated` Docker context. See [Compose setup](compose-setup.md)
for the clean installation. The retired server and earlier host-configured laptop
deployments are not initialization inputs; there is no state-migration procedure.

## Routine controls

```sh
python3 factory/scripts/manage.py status
python3 factory/scripts/manage.py inspect
python3 factory/scripts/manage.py pause
python3 factory/scripts/manage.py stop
```

Metadata is discovered from the named settings volume, not a local pointer file.
Pause stops new admission; it does not discard an owned task. Stop retains volumes,
history and host quota storage. Startup alone never imports/publishes workflows,
approves tasks, clears a guard or merges a PR.

## Rebuild or update

Pause, confirm no attempt/hold is owned, and unpublish workflows for maintenance.
Then run from the checkout:

```sh
docker compose up -d --build
```

Runtime settings are regenerated for the built images while stable identity,
service keys and histories are retained. The initializer refuses package changes
while a task is owned. n8n stores its own configuration/credentials/workflows in
its volume. Never use `down -v` as an upgrade command.

Changed packages/gateway identities need native qualification and owner resume.
Workflow changes still require mapping and owner manual import/publishing; setup
does not enforce commit/hash/graph comparisons of imported workflows. Follow the
ordered mapping, binding and qualification steps in [setup](compose-setup.md).
The generic regression policy needs no per-task acceptance baseline regeneration.

## Held workflows or uncertain submissions

Inspect the failed execution, runner slot and durable broker receipts before
changing anything. Preserve execution/issue/time context. Unknown writes are not
retried blindly. Owner recovery is specific to the observed state; it is not
part of initialization. Clear `busy` only after the original execution/effect
is proven stopped and reconciled; there is no automatic guard reset.

Inspect an interrupted submission's same attempt and every registered execution;
keep the slot owned until exact stopped evidence is established. Source rebuilds
and service health are not proof that an external write or task completed.

Owner task approval, scope changes, PR review and merge remain manual decisions.
