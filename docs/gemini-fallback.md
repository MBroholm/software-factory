# Refinement provider fallback — 2026-12-16

Deployed under owner authorization on 2026-12-16 as source `21eb516`.
Idle pause/drain, runner rebuild, mapped existing-ID Refine import, qualification,
resume and fresh polls passed. Saved graph, credential IDs and installed source
were read back; the other three workflow versions stayed unchanged. See
`evidence/gemini-refinement-adoption-2026-12-16.json`. No old execution was replayed
or existing guard reset. Qualification validated reuse of accepted native evidence;
no new native model observations were collected.

The owner subsequently selected Ideas return with ordinary scheduled retries,
replacing the unadopted Stuck design in source commit `2acb234`. The project brief
uses Stuck for coding-agent/verification failures; these remain unchanged.

## One task through the change

Refine acquires its existing table guard and enters Refining through the runner.
It counts input, then tries Gemini 3.5 Flash-Lite up to three times. Explicit
503 UNAVAILABLE responses wait 10 and 30 seconds; three such failures wait another
30 seconds, count input with Gemini 3.1 Flash-Lite, and try that model once.
The prompt, JSON schema, output validation and 4096-token ceiling are unchanged.
Each attempt records the requested model, budget, status and delay; successful
output still records the returned model version and actual usage.

If all four calls return confirmed 503s, Refine verifies that source and prior
refinement history are unchanged and no current output was reused. It posts a
fixed execution-specific failure notice, confirms its receipt, then changes
Refining to Ideas.
The runner independently checks exact lease ownership, confirmed entry writes,
unchanged source/history, no started output publication and no unresolved prior
write from that execution. Confirmed removal of Refining after adding Ideas completes that issue lease.
Final issue/notice readback and normal table ownership checks precede guard release.
Later scheduled polls may retry this Ideas issue normally; no owner retry
request or failed-revision suppression is required. Each new cycle has its own
four-call limit and execution-specific notice. Approval remains a separate decision.

Only this proven provider-failure route acknowledges completion. Count failures,
other HTTP errors, malformed output, long/invalid Retry-After, network failures,
changed source, partial state changes, conflicting ownership and uncertain writes
keep the hold for inspection. No exception handler resets a guard. A fallback can
also fail; it is bounded to one call and cannot extend into an unbounded retry loop.

## Change checklist

- Purpose: reduce transient model failures and stop confirmed exhaustion from
  blocking unrelated work indefinitely.
- Source: `factory/scripts/refinement-runtime.cjs`, `build-refine.cjs`,
  `refinement-notes.cjs`, `broker-policy.cjs`, `broker-workflows.cjs`, and runner
  `broker_policy.py` / `github_broker.py`.
- Packaged artifact: inactive `factory/workflows/refine.json`; other workflow
  artifacts remain unchanged.
- Checks and source hashes: `evidence/gemini-refinement-retry-validation.json`.
- Adoption (completed; procedure for future reviewed changes): review the generated
  Refine workflow, pause/drain while idle,
  rebuild services, map/import the reviewed Refine artifact into its existing bound
  workflow ID while unpublished, qualify, preview resume, then explicitly apply
  resume. Preserve the existing runner/Gemini credentials and table mapping.
  Imports remain manual unless separately authorized for this deployment.
- [x] Adoption readback: fresh polls and installed source/publications verified.
  A controlled provider fixture or natural issue-driven fallback must establish live
  provider compatibility; offline fixtures are not a real Gemini response or genuine task.

## Repeated outages

There is no persistent retry suppression, extra timer or new retry store. Each
scheduled cycle can make up to four generation calls and post one failure notice.
A prolonged outage can therefore produce repeated calls and comments. Refine keeps
its existing issue ordering; returning to Ideas does not guarantee fairness among
multiple eligible issues. Confirmed completion frees the guard for later polls;
Reserve, Collect and Track retain their independent runner coordination.

## Model choice and evidence limits

Google lists Gemini 3.1 Flash-Lite as a stable model with structured output and
thinking support: https://aistudio.google.com/docs/models/gemini-3.1-flash-lite.
Its bounded retry guidance is https://aistudio.google.com/docs/troubleshooting#retry-strategy.
The fallback is a fixed source choice, not a caller-selected model or provider framework.
Current credential access, live capacity and refinement quality on this fallback
have not been measured. Existing primary-model quality evidence does not establish
fallback quality; every produced refinement still requires owner review.

Deployment updated only the bound Refine graph and restored the previously active
workflow subset. No task approval, credential change, history deletion or old-hold
repair occurred. The separate missing failure-log issue remains open.
