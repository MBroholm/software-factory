# Startup and qualification review — 2026-12-13

The original review describes the baseline at `42d196b`, with the owner's deployment
independently read back in [the adoption evidence](../evidence/packaged-refinement-recovery-adoption.json).
Its image-input proposal and explicit controller are adopted as recorded below. Qualification requirements remain. Longer post-fix stability observation remains open.

## Follow-up: independent image inputs — adopted

The first bounded source change now gives verifier and gateway explicit inputs
from a cleaned dependency base. The verifier retains Docker CLI/Compose because
the offline suite renders configuration; removing them caused the first review
run to fail and was corrected. Full trusted source remains in initializer/runner.
Default build attestations also changed image references despite identical
filesystem/configuration; Compose now disables those automatic attestations,
which were not consumed as admission proof. Artifact digest and native checks
remain. The [image validation](../evidence/independent-image-inputs.json) and
[adoption evidence](../evidence/independent-image-inputs-adoption.json) distinguish
isolated probes from owner-performed native qualification and installed readback.

## Follow-up: explicit installed controller — adopted

Qualification now invokes the installed `factory.executor.native_controller`
instead of rewriting fixture Python. Its qualification-only adapter acquires the
service lock, selects one exact protected policy/profile/context and supplies the
fixed verifier command after normal production context checks. The isolated
fixture is a thin alias to the same module without that adapter. Ordinary task
contexts and HTTP APIs cannot select it. Installed controller source is hashed
for evidence, not uploaded for execution.

[Controller validation](../evidence/explicit-native-controller.json) records eight
new refusal/lock/context tests, exact registration comparisons against the old
rewritten controller and 16 offline groups / 535 events. Actual native execution
of the new controller passed during owner adoption, with installed/native hash
readback in [adoption evidence](../evidence/explicit-native-controller-adoption.json).
No qualification stage, receipt, stopped-proof or workspace-return requirement
has been removed. The
original review below describes the pre-change baseline and its reasoning.

## Qualification reuse review — 2026-12-14

The current-saved maintenance deployment is verified in
[adoption evidence](../evidence/current-saved-maintenance-adoption.json). The
[reuse review](../evidence/qualification-reuse-review.json) found that reuse is
already part of the execution preflight. Existing owner-qualified evidence was
accepted about 1267 seconds after collection, beyond its original five-minute
window, with unchanged evidence/qualification timestamps. This is existing
behavior, not a new lifetime extension. Three recent collections have the same
execution-package hash and boot despite different collection IDs.

| Current path | What the source establishes | Implication |
| --- | --- | --- |
| `resume-operational.py` | Calls actual execution preflight and checks reconciled inventory, paused slot, inactive workflows and free guard; it does not rely on the host native_qualified flag. | An unchanged restart already has a validated reuse path through resume. |
| `preflight.check` / `qualification_matches` | After the initial five minutes, requires exact owner acceptance of the original evidence, package, boot and confirmed collection. Live daemon/gateway and proof checks remain. | Age alone does not require another model/probe run; edited or mismatched evidence does not qualify. |
| `readiness.qualify` | Requires fresh complete native observations before writing an owner qualification record. | Keep this acceptance rule; do not renew old observations or invent timestamps. |
| `bootstrap.package` | Includes broader control image/workflow and private input identities than the execution fingerprint. | A changed runner image is not sufficient reason to recollect, but an unchanged execution hash is not proof that every relevant private input stayed unchanged. |
| `qualify-test.py` | Always stops the paused runner and collects new fixed native stages. | This is the remaining procedural opportunity, rather than a need for a second readiness mechanism. |

The next bounded candidate is an early reuse decision in the existing qualify
command, with no new flag or service. It would keep all current paused/drained/
quiescent checks, verify an already owner-accepted exact collection and unchanged
relevant model/auth inputs, report its original identity/timestamps and avoid
launching new probes. If those facts cannot be established, the full existing
probe path remains. Legacy evidence must not be assumed to bind private inputs
that were not recorded. That input-binding review and source implementation are
still open; this review changes no qualification or admission rule.

Keep the current update procedure until that candidate is validated. Existing
unchanged-restart resume is already supported. Do not interpret a healthy HTTP
response, host flag or unchanged runner tag as permission to skip qualification.
Changed execution code, protected profiles/policies, boot/session, gateway or
execution authority still invalidates evidence. Unknown old work remains a hold.

## Follow one task through maintenance

Before a new approved issue can be reserved, regular `manage.py pause` saves and
unpublishes the four bound workflow versions, waits for executions to finish and
pauses an empty runner. A held or uncertain task blocks that operation. Compose
builds images; its initializer preserves deployment/history identity, resolves
current image references and prepares private configuration. A changed package
starts with admission disabled. The model gateway provides model-only access;
the runner owns GitHub custody and container job control.

`manage.py qualify` runs a trusted controller while the normal runner is stopped.
It checks verifier isolation, a real model edit and agent network denial using
fixed synthetic jobs. It seals their receipts, qualifies the current package and
boot, starts the paused runner and returns only verified stopped workspaces via
the ordinary output acknowledgement path. Those jobs are not genuine issue tasks.

`manage.py resume` checks the paused slot, unpublished workflows, free refinement
row, native evidence and reconciled inventory. Apply accepts the protected package,
resumes the runner and restores only workflow versions recorded by pause. Reserve
can then admit an owner-approved issue; agent and independent verifier jobs still
pass runtime checks before launch. Task approval and PR merge remain owner actions.

## Responsibilities and callers

| Current component | Caller and responsibility | Review conclusion |
| --- | --- | --- |
| `factory/scripts/manage.py` | Owner command dispatcher; regular pause/apply and resume/preview semantics | Keep the concise owner interface. |
| `compose.yml`, `factory/setup/bootstrap.py` | Compose starts initializer after agent/verifier image assets; bootstrap validates rootless storage/identity, prepares private inputs and preserves stores | No demonstrated basis for removing initialization or storage identity checks. |
| `factory/scripts/compose-operational.py` | Status/stop and other maintenance callers verify owner/rootless/Compose identity | Some repeated Compose validation exists, but deleting it alone does not remove a concept or owner step. Review shared implementation after the higher-value coupling below. |
| `qualify-operational.py` → `qualify-test.py` | Operational wrapper uses `runpy`; shared script selects deployment and runs native probes | Wrapper count is small. The larger issue is the shared script rewriting controller source. |
| `recycle-operational.py` → `recycle-test.py` | Qualification acknowledges immutable stopped outputs before workspace reuse | Keep stopped-proof and acknowledgement semantics. It is not generic history cleanup. |
| `factory/executor/preflight.py`, `readiness.py` | Runtime admission validates protected observations and owner qualification against current package/boot/session | Keep actual isolation checks and invalidation. Do not replace them with a host `native_qualified` flag. |
| `factory/scripts/resume-operational.py`, `factory/setup/maintenance.py` | Validate/accept runner package, then restore exact recorded publication versions | Their different admission/publication responsibilities remain necessary. |

## Demonstrated complexity

### Shared image source causes unrelated rebuilds

`factory/containers/compose.Dockerfile` makes initializer, runner, gateway and
verifier targets inherit the same `source` layer. That layer copies runner,
executor, gateway, setup, scripts and workflow code plus Docker tooling. A change
to the refinement recovery helper therefore changes the verifier and gateway
images as well as the trusted runner image, although verifier tests receive the
checkout as their workspace and its launcher uses the immutable supervisor,
harness and regression entry.

This also changes the verifier digest in `bootstrap.regression_policy`, its policy
hash and launch contexts. `preflight.package_identity` binds profiles, launch
policies, executor implementation and execution authority. The initializer's
package comparison also includes every image and private input identity. These
are distinct couplings: splitting the verifier image alone does not establish
that qualification can be skipped. Gateway recreation and initializer admission
reset must also be considered before changing the owner update sequence.

Recommended next increment: give verifier and gateway explicit source inputs
instead of inheriting all trusted control code. Retain the dependency layer,
fixed verifier entry and all current qualification gates. First prove an unrelated
runner-only edit leaves those image artifacts unchanged. This reduces accidental
coupling without introducing a cache, service or additional deployment mode.
Changing hash/readiness rules first would hide the coupling rather than remove it.

### Native qualification rewrites a test fixture

`qualify-test.py` reads
`factory/tests/integration/fixtures/isolation/executor_driver.py` and rewrites
strings to add the service lock, resolve production policies/profiles, adjust
context, use the protected verifier harness and select the current network. Some
replacements assert that their target exists; others can silently stop matching.
The same fixture also serves `probe-quota-job.py`, `probe-native-campaign.py` and
`factory/executor/tests/test_native_observation.py`.

Recommended following increment: replace that text editing with an explicit
reviewed controller adapter or shared functions. Keep the fixture's isolated
callers working and keep the normal task API unable to select probe commands.
Do not add an ordinary task context flag that bypasses production validation.
Retain exclusive service ownership, exact profile selection, original deadlines,
receipt collection, canary cleanup, stopped proofs and workspace acknowledgement.

## Concrete next change checklist

- [x] Give verifier and gateway only their required immutable source artifacts;
  trace launcher/import requirements before deleting inherited files.
- [x] Build isolated image targets; exercise installed verifier regression entry
  and gateway entry, and compare artifacts across a synthetic runner-only edit.
- [x] Run affected configuration/dependency/full regression checks. Before adopting
  altered isolation images, run the real native probes under the existing owner
  pause/build/qualify/resume sequence and record exact outcomes.
- [x] Replace native-controller text rewriting with explicit installed shared code
  and focused refusal/equivalence tests.
- [x] Complete owner native adoption of the explicit controller; record actual
  kernel/model/network stages and stopped-workspace returns.
- [x] Review reuse and implement a bounded qualify path after explicit-controller
  adoption. Preserve package/boot/session, private-input and unknown-work checks.
- [x] Verify the full-then-reuse owner-authorized deployment trial, with exact
  unchanged timestamps, acceptance count, proof files and service start times.

Affected files for the first increment: Compose Dockerfile, image/configuration
checks, dependency packaging if required, and current operations/evidence docs.
No database migration, workflow import, credential change or history deletion is
proposed. The current deployment remains usable; no adoption action is required
for this documentation review.

## Qualification reuse — adopted (2026-12-14)

`manage.py qualify` first checks that workflows are unpublished and drained, the
Refine guard is free, the runner is paused with an empty unheld slot, and managed
jobs are stopped. It can then reuse the exact existing owner-accepted native
collection when current preflight and recorded private inputs still match.
Reuse preserves the original observation/acceptance times; it performs no model
call, container launch or service restart. Resume preview/apply remains separate.

The first qualification after installing this change runs the full probes:
legacy evidence has no private-input binding. Successful full qualification adds
that binding to its existing private evidence file only after workspace return.
Changed sign-in/bootstrap inputs or invalid native identity require full probes;
uncertain work still blocks progress. Full probes reload the gateway credentials
before observing model access. No old evidence is retroactively bound or renewed.

Use the existing pause/build/qualify/resume sequence. For adoption, keep workflows
paused after the first successful full qualification and run `manage.py qualify`
again. Expect `native_evidence_reused: true`, `new_model_calls: 0` and unchanged
collection/timestamps, then run resume preview and explicit apply. No workflow
import is needed. The full-then-reuse deployment trial passed; see
[adoption evidence](../evidence/qualification-reuse-adoption.json).

The owner-authorized deployment passed full qualification and immediate reuse,
then resume restored all four reviewed versions. A gateway dependency-restart
conflict was corrected with `--no-deps`; no lock or guard was reset. See
[the adoption record](../evidence/qualification-reuse-adoption.json).
