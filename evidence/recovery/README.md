# Dated owner-authorized recovery evidence

`qa-result-20261216.py` records the trusted one-time procedure used for issue #42 /
PR #43 after explicit owner authorization. It is an audit artifact, not a general
operator command or automatic recovery facility. Its live entry point is bound to
one attempt, head, pending-body hash and recovered comment. Do not reuse it for
another task or repeat it after an uncertain dispatch.

The procedure required four unpublished/drained workflows, current occupied-runner
readiness, fresh quiescent inventory and exact stopped-job proofs. It preserved the
original pre-dispatch 403 receipt, appended an owner recovery audit event, checked
normal broker policy again, dispatched the original pending body once and read it
back. It separately reconciled the exact service-shutdown marker on this completed
result, preserving that marker in audit history. Owner cancellations are refused.
QA label writes still passed the normal broker; release still checked all stopped
proofs and confirmed effects. No agent execution, new task approval or merge occurred.

`test_qa_result_20261216.py` uses the real SQLite ledger and trusted Node planner
against a fake GitHub world. Seven tests passed in the offline non-root verifier
container. Controls cover wrong head/content, existing comments, unknown/upstream
outcomes, repeat invocation, service-shutdown versus owner cancellation, and normal
QA publication/release. These tests are separate from the real run evidence in
`evidence/qa-feedback-recovery-2026-12-16.json`.

To inspect the tests in a prepared isolated verifier environment, use the repository
as the working directory and include its root and runner/test imports:

```sh
PYTHONPATH=.:factory/runner:factory/runner/tests python -B evidence/recovery/test_qa_result_20261216.py -v
```

The first test-harness attempt omitted the repository import root and exposed the
imported fixture's test class; it failed before recovery behavior ran. The corrected
seven-test invocation passed before any live recovery write. Initial live preview
also refused the service-shutdown cancellation; that marker was then explicitly
accounted for and tested before apply. Neither refusal sent a GitHub comment.


## Refine 18964 / issue #57 — 2026-12-16

`refine-18964-20261216.py` records the separately authorized exact unpublished
refinement lease recovery after exhausted Gemini 503 retries. It verifies stopped
execution, unpublished/drained workflows, original global guard identity, empty
coding ownership, unchanged first-refinement source and only two confirmed entry
writes. It rolls the stranded issue back to Ideas and appends lease-retirement
proof. The subsequent owner-authorized n8n update changed only busy=1 to busy=0;
its before/after values and restored versions are retained in
`evidence/refinement-18964-503-recovery-20261216.json`.

Five pure validation tests in `test_refine_18964_20261216.py` passed before apply,
covering the exact positive case and refusal of active/foreign ownership,
published/changed source and uncertain/additional effects. These are isolated
controls, not live provider-reliability proof. This dated helper is not a new
operator API, an automatic guard reset, or permission to replay other failures.
