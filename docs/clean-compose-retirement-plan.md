# Completed retirement record — pre-volume Fedora deployment

Historical scope approved and executed on 2026-12-04 before the named-volume
installation. These resources were retired; this is not an outstanding approval
or a removal plan for the current deployment. Private inventory files referenced
below were subsequently removed with owner approval. Do not rerun this plan.

## Exact boundary

Docker context `factory-isolated`; project `software-factory-operational`;
deployment `41c9532e-277d-4cdc-9da6-6191a870e8c7`. Exact resource inventory:
`factory/local/retirement-review/41c9532e-inventory.json`.
Reinspect IDs/labels and activity immediately before retirement. Stop on any new
active/unknown task or unexpected consumer; do not force removal or reset guards.

## Remove after approval

1. Pause the existing runner using its installed container CLI, confirm an empty
   unheld slot, no active n8n executions, then stop its n8n scheduling container.
2. Remove only the listed containers and empty listed networks by checked identity.
3. Delete the listed n8n volume. This erases its account, saved credentials,
   workflows, table and execution history; owner recreates these in the new setup.
4. Owner-run sudo cleanup of this exact old quota directory after mount/loop-device
   checks and all consumers are gone:
   `/var/lib/factory-isolated-quota-41c9532e-277d-4cdc-9da6-6191a870e8c7`.
5. Delete `factory/local/operational/` contents except `github-roles/`; delete old
   `factory/local/mapped/operational/`, `factory/local/operational.env` if present,
   and the old generated root `.env`. Recreate `.env` from the new example with the
   preserved token-file paths; no old encryption key or instance IDs are reused.

## Preserve

Source, `.git`, uncommitted changes, `/product`, GitHub issues/PRs/history, both
files under `factory/local/operational/github-roles/`, owner ChatGPT sign-in,
Docker/context and dependency images, unrelated test deployments and their volumes,
and this retirement inventory/evidence. No NAS or firewall/package changes.
The new static storage path `/var/lib/software-factory` is not part of this old
retirement scope. Do not remove any new `software-factory-settings` or
`software-factory-n8n` volumes under this plan.

## Next installation

Follow `docs/compose-setup.md`: provision the new bounded host storage once,
fill the six owner settings, run `docker compose up -d --build`, then manual n8n
setup/mapping/import and native qualification/resume. Do not run that startup on
port 5678 until the old editor is stopped. No ordinary task approval is granted.

## Observed containers

| Name | State | ID |
|---|---|---|
| `factory-job-56042835-5783-4997-bf7b-23682ff3819f` | exited | `5ab093fe748cb52553ad71b5af51b86c9cc09ceb51d638845b00fa281c41af44` |
| `factory-job-1baaf873-a7fd-4a48-80bd-ed824e67f4c1` | exited | `ecc67753e09c6abdadf73cd6bd525215ed856b730b1c2a5335e5a862dedf2909` |
| `factory-job-1d78e3ce-6de7-41b8-8f1f-961b992c894b` | exited | `3c7540bbac878cd6a5ccfe7d4a43c97944e8a080093dd8be80b7fbe56fbc7d2a` |
| `factory-job-626ca930-9837-4ae8-a377-165ab25a5501` | exited | `ad57202578eb98a179efc6c9f00a0007b4a29deab1a5edce7abea394de32040e` |
| `factory-job-083fecae-499e-4df3-bb15-724a61e51622` | exited | `746aeb8e321df4acdee3f5fac022186291e2e04effa66f701ba7a961485e2ebe` |
| `factory-job-f66b9a8f-fb37-4481-9328-5416ca1113c9` | exited | `5c17b94cccaa1091665dd220bde205dcdb88f5ad0dfaaf0b6ae9580215b9b608` |
| `factory-job-7ba9875d-d5aa-4bf0-9acd-8241509060c1` | exited | `8fbc1f2b933d2a9611360aba3b62f5858ad630bf0aeec488657018db96eb1e95` |
| `software-factory-operational-executor-1` | running | `116feda4f9d08b3bbf7fec53d81a2e8dbc6434d39e8124b9eec8be58e6acaa97` |
| `software-factory-operational-runner-1` | running | `eda2ee4069b6604f450077c49d80eec0074c9843e4c5048c3fc9fd8841e8ea7c` |
| `software-factory-operational-model-gateway-1` | running | `68d5c3f1f29935a1d39e9ac291aa20c8904dbe0ca13396d74aed6be125a48576` |
| `software-factory-operational-n8n-1` | running | `072d23c23d83fc1687f6ed6dc596284d6b2ba8bd2ea58c881a3d5af476373653` |

## Exact networks

- `software-factory-operational_control` — `9fb996809b7ede91cabfa058e1656a35a45ff5782946291567550aa03b2040eb`
- `software-factory-operational_executor-control` — `5a586f9591c69a3145817fc7c63ccd2411f8306dc0462d35810381e59bfb597a`
- `software-factory-operational_factory` — `c972f7c81cba1d2482ea2fb999a16b5df4e231d5bc80706368a53a6570932c0a`
- `software-factory-operational_model-egress` — `327fed574516dfb2895cac782222ba9973b18936229f50b6bc3432bfebfb258d`
- `software-factory-operational_runner-egress` — `eebc5bb650a82bf2d9b419f593c4a2cfba9f4e43e676917bfd75e4db5c644d6d`

## Exact volumes

- `software-factory-operational-41c9532e-n8n`
