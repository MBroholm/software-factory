# Configure a real repository

For fresh installation, follow [the Compose setup guide](compose-setup.md).
This document is a repository policy/adoption and maintenance reference, not the
fresh-install command sequence. The previous Fedora deployment described in its
examples was retired for a clean setup trial on 2026-12-04. Issue #23 / PR #24
remains historical evidence of a completed task; its instance IDs and review
records must not be reused for a new deployment.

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

## Current setup and verification

Use [the numbered Compose setup guide](compose-setup.md) for installation,
credential/table mapping, binding and owner resume. The previous text-statistics
acceptance policy and baseline-builder command were removed. New setups use the
repository regression verifier, running all offline factory tests and any product
tests for every task. See [the test guide](../factory/tests/README.md).

An absent product test directory is reported explicitly; existing tests or
`.github/` changes are flagged for owner QA. No changes, failed/erroring required
checks, missing factory suites or timeouts prevent a successful handoff. Passing
regression tests does not establish every acceptance criterion.

The volume-based Compose design is a clean-install change; no previous deployment
is migrated. Once installed, code rebuilds preserve volume settings/history and
regenerate configuration for built images. Native qualification and explicit owner
resume remain required for changed packages; workflow import/publishing, initial
task approval and PR review/merge remain owner actions. The generic regression
policy does not bake a task-specific protected-file baseline into an image.
