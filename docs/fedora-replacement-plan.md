# Completed retirement record — earlier Fedora deployment

Historical plan prepared 2026-12-03 and executed with owner approval. Do not reuse
this resource list for the current deployment; see `clean-compose-retirement-plan.md`.
Approval of this plan authorizes permanent deletion of the resources below,
including local n8n credentials and factory history. No backup will be made.

## Exact boundary

- Docker context: `factory-isolated`.
- Socket: `/run/user/1000/docker.sock` (owner `broholm`).
- Engine ID: `8441f4ef-2fe9-4e76-a73d-91ed746fecf6`.
- Compose project: `software-factory-operational`.
- Deployment: `62c70a85-4f22-40ad-970c-360402c01d22`.
- Private inventory with exact container IDs, labels and mounts:
  `factory/local/retirement-review/62c70a85-inventory.json`.

Reinspect exact IDs and labels immediately before removal. A changed identity,
new deployment resource or unexpected mount/consumer stops execution for review.
Do not use name wildcards, Docker prune, `down --volumes`, forced removal, or
commands against the default/rootful Engine. The checked-out Compose definition
has changed since these containers were created; removal uses inspected IDs.

## Observed state and shutdown gates

Only n8n is running; the other three services and all twenty job containers are
exited. Four workflows are published/active, but no n8n execution is new, running
or waiting. Its global guard is **busy**. The runner database says unpaused, but
its reservation has no attempt/hold and all three recorded attempts are released.
Do not reset the guard or restart the runner to retire this deployment.

After approval, recheck activity and stop only the exact n8n container first to
prevent further scheduled work. If an execution is active, stop and inspect before
proceeding rather than discard an in-flight task. Confirm all twenty-four scoped
containers are stopped, and no other containers mount the scoped bind directories
or n8n volume. There is no need to change/publish workflow definitions before
removing the retired instance.

## Permanent removal, in order

1. Remove the twenty-four stopped containers listed below by exact inspected ID.
2. Remove the five listed networks after confirming they have no endpoints.
3. Remove the single n8n volume after confirming no container consumes it:
   `software-factory-operational-62c70a85-n8n`.
   This deletes n8n user accounts, saved credentials (including Gemini), workflows,
   control tables and execution history. They will be created anew.
4. Remove the retired quota filesystem, using an owner-run sudo step:
   `/var/lib/factory-isolated-quota-62c70a85-4f22-40ad-970c-360402c01d22`.
   It contains `filesystem.img` (2 GiB) and `workspaces`.
   Current `findmnt` shows no matching mount. Before deletion, use privileged
   `findmnt`/`losetup` to verify its actual mount and loop-device state. If mounted,
   unmount only its exact workspace mount after all consumers are gone; never use
   lazy/forced unmount. Detach only a loop device proven to reference this exact
   image. Refuse deletion while any nested mount or loop association remains.
   Then remove this exact directory. No shared `/home` quota settings change.
5. Delete all contents of `factory/local/operational/` **except `github-roles/`**.
   This includes `deployment/` (runner ledger, executor registry, output bundles,
   capabilities, ownership files, role-private credentials/configuration),
   `current.json`, old import/resume/readiness receipts, verifier images' build
   directories, baseline-review files, logs and other setup metadata.
   Existing identity/encryption/service keys will not be reused. This is deletion,
   not relocation or archiving. The exact top-level entries are listed below.
6. Delete `factory/local/mapped/operational/` and the obsolete
   `factory/local/operational.env`. These contain old mappings/IDs and settings.
   Root `.env` is currently absent; create it from `.env.example` during setup.

## Preserved

- The source checkout, `.git`, uncommitted implementation, `/product`, tests/docs.
- All GitHub issues, pull requests, branches and repository history; no GitHub writes.
- `factory/local/operational/github-roles/`, including the two existing token files.
  They can be referenced by the fresh `.env`; their values will not be printed.
- Owner ChatGPT sign-in under `~/.codex/` (fresh gateway copies the chosen auth).
- Docker Engine/context, cached images and current source/image release receipts
  under `factory/local/package/`. No image removal is necessary for clean state.
- Other factory test deployments, volumes, networks, quota pools and their histories.
- Other applications, host packages, firewall rules and NAS resources.
- The inventory/this review plan; they contain resource identity, not state backups.

## Acceptance before fresh setup

Confirm the listed containers/networks/volume are absent, the old quota directory
is gone, and only `github-roles/` remains under the operational parent. Confirm
no old mapped operational output or obsolete environment remains. Verify preserved
token paths exist and have private permissions without displaying values.

Before running setup, use the reviewed implementation revision. The new setup
creates a new deployment UUID, encryption key, service bearers, empty n8n volume,
ledgers and quota filesystem. Run the new setup guide in `docs/compose-setup.md`;
the owner supplies sudo and creates/imports/publishes n8n resources manually.
This replacement does not claim the complete fresh-owner rehearsal has passed.

## Exact containers

| Container | Observed state | Exact ID |
|---|---|---|
| `factory-job-d7f899ea-9020-42f7-9cb0-e9ab282224e5` | exited | `ba4ea4c4b057daec3b5aefe4e3feb508bea6ced691ad0b517afd8b1b3e8e49eb` |
| `factory-job-bc3dc5a1-30d0-4861-9c6b-8e98db6e690a` | exited | `8c7cb35a44eaca502f7f6cb77e6bbea82217ab7562c87a5fcbb6f797e891d4c3` |
| `factory-job-078114ef-8ea0-4ec8-bc13-93821d8dcbc6` | exited | `f7956a24edb7cca4e7fc338b7b447ba57ded06b04f18a1e399197c0bf00cea81` |
| `factory-job-3f198691-c28c-415d-9ec3-4ee3bc5e44b3` | exited | `d539681727e7fd091b6846ad76b51785e84c1259d96cf83e247008f682c24b4e` |
| `software-factory-operational-executor-1` | exited | `b8d0982c745d9f15e1705241170c956f9485d0832dfe346403d37ff27085a893` |
| `factory-job-9acaf1cd-eef8-45f5-a108-3e6fa81edb4f` | exited | `84cd023dafe04a12f35596f02de380871acd3b738a6d87e332f66e0fc30d53d6` |
| `factory-job-cc49faab-1493-4e22-befc-783dc0b0c248` | exited | `80a22f8247d74959b3060fb7704e7a967d2898de7082eec3efd904e7e70f06a0` |
| `factory-job-1ae0f8e2-bdec-4b64-831e-adade947f244` | exited | `177b2291290f447352bb89817f3b99f66c6b457c717aaeb9f2f7766623f2714b` |
| `factory-job-43cc3c2d-00aa-4a80-94f0-97ecf27b4030` | exited | `af8f1097173b3cc48359bdb167b70bd6ba9b6038998c86c64fcaeb7e5e73eb50` |
| `factory-job-f4c0a022-ba15-4677-8bca-5c9c6b3d8ec1` | exited | `1029895e10ebeccc8bffebc548c4954d7c030f74b7f44cacdba811ef745de607` |
| `factory-job-10674687-acaf-4eb8-8932-45cd0b4e2c99` | exited | `5abdecc7725d92cd4b714d20b072e53a46bf18dfd556e044e2d8ad37fe686f39` |
| `factory-job-03037fd7-654a-4c79-88aa-648638479e61` | exited | `f746da1e852f487fd012b87c75f0e3c6dededcbe6d1e03f8a013400bb61b3a31` |
| `factory-job-a97304b5-1ab3-454b-8a8a-5f3506084950` | exited | `e20eafc039e7ce52ecd2d81a4b17c0f0d6c45f95c24aa5776215e43a7769c92d` |
| `factory-job-bc706120-4176-4686-8b3c-b0a36ecb8af5` | exited | `fcbc95cb2253f4ca254c4b33148d9abb58fae703c74f4c3e54da683120c5a655` |
| `factory-job-64695c1d-fcd1-4cb9-b088-b0e4de31dee0` | exited | `a1403b3d6c958f5cabc2562e122f91da69c95d1feff6c480ba13bcfba2aefb18` |
| `factory-job-9a166e24-1ebb-4431-9745-0da046474cdf` | exited | `9b5b97c2e55a1b613034ab9158f183c38d26e9f3e34216821280650a5bfdb1f8` |
| `software-factory-operational-runner-1` | exited | `e15fc1fa41adea39a630780661b95b7897a556afedb27c2e2fdd45cf54ecb512` |
| `software-factory-operational-model-gateway-1` | exited | `1578fdd80363d5bf890fd77743def67d768c27219313c8fa2f3b445886e8a72d` |
| `factory-job-4b4de285-da6d-48c6-9659-0c81161710d7` | exited | `6f352c9c63f711077ea1143971edf50cc14d232ee2a1e4333cb4cfe3582854f5` |
| `factory-job-bffda62e-0da1-4633-930e-ea748b19106f` | exited | `95835479c751d065a45287d9a931ec02ba76de6454387bad239969665de5ea9b` |
| `factory-job-96d17e81-a76a-4941-9542-edad33c2a818` | exited | `903f9225f858067b208eff51e53514cd83c3aad4097b234fb67305e3638a5b31` |
| `factory-job-7a3d63cd-de3f-4b2e-8330-c8d0dbad76c5` | exited | `bd94c7c4f84ed25b95fff581a46e1165054030c3a96afff2b4ce45112a024bf7` |
| `factory-job-bb77a997-09b0-4f76-8bba-98383391876c` | exited | `eda0d78d27a12e8a18c5b3ab8464567f1772454a18d861b5782265d832a416e2` |
| `software-factory-operational-n8n-1` | running | `2af06b1a03692f64017b019f5a2b918441cdcdb25e8b12dc48907125b748ea1b` |

## Exact networks

- `software-factory-operational_control` — `369514f558b269a7cfb2da37fa4f732fbbec9374efaccce7c974d45656a6bbac`
- `software-factory-operational_executor-control` — `ba425b3becc528ddb7f23e410b84de271b6c21b147ca74edf99a7333a70ee458`
- `software-factory-operational_factory` — `3868eee34a2a6bdb524cf3f3bf9797cecdca10046168f9714686d63e3fcf6a07`
- `software-factory-operational_model-egress` — `f78898896db2fb667471619abfcb081eb68e56f3616e9483d145bd2d01aff95a`
- `software-factory-operational_runner-egress` — `4a08e65905ee9bf4a675865d211f5b4ad2e95e1736dba9e0b34a9d89b954c0d6`

## Operational directory entries to delete

All names below are relative to `factory/local/operational/`:

- `access-readback.json`
- `baseline-review/`
- `control-table-metadata.json`
- `control-table-readback.json`
- `credential-metadata.json`
- `current.json`
- `deployment/`
- `exact-import-readback.json`
- `executor-build-29ca0726d63d4bfc9ccdfe4e1c4162eb/`
- `executor-build-989b4c541c444f44b47c387b95d9aac0/`
- `executor-build-e5772e4af88a443d8048331d49164fa5/`
- `executor-image.json`
- `first-product-task.md`
- `guard-recovery-review.json`
- `hardened-adoption-112452aa569e44059a139f2aa315abda/`
- `hardened-adoption-3111e45ee35e4894a318d66267d9a5fd/`
- `hardened-adoption-status.json`
- `imported-readback.json`
- `manual-import-verification.json`
- `network-retirement-transport-reconciliation.json`
- `owner-exact-import.json`
- `owner-import.log`
- `owner-resume-failure.log`
- `owner-resume.log`
- `pending-adoption.json`
- `product-protected-baseline.json`
- `product-verifier-build-0eca7b3e9cfb4564b463bcd65be2ebc9/`
- `product-verifier.json`
- `quota-plan.json`
- `readiness-pre-owner-resume.json`
- `retired-empty-networks.json`
- `review-base.git/`
- `reviewed-owner-import.json`
- `setup-status.json`
