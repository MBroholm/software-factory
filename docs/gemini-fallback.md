# Refinement provider fallback

Refine uses a fixed, bounded fallback for confirmed generation 503 responses.
This handles refinement availability; coding and verification failures still
use Stuck. Approval remains an owner decision.

## Request and completion flow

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

## Repeated outages

There is no persistent retry suppression, extra timer or new retry store. Each
scheduled cycle can make up to four generation calls and post one failure notice.
A prolonged outage can therefore produce repeated calls and comments. Refine keeps
its existing issue ordering; returning to Ideas does not guarantee fairness among
multiple eligible issues. Confirmed completion frees the guard for later polls;
Reserve, Collect and Track retain their independent runner coordination.

## Model and review limits

The fallback is a fixed source choice, not a caller-selected model or provider
framework. Its live credential access, capacity and refinement quality are not
established by primary-model results. Every successful refinement needs owner
review; deployment checks do not replace that review.

Prompt, schema and workflow edits follow [the prompt editing guide](../factory/prompts/README.md)
and [the workflow-update procedure](operations.md#intentional-workflow-changes).
[Dated validation](../evidence/gemini-refinement-retry-validation.json) and
[adoption evidence](../evidence/gemini-refinement-adoption-2026-12-16.json) retain
what was tested and observed; they do not authorize old-hold recovery or replay.
