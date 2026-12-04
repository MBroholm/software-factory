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

## Retained job storage

Completed and Stuck attempts normally return their quota workspace after output
acknowledgement. Input/output bundles, payload logs and stopped containers otherwise
remain until owner maintenance. Preview retention at any time:

```sh
python3 factory/scripts/manage.py cleanup
```

The default is seven days from the attempt's stop time. The preview lists exact
job/container IDs, payload paths and bytes; it changes nothing. Use
`--older-than-days N` on both preview and apply to choose another period. Zero
includes recent eligible attempts: inspect their reports before discarding them.

To apply, wait for the current task to finish, unpublish all four workflows, and
confirm no n8n executions are still running and the global guard is free. Then:

```sh
python3 factory/scripts/manage.py pause
python3 factory/scripts/manage.py stop
python3 factory/scripts/manage.py cleanup
python3 factory/scripts/manage.py cleanup --apply
```

Apply refuses a running Compose service, an active/held runner slot, unreleased
attempts or unresolved external writes. It rechecks each job's exact stopped
proof, returned workspace receipt, deployment, container labels and file identity.
It removes only eligible bundles, archived payload logs and stopped task
containers, without forcing removal or deleting volumes. Questions, unknown jobs,
unreturned workspaces and native qualification jobs are excluded. Partial cleanup
can be repeated; immutable expiry records precede payload deletion.

Afterwards, restart with `docker compose up -d`, run `manage.py resume` and
`manage.py resume --apply`, then manually publish workflows. If the restart also
adopts rebuilt images, follow the normal native qualification step before resume.
Do not reset an uncertain guard to make maintenance proceed.

Attempt histories, artifact hashes/manifests, verification summaries, stop proofs,
Git candidates, credentials, n8n data, images and quota storage remain. Retained
Git candidates allow retries to use their original baseline after payload expiry.
Expired raw bundles/logs cannot be downloaded again. This is manual bulk-storage
cleanup, not a total disk-usage cap; metadata/Git/n8n history can still grow. No
background deletion is enabled.
