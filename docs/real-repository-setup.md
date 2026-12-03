# Configure a real repository

The Fedora operational deployment targets `MBroholm/software-factory` at
<http://localhost:5678>. Issue #23 / PR #24 completed the four-workflow cycle
through owner merge and Done. Keep the separate isolated deployment and all
history intact. Initial task approval, merge and operational adoption remain
owner actions. The steps below describe reproducible setup and maintenance.

## 1. Select and inspect

Record the GitHub repository URL, local checkout, owner numeric identity, default
branch and reviewed base revision. Inspect its actual language, tests, dependencies
and build commands before choosing verification rules. Start with one small task
whose outcome is independently testable. Do not reuse the demo `bounds.py` policy.

Refine uses the existing Gemini credential and trusted renderer/source protocol.
The owner reviews the resulting specification before changing Ready for approval
to Approved. An arbitrary Approved label without that complete source handoff is
refused. Manual specification capture remains available in the isolated MVP.

## 2. Prepare scoped access privately

Prepare two distinct repository-scoped GitHub roles in the trusted runner:

- Orchestration: Issues read/write, Pull requests read/write, Contents read and
  required Metadata read.
- Git transport: Contents read/write and Issues read, with required Metadata read.

Keep token values out of chat, Git, environment examples and n8n. n8n receives
only a runner bearer for reserve/collect/track. Existing ChatGPT sign-in belongs
only to the model gateway. See [permissions](permissions.md) for all components.
The owner creates or approves scoped access after the repository is selected;
inspect available access before asking for new credentials.

## 3. Review the verification policy

Choose qualifying source paths, existing-test/automation paths, exact immutable
agent/verifier images and offline prerequisites. Define independent test argv,
working directory, output adapter, minimum test count, allowed skips, deadlines
and resource/output limits. The verifier runs offline; required dependencies must
be in its reviewed image. Record the reviewed base revision and resulting policy
hash. Source/test changes that invalidate that policy require renewed review.

## 4. Prepare matching deployment and workflow identities

Create a separate deployment identity and private state/control-table/credential
mappings for the real destination; do not retarget the old test ledger. Match
repository, owner, policy, image/workflow hashes, fixed executor launch profiles
and ownership records. Preserve the dedicated rootless Engine boundary.

Review managed labels: Ideas, Refining, Ready for approval, Approved, Building,
Waiting for you, Stuck, Your QA and Done. Preserve unrelated labels.
The workflow operational source currently defaults to MBroholm/software-factory;
a different repository/owner needs reviewed changes and regeneration, not merely
a token or dotenv edit. See [mapping](workflow-mapping.md).

Prepare matching inactive workflow artifacts and a source/mapped manifest. The
owner reviews and manually imports the matching operational revision, verifies
saved/published identity and mappings, then controls activation. Automated test
imports do not waive this owner step. Keep automation paused during preparation.

## 5. Qualify, approve and observe one task

Run fresh native qualification for the exact prepared executor package/boot,
verify an empty unheld slot and no uncertain effects, and record deliberate
owner resume. Do not copy test qualification to a new deployment.
The convenience `compose-test.py`, `qualify-test.py` and `recycle-test.py` commands
are intentionally restricted to the prepared isolated test deployment; they are
not operational adoption commands for the real repository.

The owner explicitly approves the first task's recorded exact specification.
Observe reservation, coding, independent verification, exact-SHA PR and review.
The owner decides whether to merge; tracking verifies merge before Done. Record
actual outcomes and interventions. Keep broader untested acceptance cases explicit.

Factory backup/restore and retired-server migration are out of scope. Current and
completed task history, immutable outputs, ownership and restart safety remain.

## Prepared laptop deployment — text-statistics task

The real-repository stack is prepared separately from the isolated MVP:
`software-factory-operational`, editor <http://localhost:5678>. Its private pointer
is `factory/local/operational/current.json`; its Compose environment is
`factory/local/operational/deployment/compose.env`. For routine paused startup,
use `python3 factory/scripts/compose-operational.py up`; use `status`, `inspect`,
`pause` or `stop` for the corresponding owner action. This wrapper fixes the
rootless context and operational identity. Plain base-file Compose startup does
not include the full factory.

The first policy is versioned in `factory/config/product-text-stats-policy.json`.
It is specific to the proposed UTF-8 CLI at `product/text_stats.py`, invoked as
`python -m product.text_stats FILE`, emitting JSON counts for lines, words and
characters. It requires twelve image-owned contract tests plus at least six
product unit tests, with no skipped tests. The immutable verifier compares all
files outside `product/` against the reviewed base, so this task cannot publish
factory changes. This is a task-specific restriction, not a permanent ban on
factory self-improvement; a factory task needs its own reviewed policy/image.

Owner setup in this fresh n8n instance:

1. Create the local owner account at <http://localhost:5678>.
2. Create Header Auth `Factory Runner Bearer`: header `Authorization`, value
   `Bearer ` followed by the private contents of
   `factory/local/operational/deployment/runner-private/orchestrator_bearer`.
3. Create Header Auth `Factory Gemini x-goog-api-key`: header `x-goog-api-key`,
   value the owner's refinement API key. Keep it private in n8n.
4. Store the saved credential IDs, not their secret values, in
   `factory/local/operational.env`. Its runner URL and task policy hash are already
   prepared; its new control-table ID and credential IDs remain to be filled.

No workflows have been imported or activated. Task admission is disabled and the
runner slot is empty. The private task root is only a paused staging directory;
owner quota provisioning and native qualification remain required before coding.
Owner review/manual matching workflow import and explicit task approval remain
required. Do not copy isolated-test receipts, history or control tables into this
operational deployment.

### Preserve the reviewed settings during manual import

The installed n8n editor may paste nodes/connections while generating new node
IDs, moving their layout, omitting default parameters and leaving workflow-level
timezone/execution-saving settings at the new-workflow defaults. That canvas
import is not an exact readback of the mapped package. Keep it inactive.

For the four existing inactive owner imports, use the owner-run CLI wrapper after
reviewing the matching workflow revision in its PR:

```sh
python3 factory/scripts/import-operational.py --reviewed-commit 73059ec
python3 factory/scripts/import-operational.py --apply --reviewed-commit 73059ec
```

The first command prepares/checks the local package without changing n8n. The
second is the owner's manual import action: it verifies the reviewed source and
mapped hashes, preserves existing workflow IDs, invokes n8n's own import CLI in
the correct project with activation disabled, and restarts only n8n to refresh
its saved metadata. It requires a paused empty unheld runner, a free singleton
guard, no active executions and exactly four inactive unpublished workflows.
It does not reset a guard, replace credentials, publish workflows or approve work.
Verify saved nodes/connections/settings again after this command before proceeding.

### Connect owner-provisioned storage and qualify the real deployment

After the owner provisions the separate bounded quota filesystem, inspect its
binding plan with `python3 factory/scripts/connect-operational-quota.py`. Apply
only the reviewed operational executor image with `--apply --executor-image
factory-executor@sha256:...`. This verifies the fresh pool's owner/deployment and
original empty kernel slot identities, checks inactive workflows/free guard and a
fresh empty executor, then connects the pool while task admission stays disabled.
It does not create host filesystems or alter the old isolated deployment.

Use `python3 factory/scripts/qualify-operational.py` to validate this operational
package. The shared fixed native controller now tests every configured verifier
profile, followed by model and network-boundary probes; it seals all nine facts
and owner-qualifies them only while fresh. It uses only the configured gateway's
existing model-egress network. The operational path additionally requires the
exact operational project/repository/deployment gateway labels. No new gateway
network attachment is allowed. Protected receipts and immutable outputs are
retained before probe slots return through `recycle-operational.py`.

Once exact owner import and native qualification are verified, inspect the
read-only resume plan with `python3 factory/scripts/resume-operational.py`.
The owner explicitly records review and resumes with:

```sh
python3 factory/scripts/resume-operational.py --apply \
  --owner-record 'Reviewed PR #22 and the prepared product-task deployment'
```

This records current deployment/package acceptance and uses the existing checked
resume gate. It leaves all workflows inactive and grants no task approval.
A changed repository main requires regenerating/reviewing the product verifier
baseline/policy before resume. After successful owner resume, activate only Refine
for the first Ideas-stage specification test. Owner review/initial approval must
still happen before Reserve may start coding.

For the initial `factory_control` UI row, set `execution_id` and `started_at`
to the literal string `setup`, with busy=false and issue_number empty. Blank UI
cells become null and fail the strict guard. Acquisition replaces both setup
strings before remote work. Never use this initialization to erase used/held
execution context. See [the table schema](../factory/setup/README.md).

### Recover a failed first refinement before publication

A failed generation may retain both the n8n control guard and a runner broker
lease. Clearing only `busy` does not retire that lease. Inspect the failed
execution and GitHub state first; never replay a failed execution.

For an unpublished first refinement whose only confirmed writes were its entry
label pair, return the issue to **Ideas** and deactivate/unpublish all workflows.
Keep the current failed execution's control row held. Run the owner recovery
helper with the original lease-owning execution and the subsequent failed
execution (replace the example IDs with inspected values):

```bash
python3 factory/scripts/recover-refinement.py \
  --issue 23 --previous-execution 21 --failed-execution 24 \
  --owner-record 'Reviewed failed refinement and confirmed entry label effects'
```

The default only checks. Add `--apply` after reviewing the plan to append an owner
recovery record, retire the old broker guard and abandon its lease. It uses the
runner's deployment history fence and preserves prior receipts. It refuses
active workflows/writers, changed source, published factory comments, an occupied
coding slot, and pending or unknown broker effects. It does not change GitHub,
reset n8n control, resume admission or approve tasks. Published/ambiguous cases
require separate reconciliation; this command deliberately refuses them.

After `lease_retired=true`, set only `busy=false` on the held global control row,
preserving its execution/issue/start context. Reactivate only Refine for a fresh
scheduled poll. No runner image replacement or resume is needed for this recovery.

### Update reviewed workflows after a read-only Reserve failure

If inspection proves Reserve failed before reservation, issue context or GitHub
writes, pause admission and deactivate/unpublish all four workflows. Preserve
execution history. The owner may clear only `busy` on the held control row after
confirming no active writer or unknown effect. Keep its execution/start/issue
context. Review the corrected JSON in the implementation PR and run
`factory/scripts/import-operational.py --apply --reviewed-commit COMMIT` with the
reviewed source commit; the helper verifies all mapped source hashes and imports
the four inactive workflows into their existing IDs. Then run the explicit owner
resume helper and deliberately activate the four workflows. Keep existing task
approval unchanged and allow a fresh scheduled poll; never replay the failure.

### Recover a registered agent job whose container creation was never issued

Use `factory/scripts/recover-not-started.py` only after inspecting a held first
agent launch with an executor `container-create-not-issued` proof. Pause the
runner, deactivate/unpublish all workflows, and keep the issue unchanged. The
n8n control row must already be free; this command never resets it.

The default is a verified plan. The owner supplies the exact attempt and a review
record; `--apply` archives the unused registration, original result, fresh
inventory and immutable no-create proof in the fenced history. It then removes
that proven unused registration from the active execution projection. The
original registration/phase records remain intact. The failed result remains
Stuck and no stopped-container evidence or successful verification is invented.

Apply publishes the trusted failure comment, transitions Building to Stuck, and
releases the slot only after confirmed broker effects. Every external write is
independently checked by the existing source/effect policy. Pending/unknown
publication keeps the reservation and is never reposted by re-running this
command. Published failure reconciliation then requires the exact original
receipt. This recovery requires one unused first-agent registration, unchanged
source, no candidate/partial work/push, a current accepted deployment package,
no active writer and a fresh quiescent executor inventory. Other cases fail closed.

```bash
python3 factory/scripts/recover-not-started.py \
  --attempt EXACT_ATTEMPT_UUID \
  --owner-record 'Reviewed original attempt and exact no-create proof'
```

Review the plan and source, then add `--apply`. After `slot_released=true`, use
the normal owner resume command, activate the four workflows, and grant a fresh
retry by replacing Stuck with Approved on the same issue. Do not retry the old
execution or change the approved specification. There is no workflow JSON change,
image replacement, native requalification, automatic retry or automatic approval.

### Retain failed output when the source already exceeded the output limit

A complete output snapshot includes unchanged repository files. The reviewed
product policy now prepares 32 MiB output capacity; the runner refuses staging
when the original task bundle already exceeds the configured output limit.
Applying a changed policy requires reviewed configuration/mapping updates and
qualification of the new execution package before a fresh approval.

For an existing failed agent whose structured result is empty and whose complete
source exceeds its original cap, `factory/scripts/archive-failed-output.py`
provides a separate owner-only, 32 MiB retention exception. Default verifies only.
Apply requires all workflows inactive/unpublished and no writers. It verifies the
same stopped container/daemon, nonzero protected supervisor and payload exits,
unchanged context, exact payload-log digest and retired capability. It preserves
the original execution context/profile and stopped proof, records the archival
exception, and publishes only the inert failed snapshot. It never certifies work,
restarts coding or fabricates a report. Successful jobs and nonempty results are
refused. This exception is not available through a task API.

After owner review/apply, clear only the failed Collect execution's `busy` field,
retain its other control context, and activate only Collect. It should publish
the existing Stuck result and release the reservation. Deactivate Collect again
once the issue reaches Stuck. Keep it Stuck until the corrected output policy and
reviewed runtime package have been installed and qualified. Do not retry the old
execution, approve another attempt, or return a workspace before output retention.

Gateway coding streams now have a bounded 120-second request maximum, also capped
by the original wall/monotonic job deadline. An owner may retain a shorter limit.
This addresses slow individual coding responses; stream failure still fails closed
and never grants an automatic retry.

### Recover a failure comment journal rejected before broker dispatch

A workflow can journal a pending failure comment and then receive an API readiness
rejection before the broker records any write intent. A later Collect poll still
refuses automatic publication (`Unknown advanced failure write`): a pending
journal alone is deliberately insufficient proof for a repost.

Use `factory/scripts/recover-failure-publication.py` with the exact attempt and
failed guard execution. Default verifies only; apply is an owner action requiring
all four workflows inactive/unpublished and no writers. It requires the exact held
failed guard, one pending comment, an owned terminal Stuck result, complete current
stopped proofs and retained output, unchanged approved source and a body matching
the fixed trusted failure planner. It refuses **any** prior failure broker intent,
including one without a receipt; such cases need original-request reconciliation.

Owner apply records the recovery, sends only that exact failure body through the
existing independently authorizing broker, confirms the Stuck label pair and
releases the slot only after confirmed effects. It preserves the result, proof and
execution history. A lost response retains ownership and cannot be reposted by
rerunning the command. No workflow replay, coding launch, task approval or success
reconstruction occurs. After `slot_released=true`, the owner clears only `busy`,
retains diagnostic context, and leaves workflows inactive for the reviewed runtime
configuration update. The failed issue stays Stuck until that update is qualified.

The resume helper verifies installed immutable workflow files against the exact
commit recorded by the owner's successful import and the mapped-source manifest.
If those bytes match but the runner's review-hash table is stale after a runner
replacement, `--apply` aligns only that table and restarts the runner paused
before accepting the deployment proof. Other configuration is preserved. Default
planning reports the required alignment without changing it. An installed/source
mismatch is refused before task admission is enabled; it requires the reviewed
runner artifact rather than silently accepting local worktree files.


### Refresh the reviewed baseline after a merge

Prepare an exact committed revision without changing the live deployment:

```bash
python3 factory/scripts/prepare-product-baseline.py --revision EXACT_COMMIT --build
```

This produces a private review directory containing the protected blob/mode
manifest, immutable verifier reference, proposed policy and positive/negative
receipts. It checks full-source output headroom and uses offline disposable
containers. Only the product utility contract is supported; this is not a general
verification policy or a permanent ban on future factory tasks. No credentials,
operational configuration, workflow activation or task approval are changed.

Merge the implementation PR before preparing its final production baseline;
factory changes outside product invalidate earlier baseline manifests. Review
and adopt the resulting policy/image/mapping as one package, qualify changed
execution profiles, manually import the matching mapped workflows and resume.
Do not overwrite a held attempt's policy or recycle its source into a new baseline.

### Recovery by observed state

| Observed state | Maintained command or action |
|---|---|
| Pristine control row contains null context | Use literal setup strings only before its first acquisition |
| Failed Refine holds an unpublished entry lease | `recover-refinement.py` with exact inspected executions |
| Agent registration has immutable create-not-issued proof | `recover-not-started.py` |
| Nonzero agent exit, empty result and oversized stopped snapshot | `archive-failed-output.py` retention-only exception |
| Pending failure journal, no broker failure intent exists | `recover-failure-publication.py` |
| Broker write has an intent or uncertain acknowledgement | Reconcile the original receipt; do not use the unissued-publication recovery |
| Installed workflow bytes differ from reviewed import | Rebuild/review the runner; do not replace pins with arbitrary worktree hashes |

Every apply command retains its own exact-state/owner-record gates. The guard
stays held until inspection establishes no writers or unknown effects. Only the
owner changes busy; preserved execution/issue/start context remains diagnostic.

With network hardening installed, after output acknowledgement and quota return
the executor retires the
exact job bridge. Only a trusted gateway endpoint may be disconnected; foreign
or remaining job endpoints prevent deletion. Unknown disconnect/delete outcomes
are read back and never blindly repeated. Outputs, stopped proofs and histories
remain retained. This cleanup is separate from factory backup/restore, which
remains removed.
