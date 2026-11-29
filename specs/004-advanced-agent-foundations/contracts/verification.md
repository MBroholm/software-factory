# Contract: Independent verification and publication

## Policy admission

Runner configuration selects one immutable owner-reviewed policy hash per repository/target, outside the task workspace. Requests and agent results cannot supply commands or policy overrides. Suites use argv arrays, supported positive-count adapters and reviewed image digests; all values are bounded and validated before task acceptance. Missing/invalid policy blocks readiness. A runtime prerequisite failure becomes Stuck for an already accepted done claim.

For each required suite, minimum_tests means passed tests, not discovered or merely executed tests. Zero failed/errored tests and a successful command exit are required. Skips are forbidden unless their stable IDs appear in that suite's protected allowed_skipped_tests list. Counts must reconcile as defined in data-model.md; missing or inconsistent counts/IDs are incomplete verification. Enough passed tests plus an approved skip may pass; an unapproved skip, insufficient passes, or all-skipped suite cannot pass.

No network installs during agent or test execution. Build reviewed images with locked dependencies in trusted preparation; task-controlled setup scripts never run with preparation credentials. An unsupported dependency request is visible as question/failure.

## Candidate workflow

1. Confirm agent stopped normally and recheck current approval/cancellation/source. Abnormal supervisor termination follows interrupted/Stuck or cancellation recovery, never the done-claim path.
2. Download the stopped job's accepted immutable output artifact through the executor contract, independently validate its manifest/digest, and import safe task files into a private runner-controlled worktree, preserving attributable partial work. No task `.git`, hooks, config, helpers, filters, submodule commands or arbitrary executable imports run on the trusted side.
3. Compare with approved base and baseline existing-test inventory. No qualifying content change fails; an empty commit cannot pass.
4. Create a local candidate commit with runner-owned Git identity and disabled hooks/filter execution. Record SHA, tree, file manifest, policy hash and flag decision.
5. Upload the candidate through the executor's atomic artifact interface to separate disposable verifier storage. Required suites run there with no credentials/model/external network. A trusted harness controls suite invocation and adapters; it does not rely on the agent's reported checks.
6. Require successful command completion, passed counts meeting minimum_tests, zero failed/errored tests, only explicitly approved skips, unchanged source and normally stopped descendants. Any command nonzero, missing/invalid/inconsistent result, unapproved skip, insufficient passes, all skipped/zero tests, unavailable tool, abnormal termination, deadline expiry, source mutation or unknown process state fails/incompletes verification. Preserve partial results.
7. Recheck candidate SHA/tree and approval/cancellation immediately before push. Push the exact SHA using existing intent/acknowledgement/readback gates. Never amend or regenerate the commit after verification. If the delivered source changes, obtain a new verification record.

Generated output may be written only into policy-declared scratch paths excluded from the candidate source manifest. Changes to any candidate path invalidate pass, even if a test calls them generated files.

## Result and issue behavior

- `done` is a claim until verification passes. A failed or incomplete claim yields a Stuck failure result, visible suite/reason summary and retained private evidence, with no successful PR publication or Your QA transition.
- Existing question flow keeps Waiting for you; no completed-work pass is inferred. A later authorized continuation undergoes fresh verification on done.
- PR body renders separate **Runner verification** and **Agent-reported checks** sections. Runner section includes policy/source/image/environment identity, every required command, counts and actual outcomes. Include unchecked criteria and failures/retries. Logs are bounded/redacted; arbitrary test stdout never becomes Markdown instructions or credentialed follow-up commands.
- Modified/deleted/renamed/type-changed baseline tests or changes to any `.github/` path require additive issue `Flagged` and this PR warning: “The agent changed existing tests or repository automation and may have made tests pass by changing the tests. Review these changes.”
- Journal and confirm Flagged before completing the Your QA publication. Preserve unrelated labels and exclusive ordinary state. A lost flag acknowledgement is reconciled by exact readback; it does not trigger a second PR. Failure to publish the flag/warning holds collection, never silently drops it.
- Adding only a new test does not alone meet the existing-test trigger; changing `.github/` always does. New tests still run under the reviewed policy.

## Required fixtures

Qualifying code/docs changes; no diff/empty commit; fabricated checks; fail/nonzero/timeout/missing tool/missing policy/no tests/all skipped; stale SHA; mutable source; escaping files; changed/deleted/renamed tests; `.github/` files; new-test-only case; lost push/PR/flag receipts; cancellation before/during verification and immediately before push; question continuation; historical result compatibility; enough passes with approved skip; unapproved skip; discovered threshold met with insufficient passes; inconsistent counts/skip IDs; interrupted/cross-attempt/oversized artifact transfer; supervisor-death failure recovery without successful publication.
