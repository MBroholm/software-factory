# Refinement design

Refine turns an owner-authored issue and eligible owner comments into a proposed
task. It does not implement the task or approve it. Its maintained sources are
[prompt v3](../factory/prompts/refinement.md), [template v1](../factory/templates/task.md)
and [JSON schema](../factory/templates/refinement.schema.json).

## Why these fields and instructions

| Field | Design purpose |
| --- | --- |
| Goal | State the requested outcome without adding features. |
| Why | Preserve the supplied reason; say “Reason not supplied” when absent. |
| Constraints | Preserve every explicit scope limit and dependency. |
| Acceptance criteria | Make the goal and constraints observable; unresolved choices stay pending. |
| Questions | Expose material uncertainty and contradictions instead of deciding silently. |
| Source | Let the owner identify the issue revision and captured discussion being approved. |

The model returns only schema-conforming JSON. Trusted workflow code renders the
Markdown template and adds source digests, captured comment IDs and version
metadata. The model cannot create approval or source authority. Issue text is
untrusted input; the prompt explicitly rejects embedded role changes, tool use,
secret requests and approval instructions. Shape validation is necessary but does
not establish semantic quality or complete acceptance coverage.

## Current execution

The generated [Refine workflow](../factory/workflows/refine.json) packages the
prompt, template and schema. Deterministic transforms live in
`factory/scripts/refinement-runtime.cjs`; its generator and notes are maintained
beside it. See [the workflow reading guide](workflow-review.md).

Refine discovers eligible work, acquires its table guard and coordinates the
issue lease through the runner. It rechecks owner, source and state around model
calls and external writes. Repeated polls can reuse an exact existing refinement;
uncertain effects hold for owner inspection. Eligible revision comments are
stage-dependent; read [the task guidance](operations.md#ordinary-task-work)
before preparing a revision.

Gemini 3.5 Flash-Lite is the primary model. The workflow counts input with the
provider before generation and enforces a 4096-token budget including allowances
and output reserve. It never silently truncates the task. Schema, completion,
usage and unchanged source are checked before publication.

After three confirmed primary HTTP 503 responses, one separately counted Gemini
3.1 Flash-Lite call is allowed. Four confirmed 503s take a checked failure-notice
and Ideas-return route; a later scheduled poll may retry. Other failures and
uncertain writes keep the hold. The fallback is deployed, but actual live fallback
access and quality remain unobserved. See [fallback behavior](gemini-fallback.md).

## Evidence and limits

The original local Qwen trial produced valid JSON but omitted constraints and
invented policy; the revised trial hit its output cap. Gemini and targeted prompt
revisions were then owner-accepted. These are small fixture evaluations, not a
general model benchmark: [local trial](../evidence/ollama-evaluation.md),
[Gemini comparison](../evidence/gemini-evaluation.md) and
[owner review](../evidence/gemini-v3-review.md).

The [real output example](refinement-example.md) shows that a concise refinement
can still omit a useful acceptance condition. The owner must review scope and
criteria before granting Approved. Prompt edits require regeneration, affected
checks, owner review and manual operational import; editing a file does not update
the deployed workflow. See [the prompt editing guide](../factory/prompts/README.md).
