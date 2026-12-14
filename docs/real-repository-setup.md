# Repository policy and adoption reference

For installation, use [Compose setup](compose-setup.md); for daily use and
updates, use [operations](operations.md). This page describes repository scope
and review decisions, not a second setup procedure.

## Repository and credentials

The versioned workflow source currently targets `MBroholm/software-factory`,
owner 202449424. Another repository requires reviewed source/configuration changes
and regenerated workflows; replacing a token or dotenv value alone does not
retarget the factory. Isolated tests need separate repositories, storage, tables
and credentials, verified before use.

The runner holds two separate repository-scoped GitHub roles: orchestration
(Issues/Pull requests read/write, Contents read, Metadata read) and Git transport
(Contents read/write, Issues read, Metadata read). n8n uses a runner bearer and
its Gemini refinement credential; ChatGPT sign-in stays in the gateway.
See [permissions](permissions.md). Never put token values into issues, Git or chat.

## Verification and policy discovery

Every task runs the repository regression verifier: all offline factory suites
and supported product tests, regardless of changed paths. Supported discovery is
Python `product/tests/test*.py` and named Node `.test.js`, `.test.cjs`, `.test.mjs`
files under `product/`, not arbitrary package scripts or browser acceptance. No task-specific acceptance
image or protected-file baseline is prepared for each issue. Missing product
checks are reported explicitly; modified/deleted existing tests or `.github/`
files are flagged for owner QA. No changes, missing mandatory suites, failures,
errors or timeouts prevent successful handoff. Passing regression does not prove
every acceptance criterion. See [the test guide](../factory/tests/README.md).

Images, offline prerequisites, limits and allowed skips belong to reviewed runtime
configuration. Reserve reads the authenticated runner's current policy when it
freezes a new initial/retry attempt; the hash is not embedded during mapping.
Existing attempts and continuations keep their pinned policy and baseline.
Runtime-only updates require qualification/resume, not reimport of unchanged
workflows. Scope, workflow behavior or saved-reference changes still require
owner review and the appropriate manual import.

## Owner adoption and task lifecycle

Create n8n credentials/control row, map and manually import the four workflows,
bind their saved IDs, qualify the exact runtime/boot, then resume and publish in
the order specified by [setup](compose-setup.md). New settings use persistent
named volumes and host quota-backed workspaces; old deployments are not migrated.
Startup never approves a task, imports/publishes workflows or clears a guard.
For later runtime maintenance, regular pause unpublishes/drains schedules and
pauses the idle runner. Resume previews; `resume --apply` validates and restores
current saved versions for the previously active subset, after owner review of
the preview. No paused-receipt retirement is needed for reviewed imports with the
new implementation. This owner-invoked operation does not import graphs.

For the ordinary path and question replies, see [owner decisions](architecture.md#owner-decisions-along-that-path).

Review the refinement before moving Ready for approval to Approved. An arbitrary
Approved label without the recorded source handoff is refused. Observe coding,
independent verification and the exact-SHA PR. The owner reviews/merges; Track
verifies the associated merge before applying Done. Unrelated labels persist.

Stuck is a terminal reported attempt, not an instruction to keep running. A retry
needs fresh owner approval and retains its original base commit. If a repair on
current main must be included, a new refined/approved issue starts from current
main; do not rewrite old receipts to force a new baseline. For uncertain writes,
held slots or guards, use [observed-state recovery](operations.md#held-workflows-or-uncertain-submissions).

Released stopped jobs clean up automatically under the [retention policy](operations.md#automatic-job-cleanup).
Compact histories, Git candidates and qualification evidence remain. Backup/restore
and retired-server migration are removed. A missing or rewound history never
authorizes repeating previously published work.
