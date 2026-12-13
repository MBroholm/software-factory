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
- [ ] Only after those changes, review whether a routine control-code update can
  reuse unchanged qualified isolation evidence. Preserve package/boot/session and
  unknown-work invalidation; no automatic reuse is implemented by this review.

Affected files for the first increment: Compose Dockerfile, image/configuration
checks, dependency packaging if required, and current operations/evidence docs.
No database migration, workflow import, credential change or history deletion is
proposed. The current deployment remains usable; no adoption action is required
for this documentation review.
